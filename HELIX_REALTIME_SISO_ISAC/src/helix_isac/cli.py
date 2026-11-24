"""Local-only operation. No command in this entry point transmits RF."""
from __future__ import annotations
import argparse
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
import uuid
from . import checkpoint
from .backend.pipeline import Pipeline
from .backend.server import create_server, make_credentials
from .capture.replay import import_single, read_manifest
from .sensing.reviewed_slow_time import ReviewedSlowTime
from .storage import PROJECT, REPO, atomic_json, descriptor, load,checked
from .processes import process_identity, observed_state, tracked_processes, publish_terminal, registry_records, host_admission_error

CURRENT = PROJECT / 'state/runtime/CURRENT.json'


def active(record: dict) -> bool:
    return observed_state(record) == 'RUNNING'


def save_current(status=None, *, completed=None, tests=None, next_action=None, summary=None, unresolved=None):
    return checkpoint.save(status=status,completed=completed,tests=tests,
        next_action=next_action,processes=tracked_processes(),summary=summary,unresolved=unresolved)


def serve(config_path: Path):
    config = load(config_path)
    root = Path(config['root'])
    atomic_json(root / 'SESSION.json', dict(config, status='STARTING', pid=os.getpid(),
                                            process_identity=process_identity(os.getpid()), hardware_accessed=False))
    from .storage import checked
    checked(config['manifest_identity'])
    observations = read_manifest(Path(config['manifest']))
    mode = observations[0].source_kind
    if config['mode'] != mode:
        raise ValueError('session mode does not match validated manifest')
    credentials = make_credentials(root)
    review = config.get('sensing_review')
    pipeline = Pipeline(root, config['session_id'], stale_s=config['stale_s'], mode=mode,
                        sensing_review=ReviewedSlowTime(review, mode) if review else None)
    server = create_server(pipeline, config['bind'], config['port'], credentials,
                           cert=config.get('cert'), key=config.get('key'), allowed_hosts=config['allowed_hosts'])
    identity = process_identity(os.getpid())
    session = dict(config, pid=os.getpid(), process_identity=identity, status='READY',
                   actual_port=server.server_address[1], rf_authorized=False, hardware_accessed=False)
    atomic_json(root / 'SESSION.json', session)
    def request_stop(*_):
        pipeline.stop_event.set()
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    pipeline.start()
    http_thread = threading.Thread(target=server.serve_forever, name='isac-http', daemon=True)
    http_thread.start()
    terminal = 'INTERRUPTED_OR_UNKNOWN'
    try:
        while not pipeline.stop_event.is_set():
            for observation in observations:
                if (root / 'STOP_REQUEST.json').exists():
                    pipeline.stop_event.set()
                    break
                pipeline.ingest(observation)
                pipeline.stop_event.wait(config['interval_s'])
            pipeline.persist()
            if not config['repeat']:
                while not pipeline.stop_event.wait(0.2):
                    if (root / 'STOP_REQUEST.json').exists():
                        pipeline.stop_event.set()
                    pipeline.persist()
    finally:
        pipeline.stop_event.set()
        server.shutdown()
        server.server_close()
        http_thread.join(timeout=5)
        terminal = pipeline.stop()
        atomic_json(root / 'SESSION.json', dict(session, status=terminal, exited_host_ns=time.monotonic_ns()))


def start(args):
    gate=host_admission_error(PROJECT,time.monotonic_ns())
    if gate:raise RuntimeError(gate+'; use helix-isac resume after review')
    if tracked_processes():
        raise RuntimeError('an owned session is running; use status/stop first')
    if CURRENT.exists():
        old = load(CURRENT)
        old_session = Path(old['root']) / 'SESSION.json'
        if not old_session.exists() or load(old_session).get('status') not in ('STOPPED', 'STARTUP_FAILED_NO_RF'):
            raise RuntimeError('previous session termination unknown; inspect read-only before starting')
    root = args.root.resolve()
    if not root.is_relative_to((PROJECT / 'results').resolve()):
        raise ValueError('new session root must be inside this subproject results')
    if not 0.05 <= args.interval <= 60 or not 0.1 <= args.stale <= 3600:
        raise ValueError('interval/stale outside bounded limits')
    mode = read_manifest(args.manifest)[0].source_kind
    sensing_review = descriptor(args.sensing_review) if args.sensing_review else None
    if sensing_review:
        ReviewedSlowTime(sensing_review, mode)
    root.mkdir(parents=True, exist_ok=False)
    config = dict(schema='HELIX_REALTIME_SESSION_V1', root=str(root), session_id='ISAC_' + uuid.uuid4().hex[:16],
                  manifest=str(args.manifest.resolve()), manifest_identity=descriptor(args.manifest),
                  bind=args.bind, port=args.port, interval_s=args.interval, stale_s=args.stale,
                  repeat=args.repeat, cert=str(args.cert.resolve()) if args.cert else None,
                  key=str(args.key.resolve()) if args.key else None, allowed_hosts=args.allowed_host or [],
                  source_sha256=checkpoint.source_identity(), mode=mode, sensing_review=sensing_review)
    atomic_json(root / 'CONFIG.json', config)
    with (root / 'server.log').open('xb') as log:
        child = subprocess.Popen([sys.executable, str(PROJECT / 'scripts/helix-isac'), '_serve',
                                  '--config', str(root / 'CONFIG.json')], stdout=log, stderr=log,
                                 cwd=REPO, start_new_session=True)
    record = dict(pid=child.pid, process_identity=process_identity(child.pid), root=str(root))
    atomic_json(CURRENT, record)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if child.poll() is not None:
            publish_terminal(record,CURRENT,returncode=child.returncode)
            raise RuntimeError(f'server exited {child.returncode}; inspect {root / "server.log"}')
        if (root / 'SESSION.json').exists():
            session = load(root / 'SESSION.json')
            if session['status'] == 'READY':
                record.update(session_id=session['session_id'])
                atomic_json(CURRENT, record)
                save_current('ACTIVE')
                return dict(status='READY', url=f'{"https" if args.cert else "http"}://{args.bind}:{session["actual_port"]}/',
                            root=str(root), credentials_file=str(root / 'CREDENTIALS.json'),
                            mode=mode, rf_operations=0)
        time.sleep(0.1)
    atomic_json(root / 'STOP_REQUEST.json', dict(reason='startup timeout'))
    raise RuntimeError('startup deadline reached; graceful stop requested; inspect session before retry')


def reconcile_current_terminal():
    if not CURRENT.exists():return
    record=dict(load(CURRENT),registry_path=str(CURRENT));root=Path(record['root'])
    session=root/'SESSION.json'
    if observed_state(record)=='STOPPED_ORIGIN_PID_MISSING_OR_REUSED' and session.exists() and \
       load(session).get('status') in ('STOPPED','STARTUP_FAILED_NO_RF'):
        publish_terminal(record,CURRENT,observation='ORIGIN_PID_MISSING_OR_REUSED')


def start_runtime(args):
    admission_started_ns=time.monotonic_ns()
    from .backend.runtime_coordinator import service_config
    config=service_config(args.root,args.profile_plan,args.native_binary,max_frames=args.max_frames,max_tbs=args.max_tbs,
        duration=args.duration,idle=args.idle,bind=args.bind,port=args.port,cert=args.cert,key=args.key,allowed_hosts=args.allowed_host,
        admission_started_ns=admission_started_ns,decoder_mode=getattr(args,'decoder_mode','rolling'))
    if not 0<=args.wait_ready<=180:raise ValueError('wait-ready must be 0..180 seconds')
    CURRENT.parent.mkdir(parents=True,exist_ok=True)
    with (CURRENT.parent/'.operation.lock').open('a') as operation:
        fcntl.flock(operation,fcntl.LOCK_EX|fcntl.LOCK_NB);reconcile_current_terminal()
        gate=host_admission_error(PROJECT,config['admission_started_ns'])
        if gate:raise RuntimeError('operator stop prevents runtime supervisor admission: '+gate)
        if tracked_processes():raise RuntimeError('an owned session is running or unknown; use status/stop first')
        if CURRENT.exists():
            old=Path(load(CURRENT)['root'])/'SESSION.json'
            if not old.exists() or load(old).get('status') not in ('STOPPED','STARTUP_FAILED_NO_RF'):
                raise RuntimeError('previous session termination is unknown')
        root=Path(config['root']);root.mkdir(parents=True,exist_ok=False)
        atomic_json(root/'CONFIG.json',config)
        with (root/'server.log').open('xb') as log:
            child=subprocess.Popen([sys.executable,str(PROJECT/'scripts/helix-isac'),'_serve-runtime','--config',str(root/'CONFIG.json')],
                stdout=log,stderr=log,cwd=REPO,start_new_session=True)
        record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(root),kind='RUNTIME_COORDINATOR',
            session_id=config['session_id'],hardware_accessed=False)
        atomic_json(CURRENT,record);atomic_json(root/'PROCESS.json',record)
        save_current('ACTIVE')
        atomic_json(root/'LAUNCH_ADMITTED.json',dict(process_identity=record['process_identity'],config=descriptor(root/'CONFIG.json')))
    # Worker admissions also use .operation.lock; never hold it while waiting.
    end=time.monotonic()+args.wait_ready
    while time.monotonic()<end:
        if child.poll() is not None:
            publish_terminal(record,CURRENT,returncode=child.returncode)
            raise RuntimeError('runtime service exited during startup; inspect '+str(root/'server.log'))
        if (root/'SESSION.json').exists():
            session=load(root/'SESSION.json')
            if session['status'] in ('READY','RUNNING','DRAINING','MONITORING'):
                return dict(status='READY',url=session['url'],root=str(root),credentials_file=session['credentials_file'],
                    mode=config['mode'],rf_operations=0)
        time.sleep(.05)
    return dict(status='STARTING',root=str(root),session_id=config['session_id'],mode=config['mode'],rf_operations=0,
                next_command='helix-isac status')


def serve_runtime(config_path):
    from .backend.runtime_coordinator import RuntimeCoordinator
    config=load(config_path);root=Path(config['root']);end=time.monotonic()+10
    while not (root/'LAUNCH_ADMITTED.json').exists():
        if time.monotonic()>=end:raise RuntimeError('runtime launcher did not publish enrollment')
        time.sleep(.01)
    admission=load(root/'LAUNCH_ADMITTED.json')
    if admission.get('process_identity')!=process_identity(os.getpid()) or checked(admission['config'])!=config_path.resolve():
        raise ValueError('runtime supervisor admission identity differs from launcher')
    coordinator=RuntimeCoordinator(config,checkpoint_callback=save_current)
    signal.signal(signal.SIGTERM,lambda *_:coordinator.request_stop('SIGTERM cooperative service stop'))
    signal.signal(signal.SIGINT,lambda *_:coordinator.request_stop('SIGINT cooperative service stop'))
    result=coordinator.run()
    if result['status'] in ('FAILED','INTERRUPTED_OR_UNKNOWN'):raise SystemExit(2)


def stop(action='stop'):
    CURRENT.parent.mkdir(parents=True,exist_ok=True)
    with (CURRENT.parent/'.operation.lock').open('a') as operation:
        fcntl.flock(operation,fcntl.LOCK_EX)
        requested=time.monotonic_ns()
        atomic_json(PROJECT/'state/runtime/STOP_ALL.json',dict(requested_host_monotonic_ns=requested,
            requested_action=action,finalized=False,requester_identity=process_identity(os.getpid())))
        owned=tracked_processes()
        for record in owned:
            name='ABORT.json' if record.get('kind')=='MATLAB_SAVED_REPLAY' else 'STOP_REQUEST.json'
            atomic_json(Path(record['root'])/name,dict(reason='operator_cooperative_stop'))
    # Stop requests are fully published before waiting; owners can finish a
    # pending admission, observe STOP_ALL and clean up without a lock cycle.
    deadline=time.monotonic()+45
    while True:
        reconcile_current_terminal()
        pending=[p for p in owned if not observed_state(p).startswith('STOPPED')]
        if not pending or time.monotonic()>=deadline:break
        # An origin supervisor can publish a matching wait witness while this
        # observer is in another PID namespace. Allow that bounded handoff.
        if all(observed_state(p).startswith('UNKNOWN') and p.get('kind')!='HOST_RTL_RUNNER' for p in pending):break
        time.sleep(.1)
    root=Path(load(CURRENT)['root']) if CURRENT.exists() else None
    if pending:return dict(status='INTERRUPTED_OR_UNKNOWN',root=str(root) if root else None,
        reason='cooperative exit not confirmed; no forced kill',pending_processes=pending,stop_request_ns=requested)
    if root:
        session=root/'SESSION.json'
        if not session.exists() or load(session).get('status') not in ('STOPPED','STARTUP_FAILED_NO_RF'):
            return dict(status='INTERRUPTED_OR_UNKNOWN',root=str(root),reason='supervisor resource cleanup not confirmed',stop_request_ns=requested)
        receipt=next((root/n for n in ['RUNTIME_RECEIPT.json','RECEIPT.json','SESSION.json'] if (root/n).exists()))
        return dict(status='STOPPED',root=str(root),receipt=str(receipt),stop_request_ns=requested)
    return dict(status='STOPPED' if owned else 'NO_OWNED_SESSION',stop_request_ns=requested)


def resume_host():
    """Explicit Host admission only. No service launch, reset, binding or RF."""
    CURRENT.parent.mkdir(parents=True,exist_ok=True)
    with (CURRENT.parent/'.operation.lock').open('a') as operation:
        fcntl.flock(operation,fcntl.LOCK_EX);reconcile_current_terminal()
        review=checkpoint.resume_check()
        if review['status']!='CONSISTENT' or tracked_processes():raise RuntimeError('resume requires consistent checkpoint and no owned or unknown actors')
        if review['checkpoint_status'] not in ('ACTIVE','PAUSED'):raise RuntimeError('interrupted checkpoint requires cleanup review before resume')
        if CURRENT.exists():
            session=Path(load(CURRENT)['root'])/'SESSION.json'
            if not session.exists() or load(session).get('status') not in ('STOPPED','STARTUP_FAILED_NO_RF'):
                raise RuntimeError('previous runtime cleanup is not confirmed')
        marker=PROJECT/'state/runtime/STOP_ALL.json'
        if marker.exists():atomic_json(marker,dict(load(marker),resumed_host_monotonic_ns=time.monotonic_ns()))
        state=save_current('ACTIVE')
        return dict(status='HOST_RESUMED_NO_RF',generation=state['generation'],hardware_accessed=False,rf_operations=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('import-saved')
    p.add_argument('--result', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = sub.add_parser('import-r0-replay', help='import completed R0 model and decode evidence')
    p.add_argument('--model-receipt', type=Path, required=True)
    p.add_argument('--decode-receipt', type=Path, required=True)
    p.add_argument('--dmrs-export', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = sub.add_parser('start')
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--sensing-review', type=Path, help='pinned phase and RF time review bound to exact RX inputs')
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--bind', default='127.0.0.1')
    p.add_argument('--port', type=int, default=8767)
    p.add_argument('--interval', type=float, default=1.0)
    p.add_argument('--stale', type=float, default=3.0)
    p.add_argument('--repeat', action='store_true', help='explicit saved replay loop, never new RF')
    p.add_argument('--cert', type=Path)
    p.add_argument('--key', type=Path)
    p.add_argument('--allowed-host', action='append')
    p = sub.add_parser('start-runtime',help='finite Camera service with synthetic loopback native only')
    p.add_argument('--profile-plan',type=Path,required=True)
    p.add_argument('--native-binary',type=Path,required=True)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--bind',default='127.0.0.1');p.add_argument('--port',type=int,default=0)
    p.add_argument('--cert',type=Path);p.add_argument('--key',type=Path);p.add_argument('--allowed-host',action='append')
    p.add_argument('--max-frames',type=int,default=12);p.add_argument('--max-tbs',type=int,default=12)
    p.add_argument('--decoder-mode',choices=('rolling','finite'),default='rolling')
    p.add_argument('--duration',type=float,default=150);p.add_argument('--idle',type=float,default=45)
    p.add_argument('--wait-ready',type=float,default=0,help='0 returns STARTING; poll status, or wait up to 180s')
    sub.add_parser('status')
    sub.add_parser('stop')
    sub.add_parser('pause')
    sub.add_parser('resume-check')
    sub.add_parser('resume',help='reviewed Host admission only; starts no service or RF')
    sub.add_parser('recover-docs')
    p = sub.add_parser('checkpoint')
    p.add_argument('--completed', action='append')
    p.add_argument('--receipt', action='append', type=Path)
    p.add_argument('--next')
    p.add_argument('--status-summary', type=Path,
                   help='JSON file {headline, accepted_gates<=8, blockers<=5, unresolved?}; replaces status_summary (and unresolved if given)')
    p = sub.add_parser('_serve')
    p.add_argument('--config', type=Path, required=True)
    p = sub.add_parser('_serve-runtime')
    p.add_argument('--config',type=Path,required=True)
    args = parser.parse_args()
    try:
        if args.command == '_serve':
            serve(args.config)
            return
        if args.command == '_serve-runtime':
            serve_runtime(args.config)
            return
        if args.command == 'import-saved':
            manifest = import_single(args.result, args.output)
            result = dict(status='SAVED_RF_REPLAY_VALIDATED', manifest=descriptor(args.output),
                          entries=len(manifest['entries']), rf_operations=0)
        elif args.command == 'import-r0-replay':
            from .capture.r0_replay import import_r0_replay
            count = import_r0_replay(args.model_receipt, args.decode_receipt, args.dmrs_export, args.output)
            result = dict(status='R0_ADC_MODEL_REPLAY_VALIDATED', manifest=descriptor(args.output),
                          entries=count, rf_operations=0)
        elif args.command == 'start':
            CURRENT.parent.mkdir(parents=True, exist_ok=True)
            with (CURRENT.parent / '.operation.lock').open('a') as operation:
                fcntl.flock(operation, fcntl.LOCK_EX | fcntl.LOCK_NB)
                result = start(args)
        elif args.command == 'start-runtime':
            result=start_runtime(args)
        elif args.command == 'status':
            reconcile_current_terminal()
            result = dict(owned_processes=tracked_processes(), checkpoint=load(PROJECT / 'state/CHECKPOINT.json')['status'])
            if CURRENT.exists():
                root = Path(load(CURRENT)['root'])
                result['root'] = str(root)
                if (root / 'SESSION.json').exists():
                    session = load(root / 'SESSION.json')
                    result.update(mode=session.get('mode'), status=session['status'])
                    if session.get('schema')=='HELIX_RUNTIME_SERVICE_SESSION_V1':
                        result.update(runtime=session['runtime'],url=session['url'],processing_result=session.get('result'))
                        receipt_path=root/'dashboard/RECEIPT.json'
                        if receipt_path.exists():
                            receipt=load(receipt_path);result.update(video_status=receipt['video_status'],metrics=receipt['metrics'])
                if (root / 'RECEIPT.json').exists():
                    receipt = load(root / 'RECEIPT.json')
                    result.update({k: receipt[k] for k in ('mode', 'status', 'video_status', 'metrics')})
                    result['terminal'] = receipt.get('terminal')
            runners=[row for row in result['owned_processes'] if row.get('kind')=='HOST_RTL_RUNNER']
            if runners:
                previous={k:v for k,v in result.items() if k not in ('owned_processes','checkpoint')}
                result=dict(owned_processes=result['owned_processes'],checkpoint=result['checkpoint'],
                    status='INTERRUPTED_OR_UNKNOWN' if any(row['process_observation'].startswith('UNKNOWN') for row in runners) else 'RUNNING',
                    mode='HOST_RTL_RUNNER',previous_runtime_session=previous)
        elif args.command=='resume':
            result=resume_host()
        elif args.command in ('stop', 'pause'):
            result = stop(args.command)
            paused = 'PAUSED' if result['status'] in ('STOPPED', 'NO_OWNED_SESSION') else 'INTERRUPTED_OR_UNKNOWN'
            with (CURRENT.parent/'.operation.lock').open('a') as operation:
                fcntl.flock(operation,fcntl.LOCK_EX)
                marker=PROJECT/'state/runtime/STOP_ALL.json';intent=load(marker)
                if intent['requested_host_monotonic_ns']!=result['stop_request_ns'] or intent.get('resumed_host_monotonic_ns',0)>result['stop_request_ns']:
                    result['status']='SUPERSEDED_BY_LATER_HOST_CONTROL'
                    save_current()
                else:
                    if tracked_processes():paused='INTERRUPTED_OR_UNKNOWN';result['status']=paused
                    atomic_json(marker,dict(intent,finalized=True))
                    save_current(paused if args.command == 'pause' else ('ACTIVE' if paused == 'PAUSED' else paused))
        elif args.command in ('resume-check', 'recover-docs'):
            reconcile_current_terminal()
            result = checkpoint.restore_documents() if args.command == 'recover-docs' else checkpoint.resume_check()
            result['currently_owned_processes'] = tracked_processes()
            unknown = [row for row in result['currently_owned_processes'] if row['process_observation'].startswith('UNKNOWN')]
            if unknown:
                result['status']='REVIEW_REQUIRED'
                result['mismatches'].extend('process_visibility:'+row['process_observation'] for row in unknown)
            if CURRENT.exists():
                record = load(CURRENT)
                session = Path(record['root']) / 'SESSION.json'
                if not active(record) and (not session.exists() or load(session).get('status') not in ('STOPPED', 'STARTUP_FAILED_NO_RF')):
                    result['status'] = 'REVIEW_REQUIRED'
                    result['mismatches'].append('previous_process_terminal_unknown')
        else:
            old = load(PROJECT / 'state/CHECKPOINT.json')
            completed = old['completed'] + (args.completed or [])
            tests = old.get('tests', [])
            for path in args.receipt or []:
                item = load(path)
                tests.append(dict(name=path.stem, status=item.get('status', 'RECEIPT_SAVED'), **descriptor(path)))
            summary = unresolved = None
            if args.status_summary:
                given = load(args.status_summary)
                unresolved = given.pop('unresolved', None)
                if not isinstance(given.get('headline'), str):
                    raise ValueError('status summary needs a headline string')
                summary = given
            result = save_current(completed=completed, tests=tests, next_action=args.next,
                                  summary=summary, unresolved=unresolved)
            result = dict(status=result['status'], generation=result['generation'])
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if result.get('status') in ('REVIEW_REQUIRED', 'INTERRUPTED_OR_UNKNOWN'):
            raise SystemExit(2)
    except (ValueError, OSError, KeyError, RuntimeError) as exc:
        if args.command in ('_serve','_serve-runtime'):
            # This entry point has no hardware routes. Preserve startup failures
            # so a dead listener cannot become an unclassified resume state.
            config = load(args.config)
            target = Path(config['root']) / 'SESSION.json'
            if not target.exists() or load(target).get('status') == 'STARTING':
                atomic_json(target, dict(config, status='STARTUP_FAILED_NO_RF',
                    error=f'{type(exc).__name__}: {exc}', hardware_accessed=False, rf_operations=0))
        print(json.dumps(dict(status='ERROR', error=f'{type(exc).__name__}: {exc}'), ensure_ascii=False), file=sys.stderr)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
