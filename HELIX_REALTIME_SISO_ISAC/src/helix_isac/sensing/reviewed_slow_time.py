"""Bind independently reviewed RF time to validated RX observations."""

import re

from ..capture.contracts import SAVED_RF, SYNTHETIC_UDP
from ..storage import checked, load
from .range_doppler import CoherentSample


SOURCE_BY_MODE = {SAVED_RF: SAVED_RF, SYNTHETIC_UDP: 'SYNTHETIC'}


class ReviewedSlowTime:
    def __init__(self, identity, mode):
        self.identity = dict(identity)
        self.qualification = load(checked(identity))
        q = self.qualification
        if (q.get('schema') != 'HELIX_PHASE_QUALIFICATION_V1' or
                q.get('source_kind') != SOURCE_BY_MODE.get(mode) or mode not in SOURCE_BY_MODE or
                q.get('qualified') is not True or q.get('rf_time_observed') is not True or
                q.get('sync_cfo_cpe_nco_reviewed') is not True):
            raise ValueError('phase/time review does not qualify this observation source')
        if (type(q.get('tick_hz')) is not int or q['tick_hz'] <= 0 or
                not all(isinstance(q.get(key), str) and q[key] for key in ('clock_id', 'phase_epoch'))):
            raise ValueError('RF tick rate, clock and phase epoch are required')
        self._samples = {}
        sequences = set()
        ids = set()
        for row in q['inputs']:
            acq, digest = row['acquisition_id'], row['raw_sha256']
            seq, ticks = row['sequence'], row['rf_ticks']
            if (not isinstance(acq, str) or not acq or acq in ids or
                    not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest) or
                    type(seq) is not int or seq < 0 or seq in sequences or
                    type(ticks) is not int or ticks < 0):
                raise ValueError('RF time review contains invalid or ambiguous acquisition bindings')
            self._samples[acq, digest] = (seq, ticks)
            ids.add(acq)
            sequences.add(seq)

    def sample(self, observation):
        binding = self._samples.get((observation.acquisition_id, observation.raw_sha256))
        q = self.qualification
        if binding is None or SOURCE_BY_MODE.get(observation.source_kind) != q['source_kind']:
            return None
        seq, ticks = binding
        return CoherentSample(observation.cfr, observation.subcarriers, observation.acquisition_id,
                              observation.raw_sha256, seq, ticks, q['tick_hz'], q['clock_id'],
                              q['phase_epoch'], q['source_kind'])
