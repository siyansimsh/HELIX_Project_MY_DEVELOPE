#!/usr/bin/env python3
"""Independent raw trace equality, ingress completeness and lifecycle audit."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = "b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def compare(a, b):
    first = None
    with a.open() as fa, b.open() as fb:
        for index, (ra, rb) in enumerate(itertools.zip_longest(fa, fb), 1):
            if ra != rb:
                first = {"line_one_based": index, "a": ra, "b": rb}
                break
    ha, hb = sha(a), sha(b)
    return {"a_sha256": ha, "b_sha256": hb, "byte_equal": ha == hb,
            "first_difference": first}


def stage(path, valid, ready, data, last, words_per_slot, prefix=False):
    payload, cycles, last_indexes, unknown = bytearray(), [], [], []
    with path.open() as f:
        for row in csv.DictReader(f):
            if row["reset"] != "0" or row[valid] != "1" or (ready and row[ready] != "1"):
                continue
            cycle = int(row["cycle"])
            if row[last] == "1":
                last_indexes.append({"accepted_word_index": len(cycles), "cycle": cycle})
            try:
                payload.extend(int(row[data], 16).to_bytes(8, "little"))
            except ValueError:
                unknown.append(cycle)
                payload.extend(b"\x00" * 8)  # explicit invalid placeholder; never permits equality PASS
            cycles.append(cycle)
    slots = []
    for number in range(2):
        start, end = number * words_per_slot, (number + 1) * words_per_slot
        block = payload[start * 8:end * 8]
        c = cycles[start:end]
        h = hashlib.sha256(block).hexdigest()
        slots.append({"slot": number, "bytes": len(block), "words": len(c), "sha256": h,
                      "first_cycle": c[0] if c else None, "last_cycle": c[-1] if c else None,
                      "original_grid_exact": (h == PIN and not unknown) if prefix else None})
    return {"words": len(cycles), "expected_words": words_per_slot * 2,
            "count_pass": len(cycles) == words_per_slot * 2, "unknown_accepted_cycles": unknown,
            "slot_groups_by_expected_word_count": slots, "tlast_accepted_indexes": last_indexes,
            "all_known_data_sha256": hashlib.sha256(payload).hexdigest(),
            "grouping_limit": "Count-based grouping is checked by total count, TLAST and payload SHA, not assumed to prove framing."}


def audit(arm):
    specs = {
        "input": ("udp.csv", "in_valid", "in_ready", "in_data", "in_last", 12180, True),
        "demux": ("udp.csv", "demux_valid", "demux_ready", "demux_data", "demux_last", 12180, True),
        "fragmenter": ("udp.csv", "frag_valid", "frag_ready", "frag_data", "frag_last", 12180, True),
        "cdc": ("rf.csv", "cdc_valid", "cdc_ready", "cdc_data", "cdc_last", 12180, True),
        "tx_buffer": ("rf.csv", "buffer_valid", "buffer_ready", "buffer_data", "buffer_last", 12180, True),
        "ofdm": ("rf.csv", "ofdm_valid", "ofdm_ready", "ofdm_data", "ofdm_last", 15472, False),
        "dac_valid_window": ("rf.csv", "dac_valid", None, "dac_data", "dac_last", 123776, False)}
    result = {name: stage(arm / spec[0], *spec[1:]) for name, spec in specs.items()}
    reset_cycles, lows, source_events = [], [], []
    with (arm / "udp.csv").open() as f:
        for row in csv.DictReader(f):
            cycle = int(row["cycle"])
            if row["reset"] == "1":
                reset_cycles.append(cycle)
            if cycle >= 564 and row["trigger"] == "0":
                lows.append(cycle)
            if row["in_valid"] == "1" and row["in_ready"] == "1" and int(row["index"]) % 12180 == 0:
                source_events.append({"cycle": cycle, "global_index": int(row["index"]),
                                      "completed_level": row["completed"]})
    # The inherited TB assigns reset/trigger on negedge, following its logged cycle convention.
    result["lifecycle"] = {"asserted_reset_cycles": reset_cycles,
                           "no_reset_after_initial_release": not any(c > 64 for c in reset_cycles),
                           "trigger_low_cycles_after_first_arm": lows,
                           "trigger_low_count": len(lows), "source_first_accepts": source_events,
                           "fresh_processed_events": []}
    with (arm / "lifecycle.csv").open() as f:
        result["lifecycle"]["fresh_processed_events"] = [r for r in csv.DictReader(f) if r["event"] == "SLOT_PROCESSED"]
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a", type=Path)
    ap.add_argument("b", type=Path)
    args = ap.parse_args()
    out = HERE / "INDEPENDENT_AUDIT.json"
    if out.exists():
        raise RuntimeError("refuse to overwrite audit")
    for arm in (args.a, args.b):
        receipt = json.loads((arm / "receipts/process.json").read_text())
        if receipt["returncode"] != 0 or not receipt["receipt"]:
            raise RuntimeError("audit requires a closed, completed process")
    comparisons = {name: compare(args.a / name, args.b / name)
                   for name in ("udp.csv", "rf.csv", "ofdm.csv", "upsample.csv", "lifecycle.csv")}
    a, b = audit(args.a), audit(args.b)
    result = {"scope": "two-slot raw equality/completeness, not analog RF or numerical oracle",
              "a": str(args.a), "b": str(args.b), "trace_comparisons": comparisons,
              "all_five_traces_byte_equal": all(c["byte_equal"] for c in comparisons.values()),
              "a_metrics": a, "b_metrics": b, "metrics_equal": a == b}
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"all_five_traces_byte_equal": result["all_five_traces_byte_equal"],
                      "metrics_equal": result["metrics_equal"],
                      "a_stage_words": {k: v["words"] for k, v in a.items() if "words" in v},
                      "output": str(out)}, indent=2))


if __name__ == "__main__":
    main()
