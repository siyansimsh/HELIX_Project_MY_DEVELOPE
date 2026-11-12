"""Frozen synthetic grid model. This does not model a physical RF path."""
import numpy as np

IDENTITY_MODEL = 'HELIX_TX16384_RX1024_HALF_AWAY_V1'


def identity_rx(tx: bytes) -> bytes:
    if len(tx) != 97440:
        raise ValueError('identity model requires one complete RX7.2x grid')
    values = np.frombuffer(tx, dtype='<i2').astype(float)
    return (np.sign(values)*np.floor(np.abs(values)/16+.5)).astype('<i2').tobytes()
