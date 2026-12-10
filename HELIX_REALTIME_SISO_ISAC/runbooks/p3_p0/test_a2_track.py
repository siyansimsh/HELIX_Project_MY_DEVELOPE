"""Offline test of a2_track.py against a loopback model of the csr_002-qualified A2 CSR.

The model follows a2_config_source/a2_config_sink and the SSB_AXI_LITE overlay: TRACK_CFG
reset 2, readback of the AXI shadow, application only while TX and the packet path are
idle, and enable cleared unless R1[16:0] == 30945 and R0[13:0] <= 16379. The cases follow
the order of tests/rtl/rx_tracking/a2_csr_tb.sv (results/rx_tracking_a2_impl_001/csr_002).
No board, no network beyond 127.0.0.0/8.
"""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading

HERE = Path(__file__).resolve().parent
CLI = HERE / 'a2_track.py'
CSR_RECEIPT = HERE.parents[1] / 'results/rx_tracking_a2_impl_001/csr_002/RECEIPT.json'
BASE = 0xB0009000


class A2Model:
    def __init__(self, a2=True):
        self.a2 = a2
        self.reset()
        self.tx_busy = False
        self.counts = (0, 0)
        self.commands = []
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('127.0.0.1', 0))
        self.port = self.sock.getsockname()[1]
        self.stop = threading.Event()
        threading.Thread(target=self.serve, daemon=True).start()

    def reset(self):
        """AXI reset: shadow 2; the link's reset request clears R0/R1 and requests 2."""
        self.r0 = self.r1 = 0
        self.cfg = self.requested = 2
        self.active = 2

    def apply(self):
        if not self.tx_busy:
            self.active = self.requested
            if (self.r1 & 0x1FFFF) != 30945 or (self.r0 & 0x3FFF) > 16379:
                self.active &= ~1

    def state(self):
        return (self.active >> 0 & 1) << 3 | self.active

    def serve(self):
        self.sock.settimeout(0.1)
        while not self.stop.is_set():
            try:
                data, peer = self.sock.recvfrom(65535)
            except socket.timeout:
                continue
            self.commands.append(data)
            words = data.decode('ascii').split()
            if words[0] == 'writeReg':
                a, v = int(words[1], 16), int(words[2])
                if a == BASE:
                    self.r0 = v
                elif a == BASE + 4:
                    self.r1 = v
                elif a == BASE + 0x28 and self.a2:
                    self.cfg = self.requested = v & 7
                self.apply()
            elif words[0] == 'readReg':
                a = int(words[1], 16)
                self.apply()
                v = {BASE: self.r0, BASE + 4: self.r1}.get(a, 0)
                if self.a2:
                    v = {BASE + 0x28: self.cfg, BASE + 0x2C: self.state(),
                         BASE + 0x30: self.counts[1] << 16 | self.counts[0],
                         BASE + 0x34: 0}.get(a, v)
                self.sock.sendto(v.to_bytes(4, 'little'), peer)

    def close(self):
        self.stop.set()
        self.sock.close()


def cli(model, out, *args):
    p = subprocess.run([sys.executable, '-B', str(CLI), *args, '--output', str(out), '--host', '127.0.0.2',
                        '--board', '127.0.0.1', '--port', str(model.port), '--timeout', '1'],
                       capture_output=True, text=True)
    receipt = json.loads(out.read_text()) if out.exists() else None
    return p.returncode, receipt, p.stdout + p.stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    out = a.output.resolve()
    if out.exists():
        raise SystemExit('output exists')
    results, failures = [], []
    with tempfile.TemporaryDirectory(prefix='claude-a2-track-') as tmp:
        tmp = Path(tmp)
        counter = iter(range(1000))

        def case(name, model, args, code, verdict=None, check=None):
            path = tmp / f'{next(counter):02d}.json'
            rc, r, text = cli(model, path, *args)
            ok = rc == code and (verdict is None or (r and r['verdict'] == verdict)) and (check is None or check(r))
            results.append(dict(case=name, args=list(args), returncode=rc, verdict=r and r['verdict'],
                                applied=r and r.get('after', {}).get('applied'), reasons=r and r['reasons'], ok=ok))
            if not ok:
                failures.append(name + ': ' + text.strip()[-300:])
            return r

        m = A2Model()
        try:
            case('cold reset reads OFF K=2 (tb: 0x28=2, 0x2c applied 2)', m, ['read', '--expect', 'off'], 0, 'PASS',
                 lambda r: r['after']['applied'] == dict(enable=False, k=2) and r['after']['tracker_state'] == 'DISABLED')
            case('ON before R0/R1 are written is not applied (tb: R1=16 keeps enable 0)', m,
                 ['set', '--mode', 'on', '--k', '2'], 1, 'FAIL', lambda r: r['after']['applied']['enable'] is False)
            m.r0, m.r1 = 10392, 30945  # the session init writes these
            case('ON K=2 after the LOW profile is written (tb: 0x2b)', m, ['set', '--mode', 'on', '--k', '2'], 0, 'PASS',
                 lambda r: r['written']['value'] == 3 and r['after']['applied'] == dict(enable=True, k=2))
            m.tx_busy = True
            case('K=3 written while TX is active is held (tb: gate=1 keeps 0x2b)', m, ['set', '--mode', 'on', '--k', '3'],
                 1, 'FAIL', lambda r: r['after']['requested']['k'] == 3 and r['after']['applied']['k'] == 2)
            m.tx_busy = False
            case('K=3 applies once TX and the packet path are idle (tb: 0x2e analog)', m,
                 ['read', '--expect', 'on', '--k', '3'], 0, 'PASS')
            m.r0 = 16380
            case('R0 above 16379 clears enable (tb: R0=16380)', m, ['read', '--expect', 'on', '--k', '3'], 1, 'FAIL',
                 lambda r: r['after']['applied']['enable'] is False)
            m.r0 = 10392
            case('R0 back to 10392 restores ON (tb: R0=10392)', m, ['read', '--expect', 'on', '--k', '3'], 0, 'PASS')
            case('ON K=4 and K=1 encodings', m, ['set', '--mode', 'on', '--k', '4'], 0, 'PASS',
                 lambda r: r['written']['value'] == 7)
            case('ON K=1', m, ['set', '--mode', 'on', '--k', '1'], 0, 'PASS', lambda r: r['written']['value'] == 1)
            case('OFF K=2 returns to the reset value', m, ['set', '--mode', 'off', '--k', '2'], 0, 'PASS',
                 lambda r: r['written']['value'] == 2 and r['after']['tracker_state'] == 'DISABLED')
            m.r0, m.r1 = 10392, 30945
            case('ON K=2 again', m, ['set', '--mode', 'on'], 0, 'PASS')
            m.reset()
            case('an AXI reset during a session is caught by the post-session read (tb: 9 resets)', m,
                 ['read', '--expect', 'on'], 1, 'FAIL', lambda r: r['after']['requested'] == dict(enable=False, k=2))
            m.counts = (5, 1)
            case('plain read reports counters without a verdict', m, ['read'], 0, 'INFO',
                 lambda r: (r['after']['misses'], r['after']['losses']) == (5, 1))
            sent = [c for c in m.commands if c.startswith(b'writeReg')]
            exact = sent[0] == b'writeReg 0xB0009028 3  \n' and b'readReg 0xB0009028  \n' in m.commands
            results.append(dict(case='command bytes match the native session format', ok=exact,
                                first_write=sent[0].decode(), writes_only_track_cfg=all(c.startswith(b'writeReg 0xB0009028 ') for c in sent)))
            if not exact or not all(c.startswith(b'writeReg 0xB0009028 ') for c in sent):
                failures.append('command bytes')
            path = tmp / 'exists.json'
            path.write_text('{}')
            rc, _, _ = cli(m, path, 'read')
            results.append(dict(case='refuses to overwrite a receipt', returncode=rc, ok=rc != 0))
            if rc == 0:
                failures.append('overwrite')
        finally:
            m.close()
        legacy = A2Model(a2=False)
        try:
            legacy.r0, legacy.r1 = 10392, 30945
            case('a non-A2 image (TRACK_CFG reads 0) fails', legacy, ['set', '--mode', 'on'], 1, 'FAIL')
        finally:
            legacy.close()
        for k in ('0', '5'):
            rc = subprocess.run([sys.executable, '-B', str(CLI), 'set', '--mode', 'on', '--k', k, '--output',
                                 str(tmp / 'k.json')], capture_output=True).returncode
            results.append(dict(case=f'K={k} rejected', returncode=rc, ok=rc == 2))
            if rc != 2:
                failures.append(f'K={k}')
    receipt = dict(schema='A2_TRACK_CLI_TEST_V1', status='FAIL' if failures else 'PASS', failures=failures,
                   cli_sha256=hashlib.sha256(CLI.read_bytes()).hexdigest(),
                   test_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   csr_002_receipt_sha256=hashlib.sha256(CSR_RECEIPT.read_bytes()).hexdigest(),
                   scope='Loopback model of the csr_002-qualified register behavior; no board, no RF.',
                   cases=results)
    with out.open('x') as f:
        json.dump(receipt, f, indent=2)
        f.write('\n')
    print(receipt['status'], len(results), 'cases', *failures)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
