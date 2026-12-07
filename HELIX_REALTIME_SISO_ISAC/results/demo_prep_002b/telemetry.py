"""CLOCK_MONOTONIC controller phases and 1 Hz procfs observations."""
from contextlib import contextmanager
from contextvars import ContextVar
import json
import os
from pathlib import Path
import threading
import time

now=time.monotonic_ns
scope=ContextVar('tdm_phase',default=('session',0,0))

class Telemetry:
    def __init__(self,root):
        self.root=root
        self.stop=threading.Event()
        self.lock=threading.Lock()
        self.stream=(root/'HOST_TIMES.jsonl').open('x',buffering=65536)
        self.device=(os.major(root.stat().st_dev),os.minor(root.stat().st_dev))
        self.fsync=os.fsync
        self.burst=self.cycle=0

    def emit(self,kind,**fields):
        phase,cycle,burst=scope.get()
        with self.lock:
            self.stream.write(json.dumps(dict(kind=kind,phase=phase,cycle=cycle,burst=burst,**fields),separators=(',',':'))+'\n')

    @contextmanager
    def phase(self,name):
        token=scope.set((name,self.cycle,self.burst))
        begin=now()
        try: yield
        finally:
            self.emit('span',start_ns=begin,end_ns=now())
            scope.reset(token)

    def measured_sync(self,fd):
        begin=now()
        try: return self.fsync(fd)
        finally:
            end=now()
            path=os.readlink('/proc/self/fd/'+str(fd))
            self.emit('python_fsync',path=path,start_ns=begin,end_ns=end)

    def sample(self):
        with (self.root/'SYSTEM.jsonl').open('x',buffering=1) as f:
            while True:
                cpu=Path('/proc/stat').read_text().splitlines()[0].split()[1:]
                disks={}
                for line in Path('/proc/diskstats').read_text().splitlines():
                    major,minor,name,*values=line.split()
                    if (int(major),int(minor))==self.device or (name.startswith('nvme') and 'p' not in name):
                        disks[name]=list(map(int,values))
                row=dict(monotonic_ns=now(),cpu_jiffies=list(map(int,cpu)),diskstats=disks,
                         loadavg=Path('/proc/loadavg').read_text().split()[:3])
                f.write(json.dumps(row,separators=(',',':'))+'\n')
                with self.lock:self.stream.flush()
                if self.stop.wait(1):break

    def __enter__(self):
        self.thread=threading.Thread(target=self.sample,name='TDM-system-sampler')
        self.thread.start();os.fsync=self.measured_sync
        return self

    def __exit__(self,*_):
        os.fsync=self.fsync
        self.stop.set();self.thread.join()
        self.stream.close()
