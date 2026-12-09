"""Relate the first IQ use of each measured AGC multiplier code to published windows."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from bisect import bisect_right
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_changes(path, lane=None):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="") as source:
        changes = []
        previous = 256
        for row in csv.DictReader(source, delimiter="\t"):
            if lane is not None and int(row["lane"]) != lane:
                continue
            tick, old, new = (int(row[k]) for k in ("first_used_tick", "old_q8", "new_q8"))
            if previous != old or old == new or not 0 <= new <= 2047 or (changes and tick <= changes[-1][0]):
                raise ValueError(f"Invalid effective gain transition at {path}:{tick}")
            changes.append((tick, old, new))
            previous = new
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=["COMM", "SENSE"])
    parser.add_argument("off", type=Path)
    parser.add_argument("on", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--paired-feedback", type=Path, help="recorded start/finish replay through the same AGC RTL")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    fields = ["mode", "ordinal", "start", "tlast", "q8_before_start", "q8_at_start",
              "q8_at_tlast", "effective_changes_inside", "changes_inside_tick_old_new"]
    window_file = args.output / "WINDOWS.tsv"
    event_file = args.output / "ALL_CHANGES.tsv.gz"
    result = {"role": args.role, "gain_units": "positive Q8, unity 256", "interval": "closed [start,tlast]",
              "first_used_tick": "RF rising edge where the registered IQ multiplier samples this code",
              "modes": {}}
    with (window_file.open("x", newline="") as window_out, event_file.open("xb") as file_out,
          gzip.GzipFile(filename="", fileobj=file_out, mode="wb", mtime=0) as zipped,
          io.TextIOWrapper(zipped, encoding="ascii", newline="") as event_out):
        windows = csv.writer(window_out, delimiter="\t", lineterminator="\n")
        events = csv.writer(event_out, delimiter="\t", lineterminator="\n")
        windows.writerow(fields)
        intervals = None
        for lane, (mode, folder) in enumerate((("OFF", args.off), ("ON", args.on))):
            receipt = json.loads((folder / "RECEIPT.json").read_bytes())
            if (receipt["status"], receipt["role"], receipt["mode"]) != ("PASS", args.role, mode):
                raise ValueError(f"Unqualified simulation: {folder}")
            starts = receipt.get("agc_opens", receipt.get("agc_starts"))
            finishes = receipt["agc_finishes"]
            pairs = list(zip(starts, finishes, strict=True))
            if any(start > end or (i and start <= finishes[i-1]) for i, (start, end) in enumerate(pairs)):
                raise ValueError("Overlapping or malformed markers")
            if intervals is None:
                intervals = len(pairs)
                events.writerow(["mode", "first_used_tick", "old_q8", "new_q8"] +
                                [f"w{i}_{key}" for i in range(intervals) for key in ("dt_start", "dt_tlast")])
            if intervals != len(pairs):
                raise ValueError("Different ON/OFF window counts")
            if args.paired_feedback:
                feedback = json.loads((args.paired_feedback / "RECEIPT.json").read_bytes())
                source = args.paired_feedback / "changes.tsv"
                if (digest(source) != feedback["changes_sha256"] or
                    digest(folder / "events.tsv") != feedback[mode.lower() + "_events"]):
                    raise ValueError("Feedback trace binding")
                transitions = read_changes(source, lane)
            else:
                source = folder / "effective_gain.tsv.gz"
                if digest(source) != receipt.get("gain_trace_sha256", receipt.get("effective_trace_sha256")):
                    raise ValueError("Direct multiplier trace binding")
                transitions = read_changes(source)
            ticks = [row[0] for row in transitions]
            codes = [256] + [row[2] for row in transitions]
            for tick, old, new in transitions:
                events.writerow([mode,tick,old,new] + [tick-edge for pair in pairs for edge in pair])
            by_window = []
            for ordinal, (start, end) in enumerate(pairs):
                before, first, last = [bisect_right(ticks, t) for t in (start-1, start, end)]
                inside = transitions[before:last]
                row = [mode, ordinal, start, end, codes[before], codes[first], codes[last], len(inside),
                       ",".join(f"{t}:{a}>{b}" for t,a,b in inside)]
                windows.writerow(row)
                by_window.append(dict(zip(fields, row, strict=True)))
            result["modes"][mode] = {"events_sha256": digest(folder/"events.tsv"),
                    "receipt_sha256": digest(folder/"RECEIPT.json"), "changes_source_sha256": digest(source),
                    "total_gain_changes": len(ticks), "transitions_inside": sum(w["effective_changes_inside"] for w in by_window),
                    "windows": by_window}
    result["stability_status"] = "FAIL" if any(r["transitions_inside"] for r in result["modes"].values()) else "PASS"
    result["sha256"] = {p.name: digest(p) for p in (window_file,event_file)}
    (args.output/"RECEIPT.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
