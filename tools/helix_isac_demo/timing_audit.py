"""Read-only timing census of the saved 2026-11-11 conducted MP4 campaign.

No board access, RF command, decoder invocation, or receipt modification.
Run from the repository root with ``python3 -m tools.helix_isac_demo.timing_audit``.
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
from statistics import mean, median


REPO = Path(__file__).resolve().parents[2]
CAMPAIGN = REPO / "results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001"
PREFIX = "P3MOV_bf67d7cb66a0_A10_"
CHUNKS_PER_TRANSFER = 47


def _json(path: Path):
    return json.loads(path.read_text())


def _command(row: dict[str, str]) -> str:
    return bytes.fromhex(row["prefix_hex"]).decode("ascii", "ignore").strip()


def _utc_ns(value: str) -> int:
    return round(datetime.fromisoformat(value).timestamp() * 1_000_000_000)


def _stats(values: list[float]) -> dict[str, float | int]:
    if not values:
        raise ValueError("empty timing population")
    return {
        "n": len(values),
        "min": min(values),
        "median": median(values),
        "mean": mean(values),
        "max": max(values),
    }


def _one(batch: str, index: int) -> dict[str, float]:
    parent = CAMPAIGN / f"{PREFIX}{batch}"
    child = CAMPAIGN / f"{PREFIX}{batch}_C{index}"
    row = _json(parent / f"CHUNK_{index}_RESULT.json")
    if row["wire_index"] != index or row["classification"] != "RX72_CAPTURE_CONTRACT_PASS":
        raise ValueError(f"unexpected chunk identity/classification: {batch} C{index}")

    with (child / "LOW_TIME_OBSERVER.csv").open(newline="") as stream:
        trace = list(csv.DictReader(stream))
    meta = _json(child / "LOW_TIME_OBSERVER.csv.meta.json")
    observed = _json(child / "LOW_TIME_OBSERVATION_RESULT.json")
    if (
        len(trace) != meta["records"]
        or meta["overflow"] != 0
        or observed["status"] != "COMPLETE"
        or observed["errors"]
        or len(observed["transactions"]) != 2
        or any(t["records"] != 12 or t["payload_bytes"] != 97_440 for t in observed["transactions"])
    ):
        raise ValueError(f"incomplete LOW_TIME_OBSERVER: {batch} C{index}")

    first = int(trace[0]["enter_mono_ns"])
    last = int(trace[-1]["return_mono_ns"])
    control = [r for r in trace if r["kind"] == "1" and r["destination_port"] == "10000"]
    if _command(trace[0]) != "initPlatform":
        raise ValueError(f"first socket is not initPlatform: {batch} C{index}")
    tx = [int(r["enter_mono_ns"]) for r in control if _command(r) == "triggerTX 97440"]
    if len(tx) != 2:
        raise ValueError(f"expected priming and measured triggerTX: {batch} C{index}")

    transport = _json(child / "engine/transport/Packet_0_transport.json")
    if transport["receive"]["status"] != "complete" or transport["receive"]["received_bytes"] != 97_440:
        raise ValueError(f"incomplete grid: {batch} C{index}")
    timeline = transport["control_timeline"]
    complete = timeline["receive_complete_ns"]
    e1 = [json.loads(line) for line in (child / "E1_RFDC_FIRST_READ.jsonl").read_text().splitlines()]
    post = [r for r in e1 if r["phase"] == "post_receive_pre_disable"]
    first_post_intent = next(r["monotonic_ns"] for r in post if r["event"] == "intent")
    if first_post_intent <= complete:
        raise ValueError(f"post-E1 intent precedes receive: {batch} C{index}")

    # These bracketed anchors relate Host monotonic and realtime clocks. They
    # partition only the parent envelope, not any RF or FPGA event.
    before_anchor, after_anchor = meta["anchors"]
    first_realtime = before_anchor[1] + first - before_anchor[0]
    last_realtime = after_anchor[1] + last - after_anchor[0]
    socket_span = (last - first) / 1e9
    return {
        "parent_elapsed_s": row["elapsed_seconds"],
        "socket_span_s": socket_span,
        "parent_excluding_socket_span_s": row["elapsed_seconds"] - socket_span,
        "parent_start_to_first_socket_s": (first_realtime - _utc_ns(row["started_utc"])) / 1e9,
        "last_socket_to_parent_end_s": (_utc_ns(row["ended_utc"]) - last_realtime) / 1e9,
        "first_socket_to_priming_trigger_s": (tx[0] - first) / 1e9,
        "priming_to_measured_trigger_s": (tx[1] - tx[0]) / 1e9,
        "measured_trigger_to_receive_complete_s": (complete - tx[1]) / 1e9,
        "blocking_receive_s": (complete - timeline["receive_start_ns"]) / 1e9,
        "receive_complete_to_post_e1_intent_s": (first_post_intent - complete) / 1e9,
        "post_e1_span_s": (max(r["monotonic_ns"] for r in post) - min(r["monotonic_ns"] for r in post)) / 1e9,
        "receive_complete_to_last_socket_s": (last - complete) / 1e9,
    }


def audit() -> dict:
    per_batch = {}
    per_chunk = []
    pooled: dict[str, list[float]] = {}
    for batch in ("R1", "R2"):
        parent = CAMPAIGN / f"{PREFIX}{batch}"
        receipt = _json(parent / "BATCH_RESULT.json")
        if receipt["attempted_chunks"] != CHUNKS_PER_TRANSFER or receipt["status"] != "FULL_FILE_SHA_PASS_ONCE":
            raise ValueError(f"unexpected batch status: {batch}")
        samples = [_one(batch, index) for index in range(CHUNKS_PER_TRANSFER)]
        per_chunk.extend({"batch": batch, "wire_index": index, **sample}
                         for index, sample in enumerate(samples))
        per_batch[batch] = {
            "chunks": CHUNKS_PER_TRANSFER,
            "acquisition_wall_seconds": receipt["acquisition_wall_seconds"],
            "decode_and_assemble_seconds": receipt["decode"]["host_decode_and_assemble_seconds"],
            "metrics": {key: _stats([sample[key] for sample in samples]) for key in samples[0]},
        }
        for sample in samples:
            for key, value in sample.items():
                pooled.setdefault(key, []).append(value)
    return {
        "source": str(CAMPAIGN),
        "scope": "HOST_TIMING_SAVED_CONDUCTED_R1_R2_NO_RF_AIRTIME",
        "chunks": 2 * CHUNKS_PER_TRANSFER,
        "per_chunk": per_chunk,
        "per_batch": per_batch,
        "pooled_metrics": {key: _stats(values) for key, values in pooled.items()},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="print machine-readable statistics and all chunk rows")
    output.add_argument("--per-chunk-tsv", action="store_true", help="print one row for each of the 94 chunks")
    args = parser.parse_args()
    result = audit()
    if args.per_chunk_tsv:
        fields = list(result["per_chunk"][0])
        print("\t".join(fields))
        for row in result["per_chunk"]:
            print("\t".join(str(row[field]) for field in fields))
        return
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print("Saved conducted Host timing, R1/R2 × 47 chunks; seconds, min/median/max")
    for batch in ("R1", "R2"):
        b = result["per_batch"][batch]
        e = b["metrics"]["parent_elapsed_s"]
        print(f"{batch}: acquisition {b['acquisition_wall_seconds']:.3f} s; "
              f"per chunk {e['min']:.3f}/{e['median']:.3f}/{e['max']:.3f} s; "
              f"batch decode+assemble {b['decode_and_assemble_seconds']:.3f} s")
    for key, item in result["pooled_metrics"].items():
        print(f"{key}: {item['min']:.6f}/{item['median']:.6f}/{item['max']:.6f} s")


if __name__ == "__main__":
    main()
