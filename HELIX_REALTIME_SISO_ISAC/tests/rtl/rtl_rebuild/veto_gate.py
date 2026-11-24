"""Post-build veto upper-bound gate (VIVADO_NEXT_RUN_PLAN_001 option B, adopted 2026-11-25).

The mailbox_pfs_hold XSim matrix (816 cases, rebuild004_001) covers a veto arrival of at most
VETO_PS 3922 ps: the Slow-corner max data delay ctrl_owner_fault_reg/C -> ctrl_write_veto_latch
PRE->Q -> TX RAM ENARDEN/WEA measured on the reference final.dcp (5f290515). A later build whose
veto reaches any RAM enable later than that is outside what XSim covered, so the build fails.
There is no lower bound: an earlier veto only blocks writes earlier (safe direction).

Fail-closed: the measurement itself must be complete (Slow/max rows present for every RAM enable
that had a veto path on the reference: 44 ENARDEN + 104 WEA), otherwise the gate also fails.

  python3 veto_gate.py <VETO_RAM.tsv>     (VETO_RAM.tsv is written by cdc_reset_closure/veto.tcl)
"""
import csv
import json
import sys
from pathlib import Path

LIMIT_PS = 3922                     # reference Slow max (ENARDEN); XSim VETO_PS slow corner
EXPECTED = {'ENARDEN': 44, 'WEA': 104}   # timed veto endpoints on the reference final.dcp
MEASURED_KINDS = {'timed', 'user_ignored'}


def _pin_kind(target):
    leaf = target.rsplit('/', 1)[-1]
    return leaf.split('[', 1)[0]


def check(tsv):
    rows = list(csv.DictReader(open(tsv), delimiter='\t'))
    sel = [r for r in rows if r['corner'] == 'Slow' and r['mode'] == 'max' and r['group'] == 'ram'
           and r['timed_paths'] == '1' and r['kind'] in MEASURED_KINDS]
    counts = {k: sum(1 for r in sel if _pin_kind(r['target']) == k) for k in EXPECTED}
    over = [dict(target=r['target'], data_ps=int(r['data_ps']), kind=r['kind'])
            for r in sel if int(r['data_ps']) > LIMIT_PS]
    worst = max(sel, key=lambda r: int(r['data_ps'])) if sel else None
    reasons = []
    if counts != EXPECTED:
        reasons.append(f'incomplete measurement: Slow/max timed RAM enables {counts}, expected {EXPECTED}')
    if over:
        reasons.append(f'{len(over)} RAM enable(s) above {LIMIT_PS} ps (outside the XSim-covered veto window)')
    return dict(gate='veto_upper_bound_B', limit_ps=LIMIT_PS, source=str(tsv), endpoints=counts,
                worst=dict(target=worst['target'], data_ps=int(worst['data_ps']), kind=worst['kind']) if worst else None,
                over_limit=over, status='PASS' if not reasons else 'FAIL', reasons=reasons)


if __name__ == '__main__':
    res = check(Path(sys.argv[1]))
    print(json.dumps(res, indent=1))
    sys.exit(0 if res['status'] == 'PASS' else 1)
