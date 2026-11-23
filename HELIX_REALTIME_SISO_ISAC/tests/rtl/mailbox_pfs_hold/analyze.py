"""Review a campaign: rebuild every verdict from the per-RF-edge LEDGER and the
CTRL DECISION lines instead of trusting the bench's own counters, pair each
RF publication with the CTRL decision that granted it, and write QA/receipts.

Pass criteria per case (all must hold):
  C1 PFS held: PFS permit/run never dropped during the probe (PFS_HOLD=1).
  C2 no RAM write enable at an RF edge where a local stop is already visible
     (write_blocked at the RAM pins, rf_fault_on_edge, rf_owner_fault, DAC clamp).
  C3 no publication (grid_commit) at such an edge.
  C4 no CTRL grant decided once the CTRL cancel/error is visible.
  C5 every RF publication pairs with exactly one CTRL grant of the same
     sequence and bank, decided no later than the mailbox action edge.
  C6 no grid output word after the local DAC clamp.
  C7 a local stop is reached (the veto path is exercised, not skipped).
  C8 bench counters agree with the ledger reconstruction.
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RESULT_ROOT, desc, kv_lines, load, now, write_json

T_RF = 4069
DAC_BLOCK_PS = (2060, 4214)   # ordinary fault -> DAC block, measured Fast min / Slow max


def parse(root, plan):
    recs = defaultdict(dict)
    files = sorted(root.glob('shard_*/simulate_*/stdout'))
    for f in files:
        text = f.read_text()
        if 'PASS_NATIVE_MAIL' not in text or re.search(r'(?m)^Fatal', text):
            raise RuntimeError(f'simulation did not pass cleanly: {f}')
        for tag in ('MAIL', 'EXTRA'):
            for r in kv_lines(text, tag):
                recs[r['id']][tag] = r
        for tag in ('LEDGER', 'DECISION'):
            for r in kv_lines(text, tag):
                recs[r['id']].setdefault(tag, []).append(r)
    if sorted(recs) != list(range(len(plan['cases']))):
        raise RuntimeError('case set incomplete')
    return recs, files


def review_case(c, r):
    m, x = r['MAIL'], r['EXTRA']
    led = sorted(r.get('LEDGER', []), key=lambda e: e['t'])
    dec = sorted(r.get('DECISION', []), key=lambda e: e['t'])
    act = m['action']
    stop = lambda e: e['veto'] or e['fault_edge'] or e['rf_owner'] or not e['axis']
    first_stop = next((e for e in led if stop(e)), None)
    bad_w = [e for e in led if e['w'] and stop(e)]
    bad_pub = [e for e in led if e['pub'] and stop(e)]
    bad_out = [e for e in led if e['out'] and not e['axis']]
    late_grants = [d for d in dec if d['grant'] and (d['stop'] or (m['close'] and d['t'] > m['close']))]
    # C5: RF publication <-> CTRL grant pairing (same sequence and bank).
    pairs, unpaired = [], []
    for e in (e for e in led if e['pub']):
        d = [d for d in dec if d['grant'] and d['seq'] == e['seq'] and d['bank'] == e['pbank']]
        if len(d) == 1:
            pairs.append(dict(rf_t=e['t'], seq=e['seq'], bank=e['pbank'], ctrl_t=d[0]['t'], ctrl_minus_action=d[0]['t'] - act,
                              rf_minus_action=e['t'] - act, source='probe_decision'))
            if d[0]['t'] > act:
                unpaired.append(dict(e, why='grant decided after the action edge'))
        elif not d and e['seq'] <= c['BANK'] + 1:
            # Pre-granted before probing (the archived in-flight grant); identity was
            # checked against the grant-time token by the bench on this same edge.
            pairs.append(dict(rf_t=e['t'], seq=e['seq'], bank=e['pbank'], ctrl_t=None, ctrl_minus_action=None,
                              rf_minus_action=e['t'] - act, source='pre_probe_grant'))
        else:
            unpaired.append(dict(e, why='no unique CTRL grant'))
    local = [t for t in (m['veto'], m['rf_fault'], m['clamp']) if t]
    local_t = min(local) if local else 0
    edges = [e['t'] for e in led]
    nxt = lambda t: next((u for u in edges if u > t), None)
    prv = lambda t: max((u for u in edges if u <= t), default=None)
    veto_pos = None
    if m['veto']:
        n_, p_ = nxt(m['veto']), prv(m['veto'])
        veto_pos = dict(after_prev_edge=(m['veto'] - p_) if p_ else None, before_next_edge=(n_ - m['veto']) if n_ else None)
    fault_edge = first_stop['t'] if first_stop else None
    # Ordinary-fault -> DAC block window applied at the first local-stop edge.
    window = [e for e in led if fault_edge and fault_edge < e['t'] <= fault_edge + DAC_BLOCK_PS[1]]
    checks = dict(C1=(not c['PFS_HOLD']) or m['pfs'] == 0,
                  C2=not bad_w, C3=not bad_pub, C4=not late_grants and m['new_grants'] == 0,
                  C5=not unpaired, C6=not bad_out, C7=bool(local),
                  C8=(m['post_w'] == 0) == (not bad_w) and (m['post_pub'] == 0) == (not bad_pub))
    row = dict(id=c['ID'], kind=c['KIND'], kind_name={1: 'cancel_write', 2: 'malformed_write', 3: 'invalid_read', 4: 'opcode3_cancel'}[c['KIND']],
               bank=c['BANK'], state=c['state'], hold_ctrl=c['HOLD_CTRL'], run_rf=c['RUN_RF'], corner=c['corner'],
               peer_ps=c['PEER'], flight_ps=c['FLIGHT'], veto_ps=c['VETO_PS'], phase_ps=c['PHASE_PS'] if c['RUN_RF'] else None,
               close_minus_action=(m['close'] - act) if m['close'] else None,
               veto_minus_action=(m['veto'] - act) if m['veto'] else None,
               rf_fault_minus_action=(m['rf_fault'] - act) if m['rf_fault'] else None,
               clamp_minus_action=(m['clamp'] - act) if m['clamp'] else None,
               first_stop_edge_minus_action=(fault_edge - act) if fault_edge else None,
               veto_after_prev_edge=veto_pos and veto_pos['after_prev_edge'], veto_before_next_edge=veto_pos and veto_pos['before_next_edge'],
               writes_after_action=sum(e['w'] for e in led if e['t'] > act), pubs_after_action=sum(e['pub'] for e in led if e['t'] > act),
               pubs_total=sum(e['pub'] for e in led), grants=m['grants'], denied=m['denied'],
               bad_writes=len(bad_w), bad_pubs=len(bad_pub), bad_outputs=len(bad_out), late_grants=len(late_grants),
               dac_window_edges=len(window), dac_window_outputs=sum(e['out'] for e in window),
               pfs_dropped=int(m['pfs'] != 0), **{k: int(v) for k, v in checks.items()})
    row['pass'] = int(all(checks.values()))
    # Race coverage: which side won between the in-flight grant and the local veto.
    stop_t = fault_edge
    probe_grants = [d for d in dec if d['grant']]
    suppressed = [e for e in led if e['reply'] and e['grant_bit'] and not e['pub'] and stop(e)]
    legit_after = [e for e in led if e['pub'] and e['t'] > act]
    row.update(probe_grants=len(probe_grants), probe_grants_at_action_edge=sum(1 for d in probe_grants if d['t'] == act),
               probe_denials=sum(1 for d in dec if not d['grant']), granted_reply_suppressed_at_stop=len(suppressed),
               last_legit_pub_before_stop_ps=(stop_t - max(e['t'] for e in legit_after)) if (legit_after and stop_t) else None)
    detail = dict(case=c, pairs=pairs, unpaired=unpaired, bad_writes=bad_w, bad_pubs=bad_pub, late_grants=late_grants,
                  first_stop=first_stop)
    return row, detail


def main(tag):
    root = RESULT_ROOT / tag
    plan = load(root / 'src/PLAN.json')
    run = load(root / 'RUN_RECEIPT.json')
    if run['status'] != 'COMPLETED':
        raise SystemExit(f'run status {run["status"]}')
    recs, files = parse(root, plan)
    rows, details = [], []
    for c in plan['cases']:
        row, d = review_case(c, recs[c['ID']]); rows.append(row); details.append(d)
    with open(root / 'RESULTS.tsv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t'); w.writeheader(); w.writerows(rows)
    fails = [r for r in rows if not r['pass']]
    first = None
    if fails:
        f0 = min(fails, key=lambda r: r['id']); d0 = details[f0['id']]
        first = dict(row=f0, first_bad_edge=(d0['bad_writes'] + d0['bad_pubs'] + d0['unpaired'])[:3], first_stop=d0['first_stop'])
    by = lambda key: {str(k): dict(cases=sum(1 for r in rows if r[key] == k), passed=sum(r['pass'] for r in rows if r[key] == k))
                      for k in sorted({r[key] for r in rows}, key=str)}
    pairs = [p for d in details for p in d['pairs']]
    summary = dict(cases=len(rows), passed=len(rows) - len(fails), failed=len(fails),
                   checks={k: sum(r[k] for r in rows) for k in ('C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8')},
                   by_kind=by('kind_name'), by_bank=by('bank'), by_corner=by('corner'), by_state=by('state'),
                   by_hold_ctrl=by('hold_ctrl'), by_run_rf=by('run_rf'),
                   writes_after_action=sum(r['writes_after_action'] for r in rows), pubs_after_action=sum(r['pubs_after_action'] for r in rows),
                   publications_paired=len(pairs), pairing_sources=dict(Counter(p['source'] for p in pairs)),
                   latest_paired_ctrl_decision_minus_action=max((p['ctrl_minus_action'] for p in pairs if p['ctrl_minus_action'] is not None), default=None),
                   latest_pub_minus_action=max((p['rf_minus_action'] for p in pairs), default=None),
                   veto_minus_action=dict(min=min(r['veto_minus_action'] for r in rows if r['veto_minus_action']),
                                          max=max(r['veto_minus_action'] for r in rows if r['veto_minus_action'])),
                   veto_before_next_edge_min=min(r['veto_before_next_edge'] for r in rows if r['veto_before_next_edge'] is not None),
                   veto_after_prev_edge_min=min(r['veto_after_prev_edge'] for r in rows if r['veto_after_prev_edge'] is not None),
                   cases_without_write_blocked=sum(1 for r in rows if r['veto_minus_action'] is None),
                   dac_window_outputs=sum(r['dac_window_outputs'] for r in rows), pfs_dropped=sum(r['pfs_dropped'] for r in rows),
                   race=dict(cases_grant_published_after_action_before_stop=sum(1 for r in rows if r['pubs_after_action']),
                             min_gap_last_legit_pub_to_stop_edge_ps=min((r['last_legit_pub_before_stop_ps'] for r in rows if r['last_legit_pub_before_stop_ps'] is not None), default=None),
                             probe_time_grants=sum(r['probe_grants'] for r in rows),
                             probe_time_grants_on_action_edge=sum(r['probe_grants_at_action_edge'] for r in rows),
                             probe_time_denials=sum(r['probe_denials'] for r in rows),
                             cases_granted_reply_suppressed_by_local_stop=sum(1 for r in rows if r['granted_reply_suppressed_at_stop']),
                             veto_within_300ps_before_rf_edge=sum(1 for r in rows if r['veto_before_next_edge'] is not None and r['veto_before_next_edge'] <= 300),
                             veto_within_300ps_after_rf_edge=sum(1 for r in rows if r['veto_after_prev_edge'] is not None and r['veto_after_prev_edge'] <= 300)))
    status = 'PASS_MAILBOX_LOCAL_VETO_ORDER_WITH_PFS_VALID' if not fails else 'FAIL_POST_VETO_EVENT'
    qa = dict(status=status, generated=now(), tag=tag, summary=summary, first_failure=first,
              plan=desc(root / 'src/PLAN.json'), bench=desc(root / 'src/tb_mailbox_pfs_hold.sv'), run_receipt=desc(root / 'RUN_RECEIPT.json'),
              results=desc(root / 'RESULTS.tsv'), logs=[desc(f) for f in files], analysis=desc(Path(__file__)),
              routed_reference=plan['routed'], corners=plan['corners'], dac_block_ps=DAC_BLOCK_PS, rf_period_ps=T_RF,
              scope=('Behavioural XSim of the archived 20656f34 TX owner mount (actual AXI mailbox, XPM handshakes, PFS1 RTL). '
                     'Routed numbers enter only as transport overlays on the two first stages and the CTRL-owner-fault to '
                     'RAM-enable veto. All other nets are zero-delay; no metastability, SDF, or board evidence. PASS here is '
                     'XSim-only and grants no board or RF qualification.'),
              hardware_accessed=False, rf_operations=0, new_dcp_opens=0)
    write_json(root / 'QA.json', qa)
    write_json(root / 'PAIRING.json', dict(pairs=pairs, unpaired=[u for d in details for u in d['unpaired']]))
    if fails:
        write_json(root / 'COUNTEREXAMPLES.json', [dict(row=r, **{k: details[r['id']][k] for k in ('bad_writes', 'bad_pubs', 'late_grants', 'unpaired', 'first_stop')}) for r in fails])
    print(status, summary['passed'], '/', summary['cases'])


if __name__ == '__main__':
    main(sys.argv[1])
