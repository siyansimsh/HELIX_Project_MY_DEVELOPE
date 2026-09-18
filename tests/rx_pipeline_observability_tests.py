#!/usr/bin/env python3
"""Host-only fixture tests for tools/analyze_rx_pipeline.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "analyze_rx_pipeline.py"


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def make_result(root: Path, *, altered_packet: bool) -> Path:
    result = root / ("failing" if altered_packet else "reference")
    raw = result / "raw"
    transport = result / "transport"
    analysis = result / "analysis" / "split6"
    raw.mkdir(parents=True)
    transport.mkdir(parents=True)
    analysis.mkdir(parents=True)

    packet0 = bytes(range(16))
    packet1 = bytes(range(16, 32))
    if altered_packet:
        packet1 = packet1[:5] + bytes([0xEE]) + packet1[6:]
    (raw / "Packet_0.bin").write_bytes(packet0)
    (raw / "Packet_1.bin").write_bytes(packet1)

    transport_template = {
        "receive": {
            "status": "complete",
            "expected_bytes": 16,
            "received_bytes": 16,
            "expected_datagram_count": 2,
            "observed_datagram_count": 2,
            "expected_fragment_lengths": [8, 8],
            "socket_counters": {
                "so_rcvbuf_bytes": 212992,
                "so_rxq_ovfl_delta": 0,
            },
            "desynchronized": False,
        },
        "datagrams": [{"index": 0}, {"index": 1}],
        "nic": {"delta": {"rx_dropped": 0}},
    }
    for index in (0, 1):
        write_json(transport / f"Packet_{index}_transport.json", transport_template)

    # Presence of the existing split6 sidecar means LDPC/RX6 is available;
    # this fixture does not pretend to contain FPGA-internal stage taps.
    write_json(
        analysis / "summary.json",
        {
            "schema_version": 2,
            "analyzer": "fixture",
            "totals": {"packets_discovered": 2, "strict_run_pass": not altered_packet},
        },
    )
    write_json(
        result / "manifest.json",
        {
            "schema_version": 4,
            "mode": "loopback",
            "rf": {"center_frequency_mhz": 2400, "environment": "conducted"},
            "phy": {"rx_split": "SPLIT6", "tx_split": "SPLIT7_2x", "n_re": 145},
            "streaming": {"udp_rx_mss": 8},
            "metadata_flags": {
                "channel_estimation": False,
                "energy": False,
                "cfo": False,
            },
            "capture": {
                "requested_packets": 2,
                "received_packets": 2,
                "rx_bytes_per_packet": 16,
            },
            "files": {
                "packets": [
                    str(raw / "Packet_0.bin"),
                    str(raw / "Packet_1.bin"),
                ],
                "channel_estimation": [],
            },
        },
    )
    return result


def main() -> int:
    packetizer_source = (
        ROOT / "fpga" / "IP_REPO" / "packetizer_RT" / "src" /
        "packetizer_top.vhd"
    ).read_text(encoding="utf-8")
    assert "s_axis_tvalid => preCeValid," in packetizer_source
    assert "s_axis_tvalid => preCeValid and savePreCeVals" not in packetizer_source
    assert "STATUS0 @ packetizer AXI-Lite offset 0x0c" in packetizer_source
    assert "status0_a <= preCeFifoReadSeen" in packetizer_source
    assert "vt_single_sync_status_gen" in packetizer_source
    assert "s_axis_tready => open" in packetizer_source

    packetizer_axi_lite_source = (
        ROOT / "fpga" / "IP_REPO" / "packetizer_RT" / "src" /
        "PACKETIZER_AXI_LITE.vhd"
    ).read_text(encoding="utf-8")
    assert "STATUS0 : in std_logic_vector" in packetizer_axi_lite_source
    assert 'when b"11" =>' in packetizer_axi_lite_source
    assert "reg_data_out <= STATUS0;" in packetizer_axi_lite_source
    assert "slv_reg3" not in packetizer_axi_lite_source

    streamer_source = (ROOT / "lib" / "streamer.cpp").read_text(encoding="utf-8")
    metadata_failure = streamer_source.index(
        "if (!unpack_metadata(slot, ce_enable, energy_enable, cfo_enable,")
    metadata_failure_end = streamer_source.index("return false;", metadata_failure)
    assert "slot->data.clear()" not in streamer_source[
        metadata_failure:metadata_failure_end
    ]

    runner_source = (
        ROOT / "experiments" / "experiment_runner.cpp"
    ).read_text(encoding="utf-8")
    assert "kPacketizerStatus0Address = 0xB001500CU" in runner_source
    assert 'record, radio, "post_receive", i, log' in runner_source
    assert 'record, radio, "preflight_no_tx", -1, log' in runner_source
    assert '\\"pre_ce_debug\\"' in runner_source
    # The LDPC counters are only useful if each RX6 trigger is actually
    # followed by a snapshot.  Keep this separate from their definition so a
    # future refactor cannot silently recreate an empty manifest field.
    loopback_start = runner_source.index("void run_loopback(")
    loopback_end = runner_source.index(
        "void enforce_p0_sequence_transport_or_throw", loopback_start
    )
    loopback_body = runner_source[loopback_start:loopback_end]
    receive_end = loopback_body.index(
        "timeline.receive_complete_ns = monotonic_timestamp_ns();",
        loopback_body.index("for (int i = 0; i < cfg.packets; ++i)"),
    )
    handshake_snapshot = loopback_body.index(
        "capture_ldpc_handshake_snapshot(", receive_end
    )
    pre_ce_snapshot = loopback_body.index("if (cfg.pre_ce_enable)", receive_end)
    assert receive_end < handshake_snapshot < pre_ce_snapshot
    configure_start = runner_source.index("void configure_digital_platform(")
    configure_end = runner_source.index(
        "void configure_rfdc_platform(", configure_start
    )
    configure_body = runner_source[configure_start:configure_end]
    assert configure_body.index("radio.control->enable_rx_radio(false);") < (
        configure_body.index("radio.control->set_streaming_param(")
    )

    helix_tcl = (ROOT / "fpga" / "HELIX.tcl").read_text(encoding="utf-8")
    packetizer_reset_connections = [
        line for line in helix_tcl.splitlines()
        if "packetizer_RT_0/aresetn" in line
    ]
    assert len(packetizer_reset_connections) == 1
    assert "[get_bd_pins Res]" in packetizer_reset_connections[0]

    incomplete_gate = runner_source.index(
        "cfg.require_all_packets &&\n            record.capture_status != \"complete\"")
    incomplete_return = runner_source.index("return 2;", incomplete_gate)
    assert runner_source.index(
        "write_manifest(cfg, record);", incomplete_gate, incomplete_return
    ) < incomplete_return

    with tempfile.TemporaryDirectory(prefix="helix_rx_pipeline_") as temp:
        root = Path(temp)
        reference = make_result(root, altered_packet=False)
        failing = make_result(root, altered_packet=True)
        output = root / "report"
        command = [
            sys.executable,
            str(TOOL),
            "--manifest",
            str(failing / "manifest.json"),
            "--reference-result-dir",
            str(reference),
            "--output-dir",
            str(output),
        ]
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        if completed.returncode != 0:
            raise AssertionError(completed.stderr or completed.stdout)
        summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
        assert summary["hardware_accessed"] is False
        assert summary["pair_comparison"]["different_packet_count"] == 1
        assert summary["pair_comparison"]["packets"][1]["first_differing_byte_1based"] == 6
        stages = {stage["stage"]: stage for stage in summary["stages"]}
        assert stages["host_transport"]["status"] == "AVAILABLE"
        assert stages["ldpc_rx6"]["status"] == "AVAILABLE"
        assert stages["demapper_llr"]["status"] == "OBSERVABILITY_GAP"
        assert "FPGA internal RX stage" in " ".join(summary["conclusion"]["unresolved"])

        refused = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        assert refused.returncode != 0
        assert "refusing to overwrite" in (refused.stderr + refused.stdout)
    print("RX pipeline observability tests PASS (host-only; no RFSoC connection; no TX)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
