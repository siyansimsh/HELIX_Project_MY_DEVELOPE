#!/usr/bin/env python3
"""Offline receipt fault injection against a real synthetic-grid decode bundle.

All mutations are test fixtures, not new decode or RF evidence. Never writes
the supplied bundle. Requires one successful helix_p0_rx7_offline.py run.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import helix_p0_protocol as p0
import helix_p0_rx7_adapter as adapter


def load(path):
    return json.loads(path.read_text())


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def pin(root, path):
    return dict(path=path.relative_to(root).as_posix(),
                size_bytes=path.stat().st_size, sha256=p0.sha256_file(path))


class Bundle:
    def __init__(self, source, root):
        self.root = root
        shutil.copytree(source, root)
        self.receipt_path = root / "decoded_tb_receipt.json"
        self.r = load(self.receipt_path)
        self.m = load(root / "manifest.json")
        self.s = load(root / "decode/summary.json")

    def replace_tb(self, index, raw):
        attempt = self.r["attempts"][index]
        path = self.root / attempt["decoded_tb"]["path"]
        path.write_bytes(raw)
        attempt["decoded_tb"] = pin(self.root, path)
        self.s["packets"][index]["decoded_tb"] = copy.deepcopy(attempt["decoded_tb"])

    def duplicate(self, conflict=False):
        index = len(self.r["attempts"])
        attempt = copy.deepcopy(self.r["attempts"][0])
        summary = copy.deepcopy(self.s["packets"][0])
        entry = copy.deepcopy(self.m["inputs"]["grids"][0])
        identity = f"MUTATED_TEST_DUPLICATE_{index}"
        attempt.update(attempt_index=index, analyzer_packet_index=index, attempt_id=identity)
        summary.update(packet_index=index, attempt_id=identity)
        entry.update(attempt_index=index, analyzer_packet_index=index, attempt_id=identity)
        raw = (self.root / attempt["decoded_tb"]["path"]).read_bytes()
        if conflict:
            block = p0.validate_transport_block(raw)
            payload = bytes([block.payload[0] ^ 1]) + block.payload[1:]
            raw = p0.pack_data_tb(payload, file_id=block.header.file_id,
                chunk_index=0, total_chunks=5, original_file_size=p0.FIXTURE_SIZE)
        target = self.root / "decode" / f"Mutated_{index}.tb"
        target.write_bytes(raw)
        attempt["decoded_tb"] = pin(self.root, target)
        summary["decoded_tb"] = copy.deepcopy(attempt["decoded_tb"])
        self.r["attempts"].append(attempt)
        self.s["packets"].append(summary)
        self.m["inputs"]["grids"].append(entry)

    def save(self):
        count = len(self.r["attempts"])
        self.m["capture"].update(requested_packets=count, received_packets=count)
        self.s["totals"]["packets_decoded"] = count
        write(self.root / "manifest.json", self.m)
        self.s["source_manifest_sha256"] = p0.sha256_file(self.root / "manifest.json")
        write(self.root / "decode/summary.json", self.s)
        for key in ("runner_manifest", "analyzer_summary"):
            path = self.root / self.r["provenance"][key]["path"]
            self.r["provenance"][key] = pin(self.root, path)
        write(self.receipt_path, self.r)


def mutate(b, name):
    a = b.r["attempts"][0]
    s = b.s["packets"][0]
    if name == "positive_reordered":
        b.r["attempts"].reverse()
    elif name == "exact_duplicate":
        b.duplicate()
    elif name == "conflicting_duplicate":
        b.duplicate(conflict=True)
    elif name == "missing_chunk":
        b.r["attempts"].pop(); b.m["inputs"]["grids"].pop(); b.s["packets"].pop()
    elif name == "wrong_chunk_identity":
        a["expected_chunk_index"] = 1
    elif name == "nr_tb_crc_fail":
        a["nr_tb_crc_pass"] = False
    elif name == "nr_cb_crc_fail":
        a["code_block_crc_errors"] = [0, 1, 0]
    elif name == "wrong_cb_count":
        a["code_block_crc_errors"] = [0]
    elif name in ("application_crc_fail", "header_crc_fail", "tail_padding"):
        index = 4 if name == "tail_padding" else 0
        raw = bytearray((b.root / b.r["attempts"][index]["decoded_tb"]["path"]).read_bytes())
        position = {"application_crc_fail": 64, "header_crc_fail": 16, "tail_padding": -1}[name]
        raw[position] ^= 1
        b.replace_tb(index, raw)
    elif name == "summary_tb_misassociation":
        s["decoded_tb"] = copy.deepcopy(b.s["packets"][1]["decoded_tb"])
    elif name == "source_attempt_misassociation":
        b.m["inputs"]["grids"][0]["attempt_id"] = "WRONG_ATTEMPT"
    elif name == "grid_hash_corruption":
        path = b.root / a["grid"]["path"]
        raw = bytearray(path.read_bytes()); raw[0] ^= 1; path.write_bytes(raw)
    elif name == "fake_priming_capture":
        b.r["priming"]["grid"] = copy.deepcopy(a["grid"])
    elif name == "fake_observed_barrier":
        b.r["priming"]["barrier"]["transition_observed"] = True
    elif name == "live_scope_relabel":
        b.r["hardware_accessed"] = True
    elif name == "reference_used_in_decoder":
        b.s["reference_payload_used_for_decoding"] = True
    elif name == "wrong_file_identity":
        b.r["expected_file"]["file_id"] = "00" * 16
    elif name == "wrong_file_hash":
        b.r["expected_file"]["sha256"] = "00" * 32
    elif name == "wrong_scs":
        b.s["configuration"]["subcarrier_spacing_khz"] = 240
    else:
        raise AssertionError(name)


CASES = {
    "positive_reordered": None,
    "exact_duplicate": None,
    "missing_chunk": "MISSING_CHUNKS",
    "conflicting_duplicate": "DUPLICATE_CONFLICT",
    "wrong_chunk_identity": "ATTEMPT_CHUNK_MISMATCH",
    "nr_tb_crc_fail": "NR_CRC_FAILED",
    "nr_cb_crc_fail": "NR_CRC_FAILED",
    "wrong_cb_count": "NR_CRC_FAILED",
    "application_crc_fail": "PAYLOAD_CRC_MISMATCH",
    "header_crc_fail": "HEADER_CRC_MISMATCH",
    "tail_padding": "NONZERO_UNUSED_PAYLOAD",
    "summary_tb_misassociation": "ANALYZER_SUMMARY",
    "source_attempt_misassociation": "ATTEMPT_INDEX",
    "grid_hash_corruption": "RECEIPT_HASH",
    "fake_priming_capture": "PRIMING_CARDINALITY",
    "fake_observed_barrier": "PRIMING_CARDINALITY",
    "live_scope_relabel": "OFFLINE_SCOPE",
    "reference_used_in_decoder": "REFERENCE_DEPENDENCY",
    "wrong_file_identity": "EXPECTED_FILE_MISMATCH",
    "wrong_file_hash": "ASSEMBLED_SHA256_MISMATCH",
    "wrong_scs": "ANALYZER_SUMMARY",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args()
    output = args.output_directory.resolve()
    output.mkdir(parents=True, exist_ok=False)
    # Pin all positive input bytes, and prove the suite leaves them unchanged.
    before = {p.relative_to(args.bundle).as_posix(): p0.sha256_file(p)
              for p in args.bundle.rglob("*") if p.is_file()}
    adapter.validate_receipt_bundle(args.bundle / "decoded_tb_receipt.json")
    results = []
    for name, expected_error in CASES.items():
        case_root = output / name
        b = Bundle(args.bundle, case_root / "mutated_fixture")
        mutate(b, name); b.save()
        try:
            adapter.adapt_and_assemble(receipt_path=b.receipt_path,
                                      output_directory=case_root / "assembly")
        except p0.P0ProtocolError as error:
            assert error.code == expected_error, (name, error.code, expected_error)
            assert not list(case_root.glob("assembly*/**/SUCCESS.json")), name
            assert not list(case_root.glob("assembly*/**/application.bin")), name
            assert list(case_root.glob("assembly*/**/FAILED.json")), name
            actual = error.code
        else:
            assert expected_error is None, name
            actual = "PASS"
            gate = load(case_root / "assembly/rx7_p0_adapter_gate.json")
            assert gate["assembled_sha256"] == p0.FIXTURE_SHA256
            assert gate["unique_chunks"] == 5 and gate["priming_count"] == 0
            assert gate["exact_duplicate_count"] == int(name == "exact_duplicate")
            assert not list((case_root / "assembly").rglob("Priming.tb"))
        results.append(dict(case=name, observed=actual, pass_expected=True))
        print(name, actual, flush=True)
    after = {p.relative_to(args.bundle).as_posix(): p0.sha256_file(p)
             for p in args.bundle.rglob("*") if p.is_file()}
    assert before == after
    write(output / "TEST_RESULTS.json", dict(status="PASS", cases=results,
          total=len(results), negative_cases=sum(v is not None for v in CASES.values()),
          positive_source_unchanged=True, hardware_accessed=False, tx_reservations=0,
          evidence_kind="MUTATED_CONTRACT_TEST_FIXTURES_NOT_RF_OR_NEW_DECODE"))


if __name__ == "__main__":
    main()
