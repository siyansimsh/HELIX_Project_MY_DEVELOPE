#!/usr/bin/env python3
"""Read-only, streaming checker for the actual RX export simulation CSV.

No third-party packages, sockets, simulation, hardware access, or old-file writes.
The optional JSON output is created exclusively and never overwritten.
"""
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path


COLUMNS = ["domain", "cycle", "time_ps", "phase", "target_cycle", "reset", "stage", "valid", "ready", "last", "keep", "data"]
STAGES = ["grid_in", "route_out", "buffer_out", "cdc_in", "cdc_out", "export_out"]
DOMAINS = {name: "rf" if name in STAGES[:4] else "udp" for name in STAGES}
EXPECTED_SHA256 = "c0a2f2fec16eb0f0db07a943f0bab9c47a338d914d31dd70abaa7da8935d35c0"


def sha_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for part in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(part)
    return digest.hexdigest()


def bit(text):
    text = text.strip().strip("'").upper()
    if text not in {"0", "1", "X", "U", "Z", "W", "L", "H", "-"}:
        raise ValueError(f"Invalid bit: {text!r}")
    return text


def hex_value(text, width):
    text = text.strip().removeprefix("0x").removeprefix("0X")
    if len(text) != width:
        raise ValueError(f"Expected {width} hex digits, got {text!r}")
    try:
        return int(text, 16)
    except ValueError:
        if any(c not in "0123456789abcdefABCDEFxXuUzZwW-" for c in text):
            raise
        return None


def reference_lengths(size, fragment_bytes):
    if size <= 0 or fragment_bytes <= 0:
        raise ValueError("Expected payload and fragment size must be positive")
    return [min(fragment_bytes, size - start) for start in range(0, size, fragment_bytes)]


def compare_stream(actual, ends, expected, fragment_bytes=8192):
    """Pure payload/framing check, also used by in-memory negative controls."""
    mismatch = next((i for i, (a, b) in enumerate(zip(actual, expected)) if a != b), None)
    if mismatch is None and len(actual) != len(expected):
        mismatch = min(len(actual), len(expected))
    divergence = None
    if mismatch is not None:
        divergence = {
            "byte_index": mismatch,
            "word_index": mismatch // 8,
            "lane": mismatch % 8,
            "expected": expected[mismatch] if mismatch < len(expected) else None,
            "actual": actual[mismatch] if mismatch < len(actual) else None,
            "kind": "payload_mismatch" if mismatch < min(len(actual), len(expected)) else ("missing_suffix" if len(actual) < len(expected) else "extra_suffix"),
        }
    lengths = [end - (ends[i - 1] if i else 0) for i, end in enumerate(ends)]
    expected_lengths = reference_lengths(len(expected), fragment_bytes)
    expected_ends = []
    for length in expected_lengths:
        expected_ends.append(length + (expected_ends[-1] if expected_ends else 0))
    payload_equal = actual == expected
    frame_equal = ends == expected_ends
    return {
        "payload_byte_exact": payload_equal,
        "framing_exact": frame_equal,
        "pass": payload_equal and frame_equal,
        "expected_bytes": len(expected),
        "actual_bytes": len(actual),
        "actual_sha256": hashlib.sha256(actual).hexdigest(),
        "first_payload_divergence": divergence,
        "expected_fragment_bytes": expected_lengths,
        "actual_fragment_bytes": lengths,
        "expected_tlast_byte_offsets": expected_ends,
        "actual_tlast_byte_offsets": ends,
        "unclosed_tail_bytes": len(actual) - (ends[-1] if ends else 0),
        "fragment_boundary_scope": "AXIS output TLAST handshakes; Ethernet/UDP transmission and Host receipt are not simulated here",
    }


def all_stage_contracts(summaries):
    """Final bytes alone cannot validate contradictory or missing upstream evidence."""
    return {
        name: bool(summaries.get(name, {}).get("target_comparison", {}).get("pass", False))
        for name in STAGES
    }


def trace_coverage(stages):
    """Require complete RF observation and matching UDP observer windows."""
    checks = {}
    for name in STAGES[:4]:
        stage = stages.get(name)
        checks[name] = bool(stage and stage.domain == "rf" and stage.first_cycle == 1 and stage.last_cycle == 653144 and stage.rows == 653144)
    udp_reference = stages.get("cdc_out")
    for name in STAGES[4:]:
        stage = stages.get(name)
        checks[name] = bool(stage and udp_reference and stage.domain == "udp" and stage.rows > 0 and
                            (stage.first_cycle, stage.last_cycle, stage.first_time, stage.last_time, stage.rows) ==
                            (udp_reference.first_cycle, udp_reference.last_cycle, udp_reference.first_time, udp_reference.last_time, udp_reference.rows))
    return checks


def self_test():
    expected = bytes((i * 73 + i // 8) % 256 for i in range(97440))
    ends = [8192 * i for i in range(1, 12)] + [97440]
    positive = compare_stream(expected, ends, expected)
    assert positive["pass"]
    corrupted = bytearray(expected)
    corrupted[137] ^= 1
    cases = {
        "one_bit_corruption": (bytes(corrupted), ends),
        "missing_word": (expected[:128] + expected[136:], ends),
        "duplicate_word": (expected[:128] + expected[120:128] + expected[128:], ends),
        "missing_tlast": (expected, ends[:-1]),
        "extra_tlast": (expected, [8] + ends),
        "wrong_fragment_boundary": (expected, [ends[0] - 8] + ends[1:]),
        "partial_keep_lane_loss": (expected[:17] + expected[18:], ends),
        "empty_output": (b"", []),
    }
    checks = {name: not compare_stream(payload, last, expected)["pass"] for name, (payload, last) in cases.items()}
    assert all(checks.values()), checks
    assert hex_value("XXXXXXXXXXXXXXXX", 16) is None
    assert hex_value("ff", 2) == 255
    full_frame = compare_stream(expected, [len(expected)], expected, len(expected))
    stages = {name: {"target_comparison": positive if name == "export_out" else full_frame} for name in STAGES}
    assert all(all_stage_contracts(stages).values())
    missing = dict(stages)
    del missing["route_out"]
    checks["missing_upstream_stage_even_with_good_output"] = not all(all_stage_contracts(missing).values())
    missing_word = dict(stages)
    missing_word["buffer_out"] = {"target_comparison": compare_stream(expected[8:], [len(expected) - 8], expected, len(expected))}
    checks["upstream_missing_word_even_with_good_output"] = not all(all_stage_contracts(missing_word).values())
    missing_last = dict(stages)
    missing_last["cdc_out"] = {"target_comparison": compare_stream(expected, [], expected, len(expected))}
    checks["upstream_missing_tlast_even_with_good_output"] = not all(all_stage_contracts(missing_last).values())
    observers = {name: Stage(name, DOMAINS[name]) for name in STAGES}
    for name, stage in observers.items():
        stage.first_cycle = 1 if DOMAINS[name] == "rf" else 450
        stage.last_cycle = 653144 if DOMAINS[name] == "rf" else 999
        stage.rows = stage.last_cycle - stage.first_cycle + 1
        stage.first_time = 100
        stage.last_time = 10000
    assert all(trace_coverage(observers).values())
    observers["route_out"].first_cycle += 1
    observers["route_out"].rows -= 1
    checks["upstream_missing_first_trace_row_even_with_good_payload"] = not all(trace_coverage(observers).values())
    observers["export_out"].last_cycle -= 1
    observers["export_out"].rows -= 1
    checks["unequal_udp_observer_window"] = not trace_coverage(observers)["export_out"]
    assert all(checks.values()), checks
    return {"positive_control_pass": positive["pass"], "negative_controls_rejected": checks, "all_pass": all(checks.values())}


class Stage:
    def __init__(self, name, domain):
        self.name = name
        self.domain = domain
        self.rows = 0
        self.first_cycle = None
        self.last_cycle = None
        self.first_time = None
        self.last_time = None
        self.phases = collections.defaultdict(collections.Counter)
        self.first_errors = []
        self.errors = collections.Counter()
        self.previous_stall = None
        self.payload = bytearray()
        self.ends = []
        self.locations = []
        self.offered_payload = bytearray()
        self.offered_ends = []
        self.offered_cycles = []
        self.source_reset_valid_cycles = []
        self.target_first = None
        self.target_last = None
        self.tlast_locations = []
        self.keep_counts = collections.Counter()

    def error(self, kind, row, **details):
        self.errors[kind] += 1
        if len(self.first_errors) < 12:
            self.first_errors.append({"kind": kind, "cycle": row["cycle"], "phase": row["phase"], "time_ps": row["time_ps"], **details})

    def feed(self, row, target_phase):
        if row["domain"] != self.domain:
            raise ValueError(f"Stage {self.name} changes clock domain")
        cycle, time = row["cycle"], row["time_ps"]
        if self.last_cycle is not None and cycle != self.last_cycle + 1:
            self.error("nonconsecutive_trace_cycle", row, previous=self.last_cycle)
        if self.last_time is not None and time <= self.last_time:
            self.error("nonincreasing_time", row, previous=self.last_time)
        self.rows += 1
        if self.first_cycle is None:
            self.first_cycle = cycle
            self.first_time = time
        self.last_cycle, self.last_time = cycle, time
        count = self.phases[str(row["phase"])]
        count["sampled_clocks"] += 1
        reset, valid, ready, last = [row[k] for k in ["reset", "valid", "ready", "last"]]
        target = row["phase"] == target_phase
        if self.name == "grid_in":
            expected_phase = 0 if cycle <= 68 else 1 if cycle <= 100676 else 5 if cycle <= 149841 else 10 if cycle <= 653139 else 11
            expected_target = 0 if cycle < 149842 else min(cycle - 149842, 503297)
            expected_reset = "1" if cycle <= 60 or 100689 <= cycle <= 103147 else "0"
            if (row["phase"], row["target_cycle"], reset) != (expected_phase, expected_target, expected_reset):
                self.error("fixture_lifecycle_metadata_error", row, expected_phase=expected_phase, expected_target_cycle=expected_target, expected_reset=expected_reset)
        if reset != "0":
            count["reset_asserted_clocks" if reset == "1" else "unknown_reset_clocks"] += 1
            if valid == "1":
                count["valid_during_reset_clocks"] += 1
                if self.name == "grid_in":
                    self.source_reset_valid_cycles.append(cycle)
                if ready == "1":
                    count["valid_ready_during_reset_not_counted_as_transfer"] += 1
            self.previous_stall = None
            return
        if valid not in {"0", "1"}:
            count["unknown_valid_clocks"] += 1
            if target:
                self.error("target_unknown_valid", row)
        if self.previous_stall is not None and self.name != "grid_in":
            previous = self.previous_stall
            current = tuple(row[k] for k in ["data", "keep", "last"])
            if valid != "1" or current != previous:
                count["hold_stability_violations"] += 1
                self.error("target_hold_stability" if target else "non_target_hold_stability", row, previous=list(previous), actual=list(current), valid=valid)
        self.previous_stall = tuple(row[k] for k in ["data", "keep", "last"]) if valid == "1" and ready == "0" else None
        if valid != "1":
            if last == "1":
                count["invalid_last_clocks_dont_care"] += 1
            return
        count["valid_asserted_clock_samples"] += 1
        if ready == "0":
            count["valid_not_ready_clocks"] += 1
        elif ready not in {"0", "1"}:
            count["valid_unknown_ready_clocks"] += 1
            if target:
                self.error("target_unknown_ready", row)
        value, keep = hex_value(row["data"], 16), hex_value(row["keep"], 2)
        known = value is not None and keep is not None and last in {"0", "1"}
        payload = None
        if known:
            payload = bytes((value >> (8 * lane)) & 255 for lane in range(8) if (keep >> lane) & 1)
        else:
            count["unknown_valid_payload_control_clocks"] += 1
            if target:
                self.error("target_unknown_valid_payload_or_control", row, data=row["data"], keep=row["keep"], last=last)
        # grid_in is a nonholding producer: every offered valid clock is a new word.
        if target and self.name == "grid_in" and payload is not None:
            self.offered_payload.extend(payload)
            self.offered_cycles.append(cycle)
            if last == "1":
                self.offered_ends.append(len(self.offered_payload))
        if ready != "1":
            return
        count["accepted_handshakes"] += 1
        if last == "1":
            count["accepted_tlast"] += 1
        if payload is None:
            return
        count["accepted_known_bytes"] += len(payload)
        if target:
            location = {k: row[k] for k in ["cycle", "time_ps", "target_cycle"]}
            if self.target_first is None:
                self.target_first = location
            self.target_last = location
            self.locations.append((len(self.payload), location))
            self.payload.extend(payload)
            self.keep_counts[row["keep"].upper()] += 1
            if last == "1":
                self.ends.append(len(self.payload))
                self.tlast_locations.append(location)

    def summary(self, expected, fragment_bytes):
        comparison = compare_stream(bytes(self.payload), self.ends, expected, fragment_bytes)
        divergence = comparison["first_payload_divergence"]
        if divergence is not None:
            index = divergence["byte_index"]
            location = next((loc for offset, loc in reversed(self.locations) if offset <= index), None)
            divergence["nearest_actual_handshake"] = location
        result = {
            "domain": self.domain,
            "sampled_rows": self.rows,
            "first_cycle": self.first_cycle,
            "last_cycle": self.last_cycle,
            "first_time_ps": self.first_time,
            "last_time_ps": self.last_time,
            "phase_counts": {key: dict(value) for key, value in self.phases.items()},
            "trace_or_protocol_error_counts": dict(self.errors),
            "first_errors": self.first_errors,
            "target_first_handshake": self.target_first,
            "target_last_handshake": self.target_last,
            "target_tlast_handshakes": self.tlast_locations,
            "target_accepted_keep_histogram": dict(self.keep_counts),
            "target_comparison": comparison,
            "hold_stability_checked": self.name != "grid_in",
        }
        if self.name == "grid_in":
            result["offered_target_comparison"] = compare_stream(bytes(self.offered_payload), self.offered_ends, expected, len(expected))
            result["offered_scope"] = "Every valid source clock, independent of ready; receiver producer is deliberately not held by the replay driver"
            expected_cycles = [244655 + symbol * 8768 + word for symbol in range(14) for word in range(870)]
            first_cycle_mismatch = next((i for i, (a, b) in enumerate(zip(self.offered_cycles, expected_cycles)) if a != b), None)
            if first_cycle_mismatch is None and len(self.offered_cycles) != len(expected_cycles):
                first_cycle_mismatch = min(len(self.offered_cycles), len(expected_cycles))
            result["fixture_cadence"] = {
                "source_cycle_convention": "Original fixture global cycle, starting at 1",
                "target_offered_cycle_sequence_exact": self.offered_cycles == expected_cycles,
                "first_offered_cycle_mismatch_index": first_cycle_mismatch,
                "expected_first_cycle": expected_cycles[0],
                "expected_last_cycle": expected_cycles[-1],
                "actual_first_cycle": self.offered_cycles[0] if self.offered_cycles else None,
                "actual_last_cycle": self.offered_cycles[-1] if self.offered_cycles else None,
                "full_653144_cycle_extent": self.first_cycle == 1 and self.last_cycle == 653144 and self.rows == 653144,
                "recorded_reset_valid_cycles": self.source_reset_valid_cycles,
                "recorded_reset_valid_cycles_exact": self.source_reset_valid_cycles == [100689, 100690],
                "dirty_prelude_valid_counts_exact": self.phases["1"]["valid_asserted_clock_samples"] == 4739 and self.phases["5"]["valid_asserted_clock_samples"] == 12,
                "lifecycle_metadata_exact": not self.errors["fixture_lifecycle_metadata_error"],
            }
        return result


def analyze(trace, expected_path, target_phase=10, output_stage="export_out", fragment_bytes=8192):
    expected = expected_path.read_bytes()
    if hashlib.sha256(expected).hexdigest() != EXPECTED_SHA256 or len(expected) != 97440:
        raise ValueError("Expected grid binary does not match the fixed 97440-byte fixture SHA-256")
    stages = {}
    rows = 0
    with trace.open(newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"Wrong CSV schema: {reader.fieldnames}; expected {COLUMNS}")
        for row in reader:
            rows += 1
            for key in ["cycle", "time_ps", "phase", "target_cycle"]:
                row[key] = int(row[key])
            for key in ["reset", "valid", "ready", "last"]:
                row[key] = bit(row[key])
            for key in ["data", "keep"]:
                row[key] = row[key].strip().upper()
            name = row["stage"]
            if name not in STAGES:
                raise ValueError(f"Unknown observer stage {name!r}")
            if row["domain"] != DOMAINS[name]:
                raise ValueError(f"Wrong clock domain {row['domain']!r} for stage {name}")
            stages.setdefault(name, Stage(name, row["domain"])).feed(row, target_phase)
    missing = [name for name in STAGES if name not in stages]
    if missing or output_stage not in stages:
        raise ValueError(f"Missing required stage(s): {missing}")
    result_stages = {}
    for name in STAGES:
        # Before fragmenter the expected frame is a single full-grid TLAST.
        size = fragment_bytes if name == output_stage else len(expected)
        result_stages[name] = stages[name].summary(expected, size)
    failures = []
    for name, obj in stages.items():
        for kind, count in obj.errors.items():
            if kind.startswith(("target_", "fixture_")) or kind in {"nonconsecutive_trace_cycle", "nonincreasing_time"}:
                failures.append({"stage": name, "kind": kind, "count": count})
    actual = result_stages[output_stage]["target_comparison"]
    first_stage_mismatch = next((name for name in STAGES if not result_stages[name]["target_comparison"]["payload_byte_exact"]), None)
    grid_offered = result_stages["grid_in"]["offered_target_comparison"]
    cadence = result_stages["grid_in"]["fixture_cadence"]
    cadence_pass = all(cadence[key] for key in ["target_offered_cycle_sequence_exact", "full_653144_cycle_extent", "recorded_reset_valid_cycles_exact", "dirty_prelude_valid_counts_exact", "lifecycle_metadata_exact"])
    stage_contract_pass = all_stage_contracts(result_stages)
    coverage_pass = trace_coverage(stages)
    passed = all(stage_contract_pass.values()) and all(coverage_pass.values()) and not failures and grid_offered["pass"] and cadence_pass
    return {
        "analysis_completed": True,
        "functional_pass": passed,
        "scope": "Fixed simulated complete grid through observed RX export AXIS stages; no physical UDP/network/RF or deployed-image equivalence claim",
        "trace": str(trace.resolve()),
        "trace_sha256": sha_file(trace),
        "expected": str(expected_path.resolve()),
        "expected_sha256": EXPECTED_SHA256,
        "target_phase": target_phase,
        "csv_rows": rows,
        "output_stage": output_stage,
        "output": actual,
        "target_or_trace_errors": failures,
        "fixture_cadence_pass": cadence_pass,
        "all_stage_contract_pass": all(stage_contract_pass.values()),
        "stage_contract_pass": stage_contract_pass,
        "all_stage_trace_coverage_pass": all(coverage_pass.values()),
        "stage_trace_coverage_pass": coverage_pass,
        "first_stage_with_accepted_payload_divergence": first_stage_mismatch,
        "stages": result_stages,
        "checker_controls": self_test(),
        "limitations": [
            "No equivalence claim for original unlogged invalid payloads or unknown startup control states",
            "All non-target and asserted-reset traffic is separately counted; target contract does not hide those observations",
            "Byte-exact comparison detects missing/extra/corrupted byte streams; identical-valued beats cannot uniquely establish internal transaction identity",
            "Pre-fragmenter stages are compared against one full-grid frame; post-fragmenter output is compared against 12 fragment boundaries",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", nargs="?", type=Path)
    parser.add_argument("expected", nargs="?", type=Path)
    parser.add_argument("--output", type=Path, help="New JSON path; existing file is refused")
    parser.add_argument("--target-phase", type=int, default=10)
    parser.add_argument("--output-stage", default="export_out", choices=STAGES)
    parser.add_argument("--fragment-bytes", type=int, default=8192)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-pass", action="store_true", help="Return status 1 for a completed but failed functional observation")
    args = parser.parse_args()
    if args.self_test:
        result = self_test()
    else:
        if args.trace is None or args.expected is None:
            parser.error("trace and expected are required unless --self-test is used")
        result = analyze(args.trace, args.expected, args.target_phase, args.output_stage, args.fragment_bytes)
    text = json.dumps(result, indent=2) + "\n"
    if args.output:
        with args.output.open("x") as handle:
            handle.write(text)
    print(text)
    if args.require_pass and not result.get("functional_pass", result.get("all_pass", False)):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
