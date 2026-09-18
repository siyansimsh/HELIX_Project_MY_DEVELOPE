#!/usr/bin/env python3
"""Offline context/pin snapshot; no device, network or firmware actions."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    output = HERE / "INITIAL_CONTEXT.json"
    if output.exists():
        raise RuntimeError("refuse to overwrite context snapshot")
    paths = [
        "fpga/HELIX.tcl",
        "fpga/IP_REPO/5G_TESTBED/OFDM_MOD_5G_IP/component.xml",
        "fpga/IP_REPO/5G_TESTBED/OFDM_MOD_5G_IP/src/OFDM_mod_top_wrp.vhd",
        "fpga/IP_REPO/5G_TESTBED/OFDM_MOD_5G_IP/src/FFT_mod_top.vhd",
        "fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/component.xml",
        "fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/src/TxUpsampleIFS_top.vhd",
        "fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/src/TxUpsampleIFS_top_wrp.vhd",
        "fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/src/FIR_INTER_X8_COEFF.coe",
        "research/helix_demux_ready_upstream_audit/demux_candidate/runs/selected_ready_001/tx_payload.bin",
        "research/helix_demux_ready_upstream_audit/demux_candidate/runs/selected_ready_001/candidate/inputs/src/actual_demux.v",
        "results/operator_campaigns/exact4900_campaign_a_retest_01/manifest.json",
        "research/helix_demux_ready_upstream_audit/SHA256SUMS",
        "research/helix_ssb_transaction_tx_audit/SHA256SUMS",
        "research/exact4900_rx_export_replay/SHA256SUMS",
    ]
    pins = {name: {"bytes": (REPO / name).stat().st_size, "sha256": sha(REPO / name)} for name in paths}
    state = {"captured_utc": datetime.now(timezone.utc).isoformat(),
             "scope": "offline actual TX numerical/framing investigation, no board power required",
             "no_board_or_RF_authority_inferred": True,
             "production_edits_allowed": False,
             "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip(),
             "existing_tracked_changes": subprocess.check_output(["git", "diff", "--name-only"], cwd=REPO, text=True).splitlines(),
             "source_and_evidence_pins": pins,
             "carrier_scope": "exact4900 mainline target is retained; simulated interface stops before RFDC, no RF carrier waveform claim"}
    output.write_text(json.dumps(state, indent=2) + "\n")
    print(json.dumps({"status": "CAPTURED", "pins": len(pins), "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()
