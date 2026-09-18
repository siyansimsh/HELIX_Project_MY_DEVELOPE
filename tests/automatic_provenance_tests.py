#!/usr/bin/env python3
"""Verify automatic live-run provenance defaults without RFSoC access."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: automatic_provenance_tests.py EXPERIMENT_RUNNER")
    runner = Path(sys.argv[1]).resolve()
    repo_root = Path(__file__).resolve().parents[1]

    with tempfile.TemporaryDirectory(prefix="helix_auto_provenance_") as temporary:
        result_root = Path(temporary) / "results"
        command = [
            str(runner), "--dry-run", "--mode", "loopback",
            "--name", "automatic_provenance_host_test",
            "--rf-profile", "2p4-mfb", "--rf-path-confirmed",
            "--rf-environment", "conducted", "--attenuation-db", "20",
            "--bandwidth", "high", "--rx-split", "6", "--tx-split", "7.2x",
            "--mod", "QPSK", "--n-re", "145", "--code-rate", "490/1024",
            "--packets", "5", "--expected-rx-bytes", "2904",
            "--fresh-boot-confirmed", "--result-root", str(result_root),
        ]
        completed = subprocess.run(
            command, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, check=False, cwd=repo_root,
        )
        if completed.returncode != 0:
            raise AssertionError(completed.stdout)
        manifests = list(result_root.glob("*/manifest.json"))
        if len(manifests) != 1:
            raise AssertionError(f"expected one manifest, got {manifests}")
        manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
        control = manifest["control"]
        assert control["boot_session_id"].startswith("auto_boot_")
        assert control["boot_session_id_source"] == (
            "host-generated-after-operator-fresh-boot-attestation"
        )
        assert control["attenuator_id"] == "fixed_20dB_50ohm_operator_attested"
        assert control["attenuator_id_source"] == (
            "canonical fixed dB/50-ohm descriptor; no serial supplied"
        )
        command_text = manifests[0].with_name("executed_command.txt").read_text(
            encoding="utf-8"
        )
        assert "boot_session_id=" in command_text
        assert "attenuator_id=fixed_20dB_50ohm_operator_attested" in command_text

    campaign_command = [
        sys.executable, str(repo_root / "experiments" / "conducted_campaign.py"),
        "--campaign", "joint-sweep", "--cell", "QPSK-n145-r490-TX7_2x",
        "--stage", "full", "--replicate", "1", "--sequence-position", "1",
        "--runner", str(runner), "--fresh-boot-confirmed",
        "--confirm-pilot-pass",
    ]
    campaign = subprocess.run(
        campaign_command, cwd=repo_root, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
    )
    if campaign.returncode != 0:
        raise AssertionError(campaign.stdout)
    assert "--boot-session-id" not in campaign.stdout
    assert "--attenuator-id" not in campaign.stdout
    assert "fixed 20 dB 50 ohm attenuator" in campaign.stdout

    print("automatic provenance tests PASS (host-only; no RFSoC connection; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
