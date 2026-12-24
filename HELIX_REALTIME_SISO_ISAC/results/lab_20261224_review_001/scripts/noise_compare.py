"""Compare the excess-noise shapes written by noise_review.py (read-only, exploratory).

Shape vector = 12-band excess over the per-band floor (dB) of the extra-noise windows.
  * reference OTA shape = band-wise median of all OTA sessions' shapes;
  * per session and per "event" minute: Pearson r of its shape with the reference, and with its own channel shape;
  * conducted control: tdm3_phone_day_*_20261224_*boot4 (direct cable, see OPERATOR_TOPOLOGY_CORRECTION.md);
  * event minute = a 60 s bin with extra-noise windows >= 10 % (fixed here before looking at the table).
Usage: noise_compare.py NOISE_DIR OUT_JSON
"""
import json
import sys
from pathlib import Path

import numpy as np

EVENT_PCT = 10.0


def r(a, b):
    a, b = np.asarray(a, 'f8'), np.asarray(b, 'f8')
    return round(float(np.corrcoef(a, b)[0, 1]), 3)


def main(d, out):
    S = {p.parent.name: json.loads(p.read_text()) for p in sorted(Path(d).glob('*/SESSION.json'))}
    ota = {k: v for k, v in S.items() if '_ota_demo_' in k and v['all_extra']}
    ref = np.median([v['all_extra']['excess_over_floor_db'] for v in ota.values()], 0)
    res = dict(schema='HELIX_NOISE_COMPARE_V1', event_threshold_pct=EVENT_PCT,
               reference_ota_shape_db=[round(float(x), 2) for x in ref], sessions={}, events=[])
    for k, v in S.items():
        a = v['all_extra']
        row = dict(kind='OTA' if '_ota_demo_' in k else 'CONDUCTED', bursts=v['bursts'], windows=v['windows'],
                   missing=v['missing'], crc=f"{v['crc_fail']}/{v['crc_n']}", floor_db=v['floor_db'],
                   extra_pct=v['extra_pct'])
        if a:
            row.update(r_with_ota_ref=r(a['excess_over_floor_db'], ref),
                       r_with_own_channel=r(a['excess_over_floor_db'], a['channel_db_re_mean']),
                       shape_db=a['excess_over_floor_db'],
                       file_positions_with_extra=len(a['file_position_hist']),
                       all_extra_at_position_0=list(a['file_position_hist']) == ['0'])
        res['sessions'][k] = row
        for m in v['minutes']:
            if m['extra_pct'] is not None and m['extra_pct'] >= EVENT_PCT and m['shape']:
                res['events'].append(dict(session=k, t_s=m['t_s'], extra_pct=m['extra_pct'], missing=m['missing'],
                                          crc=f"{m['crc_fail']}/{m['crc_n']}", windows=m['windows'],
                                          r_with_ota_ref=r(m['shape']['excess_over_floor_db'], ref),
                                          shape_db=m['shape']['excess_over_floor_db']))
        lt = v['last_60s']
        if lt['shape']:
            row['last_60s'] = dict(t_s=lt['t_s'], extra_pct=lt['extra_pct'], missing=lt['missing'],
                                   r_with_ota_ref=r(lt['shape']['excess_over_floor_db'], ref),
                                   shape_db=lt['shape']['excess_over_floor_db'])
    Path(out).open('x').write(json.dumps(res, indent=1) + '\n')
    print('ref', res['reference_ota_shape_db'])
    for k, v in res['sessions'].items():
        print(f"{v['kind']:9s} {k[-44:]} extra4={v['extra_pct']['4']:5.2f}% miss={v['missing']:4d} crc={v['crc']:7s}"
              f" r_ref={v.get('r_with_ota_ref')} r_chan={v.get('r_with_own_channel')} pos0only={v.get('all_extra_at_position_0')}")
    for e in res['events']:
        print('EVENT', e['session'][-44:], e['t_s'], e['extra_pct'], 'miss', e['missing'], 'crc', e['crc'], 'r_ref', e['r_with_ota_ref'])


main(sys.argv[1], sys.argv[2])
