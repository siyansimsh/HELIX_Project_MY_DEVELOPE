#!/usr/bin/env python3
"""Host-only contract test for G10 +3 dB conducted pair; never transmits."""
from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path


CAMPAIGN_ID = "G10_5p25_plus3db_conducted_rx8_linearity_headroom_control"
SOURCE_SSB_SHA256 = "2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175"
SOURCE_TX_SHA256 = "fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call(command: list[str], cwd: Path, env: dict[str, str], success: bool, text: str) -> str:
    result = subprocess.run(
        command, cwd=cwd, env=env, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
    )
    if (result.returncode == 0) != success or text not in result.stdout:
        raise AssertionError(result.stdout)
    return result.stdout


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit("usage: test.py RUNNER CAMPAIGN ROOT")
    runner, campaign, root = (Path(item).resolve() for item in sys.argv[1:])
    profile_path = campaign.with_name(f"{campaign.stem}_profile.json")
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    assert profile["campaign_id"] == CAMPAIGN_ID
    assert profile["physical_contract"]["inline_attenuator_db"] == 20
    assert profile["fixed"]["direct_loopback_order"] is True
    assert profile["fixed"]["rx_split"] == "SPLIT8"
    assert profile["fixed"]["receiver_agc"].startswith("enabled")
    assert profile["cells"][1]["ssb_gain_db"] == 3.0
    assert profile["cells"][1]["tx_grid_gain_db"] == 3.0
    assert "separate operator authorization" in profile["pass_fail"]["ota_gate"]

    source = root / "matlab/TX_data/QPSK/N_RE_145_RATE_490"
    assert sha256(source / "slotFR2_CH1_SSB_TX1.txt") == SOURCE_SSB_SHA256
    assert sha256(source / "slotFR2_CH1_7.2x_TX1.txt") == SOURCE_TX_SHA256
    builder = root / "scripts/build_plus3db_waveform_diagnostic.py"
    catalog_path = root / "experiments/waveform_catalogs/5p25_qpsk_n145_r490_bw_high_tx7_2x_rx8_plus3db.json"
    catalog_check = call(
        [sys.executable, str(builder), "--check"], root, os.environ.copy(), True,
        "catalog validation PASS",
    )
    assert "headroom_db=" in catalog_check
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    assert catalog["host_validation"]["status"] == "PASS_HOST_ONLY"
    assert catalog["host_validation"]["original_artifacts_modified"] is False
    for label in ("ssb", "tx"):
        artifact = catalog["artifacts"][label]
        assert artifact["validation"] == "PASS_STRICT_INT16_DETERMINISTIC_PLUS3DB"
        assert artifact["saturation_count"] == 0
        assert artifact["zero_samples_preserved"] is True
        assert artifact["sign_preserved"] is True
        assert artifact["maximum_rounding_error_lsb"] <= 0.5
        assert math.isclose(artifact["measured_rms_gain_db"], 3.0, abs_tol=0.001)
        assert artifact["remaining_int16_peak_headroom_db"] >= 3.0

    with tempfile.TemporaryDirectory(prefix="helix_g10_test_") as temp:
        result_root = Path(temp) / "results"
        env = os.environ.copy()
        env.update({
            "HELIX_RUNNER": str(runner),
            "HELIX_RESULT_ROOT": str(result_root),
            "HELIX_BOOT_SESSION_ID": "host-test",
            "HELIX_RUN_NOTE": "host-only test",
            "HELIX_SD_INITIALIZATION": "successful",
            "HELIX_ATTENUATOR_DB": "20",
            "HELIX_ATTENUATOR_ID": "host-test-20dB",
        })
        preview = call([str(campaign), "--print-pair"], root, env, True, "REVIEW ONLY")
        assert preview.count("--rf-environment conducted") == 2
        assert preview.count("--attenuation-db 20") == 2
        assert preview.count("--warmup-packets 1") == 2
        assert preview.count("--packets 5") == 2
        assert "matlab/TX_data_DIAGNOSTIC_PLUS3DB" in preview
        assert "controlled-indoor-ota" not in preview
        call(
            [str(campaign), "--execute-pair", CAMPAIGN_ID], root, env, False,
            "HELIX_CONDUCTED_PATH_CONFIRMED=YES",
        )
        call([str(campaign), "--dry-run"], root, env, True, "hardware connection skipped")
        manifests = sorted(result_root.glob("*/manifest.json"))
        assert len(manifests) == 2
        payloads = [json.loads(path.read_text(encoding="utf-8")) for path in manifests]
        assert all(item["dry_run"] is True for item in payloads)
        assert all(item["capture"]["transmitted_waveforms"] == 0 for item in payloads)
        assert all(item["rf"]["environment"] == "conducted" for item in payloads)
        roots = {item["waveforms"]["tx_data_root"] for item in payloads}
        assert roots == {
            str(root / "matlab/TX_data"),
            str(root / "matlab/TX_data_DIAGNOSTIC_PLUS3DB"),
        }
        provenance = {
            item["control"]["ab_cell"]: item["control"]["provenance"]
            for item in payloads
        }
        assert provenance["NOMINAL_0DB"]["actual_ssb_sha256"] == SOURCE_SSB_SHA256
        assert provenance["NOMINAL_0DB"]["actual_tx_sha256"] == SOURCE_TX_SHA256
        assert provenance["BOOSTED_PLUS3DB"]["actual_ssb_sha256"] == catalog["artifacts"]["ssb"]["sha256"]
        assert provenance["BOOSTED_PLUS3DB"]["actual_tx_sha256"] == catalog["artifacts"]["tx"]["sha256"]
    print("G10 +3 dB conducted pair tests PASS (host-only; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
