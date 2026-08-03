#!/usr/bin/env python3
import json
import pathlib
import subprocess
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "experiments/campaigns/20260730/F01E_2p4_bw_high_path_anchor_rx6.sh"
PROFILE = ROOT / "experiments/campaigns/20260730/F01E_2p4_bw_high_path_anchor_rx6_profile.json"


class F01ECampaignTests(unittest.TestCase):
    def test_profile_contract(self):
        profile = json.loads(PROFILE.read_text())
        fixed = profile["fixed_contract"]
        self.assertEqual(fixed["bandwidth_mode"], "BW_MODE_HIGH")
        self.assertEqual(fixed["subcarrier_spacing_khz"], 240)
        self.assertEqual(fixed["tx_split"], "SPLIT7_2x")
        self.assertEqual(fixed["rx_split"], "SPLIT6")
        self.assertEqual(fixed["expected_rx6_bytes_per_packet"], 2904)
        self.assertFalse(profile["execution"]["automatic_follow_on_cells"])

    def test_print_dry_run_is_host_only(self):
        result = subprocess.run(
            ["bash", str(SCRIPT), "--print-dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        command = result.stdout
        self.assertIn("--bandwidth high", command)
        self.assertIn("--rf-profile 2p4-mfb", command)
        self.assertIn("--rx-split 6", command)
        self.assertIn("--tx-split 7.2x", command)
        self.assertIn("--packets 5", command)
        self.assertIn("--warmup-packets 1", command)
        self.assertIn("--expected-rx-bytes 2904", command)
        self.assertIn("--dry-run", command)
        self.assertNotIn("--preflight-only", command)

    def test_live_mode_requires_exact_guard_token(self):
        result = subprocess.run(
            ["bash", str(SCRIPT), "--execute-pilot", "WRONG"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("guard token", result.stderr)


if __name__ == "__main__":
    unittest.main()
