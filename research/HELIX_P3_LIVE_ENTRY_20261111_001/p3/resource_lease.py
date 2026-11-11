"""Extend the original canonical board lock through worker/capture cleanup."""
from contextlib import contextmanager
import fcntl
import subprocess


class InheritedProcesses:
    """Only add the already-held lock FD; argv, environment and waits stay original."""
    def __init__(self, original, fd):
        self.original, self.fd = original, fd

    def __getattr__(self, name):
        return getattr(self.original, name)

    def Popen(self, *args, **kwargs):
        kwargs['pass_fds'] = tuple(sorted(set(kwargs.get('pass_fds', ())) | {self.fd}))
        return self.original.Popen(*args, **kwargs)


@contextmanager
def capture_lease(parent, manager_module):
    # Authorization has already passed. Reuse exactly this open-file description
    # inside parent.execute, so its original flock cannot self-conflict.
    with parent.LOCK.open('a+') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        if getattr(parent, '_capture_owner_lock', None) is not None:
            raise RuntimeError('CAPTURE_OWNER_ALREADY_PRESENT')
        old_pd, old_manager = parent.pd.subprocess, manager_module.subprocess
        parent._capture_owner_lock = lock
        parent.pd.subprocess = InheritedProcesses(old_pd, lock.fileno())
        manager_module.subprocess = InheritedProcesses(old_manager, lock.fileno())
        try:
            yield lock
        finally:
            manager_module.subprocess = old_manager
            parent.pd.subprocess = old_pd
            parent._capture_owner_lock = None


@contextmanager
def parent_lock(parent_lock_path, owned):
    if owned is None or owned.closed:
        raise RuntimeError('USE_LOW_TIME_CAPTURE_COORDINATOR_WITH_BOARD_LEASE')
    from pathlib import Path
    if Path(f'/proc/self/fd/{owned.fileno()}').resolve() != parent_lock_path.resolve():
        raise RuntimeError('CAPTURE_OWNER_LOCK_IDENTITY')
    yield owned
