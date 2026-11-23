"""Retain one continuous RF slow-time window and publish at an explicit hop."""

from collections import deque
from dataclasses import replace

import numpy as np

from helix_isac.sensing.range_doppler import CoherentSample, compute


def unavailable(reason):
    return dict(status='UNQUALIFIED', reasons=[reason], doppler_hz=None)


class SlidingRangeDoppler:
    """Accept CFR in RF acquisition order. The caller supplies reviewed qualification."""

    def __init__(self, *, window_samples=32, hop_samples=8, clutter=True):
        if type(window_samples) is not int or not 16 <= window_samples <= 128:
            raise ValueError('window_samples must be between 16 and 128')
        if type(hop_samples) is not int or not 1 <= hop_samples <= window_samples:
            raise ValueError('hop_samples must be between 1 and window_samples')
        self.window_samples = window_samples
        self.hop_samples = hop_samples
        self.clutter = clutter
        self._window = deque(maxlen=window_samples)
        self._step_ticks = None
        self._window_evaluated = False
        self._new = 0

    @property
    def retained_samples(self):
        return len(self._window)

    def reset(self):
        self._window.clear()
        self._step_ticks = None
        self._window_evaluated = False
        self._new = 0

    @staticmethod
    def _validation_error(sample):
        if sample.source_kind not in ('SYNTHETIC','SAVED_RF_REPLAY','LIVE_CONDUCTED','LIVE_OTA'):
            return 'unsupported slow-time source'
        if (type(sample.rf_ticks) is not int or sample.rf_ticks < 0 or
                type(sample.tick_hz) is not int or sample.tick_hz <= 0 or
                not sample.clock_id or not sample.phase_epoch or
                type(sample.sequence) is not int or sample.sequence < 0):
            return 'RF sample ticks, rate, sequence or phase identity absent'
        if (not sample.acquisition_id or not isinstance(sample.raw_sha256, str) or
                len(sample.raw_sha256) != 64 or
                any(char not in '0123456789abcdef' for char in sample.raw_sha256)):
            return 'missing or invalid raw acquisition identity'
        indices = sample.subcarriers
        if (sample.cfr.ndim != 1 or indices.ndim != 1 or sample.cfr.shape != indices.shape or
                not 4 <= indices.size <= 1740 or indices.dtype.kind not in 'iu' or
                int(indices.min()) < 0 or int(indices.max()) >= 1740 or
                not np.all(indices[1:] > indices[:-1]) or not np.all(np.isfinite(sample.cfr))):
            return 'invalid CFR values or pilot coordinates'
        return None

    def _discontinuity(self, sample):
        last = self._window[-1]
        identity = (sample.source_kind, sample.clock_id, sample.tick_hz, sample.phase_epoch)
        old_identity = (last.source_kind, last.clock_id, last.tick_hz, last.phase_epoch)
        if identity != old_identity:
            return 'RF clock, source or phase epoch changed'
        if not np.array_equal(last.subcarriers, sample.subcarriers):
            return 'pilot coordinate set changed'
        if sample.sequence != last.sequence + 1:
            return 'missing or reordered RF sequence'
        step = sample.rf_ticks - last.rf_ticks
        if step <= 0 or self._step_ticks not in (None, step):
            return 'nonuniform or nonincreasing RF slow-time'
        self._step_ticks = step
        return None

    def push(self, sample: CoherentSample, qualification: dict | None = None):
        """Return a new result on a hop, a reset verdict on discontinuity, or None."""
        invalid = self._validation_error(sample)
        if invalid:
            self.reset()
            return unavailable(invalid)
        if any(row.acquisition_id == sample.acquisition_id for row in self._window):
            self.reset()
            return unavailable('duplicate acquisition identity')
        change = self._discontinuity(sample) if self._window else None
        if change:
            self.reset()
        self._window.append(replace(sample, cfr=np.array(sample.cfr, copy=True),
                                    subcarriers=np.array(sample.subcarriers, copy=True)))
        self._new += 1
        if change:
            return unavailable(change)
        if len(self._window) < self.window_samples or (self._window_evaluated and self._new < self.hop_samples):
            return None
        self._window_evaluated = True
        self._new = 0
        samples = list(self._window)
        result = compute(samples, qualification, clutter=self.clutter)
        return dict(result, window_first_sequence=samples[0].sequence, window_last_sequence=samples[-1].sequence,
                    window_first_rf_tick=samples[0].rf_ticks, window_last_rf_tick=samples[-1].rf_ticks,
                    window_samples=len(samples), hop_samples=self.hop_samples,
                    rf_sample_step_ticks=self._step_ticks,
                    window_input_ids=[(row.acquisition_id,row.raw_sha256) for row in samples])
