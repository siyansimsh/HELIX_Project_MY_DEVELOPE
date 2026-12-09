"""Grade a matched ON/OFF pair with the actual AGC multiplier clamped in XSim."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def observed(path, mode):
    result = json.loads((path / "RECEIPT.json").read_bytes())
    if (result["mode"], result["status"], result["frozen_effective_gain"],
            result["injected_second_C_offset"]) != (mode, "PASS", True, None):
        raise ValueError("Expected a complete, natural-PSS, fixed-multiplier simulation")
    if sha(path / "effective_gain.tsv.gz") != result["effective_trace_sha256"]:
        raise ValueError("Measured multiplier trace changed")
    detector = [int(line.split()[1]) for line in (path / "events.tsv").read_text().splitlines()
                if line.startswith("DETECTOR ")]
    if detector != result["inputs"] or len(detector) != 2:
        raise ValueError("Actual detector did not supply both openings")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("off", type=Path)
    parser.add_argument("on", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    off = observed(args.off, "OFF")
    on = observed(args.on, "ON")
    identity = ("adc_sha256", "tx_sha256", "fixed_gain_q8", "role", "inputs")
    if any(off[k] != on[k] for k in identity):
        raise ValueError("Different stimuli, detector events or multiplier settings")
    offsets = {k: [y-x for x, y in zip(off[k], on[k], strict=True)]
               for k in ("agc_starts", "agc_finishes", "stamps")}
    frames = []
    for i in range(2):
        name = f"Packet_{i}.bin"
        files = (args.off / name, args.on / name)
        data = [f.read_bytes() for f in files]
        hashes = [sha(f) for f in files]
        if hashes != [r["raw"][i]["wire_sha256"] for r in (off, on)]:
            raise ValueError("Wire payload changed")
        if any(len(packet) != 97440 for packet in data):
            raise ValueError("Incomplete wire grid")
        frames.append(dict(ordinal=i, bytes_compared=len(data[0]),
                           different_bytes=sum(x != y for x, y in zip(*data, strict=True)),
                           off_sha256=hashes[0], on_sha256=hashes[1]))
    success = all(row["different_bytes"] == 0 for row in frames) and all(
        values == [32, 32] for values in offsets.values())
    result = dict(status="PASS" if success else "FAIL",
                  scope="complete ADC to AGC to real detector to packet RAM, demod FFT and FIFO",
                  role=on["role"], positive_multiplier_q8=on["fixed_gain_q8"],
                  tx_sha256=on["tx_sha256"], adc_sha256=on["adc_sha256"],
                  detector_ticks=on["inputs"], on_minus_off_physical_ticks=offsets,
                  grids=frames, off_receipt_sha256=sha(args.off / "RECEIPT.json"),
                  on_receipt_sha256=sha(args.on / "RECEIPT.json"))
    with args.output.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(result["status"], frames)
    if not success:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
