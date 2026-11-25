"""Rebuild A gates (VIVADO_REBUILD_A_PLAN_001.md): one read-only open of the rebuild-A final.dcp, then an
offline comparison with the reference 5f290515.

  dcp     rebuild_a_gates.tcl (timing, CDC with CDC-7 + 20 waivers, methodology, check_timing,
          exception coverage, age_cycles count, F2 endpoints, watchdog_windows edges, rows 2/3 names)
  review  readback vs 5f290515: guards tables / BRAM66 / ADC valid PIPs / 692 bank rows from
          rebuild_a measure vs rtl_rebuild_004_review_002 measure; CDC Critical set vs freeze_check_001;
          watchdog edges vs ps_board_033_watchdog_windows_001; veto gate from the build receipt.
GATES.json lists every gate with PASS/FAIL; nothing is promoted.

  python3 rebuild_a_gates.py [--offline-only]
"""
import importlib.util
import json
import shutil
import sys
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('rebuild_run', HERE / 'run.py')
rb = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rb)
_spec = importlib.util.spec_from_file_location('review', HERE / 'review.py')
rv = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rv)
from common import RESULTS, desc, now, sha256, write_json  # noqa: E402

BUILD = RESULTS / 'ps_board_113_integrated_rtl_rebuild_a_001'
NEW = BUILD / 'impl/work/final.dcp'
ROOT = RESULTS / 'ps_board_113_integrated_rtl_rebuild_a_001_gates_001'
REF_MEASURE = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004_review_002/measure/work'
REF_CDC = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004_freeze_check_001/work/CDC_WAIVED.rpt'
WD_REF = RESULTS / 'ps_board_033_watchdog_windows_001/work'
WAIVER = HERE.parent / 'cdc_reset_closure/cdc7_waiver.xdc'
WAIVERS20 = HERE.parent / 'cdc_reset_closure/cdc_critical_waivers.xdc'


def offline(w):
    g = {}
    t = rv.summary(w / 'TIMING.rpt')
    fails = [l for l in (w / 'FAIL.tsv').read_text().splitlines() if l.strip()]
    g['timing'] = dict(summary=t, failing_endpoints=len(fails), ok=t['WNS'] >= 0 and t['WHS'] >= 0 and not fails)
    crit = lambda p: Counter((r['source'], r['dest']) for r in rv.parse_cdc(p) if r['severity'] == 'Critical')
    c0, c1 = crit(REF_CDC), crit(w / 'CDC_WAIVED.rpt')
    new_crit = sorted(set(c1) - set(c0))
    g['cdc'] = dict(reference_critical=len(c0), new_critical_total=len(c1), not_in_reference=new_crit, ok=not new_crit)
    f2 = [l.split('\t') for l in (w / 'F2_ENDPOINTS.tsv').read_text().splitlines() if l]
    rows = rv.parse_cdc(w / 'CDC_WAIVED.rpt')
    touch = [r for r in rows if any(k in r['dest'] or k in r['source'] for k in ('pre_qual_sync0', 'ps_qual_release'))]
    g['f2_endpoints'] = dict(cells=len(f2), cdc_rows=[dict(id=r['id'], severity=r['severity'], src_clock=r['src_clock'],
                             dst_clock=r['dst_clock'], dest=r['dest']) for r in touch],
                             ok=all(r['severity'] != 'Critical' for r in touch))
    age = int((w / 'AGE_CYCLES.txt').read_text().strip())
    g['age_cycles'] = dict(ffs=age, ok=age == 32)
    row23 = dict(l.split('\t') for l in (w / 'ROW23.tsv').read_text().splitlines() if l)
    g['rows_2_3_names'] = dict(found=row23, ok=all(v == '1' for v in row23.values()))
    e0, e1 = rv.rows(WD_REF / 'EDGES.tsv'), rv.rows(w / 'WD_EDGES.tsv')
    key = lambda r: (r['bit'], r['clr'], r['q_edge'], r['clr_edge'], r['kind'])
    ref = {key(r): r for r in e0}
    cmp = [dict(edge=key(r), timed=(ref[key(r)]['timed'], r['timed']), slack=(ref[key(r)]['slack_ns'], r['slack_ns']))
           for r in e1 if key(r) in ref]
    g['watchdog_windows'] = dict(edges=cmp, timed_pattern_same=all(c['timed'][0] == c['timed'][1] for c in cmp) and len(cmp) == len(e0),
                                 ok=all(c['timed'][0] == c['timed'][1] for c in cmp) and len(cmp) == len(e0))
    m, b = rv.tools()
    M = BUILD / 'measure/work'
    table = lambda rt, k: Counter(tuple(sorted(r.items())) for r in m.rows(rt / k))
    fixed = {}
    for k in m.TABLES:
        cols = [c for c in m.rows(M / k)[0].keys() if not __import__('re').search(r'slack|delay|_ps|data|skew|ns$', c)] if m.rows(M / k) else []
        ks = lambda rt: Counter(tuple(r.get(c) for c in cols) for r in m.rows(rt / k))
        fixed[k] = dict(rows=len(m.rows(M / k)), ref_rows=len(m.rows(REF_MEASURE / k)), identity_same=ks(M) == ks(REF_MEASURE))
    old = [r for f in sorted(REF_MEASURE.glob('bank_*.rpt')) for r in b.records(f)]
    new = [r for f in sorted(M.glob('bank_*.rpt')) for r in b.records(f)]
    g['readback'] = dict(fixed_tables=fixed, bank=rv.bank_identity(old, new),
                         bram66_same=table(REF_MEASURE, 'BRAM66_ROUTED.tsv') == table(M, 'BRAM66_ROUTED.tsv'),
                         adc_valid_pips_same=(M / 'ADC_VALID_ROUTED_PIPS.txt').read_bytes() == (REF_MEASURE / 'ADC_VALID_ROUTED_PIPS.txt').read_bytes())
    g['readback']['ok'] = (all(v['identity_same'] for v in fixed.values()) and g['readback']['bank']['identity_identical']
                           and g['readback']['bram66_same'] and g['readback']['adc_valid_pips_same'])
    vg = json.loads((BUILD / 'RECEIPT.json').read_text()).get('veto_gate', {})
    g['veto_b'] = dict(result=vg, ok=vg.get('status') == 'PASS')
    return g


def main():
    if not (BUILD / 'RECEIPT.json').exists() or json.loads((BUILD / 'RECEIPT.json').read_text())['status'] != 'COMPLETED_REBUILD_A_IMPLEMENTATION':
        raise SystemExit('rebuild A implementation is not complete')
    if '--offline-only' not in sys.argv:
        _, checks = rb.closure.prechecks()
        if checks['other_tool_processes'] or checks['mem_available_gib'] <= 20 or ROOT.exists():
            print(json.dumps(checks, indent=1, default=str)); raise SystemExit('PRECHECK_FAILED')
        ROOT.mkdir(); rb.ROOT = ROOT
        w = ROOT / 'work'; w.mkdir()
        for n in ('rf_owner_cone.tcl', 'session_scope.tcl'):
            shutil.copyfile(WD_REF / n, w / n)
        shutil.copyfile(HERE / 'rebuild_a_gates.tcl', w / 'rebuild_a_gates.tcl')
        before = sha256(NEW)
        receipt = dict(status='RUNNING', started=now(), dcp=desc(NEW), steps=[], dcp_written=False, bitstream=False, boot=False)
        rb.vivado(ROOT, 'gates', 'rebuild_a_gates.tcl', w, 3 * 3600, (str(NEW), str(WAIVER), str(WAIVERS20)), 'PASS_REBUILD_A_GATES', receipt)
        receipt['dcp_sha256_unchanged'] = sha256(NEW) == before
        write_json(ROOT / 'RECEIPT.json', receipt)
    g = offline(ROOT / 'work')
    status = 'PASS_REBUILD_A_GATES' if all(v.get('ok') for v in g.values()) else 'GATES_FAILED'
    write_json(ROOT / 'GATES.json', dict(status=status, gates=g, generated=now()))
    print(status, {k: v.get('ok') for k, v in g.items()})


if __name__ == '__main__':
    main()
