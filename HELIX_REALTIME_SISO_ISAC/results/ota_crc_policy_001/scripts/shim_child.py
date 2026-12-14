"""demo.py on the loopback shim, with chosen COMM bursts answered by the recorded OTA capture of 2026-12-14.

CRC_FAIL_COMM="1,4" (environment) selects COMM ordinals (1 = first COMM burst of the session). Both RX
windows of such a burst are replaced, before they leave the emulator, by w0 and w1 of Burst_3 of
tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot1_1797250713199324403 (the real CRC failure). The production
decoder then reaches its own verdict on those bytes: no verdict, event or receipt is faked here.
Everything else is the unmodified demo.py command line. Loopback only: no board, no RF.
"""
import hashlib
import os
from pathlib import Path
import sys

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R/'demo_prep_003'))
import demo
from capture import InjectionBoard, atomic_json

SOURCE = R/'tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot1_1797250713199324403/p3_run/Burst_3/raw/iq.bin'
SHA = 'e406a68e3fde5f2b1c8722ccfd002e2784a0b3157f5d10da44e6b317b5a9f00b'
COPIES = 0xB000C010
GRID = 97440


class RecordedFailure(InjectionBoard):
    def __init__(self, *args):
        super().__init__(*args)
        data = SOURCE.read_bytes()
        if hashlib.sha256(data).hexdigest() != SHA or len(data) != 2*GRID:
            raise ValueError('recorded capture identity')
        self.recorded = [data[:GRID], data[GRID:]]
        self.fail = {int(v) for v in os.environ.get('CRC_FAIL_COMM', '').split(',') if v}
        self.comm = {}              # triggerTX ordinal -> COMM ordinal
        self.sent = {}
        self.replaced = []

    def _serve_rx(self):
        burst = self.commands['triggerTX']
        if self.registers.get(COPIES) == 2 and burst not in self.comm:
            self.comm[burst] = len(self.comm)+1
        while self.rx_pending and self.rx_queue:
            number, raw = self.rx_queue[0]
            window = self.sent.get(number, 0)
            self.sent[number] = window+1
            if self.comm.get(number) in self.fail:
                self.rx_queue[0] = (number, self.recorded[window])
                self.replaced.append(dict(burst=number, comm=self.comm[number], window=window))
            # One window per pass, so each one is looked at before it is sent.
            rest, pending = list(self.rx_queue)[1:], self.rx_pending
            while len(self.rx_queue) > 1:
                self.rx_queue.pop()
            super()._serve_rx()
            self.rx_queue.extend(rest)
            if self.rx_pending not in (pending-1, 0):
                raise RuntimeError('emulator RX accounting')

    def __exit__(self, *args):
        super().__exit__(*args)
        atomic_json(self.root/'CRC_INJECTION.json', dict(source=str(SOURCE), sha256=SHA, requested=sorted(self.fail),
                                                         comm_bursts=self.comm, replaced=self.replaced, scope='OFFLINE_SHIM'))


demo.InjectionBoard = RecordedFailure
if __name__ == '__main__':
    result = demo.run(demo.parser().parse_args())
    print(result['status'], result['end_reason'], flush=True)
    sys.exit(int(result['status'] == 'FAULT'))
