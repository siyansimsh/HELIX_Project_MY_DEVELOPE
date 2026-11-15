"""Foreground supervisor for isolated Host RTL workers, including preflight.

The supervisor only admits/waits/publishes evidence. The registered worker owns
all source reads, archives, tools, analysis and cleanup. A worker never publishes
its own terminal witness. No board, RF or process-kill operation is provided.
"""
from __future__ import annotations
import fcntl
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
import uuid
from .storage import PROJECT, REPO, atomic_json, atomic_bytes, descriptor, checked, load
from .processes import process_identity, tracked_processes, publish_terminal, host_admission_error

ENV_CONFIG='HELIX_ISAC_RTL_RUNNER_CONFIG'
ENTRIES={'scripts/review-ps-mount-cdc','scripts/test-ps-island-integrated','scripts/test-control-island','scripts/test-ps-axi128-integrated','scripts/synth-ps-axi128','scripts/test-ps-axi128','scripts/generate-ps-axi128-ip','scripts/test-ps-control-integrated','scripts/test-ps-control','scripts/test-transaction-observed','scripts/review-lifetime-observed','scripts/synth-lifetime-observed','scripts/test-lifetime-observed','scripts/test-observed-control','scripts/test-wire-event','scripts/test-dma-control','scripts/test-dma-rx-owner','scripts/test-legacy-cold-start','scripts/review-legacy-lifetime-timing','scripts/test-legacy-lifetime-cdc','scripts/synth-legacy-lifetime-cdc','scripts/synth-legacy-lifetime','scripts/test-full-rx-path','scripts/test-full-rx-faults',
         'scripts/test-rxr1-control','scripts/synth-rxr1-control',
         'scripts/synth-full-rx-path','scripts/generate-fft-config-ip',
         'scripts/test-fft-config','scripts/test-platform-mac','scripts/test-register-rpc',
         'scripts/test-control-envelope','scripts/test-control-reply','scripts/test-axi-transaction','scripts/test-axi-mailbox','scripts/test-control-transaction','scripts/test-control-external-fault','scripts/test-control-rx-ingress','scripts/synth-control-rx-ingress','scripts/test-shared-control-rx','scripts/synth-shared-control-rx','scripts/test-legacy-rx','scripts/synth-legacy-rx','scripts/review-legacy-cdc','scripts/test-legacy-duplex','scripts/synth-legacy-duplex','scripts/test-ascii-consumer','scripts/test-legacy-control','scripts/test-legacy-return','scripts/test-legacy-return-faults','scripts/synth-legacy-assembly','scripts/review-legacy-assembly','scripts/test-legacy-assembly','scripts/test-legacy-lifetime','tests/runner_fixture.py'}


ENTRIES.add('scripts/generate-copied-converters')
ENTRIES.add('scripts/test-ps-data-mac')
ENTRIES.add('scripts/test-platform-fault')
ENTRIES.add('scripts/review-tx-continuous-cdc')


def requested_stop(root: Path, epoch: int) -> bool:
    marker=PROJECT/'state/runtime/STOP_ALL.json'
    return (root/'STOP_REQUEST.json').exists() or (root/'runner/STOP_REQUEST.json').exists() or (
        marker.exists() and load(marker).get('requested_host_monotonic_ns',0)>=epoch)


class Worker:
    def __init__(self,root,config,record):
        self.root=root;self.config=config;self.record=record
        self.epoch=config['operation_started_ns'];self.stage='ADMITTED';self.archived=0

    def others(self):
        """Worker-local view; CLI/global checkpoint still include this worker."""
        return [r for r in tracked_processes() if r['process_identity']!=self.record['process_identity']]

    def progress(self,stage):
        self.stage=stage
        atomic_json(self.root/'runner/PROGRESS.json',dict(stage=stage,archived_files=self.archived,
            nonce=self.config['nonce'],worker_identity=self.record['process_identity']))

    def finish(self,status,failure=None):
        atomic_json(self.root/'runner/OUTCOME.json',dict(schema='HELIX_RTL_WORKER_OUTCOME_V1',
            status=status,failure=failure,stage=self.stage,archived_files=self.archived,
            nonce=self.config['nonce'],worker_identity=self.record['process_identity'],hardware_accessed=False))

    def check_stop(self):
        if requested_stop(self.root,self.epoch):
            self.finish('STOPPED_BY_REQUEST')
            raise SystemExit(0)

    def standby(self):
        """Bounded inspection point used to verify actual entrypoint pause."""
        self.progress('STANDBY_BEFORE_ARCHIVE')
        atomic_json(self.root/'runner/STANDBY_READY.json',dict(worker_identity=self.record['process_identity'],
            nonce=self.config['nonce'],stage=self.stage))
        deadline=time.monotonic()+60
        while not (self.root/'runner/CONTINUE.json').exists():
            self.check_stop()
            if time.monotonic()>=deadline:raise TimeoutError('preflight inspection deadline')
            time.sleep(.02)
        self.check_stop()

    def archive(self,sources):
        self.progress('SOURCE_ARCHIVE');inputs=[]
        try:
            for name in sources:
                self.check_stop()
                if name.startswith('HELIX_REALTIME_SISO_ISAC/'):
                    origin=REPO/name;target=self.root/'source_archive'/origin.relative_to(PROJECT)
                    pin=descriptor(origin)
                    if pin['sha256']!=sources[name]:raise ValueError('source changed before archive: '+name)
                    atomic_bytes(target,checked(pin).read_bytes())
                    archived=descriptor(target)
                    if archived['sha256']!=pin['sha256']:raise ValueError('archive content changed: '+name)
                    inputs.append(dict(original=pin,archive=archived));self.archived+=1
                    if self.archived%16==0:self.progress('SOURCE_ARCHIVE')
            self.check_stop()
            atomic_json(self.root/'SOURCE_ARCHIVE.json',dict(source_sha256=sources,files=inputs))
            self.progress('PREFLIGHT_ARCHIVED')
            return inputs
        except BaseException:
            atomic_json(self.root/'runner/PARTIAL_ARCHIVE.json',dict(source_sha256=sources,files=inputs,
                archived_files=len(inputs),complete=False,hardware_accessed=False))
            raise


def _worker(root,entry,config_path):
    config_path=Path(config_path).resolve(strict=True)
    if config_path!=root/'runner/CONFIG.json':raise ValueError('runner config path differs')
    config=load(config_path)
    if config['schema']!='HELIX_RTL_RUNNER_CONFIG_V1' or checked(config['entry'])!=entry:
        raise ValueError('runner entry identity differs')
    checked(config['manager']);checked(config['python'])
    if config['argv']!=sys.argv:raise ValueError('runner argv differs')
    if config['operation_started_ns']>time.monotonic_ns():raise ValueError('future runner operation epoch')
    deadline=time.monotonic()+5;process=root/'runner/PROCESS.json'
    while not process.exists():
        if time.monotonic()>=deadline:raise TimeoutError('runner admission record unavailable')
        time.sleep(.005)
    record=load(process)
    if record['process_identity']!=process_identity(os.getpid()) or record['nonce']!=config['nonce']:
        raise ValueError('runner admission PID/nonce differs')
    latest=load(Path(record['registry_path']))
    if latest!=record:raise ValueError('runner registry differs')
    return Worker(root,config,record)


def admit(root: Path,entry: Path,*,started_ns: int) -> Worker:
    """Initial invocation supervises a fresh worker; only that worker returns."""
    root=root.resolve();entry=entry.resolve(strict=True)
    if not root.is_relative_to(PROJECT/'results') or not re.fullmatch(r'[A-Za-z0-9_./-]+',str(root)):
        raise ValueError('fresh simple subproject results root required')
    if str(entry.relative_to(PROJECT)) not in ENTRIES:raise ValueError('not an isolated RTL runner entry')
    if os.environ.get(ENV_CONFIG):return _worker(root,entry,os.environ[ENV_CONFIG])
    if type(started_ns) is not int or not 0<started_ns<=time.monotonic_ns():raise ValueError('invalid invocation epoch')
    runtime=PROJECT/'state/runtime';runtime.mkdir(parents=True,exist_ok=True)
    config=dict(schema='HELIX_RTL_RUNNER_CONFIG_V1',nonce=uuid.uuid4().hex,entry=descriptor(entry),
        manager=descriptor(Path(__file__)),python=descriptor(Path(sys.executable).resolve()),argv=sys.argv,
        operation_started_ns=started_ns,supervisor_identity=process_identity(os.getpid()),hardware_accessed=False)
    from .cli import save_current
    stage=root/'runner';registry=None;child=None;record=None
    with (runtime/'.operation.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if tracked_processes():raise RuntimeError('owned actors require review before runner admission')
        gate=host_admission_error(PROJECT,started_ns)
        if gate and gate!='STOP_DURING_PREFLIGHT':raise RuntimeError(gate+'; use helix-isac resume after review')
        root.mkdir(parents=True,exist_ok=False);stage.mkdir()
        atomic_json(stage/'CONFIG.json',config)
        if requested_stop(root,started_ns):
            atomic_json(root/'RUNNER_RECEIPT.json',dict(status='STOPPED_BEFORE_ADMISSION',worker_admitted=False,
                operation_started_ns=started_ns,hardware_accessed=False))
            raise SystemExit(0)
        def signal_stop(number,_frame):
            # Existing tool Tcl/bridge loops observe the run root. A request
            # only in runner/ would stop preflight but leave a live tool blind.
            atomic_json(root/'STOP_REQUEST.json',dict(reason='supervisor_signal',signal=number))
        signal.signal(signal.SIGINT,signal_stop);signal.signal(signal.SIGTERM,signal_stop)
        env=dict(os.environ);env[ENV_CONFIG]=str(stage/'CONFIG.json')
        # The lock covers Popen and durable registration. Worker bootstrap waits
        # for PROCESS.json before doing preflight; STOP cannot miss admission.
        child=subprocess.Popen([sys.executable,*sys.argv],env=env)
        registry=runtime/f'PROCESS_RTL_RUNNER_{child.pid}_{started_ns}.json'
        record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(stage),
            kind='HOST_RTL_RUNNER',nonce=config['nonce'],operation_started_ns=started_ns,
            registry_path=str(registry),hardware_accessed=False)
        atomic_json(registry,record);atomic_json(stage/'PROCESS.json',record)
        save_current('ACTIVE')
    # Keep caller interruption visible. Never terminate a registered worker or
    # claim it exited because this supervisor received a signal/exception.
    code=child.wait();publish_terminal(record,registry,returncode=code)
    outcome=load(stage/'OUTCOME.json') if (stage/'OUTCOME.json').exists() else None
    if outcome and (outcome['nonce']!=config['nonce'] or outcome['worker_identity']!=record['process_identity']):
        raise ValueError('worker outcome identity differs')
    # Our worker has exited; its registry remains FINALIZING until this receipt
    # is durable. All *other* actors must independently have ended.
    pending=[r for r in tracked_processes() if r['process_identity']!=record['process_identity']]
    status='INTERRUPTED_OR_UNKNOWN' if pending else (
        'FAILED' if code or outcome is None else outcome['status'])
    if requested_stop(root,started_ns) and status=='PASS':status='STOPPED_BY_REQUEST'
    atomic_json(root/'RUNNER_RECEIPT.json',dict(schema='HELIX_RTL_RUNNER_RECEIPT_V1',status=status,
        config=descriptor(stage/'CONFIG.json'),process=descriptor(stage/'PROCESS.json'),
        terminal=descriptor(stage/'PROCESS_TERMINAL.json'),worker_returncode=code,worker_admitted=True,
        outcome=descriptor(stage/'OUTCOME.json') if outcome else None,owned_processes_after=pending,
        operation_started_ns=started_ns,hardware_accessed=False,rf_operations=0,deployment_operations=0,board_commands=0))
    # Pause finalization uses this same short lock, so a late supervisor refresh
    # cannot overwrite PAUSED with its earlier ACTIVE checkpoint snapshot.
    with (runtime/'.operation.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        save_current('INTERRUPTED_OR_UNKNOWN' if pending else None)
    raise SystemExit(0 if status in ('PASS','STOPPED_BY_REQUEST') else 1)
