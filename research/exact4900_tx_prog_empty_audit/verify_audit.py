#!/usr/bin/env python3
"""Mechanically verify and seal the read-only TX prog_empty audit."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

GENERATED = ROOT / (
    "results/host_validation_20260901/rx6_atomic_fork_build_v1/license_project5/"
    "HELIX_atomic_fork_v1_license5/HELIX_atomic_fork_v1_license5.gen/sources_1/"
    "bd/design_1/synth/design_1.vhd"
)
FIFO_GENERATED = ROOT / (
    "results/host_validation_20260901/rx6_atomic_fork_build_v1/license_project5/"
    "HELIX_atomic_fork_v1_license5/HELIX_atomic_fork_v1_license5.gen/sources_1/"
    "bd/design_1/ip/design_1_tx_buffer_top_0_0/project/tx_buffer.srcs/sources_1/"
    "ip/axis_data_fifo_0/hdl/axis_data_fifo_v2_0_vl_rfs.v"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def require(checks: dict[str, bool], name: str, condition: bool) -> None:
    checks[name] = bool(condition)
    if not condition:
        raise AssertionError(name)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true",
                        help="exclusively create VERIFICATION.json and SHA256SUMS")
    args = parser.parse_args()

    checks: dict[str, bool] = {}
    result = load_json(HERE / "run_001/RESULT.json")
    context = load_json(HERE / "run_001/CONTEXT.json")
    transactions = [json.loads(line) for line in
                    (HERE / "run_001/transactions.jsonl").read_text(encoding="utf-8").splitlines()]

    require(checks, "live_status_pass",
            result["status"] == "PASS_IDLE_PROG_EMPTY_BROADCAST_READ_ONLY")
    require(checks, "live_read_reply_count", result["reads_sent"] == 24 and
            result["replies_accepted"] == 24)
    require(checks, "live_no_mutation", result["writes_resets_loads_triggers_payloads"] == 0 and
            context["plan"]["writes_resets_loads_triggers_payloads"] == 0)
    require(checks, "live_all_expected", len(result["records"]) == 24 and
            all(record["match"] for record in result["records"]))
    require(checks, "live_all_stable", all(result["stable"].values()))
    require(checks, "transaction_pairs", len(transactions) == 48 and
            sum(item["kind"] == "send_reserved" for item in transactions) == 24 and
            sum(item["kind"] == "reply" for item in transactions) == 24)

    trace = (HERE / "idle_network.trace").read_text(encoding="utf-8")
    send_lines = [line for line in trace.splitlines() if " sendto(" in line]
    recv_lines = [line for line in trace.splitlines() if " recvfrom(" in line]
    socket_lines = [line for line in trace.splitlines() if " socket(AF_INET" in line]
    require(checks, "trace_one_udp_socket", len(socket_lines) == 1 and
            "SOCK_DGRAM" in socket_lines[0])
    require(checks, "trace_24_send_24_receive", len(send_lines) == 24 and len(recv_lines) == 24)
    require(checks, "trace_control_port_only", all("htons(10000)" in line for line in send_lines) and
            "htons(10001)" not in trace and "htons(10002)" not in trace)
    times = [float(match.group(1)) for line in send_lines + recv_lines
             if (match := re.match(r"\d+\s+(\d+\.\d+)\s+", line))]
    require(checks, "trace_timestamps_parsed", len(times) == 48)
    elapsed_ms = (max(times) - min(times)) * 1000.0

    tcl = (ROOT / "fpga/HELIX.tcl").read_text(encoding="utf-8")
    require(checks, "canonical_scalar_to_full_emio_vector",
            "connect_bd_net -net tx_blocks_prog_empty [get_bd_pins tx_blocks/prog_empty] [get_bd_pins zynq_ultra_ps_e_0/emio_gpio_i]" in tcl)
    require(checks, "canonical_emio_width_95", "CONFIG.PSU__GPIO_EMIO_WIDTH {95}" in tcl)

    generated = GENERATED.read_text(encoding="utf-8")
    mapped_bits = sorted({int(bit) for bit in re.findall(
        r"emio_gpio_i\((\d+)\)\s*=>\s*tx_blocks_prog_empty", generated)})
    require(checks, "generated_mapping_exactly_95_bits", mapped_bits == list(range(95)))

    xci_path = ROOT / (
        "fpga/IP_REPO/tx_buffer/project/tx_buffer.srcs/sources_1/ip/"
        "axis_data_fifo_0/axis_data_fifo_0.xci"
    )
    xci = xci_path.read_text(encoding="utf-8")
    require(checks, "fifo_width_8_bytes", '"TDATA_NUM_BYTES": [ { "value": "8"' in xci)
    require(checks, "fifo_depth_16384", '"FIFO_DEPTH": [ { "value": "16384"' in xci)
    require(checks, "fifo_common_clock", '"IS_ACLK_ASYNC": [ { "value": "0"' in xci)
    require(checks, "fifo_has_tlast", '"HAS_TLAST": [ { "value": "1"' in xci)
    require(checks, "fifo_prog_empty_enabled", '"HAS_PROG_EMPTY": [ { "value": "1"' in xci)
    require(checks, "fifo_prog_empty_threshold_1400",
            '"PROG_EMPTY_THRESH": [ { "value": "1400"' in xci)
    fifo_generated = FIFO_GENERATED.read_text(encoding="utf-8")
    require(checks, "vendor_semantics_lte_threshold",
            "less than or equal" in fifo_generated and
            "programmable empty threshold value" in fifo_generated)

    tx_buffer = (ROOT / "fpga/IP_REPO/tx_buffer/project/tx_buffer.srcs/sources_1/new/tx_buffer_top.v").read_text(encoding="utf-8")
    require(checks, "tx_buffer_exports_vendor_flag", ".prog_empty(prog_empty)" in tx_buffer)

    rf_path = ROOT / "research/helix_actual_tx_waveform_replay/simulation/runs/waveform_005/b/rf.csv"
    rf_rows = 0
    rf_prog_values: set[str] = set()
    with rf_path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            rf_rows += 1
            rf_prog_values.add(row["prog_empty"])
    require(checks, "complete_tx_prog_empty_always_high",
            rf_rows == 188743 and rf_prog_values == {"1"})

    transport = load_json(ROOT / "research/helix_actual_tx_waveform_replay/simulation/transport_a.json")
    expected_stages = ("input", "demux", "fragmenter", "cdc", "tx_buffer")
    require(checks, "complete_tx_97440_bytes_all_stages",
            all(transport["stages"][stage]["bytes"] == 97440 for stage in expected_stages))
    require(checks, "complete_tx_buffer_one_tlast",
            transport["stages"]["tx_buffer"]["tlast"] == 1)
    require(checks, "complete_tx_dac_output_present",
            transport["stages"]["dac_valid_qualified"]["words"] == 123776 and
            transport["stages"]["dac_valid_qualified"]["tlast"] == 1)
    demux_report_path = ROOT / "research/helix_demux_ready_upstream_audit/demux_candidate/REPORT.md"
    demux_report = demux_report_path.read_text(encoding="utf-8")
    require(checks, "complete_tx_max_buffer_occupancy_two",
            "maximum TX-buffer accepted-write-minus-read balance=2" in demux_report)

    frag_path = ROOT / "fpga/IP_REPO/stream_manager_1_0/hdl/packet_fragmentation.v"
    frag = frag_path.read_text(encoding="utf-8")
    reset_region = frag[frag.index("if(!arst)"):frag.index("else begin", frag.index("if(!arst)"))]
    require(checks, "fragmenter_completed_not_reset", "transfer_completed" not in reset_region)
    require(checks, "fragmenter_trigger_history_not_reset",
            "trigger_r" not in reset_region and "trigger_rising_edge" not in reset_region)
    require(checks, "fragmenter_completed_only_sets_one",
            len(re.findall(r"transfer_completed\s*<=", frag)) == 1 and
            bool(re.search(r"transfer_completed\s*<=\s*1", frag)))

    manager_path = ROOT / "fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_top.v"
    manager = manager_path.read_text(encoding="utf-8")
    require(checks, "tx_data_count_not_exposed", manager.count("tx_data_count") == 2)
    axi = (ROOT / "fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_v1_0_S00_AXI.v").read_text(encoding="utf-8")
    require(checks, "completion_bit_is_control_i_bit0",
            ".transfer_completed(control_i[0])" in manager and
            "{slv_reg0[31:16],control_i}" in axi)

    streamer = (ROOT / "lib/streamer.cpp").read_text(encoding="utf-8")
    tx_host = streamer[streamer.index("bool streamer::transmit(void *data"):]
    require(checks, "host_trigger_precedes_payload_send",
            tx_host.index("triggerTX(num_bytes)") < tx_host.index("data_socket.send(data,num_bytes)"))
    tx_firmware = (ROOT / "arm_baremetal_app/tx_driver.c").read_text(encoding="utf-8")
    fw = tx_firmware[tx_firmware.index("void triggerTX"):]
    require(checks, "firmware_ack_precedes_arm_writes",
            fw.index("sendUDPcmd(UDP_CMD_ACK)") < fw.index("Xil_Out32") <
            fw.index("cmdArrgs[0].u/8") < fw.index("1<<30"))

    source_paths = [
        ROOT / "fpga/HELIX.tcl", xci_path,
        ROOT / "fpga/IP_REPO/tx_buffer/project/tx_buffer.srcs/sources_1/new/tx_buffer_top.v",
        frag_path, manager_path,
        ROOT / "fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_v1_0_S00_AXI.v",
        ROOT / "lib/streamer.cpp", ROOT / "arm_baremetal_app/tx_driver.c",
        ROOT / "arm_baremetal_app/gpio_driver.c", GENERATED, FIFO_GENERATED,
        rf_path, ROOT / "research/helix_actual_tx_waveform_replay/simulation/transport_a.json",
        demux_report_path,
    ]
    verification = {
        "status": "PASS_MECHANICAL_VERIFICATION",
        "checks": checks,
        "derived": {
            "emio_mapped_bits": mapped_bits,
            "live_reads": 24,
            "live_elapsed_ms": round(elapsed_ms, 3),
            "mean_control_transaction_ms": round(elapsed_ms / 24.0, 3),
            "fifo_word_bytes": 8,
            "fifo_depth_words": 16384,
            "fifo_capacity_bytes": 131072,
            "prog_empty_threshold_words": 1400,
            "prog_empty_threshold_bytes": 11200,
            "threshold_to_empty_at_245_76mhz_us": round(1400 / 245.76, 3),
            "complete_fixture_bytes": 97440,
            "complete_fixture_rf_trace_rows": rf_rows,
            "complete_fixture_prog_empty_values": sorted(rf_prog_values),
        },
        "source_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in source_paths},
        "boundary": {
            "source_netlist": "Source-level generated design; not byte identity proof for active SD image",
            "live_read": "Confirms current image exposes a stable all-high broadcast-compatible level while idle; high is not exact empty or TX completion",
            "no_tx": "No payload, TX trigger, reset, configuration write, synthesis, BOOT, or RF transmission was performed",
        },
    }

    out = HERE / "VERIFICATION.json"
    seal = HERE / "SHA256SUMS"
    if args.write:
        with out.open("x", encoding="utf-8") as stream:
            json.dump(verification, stream, indent=2)
            stream.write("\n")
        owned = [
            HERE / "REPORT.md", HERE / "query_netlist.tcl", HERE / "read_idle_emio.py",
            HERE / "verify_audit.py", HERE / "idle_network.trace",
            HERE / "run_001/CONTEXT.json", HERE / "run_001/RESULT.json",
            HERE / "run_001/transactions.jsonl", out,
        ]
        with seal.open("x", encoding="utf-8") as stream:
            for path in owned:
                stream.write(f"{sha256(path)}  {path.relative_to(HERE)}\n")
    else:
        if out.exists():
            stored = load_json(out)
            require(checks, "stored_verification_matches",
                    stored == verification)
        if seal.exists():
            for line in seal.read_text(encoding="utf-8").splitlines():
                expected, relative = line.split("  ", 1)
                require(checks, f"seal_{relative}", sha256(HERE / relative) == expected)

    print(json.dumps(verification, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
