from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import numpy as np

from fixture_factory import fixture, numeric_mat, pack_quad, write_json
from helix_monitor.canonical import CanonicalReaders, sha256
from helix_monitor.model import GridContract, Snapshot, SnapshotRing
from helix_monitor.parser import CaptureParser, read_json
from helix_monitor.render_data import cfr_view, constellation, grid_magnitude, waterfall
from helix_monitor.sources import (CampaignReplaySource, FileSource, FollowLatestSource,
                                   Producer, synthetic_snapshot)


class MonitorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readers = CanonicalReaders()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / "output", prefix="unittest_")
        self.root = Path(self.temp.name)
        self.expected = fixture(self.root)
        self.parser = CaptureParser(self.root, self.readers, "OFFLINE REPLAY")

    def tearDown(self):
        self.temp.cleanup()

    def mutate_manifest(self, callback):
        path = self.root / "manifest.json"
        manifest = read_json(path)
        callback(manifest)
        write_json(path, manifest)

    def test_exact_byte_contract_and_dimensions(self):
        self.assertEqual(GridContract(145).expected_bytes, 97440)
        self.assertEqual(GridContract(145).subcarriers, 1740)
        self.assertEqual(self.parser.parse(0).grid.shape, (12, 14))
        for n_re in (0, 171, 1.5, True):
            with self.assertRaises(ValueError):
                GridContract(n_re)

    def test_signed_quad_unpack_scaling_and_order(self):
        snapshot = self.parser.parse(0)
        np.testing.assert_array_equal(snapshot.grid, self.expected.astype(np.complex64))
        self.assertNotEqual(snapshot.grid[0, 1], snapshot.grid[1, 0])
        path = self.root / "limits.bin"
        path.write_bytes(np.array([-32768, 32767, -1, 2], dtype="<i2").tobytes())
        np.testing.assert_array_equal(self.readers.complex_samples(path, 8), [-32768-1j, 32767+2j])

    def test_wrong_manifest_bytes_and_split(self):
        self.mutate_manifest(lambda m: m["capture"].update(expected_rx_bytes_per_packet=1))
        self.assertEqual(self.parser.parse(0).state, "invalid_manifest")
        self.mutate_manifest(lambda m: m["phy"].update(rx_split="SPLIT8"))
        self.assertEqual(self.parser.parse(0).state, "invalid_manifest")

    def test_malformed_and_incomplete_lengths(self):
        path = self.root / "raw/Packet_0.bin"
        for data, state in [(b"x", "malformed_packet"), (b"\0" * 16, "incomplete_packet"),
                            (b"\0" * 680, "malformed_packet"), (b"", "incomplete_packet")]:
            path.write_bytes(data)
            snapshot = self.parser.parse(0)
            self.assertEqual(snapshot.state, state)
            self.assertIsNone(snapshot.grid)

    def test_missing_side_info_keeps_grid(self):
        snapshot = self.parser.parse(0)
        self.assertIsNotNone(snapshot.grid)
        self.assertIsNone(snapshot.cfr)
        self.assertIsNone(snapshot.equalized)
        self.assertIn("Pre-equalization", snapshot.constellation_stage)
        self.assertIsNone(snapshot.telemetry["cfo_hz"])

    def test_ce_raw_producer_units(self):
        values = np.arange(12) * 100 + 1j * np.arange(12)[::-1]
        (self.root / "metadata/Channel_Est_0.bin").write_bytes(pack_quad(values))
        snapshot = self.parser.parse(0)
        np.testing.assert_array_equal(snapshot.cfr, values)
        self.assertIn("producer counts", snapshot.cfr_kind)
        (self.root / "metadata/Channel_Est_0.bin").write_bytes(b"bad")
        snapshot = self.parser.parse(0)
        self.assertIsNone(snapshot.cfr)
        self.assertIsNotNone(snapshot.grid)
        self.assertTrue(snapshot.errors)

    def add_channel_product(self):
        path = self.root / "analysis/split7_2x/channel/Packet_0_channel.mat"
        channel = (np.arange(168).reshape(12, 14) + 1j).astype(np.complex64)
        numeric_mat(path, {"packet_index": np.array(0), "estChannelGrid": channel,
                          "equalizedPDSCH": np.array([1+1j, 1-1j]),
                          "noiseVariance": np.array(0.01), "snrDbUnitSignalAssumption": np.array(20.0)})
        write_json(self.root / "analysis/split7_2x/summary.json", {
            "configuration": {"n_re": 1, "active_subcarriers": 12, "symbols_per_slot": 14,
                              "grid_scaling": 1024, "expected_grid_bytes": 672},
            "packets": [{"packet_index": 0, "status": "decoded",
                         "raw_sha256": sha256(self.root / "raw/Packet_0.bin"),
                         "channel_product": str(path.relative_to(self.root))}]})
        return channel

    def test_canonical_mat_cfr_and_equalized(self):
        channel = self.add_channel_product()
        snapshot = self.parser.parse(0)
        np.testing.assert_array_equal(snapshot.cfr, channel)
        np.testing.assert_array_equal(snapshot.equalized, [1+1j, 1-1j])
        self.assertIn("Equalized PDSCH", snapshot.constellation_stage)
        self.assertEqual(snapshot.telemetry["snr_star_db_unit_signal"], 20)

    def test_reject_stale_analysis_hash(self):
        self.add_channel_product()
        path = self.root / "raw/Packet_0.bin"
        path.write_bytes(b"\0" * 672)
        snapshot = self.parser.parse(0)
        self.assertIsNone(snapshot.equalized)
        self.assertIsNone(snapshot.cfr)
        self.assertTrue(any("SHA-256" in e for e in snapshot.errors))

    def test_malformed_mat_is_optional_error(self):
        self.add_channel_product()
        (self.root / "analysis/split7_2x/channel/Packet_0_channel.mat").write_bytes(b"not MAT")
        snapshot = self.parser.parse(0)
        self.assertIsNotNone(snapshot.grid)
        self.assertTrue(snapshot.errors)

    def test_scalar_pairing_and_bw_low_cfo_boundary(self):
        def enable(m):
            m["metadata_flags"].update(energy=True, cfo=True)
            m["measurements"] = {"signal_power": [2], "noise_power": [0.1], "cfo_hz": [800]}
        self.mutate_manifest(enable)
        telem = self.parser.parse(0).telemetry
        self.assertEqual(telem["signal_power_producer_units"], 2)
        self.assertEqual(telem["cfo_recorded_host_hz"], 800)
        self.assertIsNone(telem["cfo_hz"])
        self.assertIsNone(telem["snr_star_db_unit_signal"])
        self.mutate_manifest(lambda m: m["phy"].update(bandwidth_mode="BW_MODE_HIGH"))
        self.assertEqual(self.parser.parse(0).telemetry["cfo_hz"], 800)
        self.mutate_manifest(lambda m: m["capture"].update(receive_failures=1))
        self.assertIsNone(self.parser.parse(0).telemetry["signal_power_producer_units"])

    def test_timeout_no_data_telemetry_and_no_fabricated_timestamp(self):
        (self.root / "raw/Packet_0.bin").unlink()
        path = self.root / "transport/Packet_0_transport.json"
        report = read_json(path)
        report["receive"].update(status="timeout_no_data", received_bytes=0, observed_datagram_count=0)
        report["datagrams"] = []
        write_json(path, report)
        snapshot = self.parser.parse(0)
        self.assertEqual(snapshot.state, "timeout_no_data")
        self.assertTrue(snapshot.telemetry["no_rx_data"])
        self.assertEqual(snapshot.telemetry["received_bytes"], 0)
        self.assertEqual(snapshot.telemetry["datagram_count"], 0)
        self.assertIsNone(snapshot.telemetry["last_data_monotonic_ns"])

    def test_missing_manifest_and_explicit_contract(self):
        (self.root / "manifest.json").unlink()
        self.assertIsNone(self.parser.parse(0).grid)
        self.parser.supplied_contract = {"phy": {"rx_split": "SPLIT7_2x", "n_re": 1}}
        self.assertIsNotNone(self.parser.parse(0).grid)

    def test_transport_conflict_and_missing_transport(self):
        path = self.root / "transport/Packet_0_transport.json"
        report = read_json(path)
        report["receive"].update(status="timeout_no_data", received_bytes=0)
        write_json(path, report)
        self.assertEqual(self.parser.parse(0).state, "evidence_conflict")
        path.unlink()
        snapshot = self.parser.parse(0)
        self.assertIsNotNone(snapshot.grid)
        self.assertIsNone(snapshot.telemetry["datagram_count"])

    def test_explicit_lifecycle_states_do_not_draw_partial_data(self):
        self.assertEqual(self.parser.parse(None).telemetry["lifecycle_state"], "WAITING")
        raw = self.root / "raw/Packet_0.bin"
        raw.write_bytes(b"\0" * 16)
        partial = self.parser.parse(0)
        self.assertEqual(partial.telemetry["lifecycle_state"], "PARTIAL")
        self.assertIsNone(partial.grid)
        raw.write_bytes(b"\0" * 672)
        complete = self.parser.parse(0)
        self.assertEqual(complete.telemetry["lifecycle_state"], "COMPLETE")
        self.assertEqual(complete.telemetry["processing_stage"], "RAW GRID")
        self.assertIn("Pre-equalization", complete.constellation_stage)

    def test_canonical_campaign_replay_and_follow_latest_numeric_order(self):
        campaign = self.root / "campaign"
        for name in ("run_02", "run_10"):
            fixture(campaign / name / "engine")
        replay = CampaignReplaySource(campaign, self.readers, None, 8)
        seen = []
        while not replay.done:
            seen.extend(replay.poll())
        self.assertEqual([Path(item.source).name for item in seen], ["run_02", "run_10"])
        latest = FollowLatestSource(campaign, self.readers, None, 8)
        self.assertEqual(latest.poll(), [])
        snapshots = latest.poll()
        self.assertEqual(Path(snapshots[0].source).name, "run_10")
        fixture(campaign / "run_11" / "engine")
        self.assertEqual(latest.poll(), [])
        self.assertEqual(Path(latest.poll()[0].source).name, "run_11")

    def test_progressive_fixture_has_verified_fixed_decoder_metrics(self):
        campaign = self.root / "progressive_campaign"
        subprocess.run([
            sys.executable, str(ROOT / "scripts/progressive_file_producer.py"),
            "--output", str(campaign), "--stage-seconds", "0",
        ], check=True, capture_output=True, text=True)
        contract = read_json(ROOT / "config/exact4900.example.json")
        parser = CaptureParser(campaign / "run_01", self.readers, "TEST", contract)
        snapshot = parser.parse(0)
        self.assertEqual(snapshot.telemetry["lifecycle_state"], "COMPLETE")
        self.assertEqual(snapshot.telemetry["processing_stage"], "DECODED RESULT")
        self.assertEqual(snapshot.telemetry["decoder_artifact_state"], "DECODED RESULT")
        self.assertEqual(snapshot.telemetry["payload_integrity"], "PASS")
        self.assertEqual(snapshot.telemetry["cb_crc_pass"], [True, True, True])
        self.assertTrue(snapshot.telemetry["tb_crc_pass"])
        self.assertEqual(snapshot.telemetry["ber"], 0)
        self.assertIsNone(snapshot.telemetry["cfo_hz"])
        fixed = campaign / "run_01/decode/FIXED_10392_BARRIER_REPRO_RESULT.json"
        value = read_json(fixed)
        value["raw_format_gate"]["beat_order"] = "I0 Q0 I1 Q1"
        write_json(fixed, value)
        rejected = parser.parse(0)
        self.assertIsNotNone(rejected.grid)
        self.assertEqual(rejected.telemetry["decoder_artifact_state"], "INVALID")
        self.assertNotIn("ber", rejected.telemetry)

    def test_profile_contract_rejects_noncanonical_manifest(self):
        contract = read_json(ROOT / "config/exact4900.example.json")
        parser = CaptureParser(self.root, self.readers, "TEST", contract)
        self.mutate_manifest(lambda value: value["rf"].update(center_frequency_mhz=4899))
        snapshot = parser.parse(0)
        self.assertEqual(snapshot.state, "invalid_manifest")
        self.assertIsNone(snapshot.grid)

    def test_ring_overflow_and_late_metadata(self):
        ring = SnapshotRing(2)
        for i in range(3):
            ring.publish(synthetic_snapshot(i, 1))
        self.assertEqual([s.index for s in ring.read()[1]], [1, 2])
        self.assertEqual(ring.read()[2], 1)
        ring.publish(replace(synthetic_snapshot(1, 1), state="updated"))
        self.assertEqual([s.index for s in ring.read()[1]], [1, 2])
        self.assertFalse(ring.read()[1][-1].grid.flags.writeable)

    def test_synthetic_known_qpsk_and_channel(self):
        snapshot = synthetic_snapshot(0)
        self.assertEqual(snapshot.mode, "SYNTHETIC DATA")
        np.testing.assert_allclose(np.abs(snapshot.equalized), 1, atol=1e-6)
        np.testing.assert_allclose(snapshot.grid / snapshot.cfr[:, None],
                                   snapshot.equalized.reshape(1740, 14), atol=1e-6)

    def test_replay_order_and_fixture(self):
        for i in [10, 2]:
            (self.root / "raw" / f"Packet_{i}.bin").write_bytes((self.root / "raw/Packet_0.bin").read_bytes())
        source = FileSource(self.parser, False, 2)
        self.assertEqual([source.poll()[0].index for _ in range(3)], [0, 2, 10])
        self.assertTrue(source.done)

    def test_watch_stability_partial_json_recovery_and_late_ce(self):
        source = FileSource(self.parser, True, 64)
        self.assertEqual(source.poll(), [])
        self.assertEqual(source.poll()[0].state, "complete")
        self.assertEqual(source.poll(), [])
        path = self.root / "transport/Packet_0_transport.json"
        original = path.read_bytes()
        path.write_bytes(b'{"receive":')
        self.assertEqual(source.poll(), [])
        self.assertTrue(source.poll()[0].errors)
        path.write_bytes(original)
        self.assertEqual(source.poll(), [])
        self.assertFalse(source.poll()[0].errors)
        (self.root / "metadata/Channel_Est_0.bin").write_bytes(pack_quad(np.ones(12) + 2j))
        self.assertEqual(source.poll(), [])
        self.assertIsNotNone(source.poll()[0].cfr)

    def test_producer_runs_without_any_gui_consumption(self):
        records = []
        producer = Producer(FileSource(self.parser, False, 1), SnapshotRing(1), records.append, 0)
        with patch("socket.socket", side_effect=AssertionError("must not open socket")):
            producer.start()
            producer.join(5)
        self.assertTrue(producer.finished.is_set())
        self.assertIsNone(producer.error)
        self.assertEqual(len(records), 1)

    def test_render_transforms_and_waterfall_gaps(self):
        snapshot = synthetic_snapshot(0, 1)
        np.testing.assert_array_equal(grid_magnitude(snapshot, 2), np.abs(snapshot.grid[:, 2]))
        np.testing.assert_array_equal(cfr_view(snapshot, 3), snapshot.cfr)
        self.assertLessEqual(len(constellation(synthetic_snapshot(0))), 12000)
        rows, indices = waterfall([snapshot, replace(snapshot, index=1, grid=None), replace(snapshot, index=2)])
        self.assertEqual(indices, [0, 1, 2])
        self.assertTrue(np.all(np.isnan(rows[1])))


if __name__ == "__main__":
    unittest.main()
