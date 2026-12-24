"""Read-only: which 0.5 ms windows get extra noise, and how that noise looks (symbols, frequency). Exploratory."""
import json, sys
from pathlib import Path
import numpy as np
N = 1740; G = 97440
load = lambda p: json.loads(Path(p).read_text())
def grid(b, s):
    a = np.frombuffer(b[:len(b) // G * G], '<i2').reshape(-1, 4).astype('f4') / s
    return (a[:, :2] + 1j * a[:, 2:]).astype('c8').reshape(-1, 14, N)
db = lambda v: 10 * np.log10(np.maximum(v, 1e-12))
def residual(y, x):
    keep = np.ones((len(y), 14), 'f4'); c = y * x.conj(); p = abs(x) ** 2
    for _ in range(2):
        h = np.einsum('ws,wsk->wk', keep, c) / np.maximum(np.einsum('ws,wsk->wk', keep, np.broadcast_to(p, y.shape)), 1e-9)
        e = abs(y - h[:, None] * x) ** 2; s = e.mean(2)
        keep = (s <= 2 * np.sort(s, 1)[:, 3:4]).astype('f4')
    return e, s, (abs(h[:, None] * x) ** 2).mean((1, 2))
def main(root):
    init = load(root / 'authorizations/initial.json'); t0 = int(init['deadline_ns']) - int(init['seconds']) * 10**9
    rec = []
    for p in sorted((root / 'events').glob('*.json')):
        e = load(p)
        if e.get('role') not in ('SENSE', 'JOINT', 'COMM') or not e.get('receipt'): continue
        d = Path(e['receipt']['path']).parent; b = load(d / 'BURST.json'); want = 2 if e['role'] == 'COMM' else 64
        y = grid((d / 'raw/iq.bin').read_bytes(), 1024)
        t = (int(b['start_ns']) - t0) / 1e9
        if not len(y) or (want == 2 and len(y) != 2): rec.append((t, want - len(y), None)); continue
        x = grid(Path(load(root / f"JOB_{b['burst']}.json")['waveform']['path']).read_bytes(), 16384)
        r, s, sig = residual(y, x if len(x) == len(y) else x[:1])
        rec.append((t, want - len(y), (s, sig, (abs(y) ** 2).mean((1, 2)), r.reshape(len(y), 14, 12, 145).mean(3))))
    ok = [r for r in rec if r[2] is not None]
    S = np.concatenate([r[2][0] for r in ok]); base = np.median(S); bad = S.mean(1) > 4 * base
    sig = np.concatenate([r[2][1] for r in ok]); tot = np.concatenate([r[2][2] for r in ok]); F = np.concatenate([r[2][3] for r in ok])
    print(f"== {root.name}\n  bursts {len(rec)} windows {len(S)} noise_floor {db(base):.2f} dB  extra-noise windows {bad.sum()} ({100*bad.mean():.2f}%)  missing {sum(r[1] for r in rec)}")
    line = []
    for lo in range(0, int(max(r[0] for r in rec)) + 1, 60):
        q = [r for r in ok if lo <= r[0] < lo + 60]
        n = sum(len(r[2][0]) for r in q); k = sum(int((r[2][0].mean(1) > 4 * base).sum()) for r in q)
        line.append(f"{lo}s:{100*k/max(n,1):.1f}%/{sum(r[1] for r in rec if lo <= r[0] < lo+60)}")
    print('  per 60 s (extra-noise windows / missing):', '  '.join(line))
    if bad.any():
        hit = S[bad] > 4 * base
        print(f"  signal power bad-good {db(np.median(sig[bad]))-db(np.median(sig[~bad])):+.2f} dB, total power bad-good {db(np.median(tot[bad]))-db(np.median(tot[~bad])):+.2f} dB")
        print('  symbols hit per bad window (1..14):', np.bincount(hit.sum(1), minlength=15)[1:].tolist())
        print('  hits by symbol index (0..13):', hit.sum(0).tolist())
        f = np.array([np.median(F[bad][:, :, k][hit]) for k in range(12)]) if hit.any() else np.zeros(12)
        print('  extra noise over floor by frequency, 12 bands low->high (dB):', [round(float(v), 1) for v in db(f) - db(base)])
for a in sys.argv[1:]:
    try: main(Path(a).resolve())
    except Exception as ex: print('==', a, type(ex).__name__, ex)
