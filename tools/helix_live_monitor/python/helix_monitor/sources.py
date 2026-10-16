"""File producers and deterministic rendering-only synthetic snapshots."""
from __future__ import annotations

import logging
import re
from collections import OrderedDict
from dataclasses import replace
from pathlib import Path
from threading import Event, Thread
from typing import Callable

import numpy as np

from .model import GridContract, Snapshot, SnapshotRing, SnapshotSource
from .parser import CaptureParser, RUN_NAME, signature

PACKET_NAME = re.compile(r"Packet_(\d+)(?:_transport\.json|\.bin)$")


def packet_indices(root: Path) -> list[int]:
    indices = set()
    for directory, pattern in (("raw", "Packet_*.bin"), ("transport", "Packet_*_transport.json")):
        for path in (root / directory).glob(pattern):
            match = PACKET_NAME.fullmatch(path.name)
            if match:
                indices.add(int(match.group(1)))
    return sorted(indices)


class FileSource:
    """Watch the newest bounded window; replay every measured attempt in order."""

    def __init__(self, parser: CaptureParser, watch: bool, history: int):
        self.parser, self.watch = parser, watch
        self.window = max(128, history)
        self._candidate: dict[int | None, tuple] = {}
        self._published: dict[int | None, tuple] = {}
        self._replay_indices = packet_indices(parser.capture_root) if not watch else []
        self._cursor = 0
        self.done = False
        self.skipped_existing_display_slots = 0

    def _parse(self, index: int | None) -> Snapshot:
        try:
            return self.parser.parse(index)
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            return Snapshot(str(self.parser.root), index, self.parser.mode,
                            "artifact_read_error", errors=(str(exc),))

    def poll(self) -> list[Snapshot]:
        if self.done:
            return []
        if not self.watch:
            indices = self._replay_indices or [None]
            snapshot = self._parse(indices[self._cursor])
            self._cursor += 1
            self.done = self._cursor >= len(indices)
            return [snapshot]
        all_indices = packet_indices(self.parser.capture_root)
        self.skipped_existing_display_slots = max(0, len(all_indices) - self.window)
        indices = all_indices[-self.window:] or [None]
        selected = set(indices)
        self._candidate = {k: v for k, v in self._candidate.items() if k in selected}
        self._published = {k: v for k, v in self._published.items() if k in selected}
        snapshots = []
        for index in indices:
            paths = self.parser.paths(index) if index is not None or getattr(self.parser, "context_based", False) else [self.parser.root / "manifest.json"]
            current = tuple(signature(path) for path in paths)
            if self._candidate.get(index) != current:
                self._candidate[index] = current
                continue  # one complete polling interval of unchanged sizes/mtimes
            if self._published.get(index) == current:
                continue
            snapshot = self._parse(index)
            snapshots.append(snapshot)
            if snapshot.state != "files_changing":
                self._published[index] = current
        return snapshots


def canonical_run_dirs(root: Path) -> list[Path]:
    """Return only direct ``run_N`` children, ordered by numeric run index."""
    if not root.is_dir():
        return []
    runs = []
    for child in root.iterdir():
        match = RUN_NAME.fullmatch(child.name)
        if match and child.is_dir():
            runs.append((int(match.group(1)), child))
    return [path for _, path in sorted(runs)]


class CampaignReplaySource:
    """Replay each direct canonical run without recursive or mtime selection."""

    def __init__(self, root: Path, readers, supplied_contract: dict | None, history: int):
        self.root = root.resolve()
        self.runs = canonical_run_dirs(self.root)
        if not self.runs:
            raise ValueError(f"No direct run_N directories found in campaign root: {root}")
        self.readers, self.supplied_contract, self.history = readers, supplied_contract, history
        self.cursor = 0
        self.current = self._source(self.runs[0])
        self.done = False

    def _source(self, run: Path) -> FileSource:
        parser = CaptureParser(run, self.readers, "OFFLINE CAMPAIGN REPLAY", self.supplied_contract)
        return FileSource(parser, False, self.history)

    def poll(self) -> list[Snapshot]:
        while not self.done:
            snapshots = self.current.poll()
            if snapshots:
                if self.current.done and self.cursor == len(self.runs) - 1:
                    self.done = True
                return snapshots
            if not self.current.done:
                return []
            self.cursor += 1
            if self.cursor >= len(self.runs):
                self.done = True
                return []
            self.current = self._source(self.runs[self.cursor])
        return []


class FollowLatestSource:
    """Watch the highest numeric direct ``run_N`` directory as it appears."""

    def __init__(self, root: Path, readers, supplied_contract: dict | None, history: int):
        self.root = root.resolve()
        self.readers, self.supplied_contract, self.history = readers, supplied_contract, history
        self.current_run: Path | None = None
        self.current: FileSource | None = None
        self.waiting = FileSource(
            CaptureParser(self.root / "run_000000", readers, "FOLLOW LATEST (read-only files)",
                          supplied_contract), True, history)
        self.done = False

    def poll(self) -> list[Snapshot]:
        runs = canonical_run_dirs(self.root)
        latest = runs[-1] if runs else None
        if latest != self.current_run:
            self.current_run = latest
            self.current = None if latest is None else FileSource(
                CaptureParser(latest, self.readers, "FOLLOW LATEST (read-only files)",
                              self.supplied_contract), True, self.history)
        return (self.current or self.waiting).poll()


def synthetic_snapshot(index: int, n_re: int = 145) -> Snapshot:
    """Known QPSK, smooth complex channel; does NOT exercise the file parser."""
    contract = GridContract(n_re)
    rng = np.random.default_rng(609 + index)
    qpsk = ((2 * rng.integers(0, 2, (contract.subcarriers, contract.symbols)) - 1)
            + 1j * (2 * rng.integers(0, 2, (contract.subcarriers, contract.symbols)) - 1)) / np.sqrt(2)
    k = np.arange(contract.subcarriers)
    channel = ((1 + 0.25 * np.cos(2 * np.pi * k / contract.subcarriers))
               * np.exp(1j * (4 * np.pi * k / contract.subcarriers + index * 0.05)))
    return Snapshot("synthetic://rendering-only", index, "SYNTHETIC DATA", "synthetic_complete",
                    grid=(qpsk * channel[:, None]).astype(np.complex64),
                    cfr=channel.astype(np.complex64), equalized=qpsk.reshape(-1).astype(np.complex64),
                    cfr_kind="Synthetic known CFR (unit amplitude scale)",
                    constellation_stage="SYNTHETIC known QPSK (not captured or decoded)",
                    telemetry={"rf_carrier_mhz_recorded": 4900, "bw_mode": "BW_MODE_LOW",
                               "scs_khz_from_bw": 30, "n_re": n_re,
                               "active_subcarriers": contract.subcarriers,
                               "rx_split": "SPLIT7_2x", "tx_split": "SPLIT7_2x",
                               "modulation": "QPSK", "code_rate": "490/1024",
                               "expected_bytes": contract.expected_bytes,
                               "received_bytes": contract.expected_bytes,
                               "datagram_count": 12 if n_re == 145 else None,
                               "expected_datagrams": 12 if n_re == 145 else None,
                               "packet_complete": True, "no_rx_data": False,
                               "lifecycle_state": "COMPLETE",
                               "processing_stage": "SYNTHETIC RENDERING",
                               "decoder_artifact_state": "SYNTHETIC",
                               "last_data_monotonic_ns": None,
                               "cfo_hz": 0.0, "snr_star_db_unit_signal": None,
                               "signal_power_producer_units": None, "noise_power_producer_units": None,
                               "provenance": "ALL VALUES SYNTHETIC; no receiver, no RF"})


class SyntheticSource:
    def __init__(self) -> None:
        self.index = 0
        self.done = False

    def poll(self) -> list[Snapshot]:
        snapshot = synthetic_snapshot(self.index)
        self.index += 1
        return [snapshot]


class Producer(Thread):
    """Parser/logging worker independent from the Qt timer and existing capture."""

    def __init__(self, source: SnapshotSource, ring: SnapshotRing,
                 record: Callable[[Snapshot], None], interval: float, frames: int = 0):
        super().__init__(name="helix-file-observer", daemon=True)
        self.source, self.ring, self.record = source, ring, record
        self.interval, self.frames = interval, frames
        self.stop_event, self.finished = Event(), Event()
        self.error: str | None = None
        self.emitted = 0
        self.timeout_count = self.malformed_count = 0
        self._counted: OrderedDict[tuple[str, int | None], tuple[bool, bool]] = OrderedDict()

    def run(self) -> None:
        try:
            while not self.stop_event.is_set():
                for snapshot in self.source.poll():
                    key = (snapshot.source, snapshot.index)
                    was_timeout, was_bad = self._counted.get(key, (False, False))
                    is_timeout = str(snapshot.telemetry.get("transport_status", snapshot.state)).startswith("timeout")
                    is_bad = bool(snapshot.errors) and snapshot.state != "files_changing"
                    self.timeout_count += int(is_timeout and not was_timeout)
                    self.malformed_count += int(is_bad and not was_bad)
                    self._counted[key] = (was_timeout or is_timeout, was_bad or is_bad)
                    while len(self._counted) > 256:
                        self._counted.popitem(last=False)
                    snapshot = replace(snapshot, telemetry={**snapshot.telemetry,
                        "monitor_observed_timeout_attempts": self.timeout_count,
                        "monitor_observed_malformed_attempts": self.malformed_count})
                    self.ring.publish(snapshot)
                    self.record(snapshot)
                    self.emitted += 1
                    if self.frames and self.emitted >= self.frames:
                        return
                if self.source.done:
                    return
                self.stop_event.wait(self.interval)
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            logging.exception("Monitor producer stopped")
        finally:
            self.finished.set()
