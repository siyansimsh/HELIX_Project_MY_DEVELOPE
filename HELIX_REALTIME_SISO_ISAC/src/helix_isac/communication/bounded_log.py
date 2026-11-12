"""Drain one child pipe while retaining a bounded byte tail."""
import os
import threading


class BoundedLog:
    def __init__(self,stream,capacity=65536):
        if type(capacity) is not int or not 4096<=capacity<=262144:raise ValueError('bounded log capacity must be 4..256KiB')
        self.stream,self.capacity=stream,capacity;self.tail=bytearray();self.total=0;self.error=None
        self.lock=threading.Lock();self.thread=threading.Thread(target=self._drain,name='isac-log-tail',daemon=True)
        self.thread.start()

    def _drain(self):
        try:
            while True:
                block=os.read(self.stream.fileno(),4096)
                if not block:return
                with self.lock:
                    self.total+=len(block);self.tail.extend(block)
                    if len(self.tail)>self.capacity:del self.tail[:-self.capacity]
        except BaseException as error:self.error=f'{type(error).__name__}: {error}'

    def snapshot(self):
        with self.lock:
            return dict(total_bytes=self.total,retained_bytes=len(self.tail),evicted_bytes=self.total-len(self.tail),
                capacity_bytes=self.capacity,reader_alive=self.thread.is_alive(),error=self.error),bytes(self.tail)

    def finish(self):
        self.thread.join(timeout=3)
        if not self.thread.is_alive():self.stream.close()
        return self.snapshot()
