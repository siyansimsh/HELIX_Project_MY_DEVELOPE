#!/usr/bin/env python3
"""Offline progressive RX8 file publication through the real worker and Qt view."""
import argparse
import json
import os
from pathlib import Path
import socket
import sys
import time
from unittest.mock import patch

sys.dont_write_bytecode = True
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
TOOL = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TOOL / "python"), str(TOOL / "tests")]
from test_rx8 import replay_fixture, no_data_fixture, load, put
from helix_monitor.rx8 import RX8Readers, RX8ContextSource
from helix_monitor.model import SnapshotRing
from helix_monitor.sources import Producer
from helix_monitor.gui import MonitorWindow
import pyqtgraph as pg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New isolated validation directory; refuses overwrite")
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    contexts = out / "contexts.json"
    selected = []
    def select(run):
        selected.append(str(run / "RUN_BINDING.json"))
        # Atomic file-list publication; actual capture files still use FileSource stability checks.
        put(out / "contexts.next.json", {"run_contexts": selected})
        (out / "contexts.next.json").replace(contexts)

    first = replay_fixture(out / "REPLAY_A")
    select(first)
    app = pg.mkQApp("RX8 offline watcher validation")
    ring = SnapshotRing(8)
    events = []
    with (out / "WATCH_EVENTS.jsonl").open("w", buffering=1) as stream:
        def record(snapshot):
            events.append(snapshot.record())
            stream.write(json.dumps(snapshot.record(), allow_nan=False) + "\n")
        worker = Producer(RX8ContextSource(contexts, RX8Readers(), 8), ring, record, 0.03)
        window = MonitorWindow(ring, worker, 20, out, False, False)
        window.show()
        def await_state(run, state):
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                app.processEvents()
                window.update_view()
                if worker.error or window.failed:
                    raise AssertionError(worker.error or "GUI failure")
                snapshots = ring.read()[1]
                if snapshots and snapshots[-1].telemetry.get("run_id") == run.name and snapshots[-1].state == state:
                    return snapshots[-1]
                worker.finished.wait(0.01)
            raise AssertionError(f"Missing offline event: {run.name} {state}")
        def save(name):
            app.processEvents()
            assert window.grab().save(str(out / name))
        try:
            with patch.object(socket, "socket", side_effect=AssertionError("Offline monitor must not open sockets")):
                worker.start()
                assert await_state(first, "RX8_CAPTURE_CONTRACT_PASS").rx8 is not None
                second = replay_fixture(out / "REPLAY_B")
                final = second / "RUN_RESULT.json"
                sealed = final.read_bytes(); final.unlink()
                select(second)
                pending = await_state(second, "waiting_for_completed_attempt_receipts")
                assert pending.rx8 is None and pending.telemetry["lifecycle_state"] == "PARTIAL"
                final.write_bytes(sealed)
                complete = await_state(second, "RX8_CAPTURE_CONTRACT_PASS")
                assert complete.rx8.iq.size == 30944
                window.rx8_view.time_units.setCurrentIndex(1)
                window.rx8_view.frequency_units.setCurrentIndex(1)
                save("WATCH_COMPLETE_US_MHZ.png")
                third = replay_fixture(out / "REPLAY_NO_DATA")
                no_data_fixture(third); select(third)
                no_data = await_state(third, "timeout_no_data")
                assert no_data.rx8 is None and no_data.telemetry["metrics"] is None
                assert window.rx8_view.snapshot.rx8 is None
                save("WATCH_NO_DATA.png")
                fourth = replay_fixture(out / "REPLAY_IDENTITY_ERROR")
                binding = load(fourth / "RUN_BINDING.json")
                binding["identity_receipt_sha256"] = "0" * 64
                put(fourth / "RUN_BINDING.json", binding); select(fourth)
                error = await_state(fourth, "HARNESS_IDENTITY_ERROR")
                assert error.rx8 is None and window.rx8_view.snapshot.rx8 is None
                save("WATCH_IDENTITY_ERROR.png")
                window.history_offset.setValue(2); window.update_view()
                assert "HISTORY / STALE" in window.banner.text()
                assert window.rx8_view.snapshot.rx8 is not None
                save("WATCH_HISTORY_STALE.png")
        finally:
            worker.stop_event.set()
            worker.join(timeout=5)
            window.close()
        assert not worker.is_alive() and not worker.error
    put(out / "WATCH_RESULT.json", {
        "status": "RX8_WATCH_OFFLINE_PASS", "events": len(events), "new_RF_transactions": 0,
        "socket_creation_forbidden_during_worker_and_GUI_updates": True,
        "source_kind": "REPLAY_SAVED_RX8_NOT_NEW_RF",
        "verified": ["distinct run contexts refresh", "complete raw waits for final receipts",
                     "completion updates actual GUI", "sample/us and cycles/sample/MHz axes",
                     "no-data clears plots and metrics", "identity error clears plots",
                     "retained prior capture explicitly HISTORY / STALE"]})
    print(out / "WATCH_RESULT.json")


if __name__ == "__main__":
    main()
