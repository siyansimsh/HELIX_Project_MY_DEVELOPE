"""Grade effective AGC changes against the first cyclic prefix of each accepted window."""
import argparse
import csv
import gzip
import json
import re
from bisect import bisect_left, bisect_right
from pathlib import Path

from a2_measure_gains import digest


SUB = Path(__file__).resolve().parents[3]
RF_HZ = 245_760_000
BASEBAND_HZ = 61_440_000


def cp_configuration():
    uart = SUB / "results/p3_lab_20261208_P3PDUA_boot1/uart.tsv"
    values = {int(word) for word in re.findall(r"Address:B0007000 Value:(\d+)", uart.read_text())}
    if values != {0x392190}:
        raise ValueError(f"Unexpected OFDM control word(s): {values}")
    word = values.pop()
    first, other = word & 0x1FF, (word >> 9) & 0x1FF
    if RF_HZ % BASEBAND_HZ or (first, other) != (400, 144):
        raise ValueError("Unexpected LOW profile")
    directory, = (SUB / "results/p3p_build_001").glob("*/" + "*.gen/sources_1/bd/design_1/ipshared/981b/src")
    demod = directory / "OFDM_demod_TOP_v3.vhd"
    return dict(control_hex=f"0x{word:08X}", register_address="0xB0007000",
                uart_sha256=digest(uart), rf_hz=RF_HZ, complex_sample_rate=BASEBAND_HZ,
                first_samples=first, remaining_samples=other, first_rf_ticks=first * (RF_HZ // BASEBAND_HZ),
                remaining_rf_ticks=other * (RF_HZ // BASEBAND_HZ), demod=str(demod.relative_to(SUB)),
                demod_sha256=digest(demod))


def analyze(source, cp):
    receipt = json.loads((source / "RECEIPT.json").read_bytes())
    path = source / "ALL_CHANGES.tsv.gz"
    windows_path = source / "WINDOWS.tsv"
    if any(digest(file) != receipt["sha256"][file.name] for file in (path, windows_path)):
        raise ValueError("Gain ledger identity changed")
    by_mode = {"ON": [], "OFF": []}
    with gzip.open(path, "rt", newline="") as stream:
        for event in csv.DictReader(stream, delimiter="\t"):
            by_mode[event["mode"]].append(tuple(int(event[k]) for k in ("first_used_tick", "old_q8", "new_q8")))
    result = []
    for mode, changes in by_mode.items():
        ticks = [row[0] for row in changes]
        if ticks != sorted(set(ticks)) or len(changes) != receipt["modes"][mode]["total_gain_changes"]:
            raise ValueError(f"Incomplete {mode} multiplier trace")
        for window in receipt["modes"][mode]["windows"]:
            start, end = window["start"], window["tlast"]
            if end - start < cp["first_rf_ticks"]:
                raise ValueError("Incomplete published window")
            events = [{"rf_tick": t, "dt_start": t-start, "dt_tlast": t-end, "old_q8": old, "new_q8": new}
                      for t, old, new in changes[bisect_left(ticks, start):bisect_right(ticks, end)]]
            if len(events) != window["effective_changes_inside"]:
                raise ValueError("Effective changes disagree with their source window")
            # P3PDUA's unlocked AGC updates the gain bank on the marker edge.
            # The IQ multiplier can first consume a new value on that edge or the next.
            after_first_cp = sum(event["dt_start"] >= cp["first_rf_ticks"] for event in events)
            away_from_start = sum(event["dt_start"] not in (0, 1) for event in events)
            result.append(dict(mode=mode, ordinal=window["ordinal"], start=start, tlast=end,
                cp_first=start, cp_last=start+cp["first_rf_ticks"]-1, q8_before=window["q8_before_start"],
                q8_start=window["q8_at_start"], q8_end=window["q8_at_tlast"], events=events,
                changes_after_first_cp=after_first_cp, changes_outside_start_pipeline=away_from_start))
    return dict(role=receipt["role"], status="PASS" if all(not (r["changes_after_first_cp"] or
                r["changes_outside_start_pipeline"]) for r in result) else "FAIL",
                original_closed_window_grade=receipt["stability_status"], source_sha256=digest(source/"RECEIPT.json"),
                all_changes_sha256=digest(path), windows=result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    cp = cp_configuration()
    result = analyze(args.source, cp)
    result["cp"] = cp
    result["clock_reference"] = "First RF edge on which the IQ multiplier samples gain_b1, relative to the same window's physical marker and TLAST. This is a control-edge test; it does not assign a post-FFT RE to an ADC sample."
    args.output.mkdir(exist_ok=False)
    with (args.output / "RECEIPT.json").open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(result["role"], result["status"], len(result["windows"]), "published ON/OFF windows")


if __name__ == "__main__":
    main()
