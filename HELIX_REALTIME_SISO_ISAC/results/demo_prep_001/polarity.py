"""Produce a separate, optional signed-window RD map from a finite P3 burst."""
import argparse
import sys
from pathlib import Path

import numpy as np

SUB = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SUB / 'src'), str(SUB.parent)]
from helix_isac.capture.p3.rd_loop import STEP, waveform
from helix_isac.sensing import p3p_replay as rd
from helix_isac.storage import atomic_json, checked, descriptor, load


def channel_estimate(k, h):
    """Pilot-pair deskew and 65-point Hann smoothing from the saved full-grid EVM analysis."""
    phase = np.angle(np.sum(h[1::2]*h[::2].conj()))
    delay = int(np.round(-2048*phase/(2*np.pi)))
    bins = np.arange(rd.NSC)
    ramp = np.exp(-2j*np.pi*bins*delay/2048)
    interp = np.interp(bins, k, h/ramp[k])
    hann = np.hanning(65)
    return np.convolve(np.pad(interp,32,mode='edge'), hann/hann.sum(), 'valid')*ramp


def symbol_quality(x, y, k):
    channel = channel_estimate(k, y[k, 2] / x[k, 2])
    if not np.all(np.isfinite(channel)) or np.any(abs(channel) == 0):
        return None, None
    z = y / channel[:, None]
    cov = np.sum(x.conj() * z, axis=0)
    norms = np.linalg.norm(x, axis=0) * np.linalg.norm(z, axis=0)
    coherence = np.divide(abs(cov), norms, out=np.zeros_like(norms), where=norms > 0)
    angles = abs(np.angle(cov, deg=True))
    near = coherence > .95
    mixed = np.any(near & (angles < 20)) and np.any(near & (angles > 160))
    evm = 100 * np.linalg.norm(z - x) / np.linalg.norm(x)
    return bool(mixed), float(evm)


def spectrum(profiles, n):
    power = abs(np.fft.fftshift(np.fft.fft(profiles * np.hamming(n)[:, None], axis=0), axes=0))
    d, r = np.unravel_index(power.argmax(), power.shape)
    peak = power[d, r]
    if not np.isfinite(peak) or peak <= 0:
        raise ValueError('no finite nonzero RD peak')
    freq = np.fft.fftshift(np.fft.fftfreq(n, STEP / rd.HZ))
    db = 20 * np.log10(np.maximum(np.roll(power, rd.NSC // 2 - r, axis=1) / peak, 1e-10))
    return db.astype('float32'), dict(peak_range_bin=int(r), peak_doppler_hz=float(freq[d]))


def compute(folder, n, enabled=False, *, conducted=False, leakage_bin=None, packed=None, measure_signs=False):
    # V3 also measures the two copies of each COMM TB; these never produce a map.
    comm = n == 2 and measure_signs and not enabled and packed is not None
    if (n not in (16, 64) and not comm) or leakage_bin is not None and not 0 <= leakage_bin < rd.NSC:
        raise ValueError('invalid aperture or leakage bin')
    if (enabled or measure_signs) and not conducted and leakage_bin is None:
        raise ValueError('OTA correction requires a calibrated stationary leakage bin')
    burst_path = packed.source if comm else folder / 'BURST.json'
    burst = load(burst_path if burst_path.is_file() else folder / 'P3_SESSION_RECEIPT.json')
    if comm and burst['role'] != 'COMM':
        raise ValueError('two-window sign measurement requires COMM')
    if 'replay_copies' in burst and int(burst['replay_copies']) != n:
        raise ValueError('aperture differs from session replay')
    count = int(burst['drain_received'])
    if burst['status'] not in ('COMPLETE', 'PARTIAL') or count != int(burst['drain_sent']) or not 1 <= count <= n:
        raise ValueError('invalid burst receipt')
    rows = packed.rows if packed is not None else [load(folder / f'Grid_{i}.json') for i in range(count)]
    if len(rows) != count or (packed is not None and packed.folder != folder):
        raise ValueError('source differs from verified IQ container')
    tx = checked(dict(rows[0]['tx_waveform'], size_bytes=97440), size=97440)
    k, equalizer, tx_sha, reader = waveform(tx)
    x = rd.grid(tx, 16384)
    slots, windows = [], []
    irregular = False
    sparse = np.zeros((n, rd.NSC), complex)
    first_tick = int(rows[0]['stamp']['tick'])
    for i, row in enumerate(rows):
        stamp = row['stamp']
        tick, seq = int(stamp['tick']), int(stamp['seq'])
        slot, rem = divmod((tick - first_tick) % 2**64, STEP)
        if (row['tx_waveform']['sha256'] != tx_sha or int(row['ordinal']) != i or int(stamp['lost'])
                or i and seq != (windows[-1]['seq'] + 1) % 2**32):
            raise ValueError(f'grid or stamp identity mismatch at ordinal {i}')
        if packed is None:
            raw = checked(dict(row['raw'], size_bytes=int(row['raw']['size_bytes'])), root=folder, size=97440)
            samples = reader.complex_samples(raw, 97440)
        else:
            # Same I0,I1,Q0,Q1 order and float32 conversion as the pinned int16_quad reader.
            groups = np.frombuffer(packed.window(i), dtype='<i2').reshape(-1, 4)
            samples = (groups[:, :2].reshape(-1).astype(np.float32)
                       + 1j * groups[:, 2:].reshape(-1).astype(np.float32))
        y = samples.reshape((rd.NSC, 14), order='F') / 1024
        if rem or slot >= n or (slots and slot <= slots[-1]):
            irregular = True
        else:
            sparse[slot, k] = y[k, 2] * equalizer
            slots.append(slot)
        mixed, evm = symbol_quality(x, y, k)
        windows.append(dict(ordinal=i, slot=None if irregular else slot, seq=seq, tick=tick, w0=i == 0,
                            within_flip=mixed, evm_pct=evm, raw_sha256=row['raw']['sha256']))
    profiles = np.fft.ifft(sparse, axis=1)
    meta = dict(windows=windows, correction_enabled=enabled, slots_relative_to_first=slots,
                missing_slots=sorted(set(range(n)) - set(slots)), status=burst['status'],
                tx_sha256=tx_sha, aperture=n, step_ticks=STEP, tick_hz=rd.HZ)
    if irregular:
        return None, None, dict(meta, slots_relative_to_first=None, missing_slots=None,
                                quality='IRREGULAR_TICKS_NO_DOPPLER')
    if len(slots) < 2:
        return None, None, dict(meta, quality='INSUFFICIENT_SLOW_TIME')
    original = None
    if not comm:
        original, meta['original'] = spectrum(profiles, n)
    if not (enabled or measure_signs):
        return original, None, dict(meta, quality='ORIGINAL')
    if windows[1]['within_flip'] is not False or (measure_signs and slots[1] != 1):
        return original, None, dict(meta, quality='UNUSABLE_W1_REFERENCE')
    w1 = profiles[slots[1]]
    tap = int(np.argmax(abs(w1))) if leakage_bin is None else leakage_bin
    reference = w1[tap]
    if not abs(reference) > 0:
        return original, None, dict(meta, quality='NO_REFERENCE')
    meta.update(reference_bin=tap, reference_seq=windows[1]['seq'],
                reference_type='CONDUCTED_DIRECT_PATH' if conducted else 'CALIBRATED_STATIC_LEAKAGE')
    signs = np.zeros(n, dtype=int)
    for row, slot in zip(windows, slots):
        ratio = profiles[slot, tap] / reference
        angle = float(np.angle(ratio, deg=True))
        sign = 0
        if row['within_flip'] is False and .5 <= abs(ratio) <= 2:
            if abs(angle) <= 20:
                sign = 1
            elif abs(angle) >= 160:
                sign = -1
        signs[slot] = sign
        row.update(tap_phase_vs_w1_deg=angle, tap_relative_amplitude=float(abs(ratio)), sign=sign)
    meta.update(mask=(signs != 0).tolist(), signed_mask=signs.tolist())
    if not enabled:
        return original, None, dict(meta, quality='SIGNS_ONLY' if comm else 'ORIGINAL')
    if np.count_nonzero(signs) < 2:
        return original, None, dict(meta, quality='INSUFFICIENT_STABLE_WINDOWS')
    corrected, meta['corrected'] = spectrum(profiles * signs[:, None], n)
    return original, corrected, dict(meta, quality='MAP')


def publish(folder, out, n, enabled, conducted, leakage_bin):
    original, corrected, meta = compute(folder, n, enabled, conducted=conducted, leakage_bin=leakage_bin)
    out.mkdir(parents=True, exist_ok=False)
    source = folder / 'BURST.json'
    meta['burst_receipt'] = descriptor(source if source.is_file() else folder / 'P3_SESSION_RECEIPT.json')
    for name, arr in [('original', original), ('corrected', corrected)]:
        if arr is not None:
            path = out / f'{name}_dB.npy'
            np.save(path, arr, allow_pickle=False)
            meta[name]['array'] = descriptor(path)
    atomic_json(out / 'POLARITY.json', meta)
    return meta


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('burst', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--windows', type=int, choices=[16, 64], default=16)
    p.add_argument('--correct', action='store_true')
    p.add_argument('--conducted', action='store_true')
    p.add_argument('--static-leakage-bin', type=int)
    a = p.parse_args()
    publish(a.burst, a.out, a.windows, a.correct, a.conducted, a.static_leakage_bin)
