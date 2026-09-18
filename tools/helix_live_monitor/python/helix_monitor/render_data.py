"""Pure NumPy presentation transforms; independently testable without Qt."""
from __future__ import annotations

import numpy as np

from .model import Snapshot

MAX_SCATTER_POINTS = 12000


def grid_magnitude(snapshot: Snapshot, symbol: int | None) -> np.ndarray | None:
    if snapshot.grid is None:
        return None
    magnitude = np.abs(snapshot.grid)
    return magnitude.mean(axis=1) if symbol is None else magnitude[:, symbol]


def cfr_view(snapshot: Snapshot, symbol: int) -> np.ndarray | None:
    if snapshot.cfr is None:
        return None
    return snapshot.cfr if snapshot.cfr.ndim == 1 else snapshot.cfr[:, symbol]


def constellation(snapshot: Snapshot) -> np.ndarray:
    values = snapshot.equalized
    if values is None and snapshot.grid is not None:
        values = snapshot.grid.reshape(-1)
    if values is None:
        return np.array([], dtype=np.complex64)
    step = max(1, int(np.ceil(values.size / MAX_SCATTER_POINTS)))
    return values[::step]


def waterfall(snapshots: list[Snapshot], cfr: bool = False) -> tuple[np.ndarray | None, list[int | None]]:
    """Rows are measured-attempt history; retain gaps as NaN, never fill with zero."""
    if not snapshots:
        return None, []
    last = snapshots[-1]
    reference = last.cfr if cfr else last.grid
    if reference is None:
        return None, []
    rows, indices = [], []
    for snapshot in snapshots:
        if cfr and snapshot.cfr_kind != last.cfr_kind:
            array = None  # never combine producer counts and normalized Host CFR
        else:
            array = snapshot.cfr if cfr else snapshot.grid
        if array is None or array.shape[0] != reference.shape[0]:
            row = np.full(reference.shape[0], np.nan, dtype=np.float32)
        else:
            magnitude = np.abs(array)
            row = magnitude.mean(axis=1) if magnitude.ndim == 2 else magnitude
        rows.append(row)
        indices.append(snapshot.index)
    return np.asarray(rows), indices
