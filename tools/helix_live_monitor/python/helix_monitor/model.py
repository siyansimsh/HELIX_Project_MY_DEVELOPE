"""Snapshot contract shared by file sources, history, and rendering."""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Protocol

import numpy as np
from .phase2_interface import TimeDomainWindow

EVIDENCE_BOUNDARY = (
    "Host exported RX data only. NO RX DATA does not locate an ADC, PSS, "
    "packet_sync or OFDM fault; internal stages remain unknown."
)
SUBCARRIERS_PER_PRB = 12  # include/defines.h:82
SYMBOLS_PER_SLOT = 14  # lib/radio_control.cpp:295
GRID_SCALE = 1024.0  # matlab/analyze_runner_split7_2x.m:460
MAX_SUBCARRIERS = 2048  # experiment_runner.cpp n_re validation
MAX_HISTORY = 256


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class GridContract:
    n_re: int
    symbols: int = SYMBOLS_PER_SLOT

    def __post_init__(self) -> None:
        if type(self.n_re) is not int or not 1 <= self.n_re <= MAX_SUBCARRIERS // 12:
            raise ValueError("n_re must be an integer in the current Host range 1..170")
        if self.symbols != SYMBOLS_PER_SLOT:
            raise ValueError("Only the canonical 14-symbol RX7.2x contract is supported")

    @property
    def subcarriers(self) -> int:
        return self.n_re * SUBCARRIERS_PER_PRB

    @property
    def expected_bytes(self) -> int:
        return self.subcarriers * self.symbols * 4

    @classmethod
    def from_manifest(cls, manifest: dict[str, Any]) -> GridContract:
        phy = manifest.get("phy", {})
        if str(phy.get("rx_split", "")).upper() != "SPLIT7_2X":
            raise ValueError("Phase 1 requires phy.rx_split=SPLIT7_2x")
        contract = cls(phy.get("n_re"), phy.get("symbols_per_slot", SYMBOLS_PER_SLOT))
        for name in ("expected_rx_bytes_per_packet", "rx_bytes_per_packet"):
            value = manifest.get("capture", {}).get(name)
            if value is not None and value != contract.expected_bytes:
                raise ValueError(f"capture.{name}={value} conflicts with {contract.expected_bytes}")
        active = phy.get("active_subcarriers")
        if active is not None and active != contract.subcarriers:
            raise ValueError("phy.active_subcarriers conflicts with n_re * 12")
        return contract


@dataclass(frozen=True)
class Snapshot:
    source: str
    index: int | None
    mode: str
    state: str
    observed_utc: str = field(default_factory=utc_now)
    grid: np.ndarray | None = None  # (subcarrier, symbol), complex64
    cfr: np.ndarray | None = None  # (subcarrier,) or (subcarrier, symbol)
    equalized: np.ndarray | None = None
    cfr_kind: str = "N/A"
    constellation_stage: str = "Raw / Pre-equalization constellation (all grid REs)"
    telemetry: dict[str, Any] = field(default_factory=dict)
    errors: tuple[str, ...] = ()
    rx8: TimeDomainWindow | None = None
    rx8_spectrum: np.ndarray | None = None  # peak-normalized relative dB, full-rate FFT

    def record(self) -> dict[str, Any]:
        result = {
            "source": self.source, "packet_index": self.index, "mode": self.mode,
            "state": self.state, "observed_utc": self.observed_utc,
            "grid_shape": list(self.grid.shape) if self.grid is not None else None,
            "cfr_kind": self.cfr_kind, "constellation_stage": self.constellation_stage,
            "telemetry": self.telemetry, "errors": list(self.errors),
            "evidence_boundary": EVIDENCE_BOUNDARY,
        }
        if self.telemetry.get("rx_split") == "SPLIT8":
            result["rx8_samples"] = int(self.rx8.iq.size) if self.rx8 is not None else None
        return result


class SnapshotSource(Protocol):
    """Future adapters publish display snapshots; never use Qt or RF control here."""

    def poll(self) -> list[Snapshot]: ...


class SnapshotRing:
    """Bounded, thread-safe history. Late metadata replaces the same slot in place."""

    def __init__(self, capacity: int = 64):
        if not 1 <= capacity <= MAX_HISTORY:
            raise ValueError(f"history must be 1..{MAX_HISTORY}")
        self.capacity = capacity
        self._items: OrderedDict[tuple[str, int | None], Snapshot] = OrderedDict()
        self._lock = Lock()
        self.revision = 0
        self.evictions = 0

    def publish(self, snapshot: Snapshot) -> None:
        # Freeze arrays before sharing them with the GUI.
        for array in (snapshot.grid, snapshot.cfr, snapshot.equalized, snapshot.rx8_spectrum,
                      snapshot.rx8.iq if snapshot.rx8 is not None else None):
            if array is not None:
                array.flags.writeable = False
        with self._lock:
            key = (snapshot.source, snapshot.index)
            if snapshot.index is not None:
                self._items.pop((snapshot.source, None), None)
            self._items[key] = snapshot
            if snapshot.telemetry.get("rx_split") == "SPLIT8":
                self._items.move_to_end(key)  # explicit RX8 context selection/recovery is current
            while len(self._items) > self.capacity:
                self._items.popitem(last=False)
                self.evictions += 1
            self.revision += 1

    def read(self) -> tuple[int, list[Snapshot], int]:
        with self._lock:
            return self.revision, list(self._items.values()), self.evictions
