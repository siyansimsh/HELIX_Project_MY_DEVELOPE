"""OTA dashboard products: per-burst Range-Doppler and the direct-tap Doppler waterfall.

Display modes, all per SENSE burst and in the frame of ota-fan-rd2 (each burst's own direct-path
tap t_b = argmax of its slot-mean |profile|^2, levels in dBc re that tap's static power S_b):
  raw      no clutter removal: |FFT_slot(profile)/N|^2, the static path stays at 0 Hz
  mti      ota-fan-rd2 'original': each range bin minus its cross-slot mean (rectangular, 1/N)
  mti_amp  ota-fan-rd2 'amp_mean': each slot divided by |c_k| (per-slot common amplitude on
           t_b-1..t_b+1, phase_ref tap3), then the same MTI; the OTA default
mti and mti_amp call ota-fan-rd2's cell_power / tap_mask themselves (the script is loaded as a
module, as ota-fan-rd2 loads ota-fan-rd), so the processing is the same code. The channel of each
window is ota-fan-rd's: matched filter on frame101's known grid, then IFFT over subcarriers.

Acceptance is ota-fan-rd's: a burst is drawn only if COMPLETE with all N windows, no missing IQ,
N stamps with uniform seq (+1) and ticks (+123776), and per-window stamp/waveform identity.
Anything else (an OTA demo empty burst included) is reported with its reason and left as a gap.

Colour scale: the floor is the median, over every non-zero Doppler cell of every range bin, of the
burst's MTI map in the selected family (mti for raw and mti, mti_amp for mti_amp), in dBc. Maps are
returned relative to that floor (dB above floor). Zoom keeps t_b +-8 range bins and |f| <= 300 Hz.
"""
from collections import OrderedDict
from importlib.machinery import SourceFileLoader
import importlib.util
from pathlib import Path
import threading
import time

import numpy as np

SUB = Path(__file__).resolve().parents[2]
_loader = SourceFileLoader('ota_fan_rd2_live', str(SUB/'scripts/ota-fan-rd2'))
_spec = importlib.util.spec_from_loader('ota_fan_rd2_live', _loader)
RD2 = importlib.util.module_from_spec(_spec)
_loader.exec_module(RD2)
base = RD2.base
STEP, HZ, NSC = RD2.STEP, RD2.HZ, RD2.NSC
RANGE_M = float(RD2.C/(2*NSC*RD2.SCS))
MODES = dict(raw='original', mti='original', mti_amp='amp_mean')   # mode -> ota-fan-rd2 method (floor family)
DEFAULT_MODE = 'mti_amp'
ZOOM_BINS, ZOOM_HZ = 8, 300.0
FULL_BINS = (-8, 56)          # unzoomed range window relative to t_b
WATERFALL = 60
COLOR_DB = (12.0, 42.0)       # dB above the MTI floor: bottom (background) and top of the colour scale
FULL_KEEP = 2                 # bursts that keep their full maps; older ones keep only waterfall rows


def load(path):
    return base.load(path)


class Matched:
    """frame101 matched filter, as ota-fan-rd builds it from the session's waveform pin."""
    def __init__(self, waveform):
        if waveform['sha256'] != base.TX_101:
            raise ValueError('expected frame101')
        x = base.grid(base.checked(waveform, size=base.SIZE), 16384)
        weight = np.sum(abs(x)**2, axis=1)
        if np.any(weight == 0):
            raise ValueError('unilluminated subcarrier')
        self.matched = x.conj()/weight[:, None]


def burst_channel(folder, N, run_id, matched):
    """(h N x NSC, None) for an accepted burst, else (None, reason). ota-fan-rd's per-burst checks."""
    b = load(folder/'BURST.json')
    if b['role'] != 'SENSE' or b['run_id'] != run_id:
        raise ValueError(f'{folder}: burst identity')
    windows = load(folder/'WINDOWS.json')
    if windows.get('empty_burst') in (True, 'true'):
        return None, 'EMPTY_BURST'
    if not (folder/'raw/iq.bin').is_file():
        return None, 'IQ_NOT_RETAINED'
    pack = base.Packed(folder)
    stamps = windows['stamps'] or []
    if (windows['burst'] != b['burst'] or windows['role'] != 'SENSE' or windows['run_id'] != run_id or
            int(windows['requested']) != N or int(windows['raw_count']) != len(pack.rows) or
            len(stamps) != int(windows['stamp_count'])):
        raise ValueError(f'{folder}: census identity/count')
    if b['status'] != 'COMPLETE' or len(pack.rows) != N or int(windows['missing_iq']) or len(stamps) != N:
        return None, f'INCOMPLETE_APERTURE iq={len(pack.rows)} stamps={len(stamps)}'
    if any((int(t['seq'])-int(s['seq'])) % 2**32 != 1 or (int(t['tick'])-int(s['tick'])) % 2**64 != STEP
           for s, t in zip(stamps, stamps[1:])):
        return None, 'IRREGULAR_SEQ_TICKS'
    h = []
    for i, (row, stamp) in enumerate(zip(pack.rows, stamps)):
        obs = row['stamp']
        if (int(obs['lost']) or int(obs['tick_hz']) != HZ or any(int(obs[k]) != int(stamp[k]) for k in ('seq', 'tick')) or
                row['tx_waveform']['sha256'] != base.TX_101 or row['capture']['complete'] not in (True, 'true')):
            raise ValueError(f'{folder}: window identity {i}')
        quad = np.frombuffer(pack.window(i), dtype='<i2').reshape(-1, 4)
        samples = quad[:, :2].ravel() + 1j*quad[:, 2:].ravel()
        y = samples.reshape(NSC, 14, order='F')/1024
        h.append(np.sum(matched*y, axis=1))
    return np.array(h), None


def doppler_power(prof, mode, mask):
    """Doppler x range power (fftshifted) for one burst's slot x range profiles."""
    if mode == 'raw':
        N = prof.shape[0]
        return abs(np.fft.fftshift(np.fft.fft(prof/N, axis=0), axes=0))**2
    return RD2.cell_power(prof[None], MODES[mode], mask)[0]


def burst_product(h):
    """Everything the dashboard draws for one burst, all three modes. Returns (product, timings_ms)."""
    t0 = time.perf_counter()
    prof = np.fft.ifft(h, axis=1)                    # slot x range (ota-fan-rd2 load_run)
    m = prof.mean(axis=0)
    tap = int(np.argmax(abs(m)**2))
    S = float(abs(m[tap])**2)
    mask = RD2.tap_mask([tap], 'tap3')
    N = prof.shape[0]
    ax = RD2.Axes(N)
    t1 = time.perf_counter()
    rel, floors = {}, {}
    for mode in MODES:
        rel[mode] = doppler_power(prof, mode, mask)/S
    for mode, family in MODES.items():
        mti = rel['mti' if family == 'original' else 'mti_amp']
        floors[mode] = float(10*np.log10(np.median(mti[ax.nonzero])))
    t2 = time.perf_counter()
    rows = {mode: rel[mode][:, tap].copy() for mode in MODES}
    t3 = time.perf_counter()
    return (dict(tap=tap, static_db=float(10*np.log10(S)), rel=rel, floors=floors, rows=rows, freq=ax.freq, N=N),
            dict(profile_ms=(t1-t0)*1e3, rd_ms=(t2-t1)*1e3, waterfall_row_ms=(t3-t2)*1e3))


def window(product, mode, zoom):
    """Displayed slice: Doppler rows (ascending Hz) x range columns, dB above the floor."""
    tap, freq = product['tap'], product['freq']
    lo, hi = (-ZOOM_BINS, ZOOM_BINS) if zoom else FULL_BINS
    cols = [(tap+o) % NSC for o in range(lo, hi+1)]
    keep = abs(freq) <= ZOOM_HZ if zoom else np.ones(len(freq), bool)
    db = 10*np.log10(np.maximum(product['rel'][mode][np.ix_(keep, cols)], 1e-30)) - product['floors'][mode]
    return dict(range_offsets=[lo, hi], hz=freq[keep].tolist(), db=np.round(db, 1).tolist())


class Live:
    """Per-session cache. Bursts are computed once (all modes) and kept for the waterfall."""
    def __init__(self, root):
        self.root = root
        cfg = load(root/'TDM_CONFIG.json')
        self.run_id, self.N = cfg['run_id'], int(cfg['limits']['sensing_copies'])
        self.matched = Matched(cfg['waveform']).matched
        self.cache = OrderedDict()
        self.lock = threading.Lock()
        self.timings = []
        self.sense = {}               # event number -> SENSE event or None (events never change once written)

    def sense_events(self, upto):
        for n in range(1, upto+1):
            if n not in self.sense:
                e = load(self.root/'events'/f'{n:04d}.json')
                self.sense[n] = e if e['role'] == 'SENSE' and e.get('receipt') else None
        return [self.sense[n] for n in range(1, upto+1) if self.sense[n]]

    def burst(self, event):
        folder = Path(event['receipt']['path']).parent
        key = folder.name
        with self.lock:
            if key in self.cache:
                self.cache.move_to_end(key)
                return self.cache[key]
        began = time.perf_counter()
        h, reason = burst_channel(folder, self.N, self.run_id, self.matched)
        channel_ms = (time.perf_counter()-began)*1e3
        if h is None:
            entry = dict(burst=int(folder.name[6:]), event=event['number'], reason=reason, delivery=event.get('delivery'))
        else:
            product, t = burst_product(h)
            t.update(channel_ms=channel_ms, windows=self.N)
            entry = dict(burst=int(folder.name[6:]), event=event['number'], reason=None, product=product, timing=t)
            self.timings.append(t)
        with self.lock:
            self.cache[key] = entry
            while len(self.cache) > WATERFALL+8:
                self.cache.popitem(last=False)
            for old in list(self.cache.values())[:-FULL_KEEP]:
                if old.get('product'):old['product'].pop('rel', None)
        return entry

    def view(self, upto, mode=DEFAULT_MODE, zoom=True):
        if mode not in MODES:
            raise ValueError('mode')
        events = self.sense_events(upto)[-WATERFALL:]
        entries = [self.burst(e) for e in events]
        latest = next((e for e in reversed(entries) if e['reason'] is None), None)
        if latest and 'rel' not in latest['product']:      # a pinned older burst: recompute its maps
            with self.lock:
                self.cache.pop(Path(load(self.root/'events'/f"{latest['event']:04d}.json")['receipt']['path']).parent.name)
            latest = self.burst(load(self.root/'events'/f"{latest['event']:04d}.json"))
        out = dict(mode=mode, zoom=bool(zoom), windows=self.N, color_db=list(COLOR_DB), doppler_bin_hz=float(HZ/STEP/self.N),
                   range_bin_m=RANGE_M, upto_event=upto, rd=None,
                   latest_sense=(dict(burst=entries[-1]['burst'], event=entries[-1]['event'], reason=entries[-1]['reason'])
                                 if entries else None))
        if latest:
            p = latest['product']
            out['rd'] = dict(burst=latest['burst'], event=latest['event'], tap=p['tap'], tap_m=p['tap']*RANGE_M,
                             static_db=p['static_db'], floor_dbc=p['floors'][mode], timing=latest['timing'],
                             **window(p, mode, zoom))
        rows = []
        for e in reversed(entries):                   # newest first
            if e['reason'] is not None:
                rows.append(dict(burst=e['burst'], event=e['event'], gap=e['reason']))
                continue
            p = e['product']
            keep = abs(p['freq']) <= ZOOM_HZ if zoom else np.ones(len(p['freq']), bool)
            db = 10*np.log10(np.maximum(p['rows'][mode][keep], 1e-30)) - p['floors'][mode]
            rows.append(dict(burst=e['burst'], event=e['event'], tap=p['tap'], db=np.round(db, 1).tolist()))
        freq = RD2.Axes(self.N).freq
        out['waterfall'] = dict(hz=freq[abs(freq) <= ZOOM_HZ].tolist() if zoom else freq.tolist(), rows=rows,
                                limit=WATERFALL)
        return out
