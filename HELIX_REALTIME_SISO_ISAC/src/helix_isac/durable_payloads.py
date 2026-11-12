"""Bounded immutable payload barriers. Callers publish their IPC marker afterwards.

No all-or-nothing rename is promised: interrupted payloads stay unadmitted.
Every file is fsynced, then directory entries are synced before returning.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from itertools import islice
import os
from pathlib import Path
import tempfile
import threading
import time
from .storage import checked,report_payload_batch


class PayloadWriter:
    max_files=256
    max_bytes=8*1024*1024
    max_directories=2048

    def __init__(self,root,*,anchor,workers=4):
        if type(workers) is not int or not 1<=workers<=4:raise ValueError('payload workers must be 1..4')
        self.anchor=Path(anchor).resolve(strict=True);self.root=Path(root).resolve()
        if not self.anchor.is_dir() or not self.root.is_relative_to(self.anchor):raise ValueError('payload root escapes durable anchor')
        self.workers=workers;self.failed=False;self.lock=threading.Lock();self.directories={}
        self.root.mkdir(parents=True,exist_ok=True)
        # The caller supplies an existing durable anchor; establish the entire
        # new root path, including parent entries, rather than just the leaf.
        dirs=[];path=self.root
        while True:
            dirs.append(path)
            if path==self.anchor:break
            path=path.parent
        self._sync_directories(set(dirs));self._remember(dirs)

    @staticmethod
    def identity(path):
        stat=path.stat();return stat.st_dev,stat.st_ino

    def _remember(self,paths):
        for path in paths:self.directories[path]=self.identity(path)

    def _parents(self,paths):
        touched=set(paths);create=set()
        for original in paths:
            path=original
            while path not in self.directories:
                if not path.is_relative_to(self.root):raise ValueError('unknown payload directory outside root')
                create.add(path);touched.add(path);touched.add(path.parent);path=path.parent
            if self.identity(path)!=self.directories[path]:raise ValueError('payload directory identity changed')
        if len(set(self.directories)|touched)>self.max_directories:raise ValueError('payload directory budget exhausted')
        for directory in sorted(create,key=lambda x:len(x.parts)):directory.mkdir(exist_ok=True)
        return touched

    @staticmethod
    def _sync_directories(paths):
        elapsed=0
        for path in sorted(paths,key=lambda x:(-len(x.parts),str(x))):
            fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
            try:
                start=time.monotonic_ns();os.fsync(fd);elapsed+=time.monotonic_ns()-start
            finally:os.close(fd)
        return elapsed

    def _path(self,path):
        original=Path(path).absolute();path=original.resolve()
        if original!=path:raise ValueError('payload path must be canonical without symlinks')
        if not path.is_relative_to(self.root) or path==self.root:raise ValueError('payload path escapes root')
        return path

    @staticmethod
    def _stage(path,content,slot):
        fd,temporary=tempfile.mkstemp(prefix='.'+path.name+'.payload-',dir=path.parent)
        slot['temporary']=Path(temporary)
        try:
            with os.fdopen(fd,'wb') as stream:
                os.fchmod(stream.fileno(),0o600)
                stream.write(content);stream.flush();start=time.monotonic_ns()
                try:os.fsync(stream.fileno())
                finally:slot['file_fsync_ns']=time.monotonic_ns()-start
        except BaseException:
            if os.path.exists(temporary):os.unlink(temporary)
            raise

    @staticmethod
    def _sync_existing(pin,slot):
        path=checked(pin)
        with path.open('rb') as stream:
            before=os.fstat(stream.fileno());start=time.monotonic_ns()
            try:os.fsync(stream.fileno())
            finally:slot['file_fsync_ns']=time.monotonic_ns()-start
            digest=hashlib.sha256()
            for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
            after=os.fstat(stream.fileno())
        if (before.st_dev,before.st_ino)!=(path.stat().st_dev,path.stat().st_ino) or \
           before.st_size!=after.st_size or after.st_size!=pin['size_bytes'] or digest.hexdigest()!=pin['sha256']:
            raise ValueError('worker payload identity changed during persistence barrier')

    @staticmethod
    def _publish(items,slots,check_stop):
        for (path,_),slot in zip(items,slots):
            check_stop()
            # No replacement of an already published artifact, even if it
            # appeared after preflight. Native immutable outputs use this too.
            os.link(slot['temporary'],path);os.unlink(slot['temporary'])

    def write(self,items,*,check_stop=lambda:None):
        items=list(islice(items,self.max_files+1))
        if len(items)>self.max_files:raise ValueError('payload file budget rejected')
        items=[(self._path(path),content) for path,content in items]
        if any(type(content) is not bytes for _,content in items):raise ValueError('immutable payload bytes required')
        return self._run(items,None,check_stop)

    def sync_existing(self,pins,*,check_stop=lambda:None):
        pins=list(islice(pins,self.max_files+1))
        if len(pins)>self.max_files or any(type(pin.get('size_bytes')) is not int or pin['size_bytes']<0 for pin in pins):
            raise ValueError('payload descriptor size/count rejected')
        pins=[dict(pin,path=str(self._path(pin['path']))) for pin in pins]
        return self._run([(Path(pin['path']),None) for pin in pins],pins,check_stop)

    def _run(self,items,pins,check_stop):
        paths=[path for path,_ in items];size=sum(len(data) for _,data in items) if pins is None else sum(p['size_bytes'] for p in pins)
        if not 1<=len(items)<=self.max_files or size>self.max_bytes or len(set(paths))!=len(paths):
            raise ValueError('payload file/byte/duplicate budget rejected')
        if pins is None and any(os.path.lexists(path) for path in paths):raise FileExistsError('immutable payload already exists')
        if not self.lock.acquire(blocking=False):raise RuntimeError('payload writer already has a batch in flight')
        start=time.monotonic_ns();slots=[{} for _ in items];stage_ns=directory_ns=0;status='FAILED'
        try:
            if self.failed:raise RuntimeError('payload writer failed; preserve root and start a fresh session')
            check_stop()
            if self.identity(self.root)!=self.directories[self.root]:raise ValueError('payload root identity changed')
            parents=self._parents({path.parent for path in paths})
            staged_at=time.monotonic_ns();error=None
            with ThreadPoolExecutor(max_workers=min(self.workers,len(items)),thread_name_prefix='isac-payload') as pool:
                futures=[pool.submit(self._stage,path,data,slot) if pins is None else pool.submit(self._sync_existing,pin,slot)
                    for (path,data),pin,slot in zip(items,pins or [None]*len(items),slots)]
                for future in futures:
                    try:future.result()
                    except BaseException as problem:
                        if error is None:error=problem
            stage_ns=time.monotonic_ns()-staged_at
            if error is not None:raise error
            check_stop()
            if pins is None:self._publish(items,slots,check_stop)
            directory_ns=self._sync_directories(parents);self._remember(parents)
            check_stop();status='PASS'
            return dict(files=len(items),bytes=size)
        except BaseException:
            self.failed=True;raise
        finally:
            cleanup_error=None
            for slot in slots:
                temporary=slot.get('temporary')
                try:
                    if temporary is not None and temporary.exists():temporary.unlink()
                except OSError as problem:cleanup_error=cleanup_error or problem
            self.lock.release()
            was_success=status=='PASS'
            if cleanup_error is not None:self.failed=True;status='FAILED'
            report_payload_batch(dict(operation='create' if pins is None else 'sync_existing',status=status,
                files=len(items),bytes=size,workers=min(self.workers,len(items)),wall_ns=time.monotonic_ns()-start,
                staging_wall_ns=stage_ns,file_fsync_sum_ns=sum(s.get('file_fsync_ns',0) for s in slots),directory_fsync_ns=directory_ns))
            if cleanup_error is not None and was_success:raise cleanup_error


def camera_writer(root,results_anchor):
    """Production uses the established results root; standalone fixtures use their existing temp root."""
    root=Path(root).resolve();anchor=Path(results_anchor).resolve()
    if not root.is_relative_to(anchor):
        anchor=root
        while not anchor.exists():anchor=anchor.parent
    return PayloadWriter(root,anchor=anchor)
