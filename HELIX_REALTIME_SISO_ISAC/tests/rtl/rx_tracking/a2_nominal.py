"""Check the four finite SENSE lengths against their actual DAC source and AXI FIFO."""
import argparse
import json
from pathlib import Path

from a2_measure_gains import digest
from boundary_capture import SLOT, SUB, TX_FIXTURE_SHA, tx_evidence


def check_run(root, n, name):
    folder = root / name
    path = folder / "RECEIPT.json"
    run = json.loads(path.read_bytes())
    tx = (SUB / "results/rx_tracking_boundary_001" / f"tx{n}_allbus"
          if n <= 2 else SUB / f"results/p3pdu_tx{n}_001")
    tx_receipt_sha = digest(tx / "RECEIPT.json")
    first, last, words, reference = tx_evidence(tx, n)
    fixture = run["fixture"]
    rows = (line.split() for line in (folder / "events.tsv").read_text().splitlines())
    fifo = [(int(row[1]), int(row[2])) for row in rows if row and row[0] == "FIFO"]
    frames = run["frames"]
    ticks = [tick for _, tick in fifo]
    intervals = [b - a for a, b in zip(ticks, ticks[1:])]
    opens, finishes = run["agc_opens"], run["agc_finishes"]
    same_count = len(fifo) == len(frames) == len(opens) == len(finishes) == n
    checks = {
        "qualified_receiver": (run["status"], run["mode"], run["role"], run["n"]) == ("PASS", "ON", "SENSE", n),
        "tx_identity": (fixture["tx_receipt"] == tx_receipt_sha and fixture["tx_reference"] == digest(reference)
                        and fixture["tx_frames_sha256"] == words),
        "finite_dac": last - first + 1 == n * SLOT,
        "window_count": same_count,
        "axi_pop": [seq for seq, _ in fifo] == list(range(1, n + 1)) and ticks == run["stamps"],
        "cadence": intervals == [SLOT] * (n - 1),
        "agc_edges": same_count and all(begin == tick + 1 and end - begin == SLOT - 8
                                        for tick, begin, end in zip(ticks, opens, finishes, strict=True)),
    }
    raw_bytes = 0
    packets_ok = True
    for i, frame in enumerate(frames):
        packet = folder / f"Packet_{i}.bin"
        size = packet.stat().st_size
        raw_bytes += size
        if size != 97440 or digest(packet) != frame["sha256"]:
            packets_ok = False
    checks["raw"] = packets_ok and raw_bytes == n * 97440
    return dict(n=n, pass_checks=all(checks.values()), checks=checks, dac_beats=last-first+1,
                raw_bytes=raw_bytes, frames=frames, first_stamp=ticks[0] if ticks else None,
                last_stamp=ticks[-1] if ticks else None, verified_intra_burst_intervals=intervals.count(SLOT),
                adc_sha256=fixture["adc"], tx_receipt_sha256=tx_receipt_sha,
                receiver_receipt=str(path.relative_to(root)), receiver_receipt_sha256=digest(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root.resolve()
    runs = [(1, "sense1_on"), (2, "sense2_on"), (16, "sense16_on_002"), (64, "sense64_on_002")]
    cases = [check_run(root, n, name) for n, name in runs]
    passed = all(case["pass_checks"] for case in cases)
    result = dict(status="PASS" if passed else "FAIL",
                  scope="matched digital finite TX source to complete A2 SSB, demod, raw and AXI FIFO",
                  known_tx_sha256=TX_FIXTURE_SHA, simulated_slot_rf_ticks=SLOT, cases=cases)
    with (root / "REPLAY_LENGTHS.json").open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(result["status"], [(case["n"], case["dac_beats"]) for case in cases], flush=True)
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
