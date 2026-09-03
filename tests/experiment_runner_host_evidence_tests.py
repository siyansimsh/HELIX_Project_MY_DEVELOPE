#!/usr/bin/env python3
"""Offline contracts for pre-TX LDPC, UDP-queue, and scheduler evidence.

The executable checks in this file use ``--dry-run`` only.  The remaining
checks inspect the runner's control-flow contract so the timeout/mismatch
paths can be audited without opening a socket to an RFSoC or transmitting RF.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

LDPC_BASE = 0xB000D000
LDPC_ADDRESSES = tuple(LDPC_BASE + 4 * index for index in range(11))
LDPC_EXPECTED_WORDS = (
    0x71CE3994,
    0x0000038E,
    0x01ADE000,
    0xE00031E0,
    0x430001AD,
    0x54008001,
    0x8FD7821F,
    0x0003F47E,
    0xBBA00000,
    0x582D4001,
    0x012E0029,
)


def function_body(source: str, signature: str) -> str:
    """Return a C++ free-function body using balanced-brace scanning."""

    start = source.index(signature)
    opening = source.index("{", start)
    depth = 0
    for offset in range(opening, len(source)):
        if source[offset] == "{":
            depth += 1
        elif source[offset] == "}":
            depth -= 1
            if depth == 0:
                return source[start : offset + 1]
    raise AssertionError(f"unterminated function: {signature}")


def one_manifest(result_root: Path) -> dict:
    manifests = list(result_root.glob("*/manifest.json"))
    if len(manifests) != 1:
        raise AssertionError(f"expected one dry-run manifest, got {manifests}")
    return json.loads(manifests[0].read_text(encoding="utf-8"))


def run_dry(runner: Path, result_root: Path, realtime: bool) -> dict:
    command = [
        str(runner),
        "--dry-run",
        "--mode",
        "loopback",
        "--name",
        "host_evidence_contract",
        "--result-root",
        str(result_root),
        "--rf-profile",
        "2p4-mfb",
        "--rf-environment",
        "conducted",
        "--rf-path-confirmed",
        "--attenuation-db",
        "20",
        "--bandwidth",
        "high",
        "--rx-split",
        "6",
        "--tx-split",
        "7.2x",
        "--mod",
        "QPSK",
        "--n-re",
        "145",
        "--code-rate",
        "490/1024",
        "--packets",
        "1",
        "--expected-rx-bytes",
        "2904",
    ]
    if realtime:
        command.append("--realtime")
    completed = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=30,
    )
    if completed.returncode != 0:
        raise AssertionError(completed.stdout)
    if "hardware connection skipped" not in completed.stdout:
        raise AssertionError(completed.stdout)
    return one_manifest(result_root)


def check_canonical_ldpc_image() -> None:
    defines = (ROOT / "include" / "defines.h").read_text(encoding="utf-8")
    radio = (ROOT / "lib" / "radio_control.cpp").read_text(encoding="utf-8")
    packing_test = (ROOT / "tests" / "ldpc_configuration_tests.cpp").read_text(
        encoding="utf-8"
    )

    base_match = re.search(
        r"#define\s+RX_LDCP_DECODER_ADDR\s+(0x[0-9A-Fa-f]+)", defines
    )
    assert base_match is not None
    assert int(base_match.group(1), 16) == LDPC_BASE
    assert LDPC_ADDRESSES == tuple(range(0xB000D000, 0xB000D02C, 4))

    array_match = re.search(
        r"const\s+std::array<uint32_t,\s*11>\s+expected\s*=\s*\{(.*?)\};",
        packing_test,
        flags=re.DOTALL,
    )
    assert array_match is not None
    words = tuple(
        int(token, 16)
        for token in re.findall(r"0x([0-9A-Fa-f]+)U", array_match.group(1))
    )
    assert words == LDPC_EXPECTED_WORDS

    write_body = function_body(radio, "void radio_control::set_rx_ldcp_param(")
    assert "pack_LDPC_register_words(params.regs)" in write_body
    assert "for (std::size_t i = 0; i < words.size(); ++i)" in write_body
    assert "RX_LDCP_DECODER_ADDR + static_cast<uint32_t>(4 * i)" in write_body


def check_ldpc_receipt_source_contract(source: str) -> None:
    verifier = function_body(source, "void verify_ldpc_register_receipts(")

    # Expected values must come from the same canonical packer as the writes,
    # and the loop must cover its exact eleven-word result.
    assert "pack_LDPC_register_words" in verifier
    assert "RX_LDCP_DECODER_ADDR" in verifier
    assert (
        re.search(r"4\s*\*\s*(?:i|index)", verifier)
        or "index * sizeof(uint32_t)" in verifier
    )
    assert "expected_words.size()" in verifier

    # Each ledger entry carries two completed reads and two independent host
    # monotonic timestamps.  read_register propagates command timeout errors.
    for field in (
        "read1",
        "read1_monotonic_timestamp_ns",
        "read1_completed",
        "read2",
        "read2_monotonic_timestamp_ns",
        "read2_completed",
        "stable",
        "match",
    ):
        assert field in verifier, field
    assert verifier.count("read_register(") == 2
    assert "stored.read1 == stored.read2" in verifier
    assert "expected" in verifier
    assert "throw" in verifier
    assert verifier.count("catch (const std::exception&") == 2

    # The entry is published before either read.  Consequently a read1 or
    # read2 timeout leaves address/expected/timestamp/completion evidence in
    # the failure manifest instead of losing the in-flight register.
    push_at = verifier.index("record.ldpc_register_receipts.push_back(receipt)")
    read1_stamp = verifier.index("stored.read1_monotonic_timestamp_ns", push_at)
    read1_call = verifier.index("radio.control->read_register", read1_stamp)
    read1_done = verifier.index("stored.read1_completed = true", read1_call)
    read2_stamp = verifier.index("stored.read2_monotonic_timestamp_ns", read1_done)
    read2_call = verifier.index("radio.control->read_register", read2_stamp)
    read2_done = verifier.index("stored.read2_completed = true", read2_call)
    assert push_at < read1_stamp < read1_call < read1_done
    assert read1_done < read2_stamp < read2_call < read2_done

    # Both timeout catches, plus mismatch and instability, call one fail
    # helper that records the per-entry and run-level error before throwing.
    fail_helper = verifier[verifier.index("auto fail =") : push_at]
    assert "receipt.error = error" in fail_helper
    assert "ldpc_register_receipt_finished_local" in fail_helper
    assert "ldpc_register_receipt_error" in fail_helper
    assert "throw std::runtime_error" in fail_helper
    assert 'fail(stored, "read1 failed:' in verifier
    assert 'fail(stored, "read2 failed:' in verifier
    assert 'fail(stored,\n                 "unstable:' in verifier
    assert 'fail(stored,\n                 "mismatch:' in verifier

    # Both generic and atomic live failures publish the partial ledger.  The
    # P0 dry-run validation contract remains marker-only by design.
    main_body = function_body(source, "int main(")
    failure_at = main_body.index('record.capture_status = "failed"')
    failure_tail = main_body[failure_at:main_body.index("            throw;", failure_at)]
    assert "if (record.atomic_output)" in failure_tail
    assert "if (!cfg.dry_run)" in failure_tail
    assert failure_tail.count("write_manifest(cfg, record)") >= 2

    manifest = function_body(source, "void write_manifest(")
    for json_key in (
        "ldpc_register_receipt",
        "performed",
        "passed",
        "started_local",
        "finished_local",
        "registers_per_verification",
        "registers",
        "verification_index",
        "phase",
        "index",
        "address",
        "expected",
        "read1",
        "read1_monotonic_timestamp_ns",
        "read1_completed",
        "read2",
        "read2_monotonic_timestamp_ns",
        "read2_completed",
        "stable",
        "match",
        "error",
    ):
        assert f'\\"{json_key}\\"' in manifest, json_key

    # configure_platform's digital write is followed by RFDC/readback and
    # then the receipt gate.  The generic and historical DirectRF-order
    # branches must both cross that gate before first TX.
    configure_rfdc = function_body(source, "void configure_rfdc_platform(")
    assert "verify_ldpc_register_receipts(" not in configure_rfdc
    configure = function_body(source, "void configure_platform(")
    assert configure.index("configure_digital_platform(") < configure.index(
        "configure_rfdc_platform("
    )
    assert configure.index("configure_rfdc_platform(") < configure.index(
        "verify_ldpc_register_receipts("
    )
    loopback = function_body(source, "void run_loopback(")
    first_tx = loopback.index("radio.stream->transmit(")
    prefix = loopback[:first_tx]
    assert "configure_platform(" in prefix
    direct_at = prefix.index("if (cfg.direct_loopback_order)")
    generic_at = prefix.index("} else {", direct_at)
    direct = prefix[direct_at:generic_at]
    assert direct.index("configure_digital_platform(") < direct.index(
        "configure_rfdc_platform("
    )
    assert direct.index("configure_rfdc_platform(") < direct.index(
        "verify_ldpc_register_receipts("
    )

    # Any later explicit digital rewrite, and a platform re-init with no
    # rewrite, must be re-observed before the next packet TX.
    packet_loop = loopback[loopback.index("for (int i = 0; i < cfg.packets;") :]
    digital_rewrites = [
        match.start()
        for match in re.finditer("configure_digital_platform\\(", packet_loop)
    ]
    assert len(digital_rewrites) == 2
    for rewrite_at in digital_rewrites:
        next_tx = packet_loop.index("radio.stream->transmit(", rewrite_at)
        assert "verify_ldpc_register_receipts(" in packet_loop[
            rewrite_at:next_tx
        ]
    assert "post_per_packet_platform_reinit_" in packet_loop
    assert packet_loop.count("verify_ldpc_register_receipts(") == 3

    sequence = function_body(source, "void run_loopback_sequence(")
    assert sequence.index("configure_platform(") < sequence.index(
        "radio.stream->transmit("
    )


def check_stale_queue_source_contract(source: str) -> None:
    # /proc inspection is read-only and does not open or drain the HELIX data
    # socket.  Non-zero queued bytes must throw before any helix object/socket
    # is constructed by a non-dry-run path.
    scanner = function_body(source, "uint64_t stale_udp_receive_queue_bytes(")
    assert 'fs::path("/proc/net/udp")' in scanner
    assert 'fs::path("/proc/net/udp6")' in scanner

    gate = function_body(source, "void validate_stale_udp_prebind(")
    assert (
        "stale_udp_receive_queue_bytes(" in gate
        and "record.stale_udp_queue_preflight_port" in gate
    )
    assert "stale_udp_queue_preflight_bytes" in gate
    assert "throw" in gate

    main = function_body(source, "int main(")
    gate_at = main.index("validate_stale_udp_prebind(")
    dispatch_points = [
        main.index("run_preflight("),
        main.index("run_loopback_sequence("),
        main.index("run_loopback("),
        main.index("run_sensing_ce("),
    ]
    assert gate_at < min(dispatch_points)
    # The pre-bind check is guarded by !dry_run.  Dry-run host validation
    # never opens or drains a UDP socket.
    live_guard = main.rfind("if (!cfg.dry_run)", 0, gate_at)
    assert live_guard >= 0
    assert gate_at < main.index("if (cfg.dry_run)", gate_at)

    bound_gate = function_body(
        source, "void drain_bound_receive_queues_or_throw("
    )
    assert "radio.stream->drain_stale_receive_datagrams()" in bound_gate
    assert "stale_udp_data_drained_datagrams" in bound_gate
    assert "stale_udp_metadata_drained_datagrams" in bound_gate
    assert "drained_datagrams != 0U" in bound_gate
    assert "throw std::runtime_error" in bound_gate

    streamer = (ROOT / "include" / "streamer.h").read_text(encoding="utf-8")
    drain = function_body(
        streamer, "stale_receive_drain_report drain_stale_receive_datagrams()"
    )
    assert "data_socket.drain_pending_datagrams()" in drain
    assert "metadata_socket.drain_pending_datagrams()" in drain
    assert "control_socket" not in drain

    udp_source = (ROOT / "lib" / "udp_transport.cpp").read_text(
        encoding="utf-8"
    )
    socket_drain = function_body(
        udp_source, "udp_drain_report udp_socket::drain_pending_datagrams()"
    )
    assert "recvmsg(" in socket_drain
    assert "MSG_DONTWAIT | MSG_TRUNC" in socket_drain
    assert "SO_RXQ_OVFL" in socket_drain
    assert "last_rxq_overflow_" in socket_drain

    # Every generic live entrypoint drains after HELIX has bound its sockets
    # and before its first TX/RX/control trigger.  This includes zero-TX
    # preflight and sensing paths, not only loopback.
    trigger_by_function = {
        "void run_loopback(": "radio.stream->transmit(",
        "void run_loopback_sequence(": "radio.control->enable_rx_radio(true)",
        "void run_preflight(": "radio.control->enable_rx_radio(true)",
        "void run_sensing_ce(": "radio.control->enable_rx_radio(true)",
    }
    for signature, trigger in trigger_by_function.items():
        body = function_body(source, signature)
        bind_at = body.index("auto radio = helix::helix(")
        drain_at = body.index("drain_bound_receive_queues_or_throw(")
        trigger_at = body.index(trigger)
        assert bind_at < drain_at < trigger_at, signature

    assert "drain_bound_receive_queues_or_throw(" not in main


def check_scheduler_source_contract(source: str) -> None:
    initialize = function_body(source, "void initialize_scheduler_evidence(")
    assert "record.scheduler.requested = cfg.realtime" in initialize
    assert "capture_effective_scheduler(record.scheduler)" in initialize

    apply = function_body(source, "void apply_scheduler_request_and_capture(")
    assert "evidence.apply_attempted = true" in apply
    assert "sched_setaffinity" in apply
    assert "sched_setscheduler" in apply
    assert "capture_effective_scheduler(evidence)" in apply
    assert source.count("::sched_setaffinity(") == 1
    assert source.count("::sched_setscheduler(") == 1

    main = function_body(source, "int main(")
    initialize_at = main.index("initialize_scheduler_evidence(")
    dry_at = main.index("if (cfg.dry_run)")
    assert initialize_at < dry_at
    assert "apply_scheduler_request_and_capture(" not in main

    for signature in (
        "void run_loopback(",
        "void run_loopback_sequence(",
        "void run_sensing_ce(",
    ):
        body = function_body(source, signature)
        apply_at = body.index("apply_scheduler_request_and_capture(")
        connect_at = body.index("auto radio = helix::helix(")
        assert apply_at < connect_at, signature


def check_dry_run_manifest(runner: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="helix_host_evidence_") as temporary:
        root = Path(temporary)
        normal = run_dry(runner, root / "normal", realtime=False)
        realtime = run_dry(runner, root / "realtime", realtime=True)

    required_scheduler = {
        "requested",
        "apply_attempted",
        "requested_policy",
        "requested_priority",
        "requested_cpu_affinity",
        "affinity_apply_succeeded",
        "affinity_apply_error",
        "policy_apply_succeeded",
        "policy_apply_error",
        "effective_query_succeeded",
        "effective_query_error",
        "effective_policy_value",
        "effective_policy",
        "effective_priority",
        "effective_cpu_affinity",
        "request_fully_effective",
    }
    for document, requested in ((normal, False), (realtime, True)):
        scheduler = document["execution"]["scheduler"]
        assert required_scheduler <= scheduler.keys()
        assert scheduler["requested"] is requested
        assert scheduler["apply_attempted"] is False
        assert isinstance(scheduler["effective_query_succeeded"], bool)
        assert isinstance(scheduler["effective_policy"], str)
        assert isinstance(scheduler["effective_priority"], int)

        receipt = document["phy"]["ldpc_register_receipt"]
        assert receipt["performed"] is False
        assert receipt["passed"] is False
        assert set(receipt) >= {
            "performed",
            "passed",
            "started_local",
            "finished_local",
            "error",
            "registers",
        }
        assert receipt["registers"] == []

        stale = document["streaming"]["stale_udp_queue_preflight"]
        assert stale["performed"] is False
        assert stale["passed"] is False
        assert stale["prebind_monotonic_timestamp_ns"] == 0
        assert stale["prebind_proc_check_passed"] is False
        assert stale["prebind_port"] > 0
        assert stale["prebind_queued_bytes"] == 0
        assert stale["bound_drain_performed"] is False
        assert stale["bound_drain_monotonic_timestamp_ns"] == 0
        assert stale["data"]["port"] > 0
        assert stale["data"]["drained_datagrams"] == 0
        assert stale["data"]["drained_bytes"] == 0
        assert stale["metadata"]["port"] > 0
        assert stale["metadata"]["drained_datagrams"] == 0
        assert stale["metadata"]["drained_bytes"] == 0
        assert stale["control_socket_drained"] is False


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit(
            "usage: experiment_runner_host_evidence_tests.py EXPERIMENT_RUNNER"
        )
    runner = Path(sys.argv[1]).resolve()
    if not runner.is_file():
        raise SystemExit(f"runner does not exist: {runner}")

    source = (ROOT / "experiments" / "experiment_runner.cpp").read_text(
        encoding="utf-8"
    )
    check_canonical_ldpc_image()
    check_ldpc_receipt_source_contract(source)
    check_stale_queue_source_contract(source)
    check_scheduler_source_contract(source)
    check_dry_run_manifest(runner)
    print(
        "experiment_runner host evidence tests PASS "
        "(dry-run/source contract only; no RFSoC socket; no TX)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
