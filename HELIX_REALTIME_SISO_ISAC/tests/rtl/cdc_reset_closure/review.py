"""Offline review of results/ps_board_113_integrated_cdc_reset_closure_001 (items 1-8).

Reads only the text outputs of the authorized run and of the 20656f34
reference roots; writes REVIEW.json into the run root. No Vivado, no DCP.
"""
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mailbox_pfs_hold'))
from common import RESULTS, desc, now, write_json

ROOT = RESULTS / 'ps_board_113_integrated_cdc_reset_closure_008'
W, M = ROOT / 'work', ROOT / 'measure/work'
REF = RESULTS / 'ps_board_113_integrated_three_first_stages_001/work'
PAIR = RESULTS / 'ps_board_113_integrated_tx_pair_readback_001/work'
V2 = RESULTS / ('rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/'
                'wait_receipt/control_integration/cdc_adc_scope/profile_order_v2')


def rows(p):
    lines = Path(p).read_text().splitlines()
    head = lines[0].split('\t')
    return [dict(zip(head, l.split('\t'))) for l in lines[1:] if l]


def summary(p):
    t = Path(p).read_text()
    i = t.index('Design Timing Summary')
    nums = next(l for l in t[i:].splitlines() if re.match(r'\s+-?\d', l)).split()
    k = ['WNS', 'TNS', 'TNS_failing', 'TNS_total', 'WHS', 'THS', 'THS_failing', 'THS_total', 'WPWS', 'TPWS', 'TPWS_failing', 'TPWS_total']
    return {a: (float(b) if '.' in b else int(b)) for a, b in zip(k, nums)}


def classify(p):
    c = Counter()
    for r in rows(p):
        pin = r['destination'].rsplit('/', 1)[-1]
        asyn = pin in ('CLR', 'PRE')
        c[('recovery' if asyn else 'setup') if r['mode'] == 'max' else ('removal' if asyn else 'hold')] += 1
    return dict(c)


def parse_cdc(p):
    out, src, dst = [], None, None
    for l in Path(p).read_text().splitlines():
        if l.startswith('Source Clock:'):
            src = l.split(':', 1)[1].strip()
        elif l.startswith('Destination Clock:'):
            dst = l.split(':', 1)[1].strip()
        elif re.match(r'\s*\d+\s+CDC-\d+\s', l):
            f = re.split(r'\s{2,}', l.strip())
            out.append(dict(src_clock=src, dst_clock=dst, id=f[1], severity=f[2], exception=f[5], source=f[6], dest=f[7]))
    return out


def codex_review_tools():
    spec = importlib.util.spec_from_file_location('codex_reopen', V2 / 'mailbox/reopen.py')
    m = importlib.util.module_from_spec(spec); sys.path.insert(0, str(V2)); spec.loader.exec_module(m)
    spec = importlib.util.spec_from_file_location('bank_record_audit', V2 / 'bank_bounds.py')
    b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    return m, b


def main():
    receipt = json.loads((ROOT / 'RECEIPT.json').read_text())
    ref_s, new_s = summary(REF / 'TIMING.rpt'), summary(W / 'TIMING.rpt')
    ref_c, new_c = classify(REF / 'BOARD_FAIL.tsv'), classify(W / 'final_FAIL.tsv')
    fails = {(r['mode'], r['destination']): r for r in rows(W / 'final_FAIL.tsv')}
    reff = {(r['mode'], r['destination']): r for r in rows(REF / 'BOARD_FAIL.tsv')}
    stages = {}
    for tag in ('reference', 'eco', 'physopt', 'final'):
        if (W / f'{tag}_SUMMARY.rpt').exists():
            stages[tag] = dict(summary=summary(W / f'{tag}_SUMMARY.rpt'), counts=classify(W / f'{tag}_FAIL.tsv'))
    # Items 6c/8: CDC
    cdc0, cdc1 = parse_cdc(REF / 'CDC.rpt'), parse_cdc(W / 'CDC.rpt')
    by = lambda rs: Counter((r['id'], r['severity']) for r in rs)
    clocks = {r['pin']: r['clock'] for r in rows(W / 'CDC_ENDPOINT_CLOCKS.tsv')}
    label = Counter()
    mism = []
    for r in cdc1:
        actual = clocks.get(r['dest'])
        if actual is None:
            label['no_clock_lookup'] += 1
        elif r['dst_clock'] in actual.split():
            label['label_matches_endpoint_clock'] += 1
        else:
            label['label_differs'] += 1; mism.append(dict(section=r['dst_clock'], actual=actual, dest=r['dest'], id=r['id']))
    cdc1_rows = [r for r in cdc1 if r['id'] == 'CDC-1']
    hpm1_startup = [r for r in cdc1 if 'helix_hpm1_control_0/inst/bridge/startup_armed' in r['dest']]
    bridge_rows0 = Counter((r['id'], r['exception'], r['dest']) for r in cdc0 if '/helix_hpm1_control_0/inst/bridge/' in r['dest'])
    bridge_rows1 = Counter((r['id'], r['exception'], r['dest']) for r in cdc1 if '/helix_hpm1_control_0/inst/bridge/' in r['dest'])
    # Item 4: fixed cohorts (Codex review semantics)
    m, b = codex_review_tools()
    table = lambda rt, k: Counter(tuple(sorted(r.items())) for r in m.rows(rt / k))
    diff = lambda a, c: dict(added=sum((c - a).values()), removed=sum((a - c).values()))
    fixed = {k: dict(rows=len(m.rows(M / k)), vs_pair_readback=diff(table(PAIR, k), table(M, k))) for k in m.TABLES}
    oldbank = json.loads((V2 / 'BANK_CAPTURE.json').read_text())['rows']
    newbank = [r for f in sorted(M.glob('bank_*.rpt')) for r in b.records(f)]
    bank = diff(Counter(tuple(sorted(r.items())) for r in oldbank), Counter(tuple(sorted(r.items())) for r in newbank))
    skew = {k: re.findall(r'(?:Actual Bus Skew:|^\s*Bus Skew:)\s*([0-9.]+)\s*ns', (M / f'skew_{k}.rpt').read_text(), re.M) for k in ('ip', 'gateway')}
    # Item 5: veto -> RAM enables
    veto = rows(W / 'VETO_RAM.tsv')
    vsum = {}
    for r in veto:
        if r['timed_paths'] != '1':
            continue
        k = (r['corner'], r['mode'], r['group'])
        v = int(r['data_ps']); lo, hi, n, kinds = vsum.get(k, (v, v, 0, set()))
        vsum[k] = (min(lo, v), max(hi, v), n + 1, kinds | {r['kind']})
    missing = Counter((r['corner'], r['mode'], r['group']) for r in veto if r['timed_paths'] != '1')
    # Item 7 inputs: first-stage flights (full pin-to-pin, Fast min / Slow max)
    flights = {}
    for r in rows(M / 'TOTAL_NET_DELAYS.tsv'):
        if r['delay_scope'] == 'full_pin_to_pin':
            flights[r['case']] = dict(fast_min=int(float(r['fast_min_ps'])), slow_max=int(float(r['slow_max_ps'])))
    ref_flights = {}
    for r in rows(PAIR / 'TOTAL_NET_DELAYS.tsv'):
        if r['delay_scope'] == 'full_pin_to_pin':
            ref_flights[r['case']] = dict(fast_min=int(float(r['fast_min_ps'])), slow_max=int(float(r['slow_max_ps'])))
    review = dict(
        generated=now(), run_receipt=desc(ROOT / 'RECEIPT.json'), run_status=receipt['status'],
        reference_unchanged=receipt.get('reference_unchanged'),
        timing=dict(reference_20656f34=dict(summary=ref_s, counts=ref_c), new=dict(summary=new_s, counts=new_c), stages=stages,
                    choice=(W / 'CHOICE.tsv').read_text().splitlines()),
        failures=dict(resolved=sorted(k[1] for k in reff if k not in fails),
                      remaining=[dict(mode=k[0], destination=k[1], slack=r['slack'], ref_slack=reff.get(k, {}).get('slack')) for k, r in fails.items()],
                      new=[dict(mode=k[0], destination=k[1], slack=r['slack']) for k, r in fails.items() if k not in reff]),
        targets=dict(eco=rows(W / 'eco_TARGETS.tsv'), physopt=rows(W / 'physopt_TARGETS.tsv')),
        physopt_log=(W / 'PHYSOPT_LOG.txt').read_text()[:4000],
        cdc=dict(reference=dict(map(lambda kv: (' '.join(kv[0]), kv[1]), by(cdc0).items())),
                 new=dict(map(lambda kv: (' '.join(kv[0]), kv[1]), by(cdc1).items())),
                 cdc1=cdc1_rows, hpm1_startup_rows=hpm1_startup,
                 bridge_added=[list(k) for k in (bridge_rows1 - bridge_rows0)], bridge_removed=[list(k) for k in (bridge_rows0 - bridge_rows1)],
                 label_check=dict(label), label_mismatches=mism[:50], label_mismatch_count=len(mism)),
        exceptions=rows(W / 'EXCEPTION_CHECKS.tsv'), c_logic=(W / 'C_LOGIC.tsv').read_text().splitlines(),
        manager_restart_cells=(W / 'MANAGER_RESTART_CELLS.tsv').read_text().splitlines(),
        veto=dict(scope=rows(W / 'VETO_SCOPE.tsv'), ranges={'/'.join(k): dict(min_ps=v[0], max_ps=v[1], pins=v[2], kinds=sorted(v[3])) for k, v in vsum.items()},
                  missing={'/'.join(k): n for k, n in missing.items()}),
        fixed=fixed, bank_rows=len(newbank), bank_vs_capture=bank,
        adc_dac_vs_reference=diff(table(REF, 'ADC_DAC.tsv'), table(M, 'ADC_DAC.tsv')),
        bram66_vs_reference=diff(table(REF, 'BRAM66_ROUTED.tsv'), table(M, 'BRAM66_ROUTED.tsv')),
        adc_valid_pips_identical=(M / 'ADC_VALID_ROUTED_PIPS.txt').read_bytes() == (REF / 'ADC_VALID_ROUTED_PIPS.txt').read_bytes(),
        udp_skew=skew, first_stage_flights=dict(new=flights, bounded_copy_f4ac6b72=ref_flights),
        hardware_accessed=False, rf_operations=0, bitstream=False)
    write_json(ROOT / 'REVIEW.json', review)
    print(json.dumps(dict(timing=review['timing']['new'], ref=review['timing']['reference_20656f34']), indent=1))


if __name__ == '__main__':
    main()
