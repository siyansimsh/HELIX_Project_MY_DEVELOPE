"""demo_prep_005/demo.py (Joint V1, --schedule joint|tdm) with demo_prep_004's optional session-end durability mode.

Without --deferred-sync this is demo_prep_005/demo.py unchanged: the same parser() and run(a), every fsync as before
(strict). demo_prep_004/demo.py and demo_prep_005/demo.py are not modified; both are loaded by file and pinned.

--deferred-sync (off by default), the mechanism of demo_prep_004/demo.py taken from its source unchanged
(keep_path, from_lease, SessionEndSync, syncfs and their constants, read from the pinned file):
  * during the session, Python os.fsync/os.fdatasync in this process return at once, except
      - every call made from demo_prep_003/lease.py (lease, renewal yes/no, request_stop = STOP, including the
        CONSECUTIVE_CRC_FAILURES / empty-burst / DISK_LIMIT stops that go through request_stop),
      - LEASE.json, STOP_REQUEST.json, END.json, the authorizations/ folder and its renew_N / declined_N /
        accepted_N / initial files, RF_AUTH* and AUTHORIZATION* (with the temporaries of atomic_json),
      - the parent-directory sync that follows a kept file on the same thread,
      - any descriptor whose path cannot be read (stays strict);
  * the RF authorization (scripts/p3-session or demo_prep_005/joint_authorize.py) and the native
    (native_joint2) are separate processes and are not touched;
  * when run() has returned, real fsync is restored and one syncfs(2) covers the session's filesystem. A failed
    syncfs turns the result into FAULT SESSION_END_SYNC_FAILED (TDM_RECEIPT.json rewritten). DURABILITY.json
    records the mode, the kept calls, the count of skipped calls and the syncfs result, written with real fsync;
  * CRC, SHA, descriptor checks, RF limits, authorization questions and stop rules are those of demo_prep_005.
scripts/demo-day-joint --deferred-sync starts this entry; without it demo-day-joint keeps demo_prep_005/demo.py."""
import ast
import hashlib
import importlib.util
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
R = HERE.parent
JOINT_DIR = R / 'demo_prep_005'
MECHANISM = R / 'demo_prep_004/demo.py'
LEASE_FILE = R / 'demo_prep_003/lease.py'
PINNED = {
    JOINT_DIR / 'demo.py': '95917434fafc9dea93a070c034d79078e03a8a91d39c4209e0a940192743825d',
    MECHANISM: 'dd6d57fca2ff482de6ed1e22fe59abc2050da700b94fa1ec21d929ef0f24d748',
    LEASE_FILE: 'b71c266ac65a5a63c712285089a6478e2fb2c7a5f5a51d8103c69949c9499f6d',
}
TAKEN = ('LEASE_SOURCE', 'KEEP_NAMES', 'KEEP_NUMBERED', 'KEEP_PREFIXES', 'SCHEMA',
         'keep_path', 'from_lease', 'syncfs', 'SessionEndSync')


def _check_pins():
    for path, want in PINNED.items():
        got = hashlib.sha256(path.read_bytes()).hexdigest()
        if got != want:
            raise SystemExit(f'demo_prep_006: {path} differs from the pinned version ({got[:12]}…)')


_check_pins()

# Same import layout as running demo_prep_005/demo.py directly (its directory first on sys.path).
if sys.path and Path(sys.path[0] or '.').resolve() == HERE:
    sys.path[0] = str(JOINT_DIR)
else:
    sys.path.insert(0, str(JOINT_DIR))
_spec = importlib.util.spec_from_file_location('demo_prep_005_demo', JOINT_DIR / 'demo.py')
v5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v5)

from helix_isac.storage import atomic_json, descriptor  # noqa: E402  (src/ is on sys.path after v5)


def _mechanism():
    """The named top-level definitions of demo_prep_004/demo.py, executed from its own source (not copied).
    demo_prep_004 at import also loads demo_prep_003/demo.py; that part is not taken, so 005's modules stay the
    ones on sys.path."""
    source = MECHANISM.read_text()
    tree = ast.parse(source, str(MECHANISM))
    body = [n for n in tree.body if isinstance(n, ast.Import) and all(
        a.name in ('ctypes', 'os', 're', 'sys', 'threading', 'time') for a in n.names)]
    found = set()
    for n in tree.body:
        names = ([t.id for t in n.targets if isinstance(t, ast.Name)] if isinstance(n, ast.Assign) else
                 [n.name] if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else [])
        if any(x in TAKEN for x in names):
            body.append(n)
            found.update(names)
    missing = set(TAKEN) - found
    if missing:
        raise SystemExit(f'demo_prep_006: demo_prep_004/demo.py lacks {sorted(missing)}')
    space = dict(__name__='demo_prep_004_mechanism', __file__=str(MECHANISM))
    exec(compile(ast.Module(body=body, type_ignores=[]), str(MECHANISM), 'exec'), space)
    return space


_m = _mechanism()
LEASE_SOURCE, KEEP_NAMES, KEEP_NUMBERED, KEEP_PREFIXES = (_m[k] for k in TAKEN[:4])
SCHEMA = _m['SCHEMA']
keep_path, from_lease, syncfs, SessionEndSync = (_m[k] for k in TAKEN[5:])


def finish(root, result, sync, sync_call=syncfs, schedule=None):
    """After run(): one syncfs, then the durability record (real fsync); demo_prep_004's finish() with this entry's
    descriptors (entry demo_prep_006, base demo_prep_005, mechanism demo_prep_004). Returns the result."""
    began, began_unix = time.monotonic_ns(), time.time_ns()
    try:
        rc, err = sync_call(root)
    except OSError as exc:
        rc, err = -1, exc.errno
    ended = time.monotonic_ns()
    record = dict(schema=SCHEMA, mode='SESSION_END', entry=descriptor(Path(__file__)),
                  base=descriptor(JOINT_DIR / 'demo.py'), mechanism=descriptor(MECHANISM),
                  lease_source=descriptor(LEASE_FILE), schedule=schedule,
                  rules=dict(lease_frames=LEASE_SOURCE, names=list(KEEP_NAMES), numbered=KEEP_NUMBERED.pattern,
                             prefixes=list(KEEP_PREFIXES), folder='authorizations', parent_dir='next call after a kept file',
                             native='separate process, unchanged', authorization='separate process, unchanged'),
                  kept_calls=len(sync.kept), kept_failed=sum(k['errno'] is not None for k in sync.kept),
                  skipped_calls=sync.skipped, kept=sync.kept,
                  syncfs=dict(path=str(root), rc=rc, errno=err, start_ns=began, end_ns=ended,
                              start_unix_ns=began_unix, seconds=(ended - began) / 1e9,
                              status='PASS' if rc == 0 else 'FAILED'))
    if rc != 0:
        result.update(status='FAULT', first_error=f'SESSION_END_SYNC_FAILED: errno {err}',
                      end_reason='SESSION_END_SYNC_FAILED')
        atomic_json(root / 'TDM_RECEIPT.json', result)
    result['durability'] = dict(mode='SESSION_END', syncfs=record['syncfs']['status'],
                                syncfs_seconds=record['syncfs']['seconds'], kept_calls=record['kept_calls'],
                                skipped_calls=record['skipped_calls'])
    atomic_json(root / 'DURABILITY.json', record)
    return result


def parser():
    p = v5.parser()
    p.description = __doc__
    p.add_argument('--deferred-sync', action='store_true',
                   help='Python fsync only for lease/renewal/STOP/authorization during the session; one syncfs at '
                        'the end (default off: demo_prep_005 behaviour)')
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    if not a.deferred_sync:
        return v5.run(a)
    sync = SessionEndSync()
    sync.install()
    try:
        result = v5.run(a)
    finally:
        sync.restore()
    root = a.output.resolve()
    if root.is_dir():
        result = finish(root, result, sync, schedule=a.schedule)
    return result


if __name__ == '__main__':
    result = main()
    print(result['status'], result['end_reason'], flush=True)
    sys.exit(int(result['status'] == 'FAULT'))
