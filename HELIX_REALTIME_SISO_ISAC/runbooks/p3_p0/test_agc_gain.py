"""Offline test of agc_gain.py against a loopback model of the board app, RFDC QMC and the AGC CSR.

The model answers readReg/writeReg like cmd_parser.c and emulates the app's setQMCsettings as it is
compiled in 75bc63fc (results/agc_gain_survey_20261211_001/SOURCES.json): EnablePhase 0, offset -5,
event source tile, gain code = (u32)(g * 2^14 / 2), then XRFdc_UpdateEvent; the driver rejects the
whole command when the uninitialized PhaseCorrectionFactor is outside +-26.5 (no reply either way).
Which digital blocks the driver writes is a model parameter ([0, 2] per rfdc_v11_1 for a high-speed
I/Q ADC, [0, 1] as the alternative): the tool must find them from readback, not assume them.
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
CLI = HERE / 'agc_gain.py'
sys.path.insert(0, str(HERE))
import agc_gain as G  # noqa: E402


class Model:
    def __init__(self, mapping=(0, 2), phase_arg=0.0, dsa=27, lost=()):
        self.mapping, self.phase_arg, self.lost = list(mapping), phase_arg, set(lost)
        self.regs = {G.AGC: 0x80000320, G.DSA[0]: dsa, G.DSA[1]: dsa}
        for b in range(4):
            self.regs.update({G.qaddr(b, G.CFG): 0, G.qaddr(b, G.GAIN): 8192, G.qaddr(b, G.OFF): 0,
                              G.qaddr(b, G.PHASE): 0x123 if b in (0, 2) else 0, G.qaddr(b, G.UPDT): 0})
        self.events = 0
        self.commands = []
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('127.0.0.1', 0))
        self.port = self.sock.getsockname()[1]
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def app_qmc(self, en, g):
        if not -26.5 < self.phase_arg < 26.5:
            return
        for b in self.mapping:
            c = G.qaddr(b, G.CFG)
            self.regs[c] = (self.regs[c] & ~3) | en
            self.regs[G.qaddr(b, G.GAIN)] = int(g * 16384 / 2.0)
            self.regs[G.qaddr(b, G.OFF)] = (-5) & 0xFFF
            self.regs[G.qaddr(b, G.UPDT)] = 2
        self.events += 1

    def serve(self):
        self.sock.settimeout(0.1)
        while not self.stop.is_set():
            try:
                data, peer = self.sock.recvfrom(65535)
            except socket.timeout:
                continue
            self.commands.append(data)
            w = data.decode('ascii').split()
            if w[0] == 'writeReg':
                a, v = int(w[1], 16), int(w[2])
                if a == G.TILE_EVENT:
                    self.events += 1
                elif a not in self.lost:
                    self.regs[a] = v & 0xFFFFFFFF
            elif w[0] == 'readReg':
                self.sock.sendto(self.regs.get(int(w[1], 16), 0).to_bytes(4, 'little'), peer)
            elif w[0] == 'setQMCsettings':
                assert w[1:4] == ['0', '2', '0']
                self.app_qmc(int(w[4]), float(w[5]))

    def close(self):
        self.stop.set()
        self.thread.join()
        self.sock.close()


def cli(model, out, *args):
    p = subprocess.run([sys.executable, '-B', str(CLI), *args, '--output', str(out), '--host', '127.0.0.2',
                        '--board', '127.0.0.1', '--port', str(model.port), '--timeout', '1'],
                       capture_output=True, text=True)
    return p.returncode, (json.loads(out.read_text()) if out.exists() else None), p.stdout + p.stderr


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    out = a.output.resolve()
    if out.exists():
        raise SystemExit('output exists')
    results, failures = [], []
    OTA = ['--environment', 'ota', '--image', 'P3PDUA']
    with tempfile.TemporaryDirectory(prefix='claude-agc-gain-') as tmp:
        tmp = Path(tmp)
        counter = iter(range(1000))

        def case(name, model, args, code, verdict=None, check=None):
            path = tmp / f'{next(counter):02d}.json'
            rc, r, text = cli(model, path, *args)
            try:
                ok = rc == code and (verdict is None or (r and r['verdict'] == verdict)) and (check is None or bool(check(r)))
            except Exception as e:  # a failed check must show up as a failed case
                ok, text = False, text + f' check raised {e!r}'
            results.append(dict(case=name, args=list(args), returncode=rc, verdict=r and r['verdict'],
                                reasons=r and r['reasons'], ok=ok))
            if not ok:
                failures.append(name + ': ' + text.strip()[-400:])
            return r, path

        m = Model()
        try:
            case('cold read: AGC 0x80000320, DSA raw 27, QMC x1.0 off', m, ['read', *OTA], 0, 'INFO',
                 lambda r: r['after']['agc']['vref'] == 800 and r['after']['dsa_raw'] == [27, 27]
                 and all(q['gain'] == 1.0 and not q['gain_enable'] for q in r['after']['qmc'].values()))
            for name, extra in (('set refused in conducted', ['set', '--environment', 'conducted', '--image', 'P3PDUA',
                                                              '--qmc-gain', '1.5']),
                                ('QMC refused on P3PD (no gain clamp)', ['set', '--environment', 'ota', '--image', 'P3PD',
                                                                        '--qmc-gain', '1.5']),
                                ('QMC 2.0 rejected', ['set', *OTA, '--qmc-gain', '2.0']),
                                ('QMC 0.5 rejected', ['set', *OTA, '--qmc-gain', '0.5']),
                                ('reg method needs --blocks', ['set', *OTA, '--qmc-gain', '1.5', '--method', 'reg']),
                                ('Vref 0 rejected', ['set', *OTA, '--vref', '0'])):
                case(name, m, extra, 2)
            r5, p5 = case('app method x1.9998: driver blocks found by readback, phase written 0 and read back', m,
                          ['set', *OTA, '--qmc-gain', '1.9998'], 0, 'PASS',
                          lambda r: r['qmc_blocks'] == [0, 2] and all(
                              r['after']['qmc'][b]['gain_code'] == 16382 and r['after']['qmc'][b]['phase_code'] == 0
                              and not r['after']['qmc'][b]['phase_enable'] and r['after']['qmc'][b]['offset'] == -5
                              for b in ('0', '2')) and r['before']['qmc']['0']['phase_code'] == 0x123
                          and r['after']['qmc']['1']['gain'] == 1.0)
            sent = [c for c in m.commands if c.startswith(b'setQMCsettings')]
            phase_writes = [c for c in m.commands if c.startswith((b'writeReg 0xB00DE0D8 0', b'writeReg 0xB00DE8D8 0'))]
            exact = sent == [b'setQMCsettings 0 2 0 1 1.999800  \n'] and len(phase_writes) == 2
            results.append(dict(case='command bytes match cmd_manager::sendCmd; explicit phase writes', ok=exact,
                                command=sent[0].decode() if sent else None, phase_writes=[c.decode() for c in phase_writes]))
            if not exact:
                failures.append('command bytes')
            case('read --expect-qmc 1.9998 after the set', m, ['read', *OTA, '--expect-qmc', '1.9998'], 0, 'PASS')
            case('restore allowed in conducted and returns every saved register', m,
                 ['restore', '--environment', 'conducted', '--image', 'P3PDUA', '--from', str(p5)], 0, 'PASS',
                 lambda r: r['restored_blocks'] == [0, 2] and r['after']['qmc']['0']['gain'] == 1.0
                 and not r['after']['qmc']['0']['gain_enable'] and r['after']['qmc']['0']['phase_code'] == 0x123)
            case('read --expect-qmc 1.0 fails after restore (gain disabled)', m, ['read', *OTA, '--expect-qmc', '1.0'],
                 1, 'FAIL')
            case('Vref 400 written and read back; note says the next preflight rewrites it', m,
                 ['set', *OTA, '--vref', '400'], 0, 'PASS',
                 lambda r: r['after']['agc']['word'] == '0x80000190' and 'preflight' in r['notes'][0])
            case('read --expect-vref 400', m, ['read', *OTA, '--expect-vref', '400'], 0, 'PASS')
            r12, p12 = case('reg method on blocks 0,2 keeps the offset', m,
                            ['set', *OTA, '--qmc-gain', '1.5', '--method', 'reg', '--blocks', '0,2'], 0, 'PASS',
                            lambda r: r['after']['qmc']['2']['gain_code'] == 12288 and r['after']['qmc']['2']['offset'] == 0)
            case('restore of the reg set', m, ['restore', *OTA, '--from', str(p12)], 0, 'PASS')
            path = tmp / 'exists.json'
            path.write_text('{}')
            rc, _, _ = cli(m, path, 'read', *OTA)
            results.append(dict(case='refuses to overwrite a receipt', returncode=rc, ok=rc != 0))
            if rc == 0:
                failures.append('overwrite')
        finally:
            m.close()
        for name, model, args, code, verdict, check in (
                ('app refuses (uninitialized phase 40.0): FAIL, nothing changed', Model(phase_arg=40.0),
                 ['set', *OTA, '--qmc-gain', '1.9998'], 1, 'FAIL',
                 lambda r: 'changed no QMC block' in r['reasons'][0] and r['after']['qmc']['0']['gain'] == 1.0),
                ('driver writing blocks 0,1 instead: still found by readback', Model(mapping=(0, 1)),
                 ['set', *OTA, '--qmc-gain', '1.9998'], 0, 'PASS', lambda r: r['qmc_blocks'] == [0, 1]),
                ('DSA not raw 27: FAIL before any write', Model(dsa=20),
                 ['set', *OTA, '--qmc-gain', '1.9998'], 1, 'FAIL', lambda r: 'DSA' in r['reasons'][0] and 'written' not in r),
                ('lost gain write on block 2 (reg): FAIL', Model(lost=(G.qaddr(2, G.GAIN),)),
                 ['set', *OTA, '--qmc-gain', '1.9998', '--method', 'reg', '--blocks', '0,2'], 1, 'FAIL',
                 lambda r: any('block 2' in x for x in r['reasons'])),
                ('lost phase write (app): FAIL on the explicit phase readback', Model(lost=(G.qaddr(0, G.PHASE),)),
                 ['set', *OTA, '--qmc-gain', '1.9998'], 1, 'FAIL',
                 lambda r: any('phase register is not 0' in x for x in r['reasons'])),
                ('A2 image accepted', Model(), ['set', '--environment', 'ota', '--image', 'P3PDUA_A2', '--qmc-gain', '1.9998'],
                 0, 'PASS', None)):
            try:
                case(name, model, args, code, verdict, check)
            finally:
                model.close()
    receipt = dict(schema='AGC_GAIN_CLI_TEST_V1', status='FAIL' if failures else 'PASS', failures=failures,
                   cli_sha256=hashlib.sha256(CLI.read_bytes()).hexdigest(),
                   test_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   scope='Loopback model of the app commands, RFDC QMC registers and the AGC CSR; no board, no RF.',
                   cases=results)
    with out.open('x') as f:
        json.dump(receipt, f, indent=2)
        f.write('\n')
    print(receipt['status'], len(results), 'cases', *failures)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
