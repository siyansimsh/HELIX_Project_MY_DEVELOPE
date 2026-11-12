"""Bounded latest-first queues; slow consumers never wait in acquisition."""
import queue
import threading


class LatestQueue:
    def __init__(self, capacity: int = 2):
        if capacity < 1:
            raise ValueError('queue capacity must be positive')
        self.queue = queue.Queue(capacity)
        self.dropped = 0
        self.lock = threading.Lock()

    def put(self, item):
        with self.lock:
            try:
                self.queue.put_nowait(item)
            except queue.Full:
                try:
                    self.queue.get_nowait()
                    self.dropped += 1
                except queue.Empty:
                    pass  # Consumer drained it after the failed put.
                self.queue.put_nowait(item)

    def get(self, timeout=0.1):
        return self.queue.get(timeout=timeout)
