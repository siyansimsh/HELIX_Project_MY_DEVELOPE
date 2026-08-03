#!/usr/bin/env python3
"""Host-only contract checks for the F01H RX-pre-arm discriminator."""

import pathlib
import subprocess
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "experiments/campaigns/20260730/F01H_2p4_bw_low_conducted_rx8_prearm.sh"
RUNNER = ROOT / "experiments/experiment_runner.cpp"
STREAMER_HEADER = ROOT / "include/streamer.h"
STREAMER_IMPL = ROOT / "lib/streamer.cpp"


class F01HCampaignTests(unittest.TestCase):
    def test_script_keeps_phy_fixed_and_changes_only_rx_prearm(self):
        text = SCRIPT.read_text()
        self.assertIn("--rx-split 8", text)
        self.assertIn("--tx-split 7.2x", text)
        self.assertIn("--bandwidth low", text)
        self.assertIn("--packets 1", text)
        self.assertIn("--warmup-packets 1", text)
        self.assertIn("--ssb-post-load-settle-ms 20", text)
        self.assertIn("--arm-rx-before-tx", text)
        self.assertIn("--rx-prearm-settle-us 1000", text)
        self.assertIn("--attenuation-db 20", text)

    def test_prearm_api_collects_without_a_second_trigger(self):
        header = STREAMER_HEADER.read_text()
        implementation = STREAMER_IMPL.read_text()
        self.assertIn("bool arm_receive(", header)
        self.assertIn("bool collect_armed_receive(", header)
        collect_body = implementation.split(
            "bool streamer::collect_armed_receive", 1)[1].split(
                "bool streamer::receive(slot_str*", 1)[0]
        self.assertNotIn("triggerRX(", collect_body)
        self.assertIn("rx_receive_armed = false", collect_body)

    def test_runner_records_prearm_and_rejects_ambiguous_startup_mix(self):
        text = RUNNER.read_text()
        self.assertIn("--arm-rx-before-tx", text)
        self.assertIn("--rx-prearm-settle-us", text)
        self.assertIn("rx_stream_prearm_applied", text)
        self.assertIn("collect_armed_receive", text)
        self.assertIn("requires --rx-visible-startup-packets 0", text)

    def test_print_diagnostic_does_not_execute(self):
        result = subprocess.run(
            ["bash", str(SCRIPT), "--print-diagnostic"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertIn("[LIVE F01H REVIEW ONLY]", result.stdout)
        self.assertIn("--arm-rx-before-tx", result.stdout)
        self.assertNotIn("HELIX experiment runner started.", result.stdout)


if __name__ == "__main__":
    unittest.main()
