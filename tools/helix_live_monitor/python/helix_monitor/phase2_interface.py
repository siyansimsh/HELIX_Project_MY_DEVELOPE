"""RX8 finite captured window; no acquisition or hardware control."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np


@dataclass(frozen=True)
class TimeDomainWindow:
    iq: np.ndarray
    sample_rate_hz: float | None
    first_sample_index: int | None
    source_provenance: str
    hardware_timestamp: str | None
    discontinuity: bool
    decimation_factor: int


class RX8WindowSource(Protocol):
    def latest_window(self) -> TimeDomainWindow | None:
        """Immutable bounded window from saved, completed capture evidence."""
        ...
