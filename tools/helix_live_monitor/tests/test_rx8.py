"""Saved RX8 evidence and GUI/watch integration; all fixtures are explicit REPLAY."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
TOOL = Path(__file__).resolve().parents[1]
REPO = TOOL.parents[1]
sys.path.insert(0, str(TOOL / "python"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import numpy as np
from helix_monitor.canonical import sha256
from helix_monitor.model import SnapshotRing
from helix_monitor.rx8 import RX8Readers, RX8Parser, RX8ContextSource
from helix_monitor.sources import FileSource, Producer

SAVED = REPO / "results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001"
PLOT = REPO / "research/exact4900_candidate_fix/build_abr_cc_successor/reports/rx8_first_live_iq_visualization_001/PLOT_RECEIPT.json"


def load(path):
    return json.loads(path.read_text())


def put(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2) + "\n")


def replay_fixture(destination):
    """Isolated copy, no launcher, no authority/claim, no new RF evidence."""
    shutil.copytree(SAVED, destination, ignore=shutil.ignore_patterns("SESSION_AUTHORIZATION.json", "RUN_CLAIM.json", "*.sh"))
    binding = load(destination / "RUN_BINDING.json")
    old = str(SAVED)
    binding = json.loads(json.dumps(binding).replace(old, str(destination)))
    binding.update(run_id=destination.name, evidence_run_id=destination.name,
                   output_root=str(destination), evidence_output_root=str(destination), offline=True,
                   evidence_offline=True, fixture_kind="REPLAY_SAVED_RX8_NOT_NEW_RF",
                   original_capture_run_id=SAVED.name)
    put(destination / "RUN_BINDING.json", binding)
    manifest = load(destination / "engine/manifest.json")
    manifest.update(dry_run=True, result_dir=str(destination / "engine"))
    manifest["control"]["replicate_id"] = destination.name
    for name in ("manifest.json", "engine_manifest.json"):
        put(destination / "engine" / name, manifest)
    result = load(destination / "RUN_RESULT.json")
    result.update(run_id=destination.name, output_root=str(destination), offline=True,
                  source_attempt_id=destination.name, source_output_root=str(destination),
                  eligible_for_live_result=False, evidence_kind="REPLAY_SAVED_RX8_NOT_NEW_RF",
                  actual_processes=0, actual_TX=0, actual_triggerRX=0, actual_triggerTX=0,
                  actual_board_commands=0, acquisition_state="OFFLINE_REPLAY_NO_ACQUISITION")
    put(destination / "RUN_RESULT.json", result)
    observer = load(destination / "observability/PCAP_OBSERVER.json")
    observer = json.loads(json.dumps(observer).replace(old, str(destination)))
    observer.update(run_id=destination.name, offline=True, actual_pid=None)
    put(destination / "observability/PCAP_OBSERVER.json", observer)
    visibility = load(destination / "RX8_VISIBILITY.json")
    visibility = json.loads(json.dumps(visibility).replace(old, str(destination)))
    visibility.update(run_id=destination.name, evidence_kind="REPLAY_SAVED_RX8_NOT_NEW_RF")
    put(destination / "RX8_VISIBILITY.json", visibility)
    put(destination / "MONITOR_REPLAY_FIXTURE.json", {
        "kind": "REPLAY_SAVED_RX8_NOT_NEW_RF", "source": str(SAVED),
        "raw_sha256": sha256(SAVED / "engine/raw/Packet_0.bin"),
        "new_RF_transactions": 0, "live_execution_authorized": False,
        "note": "Historical capture timestamps/PCAP/ledger are copied evidence, not new transmissions."})
    return destination


def no_data_fixture(root):
    raw = root / "engine/raw/Packet_0.bin"
    raw.unlink()
    b = load(root / "RUN_BINDING.json")
    pcap = Path(b["pcap_path"])
    pcap.write_bytes(pcap.read_bytes()[:24])  # empty classic PCAP, offline error fixture only
    observer = load(root / "observability/PCAP_OBSERVER.json")
    observer["pcap_sha256"] = sha256(pcap)
    put(root / "observability/PCAP_OBSERVER.json", observer)
    result = load(root / "RUN_RESULT.json")
    result.update(classification="TRANSPORT_FAIL", reason="timeout_no_data", visibility=None, markers=None)
    result["transport"].update(bytes=0, datagrams=0, lengths=[], complete=False,
                               pcap_equals_raw=False, full_attempt_shape_ok=False, raw_sha256=None)
    put(root / "RUN_RESULT.json", result)
    transport = load(Path(b["transport_path"]))
    transport["receive"].update(status="timeout_no_data", received_bytes=0, observed_datagram_count=0)
    transport["datagrams"] = []
    put(Path(b["transport_path"]), transport)
    manifest = load(root / "engine/manifest.json")
    manifest["capture"]["received_packets"] = 0
    for name in ("manifest.json", "engine_manifest.json"):
        put(root / "engine" / name, manifest)


class RX8Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readers = RX8Readers()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=TOOL / "output", prefix="rx8_test_")
        self.root = Path(self.temp.name)
        self.run = replay_fixture(self.root / "REPLAY_A")

    def tearDown(self):
        self.temp.cleanup()

    def parser(self, root=None):
        return RX8Parser(root or self.run, self.readers)

    def test_real_capture_matches_plot_receipt_and_spectrum(self):
        expected = load(PLOT)
        with patch.object(socket, "socket", side_effect=AssertionError("No socket permitted")):
            snapshot = self.parser(SAVED).parse()
        self.assertEqual(snapshot.state, "RX8_CAPTURE_CONTRACT_PASS", snapshot.errors)
        self.assertEqual(snapshot.telemetry["metrics"], expected["metrics"])
        self.assertEqual(snapshot.telemetry["markers"], expected["markers_from_sealed_visibility"])
        self.assertEqual(snapshot.rx8.iq.size, 30944)
        self.assertEqual(snapshot.rx8.sample_rate_hz, 61440000)
        self.assertFalse(snapshot.rx8.iq.flags.writeable)
        values = np.abs(np.fft.fftshift(np.fft.fft(snapshot.rx8.iq[:16384] * np.hanning(16384))))
        np.testing.assert_array_equal(snapshot.rx8_spectrum, 20 * np.log10(np.maximum(values / values.max(), 1e-6)))

    def test_unfinished_raw_and_incomplete_observer_never_complete(self):
        result = self.run / "RUN_RESULT.json"
        saved = result.read_bytes()
        result.unlink()
        snapshot = self.parser().parse()
        self.assertEqual(snapshot.telemetry["lifecycle_state"], "PARTIAL")
        self.assertIsNone(snapshot.rx8)
        result.write_bytes(saved)
        observer = self.run / "observability/PCAP_OBSERVER.json"
        doc = load(observer); doc["capture_complete"] = False; put(observer, doc)
        snapshot = self.parser().parse()
        self.assertEqual(snapshot.state, "HARNESS_EVIDENCE_ERROR")
        self.assertIsNone(snapshot.rx8)

    def test_missing_identity_changed_raw_and_short_long_data_are_errors(self):
        raw = self.run / "engine/raw/Packet_0.bin"
        original = raw.read_bytes()
        for data in (b"", original[:-1], original + b"12345678", b"x" * len(original)):
            raw.write_bytes(data)
            snapshot = self.parser().parse()
            self.assertIn(snapshot.telemetry["lifecycle_state"], ("ERROR", "PARTIAL"))
            self.assertIsNone(snapshot.rx8)
            self.assertIsNone(snapshot.telemetry["metrics"])
        raw.unlink()
        self.assertEqual(self.parser().parse().state, "HARNESS_EVIDENCE_ERROR")
        raw.write_bytes(original)
        binding = load(self.run / "RUN_BINDING.json")
        binding["identity_receipt_sha256"] = "0" * 64
        put(self.run / "RUN_BINDING.json", binding)
        self.assertEqual(self.parser().parse().state, "HARNESS_IDENTITY_ERROR")

    def test_extra_data_after_receiver_complete_is_rejected(self):
        b = load(self.run / "RUN_BINDING.json")
        pcap = Path(b["pcap_path"])
        # Append the final captured packet again (not a second socket/receiver).
        import struct
        content = pcap.read_bytes(); offset = 24; last = None
        while offset < len(content):
            length = struct.unpack_from("<IIII", content, offset)[2]
            last = content[offset:offset + 16 + length]
            offset += 16 + length
        # The final packet can be cleanup control; choose a known RX data record instead.
        offset = 24; selected = None
        while offset < len(content):
            length = struct.unpack_from("<IIII", content, offset)[2]
            record = content[offset:offset + 16 + length]
            if length == 938:  # Ethernet + IPv4 + UDP + final 896-byte RX payload
                selected = record
            offset += 16 + length
        self.assertIsNotNone(selected)
        pcap.write_bytes(content + selected)
        observer = load(self.run / "observability/PCAP_OBSERVER.json")
        observer["pcap_sha256"] = sha256(pcap); put(self.run / "observability/PCAP_OBSERVER.json", observer)
        snapshot = self.parser().parse()
        self.assertEqual(snapshot.state, "HARNESS_EVIDENCE_ERROR")  # saved PASS receipt now contradicts complete PCAP
        self.assertIsNone(snapshot.rx8)

    def test_context_watch_completion_no_data_and_identity_error(self):
        contexts = self.root / "contexts.json"
        put(contexts, {"run_contexts": [str(self.run / "RUN_BINDING.json")]})
        source = RX8ContextSource(contexts, self.readers, 4)
        self.assertEqual(source.poll()[0].telemetry["lifecycle_state"], "WAITING")
        self.assertEqual(source.poll(), [])
        self.assertIsNotNone(source.poll()[0].rx8)
        second = replay_fixture(self.root / "REPLAY_B")
        final = second / "RUN_RESULT.json"; saved = final.read_bytes(); final.unlink()
        put(contexts, {"run_contexts": [str(self.run / "RUN_BINDING.json"), str(second / "RUN_BINDING.json")]})
        self.assertIsNone(source.poll()[0].rx8)
        source.poll()
        self.assertEqual(source.poll()[0].telemetry["lifecycle_state"], "PARTIAL")
        final.write_bytes(saved)
        self.assertEqual(source.poll(), [])
        completed = source.poll()[0]
        self.assertEqual(completed.telemetry["run_id"], "REPLAY_B")
        self.assertIsNotNone(completed.rx8)
        self.assertIn("REPLAY", completed.mode)
        no_data_fixture(second)
        source.poll(); snapshot = source.poll()[0]
        self.assertEqual(snapshot.state, "timeout_no_data")
        self.assertIsNone(snapshot.rx8)
        self.assertIsNone(snapshot.telemetry["metrics"])
        result = load(final); result["run_id"] = "WRONG"; put(final, result)
        source.poll(); snapshot = source.poll()[0]
        self.assertEqual(snapshot.state, "HARNESS_IDENTITY_ERROR")
        self.assertIsNone(snapshot.rx8)

    def test_unknown_sample_rate_is_not_guessed(self):
        binding = load(self.run / "RUN_BINDING.json")
        binding["plan_sha256"] = "unknown"
        self.assertEqual(self.readers.rate(binding, {})[0], None)

    def test_missing_completion_receipt_and_wrong_split_or_priming(self):
        for name in ("engine/transport/Packet_0_transport.json", "RX8_VISIBILITY.json",
                     "VISIBILITY_STATUS.json", "observability/runner_exit_code.txt"):
            path = self.run / name; original = path.read_bytes(); path.unlink()
            snapshot = self.parser().parse()
            self.assertEqual(snapshot.state, "HARNESS_EVIDENCE_ERROR", name)
            self.assertIsNone(snapshot.rx8)
            path.write_bytes(original)
        path = self.run / "engine/transport/Packet_0_transport.json"
        receipt = load(path); receipt["packet_role"] = "priming"; put(path, receipt)
        self.assertEqual(self.parser().parse().state, "HARNESS_SPLIT_CONTRACT_ERROR")
        binding = load(self.run / "RUN_BINDING.json")
        for split in ("RX7.3", "RX6"):
            binding["raw_split_label"] = split; put(self.run / "RUN_BINDING.json", binding)
            self.assertEqual(self.parser().parse().state, "HARNESS_SPLIT_CONTRACT_ERROR")

    def test_file_worker_forbids_socket_and_counts_distinct_runs(self):
        no_data_fixture(self.run)
        other = replay_fixture(self.root / "REPLAY_TIMEOUT_B"); no_data_fixture(other)
        snapshots = [self.parser(p).parse() for p in (self.run, other)]
        class TwoEvents:
            done = True
            def poll(self): return snapshots
        ring = SnapshotRing(1)
        worker = Producer(TwoEvents(), ring, lambda _: None, 0)
        with patch.object(socket, "socket", side_effect=AssertionError("No socket permitted")):
            worker.run()
        self.assertIsNone(worker.error)
        self.assertEqual(worker.timeout_count, 2)
        self.assertEqual(ring.read()[2], 1)

    def test_context_error_recovery_makes_selected_run_current(self):
        contexts = self.root / "contexts.json"
        valid = {"run_contexts": [str(self.run / "RUN_BINDING.json")]}
        put(contexts, valid)
        source = RX8ContextSource(contexts, self.readers, 4)
        ring = SnapshotRing(4)
        def poll():
            for snapshot in source.poll():
                ring.publish(snapshot)
        for _ in range(3): poll()
        self.assertIsNotNone(ring.read()[1][-1].rx8)
        contexts.write_text("malformed")
        poll()
        self.assertIsNone(ring.read()[1][-1].rx8)
        put(contexts, valid)
        for _ in range(3): poll()
        self.assertEqual(ring.read()[1][-1].telemetry["run_id"], "REPLAY_A")
        self.assertIsNotNone(ring.read()[1][-1].rx8)

    def test_auto_dispatch_does_not_break_partial_rx72_manifest_startup(self):
        import subprocess
        run = self.root / "RX72_PARTIAL_MANIFEST"
        run.mkdir(); (run / "manifest.json").write_text("{")
        completed = subprocess.run([sys.executable, "-B", str(TOOL / "python/live_monitor.py"),
                                    "--replay", str(run), "--headless", "--fast"],
                                   capture_output=True, text=True, timeout=10)
        self.assertEqual(completed.returncode, 0, completed.stderr)


@unittest.skipUnless(importlib.util.find_spec("pyqtgraph"), "Qt dependencies unavailable")
class RX8GuiTests(unittest.TestCase):
    setUp = RX8Tests.setUp
    tearDown = RX8Tests.tearDown
    parser = RX8Tests.parser

    @classmethod
    def setUpClass(cls):
        cls.readers = RX8Readers()
        import pyqtgraph as pg
        cls.app = pg.mkQApp("RX8 offline tests")

    def test_gui_units_stale_history_and_error_clear(self):
        from helix_monitor.gui import MonitorWindow
        from helix_monitor.sources import synthetic_snapshot, SyntheticSource
        ring = SnapshotRing(4)
        producer = Producer(SyntheticSource(), ring, lambda _: None, 0.1)
        window = MonitorWindow(ring, producer, 20, self.root, False, False)
        window.timer.stop()
        try:
            captured = self.parser().parse()
            ring.publish(captured); window.update_view()
            self.assertEqual(window.view_stack.currentIndex(), 1)
            self.assertIn("30944", window.telemetry.toPlainText())
            self.assertIn(captured.telemetry["raw_sha256"], window.telemetry.toPlainText())
            view = window.rx8_view
            np.testing.assert_array_equal(view.curves[0][0].getData()[1], captured.rx8.iq.real)
            view.time_units.setCurrentIndex(1); view.frequency_units.setCurrentIndex(1)
            self.assertAlmostEqual(view.curves[0][0].getData()[0][-1], 30943 / 61.44)
            self.assertAlmostEqual(view.spectrum.getData()[0][0], -30.72)
            np.testing.assert_array_equal(view.spectrum.getData()[1], captured.rx8_spectrum)
            second = replay_fixture(self.root / "REPLAY_NO_DATA"); no_data_fixture(second)
            ring.publish(self.parser(second).parse()); window.update_view()
            self.assertIn("NO DATA", window.banner.text())
            self.assertEqual(len(view.curves[0][0].getData()[0] or []), 0)
            self.assertIsNone(view.snapshot.rx8)
            window.history_offset.setValue(1); window.update_view()
            self.assertIn("HISTORY / STALE", window.banner.text())
            self.assertIsNotNone(view.snapshot.rx8)
            window.history_offset.setValue(0)
            (second / "RUN_BINDING.json").write_text("bad json")
            ring.publish(self.parser(second).parse()); window.update_view()
            self.assertIn("ERROR", window.banner.text())
            self.assertIsNone(view.snapshot.rx8)
            ring.publish(synthetic_snapshot(10, 1)); window.update_view()
            self.assertEqual(window.view_stack.currentIndex(), 0)
            self.assertIsNotNone(window.grid_image.image)
            self.assertFalse(window.failed)
        finally:
            window.close()
