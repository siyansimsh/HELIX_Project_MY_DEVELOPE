"""Runtime Camera admission to one canonical MATLAB encoder process, Host only."""
import fcntl
import os
from pathlib import Path
import subprocess
import time
import uuid
from .encoded import camera_frame,job_transactions
from ..processes import process_identity,publish_terminal
from ..storage import PROJECT,REPO,atomic_bytes,atomic_json,checked,descriptor,load,sha256,json_bytes
from ..durable_payloads import PayloadWriter
from scripts.helix_host.common import MATLAB
from scripts.helix_host.profiles import validate_plan


class EncoderStopped(RuntimeError):pass
class EncoderBackpressure(RuntimeError):pass
class EncoderBudget(ValueError):pass


def validate_encoded_job(path):
    """Reconstruct a completed runtime job from ingress, IPC and products."""
    receipt=load(path)
    if receipt.get('schema')!='HELIX_RUNTIME_ENCODE_JOB_V1' or receipt.get('status')!='PASS' or \
       receipt.get('hardware_accessed') is not False or receipt.get('rf_operations')!=0:
        raise ValueError('completed Host runtime encoder job required')
    config_path=checked(receipt['worker_config']);config=load(config_path)
    if config.get('contract')!='HELIX_REALTIME_ENCODER_V2':raise ValueError('runtime encoder config required')
    root=Path(config['root']);ordinal=receipt['job']['ordinal'];spec=config['jobs'][ordinal]
    admission_path=checked(receipt['admission']);admission=load(admission_path)
    if admission_path!=Path(spec['admission_path']) or admission.get('schema')!='HELIX_ENCODER_ADMISSION_V1' or \
       admission.get('ordinal')!=ordinal or admission.get('config_sha256')!=receipt['worker_config']['sha256']:
        raise ValueError('encoder admission slot/config identity mismatch')
    job_path=checked(admission['job']);job=load(job_path)
    if job_path!=Path(spec['job_path']) or job.get('output')!=spec['output'] or job.get('operation')!='prepare' or \
       job.get('contract')!='HELIX_HOST_JOB_V1' or job.get('profile_dir')!=config['profile_dir']:
        raise ValueError('canonical encoder job slot differs from admission')
    frame=camera_frame(checked(receipt['job']['frame']['receipt']))
    if len(admission['inputs'])!=len(frame['transport_blocks']) or len(job['inputs'])!=len(admission['inputs']):
        raise ValueError('encoder admitted TB denominator mismatch')
    for index,(original,staged,entry) in enumerate(zip(frame['transport_blocks'],admission['inputs'],job['inputs'])):
        target=root/f'inputs/F{ordinal:03d}/TB_{index:03d}.tb'
        if checked(staged)!=target or entry!={'path':str(target)} or checked(original).read_bytes()!=target.read_bytes():
            raise ValueError('encoder staged input differs from ingress TB')
    done_path=checked(receipt['done']);done=load(done_path)
    ack_path=checked(receipt['ack']);ack=load(ack_path)
    product=Path(done['product'])
    if done_path!=root/f'ipc/DONE_{ordinal:03d}.json' or ack_path!=root/f'ipc/ACK_{ordinal:03d}.json' or \
       done.get('status')!='ENCODE_PASS' or done.get('ordinal')!=ordinal or \
       product!=Path(spec['output'])/'waveforms.json' or sha256(product)!=done['product_sha256'] or \
       ack!=dict(ordinal=ordinal,decision='ACCEPT',done_sha256=receipt['done']['sha256']):
        raise ValueError('encoder DONE/ACK/product identity mismatch')
    waves=[descriptor(checked(x,product.parent,size=97440)) for x in load(product)['items']]
    if receipt['job']['waveforms']!=waves:raise ValueError('encoder job waveform mapping differs from canonical product')
    job_transactions(receipt['job'])
    return receipt


class RuntimeEncoderSession:
    def __init__(self,profile_plan,root,*,max_frames=12,max_tbs=12,admission_started_ns=None,tdm_stream=False,
                 durable_parent=None):
        limit = 1024 if tdm_stream else 12
        if type(max_frames) is not int or not 1<=max_frames<=limit or type(max_tbs) is not int or not 1<=max_tbs<=limit:
            raise ValueError(f"finite runtime encoder budgets must be 1..{limit}")
        self.root=Path(root).resolve();self.profile_path=Path(profile_plan).resolve(strict=True)
        plan=validate_plan(self.profile_path);q=plan['resolved']['phy']
        if (q['modulation'],q['n_re'],q['code_rate_x1024'],q['tbs_bytes'])!=('QPSK',145,490,2688) or \
           plan['resolved']['rf']['center_frequency_mhz']!=4900:raise ValueError('fixed exact4.900 QPSK mainline required')
        if not self.root.is_relative_to((PROJECT/'results').resolve()):raise ValueError('fresh subproject encoder root required')
        self.root.mkdir(parents=True,exist_ok=False)
        for name in ['ipc','matlab_preferences']:(self.root/name).mkdir()
        self.profile=self.profile_path.parent/'profile'
        now=time.monotonic_ns()
        if admission_started_ns is not None and (type(admission_started_ns) is not int or not 0<admission_started_ns<=now):
            raise ValueError('invalid runtime encoder admission epoch')
        self.created_ns=now if admission_started_ns is None else admission_started_ns
        self.max_frames,self.max_tbs=max_frames,max_tbs
        self.rows=[];self.pending=None;self.submitted_tbs=0;self.submitted=0;self.last_frame_id=-1
        self.process=self.registry=self.registry_path=self.stdout=self.stderr=None
        self.ready=self.closed=self.complete=self.requested_stop=self.sealed=False;self.failure_reason=None
        self.sealed_ns=None;self.exit_observed=False
        self.events=[];self.last_admission_sha=''
        self.wrapper=Path(__file__).parent/'matlab/helix_realtime_encode_worker.m'
        config=dict(contract='HELIX_REALTIME_ENCODER_V2',root=str(self.root),production_matlab=str(REPO/'matlab'),
            backend_sha256=sha256(REPO/'matlab/helix_host_backend.m'),profile_dir=str(self.profile),
            profile_artifacts=[descriptor(self.profile/n) for n in ['public_phy.mat','tx_model.mat','phy_contract.json']],
            max_tbs=max_tbs,jobs=[dict(ordinal=i,admission_path=str(self.root/f'ipc/ADMIT_{i:03d}.json'),
                job_path=str(self.root/f'ipc/JOB_{i:03d}.json'),output=str(self.root/f'jobs/JOB_{i:03d}')) for i in range(max_frames)])
        if tdm_stream:
            config["tdm_stream"] = True
        atomic_json(self.root/'WORKER_CONFIG.json',config);self.config_pin=descriptor(self.root/'WORKER_CONFIG.json')
        atomic_json(self.root/'SOURCE_IDENTITY.json',dict(wrapper=descriptor(self.wrapper),
            canonical_backend=descriptor(REPO/'matlab/helix_host_backend.m'),adapter=descriptor(Path(__file__)),
            profile_plan=descriptor(self.profile_path),source_frames_prebound=0,
            persistence_adapters={name:descriptor(Path(__file__).parents[1]/name) for name in ['durable_payloads.py','storage.py']}))
        anchor=PROJECT/'results'
        if durable_parent is not None:
            anchor=durable_parent.root
            if self.root.parent!=anchor or durable_parent.identity(anchor)!=durable_parent.directories[anchor]:
                raise ValueError('encoder generation no longer belongs to its durable parent')
        self.writer=PayloadWriter(self.root,anchor=anchor)

    def check_stop(self):
        marker=PROJECT/'state/runtime/STOP_ALL.json'
        if (self.root/'ABORT.json').exists() or marker.exists() and load(marker).get('requested_host_monotonic_ns',0)>=self.created_ns:
            self.requested_stop=True;raise EncoderStopped('operator cooperative encoder stop')

    def record(self,event,**fields):
        self.events.append(dict(event=event,host_monotonic_ns=time.monotonic_ns(),**fields))
        atomic_json(self.root/'CONTROLLER_EVENTS.json',dict(clock='Host monotonic; not RF time',events=self.events))

    def wait_json(self,path,timeout=120):
        end=time.monotonic()+timeout
        while True:
            self.check_stop()
            if path.exists():return load(path)
            if self.process.poll() is not None:raise RuntimeError('encoder exited before '+path.name)
            if time.monotonic()>=end:raise TimeoutError(path.name)
            time.sleep(.02)

    def start(self):
        if self.process is not None or self.closed:raise RuntimeError('encoder already started or closed')
        quote=lambda p:str(p).replace("'","''")
        command=[str(MATLAB),'-batch',f"addpath('{quote(REPO/'matlab')}');addpath('{quote(self.wrapper.parent)}');helix_realtime_encode_worker('{quote(self.root/'WORKER_CONFIG.json')}');"]
        atomic_json(self.root/'COMMAND.json',dict(argv=command,hardware_accessed=False,rf_operations=0))
        try:
            self.stdout=(self.root/'matlab.stdout').open('xb');self.stderr=(self.root/'matlab.stderr').open('xb')
            with (PROJECT/'state/runtime/.operation.lock').open('a') as operation:
                fcntl.flock(operation,fcntl.LOCK_EX);self.check_stop()
                self.process=subprocess.Popen(command,stdout=self.stdout,stderr=self.stderr,cwd=REPO,
                    env=dict(os.environ,MATLAB_PREFDIR=str(self.root/'matlab_preferences')))
                self.registry=dict(pid=self.process.pid,process_identity=process_identity(self.process.pid),kind='MATLAB_SAVED_REPLAY',
                    root=str(self.root),operation='CAMERA_RUNTIME_HOST_ENCODING',hardware_accessed=False)
                self.registry_path=PROJECT/f'state/runtime/PROCESS_ENCODER_{uuid.uuid4().hex[:12]}.json'
                atomic_json(self.registry_path,self.registry);atomic_json(self.root/'PROCESS.json',self.registry)
            if self.wait_json(self.root/'READY.json').get('worker_initializations')!=1:raise ValueError('encoder READY failed')
            self.ready=True;self.record('READY_OBSERVED',submitted=0,source_frames_prebound=0);return self
        except BaseException as error:
            if not isinstance(error,EncoderStopped):self.failure_reason=f'{type(error).__name__}: {error}'
            self.close();raise

    def publish(self,frame_path):
        if not self.ready or self.closed or self.complete or self.sealed:raise RuntimeError('encoder is not accepting Camera jobs')
        self.check_stop()
        if self.pending is not None:raise EncoderBackpressure('encoder one-frame in-flight window full')
        hint=load(Path(frame_path))
        if hint.get('schema')=='HELIX_CAMERA_FRAME_V1' and hint.get('rf_transmitted') is False and \
           isinstance(hint.get('transport_blocks'),list) and len(hint['transport_blocks'])>self.max_tbs-self.submitted_tbs:
            raise EncoderBudget('whole Camera frame exceeds remaining finite encoder budget; no partial admission')
        frame=camera_frame(Path(frame_path));count=len(frame['transport_blocks'])
        if self.submitted>=self.max_frames or self.submitted_tbs+count>self.max_tbs:
            raise EncoderBudget('whole Camera frame exceeds remaining finite encoder budget; no partial admission')
        if frame['frame_id']<=self.last_frame_id:raise ValueError('Camera wire frame ID must increase')
        ordinal=self.submitted;spec=load(self.root/'WORKER_CONFIG.json')['jobs'][ordinal]
        staged=[]
        for index,original in enumerate(frame['transport_blocks']):
            target=self.root/f'inputs/F{ordinal:03d}/TB_{index:03d}.tb'
            staged.append((target,checked(original,size=2688).read_bytes()))
        Path(spec['output']).mkdir(parents=True,exist_ok=False)
        job=dict(contract='HELIX_HOST_JOB_V1',operation='prepare',profile_dir=str(self.profile),
            inputs=[dict(path=str(path)) for path,_ in staged],output=spec['output'])
        self.writer.write(staged+[(Path(spec['job_path']),json_bytes(job))],check_stop=self.check_stop)
        inputs=[descriptor(path) for path,_ in staged]
        admission=dict(schema='HELIX_ENCODER_ADMISSION_V1',ordinal=ordinal,config_sha256=self.config_pin['sha256'],
            job=descriptor(Path(spec['job_path'])),inputs=inputs)
        self.check_stop();atomic_json(Path(spec['admission_path']),admission)
        self.pending=dict(ordinal=ordinal,spec=spec,frame=dict(receipt=descriptor(Path(frame_path)),
            frame_id=frame['frame_id'],source_id=frame['source_id'],jpeg_sha256=frame['jpeg_sha256']),
            started_ns=time.monotonic_ns())
        self.last_admission_sha=sha256(Path(spec['admission_path']));self.last_frame_id=frame['frame_id']
        self.submitted+=1;self.submitted_tbs+=count
        self.record('CAMERA_JOB_PUBLISHED',ordinal=ordinal,frame_id=frame['frame_id'],tb_count=count)

    def collect(self,*,wait=True):
        if not self.ready or self.closed:raise RuntimeError('encoder not ready')
        self.check_stop()
        if self.pending is None:return None
        item=self.pending;ordinal=item['ordinal'];done_path=self.root/f'ipc/DONE_{ordinal:03d}.json'
        if not wait and not done_path.exists():
            if self.process.poll() is not None:raise RuntimeError('encoder exited with pending job')
            return None
        done=self.wait_json(done_path);product=Path(done['product'])
        if done.get('status')!='ENCODE_PASS' or done.get('ordinal')!=ordinal or \
           product!=Path(item['spec']['output'])/'waveforms.json' or sha256(product)!=done['product_sha256']:
            raise ValueError('encoder completion identity failed')
        waves=[descriptor(checked(x,product.parent,size=97440)) for x in load(product)['items']]
        row=dict(ordinal=ordinal,frame=item['frame'],waveforms=waves,canonical_encode_ms=done['canonical_encode_ms'],
            host_job_to_verified_ms=(time.monotonic_ns()-item['started_ns'])/1e6)
        job_transactions(row)
        self.writer.sync_existing(waves+[descriptor(product),descriptor(done_path)],check_stop=self.check_stop)
        ack_path=self.root/f'ipc/ACK_{ordinal:03d}.json'
        atomic_json(ack_path,dict(ordinal=ordinal,decision='ACCEPT',done_sha256=sha256(done_path)))
        target=self.root/f'ENCODE_JOB_{ordinal:03d}.json'
        atomic_json(target,dict(schema='HELIX_RUNTIME_ENCODE_JOB_V1',status='PASS',job=row,worker_config=self.config_pin,
            admission=descriptor(Path(item['spec']['admission_path'])),done=descriptor(done_path),ack=descriptor(ack_path),
            hardware_accessed=False,rf_operations=0))
        validate_encoded_job(target)
        self.rows.append(row);self.pending=None
        self.record('CAMERA_JOB_VALIDATED_AND_ACKED',ordinal=ordinal,frame_id=row['frame']['frame_id'])
        return target

    def seal(self):
        """End admissions immediately; draining other owners does not wait for MATLAB exit."""
        if not self.ready or self.closed or self.complete or self.pending is not None or self.sealed:
            raise RuntimeError('encoder cannot seal in this state')
        self.check_stop()
        atomic_json(self.root/'END_INPUT.json',dict(schema='HELIX_ENCODER_END_V1',jobs=self.submitted,
            config_sha256=self.config_pin['sha256'],last_admission_sha256=self.last_admission_sha))
        self.sealed=True;self.sealed_ns=time.monotonic_ns()
        self.record('END_INPUT_PUBLISHED',jobs=self.submitted)

    def collect_finish(self):
        """Poll completion without blocking; success still requires an actual OS exit."""
        if not self.ready or self.closed or self.complete or not self.sealed:raise RuntimeError('encoder is not draining')
        self.check_stop()
        path=self.root/'WORKER_EXIT.json';exited=load(path) if path.exists() else None
        if exited is not None and not self.exit_observed:
            self.exit_observed=True;self.record('WORKER_EXIT_OBSERVED',accepted_count=exited.get('accepted_count'))
        if exited is not None and (exited.get('status')!='COMPLETE' or exited.get('accepted_count')!=self.submitted):
            raise ValueError('runtime encoder consumption/exit incomplete')
        if self.process.poll() is None:
            if time.monotonic_ns()-self.sealed_ns>=30_000_000_000:raise TimeoutError('encoder normal exit after END_INPUT')
            return None
        if exited is None:raise RuntimeError('encoder exited before WORKER_EXIT.json')
        if self.process.returncode or exited.get('status')!='COMPLETE' or exited.get('accepted_count')!=self.submitted:
            raise ValueError('runtime encoder consumption/exit incomplete')
        self.writer.sync_existing([descriptor(path)],check_stop=self.check_stop)
        self.record('WORKER_COMPLETE',accepted_count=self.submitted,seal_to_terminal_ms=(time.monotonic_ns()-self.sealed_ns)/1e6)
        atomic_json(self.root/'ENCODE_RECEIPT.json',dict(status='PASS' if self.rows else 'COMPLETE_NO_INPUTS',
            scope='runtime Camera ingress to canonical encoder; Host only',worker_initializations=1,jobs=self.rows,
            worker_exit=descriptor(self.root/'WORKER_EXIT.json'),worker_config=self.config_pin,
            admission=dict(source_frames_prebound=0,max_frames=self.max_frames,max_tbs=self.max_tbs,
                admitted_tbs=self.submitted_tbs,max_in_flight_frames=1),hardware_accessed=False,rf_operations=0))
        self.complete=True;self.close();return self.root/'ENCODE_RECEIPT.json'

    def finish(self):
        """Serial callers retain the original blocking completion interface."""
        if not self.sealed:self.seal()
        while True:
            receipt=self.collect_finish()
            if receipt is not None:return receipt
            time.sleep(.02)

    def close(self):
        if self.closed:return
        if not self.complete:
            if (self.root/'ABORT.json').exists():self.requested_stop=True
            else:atomic_json(self.root/'ABORT.json',dict(reason='runtime encoder controller closing'))
            if self.process and self.process.poll() is None:
                try:self.process.wait(timeout=30)
                except subprocess.TimeoutExpired:pass
            running=bool(self.process and self.process.poll() is None)
            exit_path=self.root/'WORKER_EXIT.json'
            if exit_path.exists():
                error=load(exit_path).get('error_identifier')
                if error and error!='HELIX:Encoder:AbortRequested':self.failure_reason=self.failure_reason or 'MATLAB terminal error: '+error
            atomic_json(self.root/'ENCODE_RECEIPT.json',dict(status='INTERRUPTED_OR_UNKNOWN' if running else
                ('STOPPED_BY_REQUEST' if self.requested_stop and not self.failure_reason else 'FAILED'),
                jobs=self.rows,submitted_jobs=self.submitted,unconsumed_jobs=int(self.pending is not None),
                unadmitted_frame_capacity=self.max_frames-self.submitted,admitted_tbs=self.submitted_tbs,
                failure_reason=self.failure_reason,process_still_running=running,hardware_accessed=False,rf_operations=0))
        if self.process is not None and self.registry is not None and self.process.poll() is not None:
            publish_terminal(self.registry,self.registry_path,returncode=self.process.returncode)
        for stream in [self.stdout,self.stderr]:
            if stream is not None:stream.close()
        self.closed=True
