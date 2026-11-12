"""Browser-independent finite Camera service. Native endpoint is synthetic loopback only."""
import fcntl
import math
import os
from pathlib import Path
import ssl
import subprocess
import threading
import time
import uuid
from .live_dashboard import DashboardService
from .stage_timing import StageTiming
from ..capture.contracts import SYNTHETIC_UDP
from ..capture.runtime import create_session,RuntimeLedger,validate_grid,finalize_capture
from ..capture.synthetic_peer import ProtocolPeer
from ..communication.encoder_session import RuntimeEncoderSession,EncoderStopped,EncoderBudget
from ..communication.decoder_core import DecodeSource
from ..communication.decoder_session import FiniteDecoderSession,DecoderStopped
from ..communication.rolling_decoder import RollingDecoderSession,DecoderBackpressure
from ..processes import process_identity,publish_terminal
from ..storage import PROJECT,REPO,atomic_bytes,atomic_json,checked,descriptor,load,sha256
from ..checkpoint import source_identity
from scripts.helix_host.profiles import validate_plan

STATUS_FLUSH_SECONDS=5.0

def service_config(root,profile_plan,binary,*,max_frames=12,max_tbs=12,duration=150,idle=45,
                   bind='127.0.0.1',port=0,cert=None,key=None,allowed_hosts=None,admission_started_ns=None,decoder_mode='rolling'):
    """Read-only preflight; no worker, listener or output is created here."""
    now=time.monotonic_ns()
    if admission_started_ns is not None and (type(admission_started_ns) is not int or not 0<admission_started_ns<=now):
        raise ValueError('invalid service admission epoch')
    epoch=now if admission_started_ns is None else admission_started_ns
    if decoder_mode not in ('rolling','finite'):raise ValueError('decoder mode must be rolling or finite')
    root=Path(root).resolve();profile_plan=Path(profile_plan).resolve(strict=True);binary=Path(binary).resolve(strict=True)
    if not root.is_relative_to((PROJECT/'results').resolve()):raise ValueError('fresh subproject results root required')
    if type(max_frames) is not int or not 1<=max_frames<=12 or type(max_tbs) is not int or not 1<=max_tbs<=12:
        raise ValueError('finite Camera/TB capacities must be 1..12')
    if not math.isfinite(duration) or not math.isfinite(idle) or not 5<=idle<=60 or not idle<=duration<=240:
        raise ValueError('idle must be 5..60s and active duration idle..240s')
    if type(port) is not int or port!=0 and not 1024<port<=65535:raise ValueError('service port must be 0 or 1025..65535')
    if bool(cert)!=bool(key) or bind not in ('127.0.0.1','localhost') and not cert:
        raise ValueError('LAN requires HTTPS; certificate and key must be provided together')
    if cert:
        cert,key=Path(cert).resolve(strict=True),Path(key).resolve(strict=True)
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(cert,key)
    plan=validate_plan(profile_plan);phy=plan['resolved']['phy']
    if (phy['modulation'],phy['n_re'],phy['code_rate_x1024'],phy['tbs_bytes'])!=('QPSK',145,490,2688) or \
       plan['resolved']['rf']['center_frequency_mhz']!=4900:raise ValueError('fixed exact4.900 QPSK profile required')
    build_path=binary.parent/'BUILD_RECEIPT.json';build=load(build_path)
    if build.get('status')!='PASS' or build.get('binary')!=descriptor(binary) or \
       not {'DYNAMIC_TX_JOBS_V1','CREDIT_WINDOW_V1'}.issubset(build.get('native_features',[])):
        raise ValueError('explicit runtime-capable native build required')
    checked(build['compiled_main'])
    return dict(schema='HELIX_RUNTIME_SERVICE_CONFIG_V1',mode=SYNTHETIC_UDP,root=str(root),
        session_id='RUNTIME_'+uuid.uuid4().hex[:16],admission_started_ns=epoch,
        profile_plan=descriptor(profile_plan),binary=descriptor(binary),build_receipt=descriptor(build_path),
        max_frames=max_frames,max_tbs=max_tbs,duration_seconds=float(duration),idle_seconds=float(idle),decoder_mode=decoder_mode,
        bind=bind,port=port,certificate=descriptor(cert) if cert else None,key_path=str(key) if key else None,
        allowed_hosts=list(allowed_hosts or []),source_sha256=source_identity(),hardware_accessed=False,rf_operations=0)


class RuntimeCoordinator:
    def __init__(self,config,*,checkpoint_callback=None):
        if config.get('schema')!='HELIX_RUNTIME_SERVICE_CONFIG_V1' or config.get('mode')!=SYNTHETIC_UDP:
            raise ValueError('only explicit Host synthetic runtime service is enabled')
        self.config=config;self.root=Path(config['root']).resolve();self.epoch=config['admission_started_ns']
        if not self.root.is_relative_to((PROJECT/'results').resolve()) or not self.root.is_dir():raise ValueError('reserved service root required')
        self.profile_path=checked(config['profile_plan']);self.binary=checked(config['binary']);checked(config['build_receipt'])
        for name,digest in config['source_sha256'].items():
            if sha256(REPO/name)!=digest:raise ValueError('service launch source changed: '+name)
        self.run_root=self.root/'success';self.run_root.mkdir(exist_ok=False)
        self.encoder=self.decoder=self.dashboard=self.child=self.peer=self.ledger=None
        self.native_record=self.native_registry=None;self.streams=[]
        self.events=[];self.first_onload=None;self.failure=None;self.cleanup_errors=[]
        self.stopped=self.sealed=self.completed=False;self.input_rejection=None
        self.phase='STARTING';self.cancel=threading.Event();self.watch_done=threading.Event();self.watch=None
        self.ready_ns=None;self.ready_event=threading.Event();self.complete_event=threading.Event()
        self.stop_reason=None;self.peer_closed=False;self.closed=False
        self.checkpoint_callback=checkpoint_callback
        self.timing=StageTiming()
        archives=[]
        for name,digest in config['source_sha256'].items():
            if not name.startswith('HELIX_REALTIME_SISO_ISAC/'):continue
            origin=REPO/name;target=self.root/'source_archive'/origin.relative_to(PROJECT)
            atomic_bytes(target,origin.read_bytes());archives.append(dict(original=descriptor(origin),archive=descriptor(target)))
        atomic_json(self.root/'SOURCE_ARCHIVE.json',dict(scope='executed subproject sources; shared sources pinned by config/build',files=archives))
        atomic_bytes(self.root/'EXECUTED_COORDINATOR.py',Path(__file__).read_bytes())

    def request_stop(self,reason='cooperative service stop'):
        self.stop_reason=reason;self.cancel.set()

    def _stop_requested(self):
        marker=PROJECT/'state/runtime/STOP_ALL.json'
        return self.cancel.is_set() or (self.root/'STOP_REQUEST.json').exists() or \
            marker.exists() and load(marker).get('requested_host_monotonic_ns',0)>=self.epoch or \
            bool(self.dashboard and self.dashboard.pipeline.stop_event.is_set())

    def check_stop(self):
        if self._stop_requested():self.stopped=True;raise DecoderStopped(self.stop_reason or 'cooperative runtime service stop')

    def _watch_stop(self):
        while not self.watch_done.wait(.05):
            try:
                if not self._stop_requested():continue
                self.cancel.set()
                for owner in [self.encoder,self.decoder]:
                    if owner is not None and not owner.closed and not (owner.root/'ABORT.json').exists():
                        atomic_json(owner.root/'ABORT.json',dict(reason='runtime service cooperative stop'))
                if self.child is not None and self.child.poll() is None and not (self.run_root/'STOP_REQUEST.json').exists():
                    atomic_json(self.run_root/'STOP_REQUEST.json',dict(reason='runtime service cooperative stop'))
            except Exception as error:
                self.cleanup_errors.append('stop watcher: '+str(error));self.cancel.set();return

    def note(self,event,**fields):
        self.events.append(dict(event=event,host_monotonic_ns=time.monotonic_ns(),**fields))
        atomic_json(self.root/'RUNTIME_EVENTS.json',dict(clock='Host monotonic; camera/browser/RF clocks separate',events=self.events))

    def status(self):
        return dict(phase=self.phase,input_sealed=self.sealed,
            encoded_frames=self.encoder.submitted if self.encoder else 0,tx_grids_admitted=self.ledger.count if self.ledger else 0,
            submitted=self.decoder.submitted if self.decoder else 0,validated=self.decoder.validated_count if self.decoder else 0,
            remaining_active_seconds=max(0,self.config['duration_seconds']-(time.monotonic_ns()-self.ready_ns)/1e9) if self.ready_ns else None,
            failure=self.failure,hardware_accessed=False,rf_operations=0)

    def persist(self,phase=None,terminal=False):
        changed=phase is not None and phase!=self.phase
        if phase:self.phase=phase
        runtime=self.status()
        if self.dashboard:
            with self.dashboard.pipeline.lock:self.dashboard.pipeline.runtime_status=runtime
            if not self.dashboard.closed:self.dashboard.pipeline.persist()
        atomic_json(self.root/'SESSION.json',dict(schema='HELIX_RUNTIME_SERVICE_SESSION_V1',session_id=self.config['session_id'],
            mode=SYNTHETIC_UDP,status=self.phase if not terminal else ('INTERRUPTED_OR_UNKNOWN' if self._unknown() else 'STOPPED'),
            runtime=runtime,url=self.dashboard.origin+'/' if self.dashboard else None,
            credentials_file=str(self.root/'dashboard/CREDENTIALS.json'),pid=os.getpid(),
            process_identity=process_identity(os.getpid()),hardware_accessed=False,rf_operations=0,
            result=self._result_status() if terminal else None))
        if changed and self.checkpoint_callback:self.timing.call('checkpoint',self.checkpoint_callback)
        atomic_json(self.root/'HOST_STAGE_TIMING.json',self.timing.snapshot())

    def observe_display(self,event):
        if self.child is not None and self.child.poll() is None and self.first_onload is None:
            missing=[i for i in range(self.config['max_tbs']) if not (self.run_root/f'native_run/Grid_{i}.json').exists()]
            if missing:
                self.first_onload=dict(event=event,native_identity=self.native_record['process_identity'],native_observed_running=True,
                    unpublished_grid_ordinals=missing,acquisition_not_waiting_for_browser=True)
                atomic_json(self.root/'FIRST_BROWSER_ONLOAD_BEFORE_FINAL_CAPTURE.json',self.first_onload)

    def prepare(self):
        self.check_stop();self.persist('ENCODER_PREPARING')
        self.encoder=RuntimeEncoderSession(self.profile_path,self.root/'encoder',max_frames=self.config['max_frames'],
            max_tbs=self.config['max_tbs'],admission_started_ns=self.epoch)
        self.peer=ProtocolPeer(self.run_root,scenario='success');self.peer.__enter__()
        profile=load(self.profile_path)
        native_config=dict(mode='SYNTHETIC_UDP_LOOPBACK_ONLY',peer_ip='127.0.0.1',max_seconds=math.ceil(self.config['duration_seconds'])+30,
            data_port=self.peer.ports['data'],control_port=self.peer.ports['control'],metadata_port=self.peer.ports['metadata'],
            priming=descriptor(checked(profile['resolved']['artifacts']['canonical_waveform.bin'],self.profile_path.parent,size=97440)),
            ssb=descriptor(checked(profile['resolved']['artifacts']['ssb.txt'],self.profile_path.parent)),
            runtime_jobs=dict(max_grids=self.config['max_tbs'],timeout_ms=int((self.config['idle_seconds']+30)*1000)),
            credits=dict(window=2,timeout_ms=30000))
        atomic_json(self.run_root/'CONFIG.json',native_config)
        session=create_session(self.run_root/'CONFIG.json',self.profile_path,self.binary,self.encoder.root/'WORKER_CONFIG.json',self.root/'RUNTIME_SESSION.json')
        self.ledger=RuntimeLedger(self.root/'RUNTIME_SESSION.json')
        if self.config.get('decoder_mode','finite')=='rolling':
            self.decoder=RollingDecoderSession.from_runtime(self.root/'RUNTIME_SESSION.json',self.root/'decoder',admission_started_ns=self.epoch)
        else:
            self.decoder=FiniteDecoderSession([],session['profile'],self.root/'decoder',
                documents=dict(runtime_session=descriptor(self.root/'RUNTIME_SESSION.json')),admission_started_ns=self.epoch)
        self.watch=threading.Thread(target=self._watch_stop,name='isac-runtime-stop',daemon=True);self.watch.start()
        self.persist('ENCODER_STARTING');self.encoder.start();self.check_stop()
        self.persist('DECODER_STARTING');self.decoder.start();self.check_stop()
        self.persist('NATIVE_STARTING')
        self.streams=[(self.run_root/'native.stdout').open('xb'),(self.run_root/'native.stderr').open('xb')]
        with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX);self.check_stop()
            self.child=subprocess.Popen([str(self.binary),'--loopback-session',str(self.run_root/'CONFIG.json')],
                stdout=self.streams[0],stderr=self.streams[1])
            self.native_record=dict(pid=self.child.pid,process_identity=process_identity(self.child.pid),root=str(self.run_root),
                kind='NATIVE_LOOPBACK',hardware_accessed=False)
            self.native_registry=PROJECT/f'state/runtime/PROCESS_NATIVE_{self.child.pid}.json'
            atomic_json(self.native_registry,self.native_record);atomic_json(self.run_root/'PROCESS.json',self.native_record)
        end=time.monotonic()+15
        while not any(load(x).get('event')=='RUNTIME_JOB_WAIT' for x in (self.run_root/'native_run').glob('EVENT_*.json')):
            self.check_stop()
            if self.child.poll() is not None:raise RuntimeError('native exited before runtime readiness')
            if time.monotonic()>=end:raise TimeoutError('native runtime readiness')
            time.sleep(.01)
        if list(self.run_root.glob('TX_*.json')) or list((self.run_root/'native_run').glob('Grid_*.bin')):
            raise ValueError('runtime inputs unexpectedly prebound')
        self.dashboard=DashboardService(self.root/'dashboard',mode=SYNTHETIC_UDP,on_display=self.observe_display,
            bind=self.config['bind'],port=self.config['port'],cert=checked(self.config['certificate']) if self.config['certificate'] else None,
            key=self.config['key_path'],allowed_hosts=self.config['allowed_hosts'],session_id=self.config['session_id'])
        self.dashboard.pipeline.camera.connect_host_loopback()
        self.ready_ns=time.monotonic_ns()
        self.note('SERVICE_READY_NO_CAMERA_OR_MEASURED_TX',encoder_ready=True,decoder_ready=True,native_ready=True,
            browser_required=False,prebound_camera_frames=0,prebound_tx_waveforms=0,native_identity=self.native_record['process_identity'])
        self.dashboard.start();self.persist('READY');self.ready_event.set()

    def step(self,on_observation=None):
        self.check_stop();self.encoder.check_stop();self.decoder.check_stop()
        if self.child.poll() is not None:
            terminal=load(self.run_root/'native_run/NATIVE_RECEIPT.json')
            if self.child.returncode or terminal['status']!='COMPLETE':raise RuntimeError('native terminal fault: '+str(terminal))
        progress=False
        encoded=self.timing.call('encoder.collect',lambda:self.encoder.collect(wait=False),ordinal=self.encoder.submitted-1) if not self.sealed else None
        if encoded is not None:
            self.timing.call('ledger.publish_frame',lambda:self.ledger.publish_frame(encoded),ordinal=self.encoder.submitted-1)
            self.note('RUNTIME_FRAME_ADMITTED',encoder_job=descriptor(encoded),grids_admitted=self.ledger.count);progress=True
        if not self.sealed and self.encoder.pending is None:
            latest=self.dashboard.pipeline.camera.status()['latest']
            last=latest['host_received_monotonic_ns'] if latest else self.ready_ns
            idle=(time.monotonic_ns()-last)/1e9>=self.config['idle_seconds']
            if self.encoder.submitted>=self.config['max_frames'] or self.encoder.submitted_tbs>=self.config['max_tbs'] or self.input_rejection or idle:
                self.timing.call('encoder.seal',self.encoder.seal);self.ledger.seal();self.sealed=True;self.dashboard.pipeline.camera.seal_host_input()
                self.note('RUNTIME_INPUT_SEALED',frames=self.encoder.submitted,grids=self.ledger.count,reason='idle' if idle else 'finite budget')
                self.persist('DRAINING')
            elif self.ledger.count-self.decoder.validated_count<2:
                frame=self.dashboard.pipeline.camera.take_pending()
                if frame is not None:
                    try:self.timing.call('encoder.publish',lambda:self.encoder.publish(frame),ordinal=self.encoder.submitted)
                    except EncoderBudget as error:
                        self.input_rejection=dict(frame=descriptor(frame),reason=str(error));atomic_json(self.root/'WHOLE_FRAME_BUDGET_REJECTION.json',self.input_rejection)
                    progress=True
        if self.sealed and not self.encoder.complete:
            if self.timing.call('encoder.collect_finish',self.encoder.collect_finish) is not None:
                self.note('ENCODER_PROCESS_TERMINAL');progress=True
        ordinal=self.decoder.submitted
        if ordinal<self.ledger.count and self.decoder.in_flight<2 and (self.run_root/f'native_run/Grid_{ordinal}.json').exists():
            item=self.timing.call('runtime.validate_grid',lambda:validate_grid(self.root/'RUNTIME_SESSION.json',ordinal),ordinal=ordinal)
            try:
                self.timing.call('decoder.publish',lambda:self.decoder.publish(DecodeSource(item['capture_id'],item['source_kind'],item['raw'],item['expected_tb_post_decode']['sha256'],
                    item['expected_jpeg_post_decode'],item['expected_frame_id'],item['expected_p0_chunk_index'])),ordinal=ordinal);progress=True
            except DecoderBackpressure:pass
        observation=self.timing.call('decoder.collect',lambda:self.decoder.collect(wait=False),ordinal=self.decoder.validated_count)
        if observation is not None:
            ordinal=self.decoder.validated_count-1;self.dashboard.submit(observation);progress=True
            self.note('RX_GRID_VALIDATED',ordinal=ordinal,frame_id=observation.frame_id,frame_state=observation.frame_state)
            if on_observation:on_observation(observation)
            self.check_stop()
            self.timing.call('native.credit',lambda:atomic_json(self.run_root/f'CREDIT_{ordinal}.json',dict(schema='HELIX_NATIVE_CREDIT_V1',ordinal=ordinal,decision='CONSUMED',
                config_sha256=descriptor(self.run_root/'CONFIG.json')['sha256'],raw_sha256=observation.raw_sha256,
                decode_job_id=observation.acquisition_id,decoder_ack=self.decoder.credit_ack(ordinal))),ordinal=ordinal)
        return progress

    def stop_native(self):
        if self.child is None:return
        if self.child.poll() is None:
            if not (self.run_root/'STOP_REQUEST.json').exists():atomic_json(self.run_root/'STOP_REQUEST.json',dict(reason='coordinator cleanup'))
            try:self.child.wait(timeout=10)
            except subprocess.TimeoutExpired:return
        publish_terminal(self.native_record,self.native_registry,returncode=self.child.returncode)

    def finish_capture(self):
        end=time.monotonic()+10
        while self.child.poll() is None:
            self.check_stop()
            if time.monotonic()>=end:raise TimeoutError('native normal completion')
            time.sleep(.01)
        self.stop_native()
        end=time.monotonic()+1
        while self.peer.rx_enabled and time.monotonic()<end:time.sleep(.005)
        if self.peer.rx_enabled or self.peer.error:raise RuntimeError('synthetic peer cleanup/error: '+str(self.peer.error))
        self.peer.__exit__(None,None,None);self.peer_closed=True
        if self.ledger.count:
            self.timing.call('runtime.finalize_capture',lambda:finalize_capture(self.root/'RUNTIME_SESSION.json',self.run_root/'native_run/NATIVE_RECEIPT.json',self.run_root/'EMULATOR_RECEIPT.json',
                self.root/'encoder/ENCODE_RECEIPT.json',self.root/'CAPTURE_INPUT.json'))
            self.timing.call('decoder.finish',lambda:self.decoder.finish(capture_input=self.root/'CAPTURE_INPUT.json'))
        else:
            self.decoder.finish_empty(native_receipt=self.run_root/'native_run/NATIVE_RECEIPT.json',
                peer_receipt=self.run_root/'EMULATOR_RECEIPT.json',encoder_receipt=self.root/'encoder/ENCODE_RECEIPT.json')
        self.completed=True;self.persist('MONITORING');self.complete_event.set()

    def _unknown(self):
        return bool(self.cleanup_errors) or any(o is not None and o.process is not None and o.process.poll() is None for o in [self.encoder,self.decoder]) or \
            bool(self.child and self.child.poll() is None) or bool(self.peer and (self.peer.thread.is_alive() or self.peer.rx_enabled)) or \
            bool(self.dashboard and (not self.dashboard.closed or self.dashboard.thread and self.dashboard.thread.is_alive())) or \
            bool(self.decoder and getattr(self.decoder,'log',None) and self.decoder.log.thread.is_alive())

    def _result_status(self):
        if self._unknown():return 'INTERRUPTED_OR_UNKNOWN'
        if self.failure or self.cleanup_errors:return 'FAILED'
        if not self.completed:return 'STOPPED_BY_REQUEST' if self.stopped else 'FAILED'
        if not self.decoder.rows:return 'COMPLETE_NO_INPUTS'
        decoded=load(self.decoder.root/'DECODE_RECEIPT.json')
        if decoded.get('status')!='PASS':return decoded['status']
        complete=[r['frame_id'] for r in self.decoder.rows if r['frame_state']=='COMPLETE']
        reports={e['frame_id'] for e in self.dashboard.pipeline.display_events}
        return 'PASS_WITH_DISPLAY_SKIPS' if any(i not in reports for i in complete) else 'PASS'

    def close(self):
        if self.closed:return
        if self.stopped:
            for owner in [self.encoder,self.decoder]:
                if owner is not None and not owner.closed and not owner.complete:owner.requested_stop=True
        for name,action in [('native',self.stop_native),('encoder',self.encoder.close if self.encoder else lambda:None),
                            ('decoder',self.decoder.close if self.decoder else lambda:None)]:
            try:action()
            except Exception as error:self.cleanup_errors.append(name+': '+str(error))
        # Native cleanup must precede shutting down its control peer.
        if self.peer and not self.peer_closed:
            end=time.monotonic()+1
            while self.peer.rx_enabled and self.child is not None and self.child.poll() is not None and time.monotonic()<end:time.sleep(.005)
            try:self.peer.__exit__(None,None,None);self.peer_closed=True
            except Exception as error:self.cleanup_errors.append('peer: '+str(error))
        if self.child and (self.run_root/'native_run/NATIVE_RECEIPT.json').exists():
            n=load(self.run_root/'native_run/NATIVE_RECEIPT.json')
            if n.get('first_error'):self.failure=self.failure or 'native: '+n['first_error']
            if n.get('cleanup_error'):self.cleanup_errors.append('native cleanup: '+n['cleanup_error'])
        for owner in [self.encoder,self.decoder]:
            if owner and owner.failure_reason:self.failure=self.failure or owner.failure_reason
        if self.dashboard:
            if self.dashboard.pipeline.errors:self.failure=self.failure or 'pipeline fault: '+str(self.dashboard.pipeline.errors)
            try:self.dashboard.close()
            except Exception as error:self.cleanup_errors.append('Dashboard: '+str(error))
        self.watch_done.set()
        if self.watch:self.watch.join(timeout=2)
        if self.watch and self.watch.is_alive():self.cleanup_errors.append('stop watcher still alive')
        for stream in self.streams:stream.close()
        self.closed=True
        decoded=[r['frame_id'] for r in self.decoder.rows if r['frame_state']=='COMPLETE'] if self.decoder else []
        displayed=[e['frame_id'] for e in self.dashboard.pipeline.display_events] if self.dashboard else []
        atomic_json(self.root/'RUNTIME_RECEIPT.json',dict(status=self._result_status(),scope='browser-independent finite runtime Camera service; synthetic UDP only',
            failure=self.failure,cleanup_errors=self.cleanup_errors,dashboard=bool(self.dashboard),runtime_camera_tx=True,
            prebound_camera_frames=0,prebound_tx_waveforms=0,first_browser_onload_before_final_capture=self.first_onload,input_sealed=self.sealed,
            encoder_submitted=self.encoder.submitted if self.encoder else 0,tx_grids_admitted=self.ledger.count if self.ledger else 0,
            submitted=self.decoder.submitted if self.decoder else 0,validated=self.decoder.validated_count if self.decoder else 0,
            decoder_mode=self.config.get('decoder_mode','finite'),
            decoded_frame_ids=decoded,displayed_frame_ids=displayed,no_onload_report_frame_ids=[i for i in decoded if i not in displayed],
            events=descriptor(self.root/'RUNTIME_EVENTS.json') if self.events else None,
            source=descriptor(self.root/'EXECUTED_COORDINATOR.py'),hardware_accessed=False,rf_operations=0,continuous_rf_qualified=False))
        self.persist('STOPPED',terminal=True)

    def run(self,*,monitor=True,on_ready=None,on_observation=None,on_monitoring=None,propagate=False):
        error=None
        try:
            self.prepare()
            if on_ready:on_ready(self)
            self.persist('RUNNING');persist_at=time.monotonic()+STATUS_FLUSH_SECONDS
            while not self.sealed or not self.encoder.complete or self.decoder.validated_count<self.ledger.count:
                self.check_stop()
                if (time.monotonic_ns()-self.ready_ns)/1e9>=self.config['duration_seconds']:
                    self.request_stop('active duration bound');self.check_stop()
                progress=self.step(on_observation)
                if time.monotonic()>=persist_at:
                    self.timing.call('persist',lambda:self.persist('DRAINING' if self.sealed else 'RUNNING'));persist_at=time.monotonic()+STATUS_FLUSH_SECONDS
                if not progress:self.cancel.wait(.005)
            self.finish_capture()
            if on_monitoring:on_monitoring(self)
            persist_at=time.monotonic()+STATUS_FLUSH_SECONDS
            while monitor and (time.monotonic_ns()-self.ready_ns)/1e9<self.config['duration_seconds']:
                self.check_stop()
                if time.monotonic()>=persist_at:
                    self.persist('MONITORING');persist_at=time.monotonic()+STATUS_FLUSH_SECONDS
                self.cancel.wait(.2)
        except (DecoderStopped,EncoderStopped):self.stopped=True
        except BaseException as problem:
            error=problem;self.failure=f'{type(problem).__name__}: {problem}'
            for owner in [self.encoder,self.decoder]:
                if owner:owner.failure_reason=owner.failure_reason or self.failure
        finally:self.close()
        if error is not None and propagate:raise error
        return load(self.root/'RUNTIME_RECEIPT.json')
