#!/usr/bin/env python3
"""Minimal host-only tests for the frozen HELIX P0 runner sequence mode."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest


REPO = pathlib.Path(__file__).resolve().parents[1]
PROFILE = REPO / "experiments" / "p0" / "p0_profile.json"
SSB = (
    REPO
    / "matlab"
    / "TX_data"
    / "QPSK"
    / "N_RE_145_RATE_490"
    / "slotFR2_CH1_SSB_TX1.txt"
)


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class P0RunnerSequenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if len(sys.argv) < 2:
            raise RuntimeError(
                "usage: experiment_runner_p0_sequence_tests.py RUNNER"
            )
        cls.runner = pathlib.Path(sys.argv[1]).resolve()
        if not cls.runner.is_file():
            raise RuntimeError(f"runner does not exist: {cls.runner}")
        if not PROFILE.is_file() or not SSB.is_file():
            raise RuntimeError("pinned P0 profile/canonical SSB is missing")

    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory(prefix="helix_p0_runner_")
        self.root = pathlib.Path(self._temporary.name)

    def tearDown(self) -> None:
        self._temporary.cleanup()

    def _make_sequence(
        self,
        *,
        duplicate_waveform: bool = False,
        traversal: bool = False,
        transition_diagnostic: bool = False,
        transition_duplicate_packet_index: int = 2,
    ) -> tuple[pathlib.Path, str, pathlib.Path]:
        sequence_dir = self.root / "sequence"
        sequence_dir.mkdir()
        profile_rel = PROFILE.relative_to(REPO).as_posix()
        ssb_rel = SSB.relative_to(REPO).as_posix()
        entries = []
        for position in range(6):
            tb = sequence_dir / f"tb_{position}.bin"
            tb.write_bytes(bytes([0x30 + position]) * 2688)
            waveform_number = 0 if duplicate_waveform and position == 5 else position
            waveform = sequence_dir / f"waveform_{waveform_number}.bin"
            if not waveform.exists():
                sample = (waveform_number + 1).to_bytes(2, "little", signed=True)
                waveform.write_bytes(sample * (97440 // 2))
            entry = {
                "role": "priming" if position == 0 else "measured",
                "packet_index": None if position == 0 else position - 1,
                "tb": {
                    "path": tb.name,
                    "sha256": sha256(tb),
                    "size_bytes": 2688,
                },
                "waveform": {
                    "path": waveform.name,
                    "sha256": sha256(waveform),
                    "size_bytes": 97440,
                },
            }
            entries.append(entry)
        if transition_diagnostic:
            source_position = transition_duplicate_packet_index + 1
            source = entries[source_position]
            transition_tb = sequence_dir / "tb_transition.bin"
            transition_waveform = sequence_dir / "waveform_transition.bin"
            shutil.copyfile(sequence_dir / source["tb"]["path"], transition_tb)
            shutil.copyfile(
                sequence_dir / source["waveform"]["path"],
                transition_waveform,
            )
            entries.insert(
                1,
                {
                    "role": "transition",
                    "packet_index": None,
                    "source_chunk_index": 2,
                    "capture_name": "Transition.bin",
                    "tb": {
                        "path": transition_tb.name,
                        "sha256": sha256(transition_tb),
                        "size_bytes": 2688,
                    },
                    "waveform": {
                        "path": transition_waveform.name,
                        "sha256": sha256(transition_waveform),
                        "size_bytes": 97440,
                    },
                },
            )
        if traversal:
            outside = self.root / "outside_tb.bin"
            shutil.copyfile(sequence_dir / "tb_0.bin", outside)
            entries[0]["tb"] = {
                "path": "../outside_tb.bin",
                "sha256": sha256(outside),
                "size_bytes": 2688,
            }
        manifest = {
            "schema_version": 1,
            "profile": {"path": profile_rel, "sha256": sha256(PROFILE)},
            "ssb": {
                "path": ssb_rel,
                "sha256": sha256(SSB),
                "size_bytes": SSB.stat().st_size,
            },
            "entries": entries,
        }
        if transition_diagnostic:
            manifest["diagnostic"] = {
                "kind": "p0_sacrificial_data_transition_chunk2_v1"
            }
            manifest["planned"] = {
                "priming": 1,
                "transition": 1,
                "measured": 5,
                "transmitted_waveforms": 7,
            }
        path = sequence_dir / "sequence_manifest.json"
        path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        return path, sha256(path), self.root / "results"

    def _base_command(
        self, manifest: pathlib.Path, manifest_hash: str, result_root: pathlib.Path
    ) -> list[str]:
        return [
            str(self.runner),
            "--dry-run",
            "--mode",
            "loopback",
            "--name",
            "p0_sequence_host_test",
            "--result-root",
            str(result_root),
            "--rf-profile",
            "2p4-mfb",
            "--rx-split",
            "6",
            "--tx-split",
            "7.2x",
            "--mod",
            "QPSK",
            "--n-re",
            "145",
            "--code-rate",
            "490/1024",
            "--bandwidth",
            "high",
            "--packets",
            "5",
            "--expected-rx-bytes",
            "2904",
            "--tx-sequence-manifest",
            str(manifest),
            "--tx-sequence-manifest-sha256",
            manifest_hash,
        ]

    def _run(
        self, command: list[str], *, env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        process_environment = os.environ.copy()
        if env:
            process_environment.update(env)
        return subprocess.run(
            command,
            cwd=REPO,
            env=process_environment,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=30,
            check=False,
        )

    def test_valid_dry_run_is_atomic_and_has_fixed_capture_names(self) -> None:
        manifest, manifest_hash, result_root = self._make_sequence()
        result = self._run(self._base_command(manifest, manifest_hash, result_root))
        self.assertEqual(result.returncode, 0, result.stdout)
        directories = list(result_root.iterdir())
        self.assertEqual(len(directories), 1)
        output = directories[0]
        self.assertFalse(output.name.endswith(".partial"))
        self.assertTrue((output / "SUCCESS.json").is_file())
        self.assertFalse((output / "FAILED.json").exists())
        run_manifest = json.loads((output / "manifest.json").read_text())
        self.assertEqual(run_manifest["capture"]["transmitted_waveforms"], 0)
        self.assertEqual(run_manifest["rf"]["xm655_path"], "MFB")
        self.assertEqual(run_manifest["rf"]["xm655_nominal_band"], "1-4 GHz")
        self.assertEqual(
            run_manifest["rf"]["nominal_lower_edge_mhz"], 2191.2
        )
        self.assertEqual(
            run_manifest["rf"]["nominal_upper_edge_mhz"], 2608.8
        )
        physical = run_manifest["sequence"]["physical_rf_contract"]
        self.assertEqual(physical["xm655_path"], "MFB")
        self.assertEqual(physical["nominal_band_mhz"], [1000, 4000])
        self.assertEqual(physical["tx_port_label"], "MFB_DAC_01")
        self.assertEqual(physical["rx_port_label"], "MFB_ADC_01")
        self.assertEqual(
            physical["conducted_connection"],
            "MFB_DAC_01 -> SMA cable -> 20 dB inline attenuator -> "
            "SMA cable -> MFB_ADC_01",
        )
        self.assertEqual(run_manifest["sequence"]["planned_priming"], 1)
        self.assertEqual(run_manifest["sequence"]["planned_measured"], 5)
        expected_names = ["Priming.bin"] + [f"Packet_{i}.bin" for i in range(5)]
        self.assertEqual(
            run_manifest["sequence"]["planned_capture_names"], expected_names
        )
        receive = json.loads((output / "receive_manifest.json").read_text())
        self.assertEqual(receive["priming"]["capture"], "Priming.bin")
        self.assertIsNone(receive["priming"]["packet_index"])
        self.assertEqual(
            [item["packet_index"] for item in receive["measured"]],
            list(range(5)),
        )
        self.assertEqual(
            [item["capture"] for item in receive["measured"]], expected_names[1:]
        )

    def test_initial_rx_settle_is_pinned_in_sequence_dry_run(self) -> None:
        manifest, manifest_hash, result_root = self._make_sequence()
        command = self._base_command(manifest, manifest_hash, result_root)
        command.extend(["--initial-rx-settle-us", "10000"])
        result = self._run(command)
        self.assertEqual(result.returncode, 0, result.stdout)
        output = next(result_root.iterdir())
        run_manifest = json.loads((output / "manifest.json").read_text())
        self.assertEqual(run_manifest["capture"]["initial_rx_settle_us"], 10000)
        self.assertEqual(run_manifest["capture"]["transmitted_waveforms"], 0)

    def test_valid_transition_diagnostic_dry_run_is_atomic_and_separates_indices(
        self,
    ) -> None:
        manifest, manifest_hash, result_root = self._make_sequence(
            transition_diagnostic=True
        )
        result = self._run(self._base_command(manifest, manifest_hash, result_root))
        self.assertEqual(result.returncode, 0, result.stdout)

        outputs = list(result_root.iterdir())
        self.assertEqual(len(outputs), 1)
        output = outputs[0]
        self.assertFalse(output.name.endswith(".partial"))
        self.assertTrue((output / "SUCCESS.json").is_file())
        self.assertFalse((output / "FAILED.json").exists())

        run_manifest = json.loads((output / "manifest.json").read_text())
        self.assertEqual(run_manifest["capture"]["transmitted_waveforms"], 0)
        self.assertEqual(run_manifest["sequence"]["planned_priming"], 1)
        self.assertEqual(run_manifest["sequence"]["planned_transition"], 1)
        self.assertEqual(run_manifest["sequence"]["planned_measured"], 5)
        self.assertEqual(
            run_manifest["sequence"]["planned_capture_names"],
            [
                "Priming.bin",
                "Transition.bin",
                *[f"Packet_{index}.bin" for index in range(5)],
            ],
        )

        receive = json.loads((output / "receive_manifest.json").read_text())
        self.assertEqual(receive["transition"]["capture"], "Transition.bin")
        self.assertIsNone(receive["transition"]["packet_index"])
        self.assertEqual(receive["transition"]["source_chunk_index"], 2)
        self.assertEqual(
            [item["packet_index"] for item in receive["measured"]],
            list(range(5)),
        )
        self.assertEqual(
            [item["capture"] for item in receive["measured"]],
            [f"Packet_{index}.bin" for index in range(5)],
        )
        self.assertEqual(
            receive["statistics"]["transition_transport"],
            {"planned": 1, "attempted": 0, "complete": 0},
        )

    def test_transition_must_exactly_duplicate_chunk2_tb_and_waveform(self) -> None:
        manifest, manifest_hash, result_root = self._make_sequence(
            transition_diagnostic=True,
            transition_duplicate_packet_index=1,
        )
        result = self._run(self._base_command(manifest, manifest_hash, result_root))
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(
            "P0 transition TB/waveform must exactly duplicate measured Chunk 2",
            result.stdout,
        )

    def test_transition_transport_partial_fail_stops_before_measured(self) -> None:
        manifest, manifest_hash, result_root = self._make_sequence(
            transition_diagnostic=True
        )
        result = self._run(
            self._base_command(manifest, manifest_hash, result_root),
            env={"HELIX_P0_TEST_TRANSPORT_FAIL_AT": "1"},
        )
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(
            "P0 fail-stop transport error for Transition.bin", result.stdout
        )

        failed = next(result_root.iterdir())
        self.assertTrue(failed.name.endswith(".partial"))
        self.assertTrue((failed / "FAILED.json").is_file())
        self.assertFalse((failed / "SUCCESS.json").exists())
        receive = json.loads((failed / "receive_manifest.json").read_text())
        self.assertFalse(receive["priming"]["transport"]["attempted"])
        self.assertTrue(receive["transition"]["transport"]["attempted"])
        self.assertEqual(
            receive["transition"]["transport"]["status"], "timeout_partial"
        )
        self.assertTrue(
            all(
                item["transport"]["attempted"] is False
                for item in receive["measured"]
            )
        )
        marker = json.loads((failed / "FAILED.json").read_text())
        self.assertEqual(marker["transmitted_waveforms"], 0)

    def test_manifest_hash_failure_keeps_failed_partial_without_success_manifest(self) -> None:
        manifest, _, result_root = self._make_sequence()
        result = self._run(self._base_command(manifest, "0" * 64, result_root))
        self.assertNotEqual(result.returncode, 0, result.stdout)
        outputs = list(result_root.iterdir())
        self.assertEqual(len(outputs), 1)
        failed = outputs[0]
        self.assertTrue(failed.name.endswith(".partial"))
        self.assertTrue((failed / "FAILED.json").is_file())
        self.assertFalse((failed / "SUCCESS.json").exists())
        self.assertFalse((failed / "manifest.json").exists())

    def test_failure_after_final_rename_recovers_partial_and_removes_success(self) -> None:
        manifest, manifest_hash, result_root = self._make_sequence()
        result = self._run(
            self._base_command(manifest, manifest_hash, result_root),
            env={"HELIX_P0_TEST_FAIL_AFTER_FINAL_RENAME": "1"},
        )
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("Injected P0 test failure after final directory rename", result.stdout)
        outputs = list(result_root.iterdir())
        self.assertEqual(len(outputs), 1)
        failed = outputs[0]
        self.assertTrue(failed.name.endswith(".partial"))
        self.assertTrue((failed / "FAILED.json").is_file())
        self.assertFalse((failed / "SUCCESS.json").exists())
        self.assertFalse((failed / "SUCCESS.json.tmp").exists())
        self.assertFalse((failed / "manifest.json").exists())
        marker = json.loads((failed / "FAILED.json").read_text())
        self.assertEqual(marker["transmitted_waveforms"], 0)

    def test_transport_partial_fail_stops_before_later_sequence_entries(self) -> None:
        manifest, manifest_hash, result_root = self._make_sequence()
        result = self._run(
            self._base_command(manifest, manifest_hash, result_root),
            env={"HELIX_P0_TEST_TRANSPORT_FAIL_AT": "2"},
        )
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("P0 fail-stop transport error for Packet_1.bin", result.stdout)
        failed = next(result_root.iterdir())
        self.assertTrue(failed.name.endswith(".partial"))
        self.assertTrue((failed / "FAILED.json").is_file())
        self.assertFalse((failed / "SUCCESS.json").exists())
        self.assertFalse((failed / "manifest.json").exists())
        receive = json.loads((failed / "receive_manifest.json").read_text())
        self.assertFalse(receive["priming"]["transport"]["attempted"])
        attempted = [
            item["transport"]["attempted"] for item in receive["measured"]
        ]
        self.assertEqual(attempted, [False, True, False, False, False])
        self.assertEqual(
            receive["measured"][1]["transport"]["status"],
            "timeout_partial",
        )
        marker = json.loads((failed / "FAILED.json").read_text())
        self.assertEqual(marker["transmitted_waveforms"], 0)

    def test_duplicate_waveform_hash_is_rejected(self) -> None:
        manifest, manifest_hash, result_root = self._make_sequence(
            duplicate_waveform=True
        )
        result = self._run(self._base_command(manifest, manifest_hash, result_root))
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("waveform hashes must be unique", result.stdout)

    def test_manifest_artifact_size_error_is_rejected(self) -> None:
        manifest, _, result_root = self._make_sequence()
        content = json.loads(manifest.read_text(encoding="utf-8"))
        content["entries"][0]["tb"]["size_bytes"] = 1
        manifest.write_text(
            json.dumps(content, indent=2) + "\n", encoding="utf-8"
        )
        result = self._run(
            self._base_command(manifest, sha256(manifest), result_root)
        )
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("manifest size must be 2688", result.stdout)

    def test_wrong_p0_physical_port_contract_is_rejected(self) -> None:
        manifest, _, result_root = self._make_sequence()
        content = json.loads(manifest.read_text(encoding="utf-8"))
        bad_profile = manifest.parent / "bad_profile.json"
        profile = json.loads(PROFILE.read_text(encoding="utf-8"))
        profile["phy"]["tx_port_label"] = "WRONG_DAC_PORT"
        bad_profile.write_text(
            json.dumps(profile, indent=2) + "\n", encoding="utf-8"
        )
        content["profile"] = {
            "path": bad_profile.name,
            "sha256": sha256(bad_profile),
        }
        manifest.write_text(
            json.dumps(content, indent=2) + "\n", encoding="utf-8"
        )
        result = self._run(
            self._base_command(manifest, sha256(manifest), result_root)
        )
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(
            "P0 immutable profile contract mismatch at phy.tx_port_label",
            result.stdout,
        )

    def test_entry_path_traversal_is_rejected(self) -> None:
        manifest, manifest_hash, result_root = self._make_sequence(traversal=True)
        result = self._run(self._base_command(manifest, manifest_hash, result_root))
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("contain no '..'", result.stdout)

    def test_sequence_cli_pair_is_required(self) -> None:
        manifest, _, result_root = self._make_sequence()
        command = self._base_command(manifest, "1" * 64, result_root)
        del command[-2:]
        result = self._run(command)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("must be provided together", result.stdout)

    def test_sequence_and_legacy_waveform_input_are_mutually_exclusive(self) -> None:
        manifest, manifest_hash, result_root = self._make_sequence()
        command = self._base_command(manifest, manifest_hash, result_root)
        command.extend(["--tx-data-root", "matlab/TX_data"])
        result = self._run(command)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("mutually exclusive", result.stdout)

    def test_legacy_dry_run_behavior_remains_available(self) -> None:
        result_root = self.root / "legacy_results"
        result = self._run(
            [
                str(self.runner),
                "--dry-run",
                "--name",
                "p0_legacy_regression",
                "--result-root",
                str(result_root),
                "--rf-profile",
                "2p4-mfb",
                "--rx-split",
                "6",
                "--tx-split",
                "7.2x",
                "--mod",
                "QPSK",
                "--n-re",
                "145",
                "--code-rate",
                "490/1024",
            ]
        )
        self.assertEqual(result.returncode, 0, result.stdout)
        output = next(result_root.iterdir())
        self.assertTrue((output / "manifest.json").is_file())
        self.assertFalse((output / "SUCCESS.json").exists())

    def test_source_contains_sequence_fail_stop_and_no_clobber_contract(self) -> None:
        source = (REPO / "experiments" / "experiment_runner.cpp").read_text()
        self.assertIn("P0 fail-stop transport error", source)
        self.assertIn("write_binary_no_clobber", source)
        self.assertIn("Refusing to overwrite P0 capture", source)

    def test_source_applies_initial_settle_and_records_priming_enable_timing(
        self,
    ) -> None:
        source = (REPO / "experiments" / "experiment_runner.cpp").read_text()
        sequence = source.split("void run_loopback_sequence", 1)[1].split(
            "void run_preflight", 1
        )[0]
        ordered_tokens = [
            "const int64_t initial_rx_enable_command_ns",
            "radio.control->enable_rx_radio(true);",
            "const int64_t initial_rx_enable_return_ns",
            "if (cfg.initial_rx_settle_us > 0)",
            "std::chrono::microseconds(cfg.initial_rx_settle_us)",
            "for (size_t position = 0; position < plan.entries.size();",
            "timeline.rx_enable_return_ns =",
            "timeline.tx_start_ns = monotonic_timestamp_ns();",
            "save_transport_report(",
        ]
        positions = [sequence.index(token) for token in ordered_tokens]
        self.assertEqual(positions, sorted(positions))


if __name__ == "__main__":
    runner_argument = sys.argv[1:2]
    sys.argv = [sys.argv[0]]
    P0RunnerSequenceTests.runner_argument = runner_argument
    # Restore the executable path for setUpClass without exposing it to unittest.
    sys.argv.extend(runner_argument)
    unittest.main(argv=[sys.argv[0]], verbosity=2)
