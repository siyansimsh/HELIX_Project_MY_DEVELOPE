"""Read-only: per-burst CRC, missing windows, w1 signal/noise and delay versus session time. Exploratory."""
import csv, json, sys
from pathlib import Path
import numpy as np
N = 1740; G = 97440
load = lambda p: json.loads(Path(p).read_text())
def grid(b, scale):
    a = np.frombuffer(b[:len(b) // G * G], '<i2').reshape(-1, 4)
    return ((a[:, :2] + 1j * a[:, 2:]) / scale).reshape(-1, 14, N)
db = lambda v: float(10 * np.log10(max(float(v), 1e-12)))
def main(root, out):
    init = load(root / 'authorizations/initial.json')
    t0 = int(init['deadline_ns']) - int(init['seconds']) * 10**9
    rows = []
    for p in sorted((root / 'events').glob('*.json')):
        e = load(p)
        if e.get('role') not in ('SENSE', 'JOINT', 'COMM') or not e.get('receipt'): continue
        d = Path(e['receipt']['path']).parent; b = load(d / 'BURST.json')
        r = dict(burst=int(b['burst']), role=e['role'], t_s=round((int(b['start_ns']) - t0) / 1e9, 2),
                 crc={True: 'PASS', False: 'FAIL'}.get(e.get('crc'), '-'), status=b['status'])
        try:
            y = grid((d / 'raw/iq.bin').read_bytes(), 1024)
            x = grid(Path(load(root / f"JOB_{b['burst']}.json")['waveform']['path']).read_bytes(), 16384)
            r['windows'] = len(y); r['missing'] = (2 if e['role'] == 'COMM' else 64) - len(y)
            k = min(1, len(y) - 1); xx = x[min(k, len(x) - 1)]
            h = (y[k] * xx.conj()).sum(0) / (abs(xx) ** 2).sum(0)
            s = (abs(h * xx) ** 2).mean(); n = (abs(y[k] - h * xx) ** 2).mean()
            r.update(sig_db=round(db(s), 2), noise_db=round(db(n), 2), snr_db=round(db(s) - db(n), 2),
                     tap=int(np.argmax(abs(np.fft.ifft(h)))))
        except Exception as ex:
            r['error'] = type(ex).__name__ + ':' + str(ex)[:60]
        rows.append(r)
    keys = 'burst role t_s crc status windows missing sig_db noise_db snr_db tap error'.split()
    with open(out, 'x', newline='') as f:
        w = csv.DictWriter(f, keys, delimiter='\t'); w.writeheader(); w.writerows(rows)
    print('==', root.name)
    print('  time_s  role   n crcF miss  snr_med snr_min sig_med noise_med taps')
    for lo in range(0, 320, 20):
        for role in ('SENSE', 'COMM', 'JOINT'):
            q = [r for r in rows if lo <= r['t_s'] < lo + 20 and r['role'] == role]
            g = [r for r in q if 'snr_db' in r]
            if not g: continue
            m = lambda k, f=np.median: f([r[k] for r in g])
            print(f"{lo:3d}-{lo+20:3d} {role:6s}{len(q):3d} {sum(r['crc']=='FAIL' for r in q):4d} {sum(r['missing'] for r in g):4d}"
                  f"  {m('snr_db'):7.2f} {m('snr_db',min):7.2f} {m('sig_db'):7.2f} {m('noise_db'):8.2f}  {sorted({r['tap'] for r in g})}")
    print('CRC FAIL / error:')
    for r in rows:
        if r['crc'] == 'FAIL' or 'error' in r: print('  ', {k: r[k] for k in keys if k in r})
main(Path(sys.argv[1]).resolve(), sys.argv[2])
