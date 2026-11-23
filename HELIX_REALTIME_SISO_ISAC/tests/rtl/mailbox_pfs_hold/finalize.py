"""Write the top-level receipt for ps_board_113_integrated_mailbox_pfs_hold_001."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RESULT_ROOT, SUB, desc, load, now, write_json

HERE = Path(__file__).resolve().parent


def main():
    b = load(RESULT_ROOT / 'baseline/RECEIPT.json')
    parts = {}
    for tag in ('campaign001', 'bounded001', 'smoke002'):
        q = load(RESULT_ROOT / tag / 'QA.json')
        parts[tag] = dict(status=q['status'], cases=q['summary']['cases'], passed=q['summary']['passed'],
                          qa=desc(RESULT_ROOT / tag / 'QA.json'), results=desc(RESULT_ROOT / tag / 'RESULTS.tsv'),
                          run=desc(RESULT_ROOT / tag / 'RUN_RECEIPT.json'), race=q['summary'].get('race'))
    smoke1 = RESULT_ROOT / 'smoke001/shard_0/simulate_0/stdout'
    passed = all(parts[t]['passed'] == parts[t]['cases'] for t in ('campaign001', 'bounded001'))
    receipt = dict(
        status='PASS_MAILBOX_LOCAL_VETO_ORDER_WITH_PFS_VALID' if passed and b['status'] == 'REPRODUCED_IDENTICAL' else 'FAIL',
        generated=now(),
        question='With PFS permit still valid, can a mailbox error/cancel and an in-flight CTRL grant produce a RAM write or a '
                 'publication after the TX-local veto, on either bank, at either first-stage corner?',
        baseline=dict(status=b['status'], cases=b['cases'], receipt=desc(RESULT_ROOT / 'baseline/RECEIPT.json'),
                      first_pass=desc(RESULT_ROOT / 'baseline/RECEIPT_FIRST_PASS_60.json'),
                      note='first pass ran 10/16 groups because the archived plan carries a stale groups=10; completed by resume'),
        smoke001=dict(status='DIAGNOSTIC_ANCHOR_CALIBRATION', note='write-kind action edge is one CTRL cycle later than the first guess; '
                      'the bench stopped on its own phase-anchor $fatal as designed; ACT_OFF set to 9600 for writes', log=desc(smoke1)),
        campaigns=parts,
        scripts=[desc(p) for p in sorted(HERE.glob('*.py'))],
        constraint_draft=desc(RESULT_ROOT / 'proposal/TX_FIRST_STAGE_BOUND_DRAFT.xdc'),
        preflight=dict(other_vivado_or_xsim=False, note='ps showed only m114064552 run_rf_stream.py (path contains "vivado"); untouched'),
        scope='XSim behavioural only, 20656f34 source set with transport overlays. No SDF/metastability; no board, BOOT, RF or DCP.',
        hardware_accessed=False, rf_operations=0, new_dcp_opens=0, vivado_implementation=False)
    write_json(RESULT_ROOT / 'RECEIPT.json', receipt)
    print(receipt['status'])


if __name__ == '__main__':
    main()
