#!/usr/bin/env python3
"""Observe one already authorized P3 child with Host monotonic timestamps.

This wrapper does not create live authority or touch RF itself.  It launches
the supplied command once, records when proof files become visible, and leaves
the child's completion/stop decisions unchanged.  File observations are
bounded by the polling period; they are not FPGA or RF timestamps.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


WATCH = {
    "pcap_ready": "observability/PCAP_OBSERVER.json",
    "raw_full_length_first_seen": "engine/raw/Packet_0.bin",
    "native_runner_exit": "observability/runner_exit_code.txt",
    "pcap_tail": "observability/pcap_parser_exit_code.txt",
    "classification_complete": "RUN_RESULT.json",
    "raw_verified_after_classification": "engine/raw/Packet_0.bin",
}


def complete_observation(name: str, path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        if name == "raw_full_length_first_seen":
            return path.stat().st_size == 97440
        if name == "raw_verified_after_classification":
            if path.stat().st_size != 97440:
                return False
            result_path = path.parents[2] / "RUN_RESULT.json"
            if not result_path.is_file():
                return False
            result = json.loads(result_path.read_text())
            expected = result.get("transport", {}).get("raw_sha256")
            return isinstance(expected, str) and len(expected) == 64 and \
                hashlib.sha256(path.read_bytes()).hexdigest() == expected
        if name == "pcap_ready":
            value = json.loads(path.read_text())
            return isinstance(value, dict) and int(value.get("actual_pid", 0)) > 1 and \
                isinstance(value.get("pcap_path"), str) and bool(value["pcap_path"])
        if name == "classification_complete":
            value = json.loads(path.read_text())
            return isinstance(value, dict) and isinstance(value.get("classification"), str) and \
                bool(value["classification"])
        return bool(path.read_text().strip())
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return False


def stamp() -> dict:
    return {
        "host_monotonic_ns": time.monotonic_ns(),
        "host_utc": datetime.now(timezone.utc).isoformat(),
    }


def save(path: Path, value: dict) -> None:
    if path.exists():
        raise FileExistsError("timing receipt already exists: " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp." + str(os.getpid()))
    try:
        with tmp.open("x") as stream:
            json.dump(value, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def observe(run_root: Path, receipt: Path, command: list[str], poll_ms: int) -> int:
    if not command or command[0] == "--":
        raise ValueError("provide exactly one acquisition child command after --")
    if run_root.exists():
        raise FileExistsError("new acquisition run root already exists: " + str(run_root))
    if receipt.exists():
        raise FileExistsError("timing receipt already exists: " + str(receipt))
    events = {"child_launch_start": stamp()}
    lock_fd_text = os.environ.get("HELIX_MP4_LOCK_FD")
    inherited_fds = (int(lock_fd_text),) if lock_fd_text is not None else ()
    process = subprocess.Popen(command, stdout=sys.stdout, stderr=sys.stderr,
                               pass_fds=inherited_fds)
    events["child_process_started"] = {**stamp(), "pid": process.pid}
    pending = dict(WATCH)
    while process.poll() is None:
        for name, rel in list(pending.items()):
            path = run_root / rel
            if complete_observation(name, path):
                events[name] = {**stamp(), "path": str(path), "observation": "FILE_VISIBLE_POLL"}
                del pending[name]
        time.sleep(poll_ms / 1000)
    events["child_process_exited"] = {**stamp(), "exit_code": process.returncode}
    for name, rel in pending.items():
        path = run_root / rel
        if complete_observation(name, path):
            events[name] = {**stamp(), "path": str(path),
                            "observation": "FOUND_AFTER_EXIT_EXACT_EVENT_TIME_UNKNOWN"}
        else:
            events[name] = None
    result = {
        "contract": "HELIX_P3_CHILD_HOST_TIMING_V1",
        "scope": "HOST_MONOTONIC_FILE_OBSERVATION_NOT_RF_TIME",
        "raw_length_seen_is_not_safe_delivery": True,
        "run_root": str(run_root.resolve()),
        "command": command,
        "poll_interval_ms": poll_ms,
        "events": events,
        "child_exit_code": process.returncode,
        "ready_to_native_exit_ms": (
            (events["native_runner_exit"]["host_monotonic_ns"] -
             events["pcap_ready"]["host_monotonic_ns"]) / 1e6
            if events.get("pcap_ready") and events.get("native_runner_exit")
            and events["pcap_ready"]["observation"] == "FILE_VISIBLE_POLL"
            and events["native_runner_exit"]["observation"] == "FILE_VISIBLE_POLL"
            else None),
        "new_rf_tx_by_wrapper": 0,
    }
    save(receipt, result)
    return process.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--poll-ms", type=int, default=20)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    a = parser.parse_args()
    if a.poll_ms < 1 or a.poll_ms > 1000:
        raise ValueError("poll-ms must be between 1 and 1000")
    command = a.command[1:] if a.command and a.command[0] == "--" else a.command
    return observe(a.run_root, a.receipt, command, a.poll_ms)


if __name__ == "__main__":
    raise SystemExit(main())
