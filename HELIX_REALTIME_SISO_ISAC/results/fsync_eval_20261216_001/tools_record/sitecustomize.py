"""Measurement-only (fsync_eval B group): os.fsync/os.fdatasync become no-ops in every Python process
started with this directory on PYTHONPATH, and the loopback native started by demo_prep_003/capture.py
gets HELIX_NOFSYNC_SO appended to the LD_PRELOAD that capture.py sets (it replaces LD_PRELOAD with the shim).
The system sitecustomize (apport hook) still runs. Source files are not modified."""
import os, runpy, subprocess
os.fsync = lambda fd: None
os.fdatasync = lambda fd: None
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
