"""Idle time between bursts in the physical (board) V3 sessions of 12/21-12/24, read-only.

Purpose (12/29, --joint-image-wait): the webcam joint scheduler may now leave up to 1.5 s (plus the normal Host
overhead) between two bursts. Native's TDM loop waits for JOB_i with no timeout (code), and the firmware's own limits
are not visible from the Host, so this lists how long the board already sat idle between bursts inside sessions
that ended normally.

Gap = native BURST.json start_ns of burst i+1 - capture_end_ns of burst i (p3_run/Burst_*/BURST.json for SENSE /
JOINT, CAPTURE.ready.json for COMM), Host CLOCK_MONOTONIC. Sessions: results/tdm3_*_p3_lab_202612{21..24}_* whose
TDM_CONFIG.json mode is PHYSICAL_OTA or PHYSICAL_CONDUCTED.
Usage: board_idle_gaps.py OUT_JSON   (mode 'x')
"""
import glob
import json
import os
from pathlib import Path
import sys

R = Path(__file__).resolve().parents[2]


def main(out):
    rows = []
    for cfgp in sorted(glob.glob(str(R / 'tdm3_*_p3_lab_2026122[1-4]_*/TDM_CONFIG.json'))):
        cfg = json.load(open(cfgp))
        if cfg.get('mode') not in ('PHYSICAL_OTA', 'PHYSICAL_CONDUCTED'):
            continue
        root = os.path.dirname(cfgp)
        bursts = set()
        for p in glob.glob(root + '/p3_run/Burst_*/BURST.json') + glob.glob(root + '/p3_run/Burst_*/CAPTURE.ready.json'):
            try:
                b = json.load(open(p))
            except (OSError, ValueError):
                continue
            bursts.add((int(b['burst']), int(b['start_ns']), int(b['capture_end_ns']), b['role']))
        bursts = sorted(bursts)
        rec = json.load(open(root + '/TDM_RECEIPT.json')) if os.path.exists(root + '/TDM_RECEIPT.json') else {}
        gaps = sorted((b[1] - a[2]) / 1e9 for a, b in zip(bursts, bursts[1:]))
        rows.append(dict(session=os.path.basename(root), schedule=cfg.get('schedule'), mode=cfg['mode'],
                         bursts=len(bursts), status=rec.get('status'), end_reason=rec.get('end_reason'),
                         max_gap_s=round(gaps[-1], 2) if gaps else None, top3_s=[round(g, 2) for g in gaps[-3:]],
                         gaps_over_1p5_s=sum(g > 1.5 for g in gaps)))
    with open(out, 'x') as f:
        json.dump(dict(method=__doc__, sessions=rows), f, indent=1, ensure_ascii=False)
    for r in rows:
        print(r)


if __name__ == '__main__':
    main(sys.argv[1])
