"""Host-only executable-mode regression for the fresh frame-101 P3 package.

The native probes stop in p3_main.cpp before any live plan, session, or
Hardware object is opened.  This test never starts run_chunk, PCAP, or UART.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.helix_isac_demo import p3_single


ROOT = Path(__file__).resolve().parents[3]
PACKAGE = ROOT / "results/isac_p3_frame101_20261112_010"
FAILED_PACKAGE = ROOT / "results/isac_p3_frame101_20261112_009"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class SingleRunnerModeTests(unittest.TestCase):
    def test_packaged_operator_runner_is_executable_and_pinned(self) -> None:
        package = json.loads((PACKAGE / "ONE_CHUNK_PACKAGE.json").read_text())
        source_runner = Path(package["binary"]["path"])
        runner = PACKAGE / "operator/acquisition_001/build/mp4_runner"
        binding = json.loads((PACKAGE / "operator/acquisition_001/BINDING.json").read_text())
        pins = json.loads((PACKAGE / "operator/acquisition_001/RUNTIME_PINS.json").read_text())

        self.assertEqual(sha256(runner), package["binary"]["sha256"])
        self.assertEqual(sha256(source_runner), sha256(runner))
        self.assertEqual(binding["binary"]["sha256"], sha256(runner))
        self.assertEqual(pins[str(runner.resolve())], sha256(runner))
        p3_single.require_executable(source_runner)
        p3_single.require_executable(runner)
        self.assertTrue(runner.stat().st_mode & 0o111)
        self.assertTrue(os.access(runner, os.X_OK))

        # This branch returns before any plan/session/RF validation or I/O.
        with tempfile.TemporaryDirectory(prefix="isac_runner_probe_") as scratch:
            probe = subprocess.run(
                [str(runner), "--entry-identity"], cwd=scratch,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                timeout=5, check=False,
            )
            self.assertEqual(probe.returncode, 0, probe.stderr)
            self.assertIn("sealed-object acquire<p3_application::Hardware>", probe.stdout)
            self.assertEqual(list(Path(scratch).iterdir()), [])

    def test_invalid_native_mode_rejected_before_hardware(self) -> None:
        runner = PACKAGE / "operator/acquisition_001/build/mp4_runner"
        p3_single.require_executable(runner)
        with tempfile.TemporaryDirectory(prefix="isac_runner_invalid_") as scratch:
            probe = subprocess.run(
                [str(runner), "--invalid-host-only-probe"], cwd=scratch,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                timeout=5, check=False,
            )
            self.assertEqual(probe.returncode, 1, probe.stdout + probe.stderr)
            self.assertIn("invalid MP4 arguments; no hardware accessed", probe.stderr)
            self.assertEqual(list(Path(scratch).iterdir()), [])

    def test_missing_execute_bit_rejected_even_with_identical_bytes(self) -> None:
        # A SHA pin alone missed the _009 copyfile(mode 0664) regression.
        with tempfile.TemporaryDirectory(prefix="isac_runner_mode_") as scratch:
            runner = Path(scratch) / "runner"
            runner.write_bytes(b"same-content-different-mode")
            runner.chmod(0o644)
            with self.assertRaisesRegex(PermissionError, "P3_RUNNER_NOT_EXECUTABLE"):
                p3_single.require_executable(runner)
            runner.chmod(0o755)
            p3_single.require_executable(runner)

    def test_sealed_009_missing_execute_bit_is_detected(self) -> None:
        old = json.loads((FAILED_PACKAGE / "ONE_CHUNK_PACKAGE.json").read_text())
        runner = FAILED_PACKAGE / "operator/acquisition_001/build/mp4_runner"
        self.assertEqual(sha256(runner), old["binary"]["sha256"])
        self.assertEqual(runner.stat().st_mode & 0o111, 0)
        with self.assertRaisesRegex(PermissionError, "P3_RUNNER_NOT_EXECUTABLE"):
            p3_single.require_executable(runner)


if __name__ == "__main__":
    unittest.main()
