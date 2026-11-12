"""Qualified uniform slow-time CFR -> delay/Doppler. No host-time fallback."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class CoherentSample:
    cfr: np.ndarray
    subcarriers: np.ndarray
    acquisition_id: str
    raw_sha256: str
    sequence: int
    rf_ticks: int | None
    tick_hz: int | None
    clock_id: str | None
    phase_epoch: str | None
    source_kind: str


def compute(samples: list[CoherentSample], qualification: dict | None, *, clutter=True, grid_size=1740) -> dict:
    """qualification is a pinned, reviewed measurement artifact, never inferred.

    Scatter pilots to actual subcarrier coordinates, retaining the sparse mask.
    No interpolation across missing pilots, RF gaps or phase epochs.
    """
    if len(samples) < 16:
        return dict(status='UNQUALIFIED', reasons=['at least 16 RF slow-time samples required'], doppler_hz=None)
    first = samples[0]
    reasons = []
    if not qualification or qualification.get('schema') != 'HELIX_PHASE_QUALIFICATION_V1':
        reasons.append('reviewed phase/timing qualification absent')
    else:
        if qualification.get('qualified') is not True or qualification.get('source_kind') != first.source_kind or \
           qualification.get('clock_id') != first.clock_id or qualification.get('phase_epoch') != first.phase_epoch:
            reasons.append('qualification scope/epoch mismatch')
        identities = {(x['acquisition_id'], x['raw_sha256']) for x in qualification.get('inputs', [])}
        if any((s.acquisition_id, s.raw_sha256) not in identities for s in samples):
            reasons.append('unbound CFR inputs')
        if qualification.get('rf_time_observed') is not True or qualification.get('sync_cfo_cpe_nco_reviewed') is not True:
            reasons.append('RF timing or phase corrections unreviewed')
    if first.phase_epoch is None or first.clock_id is None:
        reasons.append('phase epoch or RF clock identity absent')
    if first.source_kind not in ('SYNTHETIC', 'SAVED_RF_REPLAY', 'LIVE_CONDUCTED', 'LIVE_OTA'):
        reasons.append('unsupported source kind')
    for sample in samples:
        if type(sample.rf_ticks) is not int or sample.rf_ticks < 0 or \
           type(sample.tick_hz) is not int or sample.tick_hz <= 0:
            reasons.append('RF sample ticks/rate absent')
        if (sample.tick_hz, sample.clock_id, sample.phase_epoch, sample.source_kind) != \
           (first.tick_hz, first.clock_id, first.phase_epoch, first.source_kind):
            reasons.append('clock/epoch/source discontinuity')
        if sample.cfr.ndim != 1 or sample.subcarriers.ndim != 1 or len(sample.cfr) != len(sample.subcarriers) or \
           sample.subcarriers.dtype.kind not in 'iu' or \
           sample.cfr.shape != first.cfr.shape or not np.array_equal(sample.subcarriers, first.subcarriers) or \
           not np.all(np.isfinite(sample.cfr)):
            reasons.append('CFR mapping/values invalid')
    if len(first.cfr) < 4 or not np.all(np.diff(first.subcarriers) > 0) or \
       np.any(first.subcarriers < 0) or np.any(first.subcarriers >= grid_size):
        reasons.append('valid increasing pilot subcarrier coordinates required')
    if [s.sequence for s in samples] != list(range(first.sequence, first.sequence + len(samples))):
        reasons.append('missing/reordered RF grid sequence')
    if reasons:
        return dict(status='UNQUALIFIED', reasons=sorted(set(reasons)), doppler_hz=None)
    deltas = [b.rf_ticks - a.rf_ticks for a, b in zip(samples, samples[1:])]
    if not all(d == deltas[0] for d in deltas) or deltas[0] <= 0:
        return dict(status='UNQUALIFIED', reasons=['nonuniform/nonincreasing RF slow-time'], doppler_hz=None)
    dt = int(deltas[0]) / first.tick_hz
    df = 30000
    values = np.stack([s.cfr for s in samples], axis=1)
    if clutter:
        values = values - np.mean(values, axis=1, keepdims=True)
    frequency_weights = np.hanning(grid_size)[first.subcarriers]
    time_weights = np.hanning(len(samples))
    sparse = np.zeros((grid_size, len(samples)), dtype=complex)
    sparse[first.subcarriers] = values * frequency_weights[:, None] * time_weights[None, :]
    delay = np.fft.ifft(sparse, axis=0, norm='backward') * grid_size / frequency_weights.sum()
    rd = np.fft.fftshift(np.fft.fft(delay, axis=1, norm='backward'), axes=1) / time_weights.sum()
    magnitude = 20 * np.log10(np.maximum(np.abs(rd), 1e-15))
    delay_s = np.arange(grid_size) / (grid_size * df)
    mask = np.zeros(grid_size)
    mask[first.subcarriers] = frequency_weights
    psf = np.abs(np.fft.ifft(mask)) * grid_size / frequency_weights.sum()
    return dict(status='SYNTHETIC' if first.source_kind == 'SYNTHETIC' else 'QUALIFIED',
                source_kind=first.source_kind, power_db_relative=magnitude.tolist(),
                delay_s=delay_s.tolist(), range_m_uncalibrated=(delay_s * 299792458 / 2).tolist(),
                doppler_hz=np.fft.fftshift(np.fft.fftfreq(len(samples), dt)).tolist(),
                range_bin_m=299792458 / (2 * grid_size * df),
                range_resolution_note='bin spacing only; sparse DMRS/Hann PSF limits resolution; uncalibrated absolute range',
                pilot_subcarriers=first.subcarriers.tolist(), sparse_mask_psf=psf.tolist(),
                delay_ambiguity_s=1 / df, doppler_bin_hz=1 / (len(samples) * dt),
                observation_aperture_s=(len(samples) - 1) * dt, fft_period_s=len(samples) * dt,
                window='Hann frequency and slow-time', static_clutter_subtracted=clutter,
                normalization='IFFT / Ngrid, scaled by Ngrid/sum(pilot Hann); FFT / sum(time Hann); relative amplitude dB',
                phase_epoch=first.phase_epoch, clock_id=first.clock_id)
