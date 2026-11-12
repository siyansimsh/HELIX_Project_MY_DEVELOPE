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
from .storage import PROJECT, REPO, atomic_json, descriptor, load
from .processes import process_identity, observed_state, tracked_processes, publish_terminal, registry_records

CURRENT = PROJECT / 'state/runtime/CURRENT.json'


def active(record: dict) -> bool:
    return observed_state(record) == 'RUNNING'


def save_current(status=None, *, completed=None, tests=None, next_action=None):
    previous = load(PROJECT / 'state/CHECKPOINT.json')
    return checkpoint.save(status=status or previous['status'], objective=previous['current_objective'],
        completed=completed if completed is not None else previous['completed'],
        tests=tests if tests is not None else previous.get('tests', []),
        unresolved=previous.get('unresolved', []),
        next_action=next_action or previous['next_safe_action'], processes=tracked_processes())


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
    pipeline = Pipeline(root, config['session_id'], stale_s=config['stale_s'], mode=mode)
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
    root.mkdir(parents=True, exist_ok=False)
    config = dict(schema='HELIX_REALTIME_SESSION_V1', root=str(root), session_id='ISAC_' + uuid.uuid4().hex[:16],
                  manifest=str(args.manifest.resolve()), manifest_identity=descriptor(args.manifest),
                  bind=args.bind, port=args.port, interval_s=args.interval, stale_s=args.stale,
                  repeat=args.repeat, cert=str(args.cert.resolve()) if args.cert else None,
                  key=str(args.key.resolve()) if args.key else None, allowed_hosts=args.allowed_host or [],
                  source_sha256=checkpoint.source_identity(), mode=mode)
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


def stop():
    atomic_json(PROJECT/'state/runtime/STOP_ALL.json',dict(requested_host_monotonic_ns=time.monotonic_ns()))
    matlab_workers = [p for p in tracked_processes() if p.get('kind') in ('MATLAB_SAVED_REPLAY','NATIVE_LOOPBACK','BROWSER_TEST')]
    for record in matlab_workers:
        name='ABORT.json' if record.get('kind')=='MATLAB_SAVED_REPLAY' else 'STOP_REQUEST.json'
        atomic_json(Path(record['root']) / name, dict(reason='operator_cooperative_stop'))
    if matlab_workers:
        deadline = time.monotonic() + 20
        while any(not observed_state(p).startswith('STOPPED') for p in matlab_workers) and time.monotonic() < deadline:
            time.sleep(.1)
    workers_pending = any(not observed_state(p).startswith('STOPPED') for p in matlab_workers)
    if not CURRENT.exists():
        return dict(status='INTERRUPTED_OR_UNKNOWN' if workers_pending else
                    ('STOPPED' if matlab_workers else 'NO_OWNED_SESSION'))
    record = dict(load(CURRENT),registry_path=str(CURRENT))
    root = Path(record['root'])
    session_path = root / 'SESSION.json'
    process_state = observed_state(record)
    if process_state.startswith('UNKNOWN'):
        atomic_json(root/'STOP_REQUEST.json',dict(reason='operator_stop; process visibility unknown'))
        return dict(status='INTERRUPTED_OR_UNKNOWN',root=str(root),reason=process_state)
    if process_state.startswith('STOPPED'):
        state = load(session_path).get('status') if session_path.exists() else 'UNKNOWN'
        return dict(status='STOPPED' if not workers_pending and state in ('STOPPED', 'STARTUP_FAILED_NO_RF')
                    else 'INTERRUPTED_OR_UNKNOWN', root=str(root))
    atomic_json(root / 'STOP_REQUEST.json', dict(reason='operator_stop', host_monotonic_ns=time.monotonic_ns()))
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if session_path.exists() and load(session_path).get('status') == 'STOPPED' and not active(record):
            publish_terminal(record,CURRENT,observation='ORIGIN_PID_MISSING_OR_REUSED')
            return dict(status='INTERRUPTED_OR_UNKNOWN' if workers_pending else 'STOPPED',
                        root=str(root), receipt=str(root / 'RECEIPT.json'))
        time.sleep(0.1)
    return dict(status='INTERRUPTED_OR_UNKNOWN', root=str(root), reason='graceful stop not confirmed; no forced kill')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('import-saved')
    p.add_argument('--result', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = sub.add_parser('start')
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--bind', default='127.0.0.1')
    p.add_argument('--port', type=int, default=8767)
    p.add_argument('--interval', type=float, default=1.0)
    p.add_argument('--stale', type=float, default=3.0)
    p.add_argument('--repeat', action='store_true', help='explicit saved replay loop, never new RF')
    p.add_argument('--cert', type=Path)
    p.add_argument('--key', type=Path)
    p.add_argument('--allowed-host', action='append')
    sub.add_parser('status')
    sub.add_parser('stop')
    sub.add_parser('pause')
    sub.add_parser('resume-check')
    sub.add_parser('recover-docs')
    p = sub.add_parser('checkpoint')
    p.add_argument('--completed', action='append')
    p.add_argument('--receipt', action='append', type=Path)
    p.add_argument('--next')
    p = sub.add_parser('_serve')
    p.add_argument('--config', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == '_serve':
            serve(args.config)
            return
        if args.command == 'import-saved':
            manifest = import_single(args.result, args.output)
            result = dict(status='SAVED_RF_REPLAY_VALIDATED', manifest=descriptor(args.output),
                          entries=len(manifest['entries']), rf_operations=0)
        elif args.command == 'start':
            CURRENT.parent.mkdir(parents=True, exist_ok=True)
            with (CURRENT.parent / '.operation.lock').open('a') as operation:
                fcntl.flock(operation, fcntl.LOCK_EX | fcntl.LOCK_NB)
                result = start(args)
        elif args.command == 'status':
            result = dict(owned_processes=tracked_processes(), checkpoint=load(PROJECT / 'state/CHECKPOINT.json')['status'])
            if CURRENT.exists():
                root = Path(load(CURRENT)['root'])
                result['root'] = str(root)
                if (root / 'SESSION.json').exists():
                    session = load(root / 'SESSION.json')
                    result.update(mode=session.get('mode'), status=session['status'])
                if (root / 'RECEIPT.json').exists():
                    receipt = load(root / 'RECEIPT.json')
                    result.update({k: receipt[k] for k in ('mode', 'status', 'video_status', 'metrics')})
                    result['terminal'] = receipt.get('terminal')
        elif args.command in ('stop', 'pause'):
            CURRENT.parent.mkdir(parents=True, exist_ok=True)
            with (CURRENT.parent / '.operation.lock').open('a') as operation:
                fcntl.flock(operation, fcntl.LOCK_EX | fcntl.LOCK_NB)
                result = stop()
            paused = 'PAUSED' if result['status'] in ('STOPPED', 'NO_OWNED_SESSION') else 'INTERRUPTED_OR_UNKNOWN'
            save_current(paused if args.command == 'pause' else ('ACTIVE' if paused == 'PAUSED' else paused))
        elif args.command in ('resume-check', 'recover-docs'):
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
            result = save_current(completed=completed, tests=tests, next_action=args.next)
            result = dict(status=result['status'], generation=result['generation'])
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if result.get('status') in ('REVIEW_REQUIRED', 'INTERRUPTED_OR_UNKNOWN'):
            raise SystemExit(2)
    except (ValueError, OSError, KeyError, RuntimeError) as exc:
        if args.command == '_serve':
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
