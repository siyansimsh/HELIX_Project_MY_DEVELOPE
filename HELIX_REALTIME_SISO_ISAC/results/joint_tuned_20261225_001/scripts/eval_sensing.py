"""Evaluate the demo_prep_007 sensing display on the offline products of offline_sensing.py (read-only).

Segments as segment_rd.py: A nobody [0,95) s, B walking [105,195) s, C nobody [205,300) s (session clock = BURST start
- authorized start). Per session:
  * clean bursts (q_b present, no flag): median q_b (dB) per segment, B - (A u C) of the medians, share of B bursts above
    the 90th percentile of A u C (what a viewer sees as "the curve is higher while walking");
  * extra-noise bursts: count per segment; in the still segments A u C, their q_b against the clean still bursts
    (median, share above the clean still p90) = does noise lift the curve when nobody moves;
  * incomplete / empty counts; compute time of the sensing products.
Writes OUT/EVAL.json and OUT/figures/*.png (mode 'x'). Usage: eval_sensing.py SENSING_DIR OUT_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'demo_prep_007'))
import sensing7  # noqa: E402

SEG = dict(A=(0, 95), B=(105, 195), C=(205, 300))


def load(p):
    return json.loads(Path(p).read_text())


def seg(t):
    return next((s for s, (lo, hi) in SEG.items() if lo <= t < hi), None)


def pct(x, q):
    return float(np.percentile(x, q)) if len(x) else None


def evaluate(label, folder):
    rows = [load(p) for p in sorted((folder / 'motion').glob('[0-9][0-9][0-9][0-9].json'))]
    for r in rows:
        r['segment'] = seg(r['t_s'])
    clean = [r for r in rows if r['q_db'] is not None and not r['flags']]
    noisy = [r for r in rows if 'EXTRA_NOISE' in r['flags']]
    def q(sel, s):
        return np.array([r['q_db'] for r in sel if r['segment'] and r['segment'] in s])
    still, walk = q(clean, 'AC'), q(clean, 'B')
    p90 = pct(still, 90)
    still_noisy = q(noisy, 'AC')
    out = dict(label=label, bursts=len(rows), clean=len(clean), extra_noise=len(noisy),
               incomplete=sum('INCOMPLETE' in r['flags'] for r in rows), empty=sum('EMPTY' in r['flags'] for r in rows),
               segments={s: dict(clean=int(len(q(clean, s))), median_q_db=pct(q(clean, s), 50),
                                 extra_noise=int(len(q(noisy, s)))) for s in SEG},
               walk_minus_still_median_db=(pct(walk, 50) - pct(still, 50)) if len(walk) and len(still) else None,
               walk_share_above_still_p90=float(np.mean(walk > p90)) if len(walk) and p90 is not None else None,
               still_clean_share_above_still_p90=float(np.mean(still > p90)) if len(still) else None,
               noise_in_still=dict(bursts=int(len(still_noisy)), median_q_db=pct(still_noisy, 50),
                                   share_above_clean_still_p90=float(np.mean(still_noisy > p90)) if len(still_noisy) and p90 is not None else None,
                                   median_minus_clean_still_median_db=(pct(still_noisy, 50) - pct(still, 50)) if len(still_noisy) and len(still) else None),
               compute_ms=dict(median=pct([r['compute_ms'] for r in rows], 50), p95=pct([r['compute_ms'] for r in rows], 95)))
    return out, rows


def figure(label, folder, rows, figdir):
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.6), gridspec_kw=dict(width_ratios=[2.2, 1, 1]))
    ax = axes[0]
    for s, (lo, hi) in SEG.items():
        ax.axvspan(lo, hi, color='#dfe8ec' if s != 'B' else '#f3e3c8', zorder=0)
        ax.text((lo + hi) / 2, sensing7.CURVE_DB[1] - 2, '無人' if s != 'B' else '走動', ha='center', fontsize=9)
    c = [r for r in rows if r['q_db'] is not None and not r['flags']]
    n = [r for r in rows if 'EXTRA_NOISE' in r['flags']]
    ax.plot([r['t_s'] for r in c], [r['q_db'] for r in c], '-o', ms=3, lw=1, color='#2a8c74', label='正常 burst')
    ax.plot([r['t_s'] for r in n], [r['q_db'] for r in n], 'o', mfc='none', mec='#d98b1f', ms=5, label='額外雜訊 burst')
    inc = [r['t_s'] for r in rows if r['q_db'] is None]
    ax.plot(inc, [sensing7.CURVE_DB[0] + 1] * len(inc), '|', color='#7d8b90', label='不完整／空')
    ax.set_ylim(*sensing7.CURVE_DB); ax.set_xlim(0, max(300, max(r['t_s'] for r in rows)))
    ax.set_xlabel('場次時間 s'); ax.set_ylabel('q_b dB'); ax.set_title(f'{label} 移動強度 q_b（離線重算，與 dashboard 相同）')
    ax.legend(loc='lower right', fontsize=8)
    for k, (s, title) in enumerate([('AC', '無人段'), ('B', '走動段')]):
        sel = [r for r in c if r['segment'] and r['segment'] in s]
        if not sel:
            continue
        mid = sorted(sel, key=lambda r: r['q_db'])[len(sel) // 2]
        crop = np.load(folder / 'motion' / f"{mid['event']:04d}_static_removed_dB.npy")
        a = axes[k + 1]
        im = a.imshow(crop, origin='lower', aspect='auto', vmin=sensing7.COLOR_DB[0], vmax=sensing7.COLOR_DB[1],
                      extent=[-sensing7.CROP - .5, sensing7.CROP + .5, -32.5, 31.5], cmap='viridis')
        a.set_title(f"{title} q_b 中位數的 burst（事件 {mid['event']}，{mid['q_db']:.1f} dB）", fontsize=9)
        a.set_xlabel('距離格（相對直達 tap）'); a.set_ylabel('Doppler 格')
    fig.colorbar(im, ax=axes[1:], label='dB（相對直達路徑靜態功率，固定色階）')
    path = figdir / f'{label}.png'
    fig.savefig(path, dpi=110, bbox_inches='tight')
    plt.close(fig)
    return path


def main(src, out):
    src, out = Path(src), Path(out)
    figdir = out / 'figures'
    figdir.mkdir(parents=True, exist_ok=True)
    plt.rcParams['font.sans-serif'] = ['Noto Sans CJK TC', 'Noto Sans CJK JP', 'DejaVu Sans']
    results = []
    for folder in sorted(p for p in src.iterdir() if (p / 'motion').is_dir()):
        r, rows = evaluate(folder.name, folder)
        r['figure'] = str(figure(folder.name, folder, rows, figdir))
        results.append(r)
        print(json.dumps(r, ensure_ascii=False), flush=True)
    (out / 'EVAL.json').open('x').write(json.dumps(dict(schema='JOINT_TUNED_SENSING_EVAL_V1', segments=SEG,
        color_db=sensing7.COLOR_DB, curve_db=sensing7.CURVE_DB, noise_factor=sensing7.NOISE_FACTOR,
        floor_bursts=sensing7.FLOOR_BURSTS, sessions=results), indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
