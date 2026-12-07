"""Recompute both estimators on verified saved RF IQ. The output directory must be new."""
import argparse
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import sys

import numpy as np
from evidence import RESULTS, CLOCK, STEP, SIZE, TDM, archives, digest, rd

# Use the exact V2.3 DMRS weights, IQ reader and clock, as well as its independent EVM diagnostic.
sys.path.insert(0, str(RESULTS / 'demo_prep_001'))
from polarity import symbol_quality, waveform

K = rd.NSC
HANN = np.hanning(K)
METHODS = ('DMRS', 'FULL')
GROUPS = ('BOOT01_S4', 'BOOT01_S5', *TDM)


def table(path, rows):
    with path.open('x', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({key: 'NA' if value is None else value for key, value in row.items()})


def write_json(path, data):
    with path.open('x') as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write('\n')


def db(power):
    return 10 * np.log10(np.maximum(power, 1e-30))


def dist(values):
    v = np.asarray(values, float)
    if not len(v):
        return dict(n=0)
    keys = ('min', 'p05', 'median', 'p95', 'max')
    return dict(n=len(v), **dict(zip(keys, map(float, np.percentile(v, [0, 5, 50, 95, 100])))))


def delta(a, b):
    return (a - b + K//2) % K - K//2


def iq(raw):
    groups = np.frombuffer(raw, '<i2').reshape(-1, 4)
    z = groups[:, :2].ravel().astype(np.float32) + 1j*groups[:, 2:].ravel().astype(np.float32)
    return z.reshape((K, 14), order='F') / 1024


def power(z):
    return abs(z)**2


def full_profile(y, inverse, per_k):
    weights = HANN/HANN.sum()
    return K*np.fft.ifft(weights*np.sum(y*inverse, axis=1)/per_k)


def known_tone(tx):
    """An independent known 31-bin delay and +3-bin Doppler on the real TX occupancy mask."""
    x = rd.grid(tx,16384).astype(complex)
    k,_ = rd.pilots()
    valid = abs(x)>0
    inv = np.divide(1,x,out=np.zeros_like(x),where=valid)
    n, delay, doppler = 16, 31, 3
    series = []
    pilot_series = []
    for t in range(n):
        truth = np.exp(-2j*np.pi*np.arange(K)*delay/K+2j*np.pi*t*doppler/n)
        y = x*truth[:,None]
        series.append(full_profile(y,inv,valid.sum(axis=1)))
        hp = np.zeros(K,complex)
        hp[k] = y[k,2]/x[k,2]*HANN[k]/HANN[k].sum()
        pilot_series.append(K*np.fft.ifft(hp))
    for data in (series,pilot_series):
        z=np.fft.fftshift(np.fft.fft(np.asarray(data)*np.hamming(n)[:,None],axis=0),axes=0)/np.hamming(n).sum()
        assert np.unravel_index(abs(z).argmax(),z.shape)==(n//2+doppler,delay)
        assert abs(abs(z[n//2+doppler,delay])-1)<1e-8
    return dict(scope='SYNTHETIC_ALGEBRA_CHECK_ONLY',methods=list(METHODS),peak_delay_bin=delay,
                doppler_bin=doppler,unit_amplitude_tolerance=1e-8)


def folded_mask(n, centre, guard):
    d = abs(np.arange(n)-centre)
    return np.minimum(d, n-d) > guard


@dataclass
class Result:
    name: str
    n: int
    role: str
    refs: list
    profiles: dict
    evm: list
    theory: dict
    match: dict | None


def process(burst):
    k, equalizer, tx_sha, reader = waveform(burst.tx)
    x = rd.grid(burst.tx, 16384)
    assert len(k) == 580 and x.shape == (K, 14)
    valid = abs(x) > 0
    per_k = valid.sum(axis=1)
    assert np.all(per_k > 0)
    # Each subcarrier retains the same Hann weight despite a few unoccupied symbols.
    inverse = np.divide(1, x.astype(complex), out=np.zeros_like(x, dtype=complex), where=valid)
    full_weights = HANN / HANN.sum()
    pilot_weights = HANN[k] / HANN[k].sum()
    var_p = np.sum(power(pilot_weights / x[k, 2]))
    var_f = np.sum((full_weights/per_k)**2 * np.sum(power(inverse), axis=1))
    n = len(burst.rows)
    sparse = np.zeros((n, K), complex)
    full = np.zeros_like(sparse)
    evm = []
    for j, raw in enumerate(burst.samples):
        y = iq(raw)
        if 'path' in burst.rows[j]['raw'] and j in (0, n-1):
            canonical = reader.complex_samples(Path(burst.rows[j]['raw']['path']), SIZE)
            np.testing.assert_array_equal(y, canonical.reshape((K, 14), order='F')/1024)
        # Preserve the deployed multiplication order here for byte-for-byte product comparison.
        sparse[j, k] = y[k, 2] * equalizer
        full[j] = full_profile(y, inverse, per_k)
        _, e = symbol_quality(x, y, k)
        evm.append(float(e))
    unscaled = np.fft.ifft(sparse, axis=1)
    profiles = dict(DMRS=unscaled*(K/HANN[k].sum()), FULL=full)
    # Unit-flat channel yields a unit tap with either estimator.
    assert abs(pilot_weights.sum()-1) < 1e-12 and abs(full_weights.sum()-1) < 1e-12
    match = None
    if burst.saved_map is not None:
        level = abs(np.fft.fftshift(np.fft.fft(unscaled*np.hamming(n)[:,None], axis=0), axes=0))
        d, r = np.unravel_index(level.argmax(), level.shape)
        display = (20*np.log10(np.maximum(np.roll(level, K//2-r, axis=1)/level[d,r], 1e-10))).astype('float32')
        original = np.load(burst.saved_map, allow_pickle=False)
        # Report exact equality and a numeric bound separately, including null/very dark bins.
        difference = float(abs(original-display).max())
        assert difference < .002, (burst.key, difference)
        match = dict(session=burst.session, burst=burst.number, reference=str(burst.saved_map.relative_to(RESULTS)),
                     file_sha256=digest(burst.saved_map), equal_bytes=display.tobytes()==original.tobytes(),
                     max_abs_db=difference, peak_bin=int(r), peak_hz=float(np.fft.fftshift(np.fft.fftfreq(n, STEP/CLOCK))[d]))
    theory = dict(n_re=int(x.size), used=int(valid.sum()), nulls=int((~valid).sum()), pilots=len(k),
                  used_per_carrier_min=int(per_k.min()), used_per_carrier_max=int(per_k.max()),
                  nominal_db=float(db(x.size/len(k))), occupied_db=float(db(valid.sum()/len(k))),
                  hann_iid_db=float(db(var_p/var_f)), min_nonzero_x=float(abs(x[valid]).min()))
    return Result(burst.session, n, burst.role, burst.manifest, profiles, evm, theory, match)


def rd_stats(z):
    n = len(z)
    slow = np.hamming(n)
    # Power integrated over Doppler, Parseval equivalent, on unit coherent-gain scale.
    rpower = np.average(power(z), axis=0, weights=slow**2)
    rdvol = np.fft.fftshift(np.fft.fft(z*slow[:,None], axis=0), axes=0)/slow.sum()
    r = int(rpower.argmax())
    d, joint_r = np.unravel_index(abs(rdvol).argmax(), rdvol.shape)
    quiet_r = folded_mask(K, r, 2)
    quiet_d = folded_mask(n, n//2, 2)
    strongest_side = int(np.where(quiet_r, rpower, -1).argmax())
    # Include all comb replicas and any physical echoes in the strongest-sidelobe search.
    stats = dict(peak_bin=r, peak_db=float(db(rpower[r])),
                 range_floor_db=float(db(np.median(rpower[quiet_r]))),
                 strongest_sidelobe_bin=strongest_side,
                 pslr_db=float(db(rpower[r]/rpower[strongest_side])),
                 doppler_peak_range=int(joint_r), doppler_peak_hz=float((d-n//2)*CLOCK/(n*STEP)),
                 off_range_doppler_floor_db=float(db(np.median(power(rdvol[np.ix_(quiet_d,quiet_r)])))),
                 delta_steady_floor_db=float(db(np.median(power(np.diff(z[1:], axis=0)[:,quiet_r])/2))))
    return stats, rpower, rdvol, quiet_d


def sense_measure(result):
    output = {}
    comparison_tap = None
    for method in METHODS:
        z = result.profiles[method]
        stats, _, rdvol, quiet = rd_stats(z)
        if comparison_tap is None:
            comparison_tap = stats['peak_bin']
        levels = power(rdvol[:,comparison_tap])
        stats.update(common_doppler_tap=comparison_tap, los_dc_db=float(db(levels[result.n//2])),
                     los_doppler_floor_db=float(db(np.median(levels[quiet]))),
                     los_doppler_floor_dbc=float(db(np.median(levels[quiet])/levels[result.n//2])))
        output[method] = stats
    return output


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    out=args.output.resolve()
    out.mkdir(exist_ok=False)
    bursts = {}
    sense = []
    checks = []
    sources = []
    for burst in archives():
        result=process(burst)
        bursts[burst.key] = result
        sources.extend(result.refs)
        if result.match is not None:
            checks.append(result.match)
        if result.role=='SENSE':
            measures = sense_measure(result)
            for method, metrics in measures.items():
                sense.append(dict(session=burst.session, burst=burst.number, windows=result.n, method=method, **metrics))
    assert len(sources)==656 and len(sense)==68 and len(checks)==32
    table(out/'INPUTS.tsv',sources)
    table(out/'SENSE.tsv',sense)
    table(out/'DMRS_BASELINE.tsv',checks)
    from compare_comm import comparisons
    comm, time_rows, comm_summary = comparisons(bursts)
    table(out/'COMM.tsv',comm)
    table(out/'COMM_TIMING.tsv', time_rows)
    # Save the complex profiles for every requested COMM observation and its neighbouring
    # SENSE references. The TSV uses this explicit tuple mapping and the same complex scale.
    selected = sorted({(r['session'],r['burst'],r['w']) for r in comm}
                      | {(r['session'],r['ref_burst'],r['ref_w']) for r in comm})
    index = [dict(row=i, **bursts[(name,b)].refs[w]) for i,(name,b,w) in enumerate(selected)]
    table(out/'PROFILE_INDEX.tsv',index)
    np.savez_compressed(out/'COMM_PROFILES.npz', **{
        m:np.stack([bursts[(name,b)].profiles[m][w] for name,b,w in selected]) for m in METHODS})
    summary = {}
    by_key = {(s['session'],s['burst'],s['method']):s for s in sense}
    for group in GROUPS:
        keys = [key for key,b in bursts.items() if b.role=='SENSE' and key[0]==group]
        by_method = {m:{v:dist([by_key[(*key,m)][v] for key in keys]) for v in sense[0]
                         if v not in ('session','burst','windows','method')} for m in METHODS}
        diffs = {}
        for metric in ('peak_db','range_floor_db','pslr_db','los_doppler_floor_db',
                       'off_range_doppler_floor_db','delta_steady_floor_db'):
            # All gains use a positive sign for improvement, except the signed peak response change.
            sign = 1 if metric in ('peak_db','pslr_db') else -1
            diffs[metric]=dist([sign*(by_key[(*key,'FULL')][metric]-by_key[(*key,'DMRS')][metric]) for key in keys])
        summary[group] = dict(bursts=len(keys), windows=sum(bursts[key].n for key in keys),
                              by_method=by_method, paired_improvements=diffs)
    unique = {b.refs[0]['tx_sha']:b.theory for b in bursts.values()}
    res = dict(scope='CONDUCTED_STATIC | SAVED_RF | REPLAY', raw_windows=len(sources),
               unique_tx=len(unique), theory_per_tx=unique, sense=summary, comm=comm_summary,
               timing=dict(clock_hz=CLOCK, slot_ticks=STEP), saved_dmrs_maps=len(checks),
               saved_dmrs_arrays_identical=sum(c['equal_bytes'] for c in checks),
               saved_dmrs_max_abs_db=max(c['max_abs_db'] for c in checks),
               verified_inputs_sha256=digest(out/'INPUTS.tsv'),known_tone=known_tone(rd.historical_tx()),
               complex_profiles=dict(index='PROFILE_INDEX.tsv',file='COMM_PROFILES.npz',rows=len(index),
                                     sha256=digest(out/'COMM_PROFILES.npz')))
    from charts import draw
    res['figures'] = draw(out,bursts,sense,comm,time_rows)
    write_json(out/'SUMMARY.json',res)
    print(f"{len(sources)} input windows, {len(checks)} saved DMRS maps checked, {len(res['figures'])} figures")


if __name__=='__main__':
    main()
