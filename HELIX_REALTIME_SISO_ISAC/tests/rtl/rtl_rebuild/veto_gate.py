"""Post-build veto upper-bound gate (VIVADO_NEXT_RUN_PLAN_001 option B, adopted 2026-11-25).

The mailbox_pfs_hold XSim matrix (816 cases, rebuild004_001) covers a veto arrival of at most
VETO_PS 3922 ps: the Slow-corner max data delay ctrl_owner_fault_reg/C -> ctrl_write_veto_latch
PRE->Q -> TX RAM ENARDEN/WEA measured on the reference final.dcp (5f290515). A later build whose
veto reaches any RAM enable later than that is outside what XSim covered, so the build fails.
There is no lower bound: an earlier veto only blocks writes earlier (safe direction).

Fail-closed: the measurement itself must be complete (Slow/max rows present for every RAM enable
that had a veto path on the reference: 44 ENARDEN + 104 WEA), otherwise the gate also fails.

  python3 veto_gate.py <VETO_RAM.tsv>     (VETO_RAM.tsv is written by cdc_reset_closure/veto.tcl)

Rule (user 2026-11-25): worst <= covered bound (3922 ps unless XSim has covered more) -> PASS; above it but
<= 4069 ps (one RF period) -> NEEDS_XSIM_COVERAGE, PASS only after mailbox_pfs_hold 816 passes at the measured
worst; above 4069 ps -> FAIL regardless of XSim.
"""
import csv
import json
import sys
from pathlib import Path

LIMIT_PS = 3922                     # reference Slow max (ENARDEN); XSim VETO_PS slow corner (default covered bound)
HARD_PS = 4069                      # one RF period: above this the build FAILs whatever XSim says (user 2026-11-25)
EXPECTED = {'ENARDEN': 44, 'WEA': 104}   # timed veto endpoints on the reference final.dcp
MEASURED_KINDS = {'timed', 'user_ignored'}


def _pin_kind(target):
    leaf = target.rsplit('/', 1)[-1]
    return leaf.split('[', 1)[0]


def check(tsv, covered_ps=LIMIT_PS, hard_ps=HARD_PS):
    """PASS: worst <= covered_ps. NEEDS_XSIM_COVERAGE: covered_ps < worst <= hard_ps; the build passes only after
    mailbox_pfs_hold (816 cases) re-run at the measured worst passes (see confirm()). FAIL: incomplete measurement
    or any enable above hard_ps (one RF period), regardless of XSim."""
    rows = list(csv.DictReader(open(tsv), delimiter='\t'))
    sel = [r for r in rows if r['corner'] == 'Slow' and r['mode'] == 'max' and r['group'] == 'ram'
           and r['timed_paths'] == '1' and r['kind'] in MEASURED_KINDS]
    counts = {k: sum(1 for r in sel if _pin_kind(r['target']) == k) for k in EXPECTED}
    over = [dict(target=r['target'], data_ps=int(r['data_ps']), kind=r['kind'])
            for r in sel if int(r['data_ps']) > covered_ps]
    hard = [o for o in over if o['data_ps'] > hard_ps]
    worst = max(sel, key=lambda r: int(r['data_ps'])) if sel else None
    reasons = []
    if counts != EXPECTED:
        reasons.append(f'incomplete measurement: Slow/max timed RAM enables {counts}, expected {EXPECTED}')
    if hard:
        reasons.append(f'{len(hard)} RAM enable(s) above the hard limit {hard_ps} ps (one RF period)')
    status = 'FAIL' if reasons else ('NEEDS_XSIM_COVERAGE' if over else 'PASS')
    if over and not reasons:
        reasons.append(f'{len(over)} RAM enable(s) above the XSim-covered {covered_ps} ps; re-run mailbox_pfs_hold at the measured worst')
    return dict(gate='veto_upper_bound_B', limit_ps=covered_ps, hard_limit_ps=hard_ps, source=str(tsv), endpoints=counts,
                worst=dict(target=worst['target'], data_ps=int(worst['data_ps']), kind=worst['kind']) if worst else None,
                over_limit=over, status=status, reasons=reasons)


def confirm(gate, xsim_receipt):
    """NEEDS_XSIM_COVERAGE -> PASS when a mailbox_pfs_hold receipt passed with a Slow VETO_PS >= the measured worst
    (and the worst is within the hard limit). Returns the updated gate dict; the original result is kept inside."""
    rec = json.loads(Path(xsim_receipt).read_text())
    covered = int(rec.get('corners', {}).get('slow', {}).get('VETO_PS', 0))
    worst = gate['worst']['data_ps'] if gate.get('worst') else None
    ok = (gate['status'] == 'NEEDS_XSIM_COVERAGE' and rec.get('status', '').startswith('PASS') and worst is not None
          and covered >= worst and worst <= gate['hard_limit_ps'])
    return dict(gate, original_status=gate['status'], xsim_receipt=str(xsim_receipt), xsim_status=rec.get('status'),
                xsim_covered_ps=covered, status='PASS' if ok else 'FAIL')


if __name__ == '__main__':
    res = check(Path(sys.argv[1]))
    print(json.dumps(res, indent=1))
    sys.exit(0 if res['status'] == 'PASS' else 2 if res['status'] == 'NEEDS_XSIM_COVERAGE' else 1)
