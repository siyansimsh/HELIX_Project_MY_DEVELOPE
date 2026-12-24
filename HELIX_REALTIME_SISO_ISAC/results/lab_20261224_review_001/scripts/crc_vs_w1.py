"""CRC outcome versus the w1 residual noise, per session (read-only, exploratory; reads noise_review.py bursts.tsv).

w1 noise is the residual of the decoded window (file position 1) over the session floor, computed with the known
transmitted grid; it is an analysis quantity only and is NOT usable for choosing windows at run time.
'high' = w1 noise >= 6 dB over the floor (fixed before tabulating).
Usage: crc_vs_w1.py NOISE_DIR OUT_JSON
"""
import csv
import json
import sys
from pathlib import Path

HIGH_DB = 6.0


def main(d, out):
    res = dict(schema='HELIX_CRC_VS_W1_V1', high_db=HIGH_DB, sessions={})
    for p in sorted(Path(d).glob('*/bursts.tsv')):
        rows = [r for r in csv.DictReader(p.open(), delimiter='\t') if r['crc'] != '-']
        if not rows:
            continue
        tab = {}
        run = best = 0
        fails = []
        for r in rows:
            k = 'none' if r['w1_noise_db_re_floor'] == '' else ('high' if float(r['w1_noise_db_re_floor']) >= HIGH_DB else 'low')
            tab[f"{r['crc']}_{k}"] = tab.get(f"{r['crc']}_{k}", 0) + 1
            run = run + 1 if r['crc'] == 'FAIL' else 0
            best = max(best, run)
            if r['crc'] == 'FAIL':
                fails.append([int(r['burst']), float(r['t_s'])])
        res['sessions'][p.parent.name] = dict(crc_n=len(rows), crc_fail=len(fails), max_consecutive_fail=best,
                                              table=dict(sorted(tab.items())), fails_burst_t=fails)
        print(p.parent.name[-44:], len(fails), '/', len(rows), 'maxrun', best, dict(sorted(tab.items())))
    Path(out).open('x').write(json.dumps(res, indent=1) + '\n')


main(sys.argv[1], sys.argv[2])
