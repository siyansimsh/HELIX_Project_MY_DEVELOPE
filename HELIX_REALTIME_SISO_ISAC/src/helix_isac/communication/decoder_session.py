"""Bounded static or runtime Camera admission with canonical MATLAB DSP.

One controller owns this object. Static sources are prebound; runtime starts
empty and binds each actual native grid to its immutable TX admission. Slots
are finite; runtime generates an IPC-only overlay of the unchanged DSP source.
Neither entry enables physical RF or an unlimited worker.
"""
from collections import deque
from copy import deepcopy
import fcntl
import os
from pathlib import Path
import subprocess
import time
import uuid
from .decoder_core import validate_sources
from .frames import FrameDelivery
from ..capture.contracts import P3_SESSION, SAVED_RF
from ..capture.replay import read_entry
from ..processes import process_identity,publish_terminal
from ..storage import PROJECT,REPO,atomic_bytes,atomic_json,checked,descriptor,load,sha256,json_bytes
from ..durable_payloads import PayloadWriter
from scripts.helix_host.common import MATLAB


def runtime_empty_proof(documents,native_receipt,peer_receipt,encoder_receipt):
    session=load(checked(documents['runtime_session']));config=session['source_documents']['native_config']
    run=Path(config['path']).parent;n=load(native_receipt);p=load(peer_receipt);e=load(encoder_receipt);end=load(run/'TX_END.json')
    if Path(native_receipt)!=run/'native_run/NATIVE_RECEIPT.json' or Path(peer_receipt)!=run/'EMULATOR_RECEIPT.json' or \
       end!=dict(schema='HELIX_NATIVE_TX_END_V1',count=0,config_sha256=config['sha256'],last_transaction_sha256='') or \
       any(n.get(k)!=v for k,v in dict(status='COMPLETE',completed_grids=0,trigger_rx_calls=0,trigger_tx_calls=1,
           runtime_admitted=0,runtime_input_ended=True,sockets_closed=True,first_error='',cleanup_error='').items()) or \
       p.get('error') is not None or p.get('rx_enabled_after') is not False or p['commands'].get('triggerRX',0)!=0 or \
       e.get('status')!='COMPLETE_NO_INPUTS' or e.get('jobs')!=[]:
        raise ValueError('empty runtime native/peer/encoder proof differs from zero-input END')
    return dict(native=descriptor(Path(native_receipt)),peer=descriptor(Path(peer_receipt)),encoder=descriptor(Path(encoder_receipt)))


class DecoderStopped(RuntimeError):
    pass


class DecoderBackpressure(RuntimeError):
    pass


class FiniteDecoderSession:
    def __init__(self,sources,profile,root,*,documents,historical_result=None,max_in_flight=2,admission_started_ns=None):
        if type(max_in_flight) is not int or not 1<=max_in_flight<=2:
            raise ValueError('decoder in-flight window must be 1..2')
        self.sources,self.profile=deepcopy(sources),deepcopy(profile)
        self.documents,self.historical=deepcopy(documents),deepcopy(historical_result)
        self.mode=validate_sources(self.sources,self.profile,self.documents,self.historical)
        self.runtime='runtime_session' in self.documents
        self.job_budget=load(checked(self.documents['runtime_session']))['max_grids'] if self.runtime else len(self.sources)
        self.root=Path(root).resolve()
        if not self.root.is_relative_to((PROJECT/'results').resolve()):
            raise ValueError('decoder root must be in subproject results')
        self.root.mkdir(parents=True,exist_ok=False)
        (self.root/'ipc').mkdir();(self.root/'matlab_preferences').mkdir()
        self.session_id='HOST_DECODE_'+uuid.uuid4().hex[:12]
        now=time.monotonic_ns()
        if admission_started_ns is not None and (type(admission_started_ns) is not int or not 0<admission_started_ns<=now):
            raise ValueError('invalid controller admission epoch')
        self.created_ns=now if admission_started_ns is None else admission_started_ns
        self.max_in_flight,self.peak_in_flight=max_in_flight,0
        self.process=self.registry=self.registry_path=None
        self.submitted=0;self.pending=deque();self.rows=[];self.entries=[];self.events=[]
        self.delivery=FrameDelivery()
        self.ready=self.complete=self.closed=self.requested_stop=False
        self.failure_reason=None
        self.stdout=self.stderr=None
        self.specs=[]
        for ordinal in range(self.job_budget):
            output=self.root/f'jobs/JOB_{ordinal:03d}/analysis/split7_2x'
            self.specs.append(dict(ordinal=ordinal,job_id=f'JOB_{ordinal:03d}',
                job_path=str(self.root/f'ipc/JOB_{ordinal:03d}.json'),output=str(output),
                acquisition_id=f'{self.session_id}_J{ordinal:03d}'))
        config=dict(contract='HELIX_ISAC_RUNTIME_WORKER_V1' if self.runtime else 'HELIX_ISAC_STREAM_WORKER_V1',root=str(self.root),
            production_matlab=str(REPO/'matlab'),max_jobs=self.job_budget,expected_jobs=self.specs,
            profiles=[self.profile],job_timeout_seconds=90,ack_timeout_seconds=60,worker_timeout_seconds=600)
        atomic_json(self.root/'WORKER_CONFIG.json',config)
        self.worker=REPO/'matlab/helix_isac_stream_worker.m'
        if self.runtime:
            from .worker_overlay import dynamic_decoder_worker
            self.worker=dynamic_decoder_worker(self.root/'worker_overlay')
        public=Path(self.profile['public_dir'])
        atomic_json(self.root/'SOURCE_IDENTITY.json',dict(worker=descriptor(self.worker),
            dmrs_extractor=descriptor(REPO/'matlab/helix_isac_extract_dmrs.m'),
            backend=descriptor(REPO/'matlab/helix_host_backend.m'),public_phy=descriptor(public/'public_phy.mat'),
            ptrs=descriptor(public/'ptrs.mat'),source_documents=self.documents,
            adapter=descriptor(Path(__file__)),binding_adapter=descriptor(Path(__file__).with_name('decoder_core.py')),
            persistence_adapters={name:descriptor(Path(__file__).parents[1]/name) for name in ['durable_payloads.py','storage.py']}))
        self.writer=PayloadWriter(self.root,anchor=PROJECT/'results')

    @property
    def in_flight(self):
        return len(self.pending)

    @property
    def validated_count(self):return len(self.rows)

    def credit_ack(self,ordinal):return descriptor(self.ack_path(ordinal))

    def archive_path(self,ordinal):return self.root/f'jobs/JOB_{ordinal:03d}/source_archive'
    def done_path(self,ordinal):return self.root/f'ipc/DONE_{ordinal:03d}.json'
    def ack_path(self,ordinal):return self.root/f'ipc/ACK_{ordinal:03d}.json'
    def frame_path(self,frame_id,ordinal):return self.root/f'frames/frame_{frame_id}.jpg'

    def prepare_accept(self,ordinal,entry,row,done_path):pass

    def acknowledgement(self,ordinal,spec,done_path,crc):
        return dict(ordinal=ordinal,job_id=spec['job_id'],done_sha256=sha256(done_path),
            decision='ACCEPT' if crc else 'RECORD_CRC_GAP')

    def write_partial(self):
        atomic_json(self.root/'PARTIAL_RECEIPT.json',dict(status='IN_PROGRESS',completed_jobs=self.rows,
            submitted_jobs=self.submitted,in_flight=self.in_flight,frame_assembly=self.delivery.assembler.stats(),
            source_kind=self.mode,rf_operations=0))

    def record(self,event,**fields):
        self.events.append(dict(event=event,host_monotonic_ns=time.monotonic_ns(),**fields))
        atomic_json(self.root/'CONTROLLER_EVENTS.json',dict(clock='Host monotonic; not RF time',events=self.events))

    def check_stop(self):
        if (self.root/'ABORT.json').exists():
            self.requested_stop=True
            raise DecoderStopped('cooperative abort requested')

    def wait_json(self,path,timeout):
        deadline=time.monotonic()+timeout
        while True:
            self.check_stop()
            if path.exists():return load(path)
            if self.process.poll() is not None:
                raise RuntimeError(f'MATLAB exited {self.process.returncode} before {path.name}')
            if time.monotonic()>=deadline:raise TimeoutError(f'waiting for {path.name}')
            time.sleep(.02)

    def start(self):
        if self.closed or self.process is not None:raise RuntimeError('decoder session already started or closed')
        quote=lambda path:str(path).replace("'","''")
        command=[str(MATLAB),'-batch',f"addpath('{quote(REPO/'matlab')}');addpath('{quote(self.worker.parent)}');{self.worker.stem}('{quote(self.root/'WORKER_CONFIG.json')}');"]
        atomic_json(self.root/'COMMAND.json',dict(argv=command,hardware_accessed=False,rf_operations=0))
        try:
            self.stdout=(self.root/'matlab.stdout').open('xb');self.stderr=(self.root/'matlab.stderr').open('xb')
            # Shared admission lock: stop cannot miss a newly launched child.
            with (PROJECT/'state/runtime/.operation.lock').open('a') as operation:
                fcntl.flock(operation,fcntl.LOCK_EX)
                stop=PROJECT/'state/runtime/STOP_ALL.json'
                if stop.exists() and load(stop).get('requested_host_monotonic_ns',0)>=self.created_ns:
                    self.requested_stop=True
                    raise DecoderStopped('operator stop before decoder admission')
                self.check_stop()
                self.process=subprocess.Popen(command,stdout=self.stdout,stderr=self.stderr,cwd=REPO,
                    env=dict(os.environ,MATLAB_PREFDIR=str(self.root/'matlab_preferences')))
                self.registry=dict(pid=self.process.pid,process_identity=process_identity(self.process.pid),
                    root=str(self.root),kind='MATLAB_SAVED_REPLAY',operation=self.mode,hardware_accessed=False)
                self.registry_path=PROJECT/f'state/runtime/PROCESS_{self.session_id}.json'
                atomic_json(self.registry_path,self.registry);atomic_json(self.root/'PROCESS.json',self.registry)
            if self.wait_json(self.root/'READY.json',120).get('decoder_initializations')!=1:
                raise ValueError('worker did not initialize once')
            self.ready=True
            self.record('READY_OBSERVED',submitted=0,staged_jobs=0)
            return self
        except BaseException as error:
            if not isinstance(error,DecoderStopped):self.failure_reason=f'{type(error).__name__}: {error}'
            self.close()
            raise

    def bind_source(self,ordinal,source):
        upstream={}
        if self.runtime:
            from ..capture.runtime import validate_grid
            from .decoder_core import DecodeSource
            grid=validate_grid(checked(self.documents['runtime_session']),ordinal)
            bound=DecodeSource(grid['capture_id'],grid['source_kind'],grid['raw'],grid['expected_tb_post_decode']['sha256'],
                grid['expected_jpeg_post_decode'],grid['expected_frame_id'],grid['expected_p0_chunk_index'])
            if source!=bound:raise ValueError('runtime source differs from admitted transaction/grid')
            upstream.update(upstream_grid_receipt=grid['grid_receipt'],runtime_transaction=grid['runtime_transaction'])
        elif source!=self.sources[ordinal]:raise ValueError('submission differs from bound source or order')
        if 'stream_plan' in self.documents:
            from ..capture.stream_plan import validate_grid
            grid=validate_grid(checked(self.documents['stream_plan']),ordinal)
            if grid['raw']!=source.raw:raise ValueError('stream raw differs from admitted source')
            upstream['upstream_grid_receipt']=grid['grid_receipt']
        return upstream

    def publish(self,source):
        if not self.ready or self.complete or self.closed:raise RuntimeError('decoder is not accepting jobs')
        self.check_stop()
        if self.in_flight>=self.max_in_flight:raise DecoderBackpressure('decoder in-flight window full')
        if self.submitted>=self.job_budget:raise ValueError('finite source budget exhausted')
        ordinal=self.submitted;upstream=self.bind_source(ordinal,source)
        content=checked(source.raw,size=97440).read_bytes()
        spec=self.specs[ordinal];output=Path(spec['output'])
        archive=self.archive_path(ordinal)
        raw_path=output/'receiver/Grid_0.bin'
        archive_manifest=dict(contract='HELIX_RUN_ARCHIVE_V1',schema_version=6,
            provenance_kind=self.mode,hardware_accessed=False,actual_tx_reservations=0,phy=self.profile['phy'],
            source_capture_id=source.capture_id,source_documents=self.documents,
            inputs=[dict(index=0,attempt_id=spec['acquisition_id'],expected_chunk_index=source.expected_chunk_index,
                raw=dict(path='raw/Packet_0.bin',size_bytes=97440,sha256=source.raw['sha256']))],**upstream)
        self.writer.write([(raw_path,content),(archive/'raw/Packet_0.bin',content),
            (archive/'manifest.json',json_bytes(archive_manifest))],check_stop=self.check_stop)
        if sha256(raw_path)!=source.raw['sha256'] or sha256(archive/'raw/Packet_0.bin')!=source.raw['sha256']:
            raise ValueError('raw identity changed while staging')
        job=dict(contract='HELIX_HOST_JOB_V1',operation='decode',ordinal=ordinal,job_id=spec['job_id'],
            profile_id=self.profile['id'],public_dir=self.profile['public_dir'],phy=self.profile['phy'],
            inputs=[dict(index=0,attempt_id=spec['acquisition_id'],path=str(raw_path),sha256=source.raw['sha256'])],
            output=str(output))
        submitted_ns=time.monotonic_ns()
        self.check_stop();atomic_json(Path(spec['job_path']),job)
        if self.runtime:self.sources.append(deepcopy(source))
        self.pending.append(dict(ordinal=ordinal,source=source,archive=archive,submitted_ns=submitted_ns))
        self.submitted+=1;self.peak_in_flight=max(self.peak_in_flight,self.in_flight)
        self.record('JOB_PUBLISHED',ordinal=ordinal,in_flight=self.in_flight,raw_sha256=source.raw['sha256'])
        return ordinal

    def collect(self,*,wait=True):
        if not self.ready or self.closed:raise RuntimeError('decoder session is not ready')
        self.check_stop()
        if not self.pending:return None
        item=self.pending[0];ordinal=item['ordinal'];source=item['source'];spec=self.specs[ordinal]
        path=self.done_path(ordinal)
        if not wait and not path.exists():
            if self.process.poll() is not None:raise RuntimeError('MATLAB exited with unconsumed jobs')
            return None
        done=self.wait_json(path,120)
        if done.get('status') not in ('JOB_DECODE_PASS','JOB_CRC_FAIL') or \
           done.get('ordinal')!=ordinal or done.get('job_id')!=spec['job_id']:
            raise ValueError('worker job identity/terminal state failed')
        output=Path(spec['output']);backend=load(checked(done['backend_summary']))
        if backend.get('reference_payload_used_for_decoding') is not False:
            raise ValueError('reference payload was used for decoding')
        atomic_json(output/'summary.json',dict(contract='HELIX_ANALYSIS_V1',
            run_manifest_sha256=sha256(item['archive']/'manifest.json'),packets=backend['packets']))
        dmrs=load(checked(done['dmrs_export']))['rows'][0]
        entry=dict(acquisition_id=spec['acquisition_id'],packet_index=0,
            source_capture_id=source.capture_id,source_kind=self.mode,
            raw=descriptor(item['archive']/'raw/Packet_0.bin'),archive_manifest=descriptor(item['archive']/'manifest.json'),
            analysis_summary=descriptor(output/'summary.json'),dmrs_export=done['dmrs_export'],
            dmrs=descriptor(Path(dmrs['product'])),rf_ticks=None,phase_epoch=None)
        observation=read_entry(entry,delivery=self.delivery)
        if observation.crc_pass!=(done['status']=='JOB_DECODE_PASS'):raise ValueError('worker state differs from CRC products')
        if observation.crc_pass and source.expected_tb_sha256 is not None and observation.tb_sha256!=source.expected_tb_sha256:
            raise ValueError('fresh decoded TB differs from post-decode expected identity')
        if observation.jpeg is not None:
            if source.expected_frame_id is not None and observation.frame_id!=source.expected_frame_id:
                raise ValueError('decoded frame ID differs from source binding')
            if source.expected_jpeg is not None and observation.jpeg!=checked(source.expected_jpeg).read_bytes():
                raise ValueError('received JPEG differs from post-decode expected bytes')
            target=self.frame_path(observation.frame_id,ordinal);atomic_bytes(target,observation.jpeg)
            entry.update(jpeg=descriptor(target),frame_sources=list(observation.frame_sources))
        packet=backend['packets'][0]
        worker_products=[done['backend_summary'],done['events'],done['dmrs_export'],descriptor(Path(dmrs['product'])),
            descriptor(output/packet['channel_product']),descriptor(path)]
        if packet.get('decoded_tb'):
            worker_products.append(dict(packet['decoded_tb'],path=str(output/packet['decoded_tb']['path'])))
        self.writer.sync_existing(worker_products,check_stop=self.check_stop)
        row=dict(ordinal=ordinal,decode_job_id=observation.acquisition_id,source_capture_id=source.capture_id,
            raw_sha256=observation.raw_sha256,jpeg_sha256=observation.frame_sha256,tb_sha256=observation.tb_sha256,
            frame_state=observation.frame_state,frame_id=observation.frame_id,
            host_job_to_validated_ms=(time.monotonic_ns()-item['submitted_ns'])/1e6,crc_pass=observation.crc_pass)
        self.prepare_accept(ordinal,entry,row,path)
        self.rows.append(row)
        self.entries.append(entry)
        atomic_json(self.ack_path(ordinal),self.acknowledgement(ordinal,spec,path,observation.crc_pass))
        self.pending.popleft()
        self.record('JOB_VALIDATED_AND_ACKED',ordinal=ordinal,in_flight=self.in_flight,
                    crc_pass=observation.crc_pass,frame_state=observation.frame_state)
        self.write_partial()
        return observation

    def finish(self,*,capture_input=None):
        if not self.ready or self.closed or self.complete:raise RuntimeError('decoder cannot finish in this state')
        self.check_stop()
        if self.submitted!=len(self.sources) or self.pending:raise ValueError('finite jobs remain unsubmitted or unconsumed')
        final_capture=None
        if self.runtime:
            from ..capture.native import validate_input
            if capture_input is None:raise ValueError('runtime finish requires final native capture reconciliation')
            capture=validate_input(Path(capture_input))
            if capture['source_documents'].get('runtime_session')!=self.documents['runtime_session'] or \
               len(capture['inputs'])!=len(self.rows):raise ValueError('runtime final capture belongs to a different session/count')
            run=Path(capture['source_documents']['native_config']['path']).parent
            for ordinal,row in enumerate(self.rows):
                credit=load(run/f'CREDIT_{ordinal}.json')
                if credit.get('decode_job_id')!=row['decode_job_id'] or credit.get('raw_sha256')!=row['raw_sha256'] or \
                   checked(credit['decoder_ack'])!=self.root/f'ipc/ACK_{ordinal:03d}.json':
                    raise ValueError('runtime credit differs from actual decoder ACK')
            final_capture=descriptor(Path(capture_input))
            atomic_json(self.root/'END_INPUT.json',dict(schema='HELIX_DECODER_END_V1',jobs=self.submitted,
                config_sha256=sha256(self.root/'WORKER_CONFIG.json')))
        if 'stream_plan' in self.documents:
            from ..capture.stream_plan import reconcile
            if capture_input is None:raise ValueError('stream finish requires reconciled final native capture')
            reconcile(checked(self.documents['stream_plan']),Path(capture_input))
            from ..capture.stream_plan import validate_plan
            plan=validate_plan(checked(self.documents['stream_plan']))
            run=Path(plan['source_documents']['native_config']['path']).parent
            for ordinal,row in enumerate(self.rows):
                credit=load(run/f'CREDIT_{ordinal}.json')
                if credit.get('decode_job_id')!=row['decode_job_id'] or \
                   credit.get('raw_sha256')!=row['raw_sha256'] or \
                   checked(credit['decoder_ack'])!=self.root/f'ipc/ACK_{ordinal:03d}.json':
                    raise ValueError('stream credit does not bind this controller consumption')
            final_capture=descriptor(Path(capture_input))
        exited=self.wait_json(self.root/'WORKER_EXIT.json',30);self.process.wait(timeout=30)
        if self.process.returncode or exited.get('status')!='COMPLETE' or exited.get('accepted_count')!=len(self.sources):
            raise ValueError('worker consumption/exit proof incomplete')
        self.writer.sync_existing([descriptor(self.root/'WORKER_EXIT.json')],check_stop=self.check_stop)
        manifest=dict(schema='HELIX_REALTIME_REPLAY_V1' if self.mode==SAVED_RF else 'HELIX_DECODED_STREAM_V1',
            mode=self.mode,hardware_accessed=False,rf_operations=0,entries=self.entries)
        if self.mode==SAVED_RF:manifest['historical_result']=self.historical
        elif self.mode==P3_SESSION:manifest.update(**self.documents)
        elif final_capture:
            manifest.update(capture_input=final_capture,**self.documents)
        else:manifest['capture_input']=self.documents['capture_input']
        atomic_json(self.root/'REPLAY_MANIFEST.json',manifest)
        expected={s.expected_frame_id for s in self.sources if s.expected_frame_id is not None}
        completed={x['frame_id'] for x in self.rows if x['frame_state']=='COMPLETE'}
        missing=sorted(expected-completed)
        status='COMPLETE_WITH_CRC_GAPS' if not all(x['crc_pass'] for x in self.rows) else \
            ('COMPLETE_WITH_FRAME_GAPS' if missing else 'PASS')
        self.record('WORKER_COMPLETE',accepted_count=exited['accepted_count'])
        atomic_json(self.root/'DECODE_RECEIPT.json',dict(status=status,scope='fresh persistent MATLAB Host decode',
            source_kind=self.mode,decoder_initializations=1,jobs=len(self.sources),completed_jobs=self.rows,
            distinct_source_captures=len({s.capture_id for s in self.sources}),
            distinct_historical_acquisitions=len({s.capture_id for s in self.sources}) if self.mode==SAVED_RF else 0,
            frame_assembly=self.delivery.assembler.stats(),frame_gaps=list(self.delivery.gaps),
            expected_frame_ids=sorted(expected),missing_frame_ids=missing,
            admission=dict(max_in_flight=self.max_in_flight,peak_in_flight=self.peak_in_flight,
                           raw_staged_after_ready=True,prebound_source_count=0 if self.runtime else len(self.sources),
                           runtime_admitted_source_count=len(self.sources) if self.runtime else 0,job_capacity=self.job_budget),
            controller_events=descriptor(self.root/'CONTROLLER_EVENTS.json'),
            worker_exit=descriptor(self.root/'WORKER_EXIT.json'),source_identity=descriptor(self.root/'SOURCE_IDENTITY.json'),
            reference_payload_used_for_decoding=False,hardware_accessed=False,rf_operations=0))
        self.complete=True
        self.close()
        return self.root/'DECODE_RECEIPT.json'

    def finish_empty(self,*,native_receipt,peer_receipt,encoder_receipt):
        """Normal runtime idle END, with zero RX jobs and no replay/CRC claim."""
        if not self.runtime or not self.ready or self.closed or self.complete or self.sources or self.submitted or self.pending:
            raise ValueError('empty runtime finish requires zero admitted/submitted jobs')
        self.check_stop()
        proof=runtime_empty_proof(self.documents,native_receipt,peer_receipt,encoder_receipt)
        if list((self.root/'ipc').glob('JOB_*.json')) or (self.root/'jobs').exists():raise ValueError('empty runtime decoder has staged jobs')
        atomic_json(self.root/'END_INPUT.json',dict(schema='HELIX_DECODER_END_V1',jobs=0,config_sha256=sha256(self.root/'WORKER_CONFIG.json')))
        exited=self.wait_json(self.root/'WORKER_EXIT.json',30);self.process.wait(timeout=30)
        if self.process.returncode or exited.get('status')!='COMPLETE' or exited.get('accepted_count')!=0 or exited.get('attempt_count')!=0:
            raise ValueError('empty runtime worker did not exit with zero evaluations')
        self.writer.sync_existing([descriptor(self.root/'WORKER_EXIT.json')],check_stop=self.check_stop)
        atomic_json(self.root/'DECODE_RECEIPT.json',dict(status='COMPLETE_NO_INPUTS',source_kind=self.mode,jobs=0,completed_jobs=[],
            crc_evaluated=0,admission=dict(prebound_source_count=0,runtime_admitted_source_count=0,job_capacity=self.job_budget),
            empty_end=proof,
            worker_exit=descriptor(self.root/'WORKER_EXIT.json'),hardware_accessed=False,rf_operations=0))
        self.complete=True;self.close();return self.root/'DECODE_RECEIPT.json'

    def request_stop(self,reason='controller cooperative stop'):
        if self.closed:raise RuntimeError('decoder session closed')
        self.requested_stop=True
        if not (self.root/'ABORT.json').exists():atomic_json(self.root/'ABORT.json',dict(reason=reason))

    def close(self):
        if self.closed:return
        if not self.complete:
            if (self.root/'ABORT.json').exists():self.requested_stop=True
            else:
                atomic_json(self.root/'ABORT.json',dict(reason='controller closed before complete; no further jobs'))
            if self.process and self.process.poll() is None:
                try:self.process.wait(timeout=30)
                except subprocess.TimeoutExpired:pass
            running=bool(self.process and self.process.poll() is None)
            published=sorted(path.name for path in (self.root/'ipc').glob('JOB_*.json'))
            worker_path=self.root/'WORKER_EXIT.json'
            if worker_path.exists():
                worker=load(worker_path)
                if worker.get('status')!='COMPLETE' and worker.get('error_identifier')!='HELIX:Persistent:AbortRequested':
                    self.failure_reason=self.failure_reason or 'MATLAB terminal error: '+str(worker.get('error_identifier','UNKNOWN'))
            atomic_json(self.root/'DECODE_RECEIPT.json',dict(
                status='INTERRUPTED_OR_UNKNOWN' if running else ('STOPPED_BY_REQUEST' if self.requested_stop and not self.failure_reason else 'FAILED'),
                source_kind=self.mode,completed_jobs=self.rows,submitted_jobs=self.submitted,
                unsubmitted_jobs=len(self.sources)-self.submitted,unconsumed_jobs=self.in_flight,
                unadmitted_job_capacity=self.job_budget-len(self.sources) if self.runtime else 0,
                observed_job_files=published,job_publication_uncertain=len(published)!=self.submitted,
                worker_exit=descriptor(worker_path) if worker_path.exists() else None,
                process_still_running=running,failure_reason=self.failure_reason,hardware_accessed=False,rf_operations=0))
        if self.process is not None and self.registry is not None and self.process.poll() is not None:
            publish_terminal(self.registry,self.registry_path,returncode=self.process.returncode)
        for stream in (self.stdout,self.stderr):
            if stream is not None:stream.close()
        self.closed=True

    def __enter__(self):return self.start()

    def __exit__(self,kind,error,traceback):
        if error is not None and not isinstance(error,DecoderStopped):self.failure_reason=f'{kind.__name__}: {error}'
        self.close()
