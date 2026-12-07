"""Rolling payload retention for a fresh V3 session. JSON evidence is permanent."""
from collections import deque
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
    def __init__(self,root,keep,cap,external=()):
        self.root=root
        self.keep=keep
        self.cap=cap
        self.lock=threading.RLock()
        self.groups={'SENSE':deque(),'COMM':deque()}
        self.latest={}
        self.bursts=0
        self.high_water=0
        self.retired=0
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
        for folder,dirs,files in os.walk(self.root,followlinks=False):
            for name in ['.']+files:
                try:st=os.lstat(Path(folder)/name)
                except FileNotFoundError:continue
                if st.st_ino not in inodes:
                    total+=max(st.st_size,st.st_blocks*512)
                    inodes.add(st.st_ino)
        return total

    def admit(self,extra=0):
        with self.lock:
            used=self.size()+self.external_usage()
            self.high_water=max(self.high_water,used)
            # Includes a 64-window IQ pack, worker proof, final CSV and receipts.
            reserve=20*1024**2+96*1024*self.bursts+extra
            fs=os.statvfs(self.root)
            if used+reserve>=self.cap or fs.f_bavail*fs.f_frsize<reserve:
                raise DiskLimit(f'DISK_LIMIT used={used} reserved={reserve} cap={self.cap}')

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
        self.retired+=len(entries)

    def capture(self,role,label,paths,frame=None):
        with self.lock:
            self.bursts+=1
            q=self.groups[role]
            if role=='COMM' and q and q[-1][0]==frame:
                q[-1][2].extend(paths)
            else:q.append((frame,label,list(paths)))
            while len(q)>self.keep:
                _,old,items=q.popleft()
                held={p for group in self.groups.values() for _,_,ps in group for p in ps}
                self.retire(old,[p for p in items if p not in held and p not in self.latest.values()])

    def display(self,key,path):
        # A last good image can survive a camera outage and several degraded frames.
        old=self.latest.get(key)
        self.latest[key]=path
        if old and old!=path and not any(old in ps for group in self.groups.values() for _,_,ps in group):
            self.retire('display_'+key+'_'+old.parent.name+'_'+old.stem,[old])
