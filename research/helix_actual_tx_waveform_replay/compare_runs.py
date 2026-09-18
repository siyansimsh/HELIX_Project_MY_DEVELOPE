#!/usr/bin/env python3
"""Parent-side independent transport/count/repeatability audit of finished traces."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = "b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def compare(a, b):
    first = None
    with a.open() as fa, b.open() as fb:
        for i, (la, lb) in enumerate(itertools.zip_longest(fa, fb), 1):
            if la != lb:
                first = {"line_one_based": i, "a": la, "b": lb}
                break
    return {"a_sha256": digest(a), "b_sha256": digest(b),
            "byte_equal": digest(a) == digest(b), "first_difference": first}


def counts(arm):
    definitions = {
        "udp.csv": [("input", "in_valid", "in_ready", "in_last", "in_data", 12180, 12),
                    ("demux", "demux_valid", "demux_ready", "demux_last", "demux_data", 12180, 12),
                    ("fragmenter", "frag_valid", "frag_ready", "frag_last", "frag_data", 12180, 1)],
        "rf.csv": [("cdc", "cdc_valid", "cdc_ready", "cdc_last", "cdc_data", 12180, 1),
                   ("tx_buffer", "buffer_valid", "buffer_ready", "buffer_last", "buffer_data", 12180, 1),
                   ("ofdm", "ofdm_valid", "ofdm_ready", "ofdm_last", "ofdm_data", 15472, 1),
                   # FIR-input TLAST is deliberately NOT an output-length expectation.
                   ("dac_valid_window", "dac_valid", None, "dac_last", "dac_data", 123776, None)]}
    result = {}
    for filename, defs in definitions.items():
        state = {d[0]: {"words": 0, "last_with_valid_ready": 0, "last_all_cycles": 0,
                        "unknown_accepted_data": 0, "unknown_valid_cycles": 0,
                        "stall_cycles": 0, "first_cycle": None, "last_cycle": None,
                        "stream": hashlib.sha256()} for d in defs}
        with (arm / filename).open() as f:
            for row in csv.DictReader(f):
                if row["reset"] != "0":
                    continue
                for name, valid, ready, last, data, _, _ in defs:
                    s = state[name]
                    s["unknown_valid_cycles"] += row[valid] not in ("0", "1")
                    s["last_all_cycles"] += row[last] == "1"
                    s["stall_cycles"] += row[valid] == "1" and ready is not None and row[ready] != "1"
                    if row[valid] != "1" or (ready and row[ready] != "1"):
                        continue
                    s["words"] += 1
                    s["last_with_valid_ready"] += row[last] == "1"
                    cycle = int(row["cycle"])
                    if s["first_cycle"] is None:
                        s["first_cycle"] = cycle
                    s["last_cycle"] = cycle
                    try:
                        s["stream"].update(int(row[data], 16).to_bytes(8, "little"))
                    except ValueError:
                        s["unknown_accepted_data"] += 1
        for name, _, _, _, _, words, last in defs:
            s = state[name]
            s["known_stream_sha256"] = s.pop("stream").hexdigest()
            s["bytes"] = s["words"] * 8
            s["expected_words"] = words
            s["expected_last_with_valid_ready"] = last
            s["count_pass"] = s["words"] == words
            s["last_pass"] = None if last is None else s["last_with_valid_ready"] == last
            s["original_grid_byte_exact"] = (s["known_stream_sha256"] == PIN
                                               and s["unknown_accepted_data"] == 0) if words == 12180 else None
            result[name] = s
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a", type=Path)
    ap.add_argument("b", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(HERE) or out.exists():
        raise RuntimeError("refuse output outside bundle or overwrite")
    for arm in (args.a, args.b):
        receipt = json.loads((arm / "receipts/process.json").read_text())
        if receipt["returncode"] != 0 or not receipt["receipt"]:
            raise RuntimeError("only completed simulations may be compared")
    traces = {name: compare(args.a / name, args.b / name)
              for name in ("udp.csv", "rf.csv", "ofdm.csv", "upsample.csv")}
    a, b = counts(args.a), counts(args.b)
    report = {"scope": "cold single-slot digital trace equality/counts, not live RF or numerical correctness",
              "a": str(args.a), "b": str(args.b), "fixture_sha256": PIN,
              "traces": traces, "all_four_traces_byte_equal": all(t["byte_equal"] for t in traces.values()),
              "a_counts": a, "b_counts": b, "stage_metrics_equal": a == b,
              "warning": "Repeatability PASS does not imply functional PASS. Inspect counts, numerical reference, and DAC invalid cycles separately."}
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"all_four_traces_byte_equal": report["all_four_traces_byte_equal"],
                      "stage_metrics_equal": report["stage_metrics_equal"], "a_counts": a}, indent=2))


if __name__ == "__main__":
    main()
