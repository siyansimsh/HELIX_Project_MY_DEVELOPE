"""P3PDUA AGC estimator, including the 30 registered clocks to the quotient."""
from pathlib import Path
import sys

import numpy as np

SUB = Path(__file__).resolve().parents[3]
HISTORY = SUB / 'results/p3pd_snr_pss_model_001'
sys.path.insert(0, str(HISTORY))
from pss_model import signed


def encode(quotient):
    return np.minimum(quotient, 0x7ff).astype(np.int32)


def ratio_codes(z, vref):
    mag = (np.abs(z.real[::2]) + np.abs(z.imag[::2])).astype(np.int64) & 0xffff
    previous = np.r_[np.zeros(64, int), mag][0:len(mag)]
    delta = signed(mag - previous, 16)
    acc = np.cumsum(delta)
    if np.any((acc < 0) | (acc >= 2**23)):
        a = 0
        for i, diff in enumerate(delta):
            a = 0 if a < 0 else int(signed(a + diff, 24))
            acc[i] = a
    divisor = (acc >> 6) & 0x1ffff
    zero = divisor == 0
    raw = vref * 256 // np.maximum(1, divisor)
    # Same warmup convention as the measured legacy model. A zero divisor
    # is accounted separately, never used as a defined numerical quotient.
    q = encode(np.where(zero, 0x7fffff, raw))
    return np.r_[np.zeros(30, np.int32), q][:len(q)], zero
