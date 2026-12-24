"""Pick re-decode windows for every live w1 CRC failure of the 12/24 OTA joint sessions (read-only on the sessions).

Rule (fixed before any re-decode):
  * only JOINT events whose live decode (receive ordinal 1 = file position 1 of raw/iq.bin) failed CRC;
  * candidates = every other window already received in the same burst (file positions != 1);
  * score = DM-RS SNR estimate from the received grid only: h = y / d on the 580 public DM-RS REs (symbol 2,
    DMRS_PUBLIC.json from nrPDSCHDMRS); the REs come in adjacent subcarrier pairs (k, k+1) that see the same channel,
    so noise = mean |h_k - h_k+1|^2 / 2 and signal = mean |h|^2 - noise; SNR = signal / noise;
  * up to 3 candidates in descending SNR order. No data RE, no transmitted data grid, no expected TB or JPEG is read.
Writes the candidate grids (97,440 B each) to GRID_DIR and the manifest to OUT_JSON (mode 'x').
Usage: select_windows.py DMRS_PUBLIC.json GRID_DIR OUT_JSON SESSION_ROOT ...
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

N, G, MAX_TRIES = 1740, 97440, 3
load = lambda p: json.loads(Path(p).read_text())


def dmrs_snr(raw, sc, sy, ref):
    a = np.frombuffer(raw[:len(raw) // G * G], '<i2').reshape(-1, 4).astype('f8') / 1024
    y = (a[:, :2] + 1j * a[:, 2:]).reshape(-1, 14, N)          # same unpacking as noise_review.py / crc_time_check.py
    h = y[:, sy, sc] / ref                                     # (windows, 580)
    d = h[:, 0::2] - h[:, 1::2]                                # pairs (k, k+1)
    noise = (abs(d) ** 2).mean(1) / 2
    signal = np.maximum((abs(h) ** 2).mean(1) - noise, 1e-12)
    return 10 * np.log10(signal / np.maximum(noise, 1e-15)), len(y)


def main(dmrs, grid_dir, out, roots):
    p = load(dmrs)
    sc, sy = np.array(p['subcarrier0']), np.array(p['symbol0'])
    ref = np.array(p['re']) + 1j * np.array(p['im'])
    assert np.all(sc[0::2] + 1 == sc[1::2]) and np.all(sy == 2)
    grid_dir = Path(grid_dir)
    grid_dir.mkdir(parents=True, exist_ok=False)
    items = []
    for root in roots:
        root = Path(root).resolve()
        for ev in sorted((root / 'events').glob('*.json')):
            e = load(ev)
            if e.get('role') != 'JOINT' or e.get('crc') is not False:
                continue
            burst_dir = Path(e['receipt']['path']).parent
            raw = (burst_dir / 'raw/iq.bin').read_bytes()
            began = time.perf_counter_ns()
            snr, count = dmrs_snr(raw, sc, sy, ref)
            order = [int(k) for k in np.argsort(-snr, kind='stable') if k != 1][:MAX_TRIES]
            select_ms = (time.perf_counter_ns() - began) / 1e6
            burst = int(load(burst_dir / 'BURST.json')['burst'])
            row = dict(session=root.name, event=e['name'], burst=burst, windows=count, select_ms=round(select_ms, 3),
                       w1_dmrs_snr_db=round(float(snr[1]), 2) if count > 1 else None,
                       median_dmrs_snr_db=round(float(np.median(snr)), 2), attempts=[])
            for tag, k in [('w1', 1)] + [(f'r{i + 1}', k) for i, k in enumerate(order)]:
                if k >= count:
                    continue
                blob = raw[k * G:(k + 1) * G]
                path = grid_dir / f'{root.name[-19:]}_b{burst:04d}_p{k:02d}.bin'
                path.write_bytes(blob)
                row['attempts'].append(dict(tag=tag, position=k, dmrs_snr_db=round(float(snr[k]), 2), path=str(path),
                                            sha256=hashlib.sha256(blob).hexdigest()))
            items.append(row)
            print(root.name[-30:], e['name'], count, 'w1', row['w1_dmrs_snr_db'], 'pick',
                  [(a['position'], a['dmrs_snr_db']) for a in row['attempts'][1:]], f'{select_ms:.1f} ms', flush=True)
    Path(out).open('x').write(json.dumps(dict(schema='HELIX_JOINT_REDECODE_SELECTION_V1', dmrs=str(Path(dmrs).resolve()),
                                              max_tries=MAX_TRIES, rule=__doc__, items=items), indent=1) + '\n')
    print('failures', len(items))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
