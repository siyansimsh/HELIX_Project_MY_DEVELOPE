#!/usr/bin/env python3
"""Host-only G06 wrapper and RX8 raw-energy analyzer tests."""
from __future__ import annotations
import json, os, subprocess, sys, tempfile
from pathlib import Path

CAMPAIGN_ID = "G06_5p25_ota_rx8_raw_energy_visibility"
EXPECTED_BYTES = 123792

def call(command, cwd, env, success, required):
    done = subprocess.run(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    if (done.returncode == 0) != success or required not in done.stdout:
        raise AssertionError(done.stdout)
    return done.stdout

def write_manifest(directory: Path, received: int, requested: int = 1):
    directory.mkdir(parents=True)
    (directory / "manifest.json").write_text(json.dumps({
        "rf": {"profile": "5p25-hfb-5to6", "center_frequency_mhz": 5250, "environment": "controlled-indoor-ota"},
        "phy": {"rx_split": "SPLIT8", "tx_split": "SPLIT7_2x", "modulation": "QPSK", "code_rate": "490/1024", "n_re": 145},
        "capture": {"status": "complete" if received == requested else "no_packets", "requested_packets": requested, "received_packets": received, "expected_rx_bytes_per_packet": EXPECTED_BYTES, "rx_bytes_per_packet": EXPECTED_BYTES},
    }) + "\n")

def main():
    if len(sys.argv) != 5:
        raise SystemExit("usage: test.py RUNNER CAMPAIGN ANALYZER ROOT")
    runner, campaign, analyzer, root = (Path(item).resolve() for item in sys.argv[1:])
    profile = json.loads(campaign.with_name(f"{campaign.stem}_profile.json").read_text())
    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["status"] in {
        "HOST_PREPARATION_PENDING",
        "BLOCKED_CONTROL_PLANE_UNAVAILABLE",
        "COMPLETED_NO_RX8_SLOT_EXPORT_PSS_GATED",
    }
    assert profile["fixed"]["rx_split"] == "SPLIT8"
    assert profile["fixed"]["expected_rx_bytes_per_packet"] == EXPECTED_BYTES
    assert profile["rx8_contract"]["not_a_free_running_adc_capture"] is True
    if profile["status"] == "BLOCKED_CONTROL_PLANE_UNAVAILABLE":
        assert profile["zero_tx_preflight_20260731"]["transmitted_waveforms"] == 0
    with tempfile.TemporaryDirectory(prefix="helix_g06_test_") as temp:
        temp_root = Path(temp)
        env = os.environ.copy(); env.update({"HELIX_RUNNER": str(runner), "HELIX_RESULT_ROOT": str(temp_root / "runner_results"), "HELIX_BOOT_SESSION_ID": "host-test", "HELIX_RUN_NOTE": "host test", "HELIX_SD_INITIALIZATION": "successful"})
        preview = call([str(campaign), "--print-pilot"], root, env, True, "REVIEW ONLY")
        for flag in ("--rx-split 8", "--tx-split 7.2x", "--expected-rx-bytes 123792", "--direct-loopback-order", "--packets 5", "--warmup-packets 1"):
            assert flag in preview, flag
        call([str(campaign), "--execute-pilot", CAMPAIGN_ID], root, env, False, "HELIX_RF_PATH_CONFIRMED=YES")
        call([str(campaign), "--execute-preflight", CAMPAIGN_ID], root, env, False, "HELIX_RF_PATH_CONFIRMED=YES")
        call([str(campaign), "--dry-run"], root, env, True, "hardware connection skipped")

        visible = temp_root / "visible"; write_manifest(visible, 1)
        import numpy as np
        lanes = np.zeros((EXPECTED_BYTES // 8, 4), dtype="<i2")
        lanes[:, 0] = 4000; lanes[:, 1] = -4000; lanes[:, 2] = 2000; lanes[:, 3] = -2000
        (visible / "raw").mkdir(); lanes.tofile(visible / "raw" / "Packet_0.bin")
        output = call([sys.executable, str(analyzer), str(visible)], root, env, True, "RX8_SLOT_VISIBLE_PSS_GATED_EXPORT")
        assert "Wrote" in output
        visible_summary = json.loads((visible / "analysis" / "rx8_visibility" / "summary.json").read_text())
        assert visible_summary["packets"][0]["complex_samples"] == 30948
        assert visible_summary["packets"][0]["saturation_int16_count"] == 0

        empty = temp_root / "empty"; write_manifest(empty, 0, 5)
        call([sys.executable, str(analyzer), str(empty)], root, env, True, "NO_RX8_SLOT_EXPORT_PSS_GATED")
        empty_summary = json.loads((empty / "analysis" / "rx8_visibility" / "summary.json").read_text())
        assert empty_summary["conclusion"]["what_no_packet_does_not_prove"].startswith("That analogue ADC")
    print("G06 RX8 visibility wrapper/analyzer tests PASS (host-only; no TX)")

if __name__ == "__main__":
    main()
