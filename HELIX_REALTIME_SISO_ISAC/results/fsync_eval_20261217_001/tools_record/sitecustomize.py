"""Measurement-only (fsync_eval_20261217_001 groups C and D). Source files are not modified.

Python: os.fsync / os.fdatasync stay real only for the sites the draft keeps strict, and return at once
for every other site:
  P9  lease, renewal and STOP: any call made from demo_prep_003/lease.py, and the files LEASE.json,
      STOP_REQUEST.json, END.json, authorizations/{renew,declined,accepted}_N.json (and their
      atomic_json temporaries '.<name>.<random>'), the authorizations/ directory, RF_AUTH* / AUTHORIZATION*;
  the parent-directory sync that atomic_json issues right after a kept file (same thread).
Kept calls are appended to $HELIX_FSYNC_KEEP_LOG. The path comes from /proc/self/fd.
Group D also sets HELIX_NOFSYNC_SO (keepsync.so): it is appended to the LD_PRELOAD that
demo_prep_003/capture.py gives the loopback native (capture.py replaces LD_PRELOAD with the shim).
The system sitecustomize (apport hook) still runs."""
import os, re, runpy, subprocess, sys, threading

_real_fsync, _real_fdatasync = os.fsync, os.fdatasync
_NAMES = ('LEASE.json', 'STOP_REQUEST.json', 'END.json')
_NUMBERED = re.compile(r'(renew|declined|accepted)_\d+\.json')
_local = threading.local()
_LOG = os.environ.get('HELIX_FSYNC_KEEP_LOG')


def _path(fd):
    try:
        return os.readlink(f'/proc/self/fd/{fd}')
    except OSError:
        return None


def _keep_name(path):
    head, base = os.path.split(path)
    if base == 'authorizations' or os.path.basename(head) == 'authorizations':
        return True
    b = base.lstrip('.')
    if any(b == k or b.startswith(k + '.') for k in _NAMES) or _NUMBERED.match(b):
        return True
    return b.startswith(('RF_AUTH', 'AUTHORIZATION'))


def _from_lease():
    f = sys._getframe(2)
    while f is not None:
        if f.f_code.co_filename.endswith('demo_prep_003/lease.py'):
            return True
        f = f.f_back
    return False


def _note(path, rc):
    if not _LOG:
        return
    fd = os.open(_LOG, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_CLOEXEC, 0o644)
    try:
        os.write(fd, f'python\t{os.getpid()}\t{rc}\t{path}\n'.encode())
    finally:
        os.close(fd)


def _selective(real):
    def call(fd):
        path = _path(fd)
        last = getattr(_local, 'last_dir', None)
        keep = path is None or _keep_name(path) or _from_lease()
        follow = not keep and last is not None and path == last
        if not keep and not follow:
            _local.last_dir = None
            return None
        try:
            result = real(fd)
        except OSError as error:
            _note(path, error.errno)
            raise
        _note(path, 0)
        # Only a kept regular file arms the parent-directory rule, and only for the very next call.
        _local.last_dir = os.path.dirname(path) if (keep and path and not os.path.isdir(path)) else None
        return result
    return call


os.fsync = _selective(_real_fsync)
os.fdatasync = _selective(_real_fdatasync)

_SO = os.environ.get('HELIX_NOFSYNC_SO')
_init = subprocess.Popen.__init__
def _popen(self, args, *a, **kw):
    env = kw.get('env')
    if _SO and env is not None and 'p3_offline_shim' in env.get('LD_PRELOAD', ''):
        env = dict(env); env['LD_PRELOAD'] = env['LD_PRELOAD'] + ':' + _SO; kw['env'] = env
    return _init(self, args, *a, **kw)
subprocess.Popen.__init__ = _popen
if os.path.isfile('/usr/lib/python3.10/sitecustomize.py'):
    runpy.run_path('/usr/lib/python3.10/sitecustomize.py')
