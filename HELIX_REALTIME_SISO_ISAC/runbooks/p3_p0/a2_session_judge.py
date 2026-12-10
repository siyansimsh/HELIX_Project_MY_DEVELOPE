"""Score V3 TDM session receipts for A2 on-board acceptance. Reads files only; no board, no network.

For each session root (results/tdm3_phone_day_*): SENSE and DEGRADED counts from events/,
intra-burst stamp intervals from p3_run/Burst_*/WINDOWS.json, and the Doppler floor of every
retained RD array (maps/*/original_dB.npy; demo retention keeps only the newest ones).

The Doppler floor is for the report only. Each array is 16 Doppler rows (fftshift) x 1740
range columns in dB relative to its peak. At the peak range column, rows within +-2 bins
of the peak row (Hamming main lobe) are excluded; the floor is the median of the rest.

DEGRADED bursts are split by cause (user decision 2026-12-10):
  PL_TRACKING  at least one intra-burst interval differs from 123,776 ticks (window timing);
  HOST_SHORT   every interval is 123,776 but IQ is missing (the Host received fewer grids).
--gate LABEL (A2 ON): at least --min-sense SENSE bursts, at most --max-pl-degraded PL_TRACKING
DEGRADED (HOST_SHORT is reported only), every intra-burst interval exactly 123,776 ticks with
consecutive seq, no FAULT, RX disabled at the end.
--gate-off LABEL (A2 OFF, P3PDUA behavior as on 12/09): no FAULT, RX disabled, consecutive seq,
every interval 123,776 or 123,776 +- 32 ticks. DEGRADED counts are reported by cause.
--track-pre/--track-post RECEIPT (report only, no gate): two a2_track.py receipts (read or set);
the 'after' snapshot of each is used. Reports misses/losses/early/late deltas for the --gate
session (or --track-label). The PL counters are 16-bit and wrap (+1 modulo 2**16, a2_tracker.vhd);
they clear only on the ADC epoch reset (RFDC m2_axis_aresetn). delta = (post - pre) mod 2**16 is
exact if fewer than 65,536 increments and no epoch reset happened between the reads; post < pre
is marked wrapped_or_reset because the two cases cannot be told apart from the values alone.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

SLOT = 123776
MAIN_LOBE = 2


def load(path):
    return json.loads(Path(path).read_text())


def burst_dir(root, event):
    path = Path(event['receipt']['path'])
    if path.is_file():
        return path.parent
    return root / 'p3_run' / path.parent.name


def doppler_floor(array):
    d, r = np.unravel_index(int(np.argmax(array)), array.shape)
    rows = [i for i in range(array.shape[0])
            if min(abs(i - d), array.shape[0] - abs(i - d)) > MAIN_LOBE]
    column = array[rows, r]
    return dict(peak_row=int(d), peak_column=int(r), floor_db=float(np.median(column)),
                max_outside_main_lobe_db=float(np.max(column)))


def session(root):
    root = root.resolve(strict=True)
    tdm = load(root / 'TDM_RECEIPT.json')
    events = [load(p) for p in sorted((root / 'events').glob('*.json'))]
    states = Counter((e['role'], e['state']) for e in events)
    sense = [e for e in events if e['role'] == 'SENSE']
    bursts, deviations, floors, missing_arrays = [], Counter(), [], 0
    exact = total = seq_breaks = 0
    for e in sense:
        folder = burst_dir(root, e)
        census = load(folder / 'WINDOWS.json')
        stamps = [(int(s['seq']), int(s['tick'])) for s in census['stamps']]
        steps = [b[1] - a[1] for a, b in zip(stamps, stamps[1:])]
        breaks = sum((b[0] - a[0]) % 2**32 != 1 for a, b in zip(stamps, stamps[1:]))
        ok = sum(s == SLOT for s in steps)
        exact += ok
        total += len(steps)
        seq_breaks += breaks
        deviations.update(s - SLOT for s in steps)
        cause = None
        if e['state'] == 'DEGRADED':
            cause = 'PL_TRACKING' if ok != len(steps) else 'HOST_SHORT'
        row = dict(name=e['name'], state=e['state'], degraded_cause=cause, burst=int(census['burst']), stamps=len(stamps),
                   raw=int(census['raw_count']), missing_iq=int(census['missing_iq']),
                   intervals=len(steps), exact_intervals=ok, seq_breaks=breaks,
                   off_slot_deviations=sorted({s - SLOT for s in steps if s != SLOT}))
        if e['state'] == 'COMPLETE' and e.get('rd'):
            rd = load(e['rd']['path'])
            array = Path(rd['original']['array']['path'])
            if array.is_file():
                f = doppler_floor(np.load(array, allow_pickle=False))
                floors.append(f['floor_db'])
                row['doppler'] = dict(f, peak_doppler_hz=rd['original']['peak_doppler_hz'])
            else:
                missing_arrays += 1
        bursts.append(row)
    return dict(
        root=str(root), mode=tdm.get('mode'), status=tdm.get('status'), end_reason=tdm.get('end_reason'),
        rx_enabled_after=tdm.get('rx_enabled_after'), elapsed_s=tdm.get('elapsed_s'),
        receipt_counts=dict(degraded=tdm.get('degraded'), rd_maps=tdm.get('rd_maps'), jpeg_frames=tdm.get('jpeg_frames')),
        event_states={f'{r}/{s}': n for (r, s), n in sorted(states.items())},
        sense=len(sense), sense_complete=states[('SENSE', 'COMPLETE')], degraded=states[('SENSE', 'DEGRADED')],
        degraded_by_cause={c: sum(b['degraded_cause'] == c for b in bursts) for c in ('PL_TRACKING', 'HOST_SHORT')},
        faults=sum(n for (r, s), n in states.items() if s == 'FAULT'),
        intervals=dict(total=total, exact=exact, all_exact=total > 0 and exact == total, seq_breaks=seq_breaks,
                       deviation_histogram={str(k): v for k, v in sorted(deviations.items())}),
        bursts_with_off_slot_interval=sum(1 for b in bursts if b['exact_intervals'] != b['intervals']),
        doppler_floor=dict(maps=len(floors), arrays_not_retained=missing_arrays,
                           median_db=float(np.median(floors)) if floors else None,
                           min_db=float(min(floors)) if floors else None, max_db=float(max(floors)) if floors else None,
                           note='report only, not a gate'),
        bursts=bursts)


def gate(s, min_sense, max_pl_degraded):
    reasons = []
    if s['sense'] < min_sense:
        reasons.append(f"SENSE {s['sense']} < {min_sense}")
    if s['degraded_by_cause']['PL_TRACKING'] > max_pl_degraded:
        reasons.append(f"PL_TRACKING DEGRADED {s['degraded_by_cause']['PL_TRACKING']} > {max_pl_degraded}")
    if not s['intervals']['all_exact']:
        reasons.append(f"intra-burst intervals {s['intervals']['exact']}/{s['intervals']['total']} equal {SLOT}")
    if s['intervals']['seq_breaks']:
        reasons.append(f"seq breaks {s['intervals']['seq_breaks']}")
    if s['faults']:
        reasons.append(f"FAULT events {s['faults']}")
    if str(s['rx_enabled_after']).lower() != 'false':
        reasons.append('RX not disabled at the end')
    if s['receipt_counts']['degraded'] is not None and s['receipt_counts']['degraded'] != s['degraded']:
        reasons.append('TDM_RECEIPT degraded count differs from events')
    return reasons


def gate_off(s):
    reasons = []
    odd = {k for k in s['intervals']['deviation_histogram'] if int(k) not in (0, 32, -32)}
    if odd:
        reasons.append(f'interval deviations outside 0/+-32 ticks: {sorted(odd)}')
    if s['intervals']['seq_breaks']:
        reasons.append(f"seq breaks {s['intervals']['seq_breaks']}")
    if s['faults']:
        reasons.append(f"FAULT events {s['faults']}")
    if str(s['rx_enabled_after']).lower() != 'false':
        reasons.append('RX not disabled at the end')
    return reasons


TRACK_FIELDS = ('misses', 'losses', 'early', 'late')


def track_delta(pre_path, post_path):
    pre_r, post_r = load(pre_path), load(post_path)
    for r in (pre_r, post_r):
        if r.get('schema') != 'A2_TRACK_CSR_V1':
            raise ValueError('not an a2_track.py receipt')
    pre, post = pre_r['after'], post_r['after']
    counters = {}
    for name in TRACK_FIELDS:
        a, b = int(pre[name]), int(post[name])
        counters[name] = dict(pre=a, post=b, delta=(b - a) % 2**16, wrapped_or_reset=b < a)
    return dict(pre=dict(path=str(Path(pre_path).resolve()), action=pre_r['action'], verdict=pre_r['verdict'],
                         applied=pre['applied'], tracker_state=pre['tracker_state']),
                post=dict(path=str(Path(post_path).resolve()), action=post_r['action'], verdict=post_r['verdict'],
                          applied=post['applied'], tracker_state=post['tracker_state'],
                          cadence_fault=post['cadence_fault'], miss_streak=post['miss_streak']),
                counters=counters, counter_bits=16,
                note='report only, not a gate; delta modulo 2**16 between the after snapshots')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--session', nargs=2, action='append', metavar=('LABEL', 'ROOT'), required=True)
    p.add_argument('--gate', action='append', default=[], help='label to judge against the ON gates')
    p.add_argument('--gate-off', action='append', default=[], help='label to judge against the OFF (P3PDUA) checks')
    p.add_argument('--min-sense', type=int, default=300)
    p.add_argument('--max-pl-degraded', type=int, default=0, help='PL_TRACKING DEGRADED allowed in --gate sessions')
    p.add_argument('--track-pre', type=Path, help='a2_track.py receipt before the session (report only)')
    p.add_argument('--track-post', type=Path, help='a2_track.py receipt after the session (report only)')
    p.add_argument('--track-label', help='session the track receipts belong to (default: the only --gate label)')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if (a.track_pre is None) != (a.track_post is None):
        p.error('--track-pre and --track-post go together')
    track_label = a.track_label or (a.gate[0] if len(a.gate) == 1 else None)
    if a.track_pre and track_label is None:
        p.error('--track-label is needed unless exactly one --gate is given')
    labels = [label for label, _ in a.session]
    if len(set(labels)) != len(labels) or not set(a.gate) | set(a.gate_off) <= set(labels):
        p.error('labels must be unique and --gate must name a session')
    out = a.output.resolve()
    if out.exists():
        p.error('output exists')
    sessions = {label: session(Path(root)) for label, root in a.session}
    if a.track_pre:
        if track_label not in sessions:
            p.error('--track-label must name a session')
        sessions[track_label]['a2_track'] = track_delta(a.track_pre, a.track_post)
    verdicts = {}
    for label in a.gate:
        reasons = gate(sessions[label], a.min_sense, a.max_pl_degraded)
        verdicts[label] = dict(gate='A2_ON', verdict='FAIL' if reasons else 'PASS', reasons=reasons)
    for label in a.gate_off:
        reasons = gate_off(sessions[label])
        verdicts[label + ':off'] = dict(gate='A2_OFF_P3PDUA', verdict='FAIL' if reasons else 'PASS', reasons=reasons)
    floors = {label: s['doppler_floor']['median_db'] for label, s in sessions.items()}
    result = dict(schema='A2_SESSION_JUDGE_V1', gates=dict(min_sense=a.min_sense, max_pl_degraded=a.max_pl_degraded,
                  slot_ticks=SLOT), verdicts=verdicts, doppler_floor_median_db=floors, sessions=sessions)
    with out.open('x') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    for label, s in sessions.items():
        v = '/'.join(verdicts[k]['gate'] + ' ' + verdicts[k]['verdict'] for k in (label, label + ':off') if k in verdicts) or 'REPORT'
        print(f"{label}: {v} SENSE {s['sense']} (DEGRADED {s['degraded']}: PL_TRACKING "
              f"{s['degraded_by_cause']['PL_TRACKING']}, HOST_SHORT {s['degraded_by_cause']['HOST_SHORT']}), intervals "
              f"{s['intervals']['exact']}/{s['intervals']['total']} exact, Doppler floor {floors[label]} dB "
              f"({s['doppler_floor']['maps']} maps)", *verdicts.get(label, {}).get('reasons', []),
              *verdicts.get(label + ':off', {}).get('reasons', []), flush=True)
        if 'a2_track' in s:
            c = s['a2_track']['counters']
            print(f"{label}: track delta (report only) " + ', '.join(
                f"{n} {c[n]['delta']}" + (' wrapped_or_reset' if c[n]['wrapped_or_reset'] else '') for n in TRACK_FIELDS),
                f"| post {s['a2_track']['post']['tracker_state']} applied {s['a2_track']['post']['applied']}", flush=True)
    return 1 if any(v['verdict'] == 'FAIL' for v in verdicts.values()) else 0


if __name__ == '__main__':
    sys.exit(main())
