"""Offline only. A2 boot2: classify every DEGRADED event and check the OTA-demo CRC hold path from receipts.

Classes (first match): CRC (COMM crc False), MISSING_IQ (census missing_iq > 0), EMPTY_BURST,
UNOPENED_WINDOW (stamp_count < requested with missing_iq 0: the RX window was not opened), OTHER.
CRC hold expectations (demo_prep_003/capture.py event(): failed TB stays crc False, no TB hash,
latest_frame stays on the last passing JPEG, session continues until crc limit consecutive):
  no JPEG for the failed frame_id, event frame = previous published frame, dashboard loads skip it,
  next SENSE and COMM are published, consecutive returns to 0, run ends on SECONDS_LIMIT.
Also compares the unopened-window count with the A2 TRACK miss counter delta (set -> post).
Prints JSON. Reads only.
"""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1]
ROOT = R/'tdm3_ota_demo_p3_lab_20261215_P3PDUA_A2_boot2_1797343449987533520'
LAB = R/'p3_lab_20261215_P3PDUA_A2_boot2'


def load(p):
    return json.loads(Path(p).read_text())


def main():
    pubs = load(ROOT/'PUBLICATIONS.json')['events']
    ev = {p['number']: load(ROOT/'events'/f"{p['number']:04d}.json") for p in pubs}
    rows = []
    for n, e in ev.items():
        if e['state'] != 'DEGRADED':
            continue
        w = load(e['window_census']['path'])
        b = load(Path(e['window_census']['path']).parent/'BURST.json')
        req, st, miss = int(w['requested']), int(w['stamp_count']), int(w['missing_iq'])
        if e.get('crc') is False:
            kind = 'CRC'
        elif miss:
            kind = 'MISSING_IQ'
        elif w.get('empty_burst') in (True, 'true'):
            kind = 'EMPTY_BURST'
        elif st < req:
            kind = 'UNOPENED_WINDOW'
        else:
            kind = 'OTHER'
        rows.append(dict(event=n, name=e['name'], role=e['role'], kind=kind, delivery=e.get('delivery'),
                         requested=req, stamps=st, raw=int(w['raw_count']), missing_iq=miss,
                         burst_status=b['status'], rd_map=(ROOT/'maps'/e['name']/'original_dB.npy').is_file()))
    rec = load(ROOT/'TDM_RECEIPT.json')
    crc = rec['ota_demo']['crc']
    checks = {}
    for f in crc['failed']:
        n = f['event']
        e = ev[n]
        prev = max(k for k in ev if k < n and ev[k].get('delivery') == 'FRAME_COMPLETE')
        nxt = sorted(k for k in ev if k > n)[:2]
        frames = sorted(int(p.stem) for p in (ROOT/'frames').glob('*.jpg'))
        loads = sorted(int(p.stem) for p in (ROOT/'display_loads').glob('*.json'))
        prev_fid = ev[prev]['frame_id']
        after = [x for x in loads if x > prev_fid][0]
        t_prev = load(ROOT/'display_loads'/f'{prev_fid:08d}.json')['onload_host_ns']
        t_after = load(ROOT/'display_loads'/f'{after:08d}.json')['onload_host_ns']
        pub = {p['number']: p['published_ns'] for p in pubs}
        checks[str(n)] = dict(
            burst=f['burst'], frame_id=e['frame_id'],
            event_crc_false=e['crc'] is False, rx_tb_sha_none=e['rx_tb_sha'] is None, delivery=e['delivery'],
            jpeg_written_for_failed_frame=e['frame_id'] in frames,
            dashboard_loaded_failed_frame=e['frame_id'] in loads,
            event_frame_is_previous_published=Path(e['frame']['path']).name == Path(ev[prev]['frame']['path']).name,
            previous_published_frame_id=prev_fid,
            dashboard_next_load_frame_id=after,
            screen_held_s=round((t_after - t_prev)/1e9, 3),
            failure_published_inside_hold=t_prev < pub[n] < t_after,
            next_events=[dict(event=k, role=ev[k]['role'], state=ev[k]['state'], delivery=ev[k].get('delivery'),
                              consecutive=ev[k].get('crc_policy', {}).get('consecutive')) for k in nxt],
            run_end=rec['end_reason'], consecutive_at_end=crc['consecutive'], max_consecutive=crc['max_consecutive'],
            limit=crc['limit'])
    track = {k: load(LAB/f'A2_TRACK_{k}.json')['after'] for k in ('ON_set', 'ON_post')}
    delta = {k: (track['ON_post'][k] - track['ON_set'][k]) % 65536 for k in ('misses', 'losses', 'early', 'late')}
    unopened = sum(r['requested'] - r['stamps'] for r in rows if r['kind'] == 'UNOPENED_WINDOW')
    print(json.dumps(dict(
        run=ROOT.name, degraded=len(rows), receipt_degraded=rec['degraded'],
        by_kind={k: sum(r['kind'] == k for r in rows) for k in ('CRC', 'MISSING_IQ', 'EMPTY_BURST', 'UNOPENED_WINDOW', 'OTHER')},
        events=rows, unopened_windows=unopened, track_delta=delta,
        unopened_equals_track_misses=unopened == delta['misses'],
        crc_hold=checks), indent=1))


if __name__ == '__main__':
    main()
