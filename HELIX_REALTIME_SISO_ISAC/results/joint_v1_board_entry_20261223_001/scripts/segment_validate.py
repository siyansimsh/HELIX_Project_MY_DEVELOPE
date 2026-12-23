"""Check that segment_rd.burst_q is the "original" method: recompute every RD burst of the 12/14 A2 OTA sessions
a2_off_w64 / a2_walk_w64 (read only) and compare with joint_grid_feasibility_20261223_001/per_burst.tsv (mask full:
tap and 'four'), and the OFF/WALK contrast with metrics.tsv (8.939 dB). Output: SEGMENT_VALIDATE.json.
Usage: segment_validate.py
"""
import csv
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
R = OUT.parent
sys.path.insert(0, str(HERE))
import segment_rd as s  # noqa: E402

FEAS = R / 'joint_grid_feasibility_20261223_001'
WAVE = R / 'p3_replay_test_003/inputs/frame101_Waveform_0.bin'
SHA = '1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2'
RUNS = dict(OFF=R / 'P3PDUA_A2_20261214_OTA01_a2_off_w64', WALK=R / 'P3PDUA_A2_20261214_OTA01_a2_walk_w64')

ref = [r for r in csv.DictReader((FEAS / 'per_burst.tsv').open(), delimiter='\t') if r['mask'] == 'full']
rows, worst, taps_differ = [], 0.0, []
means = {}
for scene, run in RUNS.items():
    vals = []
    for r in (x for x in ref if x['scene'] == scene):
        q, why = s.burst_q(run / 'p3_run' / f"Burst_{r['burst']}", WAVE, SHA)
        if why:
            raise SystemExit(f'{scene} {r["burst"]}: {why}')
        rel = abs(q['q'] - float(r['four'])) / float(r['four'])
        worst = max(worst, rel)
        if q['tap'] != int(r['tap']):
            taps_differ.append((scene, r['burst']))
        vals.append(q['q'])
        rows.append(dict(scene=scene, burst=int(r['burst']), tap=q['tap'], q=q['q'], reference=float(r['four'])))
    means[scene] = float(np.mean(vals))
contrast = 10 * np.log10(means['WALK']) - 10 * np.log10(means['OFF'])
out = dict(bursts=len(rows), per_scene={k: sum(r['scene'] == k for r in rows) for k in RUNS},
           max_relative_difference=worst, taps_differ=taps_differ, contrast_db=float(contrast),
           reference_contrast_db=8.939, verdict='PASS' if worst < 1e-9 and not taps_differ and abs(contrast - 8.939) < .0005 else 'FAIL',
           reference=str(FEAS / 'per_burst.tsv'), segment_rd_sha256=s.sha(Path(s.__file__).read_bytes()))
(OUT / 'SEGMENT_VALIDATE.json').write_text(json.dumps(out, indent=2) + '\n')
print(json.dumps(out), flush=True)
