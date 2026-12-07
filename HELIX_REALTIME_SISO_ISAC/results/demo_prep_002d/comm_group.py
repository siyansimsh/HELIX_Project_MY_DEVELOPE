"""Commit native IQ, its index and the verified worker proof together before publication."""
from contextlib import ExitStack
import os
from controller import Products, descriptor, load
from workers import FastProducts
from packed import Packed
from proof import seal

def sync_path(path):
    fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)

class GroupProducts(FastProducts):
    def __init__(self,*args):
        super().__init__(*args)
        for name in ('decode_proof','decode_inputs','frames'):
            (self.root/name).mkdir(exist_ok=False)
        sync_path(self.root)
        self.comm_pending=None

    def publish(self,receipt,txn=None):
        if load(receipt)['role']!='COMM':
            return super().publish(receipt,txn)
        if receipt.name!='CAPTURE.ready.json':
            raise ValueError('V2.3 worker requires native COMM capture handoff')
        folder=receipt.parent
        with ExitStack() as pending:
            group=pending.enter_context(self.timing.batch('decoder','decode_inputs','decode_proof','frames',
                                                         folder.relative_to(self.root)))
            self.comm_pending=receipt,group,pending
            try:
                return Products.publish(self,receipt,txn)
            finally:
                self.comm_pending=None

    def event(self,event,began):
        if self.comm_pending is not None:
            receipt,group,pending=self.comm_pending
            folder=receipt.parent
            if event['receipt']!=descriptor(receipt):
                raise ValueError('COMM capture changed during decode')
            if 'crc' in event:
                with self.timing.phase('decoder.seal_generation'):
                    event['decoder_proof']=seal(self.decoder,self.decoder.acknowledged-1,self.root/'decode_proof')
                group.sealed_scratch=(self.decoder.root/'ipc',self.decoder.root/'jobs')
            with self.timing.phase('comm.verify_group_commit'):
                Packed(folder,receipt_path=receipt)
                for path in (folder/'raw/iq.bin',folder/'Grid.index.json',receipt,folder/'raw',folder):
                    sync_path(path)
                # Batch.finish checks each sync result, including proof and its directory.
                pending.close()
                published=folder/'BURST.json'
                os.link(receipt,published)
                sync_path(folder)
                event['receipt']=descriptor(published)
        return Products.event(self,event,began)
