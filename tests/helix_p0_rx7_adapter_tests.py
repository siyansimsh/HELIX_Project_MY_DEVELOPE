#!/usr/bin/env python3
"""Host-only regressions for the RX7.2x decoded-TB to frozen P0 adapter."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
from pathlib import Path
from typing import Any


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_modules(repo: Path):
    protocol = load_module(
        "helix_p0_protocol", repo / "scripts" / "helix_p0_protocol.py"
    )
    adapter = load_module(
        "helix_p0_rx7_adapter", repo / "scripts" / "helix_p0_rx7_adapter.py"
    )
    return protocol, adapter


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def artifact(protocol, bundle: Path, path: Path) -> dict[str, Any]:
    return {
        "path": path.relative_to(bundle).as_posix(),
        "size_bytes": path.stat().st_size,
        "sha256": protocol.sha256_file(path),
    }


def fixture_attempts(protocol) -> list[dict[str, Any]]:
    priming, measured = protocol.build_fixture_transport_blocks()
    return [
        {"role": "priming", "expected_chunk_index": None, "raw": priming},
        *[
            {"role": "data", "expected_chunk_index": index, "raw": raw}
            for index, raw in enumerate(measured)
        ],
    ]


def make_bundle(
    protocol,
    adapter,
    bundle: Path,
    *,
    attempts: list[dict[str, Any]] | None = None,
    reverse_receipt_order: bool = False,
    manifest_rx_split: str | None = None,
    profile_bandwidth_mode: str | None = None,
    summary_crc_pass: bool = True,
    expected_file: dict[str, Any] | None = None,
) -> Path:
    bundle.mkdir(parents=True)
    attempts = fixture_attempts(protocol) if attempts is None else attempts

    analyzer_path = bundle / "provenance" / "analyze_runner_split7_2x.m"
    analyzer_path.parent.mkdir(parents=True)
    analyzer_path.write_text(
        "% synthetic host-only analyzer identity for adapter regression\n",
        encoding="utf-8",
    )
    tx_reference_path = bundle / "provenance" / "exact_4900_reference.mat"
    tx_reference_path.write_bytes(b"synthetic exact-4900 BW_LOW MAT reference\n")
    analyzer_sha256 = protocol.sha256_file(analyzer_path)
    tx_reference_sha256 = protocol.sha256_file(tx_reference_path)

    profile_path = bundle / "provenance" / "waveform_profile.json"
    profile = {
        "schema_version": 1,
        "profile_id": "4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x",
        "rf": {"center_frequency_mhz": 4900},
        "phy": {
            "bandwidth_mode": profile_bandwidth_mode or "BW_MODE_LOW",
            "modulation": "QPSK",
            "n_re": 145,
            "active_subcarriers": 1740,
            "code_rate_x1024": 490,
            "tx_split": "SPLIT7_2x",
            "rx_split": "SPLIT7_2x",
            "expected_rx_bytes": 97440,
        },
        "artifacts": {
            "mat_reference": {
                "path": "exact_4900_reference.mat",
                "size_bytes": tx_reference_path.stat().st_size,
                "sha256": tx_reference_sha256,
            }
        },
    }
    write_json(profile_path, profile)
    profile_sha256 = protocol.sha256_file(profile_path)

    attempt_records: list[dict[str, Any]] = []
    summary_packets: list[dict[str, Any]] = []
    for attempt_index, spec in enumerate(attempts):
        grid_path = bundle / "grids" / f"Attempt_{attempt_index}.bin"
        grid_path.parent.mkdir(parents=True, exist_ok=True)
        grid_path.write_bytes(bytes([(attempt_index * 29 + 7) % 256]) * adapter.GRID_BYTES)
        tb_path = bundle / "decoded_tbs" / f"Attempt_{attempt_index}.tb"
        tb_path.parent.mkdir(parents=True, exist_ok=True)
        tb_path.write_bytes(spec["raw"])
        attempt_records.append(
            {
                "attempt_index": attempt_index,
                "analyzer_packet_index": attempt_index,
                "role": spec["role"],
                "expected_chunk_index": spec["expected_chunk_index"],
                "grid": artifact(protocol, bundle, grid_path),
                "decoded_tb": artifact(protocol, bundle, tb_path),
                "decode_status": "DECODED",
                "nr_tb_crc_pass": True,
                "nr_tb_crc_remainder": 0,
                "code_block_crc_errors": [0, 0, 0],
            }
        )
        summary_packets.append(
            {
                "packet_index": attempt_index,
                "raw_sha256": protocol.sha256_file(grid_path),
                "status": "decoded",
                "bytes": adapter.GRID_BYTES,
                "expected_bytes": adapter.GRID_BYTES,
                "complex_samples": adapter.GRID_COMPLEX_SAMPLES,
                "decoded_bits": protocol.TB_SIZE * 8,
                "decoder_crc_error": not summary_crc_pass,
                "crc_pass": summary_crc_pass,
            }
        )

    manifest_path = bundle / "provenance" / "runner_manifest.json"
    manifest = {
        "schema_version": 5,
        "rf": {"center_frequency_mhz": 4900},
        "phy": {
            "bandwidth_mode": "BW_MODE_LOW",
            "modulation": "QPSK",
            "n_re": 145,
            "code_rate_x1024": 490,
            "tx_split": "SPLIT7_2x",
            "rx_split": manifest_rx_split or "SPLIT7_2x",
        },
        "capture": {
            "status": "complete",
            "requested_packets": len(attempt_records),
            "received_packets": len(attempt_records),
            "receive_failures": 0,
            "expected_rx_bytes_per_packet": 97440,
            "rx_bytes_per_packet": 97440,
        },
        "control": {
            "provenance": {
                "post_decoder_sha256": analyzer_sha256,
                "mat_reference_sha256": tx_reference_sha256,
                "waveform_profile_sha256": profile_sha256,
            }
        },
    }
    write_json(manifest_path, manifest)

    summary_path = bundle / "provenance" / "analyzer_summary.json"
    summary = {
        "schema_version": 1,
        "analyzer": "analyze_runner_split7_2x",
        "configuration": {
            "rx_split": "SPLIT7_2x",
            "tx_split": "SPLIT7_2x",
            "modulation": "QPSK",
            "n_re": 145,
            "code_rate_x1024": 490,
            "active_subcarriers": 1740,
            "symbols_per_slot": 14,
            "expected_grid_bytes": 97440,
            "transport_block_bits": protocol.TB_SIZE * 8,
            "analyzer_sha256": analyzer_sha256,
            "tx_reference_sha256": tx_reference_sha256,
        },
        "packets": summary_packets,
        "totals": {
            "packets_decoded": len(summary_packets),
            "packets_failed": 0,
            "all_decoded_crc_pass": summary_crc_pass,
            "delivery_complete": True,
            # The generic analyzer's BER reference can be one canonical MAT
            # TB while P0 deliberately sends a different TB per attempt.  NR
            # CRC plus the P0 CRC/SHA gates, not this BER aggregate, controls
            # application reassembly.
            "strict_run_pass": False,
        },
    }
    write_json(summary_path, summary)

    receipt_path = bundle / "decoded_tb_receipt.json"
    receipt = {
        "schema_version": 1,
        "contract": adapter.RECEIPT_CONTRACT,
        "source": {
            "profile_id": profile["profile_id"],
            "rx_split": "SPLIT7_2x",
            "tx_split": "SPLIT7_2x",
            "grid_bytes": 97440,
            "transport_block_bytes": protocol.TB_SIZE,
            "transport_block_bits": protocol.TB_SIZE * 8,
            "application_protocol": "HLXAPPV1",
        },
        "provenance": {
            "runner_manifest": artifact(protocol, bundle, manifest_path),
            "waveform_profile": artifact(protocol, bundle, profile_path),
            "analyzer": artifact(protocol, bundle, analyzer_path),
            "analyzer_summary": artifact(protocol, bundle, summary_path),
            "tx_reference": artifact(protocol, bundle, tx_reference_path),
        },
        "expected_file": {
            **(
                expected_file
                if expected_file is not None
                else {
                    "file_id": protocol.FIXTURE_FILE_ID.hex(),
                    "total_chunks": 5,
                    "original_file_size": protocol.FIXTURE_SIZE,
                    "sha256": protocol.FIXTURE_SHA256,
                }
            )
        },
        "attempts": (
            list(reversed(attempt_records))
            if reverse_receipt_order
            else attempt_records
        ),
    }
    write_json(receipt_path, receipt)
    return receipt_path


def expect_error(protocol, code: str, callback) -> None:
    try:
        callback()
    except protocol.P0ProtocolError as error:
        assert error.code == code, (error.code, code, str(error))
    else:
        raise AssertionError(f"expected {code}")


def test_success_and_list_order_independence(protocol, adapter, root: Path) -> None:
    bundle = root / "success_bundle"
    receipt = make_bundle(
        protocol, adapter, bundle, reverse_receipt_order=True
    )
    output = adapter.adapt_and_assemble(
        receipt_path=receipt, output_directory=root / "success_output"
    )
    assert output == root / "success_output"
    recovered = output / "recovered" / "application.bin"
    assert recovered.read_bytes() == protocol.generate_fixture()
    assert protocol.sha256_file(recovered) == protocol.FIXTURE_SHA256
    gate = json.loads((output / "rx7_p0_adapter_gate.json").read_text())
    assert gate["status"] == "PASS"
    assert gate["rx_split"] == "SPLIT7_2x"
    assert gate["grid_bytes"] == 97440
    assert gate["priming_count"] == 1
    assert gate["priming_excluded_from_assembler"] is True
    assert gate["unique_chunks"] == 5
    assert gate["exact_duplicate_count"] == 0
    assert gate["assembled_sha256"] == protocol.FIXTURE_SHA256
    assert gate["hardware_accessed"] is False
    assert gate["transmitted_waveforms"] == 0
    decoded_names = sorted(
        path.name for path in (output / "decoded_valid_tbs").iterdir()
    )
    assert decoded_names == [f"Chunk_{index}.tb" for index in range(5)]
    assert protocol.validate_transport_block(
        (output / "decoded_excluded" / "Priming.tb").read_bytes()
    ).classification == "priming"


def test_generic_multiblock_payload(protocol, adapter, root: Path) -> None:
    payload = b"".join(
        hashlib.sha256(f"rx7-p0-mp4-stage-{index}".encode()).digest()
        for index in range(600)
    )[: 7 * protocol.PAYLOAD_CAPACITY + 123]
    digest = hashlib.sha256(payload).digest()
    file_id = digest[:16]
    chunks = [
        payload[offset : offset + protocol.PAYLOAD_CAPACITY]
        for offset in range(0, len(payload), protocol.PAYLOAD_CAPACITY)
    ]
    attempts = [
        {
            "role": "priming",
            "expected_chunk_index": None,
            "raw": protocol.pack_priming_tb(chunks[0]),
        },
        *[
            {
                "role": "data",
                "expected_chunk_index": index,
                "raw": protocol.pack_data_tb(
                    chunk,
                    file_id=file_id,
                    chunk_index=index,
                    total_chunks=len(chunks),
                    original_file_size=len(payload),
                ),
            }
            for index, chunk in enumerate(chunks)
        ],
    ]
    receipt = make_bundle(
        protocol,
        adapter,
        root / "generic_multiblock_bundle",
        attempts=attempts,
        reverse_receipt_order=True,
        expected_file={
            "file_id": file_id.hex(),
            "total_chunks": len(chunks),
            "original_file_size": len(payload),
            "sha256": digest.hex(),
        },
    )
    output = adapter.adapt_and_assemble(
        receipt_path=receipt,
        output_directory=root / "generic_multiblock_output",
    )
    assert (output / "recovered" / "application.bin").read_bytes() == payload
    success = json.loads((output / "SUCCESS.json").read_text())
    assert success["assembled_sha256"] == digest.hex()
    assert success["assembled_size_bytes"] == len(payload)


def test_missing_chunk_fails(protocol, adapter, root: Path) -> None:
    attempts = fixture_attempts(protocol)
    del attempts[3]  # Priming, chunks 0,1,3,4: wire chunk 2 is absent.
    receipt = make_bundle(
        protocol, adapter, root / "missing_bundle", attempts=attempts
    )
    output = root / "missing_output"
    expect_error(
        protocol,
        "MISSING_CHUNKS",
        lambda: adapter.adapt_and_assemble(
            receipt_path=receipt, output_directory=output
        ),
    )
    failed = json.loads(Path(f"{output}.partial/FAILED.json").read_text())
    assert "MISSING_CHUNKS" in failed["message"]


def test_exact_and_conflicting_duplicates(protocol, adapter, root: Path) -> None:
    attempts = fixture_attempts(protocol)
    exact_duplicate = dict(attempts[3])
    receipt = make_bundle(
        protocol,
        adapter,
        root / "exact_duplicate_bundle",
        attempts=[*attempts, exact_duplicate],
    )
    output = adapter.adapt_and_assemble(
        receipt_path=receipt,
        output_directory=root / "exact_duplicate_output",
    )
    gate = json.loads((output / "rx7_p0_adapter_gate.json").read_text())
    assert gate["exact_duplicate_count"] == 1
    assert gate["assembled_sha256"] == protocol.FIXTURE_SHA256

    block = protocol.validate_transport_block(attempts[3]["raw"])
    changed_payload = bytearray(block.payload)
    changed_payload[0] ^= 1
    conflicting = {
        "role": "data",
        "expected_chunk_index": block.header.chunk_index,
        "raw": protocol.pack_data_tb(
            bytes(changed_payload),
            file_id=block.header.file_id,
            chunk_index=block.header.chunk_index,
            total_chunks=block.header.total_chunks,
            original_file_size=block.header.original_file_size,
        ),
    }
    conflict_receipt = make_bundle(
        protocol,
        adapter,
        root / "conflict_bundle",
        attempts=[*attempts, conflicting],
    )
    expect_error(
        protocol,
        "DUPLICATE_CONFLICT",
        lambda: adapter.adapt_and_assemble(
            receipt_path=conflict_receipt,
            output_directory=root / "conflict_output",
        ),
    )


def test_wrong_attempt_mapping_fails(protocol, adapter, root: Path) -> None:
    attempts = fixture_attempts(protocol)
    attempts[2] = {**attempts[2], "raw": attempts[3]["raw"]}
    receipt = make_bundle(
        protocol, adapter, root / "wrong_mapping_bundle", attempts=attempts
    )
    expect_error(
        protocol,
        "ATTEMPT_CHUNK_MISMATCH",
        lambda: adapter.adapt_and_assemble(
            receipt_path=receipt,
            output_directory=root / "wrong_mapping_output",
        ),
    )


def test_corruption_and_receipt_hash_fail_closed(protocol, adapter, root: Path) -> None:
    attempts = fixture_attempts(protocol)
    corrupted = bytearray(attempts[1]["raw"])
    corrupted[protocol.HEADER_SIZE] ^= 1
    attempts[1] = {**attempts[1], "raw": bytes(corrupted)}
    crc_receipt = make_bundle(
        protocol, adapter, root / "crc_bundle", attempts=attempts
    )
    expect_error(
        protocol,
        "PAYLOAD_CRC_MISMATCH",
        lambda: adapter.adapt_and_assemble(
            receipt_path=crc_receipt,
            output_directory=root / "crc_output",
        ),
    )

    hash_bundle = root / "hash_bundle"
    hash_receipt = make_bundle(protocol, adapter, hash_bundle)
    decoded = hash_bundle / "decoded_tbs" / "Attempt_2.tb"
    content = bytearray(decoded.read_bytes())
    content[-1] ^= 1
    decoded.write_bytes(content)
    expect_error(
        protocol,
        "RECEIPT_HASH",
        lambda: adapter.adapt_and_assemble(
            receipt_path=hash_receipt,
            output_directory=root / "hash_output",
        ),
    )


def test_provenance_and_summary_drift_fail(protocol, adapter, root: Path) -> None:
    split_receipt = make_bundle(
        protocol,
        adapter,
        root / "split_bundle",
        manifest_rx_split="SPLIT6",
    )
    expect_error(
        protocol,
        "MANIFEST_CONTRACT",
        lambda: adapter.adapt_and_assemble(
            receipt_path=split_receipt,
            output_directory=root / "split_output",
        ),
    )

    profile_receipt = make_bundle(
        protocol,
        adapter,
        root / "profile_bundle",
        profile_bandwidth_mode="BW_MODE_HIGH",
    )
    expect_error(
        protocol,
        "PROFILE_CONTRACT",
        lambda: adapter.adapt_and_assemble(
            receipt_path=profile_receipt,
            output_directory=root / "profile_output",
        ),
    )

    summary_receipt = make_bundle(
        protocol,
        adapter,
        root / "summary_bundle",
        summary_crc_pass=False,
    )
    expect_error(
        protocol,
        "ANALYZER_SUMMARY",
        lambda: adapter.adapt_and_assemble(
            receipt_path=summary_receipt,
            output_directory=root / "summary_output",
        ),
    )

    mat_bundle = root / "mat_bundle"
    mat_receipt = make_bundle(protocol, adapter, mat_bundle)
    (mat_bundle / "provenance" / "exact_4900_reference.mat").write_bytes(
        b"wrong MAT semantics and identity\n"
    )
    expect_error(
        protocol,
        "RECEIPT_SIZE",
        lambda: adapter.adapt_and_assemble(
            receipt_path=mat_receipt,
            output_directory=root / "mat_output",
        ),
    )


def test_unsafe_paths_and_no_overwrite(protocol, adapter, root: Path) -> None:
    bundle = root / "path_bundle"
    receipt_path = make_bundle(protocol, adapter, bundle)
    receipt = json.loads(receipt_path.read_text())
    receipt["attempts"][1]["decoded_tb"]["path"] = "../outside.tb"
    write_json(receipt_path, receipt)
    expect_error(
        protocol,
        "RECEIPT_PATH",
        lambda: adapter.adapt_and_assemble(
            receipt_path=receipt_path,
            output_directory=root / "path_output",
        ),
    )

    good_receipt = make_bundle(protocol, adapter, root / "overwrite_bundle")
    output = adapter.adapt_and_assemble(
        receipt_path=good_receipt,
        output_directory=root / "overwrite_output",
    )
    expect_error(
        protocol,
        "REFUSE_OVERWRITE",
        lambda: adapter.adapt_and_assemble(
            receipt_path=good_receipt,
            output_directory=output,
        ),
    )


def main() -> int:
    repo = Path(__file__).resolve().parent.parent
    protocol, adapter = load_modules(repo)
    with tempfile.TemporaryDirectory(prefix="helix_p0_rx7_adapter_") as temporary:
        root = Path(temporary)
        test_success_and_list_order_independence(protocol, adapter, root)
        test_generic_multiblock_payload(protocol, adapter, root)
        test_missing_chunk_fails(protocol, adapter, root)
        test_exact_and_conflicting_duplicates(protocol, adapter, root)
        test_wrong_attempt_mapping_fails(protocol, adapter, root)
        test_corruption_and_receipt_hash_fail_closed(protocol, adapter, root)
        test_provenance_and_summary_drift_fail(protocol, adapter, root)
        test_unsafe_paths_and_no_overwrite(protocol, adapter, root)
    print(
        "HELIX RX7.2x P0 adapter tests PASS "
        "(receipt/provenance/grid/TB/NR-CRC/P0-CRC/generic-multiblock/"
        "order/missing/duplicate/mapping/atomic; hardware_accessed=false; "
        "transmitted_waveforms=0)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
