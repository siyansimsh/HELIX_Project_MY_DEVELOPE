#!/usr/bin/env python3
"""Host-only contract checks for the F01F BW-low conducted RX8 diagnostic."""

import json
import pathlib
import subprocess
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "experiments/campaigns/20260730/F01F_2p4_bw_low_conducted_rx8.sh"
PROFILE = ROOT / "experiments/waveform_profiles/2p4_qpsk_n145_r490_bw_low_tx7_2x_rx8_diag.json"
REPORT = ROOT / "experiments/waveform_profiles/2p4_qpsk_n145_r490_bw_low_tx7_2x_rx8_diag_host_validation.json"


class F01FCampaignTests(unittest.TestCase):
    def test_exact_profile_contract(self):
        profile = json.loads(PROFILE.read_text())
        self.assertEqual(profile["hardware_validation_status"], "NOT_RUN")
        self.assertEqual(profile["validation"]["status"], "PASS_HOST_ONLY")
        self.assertEqual(profile["rf"]["profile"], "2p4-mfb")
        self.assertEqual(profile["phy"]["bandwidth_mode"], "BW_MODE_LOW")
        self.assertEqual(profile["phy"]["rx_split"], "SPLIT8")
        self.assertEqual(profile["phy"]["expected_rx_bytes"], 123792)
        report = json.loads(REPORT.read_text())
        self.assertFalse(report["hardware_tx_executed"])
        self.assertTrue(report["checks"]["rx8_export_path"])
        self.assertEqual(report["limitations"]["ssb_latency_status"], "UNPROVEN")

    def test_dry_run_is_host_only_and_uses_protective_attenuation(self):
        result = subprocess.run(
            ["bash", str(SCRIPT), "--print-dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        command = result.stdout
        self.assertIn("--rf-environment conducted", command)
        self.assertIn("--attenuation-db 20", command)
        self.assertIn("--bandwidth low", command)
        self.assertIn("--rx-split 8", command)
        self.assertIn("--expected-rx-bytes 123792", command)
        self.assertIn("--packets 1", command)
        self.assertIn("--dry-run", command)

    def test_live_guard_rejects_wrong_token_without_tx(self):
        result = subprocess.run(
            ["bash", str(SCRIPT), "--execute-diagnostic", "WRONG"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("guard token", result.stderr)


if __name__ == "__main__":
    unittest.main()
