"""Offline review of rtl_rebuild_004 (final.dcp) and its review_002 measurements vs 20656f34.

Reads only saved text outputs; writes REVIEW.json into the review root. No Vivado, no DCP.
Fixed-cohort semantics follow Codex reopen.review (TABLES, BANK_CAPTURE, bank_bounds.records).
"""
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mailbox_pfs_hold'))
from common import RESULTS, desc, now, write_json

BUILD = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004'
ROOT = RESULTS / 'ps_board_113_integrated_rtl_rebuild_004_review_002'
I, E, M = BUILD / 'impl/work', ROOT / 'extras/work', ROOT / 'measure/work'
REF = RESULTS / 'ps_board_113_integrated_three_first_stages_001/work'
PAIR = RESULTS / 'ps_board_113_integrated_tx_pair_readback_001/work'
PRIOR = RESULTS / 'ps_board_113_integrated_final_fixed_guards_001/work'
V2 = RESULTS / ('rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/'
                'wait_receipt/control_integration/cdc_adc_scope/profile_order_v2')


def rows(p):
    lines = Path(p).read_text().splitlines()
    head = lines[0].split('\t')
    return [dict(zip(head, l.split('\t'))) for l in lines[1:] if l]


def summary(p):
    t = Path(p).read_text(); i = t.index('Design Timing Summary')
    n = next(l for l in t[i:].splitlines() if re.match(r'\s+-?\d', l)).split()
    k = ['WNS', 'TNS', 'TNS_failing', 'TNS_total', 'WHS', 'THS', 'THS_failing', 'THS_total', 'WPWS', 'TPWS', 'TPWS_failing', 'TPWS_total']
    return {a: (float(b) if '.' in b else int(b)) for a, b in zip(k, n)}


def classify(p):
    c = Counter()
    for r in rows(p):
        if r['source'].startswith('SATURATED'):
            c['saturated'] += 1; continue
        asyn = r['destination'].rsplit('/', 1)[-1] in ('CLR', 'PRE')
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


def bank_identity(old, new):
    keys = ('group', 'reported_direction', 'external', 'mode', 'pin', 'intrinsic')
    ki = lambda r: tuple(r[k] for k in keys)
    o = {ki(r): r for r in old}
    out = dict(identity_identical=Counter(map(ki, new)) == Counter(map(ki, old)))
    for k in ('q_to_pin_ns', 'bound_from_dac_q_ns'):
        for mode in ('max', 'min'):
            nv = [float(r[k]) for r in new if r['mode'] == mode]; ov = [float(r[k]) for r in old if r['mode'] == mode]
            d = [float(r[k]) - float(o[ki(r)][k]) for r in new if r['mode'] == mode and ki(r) in o]
            out[f'{k}_{mode}'] = dict(new=[min(nv), max(nv)], ref=[min(ov), max(ov)], delta=[round(min(d), 3), round(max(d), 3)])
    return out


def tools():
    spec = importlib.util.spec_from_file_location('codex_reopen', V2 / 'mailbox/reopen.py')
    m = importlib.util.module_from_spec(spec); sys.path.insert(0, str(V2)); spec.loader.exec_module(m)
    spec = importlib.util.spec_from_file_location('bank_record_audit', V2 / 'bank_bounds.py')
    b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    return m, b


def main():
    m, b = tools()
    table = lambda rt, k: Counter(tuple(sorted(r.items())) for r in m.rows(rt / k))
    diff = lambda a, c: dict(added=sum((c - a).values()), removed=sum((a - c).values()))
    keyset = lambda rt, k, cols: Counter(tuple(r.get(c) for c in cols) for r in m.rows(rt / k))
    fixed = {}
    for k in m.TABLES:
        cols = [c for c in m.rows(M / k)[0].keys() if not re.search(r'slack|delay|_ps|data|skew|ns$', c)] if m.rows(M / k) else []
        worst = {}
        for tag, rt in (('ref', PAIR), ('new', M)):
            for mode in ('max', 'min'):
                s = [float(r['slack']) for r in m.rows(rt / k) if r.get('mode') == mode and r.get('slack') not in (None, '', 'none')]
                if s:
                    worst[f'{tag}_{mode}'] = min(s)
        fixed[k] = dict(rows=len(m.rows(M / k)), ref_rows=len(m.rows(PAIR / k)), worst_slack=worst, full_vs_20656f34=diff(table(PAIR, k), table(M, k)),
                        identity_columns=cols, identity_vs_20656f34=diff(keyset(PAIR, k, cols), keyset(M, k, cols)))
    oldbank = json.loads((V2 / 'BANK_CAPTURE.json').read_text())['rows']
    newbank = [r for f in sorted(M.glob('bank_*.rpt')) for r in b.records(f)]
    cdc0, cdc1 = parse_cdc(REF / 'CDC.rpt'), parse_cdc(I / 'CDC.rpt')
    by = lambda rs: {' '.join(k): v for k, v in sorted(Counter((r['id'], r['severity']) for r in rs).items())}
    ends = lambda rs: Counter((r['id'], r['source'], r['dest']) for r in rs)
    clocks = {r['pin']: r['clock'] for r in rows(E / 'CDC_ENDPOINT_CLOCKS.tsv')}
    label = Counter(); mism = []
    for r in cdc1:
        a = clocks.get(r['dest'])
        if a is None:
            label['no_lookup'] += 1
        elif r['dst_clock'] in [c.strip('{}') for c in a.split()]:  # Tcl list braces around names with []
            label['section_label_matches_endpoint_clock'] += 1
        else:
            label['differs'] += 1; mism.append(dict(section=r['dst_clock'], actual=a, dest=r['dest'], id=r['id']))
    review = dict(
        generated=now(), build_receipt=desc(BUILD / 'RECEIPT.json'), review_receipt=desc(ROOT / 'RECEIPT.json'),
        timing=dict(reference_20656f34=dict(summary=summary(REF / 'TIMING.rpt'), counts=classify(REF / 'BOARD_FAIL.tsv')),
                    final=dict(summary=summary(I / 'TIMING.rpt'), counts=classify(I / 'final_FAIL.tsv')),
                    stages={t: dict(summary=summary(I / f'{t}_SUMMARY.rpt'), counts=classify(I / f'{t}_FAIL.tsv') if (I / f'{t}_FAIL.tsv').exists() else None)
                            for t in ('placed', 'routed', 'eco', 'physopt') if (I / f'{t}_SUMMARY.rpt').exists()},
                    choice=(I / 'CHOICE.tsv').read_text().splitlines()),
        targets_after_physopt=rows(I / 'physopt_TARGETS.tsv'),
        fixed_tables=fixed,
        adc_dac=dict(rows=len(m.rows(M / 'ADC_DAC.tsv')), full_vs_20656f34=diff(table(REF, 'ADC_DAC.tsv'), table(M, 'ADC_DAC.tsv')),
                     negative=[r for r in m.rows(M / 'ADC_DAC.tsv') if float(r['slack']) < 0]),
        bram66=diff(table(REF, 'BRAM66_ROUTED.tsv'), table(M, 'BRAM66_ROUTED.tsv')),
        adc_valid_pips_identical=(M / 'ADC_VALID_ROUTED_PIPS.txt').read_bytes() == (REF / 'ADC_VALID_ROUTED_PIPS.txt').read_bytes(),
        bank=dict(rows=len(newbank), ref_rows=len(oldbank),
                  full_vs_capture=diff(Counter(tuple(sorted(r.items())) for r in oldbank), Counter(tuple(sorted(r.items())) for r in newbank))),
        bank_identity=bank_identity(oldbank, newbank),
        bank_pins=diff(table(RESULTS / 'ps_board_113_integrated_warm_stop_origins_001/work', 'BANK_PINS.tsv'), table(M, 'BANK_PINS.tsv')),
        udp_skew={k: [re.findall(r'(?:Actual Bus Skew:|^\s*Bus Skew:)\s*([0-9.]+)\s*ns', (rt / f'skew_{k}.rpt').read_text(), re.M)
                      for rt in (PAIR, M)] for k in ('ip', 'gateway')},
        cdc=dict(reference=by(cdc0), final=by(cdc1), added=[list(k) for k in (ends(cdc1) - ends(cdc0))],
                 removed=[list(k) for k in (ends(cdc0) - ends(cdc1))],
                 cdc1=[r for r in cdc1 if r['id'] == 'CDC-1'], cdc7=[r for r in cdc1 if r['id'] == 'CDC-7'],
                 hpm1_startup_rows=[r for r in cdc1 if 'startup_armed' in r['dest']],
                 label_check=dict(label), label_mismatch_count=len(mism), label_mismatches=mism[:40]),
        exception_checks=rows(E / 'EXCEPTION_CHECKS.tsv'), c_logic=(E / 'C_LOGIC.tsv').read_text().splitlines(),
        manager_restart_cells=(E / 'MANAGER_RESTART_CELLS.tsv').read_text().splitlines(),
        veto_scope=rows(E / 'VETO_SCOPE.tsv'), item7_corners=json.loads((ROOT / 'ITEM7_CORNERS.json').read_text()),
        hardware_accessed=False, rf_operations=0, bitstream=False, dcp_opened=0)
    write_json(ROOT / 'REVIEW.json', review)
    print(json.dumps(dict(timing=review['timing']['final'], fixed={k: (v['rows'], v['full_vs_20656f34'], v['identity_vs_20656f34']) for k, v in fixed.items()},
                          adc=review['adc_dac']['full_vs_20656f34'], adc_neg=len(review['adc_dac']['negative']), bram66=review['bram66'],
                          pips=review['adc_valid_pips_identical'], bank=review['bank'], bank_pins=review['bank_pins'], skew=review['udp_skew'],
                          cdc=review['cdc']['final'], label=review['cdc']['label_check']), indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
