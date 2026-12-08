"""V2.2 MATLAB IPC retains V2.1's source, checksum, worker and release contracts."""
from contextlib import ExitStack
import ctypes
import os
import select
import time

from controller import Decoder, Products, v2, descriptor, load, compute, atomic_json
from packed import Packed
import numpy as np
from proof import seal
from worker_timing import instrument


class Notify:
    def wait_json(self, path, timeout=120):
        start=time.monotonic_ns()
        cpu=ctypes.CDLL(None,use_errno=True)
        fd=cpu.inotify_init1(os.O_CLOEXEC|os.O_NONBLOCK)
        watch=cpu.inotify_add_watch(fd,os.fsencode(path.parent),0x80|0x100|0x8) if fd>=0 else -1
        try:
            if watch<0:
                return super().wait_json(path,timeout)
            end=time.monotonic()+timeout
            while True:
                self.check_stop()
                if path.is_file():return load(path)
                if self.process.poll() is not None:raise RuntimeError('MATLAB exited before '+path.name)
                left=end-time.monotonic()
                if left<=0:raise TimeoutError(path.name)
                if select.select([fd],[],[],min(left,.1))[0]:os.read(fd,65536)
        finally:
            if fd>=0:os.close(fd)
            self.wait_times.append(dict(path=str(path),begin=start,end=time.monotonic_ns(),inotify=watch>=0))


class FastEncoder(Notify,v2.RuntimeEncoderSession):
    def __init__(self,*args,**kw):
        self.wait_times=[]
        super().__init__(*args,**kw)
        self.wrapper=instrument(self.root,self.wrapper,'wrapper')


class FastDecoder(Notify,Decoder):
    def __init__(self,*args,**kw):
        self.wait_times=[]
        super().__init__(*args,**kw)
        self.worker=instrument(self.root,self.worker,'worker')


class FastProducts(Products):
    measure_signs = False

    def publish(self,receipt,txn=None):
        record=load(receipt)
        if record['role']=='COMM':
            with ExitStack() as pending:
                self.decoder_batch=pending.enter_context(self.timing.batch('decoder','decode_inputs'))
                self.pending_commit=pending
                try:return super().publish(receipt,txn)
                finally:self.pending_commit=None
        began=time.monotonic_ns()
        name=f"SENSE_{int(record['burst']):04d}"
        n=int(record['replay_copies'])
        with self.timing.phase('rd.verify_compute_save'):
            out=self.root/'maps'/name
            original,corrected,meta=compute(receipt.parent,n,self.settings['polarity_enabled'],
                                           conducted=True,packed=Packed(receipt.parent),measure_signs=self.measure_signs)
            out.mkdir(parents=True,exist_ok=False)
            meta['burst_receipt']=descriptor(receipt)
            for key,value in [('original',original),('corrected',corrected)]:
                if value is None:continue
                path=out/(key+'_dB.npy')
                with path.open('xb') as stream:
                    np.save(stream,value,allow_pickle=False)
                    stream.flush()
                    os.fsync(stream.fileno())
                meta[key]['array']=descriptor(path)
            atomic_json(out/'POLARITY.json',meta)
            self.latest_rd=descriptor(out/'POLARITY.json')
        self.maps+=1
        self.event(dict(role='SENSE',name=name,aperture=n,state=record['status'],w0_ordinal=0,
                        receipt=descriptor(receipt),capture_end_ns=int(record['capture_end_ns'])),began)

    def event(self,event,began):
        pending=getattr(self,'pending_commit',None)
        if pending is not None:
            if 'crc' in event:
                with self.timing.phase('decoder.seal_generation'):
                    event['decoder_proof']=seal(self.decoder,self.decoder.acknowledged-1,self.root/'decode_proof')
                self.decoder_batch.sealed_scratch=(self.decoder.root/'ipc',self.decoder.root/'jobs')
            pending.close()
        return super().event(event,began)
