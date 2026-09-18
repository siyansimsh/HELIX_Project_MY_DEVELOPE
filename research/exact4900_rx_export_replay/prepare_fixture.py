#!/usr/bin/env python3
"""Reconstruct a cadence/reset-preserving RX-grid replay; never edit old evidence."""
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path


PINS = {
    "inputs/packet_cycles.txt": "ab5a25f3ce950613a270822a352697a23efe2284ad7d0ede0fe345458ef29e39",
    "trace/stages.csv": "8211640eea13574776f63439d9e85fcf530027fc2a120c95c5bbdc55a708c374",
    "analysis/rx7_2x_grid_sim.bin": "c0a2f2fec16eb0f0db07a943f0bab9c47a338d914d31dd70abaa7da8935d35c0",
    "inputs/grid_tb.vhd": "8493174d27d9917b3d168cc0fbad604f8ad63f0acc71ba90ea4b6cc56b392ae8",
}


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for part in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def bit(value):
    value = value.strip().strip("'").upper()
    if value not in {"0", "1", "X", "U", "Z", "W", "L", "H", "-"}:
        raise ValueError(f"Invalid std_logic value: {value}")
    return value


def prepare(source, output):
    if output.exists():
        raise FileExistsError(f"Refusing an existing output directory: {output}")
    actual = {key: sha(source / key) for key in PINS}
    if actual != PINS:
        raise ValueError(f"Fixture pin mismatch: {actual}")
    events = {}
    phase_counts = collections.Counter()
    target_words = []
    target_cycles = []
    reset_events = []
    with (source / "trace/stages.csv").open() as handle:
        for row in csv.DictReader(handle):
            if row["stage"] != "grid":
                continue
            cycle = int(row["cycle"])
            if cycle in events:
                raise ValueError(f"Duplicate grid event at cycle {cycle}")
            event = {
                "phase": int(row["phase"]),
                "target_cycle": int(row["target_cycle"]),
                "reset": bit(row["reset"]),
                "valid": bit(row["valid"]),
                "last": bit(row["last"]),
                "data": (row["data_q"] + row["data_i"]).upper(),
            }
            if len(event["data"]) != 16:
                raise ValueError(f"Not a 64-bit grid event: {event}")
            events[cycle] = event
            phase_counts[str(event["phase"])] += 1
            if event["reset"] == "1":
                reset_events.append(cycle)
            if event["phase"] == 10 and event["valid"] == "1":
                target_words.append(int(event["data"], 16).to_bytes(8, "little"))
                target_cycles.append(cycle)
    expected = (source / "analysis/rx7_2x_grid_sim.bin").read_bytes()
    if b"".join(target_words) != expected or len(expected) != 97440:
        raise ValueError("Original target event bytes do not equal pinned grid binary")
    if reset_events != [100689, 100690]:
        raise ValueError(f"Changed dirty-reset grid events: {reset_events}")

    output.mkdir(parents=True, exist_ok=False)
    phases = {}
    total = 0
    used_events = set()
    with (source / "inputs/packet_cycles.txt").open() as handle, (output / "grid_cycles.txt").open("x") as out:
        for line in handle:
            fields = line.split()
            if len(fields) != 7:
                raise ValueError(f"Bad original per-cycle input row: {line!r}")
            cycle, phase, target = map(int, fields[:3])
            reset = bit(fields[3])
            total += 1
            if cycle != total:
                raise ValueError(f"Missing/repeated source cycle: expected {total}, got {cycle}")
            event = events.get(cycle)
            valid, last, data = "0", "0", "XXXXXXXXXXXXXXXX"
            if event:
                if (event["phase"], event["target_cycle"], event["reset"]) != (phase, target, reset):
                    raise ValueError(f"Lifecycle metadata mismatch at cycle {cycle}")
                valid, last, data = event["valid"], event["last"], event["data"]
                used_events.add(cycle)
            out.write(f"{cycle} {phase} {target} {reset} {valid} {last} {data}\n")
            p = phases.setdefault(str(phase), {"first_cycle": cycle, "first_target_cycle": target, "reset_asserted_cycles": 0})
            p.update(last_cycle=cycle, last_target_cycle=target)
            p["reset_asserted_cycles"] += reset == "1"
    if total != 653144 or used_events != set(events):
        raise ValueError("Reconstruction missed cycles or grid events")
    metadata = {
        "status": "PASS",
        "source_directory": str(source.resolve()),
        "source_sha256": actual,
        "cycles": total,
        "grid_cycles_sha256": sha(output / "grid_cycles.txt"),
        "format": "cycle phase target_cycle reset_asserted valid last 64bit_hex_Q_concat_I",
        "clock_period_ps": 4069,
        "observation_semantics": "Original grid_tb observe samples pre-update values on rising_edge(clk); present replay row before the identically numbered consumer rising edge, with no extra +1 cycle.",
        "valid_cadence_and_reset_preserved": True,
        "invalid_payload": "Unavailable in original event-only trace; X padding is explicit, not actual original invalid payload.",
        "omitted_event_controls": "Original grid logger emits when valid OR last OR trigger = 1. Missing rows reconstruct valid=0,last=0; initial unknown controls are not retained, so no all-port/unknown-state equivalence is claimed.",
        "target_bytes": len(expected),
        "target_words": len(target_words),
        "target_first_global_cycle": target_cycles[0],
        "target_last_global_cycle": target_cycles[-1],
        "target_valid_cycle_deltas": dict(collections.Counter(str(b - a) for a, b in zip(target_cycles, target_cycles[1:]))),
        "all_grid_events_by_phase": dict(phase_counts),
        "grid_events_during_reset": reset_events,
        "phases": phases,
        "scope": "Existing candidate/10392/single-PSS simulated OFDM grid including dirty lifecycle prelude; not live ADC evidence and not deployed golden RTL.",
    }
    with (output / "metadata.json").open("x") as out:
        json.dump(metadata, out, indent=2)
        out.write("\n")
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Original grid_003 run directory")
    parser.add_argument("output", type=Path, help="New, nonexistent inputs directory")
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.output), indent=2))


if __name__ == "__main__":
    main()
