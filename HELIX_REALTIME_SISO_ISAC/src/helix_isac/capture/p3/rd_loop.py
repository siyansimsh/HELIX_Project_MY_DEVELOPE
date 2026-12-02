"""One finite capture and one peak-referenced RD map per iteration of a P3PD session."""
from pathlib import Path
import os
import sys
import time

import numpy as np

from ...sensing import p3p_replay as rd
from ...storage import atomic_json, checked, load, sha256

COPIES, STEP = 16, 123776


def waveform(path):
    k, reference = rd.pilots()
    x = rd.transmit_pilots(path, k, reference)
    return k, np.hanning(rd.NSC)[k] / x, sha256(path), rd.CanonicalReaders()


def product(folder, burst, reference):
    k, equalizer, tx_sha, reader = reference
    count = int(burst['drain_received'])
    rows = [load(folder/f'Grid_{i}.json') for i in range(count)]
    if not 1 <= count <= COPIES or count != int(burst['drain_sent']):
        raise ValueError('invalid burst count')
    ticks = [int(r['stamp']['tick']) for r in rows]
    seq = [int(r['stamp']['seq']) for r in rows]
    sparse = np.zeros((COPIES, rd.NSC), complex)
    slots = []
    for i, row in enumerate(rows):
        if (int(row['ordinal']) != i or int(row['stamp']['lost']) or row['tx_waveform']['sha256'] != tx_sha
                or (i and seq[i] != (seq[i-1]+1) % 2**32)):
            raise ValueError('grid, timestamp or TX reference identity mismatch')
        slot, remainder = divmod(ticks[i]-ticks[0], STEP)
        raw = dict(row['raw'], size_bytes=int(row['raw']['size_bytes']))
        iq = reader.complex_samples(checked(raw, root=folder, size=97440), 97440)
        y = iq.reshape((rd.NSC,14),order='F') / 1024
        if remainder or not 0 <= slot < COPIES or (slots and slot <= slots[-1]):
            raise ValueError('RF ticks do not fit one finite N=16 aperture')
        slots.append(slot)
        sparse[slot,k] = y[k,2]*equalizer
    meta = dict(status=burst['status'], burst=int(burst['burst']), count=count, seq=seq, ticks=ticks,
                slots_relative_to_first=slots, slot_ticks=STEP, tick_hz=rd.HZ, tx_sha256=tx_sha,
                pairing='ORDERED_CANDIDATE_NO_INBAND_SEQ', range_bin_m=rd.C/(2*rd.NSC*rd.SCS),
                slow_window='Hamming; missing slots zero-filled; first received window is slot zero')
    if count < 2:
        return None, dict(meta, quality='INSUFFICIENT_SLOW_TIME')
    profiles = np.fft.ifft(sparse, axis=1)
    power = abs(np.fft.fftshift(np.fft.fft(profiles*np.hamming(COPIES)[:,None], axis=0),axes=0))
    d, r = map(int, np.unravel_index(power.argmax(), power.shape))
    peak = float(power[d,r])
    if not np.isfinite(peak) or peak <= 0:
        return None, dict(meta, quality='NO_FINITE_NONZERO_PEAK')
    freq = np.fft.fftshift(np.fft.fftfreq(COPIES, STEP/rd.HZ))
    levels = 20*np.log10(np.maximum(np.roll(power,rd.NSC//2-r,axis=1)/peak, 1e-10))
    return levels, dict(meta, quality='MAP', peak_range_bin=r, peak_doppler_hz=float(freq[d]),
                        relative_peak_m=0., frequency_bins_hz=freq.tolist())


class LiveRD:
    def __init__(self, config, *, headless=False):
        import matplotlib
        if headless:
            matplotlib.use('Agg')
        elif os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY'):
            # The lab venv shares /usr/bin/python3; its GTK bindings ship with Ubuntu.
            from importlib.util import find_spec
            distro = Path('/usr/lib/python3/dist-packages')
            if find_spec('gi') is None and (distro/'gi').is_dir() and sys.base_prefix == '/usr':
                sys.path.append(str(distro))
        import matplotlib.pyplot as plt
        self.plt = plt
        cfg = load(config)
        self.run = config.parent
        self.limit = cfg['rd_bursts']
        self.label = 'SYNTHETIC | LOCALHOST SHIM' if cfg['mode']=='OFFLINE_SHIM' else 'CONDUCTED_STATIC | REPLAY'
        self.ref = waveform(checked(cfg['input']['waveforms'][0],size=97440))
        self.headless = headless
        if not headless and matplotlib.get_backend().lower() in ('agg','pdf','ps','svg','cairo','template'):
            raise RuntimeError('interactive Matplotlib display required for live RD')
        self.fig, self.ax = plt.subplots(figsize=(8.4,4.4))
        self.fig.subplots_adjust(top=.82,bottom=.14)
        dr = rd.C/(2*rd.NSC*rd.SCS)
        df = rd.HZ/(STEP*COPIES)
        # Show the neighbourhood of the global peak. Both search and FFT use all 1740 bins.
        self.width = 36
        self.image = self.ax.imshow(np.full((16,2*self.width+1),-60.), origin='lower',aspect='auto',
                extent=[-(self.width+.5)*dr,(self.width+.5)*dr,-8.5*df,7.5*df],vmin=-60,vmax=0)
        self.ax.set(xlabel='Range relative to this burst peak (m)', ylabel='Doppler (Hz)',title='Waiting for first burst')
        self.fig.colorbar(self.image,ax=self.ax,label='dB relative to peak')
        self.fig.canvas.mpl_connect('close_event',lambda _: self.stop())
        self.finished = False
        if not headless:
            plt.show(block=False)
            self.fig.canvas.draw()
        self.products = []
        # GTK flush_events drains *all* pending events; a continuously redrawing
        # desktop can keep that call alive past the burst/session deadline.
        self.gtk_context = None
        if matplotlib.get_backend().lower().startswith('gtk'):
            from gi.repository import GLib
            self.gtk_context = GLib.MainContext.default()

    def events(self):
        if self.gtk_context is None:
            self.fig.canvas.flush_events()
            return
        deadline = time.monotonic()+.006
        while time.monotonic()<deadline and self.gtk_context.pending():
            self.gtk_context.iteration(False)

    def stop(self):
        if not self.finished:
            (self.run/'STOP_REQUEST.json').touch(exist_ok=True)

    def update(self, folder, burst):
        t = time.monotonic_ns()
        levels, meta = product(folder, burst, self.ref)
        if levels is not None:
            with (folder/'RD_dB.npy').open('xb') as handle:
                np.save(handle,levels.astype('float32'),allow_pickle=False)
            meta.update(array='RD_dB.npy', zero_range_column=rd.NSC//2)
        t1 = time.monotonic_ns()
        center = rd.NSC//2
        view = levels[:,center-self.width:center+self.width+1] if levels is not None else np.full((16,self.width*2+1),-60.)
        self.image.set_data(view)
        peak = f"bin {meta['peak_range_bin']}, {meta['peak_doppler_hz']:+.1f} Hz" if levels is not None else meta['quality']
        self.ax.set_title(f"{self.label}   |   burst {meta['burst']}/{self.limit}   {meta['status']} {meta['count']}/16\nPeak  {peak}")
        self.fig.canvas.draw()
        self.events()
        end = time.monotonic_ns()
        result = dict(meta, scope=self.label, compute_verify_store_ms=(t1-t)/1e6, render_ms=(end-t1)/1e6,
                      displayed_ns=end, capture_start_ns=int(burst['start_ns']), capture_end_ns=int(burst['capture_end_ns']))
        # Publication releases the native loop for the next finite upload.
        atomic_json(folder/'RD.json', result)
        self.products.append(result)

    def follow(self, proc):
        i = 1
        error = None
        try:
            while True:
                folder = self.run/'p3_run'/f'Burst_{i}'
                if (folder/'BURST.json').is_file():
                    self.update(folder,load(folder/'BURST.json'))
                    i += 1
                    continue
                if proc.poll() is not None:
                    break
                if not self.headless:
                    self.events()
                time.sleep(.002)
        except KeyboardInterrupt:
            self.stop()
        except Exception as exc:
            error = f'{type(exc).__name__}: {exc}'
            atomic_json(self.run/'RD_ERROR.json', dict(burst=i,error=error))
            self.stop()
            raise
        finally:
            proc.wait()
            self.finished = True
            self.plt.close(self.fig)
            displayed = [r['displayed_ns'] for r in self.products]
            interval = (displayed[-1]-displayed[0])/1e9 if len(displayed)>1 else 0
            atomic_json(self.run/'RD_SESSION.json',dict(scope=self.label, displayed=len(displayed), error=error,
                    valid_maps=sum(r['quality']=='MAP' for r in self.products), display_ns=displayed,
                    update_hz=(len(displayed)-1)/interval if interval else None,
                    boundary='first displayed product to last; preflight excluded'))
        return proc.returncode
