"""Why RD compute() was slow on 12/24 (item 4): the same saved bursts timed with the default OpenBLAS thread pool
and with OPENBLAS_NUM_THREADS=1, each in its own process (the variable is read when numpy loads), alternating.
Also, from the 12/24 sessions themselves: host CPU busy share (SYSTEM.jsonl) and the live rd.verify_compute_save span
median (HOST_TIMES.jsonl), and whether the demo-day V3 command line set OPENBLAS_NUM_THREADS (it did not: demo-day
passes os.environ unchanged; only the loopback and benchmark scripts set it).

Usage: blas_threads.py OUT_JSON [--child MODE SESSION BURST ...]   (OUT_JSON written with mode 'x'; read only)
"""
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

R = Path(__file__).resolve().parents[2]
PY = '/home/lab609/.venv/bin/python3'
SESSIONS = {'boot9_joint': 'tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot9_1798112023207624201',
            'boot10_joint': 'tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot10_1798115877474811565',
            'boot11_joint': 'tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot11_1798117678583428954'}
BURSTS = (20, 40, 60, 80, 100, 120)
REPEATS = 3


def child(session, bursts):
    sys.path.insert(1, str(R / 'demo_prep_005'))
    import base  # noqa: F401
    import joint as j5
    from packed import Packed
    import numpy as np  # noqa: F401
    root = R / session
    out = []
    for b in bursts:
        folder = root / 'p3_run' / f'Burst_{b}'
        n = int(json.loads((folder / 'BURST.json').read_text())['replay_copies'])
        t = time.monotonic_ns()
        j5.compute(folder, n, False, conducted=True, packed=Packed(folder), measure_signs=False)
        out.append(dict(burst=b, ms=(time.monotonic_ns() - t) / 1e6))
    print(json.dumps(out))


def session_facts(name):
    root = R / name
    samples = [json.loads(l) for l in (root / 'SYSTEM.jsonl').open()]
    a, b = samples[0]['cpu_jiffies'], samples[-1]['cpu_jiffies']
    total = sum(b) - sum(a)
    busy = (total - ((b[3] + b[4]) - (a[3] + a[4]))) / total
    spans = [(r['end_ns'] - r['start_ns']) / 1e6 for r in map(json.loads, (root / 'HOST_TIMES.jsonl').open())
             if r['kind'] == 'span' and r['phase'] == 'rd.verify_compute_save']
    durability = (root / 'DURABILITY.json').is_file()
    return dict(cpu_busy=busy, rd_span_median_ms=statistics.median(spans) if spans else None, rd_spans=len(spans),
                deferred_sync=durability)


def main(out):
    rows = []
    for rep in range(REPEATS):
        for label, name in SESSIONS.items():
            for mode in (('default', 'one') if rep % 2 == 0 else ('one', 'default')):
                env = {k: v for k, v in os.environ.items() if k != 'OPENBLAS_NUM_THREADS'}
                if mode == 'one':
                    env['OPENBLAS_NUM_THREADS'] = '1'
                res = subprocess.run([PY, '-B', __file__, '--child', name, *map(str, BURSTS)], env=env,
                                     capture_output=True, text=True, check=True)
                for r in json.loads(res.stdout.strip().splitlines()[-1]):
                    rows.append(dict(r, session=label, mode=mode, repeat=rep))
    summary = {}
    for mode in ('default', 'one'):
        ms = sorted(r['ms'] for r in rows if r['mode'] == mode)
        summary[mode] = dict(n=len(ms), median=statistics.median(ms), min=ms[0], max=ms[-1])
    facts = {}
    for d in sorted(R.glob('tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot*')):
        if (d / 'SYSTEM.jsonl').is_file() and (d / 'HOST_TIMES.jsonl').is_file():
            facts[d.name[-40:]] = dict(session_facts(d.name), schedule=json.loads((d / 'TDM_CONFIG.json').read_text()).get('schedule'))
    demo_day = (R.parent / 'scripts/demo-day').read_text()
    record = dict(schema='JOINT_TUNED_BLAS_THREADS_V1', cpu_count=os.cpu_count(), bursts=list(BURSTS), repeats=REPEATS,
                  compute_ms=summary, rows=rows, sessions_1224=facts,
                  demo_day_sets_openblas='OPENBLAS_NUM_THREADS' in demo_day,
                  load_average_at_end=os.getloadavg())
    with Path(out).open('x') as f:
        json.dump(record, f, indent=1)
    print(json.dumps(summary))
    for k, v in facts.items():
        print(k, v)


if __name__ == '__main__':
    if sys.argv[1] == '--child':
        child(sys.argv[2], [int(x) for x in sys.argv[3:]])
    else:
        main(sys.argv[1])
