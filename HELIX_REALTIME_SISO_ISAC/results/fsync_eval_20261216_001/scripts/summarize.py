"""Collect runs/<label>/{PRE,POST,METRICS}.json into AB_RESULTS.json and per-run FSYNC_SITES.json.
PRE.json's process list (other accounts' processes) is left out of the summary on purpose."""
import json
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
sys.path.insert(0, str(HERE))
from classify_trace import classify  # noqa: E402

rows = []
for label in ('A1', 'B1', 'A2', 'B2'):
    base = OUT / 'runs' / label
    pre, post, m = (json.loads((base / n).read_text()) for n in ('PRE.json', 'POST.json', 'METRICS.json'))
    sites = classify(base / 'session')
    (base / 'FSYNC_SITES.json').write_text(json.dumps(sites, indent=1) + '\n')
    rows.append(dict(label=label, variant=pre['variant'], argv=pre['argv'], env_overrides=pre['env_overrides'],
                     nofsync=pre.get('nofsync'), ports_busy_before=pre['ports_busy'], natives_before=pre['natives'],
                     settle_before=pre['settle'], idle_disk_10s_before=pre['idle_disk_10s'], loadavg_before=pre['loadavg'],
                     rc=post['rc'], wall_s=post['wall_s'], ports_busy_after=post['ports_busy_after'],
                     natives_after=post['natives_after'], metrics=m))


def pair(key, sub):
    out = {}
    for v in ('A_strict', 'B_nofsync'):
        vals = [r['metrics'][key][sub] for r in rows if r['variant'] == v]
        out[v] = dict(runs=vals, mean_of_runs=statistics.mean(vals))
    out['B_minus_A'] = out['B_nofsync']['mean_of_runs'] - out['A_strict']['mean_of_runs']
    return out


summary = dict(jpeg_interval_mean_s=pair('jpeg_interval_warm_s', 'mean'), jpeg_interval_p95_s=pair('jpeg_interval_warm_s', 'p95'),
               image_age_mean_s=pair('image_age_s', 'mean'), image_age_p95_s=pair('image_age_s', 'p95'),
               fsync_all_union_ms_per_jpeg=pair('fsync', 'all_union_ms_per_jpeg'),
               disk_util_pct=pair('disk_warm', 'util_pct'))
(OUT / 'AB_RESULTS.json').write_text(json.dumps(dict(order=[r['label'] for r in rows], summary=summary, runs=rows), indent=1) + '\n')
print(json.dumps(summary, indent=1))
