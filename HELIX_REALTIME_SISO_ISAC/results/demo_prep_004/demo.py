"""demo_prep_003/demo.py with an optional session-end durability mode. NOT used for the 12/23 demo.

Without --deferred-sync this is demo_prep_003/demo.py unchanged: the same parser() and run(a), every
fsync as before.

--deferred-sync (off by default; results/fsync_eval_20261217_001, group C):
  * during the session, Python os.fsync/os.fdatasync in this process return at once, except
      - every call made from demo_prep_003/lease.py (lease, renewal yes/no, request_stop = STOP),
      - LEASE.json, STOP_REQUEST.json, END.json, the authorizations/ folder and its
        renew_N / declined_N / accepted_N / initial files, RF_AUTH* and AUTHORIZATION* (including the
        '.<name>.<random>' temporaries of atomic_json),
      - the parent-directory sync that follows a kept file on the same thread,
      - any descriptor whose path cannot be read (stays strict);
  * the native (p3_continuous_session, RF_RESERVATIONS.tsv, authorization consumption, its receipt) is
    a separate process and is not touched; p3-session authorize (physical mode) is a separate process too;
  * when run() has returned (native ended, receipts written), real fsync is restored and one
    syncfs(2) covers the session's filesystem. A failed syncfs turns the result into
    FAULT SESSION_END_SYNC_FAILED (TDM_RECEIPT.json rewritten). DURABILITY.json records the mode, the
    kept calls, the count of skipped calls and the syncfs result, written with real fsync;
  * CRC, SHA, descriptor checks and the RF limits (300 SENSE / 300 COMM / 19800 grids for 300 s) are
    those of demo_prep_003 and are not changed here.
scripts/demo-day-deferred --deferred-sync starts this entry; scripts/demo-day keeps demo_prep_003."""
import ctypes
import importlib.util
import os
from pathlib import Path
import re
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
V3_DIR = HERE.parent / 'demo_prep_003'
# Same import layout as running demo_prep_003/demo.py directly (its directory first on sys.path).
if sys.path and Path(sys.path[0] or '.').resolve() == HERE:
    sys.path[0] = str(V3_DIR)
else:
    sys.path.insert(0, str(V3_DIR))
_spec = importlib.util.spec_from_file_location('demo_prep_003_demo', V3_DIR / 'demo.py')
v3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v3)

from helix_isac.storage import atomic_json, descriptor  # noqa: E402  (src/ is on sys.path after v3)

LEASE_SOURCE = 'demo_prep_003/lease.py'
KEEP_NAMES = ('LEASE.json', 'STOP_REQUEST.json', 'END.json')
KEEP_NUMBERED = re.compile(r'(renew|declined|accepted)_\d+\.json')
KEEP_PREFIXES = ('RF_AUTH', 'AUTHORIZATION')
SCHEMA = 'P3_DEFERRED_SYNC_V1'


def keep_path(path):
    """True for the files the deferred mode keeps strict (see module docstring)."""
    head, base = os.path.split(path)
    if base == 'authorizations' or os.path.basename(head) == 'authorizations':
        return True
    name = base.lstrip('.')
    if any(name == k or name.startswith(k + '.') for k in KEEP_NAMES) or KEEP_NUMBERED.match(name):
        return True
    return name.startswith(KEEP_PREFIXES)


def from_lease(frame):
    while frame is not None:
        if frame.f_code.co_filename.endswith(LEASE_SOURCE):
            return True
        frame = frame.f_back
    return False


def syncfs(path):
    """One syncfs(2) on the filesystem holding path. Returns (rc, errno)."""
    libc = ctypes.CDLL(None, use_errno=True)
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        rc = libc.syncfs(fd)
        return rc, (ctypes.get_errno() if rc else 0)
    finally:
        os.close(fd)


class SessionEndSync:
    """Selective os.fsync / os.fdatasync for one process; install() before run(), restore() after."""

    def __init__(self):
        self.real_fsync, self.real_fdatasync = os.fsync, os.fdatasync
        self.kept = []
        self.skipped = 0
        self.lock = threading.Lock()
        self.local = threading.local()
        self.installed = False

    def wrap(self, real):
        def call(fd):
            try:
                path = os.readlink(f'/proc/self/fd/{fd}')
            except OSError:
                path = None
            last = getattr(self.local, 'last_dir', None)
            keep = path is None or keep_path(path) or from_lease(sys._getframe(1))
            follow = not keep and last is not None and path == last
            if not keep and not follow:
                self.local.last_dir = None
                with self.lock:
                    self.skipped += 1
                return None
            began = time.monotonic_ns()
            error = None
            try:
                return real(fd)
            except OSError as exc:
                error = exc.errno
                raise
            finally:
                with self.lock:
                    self.kept.append(dict(path=path, call=real.__name__, errno=error, start_ns=began,
                                          end_ns=time.monotonic_ns(), rule='KEEP' if keep else 'PARENT_DIR'))
                # Only a kept regular file arms the parent-directory rule, and only for the next call.
                self.local.last_dir = (os.path.dirname(path) if keep and path and error is None
                                       and not os.path.isdir(path) else None)
        call.__name__ = 'deferred_' + real.__name__
        return call

    def install(self):
        os.fsync, os.fdatasync = self.wrap(self.real_fsync), self.wrap(self.real_fdatasync)
        self.installed = True

    def restore(self):
        os.fsync, os.fdatasync = self.real_fsync, self.real_fdatasync
        self.installed = False


def finish(root, result, sync, sync_call=syncfs):
    """After run(): one syncfs, then the durability record (real fsync). Returns the result."""
    began, began_unix = time.monotonic_ns(), time.time_ns()
    try:
        rc, err = sync_call(root)
    except OSError as exc:
        rc, err = -1, exc.errno
    ended = time.monotonic_ns()
    record = dict(schema=SCHEMA, mode='SESSION_END', entry=descriptor(Path(__file__)),
                  base=descriptor(V3_DIR / 'demo.py'), lease_source=descriptor(V3_DIR / 'lease.py'),
                  rules=dict(lease_frames=LEASE_SOURCE, names=list(KEEP_NAMES), numbered=KEEP_NUMBERED.pattern,
                             prefixes=list(KEEP_PREFIXES), folder='authorizations', parent_dir='next call after a kept file',
                             native='separate process, unchanged'),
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
    p = v3.parser()
    p.description = __doc__
    p.add_argument('--deferred-sync', action='store_true',
                   help='Python fsync only for lease/renewal/STOP/authorization during the session; one syncfs at '
                        'the end (default off: demo_prep_003 behaviour)')
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    if not a.deferred_sync:
        return v3.run(a)
    sync = SessionEndSync()
    sync.install()
    try:
        result = v3.run(a)
    finally:
        sync.restore()
    root = a.output.resolve()
    if root.is_dir():
        result = finish(root, result, sync)
    return result


if __name__ == '__main__':
    result = main()
    print(result['status'], result['end_reason'], flush=True)
    sys.exit(int(result['status'] == 'FAULT'))
