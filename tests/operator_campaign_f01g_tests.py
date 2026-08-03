#!/usr/bin/env python3
"""Host-only contract checks for the F01G SSB-load-settle discriminator."""

import pathlib
import subprocess
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "experiments/campaigns/20260730/F01G_2p4_bw_low_conducted_rx8_ssb_settle.sh"


class F01GCampaignTests(unittest.TestCase):
    def test_script_declares_the_single_packet_control(self):
        text = SCRIPT.read_text()
        self.assertIn("--rx-split 8", text)
        self.assertIn("--bandwidth low", text)
        self.assertIn("--packets 1", text)
        self.assertIn("--warmup-packets 1", text)
        self.assertIn("--ssb-post-load-settle-ms 20", text)
        self.assertIn("--initial-rx-settle-us 0", text)
        self.assertIn("--attenuation-db 20", text)
        self.assertIn("--execute-diagnostic", text)

    def test_print_diagnostic_does_not_execute(self):
        result = subprocess.run(
            ["bash", str(SCRIPT), "--print-diagnostic"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertIn("[LIVE F01G REVIEW ONLY]", result.stdout)
        self.assertIn("--ssb-post-load-settle-ms 20", result.stdout)
        self.assertNotIn("HELIX experiment runner started.", result.stdout)


if __name__ == "__main__":
    unittest.main()
