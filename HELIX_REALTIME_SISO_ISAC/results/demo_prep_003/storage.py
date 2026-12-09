"""Rolling payload retention for a fresh V3 session. JSON evidence is permanent."""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import threading
import zipfile

from helix_isac.storage import atomic_json, descriptor, load


class DiskLimit(Exception):
    pass


class Retention:
    def __init__(self,root,keep,cap,external=(),*,keep_all_sense=False):
        self.root=root
        self.keep_all_sense=keep_all_sense
        self.keep=keep
        self.cap=cap
        self.lock=threading.RLock()
        self.groups={'SENSE':deque(),'COMM':deque()}
        self.latest={}
        self.bursts=0
        self.high_water=0
        self.retired=0
        self.worker=ThreadPoolExecutor(max_workers=1,thread_name_prefix='retire-evidence')
        self.pending=None
        self.counter_lock=threading.Lock()
        # Charge only growth during this demo. The logger belongs to the operator.
        self.logs={}
        for path in dict.fromkeys(Path(p).resolve() for p in external):
            if path.is_relative_to(root):continue
            st=path.stat()
            if not path.is_file():raise ValueError('regular evidence log required')
            self.logs[path]=dict(inode=st.st_ino,last=st.st_size,initial=st.st_size,charged=0)

    def external_usage(self):
        with self.lock:
            for path,row in self.logs.items():
                st=path.stat()
                delta=st.st_size-row['last'] if st.st_ino==row['inode'] and st.st_size>=row['last'] else st.st_size
                row.update(inode=st.st_ino,last=st.st_size,charged=row['charged']+delta)
            return sum(row['charged'] for row in self.logs.values())

    def size(self):
        inodes=set()
        total=0
        folders=[self.root]
        info=self.root.stat()
        inodes.add((info.st_dev,info.st_ino))
        total=max(info.st_size,info.st_blocks*512)
        while folders:
            folder=folders.pop()
            try:
                with os.scandir(folder) as entries:
                    for entry in entries:
                        try:st=entry.stat(follow_symlinks=False)
                        except FileNotFoundError:continue
                        key=(st.st_dev,st.st_ino)
                        if key in inodes:continue
                        inodes.add(key)
                        total+=max(st.st_size,st.st_blocks*512)
                        if entry.is_dir(follow_symlinks=False):folders.append(entry.path)
            except FileNotFoundError:
                continue  # The worker retired a transient directory during the scan.
        return total

    def admit(self,extra=0):
        with self.lock:
            if self.pending is not None and self.pending.done():self.barrier()
            used=self.size()+self.external_usage()
            self.high_water=max(self.high_water,used)
            # Includes a 64-window IQ pack, worker proof, final CSV and receipts.
            reserve=20*1024**2+96*1024*self.bursts+extra
            fs=os.statvfs(self.root)
            if used+reserve>=self.cap or fs.f_bavail*fs.f_frsize<reserve:
                if self.pending is not None:
                    self.barrier()
                    return self.admit(extra)
                raise DiskLimit(f'DISK_LIMIT used={used} reserved={reserve} cap={self.cap}')

    def barrier(self):
        with self.lock:
            if self.pending is not None:
                self.pending.result()
                self.pending=None

    def close(self):
        try:self.barrier()
        finally:self.worker.shutdown(wait=True)

    def retire(self,label,paths):
        entries=[]
        for p in sorted(set(paths)):
            if not p.is_file():continue
            if p.resolve()!=p or not p.is_relative_to(self.root) or p.suffix not in ('.bin','.npy','.jpg','.tb','.zip'):
                raise ValueError('retention payload path: '+str(p))
            pin=descriptor(p)
            if p.suffix=='.zip':
                with zipfile.ZipFile(p) as z:
                    pin['archived_receipts']={n:json.loads(z.read(n)) for n in z.namelist() if n.endswith('.json')}
                    pin['members']={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
            entries.append(pin)
        if not entries:return
        # Journal reaches disk before unlink. Only typed, per-generation payloads can get here.
        summary=self.root/'retired'/f'{label}.json'
        if summary.exists():raise ValueError('duplicate retirement')
        atomic_json(summary,dict(group=label,payloads=entries))
        for pin in entries:Path(pin['path']).unlink()
        with self.counter_lock:self.retired+=len(entries)

    def capture(self,role,label,paths,frame=None):
        with self.lock:
            self.bursts+=1
            q=self.groups[role]
            if role=='COMM' and q and q[-1][0]==frame:
                q[-1][2].extend(paths)
            else:q.append((frame,label,list(paths)))
            if role=='SENSE' and self.keep_all_sense:
                return
            while len(q)>self.keep:
                _,old,items=q.popleft()
                held={p for group in self.groups.values() for _,_,ps in group for p in ps}
                self.barrier()
                expired=[p for p in items if p not in held and p not in self.latest.values()]
                self.pending=self.worker.submit(self.retire,old,expired)

    def display(self,key,path):
        # A last good image can survive a camera outage and several degraded frames.
        old=self.latest.get(key)
        self.latest[key]=path
        if old and old!=path and not any(old in ps for group in self.groups.values() for _,_,ps in group):
            self.retire('display_'+key+'_'+old.parent.name+'_'+old.stem,[old])
