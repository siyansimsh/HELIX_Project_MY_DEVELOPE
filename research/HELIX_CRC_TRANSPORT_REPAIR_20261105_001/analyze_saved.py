#!/usr/bin/env python3
"""Compare saved Host TX timing with saved RX outcomes; no hardware access.

PCAP timestamps are Host capture timestamps. They are not FPGA-acceptance or
DAC/RF timestamps. The imported parser is the archived, byte-checking PCAP
reader used for the earlier QPSK C2 TX review.
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "CASE_TIMING.tsv"
PARSER = ROOT / "research/HELIX_BW_COMPARISON_CRC_ROOTCAUSE_MP4_001/tx_source_level_review_001/tx_pcap_review.py"
QROOT = ROOT / "results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001"
XROOT = ROOT / "results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001"
CASES = (
    ("OLD_QPSK_ILA", QROOT, "HELIXQPSK_ILA_CONTENT_THREE_002", 3, "CONDUCTED_10DB_OPERATOR_ATTESTED"),
    ("OTA_QPSK_001", QROOT, "HELIXLOW_QPSK_ALL3_20261105_001", 3, "OTA_OPERATOR_CORRECTED"),
    ("OTA_16QAM_001", XROOT, "HELIXLOW_16QAM_FULL_20261105_001", 2, "OTA_OPERATOR_ATTESTED"),
    ("OTA_QPSK_002", QROOT, "HELIXLOW_QPSK_ALL3_20261105_002", 3, "OTA_OPERATOR_ATTESTED"),
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path):
    return json.loads(path.read_text())


def gaps_us(rows: list[dict], key: str) -> list[float]:
    return [(int(rows[i][key]) - int(rows[i - 1][key])) / 1000 for i in range(1, len(rows))]


def result_for(label: str, root: Path, batch: str, i: int) -> str:
    if label == "OLD_QPSK_ILA":
        path = root / batch / "worker/jobs" / f"JOB_{i:03d}" / "analysis/split7_2x/backend_summary.json"
        packet = load(path)["packets"][0]
        assert packet["attempt_id"] == f"{batch}_C{i}"
        assert packet["bytes"] == 97440 and packet["status"] == "decoded"
        return "CRC_PASS" if packet["nr_tb_crc_pass"] is True else "FULL_TRANSPORT_CRC_FAIL"
    if label == "OTA_16QAM_001":
        result = load(root / f"{batch}_C{i}" / "RUN_RESULT.json")
        assert result["classification"] == "TRANSPORT_FAIL"
        assert result["reason"] == "timeout_no_data"
        return "TIMEOUT_NO_DATA"
    summary = load(ROOT / "research" / ("HELIX_LOW_QPSK_FULL_FILE_ONCE_20261105_001" if label.endswith("001") else "HELIX_LOW_QPSK_FULL_FILE_ONCE_20261105_002") / "POSTRUN_SUMMARY.json")
    chunk = next(c for c in summary["chunks"] if c["wire_index"] == i)
    assert chunk["received_bytes"] == 97440 and chunk["datagrams"] == 12
    assert chunk["tb_crc_pass"] is True and chunk["status"] == "PASS"
    return "CRC_PASS"


def main() -> None:
    spec = importlib.util.spec_from_file_location("archived_tx_pcap_review", PARSER)
    assert spec and spec.loader
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    rows = []
    for label, root, batch, count, topology in CASES:
        for i in range(count):
            child = root / f"{batch}_C{i}"
            binding_path = child / "RUN_BINDING.json"
            binding = load(binding_path)
            assert binding["run_id"] == f"{batch}_C{i}"
            plan_path = Path(binding["plan_path"])
            assert sha(plan_path) == binding["plan_sha256"]
            plan = load(plan_path)
            pcap_path = child / "observability/helix_all_udp.pcap"
            packets, capture = parser.parse_pcap(pcap_path)
            assert not capture["truncated_records"] and not capture["timestamp_regression_records"]
            data = [p for p in packets if p["direction"] == "HOST_TO_RFSOC" and
                    (p["src_port"], p["dst_port"]) == (parser.DATA_PORT, parser.DATA_PORT)]
            assert len(data) == 24, (label, i, len(data))
            for role, part in (("priming", data[:12]), ("measured", data[12:])):
                reference = plan[f"{role}_waveform"]
                assert sha(Path(reference["path"])) == reference["sha256"]
                assert hashlib.sha256(b"".join(p["payload"] for p in part)).hexdigest() == reference["sha256"]
                assert [p["udp_payload_length"] for p in part] == [8192] * 11 + [7328]
            measured = data[12:]
            pcg = gaps_us(measured, "epoch_ns")
            assert len(pcg) == 11
            observer_path = child / "LOW_TIME_OBSERVER.csv"
            intercall_max = intercall_7to8 = call_duration_max = send_span = None
            if observer_path.exists():
                observed = list(csv.DictReader(observer_path.open(newline="")))
                sends = [r for r in observed if r["kind"] == "1" and
                         r["destination_port"] == "10001" and r["phase"] == "0"]
                assert len(sends) == 12
                assert [int(r["buffer_offset"]) for r in sends] == list(range(0, 90113, 8192))
                assert [int(r["requested"]) for r in sends] == [8192] * 11 + [7328]
                assert all(r["requested"] == r["returned"] for r in sends)
                inter = [(int(sends[j]["enter_mono_ns"]) - int(sends[j - 1]["return_mono_ns"])) / 1000
                         for j in range(1, 12)]
                duration = [(int(r["return_mono_ns"]) - int(r["enter_mono_ns"])) / 1000 for r in sends]
                assert min(inter) >= 0 and min(duration) >= 0
                intercall_max, intercall_7to8, call_duration_max = max(inter), inter[6], max(duration)
                send_span = (int(sends[-1]["return_mono_ns"]) - int(sends[0]["enter_mono_ns"])) / 1000
            rows.append(dict(
                case=label, chunk=f"C{i}", topology=topology, outcome=result_for(label, root, batch, i),
                pcap_measured_gap_7_to_8_us=pcg[6], pcap_measured_max_gap_us=max(pcg),
                pcap_max_gap_after_packet=pcg.index(max(pcg)) + 1,
                pcap_measured_span_us=(measured[-1]["epoch_ns"] - measured[0]["epoch_ns"]) / 1000,
                observer_intercall_gap_7_to_8_us=intercall_7to8,
                observer_intercall_max_gap_us=intercall_max,
                observer_max_sendcall_duration_us=call_duration_max,
                observer_measured_send_span_us=send_span,
                pcap_sha256=sha(pcap_path), binding_sha256=sha(binding_path), plan_sha256=sha(plan_path),
                observer_sha256=sha(observer_path) if observer_path.exists() else "UNKNOWN_NOT_CAPTURED",
            ))
    assert len(rows) == 11
    with OUT.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys(), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} saved cases to {OUT}")


if __name__ == "__main__":
    main()
