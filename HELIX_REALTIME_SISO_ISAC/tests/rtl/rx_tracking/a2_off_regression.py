"""Compare A2 OFF and the frozen P3PDUA SENSE and COMM simulations."""
import hashlib
import json
from pathlib import Path


SUB = Path(__file__).resolve().parents[3]
RESULTS = SUB / "results"
OUT = RESULTS / "rx_tracking_a2_impl_001"
EDGE_NAMES = {
    "PSS": "DETECTOR",
    "MARKER": "AGC_START",
    "PACKET_LAST": "AGC_FINISH",
    "GRID_LAST": "GRID",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def events(path):
    result = {}
    for line in path.read_text().splitlines():
        key, tick, *_ = line.split()
        result.setdefault(key, []).append(int(tick))
    return result


def compare(role, source, original):
    replay = OUT / (role.lower() + "_off")
    source_receipt = json.loads((source / "RECEIPT.json").read_bytes())
    receipt = json.loads((replay / "RECEIPT.json").read_bytes())
    if (receipt["status"], receipt["mode"], receipt["role"]) != ("PASS", "OFF", role):
        raise ValueError(f"Unexpected {role} receipt")
    if (receipt["tx_sha256"], receipt["adc_sha256"]) != (
            source_receipt["waveform_sha256"], source_receipt["adc_sha256"]):
        raise ValueError(f"{role} stimulus mismatched")
    reference = events(original / "rx_events.tsv")
    actual = events(replay / "events.tsv")
    if any(reference[old] != actual[new] for old, new in EDGE_NAMES.items()):
        raise ValueError(f"{role} detector, publication, TLAST or FFT edge changed")
    if actual["FIFO"] != [1, 2] or len(receipt["stamps"]) != 2:
        raise ValueError(f"{role} stamp sequence")
    if [t + 1 for t in receipt["stamps"]] != actual["AGC_START"]:
        raise ValueError(f"{role} measured stamp edges")
    differences = []
    for i, frame in enumerate(receipt["raw"]):
        filename = f"Packet_{i}.bin"
        parent = (original / filename).read_bytes()
        candidate = (replay / filename).read_bytes()
        if len(candidate) != 97440 or candidate != parent or sha(replay / filename) != frame["wire_sha256"]:
            raise ValueError(f"{role} {filename} differs from its nominal P3PDUA wire capture")
        differences.append({"ordinal": i, "bytes_compared": len(candidate),
                            "different_bytes": 0, "common_sha256": frame["wire_sha256"]})
    if len(differences) != 2:
        raise ValueError(f"{role} grid count")
    return {"role": role, "tx_sha256": receipt["tx_sha256"], "adc_sha256": receipt["adc_sha256"],
            "baseline_directory": str(original.relative_to(SUB)),
            "candidate_directory": str(replay.relative_to(SUB)),
            "reference_events_sha256": sha(original / "rx_events.tsv"),
            "candidate_events_sha256": sha(replay / "events.tsv"),
            "reference_receipt_sha256": sha(original / "RECEIPT.json"),
            "candidate_receipt_sha256": sha(replay / "RECEIPT.json"),
            "source_receipt_sha256": sha(source / "RECEIPT.json"),
            "common_edges": reference, "fifo_physical_ticks": receipt["stamps"], "grids": differences}


def main():
    source = RESULTS / "rx_tracking_boundary_003"
    comparisons = [
        compare("SENSE", source / "frame101_front", RESULTS / "rx_tracking_boundary_002/frame101_tail"),
        compare("COMM", source / "comm_front", source / "comm_front"),
    ]
    result = {"status": "PASS", "scope": "closed-loop functional XSim, packet-level OFF, N=2 per role",
              "bytes_compared": sum(g["bytes_compared"] for c in comparisons for g in c["grids"]),
              "different_bytes": 0, "roles": comparisons}
    path = OUT / "OFF_REGRESSION.json"
    encoded = json.dumps(result, indent=2) + "\n"
    if path.exists():
        if path.read_text() != encoded:
            raise ValueError("Existing OFF regression receipt differs")
    else:
        with path.open("x") as f:
            f.write(encoded)
    print(f'OFF: 4 grids, {result["bytes_compared"]} bytes, 0 differences')


if __name__ == "__main__":
    main()
