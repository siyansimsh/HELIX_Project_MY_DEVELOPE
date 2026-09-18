#!/usr/bin/env python3
"""Bounded read-only audit of the broadcast TX prog_empty EMIO level."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import select
import socket
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ("192.168.5.1", 10000)
PEER = ("192.168.5.128", 10000)

REGISTERS = {
    "GPIO_DATA3_OUTPUT_LATCH": 0xFF0A004C,
    "GPIO_DATA_RO3_EMIO_0_31": 0xFF0A006C,
    "GPIO_DATA_RO4_EMIO_32_63": 0xFF0A0070,
    "GPIO_DATA_RO5_EMIO_64_94": 0xFF0A0074,
    "GPIO_DIRM3": 0xFF0A02C4,
    "GPIO_OEN3": 0xFF0A02C8,
}

ROUNDS = 4
ORDER = [name for _ in range(ROUNDS) for name in REGISTERS]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_new(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def expected_idle(name: str) -> int:
    return {
        "GPIO_DATA3_OUTPUT_LATCH": 0xFFFFFFB8,
        "GPIO_DATA_RO3_EMIO_0_31": 0xFFFFFFFF,
        "GPIO_DATA_RO4_EMIO_32_63": 0xFFFFFFFF,
        "GPIO_DATA_RO5_EMIO_64_94": 0x7FFFFFFF,
        "GPIO_DIRM3": 0xFFFFFFFF,
        "GPIO_OEN3": 0xFFFFFFFF,
    }[name]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute-approved-read-only", action="store_true")
    args = parser.parse_args()

    plan = {
        "offline_only": not args.execute_approved_read_only,
        "reads": len(ORDER),
        "rounds": ROUNDS,
        "order": ORDER,
        "addresses": {name: f"0x{address:08X}" for name, address in REGISTERS.items()},
        "expected_idle": {name: f"0x{expected_idle(name):08X}" for name in REGISTERS},
        "writes_resets_loads_triggers_payloads": 0,
    }
    if not args.execute_approved_read_only:
        print(json.dumps(plan, indent=2))
        return 0

    out = HERE / "run_001"
    out.mkdir(exist_ok=False)
    source_paths = [
        Path(__file__),
        ROOT / "fpga/HELIX.tcl",
        ROOT / "fpga/IP_REPO/tx_buffer/project/tx_buffer.srcs/sources_1/new/tx_buffer_top.v",
        ROOT / "fpga/IP_REPO/tx_buffer/project/tx_buffer.srcs/sources_1/ip/axis_data_fifo_0/axis_data_fifo_0.xci",
        ROOT / "arm_baremetal_app/gpio_driver.c",
        ROOT / "research/exact4900_runtime_route_check_02/SHA256SUMS",
        ROOT / "sdimage/BOOT_directrf_with_pmufw.bin",
    ]
    pins = {str(path): digest(path) for path in source_paths}
    save_new(out / "CONTEXT.json", {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "authority": "Owner approved next read-only TX prog_empty to PS EMIO audit",
        "purpose": "Confirm idle broadcast EMIO input level without TX, payload, reset, or configuration writes",
        "local": LOCAL,
        "peer": PEER,
        "maximum_reads": len(ORDER),
        "no_retries": True,
        "plan": plan,
        "source_pins": pins,
        "deployed_image_boundary": "Archived BOOT hash is a provenance pin only; active SD bytes are not attested",
    })

    records: list[dict[str, object]] = []
    error: str | None = None
    started = time.monotonic()
    log_path = out / "transactions.jsonl"
    with log_path.open("x", encoding="utf-8") as log:
        def event(record: dict[str, object]) -> None:
            record["monotonic_ns"] = time.monotonic_ns()
            log.write(json.dumps(record) + "\n")
            log.flush()

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.bind(LOCAL)
                sock.settimeout(0.5)
                for index, name in enumerate(ORDER):
                    if time.monotonic() - started > 15.0:
                        raise RuntimeError("bounded read-only audit exceeded 15 seconds")
                    if select.select([sock], [], [], 0)[0]:
                        payload, peer = sock.recvfrom(65535)
                        event({"kind": "unexpected_pending", "peer": peer, "payload_hex": payload.hex()})
                        raise RuntimeError("unexpected pending reply")
                    address = REGISTERS[name]
                    wire = f"readReg 0x{address:08X}  \n".encode("ascii")
                    event({"kind": "send_reserved", "index": index, "name": name,
                           "address": f"0x{address:08X}", "wire_hex": wire.hex()})
                    if sock.sendto(wire, PEER) != len(wire):
                        raise RuntimeError("short UDP send")
                    payload, peer = sock.recvfrom(65535)
                    event({"kind": "reply", "index": index, "name": name,
                           "peer": peer, "payload_hex": payload.hex()})
                    if peer != PEER or len(payload) != 4:
                        raise RuntimeError("reply peer or length mismatch")
                    value = int.from_bytes(payload, "little")
                    records.append({"index": index, "round": index // len(REGISTERS),
                                    "name": name, "address": f"0x{address:08X}",
                                    "value": f"0x{value:08X}",
                                    "expected_idle": f"0x{expected_idle(name):08X}",
                                    "match": value == expected_idle(name)})
                    if value != expected_idle(name):
                        raise RuntimeError(f"idle mismatch {name}: 0x{value:08X}")
                if select.select([sock], [], [], 0)[0]:
                    payload, peer = sock.recvfrom(65535)
                    event({"kind": "unexpected_final_pending", "peer": peer,
                           "payload_hex": payload.hex()})
                    raise RuntimeError("extra final reply")
        except (Exception, KeyboardInterrupt) as failure:
            error = f"{type(failure).__name__}: {failure}"
            event({"kind": "STOP_NO_RETRY", "error": error})

    grouped = {name: [item["value"] for item in records if item["name"] == name]
               for name in REGISTERS}
    pin_failures = [path for path, expected in pins.items() if digest(Path(path)) != expected]
    status = "PASS_IDLE_PROG_EMPTY_BROADCAST_READ_ONLY" if (
        error is None and not pin_failures and len(records) == len(ORDER)
    ) else "STOPPED_NO_RETRY"
    result = {
        "finished_utc": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "error": error,
        "reads_sent": len(records) + (1 if error and len(records) < len(ORDER) else 0),
        "replies_accepted": len(records),
        "records": records,
        "grouped": grouped,
        "stable": {name: len(values) == ROUNDS and len(set(values)) == 1
                   for name, values in grouped.items()},
        "source_pin_failures": pin_failures,
        "writes_resets_loads_triggers_payloads": 0,
        "interpretation": "Idle high means FIFO occupancy is at or below programmable-empty threshold; it is not exact empty or DAC completion",
    }
    save_new(out / "RESULT.json", result)
    print(json.dumps(result, indent=2))
    return 0 if status.startswith("PASS_") else 2


if __name__ == "__main__":
    raise SystemExit(main())
