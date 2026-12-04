"""Persistent decoder with reusable owned slots, initially qualified for saved RF.

This is a Host processing component. It does not extend native/RF counters,
create an acquisition or turn repeated historical inputs into fresh RF data.
"""
from collections import deque
from copy import deepcopy
import fcntl
import os
from pathlib import Path
import shutil
import subprocess
import time
import uuid
from .bounded_log import BoundedLog
from .decoder_session import FiniteDecoderSession,DecoderBackpressure,DecoderStopped
from .decoder_core import DecodeSource,validate_sources
from .frames import FrameDelivery
from .worker_overlay import rolling_decoder_worker
from ..capture.contracts import P3_SESSION,SAVED_RF,SYNTHETIC_UDP
from ..capture.replay import read_manifest
from ..durable_payloads import PayloadWriter
from ..processes import process_identity,publish_terminal
from ..storage import PROJECT,REPO,atomic_bytes,atomic_json,checked,descriptor,load,sha256
from scripts.helix_host.common import MATLAB

SAFE_ORDINAL=9007199254740991


class RecentList(list):
    def __init__(self,capacity):super().__init__();self.capacity=capacity;self.total=0
    def append(self,item):
        super().append(item);self.total+=1
        if len(self)>self.capacity:del self[0]


class DerivedIndex:
    def __init__(self,derive):self.derive=derive
    def __getitem__(self,index):
        if type(index) is not int or not 0<=index<SAFE_ORDINAL:raise IndexError('stream ordinal outside exact integer range')
        return self.derive(index)


class RollingDecoderSession(FiniteDecoderSession):
    def __init__(self,manifest,root,*,slots=2,admission_started_ns=None,runtime_session=None,p3_config=None,p3_tdm_config=None):
        entered=time.monotonic_ns()
        if admission_started_ns is not None and (type(admission_started_ns) is not int or not 0<admission_started_ns<=entered):raise ValueError('invalid stream admission epoch')
        if type(slots) is not int or not 2<=slots<=4:raise ValueError('rolling decoder needs 2..4 slots')
        self.runtime_context=None;self.bound_sources={};self.evidence=None;self.empty_proof=None
        if p3_config is not None or p3_tdm_config is not None:
            if manifest is not None or runtime_session is not None or (p3_config is not None and p3_tdm_config is not None):
                raise ValueError('P3 decoder accepts one session')
            if p3_tdm_config is not None:
                config = Path(p3_tdm_config).resolve(strict=True)
                if load(config)['schema'] not in ('P3_TDM_HOST_V1', 'P3_TDM_HOST_V2'):
                    raise ValueError('invalid P3 TDM config')
                binding = 'p3_tdm_config'
            else:
                from ..capture.p3.jobs import context
                config = Path(p3_config).resolve(strict=True)
                context(config)
                binding = 'p3_camera_config'
            worker = REPO/'results/isac_conducted_web_20261112_003/WORKER_CONFIG.json'
            self.profile = load(worker)['profiles'][0]
            self.documents = {binding:descriptor(config), 'decoder_profile':descriptor(worker)}
            self.mode = P3_SESSION
            self.source = self.historical = None
        elif runtime_session is not None:
            if manifest is not None:raise ValueError('saved and runtime bindings cannot be mixed')
            from ..capture.runtime import validate_session
            pin=descriptor(Path(runtime_session).resolve(strict=True));self.runtime_context=validate_session(checked(pin))
            self.profile=self.runtime_context['profile'];self.documents=dict(runtime_session=pin)
            self.mode=SYNTHETIC_UDP;self.source=self.historical=None
        else:
            manifest=Path(manifest).resolve(strict=True);observations=read_manifest(manifest)
            if len(observations)!=1 or observations[0].source_kind!=SAVED_RF:raise ValueError('explicit one-acquisition saved RF binding required')
            m=load(manifest);historical=load(checked(m['historical_result']));obs=observations[0]
            original=checked(historical['evidence']['web_receipt']).parent/'WORKER_CONFIG.json'
            self.profile=load(original)['profiles'][0];self.documents=dict(replay_manifest=descriptor(manifest),original_worker_config=descriptor(original))
            self.historical=m['historical_result'];self.source=DecodeSource(historical['acquisition_id'],SAVED_RF,obs.provenance['raw'],
                obs.tb_sha256,obs.provenance['jpeg'],obs.frame_id)
            validate_sources([self.source],self.profile,self.documents,self.historical);self.mode=SAVED_RF
        self.root=Path(root).resolve()
        if not self.root.is_relative_to((PROJECT/'results').resolve()):raise ValueError('fresh subproject results root required')
        self.root.mkdir(parents=True,exist_ok=False)
        for name in ['ipc','jobs','matlab_preferences']:(self.root/name).mkdir()
        self.runtime=False;self.job_budget=SAFE_ORDINAL;self.slot_count=slots
        self.session_id='ROLL_'+uuid.uuid4().hex[:16]
        self.created_ns=entered if admission_started_ns is None else admission_started_ns
        self.max_in_flight=slots;self.peak_in_flight=0;self.submitted=self.acknowledged=self.confirmed_consumed=self.retired=0
        self.crc_pass_count=self.crc_gap_count=0
        self.pending=deque();self.rows=RecentList(64);self.entries=RecentList(slots);self.events=RecentList(64)
        self.sources=DerivedIndex(lambda index:self.source if self.mode==SAVED_RF else self.bound_sources[index]);self.specs=DerivedIndex(self.spec)
        self.slot_state={};self.delivery=FrameDelivery();self.last_request_sha=self.last_commit_sha=''
        self.ready=self.complete=self.closed=self.requested_stop=self.sealed=False;self.failure_reason=None
        self.process=self.registry=self.registry_path=self.log=None;self.stdout=self.stderr=None
        self.worker=rolling_decoder_worker(self.root/'worker_overlay')
        config=dict(contract='HELIX_ROLLING_DECODER_WORKER_V1',root=str(self.root),session_id=self.session_id,slot_count=slots,
            production_matlab=str(REPO/'matlab'),profiles=[self.profile],ack_timeout_seconds=60,worker_timeout_seconds=7200)
        atomic_json(self.root/'WORKER_CONFIG.json',config);self.config_pin=descriptor(self.root/'WORKER_CONFIG.json')
        atomic_json(self.root/'SOURCE_IDENTITY.json',dict(scope='rolling Host processing; saved RF or explicitly bound synthetic runtime, not continuous RF',
            worker=descriptor(self.worker),adapter=descriptor(Path(__file__)),shared_session=descriptor(Path(__file__).with_name('decoder_session.py')),
            canonical_worker=descriptor(REPO/'matlab/helix_isac_stream_worker.m'),source_documents=self.documents,historical_result=self.historical,
            source_kind=self.mode,source_binding=deepcopy(self.source.__dict__) if self.source else None,future_jobs_prebound=0,
            persistence_adapters={name:descriptor(Path(__file__).parents[1]/name) for name in ['durable_payloads.py','storage.py']}))
        self.control_writer=PayloadWriter(self.root,anchor=PROJECT/'results');self.writer=self.control_writer
        if self.runtime_context:
            from .runtime_evidence import RuntimeEvidence
            self.evidence=RuntimeEvidence(self.root,self.documents['runtime_session'],self.config_pin)
        self.persist('PREPARED')

    @classmethod
    def from_runtime(cls,session,root,**options):return cls(None,root,runtime_session=session,**options)

    @property
    def validated_count(self):return self.acknowledged

    def credit_ack(self,index):
        return self.evidence.ack_pin(index) if self.evidence else super().credit_ack(index)

    def bind_source(self,index,source):
        if 'p3_tdm_config' in self.documents:
            from ..capture.p3.tdm_grid import bind
            bound, upstream = bind(checked(self.documents['p3_tdm_config']), index)
            if bound != source:
                raise ValueError('TDM source differs from completed camera replay')
            return upstream
        if self.mode == P3_SESSION:
            from ..capture.p3.jobs import live_grid
            bound, upstream = live_grid(checked(self.documents['p3_camera_config']), index)
            if bound != source:
                raise ValueError('P3 camera decoder source differs from the completed RX grid')
            return upstream
        if self.mode==SAVED_RF:
            validate_sources([source],self.profile,self.documents,self.historical)
            if source!=self.source:raise ValueError('source differs from bound historical acquisition')
            return {}
        from ..capture.runtime import validate_grid
        grid=validate_grid(checked(self.documents['runtime_session']),index)
        bound=DecodeSource(grid['capture_id'],grid['source_kind'],grid['raw'],grid['expected_tb_post_decode']['sha256'],
            grid['expected_jpeg_post_decode'],grid['expected_frame_id'],grid['expected_p0_chunk_index'])
        if source!=bound:raise ValueError('rolling source differs from exact runtime transaction/grid')
        return dict(upstream_grid_receipt=grid['grid_receipt'],runtime_transaction=grid['runtime_transaction'])

    def spec(self,index):
        slot=index%self.slot_count;base=self.root/f'jobs/SLOT_{slot:02d}'
        return dict(ordinal=index,slot=slot,slot_root=str(base),job_path=str(base/'JOB.json'),
            output=str(base/'analysis/split7_2x'),job_id=f'JOB_{index:016d}',acquisition_id=f'{self.session_id}_J{index:016d}')

    def slot_root(self,index):return Path(self.spec(index)['slot_root'])
    def archive_path(self,index):return self.slot_root(index)/'source_archive'
    def done_path(self,index):return self.slot_root(index)/'DONE.json'
    def ack_path(self,index):return self.slot_root(index)/'ACK.json'
    def frame_path(self,frame_id,index):return self.slot_root(index)/'frame.jpg'

    def record(self,event,**fields):self.events.append(dict(event=event,host_monotonic_ns=time.monotonic_ns(),**fields))

    def check_stop(self):
        marker=PROJECT/'state/runtime/STOP_ALL.json'
        if (self.root/'ABORT.json').exists() or marker.exists() and load(marker).get('requested_host_monotonic_ns',0)>=self.created_ns:
            self.requested_stop=True;raise DecoderStopped('rolling decoder cooperative stop')

    def start(self):
        if self.process is not None or self.closed:raise RuntimeError('rolling decoder already started or closed')
        quote=lambda path:str(path).replace("'","''")
        command=[str(MATLAB),'-batch',f"addpath('{quote(REPO/'matlab')}');addpath('{quote(self.worker.parent)}');{self.worker.stem}('{quote(self.root/'WORKER_CONFIG.json')}');"]
        atomic_json(self.root/'COMMAND.json',dict(argv=command,hardware_accessed=False,rf_operations=0))
        try:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);self.check_stop()
                self.process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,cwd=REPO,
                    env=dict(os.environ,MATLAB_PREFDIR=str(self.root/'matlab_preferences')))
                self.log=BoundedLog(self.process.stdout)
                self.registry=dict(pid=self.process.pid,process_identity=process_identity(self.process.pid),root=str(self.root),
                    kind='MATLAB_SAVED_REPLAY',operation='ROLLING_'+self.mode+'_PROCESSING',hardware_accessed=False)
                self.registry_path=PROJECT/f'state/runtime/PROCESS_{self.session_id}.json'
                atomic_json(self.registry_path,self.registry);atomic_json(self.root/'PROCESS.json',self.registry)
            ready=self.wait_json(self.root/'READY.json',120)
            if ready.get('decoder_initializations')!=1 or ready.get('slot_count')!=self.slot_count or ready.get('stream_contract')!='HELIX_ROLLING_DECODER_WORKER_V1':
                raise ValueError('rolling worker READY contract mismatch')
            self.ready=True;self.record('READY',prebound_jobs=0);self.persist('READY');return self
        except BaseException as error:
            if not isinstance(error,DecoderStopped):self.failure_reason=f'{type(error).__name__}: {error}'
            self.close();raise

    def inventory(self,index):
        base=self.slot_root(index)
        if base.resolve()!=base or base.is_symlink():raise ValueError('rolling slot path changed')
        allowed={'SLOT_OWNER.json','JOB.json','DONE.json','ACK.json','COMMIT.json','frame.jpg',
            'source_archive/manifest.json','source_archive/raw/Packet_0.bin','analysis/split7_2x/receiver/Grid_0.bin',
            'analysis/split7_2x/summary.json','analysis/split7_2x/backend_summary.json','analysis/split7_2x/DMRS_EXPORT.json',
            'analysis/split7_2x/dmrs_job.json','analysis/split7_2x/PERSISTENT_EVENTS.json',
            'analysis/split7_2x/channel/Packet_0_channel.mat','analysis/split7_2x/dmrs/Packet_0_dmrs.mat',
            'analysis/split7_2x/decoded_tbs/Attempt_0.tb'}
        directories={str(Path(name).parent) for name in allowed}
        for name in list(directories):directories.update(str(p) for p in Path(name).parents)
        result={};size=0
        for directory,dirs,files in os.walk(base,followlinks=False):
            for name in dirs+files:
                path=Path(directory)/name;relative=str(path.relative_to(base))
                if path.is_symlink() or (path.is_dir() and relative not in directories) or (path.is_file() and relative not in allowed):
                    raise ValueError('unowned artifact in rolling slot: '+relative)
            for name in files:
                path=Path(directory)/name;pin=descriptor(path);size+=pin['size_bytes'];result[str(path.relative_to(base))]=pin
        if size>8*1024*1024:raise ValueError('rolling slot byte budget exhausted')
        return result

    def poll_consumed(self,index):
        slot=index%self.slot_count;state=self.slot_state[slot]
        if state['ordinal']!=index:raise ValueError('rolling generation mismatch')
        if state.get('consumed'):return True
        path=self.root/f'ipc/CONSUMED_{slot:02d}.json'
        if not path.exists():return False
        if 'commit' not in state:return False
        expected=dict(status='SLOT_RELEASED',ordinal=index,slot=slot,config_sha256=self.config_pin['sha256'],
            request_sha256=state['request']['sha256'],done_sha256=state['done']['sha256'],
            ack_sha256=descriptor(self.ack_path(index))['sha256'],commit_sha256=state['commit']['sha256'])
        if load(path)!=expected:raise ValueError('rolling consumed identity mismatch')
        self.control_writer.sync_existing([descriptor(path)],check_stop=self.check_stop)
        actual=self.inventory(index);wanted=dict(state['payload_inventory'],**{
            'COMMIT.json':state['commit'],'ACK.json':descriptor(self.ack_path(index))})
        if actual!=wanted:raise ValueError('rolling payload changed before release')
        consumed_pin=descriptor(path)
        if self.evidence:self.evidence.release(index,consumed_pin)
        state.update(consumed=True,inventory=actual,consumed_pin=consumed_pin);self.confirmed_consumed+=1
        self.record('SLOT_RELEASE_CONFIRMED',ordinal=index,slot=slot);return True

    def retire_slot(self,slot):
        state=self.slot_state[slot];index=state['ordinal']
        if not self.poll_consumed(index):raise DecoderBackpressure('worker has not released this slot generation')
        if self.inventory(index)!=state['inventory']:raise ValueError('rolling slot changed before retirement')
        owner=load(self.slot_root(index)/'SLOT_OWNER.json')
        if owner!=state['owner']:raise ValueError('rolling slot ownership mismatch')
        consumed=self.root/f'ipc/CONSUMED_{slot:02d}.json'
        if descriptor(consumed)!=state['consumed_pin']:raise ValueError('consumed witness changed before retirement')
        self.check_stop();shutil.rmtree(self.slot_root(index))
        consumed.unlink();PayloadWriter._sync_directories({self.root/'jobs',self.root/'ipc'})
        self.entries[:]=[entry for entry in self.entries if entry['acquisition_id']!=self.spec(index)['acquisition_id']]
        self.bound_sources.pop(index,None)
        del self.slot_state[slot];self.retired+=1;self.record('OWNED_SLOT_RETIRED',ordinal=index,slot=slot)

    def publish(self,source=None):
        if self.sealed or self.failure_reason:raise RuntimeError('rolling decoder no longer accepts jobs')
        if not self.ready or self.closed:raise RuntimeError('rolling decoder is not ready')
        self.check_stop()
        if self.process and self.process.poll() is not None:raise RuntimeError('rolling worker exited before admission')
        if self.submitted>=SAFE_ORDINAL-1:raise ValueError('rolling ordinal must reserve an exactly represented END successor')
        if self.in_flight>=self.max_in_flight:raise DecoderBackpressure('rolling decoder in-flight window full')
        source=self.source if source is None else source
        index=self.submitted;slot=index%self.slot_count
        self.bind_source(index,source)  # Reject a different batch/order before retiring any owned data.
        try:
            if slot in self.slot_state:self.retire_slot(slot)
            base=self.slot_root(index);self.writer=PayloadWriter(base,anchor=PROJECT/'results')
            owner=dict(schema='HELIX_ROLLING_SLOT_OWNER_V1',session_id=self.session_id,ordinal=index,slot=slot,config_sha256=self.config_pin['sha256'])
            atomic_json(base/'SLOT_OWNER.json',owner)
            self.slot_state[slot]=dict(ordinal=index,owner=owner,writer=self.writer)
            if self.mode!=SAVED_RF:self.bound_sources[index]=deepcopy(source)
            ordinal=super().publish(source)
            request=self.root/f'ipc/REQUEST_{slot:02d}.json'
            atomic_json(request,dict(schema='HELIX_ROLLING_REQUEST_V1',session_id=self.session_id,ordinal=index,slot=slot,
                config_sha256=self.config_pin['sha256'],previous_request_sha256=self.last_request_sha,job=descriptor(Path(self.spec(index)['job_path']))))
            self.slot_state[slot]['request']=descriptor(request);self.last_request_sha=sha256(request)
            self.record('REQUEST_PUBLISHED',ordinal=index,slot=slot);self.persist('RUNNING');return ordinal
        except (DecoderStopped,DecoderBackpressure):raise
        except BaseException as error:self.failure_reason=f'{type(error).__name__}: {error}';raise

    def prepare_accept(self,ordinal,entry,row,done_path):
        state=self.slot_state[ordinal%self.slot_count];inventory=self.inventory(ordinal)
        path=self.slot_root(ordinal)/'COMMIT.json'
        atomic_json(path,dict(schema='HELIX_ROLLING_COMMIT_V1',ordinal=ordinal,config_sha256=self.config_pin['sha256'],
            request_sha256=state['request']['sha256'],previous_commit_sha256=self.last_commit_sha,done_sha256=sha256(done_path),
            result=row,entry=entry,payload_inventory=inventory))
        state.update(commit=descriptor(path),done=descriptor(done_path),payload_inventory=inventory)
        self.last_commit_sha=sha256(path)

    def acknowledgement(self,ordinal,spec,done_path,crc):
        ack=super().acknowledgement(ordinal,spec,done_path,crc);state=self.slot_state[ordinal%self.slot_count]
        return dict(ack,request_sha256=state['request']['sha256'],commit=state['commit'])

    def collect(self,*,wait=True):
        if self.pending:self.writer=self.slot_state[self.pending[0]['ordinal']%self.slot_count]['writer']
        try:
            observation=super().collect(wait=wait)
            if observation is not None and self.evidence:
                index=self.acknowledged-1;state=self.slot_state[index%self.slot_count]
                self.evidence.capture(index,self.slot_root(index),self.entries[-1],self.rows[-1],state['request'],
                    [e for e in self.events if e.get('ordinal')==index and e['event'] in ('JOB_PUBLISHED','JOB_VALIDATED_AND_ACKED')])
            return observation
        except DecoderStopped:raise
        except BaseException as error:self.failure_reason=f'{type(error).__name__}: {error}';raise

    def write_partial(self):
        self.acknowledged=self.rows.total;self.crc_pass_count+=int(self.rows[-1]['crc_pass']);self.crc_gap_count+=int(not self.rows[-1]['crc_pass'])
        self.persist('RUNNING')

    def persist(self,status):
        log=self.log.snapshot()[0] if self.log else None
        atomic_json(self.root/'STREAM_STATE.json',dict(schema='HELIX_ROLLING_DECODER_STATE_V1',status=status,mode=self.mode,
            submitted=self.submitted,verified=self.rows.total,acknowledged=self.acknowledged,confirmed_consumed=self.confirmed_consumed,
            crc_pass=self.crc_pass_count,crc_gaps=self.crc_gap_count,
            in_flight=self.in_flight,retired_generations=self.retired,slot_count=self.slot_count,
            retained_slots=[dict(slot=slot,ordinal=s['ordinal'],consumed=bool(s.get('consumed')),commit=s.get('commit')) for slot,s in sorted(self.slot_state.items())],
            recent_jobs=list(self.rows),recent_job_capacity=self.rows.capacity,evicted_job_summaries=max(0,self.rows.total-len(self.rows)),
            recent_events=list(self.events),event_capacity=self.events.capacity,total_events=self.events.total,
            frame_assembly=self.delivery.assembler.stats(),log=log,last_request_sha256=self.last_request_sha,last_commit_sha256=self.last_commit_sha,
            retention='hot slot products retire on reuse; finite runtime retains explicit bounded raw/TB/DMRS/JPEG copies and original IPC proof' if self.evidence else 'only current slot generations retain products; retired products are unavailable, never resolved by same-name paths',
            failure_reason=self.failure_reason,hardware_accessed=False,rf_operations=0))

    def finish(self,*,capture_input=None):
        if not self.ready or self.closed or self.complete or self.pending or self.failure_reason:raise RuntimeError('rolling decoder cannot finish in this state')
        if self.evidence:
            if self.submitted:
                self.evidence.reconcile(capture_input,self.rows)
            elif self.empty_proof is None:raise ValueError('runtime zero-input END requires native/peer/encoder proof')
        self.check_stop();self.sealed=True
        atomic_json(self.root/'END_INPUT.json',dict(schema='HELIX_ROLLING_END_V1',jobs=self.submitted,
            config_sha256=self.config_pin['sha256'],last_request_sha256=self.last_request_sha))
        end=time.monotonic()+30
        for state in list(self.slot_state.values()):
            while not self.poll_consumed(state['ordinal']):
                self.check_stop()
                if time.monotonic()>=end:raise TimeoutError('rolling slot release')
                time.sleep(.01)
        exited=self.wait_json(self.root/'WORKER_EXIT.json',30);self.process.wait(timeout=30)
        if self.process.returncode or exited.get('status')!='COMPLETE' or exited.get('accepted_count')!=self.acknowledged or \
           self.acknowledged!=self.submitted or exited.get('last_request_sha256')!=self.last_request_sha:
            raise ValueError('rolling worker terminal/count/chain mismatch')
        self.control_writer.sync_existing([descriptor(self.root/'WORKER_EXIT.json')],check_stop=self.check_stop)
        self.complete=True;self.close()
        if self.evidence:
            if load(self.root/'STREAM_RECEIPT.json')['status'] not in ('PASS','COMPLETE_NO_INPUTS','COMPLETE_WITH_CRC_GAPS'):
                raise RuntimeError('rolling terminal cleanup is not complete')
            if self.submitted:return self.evidence.finalize(capture_input,self)
            atomic_json(self.root/'DECODE_RECEIPT.json',dict(status='COMPLETE_NO_INPUTS',source_kind=self.mode,jobs=0,completed_jobs=[],
                crc_evaluated=0,worker_exit=descriptor(self.root/'WORKER_EXIT.json'),empty_end=self.empty_proof,
                rolling_stream=descriptor(self.root/'STREAM_RECEIPT.json'),hardware_accessed=False,rf_operations=0))
            return self.root/'DECODE_RECEIPT.json'
        return self.root/'STREAM_RECEIPT.json'

    def finish_empty(self,*,native_receipt,peer_receipt,encoder_receipt):
        from .decoder_session import runtime_empty_proof
        if not self.evidence or self.submitted or self.pending or self.slot_state:raise ValueError('empty runtime must have zero staged jobs')
        self.empty_proof=runtime_empty_proof(self.documents,native_receipt,peer_receipt,encoder_receipt)
        return self.finish()

    def close(self):
        if self.closed:return
        if not self.complete:
            if (self.root/'ABORT.json').exists():self.requested_stop=True
            else:atomic_json(self.root/'ABORT.json',dict(reason='rolling controller closing'))
            if self.process and self.process.poll() is None:
                try:self.process.wait(timeout=30)
                except subprocess.TimeoutExpired:pass
        running=bool(self.process and self.process.poll() is None)
        terminal=self.root/'WORKER_EXIT.json'
        if terminal.exists():
            w=load(terminal)
            if w.get('status')!='COMPLETE' and w.get('error_identifier')!='HELIX:Persistent:AbortRequested':
                self.failure_reason=self.failure_reason or 'MATLAB terminal error: '+str(w.get('error_identifier','UNKNOWN'))
        log,tail=self.log.finish() if self.log and not running else (self.log.snapshot() if self.log else (None,b''))
        if log and log['error']:self.failure_reason=self.failure_reason or log['error']
        unknown=running or bool(log and log['reader_alive'])
        status='INTERRUPTED_OR_UNKNOWN' if unknown else ('FAILED' if self.failure_reason else (
            (('COMPLETE_WITH_CRC_GAPS' if self.crc_gap_count else 'PASS') if self.submitted else 'COMPLETE_NO_INPUTS') if self.complete else ('STOPPED_BY_REQUEST' if self.requested_stop else 'FAILED')))
        self.closed=True;atomic_bytes(self.root/'matlab.stdout.tail',tail);self.persist(status)
        atomic_json(self.root/'STREAM_RECEIPT.json',dict(schema='HELIX_ROLLING_DECODER_RECEIPT_V1',status=status,
            scope='persistent Host processing with bounded reusable slots; not continuous RF',
            source_kind=self.mode,submitted_jobs=self.submitted,verified_jobs=self.rows.total,acknowledged_jobs=self.acknowledged,
            crc_pass=self.crc_pass_count,crc_gaps=self.crc_gap_count,
            confirmed_consumed=self.confirmed_consumed,unconsumed_jobs=self.in_flight,retired_generations=self.retired,
            retained_generations=len(self.slot_state),slot_count=self.slot_count,peak_in_flight=self.peak_in_flight,
            distinct_historical_acquisitions=1 if self.mode==SAVED_RF and self.submitted else 0,
            decoder_initializations=1 if self.ready else 0,
            frame_assembly=self.delivery.assembler.stats(),state=descriptor(self.root/'STREAM_STATE.json'),
            worker_exit=descriptor(terminal) if terminal.exists() else None,source_identity=descriptor(self.root/'SOURCE_IDENTITY.json'),
            process_still_running=running,log=log,failure_reason=self.failure_reason,continuous_rf_qualified=False,hardware_accessed=False,rf_operations=0))
        if self.process and not running and self.registry:publish_terminal(self.registry,self.registry_path,returncode=self.process.returncode)
