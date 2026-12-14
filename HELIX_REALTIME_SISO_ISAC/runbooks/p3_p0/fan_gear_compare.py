#!/usr/bin/env python3
r"""Offline direct-tap fan comparison for saved PHYSICAL_OTA runs, 64 windows.

From HELIX_REALTIME_SISO_ISAC, for example:
  nice -n 19 /usr/bin/python3 -B runbooks/p3_p0/fan_gear_compare.py \
    results/P3PDUA_20261210_BOOT02_fan_off_w64_r2 \
    results/P3PDUA_20261210_BOOT02_fan_g4_w64 \
    --labels FAN_OFF FAN_ON --off FAN_OFF \
    --audio FAN_OFF=results/fan_audio_20261210/fan_off.m4a \
    --audio FAN_ON=results/fan_audio_20261210/fan_on.m4a \
    --out results/fan_gear_compare_20261210_001

Optional cut: --burst-range METAL=1-71 --burst-range-reason "before movement"
Use --allow-fault only to include complete apertures from a FAULT receipt.
A band maximum exists even for OFF. The radar estimator never uses audio to
choose a bin. BPF is a candidate from a separate recording, not a tachometer.
"""
import argparse
import csv
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
from importlib.machinery import SourceFileLoader

# Apply before numerical imports. Child decoders inherit nice and one CPU.
if __name__ == '__main__':
    os.setpriority(os.PRIO_PROCESS, 0, 19)
    os.sched_setaffinity(0, {max(os.sched_getaffinity(0))})
    for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
                'NUMEXPR_NUM_THREADS', 'BLIS_NUM_THREADS'):
        os.environ[key] = '1'
    sys.dont_write_bytecode = True
    cache = tempfile.TemporaryDirectory(prefix='fan-plot-')
    os.environ['MPLCONFIGDIR'] = cache.name

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[2] / 'scripts'
N = 64
BAND = (100., 400.)
METHOD = 'amp_slot'


def library(name):
    loader = SourceFileLoader(name.replace('-', '_'), str(SCRIPTS / name))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


rd = library('ota-fan-rd2')
audio = library('fan-audio-welch')
axis = rd.Axes(N)
DF = rd.HZ / rd.STEP / N
BINS = np.flatnonzero((axis.freq >= BAND[0]) & (axis.freq <= BAND[1]))
SIDES = {'positive': 1, 'negative': -1, 'folded': 0}


def radar(run, bounds, allow_fault):
    """Stream the same verified channels as load_run without retaining the IQ cube."""
    receipt = rd.base.load(run / 'TDM_RECEIPT.json')
    if receipt['status'] == 'FAULT' and not allow_fault:
        raise ValueError(f'{run}: FAULT requires --allow-fault')
    frames, taps, static = [], [], []
    original = rd.base.range_doppler

    def consume(channel):
        mean, power = original(channel)
        prof = np.fft.ifft(np.asarray(channel), axis=1)[None, :, :]
        if not np.allclose(rd.cell_power(prof, 'original', None)[0], power, rtol=1e-9, atol=0):
            raise ValueError('original map differs from ota-fan-rd')
        t = int(np.argmax(abs(mean)**2))
        s = abs(mean[t])**2
        if not np.isfinite(s) or s <= 0:
            raise ValueError('invalid direct-path tap')
        mask = rd.tap_mask([t], 'tap3')
        with np.errstate(divide='raise', invalid='raise'):
            p = rd.cell_power(prof, METHOD, mask)
            frames.append(rd.tap_frame(p, np.array([t]), np.array([s]))[0])
        taps.append(t)
        static.append(float(s))
        return mean, power

    rd.base.range_doppler = consume
    try:
        info, _, _ = rd.base.analyze(run, 'PHYSICAL_OTA', None, None, N)
    finally:
        rd.base.range_doppler = original
    ids = [row['burst'] for row in info['bursts']]
    if len(set(ids)) != len(frames) or len(frames) != info['used']:
        raise ValueError('burst identity/count mismatch')
    keep = [i for i, b in enumerate(ids) if bounds is None or bounds[0] <= b <= bounds[1]]
    if len(keep) < 4:
        raise ValueError(f'{run}: need at least four complete bursts in selection')
    for row, tap, s in zip(info['bursts'], taps, static):
        row.update(tap=tap, static_power=s)
    info.update(receipt_status=receipt['status'], directory=str(run), burst_range=bounds,
                loader_used=info['used'], used=len(keep), bursts_used=[ids[i] for i in keep])
    frames = np.asarray(frames)[keep]
    if not np.isfinite(frames).all():
        raise ValueError('invalid amp_slot power')
    return frames, info


def peak(profile, side):
    """Fit the strongest in-band bin and its two neighbours in log power."""
    indices = np.arange(BINS[0]-1, BINS[-1]+2)
    pos, neg = profile[indices], profile[N-indices]
    values = pos if side == 1 else neg if side == -1 else pos+neg
    if values.max() <= 0:
        raise ValueError('zero radar band power')
    y = 10*np.log10(np.maximum(values, np.finfo(float).tiny))
    k = 1 + int(y[1:-1].argmax())
    left, centre, right = y[k-1:k+2]
    curvature = left - 2*centre + right
    # A rising edge at the search boundary has no supported local vertex.
    ok = curvature < 0 and centre >= max(left, right)
    offset = .5*(left-right)/curvature if ok else 0.
    sign = side or 1
    freq = sign * axis.freq[indices[k]]
    return dict(bin_hz=float(freq), hz=float(freq+sign*offset*DF),
                interpolated=bool(ok), bin_dbc=float(centre))


def estimate(frames, draws, seed):
    profile = rd.aggregate(frames, METHOD)
    result = {key: peak(profile, side) for key, side in SIDES.items()}
    rng = np.random.default_rng(seed)
    samples = {k: [] for k in SIDES}
    for _ in range(draws):
        # Resample whole bursts jointly across all frequencies and both signs.
        p = rd.aggregate(frames[rng.integers(len(frames), size=len(frames))], METHOD)
        for key, side in SIDES.items():
            samples[key].append(peak(p, side))
    for key, rows in samples.items():
        result[key]['ci95_hz'] = np.percentile([r['hz'] for r in rows], [2.5, 97.5]).tolist()
        result[key]['bootstrap_bin_fallbacks'] = sum(not r['interpolated'] for r in rows)
    return rd.base.db(profile[axis.nonzero]).tolist(), result


def recording(path):
    digest = audio.sha(path)
    sums = path.parent / 'SHA256SUMS.txt'
    verified = False
    if sums.is_file():
        for line in sums.read_text().splitlines():
            parts = line.split(maxsplit=1)
            if len(parts) == 2 and Path(parts[1].lstrip('*')).name == path.name:
                if digest != parts[0]:
                    raise ValueError(f'{path}: SHA256SUMS mismatch')
                verified = True
    with tempfile.TemporaryDirectory(prefix='fan-audio-') as tmp:
        if path.suffix.lower() == '.m4a':
            x, meta = audio.decode(path, tmp)
        elif path.suffix.lower() == '.wav':
            with wave.open(str(path)) as w:
                fs, channels, n, width = (w.getframerate(), w.getnchannels(),
                                          w.getnframes(), w.getsampwidth())
                raw = w.readframes(n)
                if len(raw) != n*channels*width:
                    raise ValueError(f'{path}: truncated WAV')
                if width == 1:
                    pcm = np.frombuffer(raw, 'u1').astype(float)-128
                elif width == 3:
                    b = np.frombuffer(raw, 'u1').reshape(-1, 3).astype(np.int32)
                    pcm = b[:, 0] + (b[:, 1] << 8) + ((b[:, 2] ^ 128)-128)*65536
                else:
                    pcm = np.frombuffer(raw, f'<i{width}')
                x = pcm.reshape(-1, channels).mean(1)/2**(8*width-1)
                meta = dict(sample_rate_hz=fs, channels=channels, frames=n, duration_s=n/fs)
        else:
            raise ValueError(f'{path}: expected AAC M4A or PCM WAV')
    fs = meta['sample_rate_hz']
    size = len(x)//4
    if fs/2 < BAND[1]+20 or size < fs/4:
        raise ValueError(f'{path}: need at least 1 s and Nyquist >= 420 Hz')
    nfft = min(65536, 2**(size.bit_length()-1))
    f, psd, segments = audio.welch(x, fs, nfft)
    pieces = [audio.welch(x[i*size:(i+1)*size], fs, nfft)[1] for i in range(4)]
    meta.update(file=str(path), sha256=digest, verified_sums=verified, nfft=nfft,
                resolution_hz=float(f[1]), segments=segments)
    return meta, f, psd, pieces


def acoustic(rec, off=None, reference=False):
    meta, f, spectrum, pieces = rec
    result = dict(**meta, bpf_hz=None, candidates=[])
    if reference:
        return dict(result, status='OFF_REFERENCE')
    tiny = np.finfo(float).tiny
    if off is not None:
        _, f0, baseline, _ = off
        background = np.interp(f, f0, baseline)
    else:
        background = spectrum
    candidates = audio.peaks(f, np.maximum(spectrum, tiny), np.maximum(background, tiny),
                             BAND, 8., 8. if off is not None else 0.)
    for row in candidates:
        if off is None:
            row.pop('on_minus_off_db')
        window = abs(f-row['frequency_hz']) <= 5.
        local = [float(f[window][p[window].argmax()]) for p in pieces]
        row.update(piece_peak_hz=local, stable=all(abs(v-row['frequency_hz']) <= f[1] for v in local))
    stable = [r for r in candidates if r['stable']]
    result.update(candidates=candidates, compared_to_off=off is not None)
    if not stable:
        return dict(result, status='NO_STABLE_LINE')
    return dict(result, status='ON_MINUS_OFF' if off is not None else 'NO_OFF_CONTROL',
                bpf_hz=stable[0]['frequency_hz'])


def table_row(run):
    est, a = run['peaks']['folded'], run['audio']
    bpf = a['bpf_hz']
    return dict(label=run['label'], status=run['receipt_status'], used=run['used'],
                accepted=run['loader_used'], reserved=run['reserved'],
                radar_abs_hz=est['hz'], ci95_low_hz=est['ci95_hz'][0], ci95_high_hz=est['ci95_hz'][1],
                fit='parabolic' if est['interpolated'] else 'bin_only',
                negative_hz=run['peaks']['negative']['hz'],
                negative_low_hz=run['peaks']['negative']['ci95_hz'][0],
                negative_high_hz=run['peaks']['negative']['ci95_hz'][1],
                positive_hz=run['peaks']['positive']['hz'],
                positive_low_hz=run['peaks']['positive']['ci95_hz'][0],
                positive_high_hz=run['peaks']['positive']['ci95_hz'][1],
                audio_bpf_hz=bpf, radar_minus_audio_hz=None if bpf is None else est['hz']-bpf,
                audio_status=a['status'])


def plot(runs, out):
    plt = rd.plt
    if Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').is_file():
        plt.rcParams['font.family'] = ['DejaVu Sans', 'Noto Sans CJK JP']
    fig, axes = plt.subplots(len(runs), 1, squeeze=False, sharex=True, sharey=True,
                             figsize=(11, 1.25+2.75*len(runs)), layout='constrained')
    freq = axis.freq[axis.nonzero]
    fig.suptitle(f'Direct-path Doppler   /   amp_slot    ·    64 slots    ·    {DF:.2f} Hz bins',
                 fontsize=15, weight='bold')
    for ax, run in zip(axes[:, 0], runs):
        spec = np.array(run['spectrum_tap_dbc'])
        est, bpf = run['peaks']['folded'], run['audio']['bpf_hz']
        lo, hi = est['ci95_hz']
        for side in (-1, 1):
            use = freq*side > 0
            ax.axvspan(side*100, side*400, color='#eaf1f6')
            ax.axvspan(side*lo, side*hi, color='#8bb6ce', alpha=.38)
            ax.plot(freq[use], spec[use], 'o-', color='#164e71', lw=1.5, ms=3.7)
            if bpf is not None:
                ax.axvline(side*bpf, ls='--', lw=1.7, color='#bc480d')
        ax.axvline(0, color='#8694a6', lw=.8)
        ax.set(xlim=(-500, 500), ylabel='Tap power (dBc)')
        ax.grid(axis='y', alpha=.22)
        ax.spines[['top', 'right']].set_visible(False)
        cut = run['burst_range']
        title = f"{run['label']}    n={run['used']}"
        if cut:
            title += f'    #{cut[0]}–{cut[1]}'
        if run['receipt_status'] == 'FAULT':
            title += '    FAULT'
        ax.set_title(title, loc='left', weight='bold', fontsize=11)
        note = f"Radar |f| {est['hz']:.1f}  [95% CI {lo:.1f}–{hi:.1f}] Hz"
        if not est['interpolated']:
            note += '  (bin only)'
        if bpf is not None:
            note += f'     Audio BPF {bpf:.1f} Hz'
        elif run['audio']['status'] == 'OFF_REFERENCE':
            note += '     OFF reference'
        ax.set_title(note, loc='right', fontsize=10)
    axes[-1, 0].set_xlabel('Doppler (Hz)    /    light band = search    ·    blue band = folded peak CI'
                           '    ·    dashed = ± audio BPF')
    fig.savefig(out/'profiles.png', dpi=160)
    plt.close(fig)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('runs', nargs='+', type=Path)
    parser.add_argument('--labels', nargs='+', required=True)
    parser.add_argument('--out', type=Path, required=True, help='new directory only')
    parser.add_argument('--audio', action='append', default=[], metavar='LABEL=FILE')
    parser.add_argument('--off', help='label of fan-off reference (optional)')
    parser.add_argument('--burst-range', action='append', default=[], metavar='LABEL=FIRST-LAST')
    parser.add_argument('--burst-range-reason')
    parser.add_argument('--allow-fault', action='store_true')
    parser.add_argument('--bootstrap', type=int, default=2000)
    parser.add_argument('--seed', type=int, default=20261210)
    a = parser.parse_args()
    if a.out.exists() or a.out.is_symlink():
        parser.error('use a fresh --out')
    if len(a.runs) != len(a.labels) or len(set(a.labels)) != len(a.labels) or any(
            not label.strip() or any(c in label for c in '=\t\n\r') for label in a.labels):
        parser.error('supply one distinct nonempty label per directory')
    if len(set(p.resolve() for p in a.runs)) != len(a.runs):
        parser.error('duplicate run directory')
    if any(a.out.resolve().is_relative_to(path.resolve()) for path in a.runs):
        parser.error('keep --out outside input runs')
    if a.off is not None and a.off not in a.labels:
        parser.error('unknown --off label')
    if a.bootstrap < 100 or a.seed < 0:
        parser.error('need --bootstrap >= 100 and nonnegative --seed')

    def assignments(items):
        mapped = {}
        for item in items:
            label, _, value = item.partition('=')
            if label not in a.labels or label in mapped or not value:
                parser.error(f'invalid or repeated assignment {item}')
            mapped[label] = value
        return mapped

    a.audio = {k: Path(v).resolve() for k, v in assignments(a.audio).items()}
    a.ranges = {}
    for label, span in assignments(a.burst_range).items():
        try:
            low, high = map(int, span.split('-'))
        except ValueError:
            parser.error('expected LABEL=FIRST-LAST')
        if not 1 <= low <= high:
            parser.error('require 1 <= FIRST <= LAST')
        a.ranges[label] = (low, high)
    if bool(a.ranges) != bool(a.burst_range_reason and a.burst_range_reason.strip()):
        parser.error('supply --burst-range and --burst-range-reason together')
    return a


def main():
    a = arguments()
    recordings = {k: recording(path) for k, path in a.audio.items()}
    runs = []
    for i, (label, path) in enumerate(zip(a.labels, a.runs)):
        frames, info = radar(path.resolve(), a.ranges.get(label), a.allow_fault)
        if runs and info['boot_gate_sha256'] != runs[0]['boot_gate_sha256']:
            raise ValueError('runs must share one boot gate as in ota-fan-rd2')
        if any(info['run_id'] == r['run_id'] for r in runs):
            raise ValueError('repeated run ID')
        profile, peaks = estimate(frames, a.bootstrap, [a.seed, i])
        sound = (acoustic(recordings[label], recordings.get(a.off), label == a.off)
                 if label in recordings else dict(status='NO_AUDIO', bpf_hz=None))
        runs.append(dict(info, label=label, spectrum_tap_dbc=profile, peaks=peaks, audio=sound))
    report = dict(schema='FAN_GEAR_COMPARE_V1', scope='OFFLINE_SAVED_PHYSICAL_OTA',
                  sources={p.name: audio.sha(p) for p in (Path(__file__), SCRIPTS/'ota-fan-rd',
                           SCRIPTS/'ota-fan-rd2', SCRIPTS/'fan-audio-welch')},
                  runtime=dict(nice=os.getpriority(os.PRIO_PROCESS, 0),
                               cpu_affinity=sorted(os.sched_getaffinity(0)),
                               numpy=np.__version__, python=sys.version.split()[0]),
                  windows=N, phase_ref='tap3', method=METHOD, bin_hz=DF,
                  frequency_hz=axis.freq[axis.nonzero].tolist(), search_abs_hz=BAND,
                  estimator='Sum median-normalized linear powers at +/-f. Fit three dB bins at the '
                            'band maximum. Keep bin centre if no concave local maximum. '
                            'A band maximum alone does not establish detection.',
                  bootstrap=dict(draws=a.bootstrap, seed=a.seed, interval='95% percentile',
                                 unit='whole accepted burst, iid, with replacement, refit and reselect',
                                 stream='[seed, zero-based run index]'),
                  welch='Mono periodic Hann, 50% overlap, up to 65536 points. Rank stable peaks '
                        'by prominence >=8 dB over 2-20 Hz neighbours. Require >=8 dB over OFF '
                        'when supplied. Four pieces within one bin. No radar-based selection.',
                  off_label=a.off, allow_fault=a.allow_fault, burst_range_reason=a.burst_range_reason,
                  runs=runs)
    encoded = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
    a.out.mkdir(parents=True, exist_ok=False)
    plot(runs, a.out)
    rows = [table_row(r) for r in runs]
    with (a.out/'comparison.tsv').open('x', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    with (a.out/'analysis.json').open('x') as f:
        f.write(encoded+'\n')
    print((a.out/'comparison.tsv').read_text(), end='')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, FloatingPointError, wave.Error, subprocess.CalledProcessError) as exc:
        sys.exit(f'fan_gear_compare: {exc}')
