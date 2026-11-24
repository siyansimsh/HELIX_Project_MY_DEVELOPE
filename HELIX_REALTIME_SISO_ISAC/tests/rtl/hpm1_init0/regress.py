"""XSim regression for the HPM1 startup_armed reset-release fix (src RTL).

A: Codex HPM1_STARTUP_CDC_002 five-case startup bench.
B: Codex three-page CSR/PFS mount regression (ps_hpm1_startup_cdc_aperture_001).
Both re-use the archived commands; only the HPM1 fabric path now points at the
src/ file (byte-identical to the verified INIT0 candidate). Outputs go to a new
results root and every case line is compared with the archived run.
"""
import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mailbox_pfs_hold'))
from common import RESULTS, SUB, Blocked, desc, now, run_step, write_json, sha256

OUT = RESULTS / 'ps_hpm1_init0_regression_001'
SRC3 = SUB / 'src/helix_isac/transport/rtl/ps_control_fabric_three_pages.sv'
REL = SUB / 'src/helix_isac/transport/rtl/legacy_domain_reset_release.sv'
CAND = RESULTS / 'rx_time_tx_bram_preparation_001/HPM1_STARTUP_CDC_002/ps_control_fabric_three_pages.sv'
BENCHES = {
    'startup5': (RESULTS / 'ps_hpm1_startup_cdc_002', ('compile', 'elaborate', 'simulate')),
    'three_page': (RESULTS / 'ps_hpm1_startup_cdc_aperture_001', ('rtl_compile', 'elaborate', 'simulate')),
}


def swap(argv):
    out = []
    for a in argv:
        if a == str(CAND):
            a = str(SRC3)
        elif a.endswith('/legacy_domain_reset_release.sv'):
            a = str(REL)
        out.append(a)
    return out


def case_lines(text):
    return [l for l in text.splitlines() if re.match(r'(PASS|FAIL|RESULT|CASE|HPM1|ERROR|Fatal)', l)]


def main():
    assert sha256(SRC3) == sha256(CAND), 'src three-page file must equal the verified candidate'
    OUT.mkdir(exist_ok=False)
    receipt = dict(status='RUNNING', started=now(), src_three_pages=desc(SRC3), release=desc(REL),
                   candidate=desc(CAND), benches={}, hardware_accessed=False, rf_operations=0, new_dcp_opens=0)
    ok = True
    try:
        for name, (old, steps) in BENCHES.items():
            root = OUT / name; work = root / 'work'; work.mkdir(parents=True)
            rows = []
            for s in steps:
                argv = swap(json.loads((old / s / 'COMMAND.json').read_text())['argv'])
                r = run_step(root, s, argv, work, 1800); rows.append(r)
                if r['returncode'] != 0:
                    raise RuntimeError(f'{name}/{s} rc={r["returncode"]}')
            new = case_lines((root / 'simulate/stdout').read_text())
            ref = case_lines((old / 'simulate/stdout').read_text())
            same = new == ref
            passed = any('PASS' in l for l in new) and not any(l.startswith(('FAIL', 'ERROR', 'Fatal')) for l in new)
            ok &= same and passed
            receipt['benches'][name] = dict(archived_root=str(old), steps=rows, case_lines=new, archived_case_lines=ref,
                                            identical_to_archived=same, passed=passed)
    except Blocked as e:
        receipt.update(status='BLOCKED', reason=str(e)); write_json(OUT / 'RECEIPT.json', receipt); raise
    except Exception as e:
        receipt.update(status='FAILED', reason=str(e)); write_json(OUT / 'RECEIPT.json', receipt); raise
    receipt.update(status='PASS_HPM1_INIT0_SRC_REGRESSION' if ok else 'FAILED', finished=now())
    write_json(OUT / 'RECEIPT.json', receipt)
    print(receipt['status'], {k: (v['passed'], v['identical_to_archived'], len(v['case_lines'])) for k, v in receipt['benches'].items()})


if __name__ == '__main__':
    main()
