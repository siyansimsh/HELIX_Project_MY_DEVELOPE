"""Group worker IPC barriers at the encoder release and decoder publication boundaries."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import os
from pathlib import Path
import stat
import threading
import time
from telemetry import Telemetry


class Batch:
    def __init__(self, roots):
        self.roots = tuple(roots)
        self.fds = {}
        self.sealed_scratch = ()
        self.lock = threading.Lock()

    def hold(self, fd, path):
        if not any(path.is_relative_to(root) for root in self.roots):
            return False
        info = os.fstat(fd)
        key = info.st_dev, info.st_ino
        with self.lock:
            if key not in self.fds:
                self.fds[key] = (os.dup(fd), path, stat.S_ISDIR(info.st_mode))
        return True

    def finish(self, timing):
        items = list(self.fds.values())
        def sync(item):
            fd, path, _ = item
            begin = time.monotonic_ns()
            timing.fsync(fd)
            timing.emit('python_fsync', start_ns=begin, end_ns=time.monotonic_ns(), path=str(path),
                        group_commit=True, owner_cycle=self.cycle, owner_burst=self.burst)
        try:
            # Every retained inode has reached stable storage before the outer publication.
            # Paths in sealed_scratch already have a verified, durable generation archive.
            persistent=[item for item in items if not any(
                item[1].is_relative_to(root) for root in self.sealed_scratch)]
            with ThreadPoolExecutor(max_workers=timing.sync_workers) as pool:
                list(pool.map(sync, persistent))
        finally:
            for fd, _, _ in items:os.close(fd)


class SessionTiming(Telemetry):
    sync_workers=8
    def __init__(self, root):
        self.labels=threading.local()
        self.active_batches=[]
        self.batch_lock=threading.Lock()
        super().__init__(root)

    @property
    def cycle(self):return getattr(self.labels,'cycle',0)
    @cycle.setter
    def cycle(self,value):self.labels.cycle=value
    @property
    def burst(self):return getattr(self.labels,'burst',0)
    @burst.setter
    def burst(self,value):self.labels.burst=value

    @contextmanager
    def batch(self, *names):
        work=Batch(self.root/name for name in names)
        work.cycle,work.burst=self.cycle,self.burst
        with self.batch_lock:self.active_batches.append(work)
        try:
            yield work
        finally:
            with self.batch_lock:self.active_batches.remove(work)
            with self.phase('ipc.group_commit'):
                work.finish(self)

    def measured_sync(self, fd):
        path=Path(os.readlink('/proc/self/fd/'+str(fd)))
        with self.batch_lock:
            for work in self.active_batches:
                if work.hold(fd,path):
                    return
        return super().measured_sync(fd)
