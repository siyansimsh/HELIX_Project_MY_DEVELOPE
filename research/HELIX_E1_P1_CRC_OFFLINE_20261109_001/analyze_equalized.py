#!/usr/bin/env python3
"""Offline metrics from sealed E1 products; never decode, estimate H, or use hardware.

Inputs are selected only through final campaign receipt descriptors. Existing
numeric MAT products are read with the pinned canonical reader. The independent
mapping-only MATLAB export contains no RX samples and invokes no decoder.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE / "metrics"
sys.path.insert(0, str(REPO / "tools/helix_live_monitor/python"))
from helix_monitor.canonical import CanonicalReaders, sha256  # noqa: E402

SLOTS = {0: ("A10", 1), 1: ("A10", 2), 4: ("APRIME10", 1), 5: ("APRIME10", 2)}
PUBLIC_SHA = {
    "public_phy.mat": "80cd9355c0dad92c93326b1ad7ddabff8c5299c596d4e9bfdbd174422a85804e",
    "ptrs.mat": "d713befab05ae08c5edef2982c9cc3bc5fc30e0a6ab7d73dd69c50ed3af88447",
}
BACKEND_SHA = "7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30"


def load(path: Path):
    return json.loads(path.read_text())


def identity(path: Path):
    return {"path": str(path), "size_bytes": path.stat().st_size, "sha256": sha256(path)}


def checked(desc: dict, base: Path = REPO) -> Path:
    path = Path(desc["path"])
    if not path.is_absolute():
        path = base / path
    assert path.is_file(), path
    if "size_bytes" in desc:
        assert path.stat().st_size == desc["size_bytes"], path
    assert sha256(path) == desc["sha256"], path
    return path


def write_json(path: Path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def write_csv(path: Path, rows: list[dict]):
    assert rows
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def nearest_qpsk(z):
    return (np.where(z.real >= 0, 1.0, -1.0) +
            1j * np.where(z.imag >= 0, 1.0, -1.0)) / np.sqrt(2)


def evm(z, ref):
    if len(z) == 0:
        return None
    return float(100 * np.sqrt(np.sum(abs(z - ref) ** 2) / np.sum(abs(ref) ** 2)))


def corr(z, ref):
    if len(z) == 0:
        return None
    den = np.sqrt(np.sum(abs(z) ** 2) * np.sum(abs(ref) ** 2))
    return float(abs(np.vdot(ref, z)) / den) if den > 0 else None


def data_grid(values, indices):
    arr = np.full(1740 * 14, np.nan, dtype=values.dtype)
    arr[indices] = values
    return arr.reshape((1740, 14), order="F")


def main():
    readers = CanonicalReaders()
    mapping_path = OUT / "reference_mapping.mat"
    mapping = readers.mat(mapping_path)
    metadata = load(OUT / "reference_mapping_metadata.json")
    assert metadata["rx_files_read"] == metadata["decoder_calls"] == 0
    assert metadata["channel_estimation_calls"] == 0
    export_receipt = load(OUT / "MAPPING_EXPORT_COMMAND_002.json")
    assert load(OUT / "MAPPING_EXPORT_EXIT_002.json")["exit_code"] == 0
    assert export_receipt["script_sha256"] == sha256(OUT / "export_reference_mapping.m")
    for name, digest in PUBLIC_SHA.items():
        key = "public_phy_path" if name == "public_phy.mat" else "ptrs_path"
        assert sha256(Path(metadata[key])) == digest
    idx = mapping["pdsch_indices"].ravel().astype(np.int64) - 1
    dmrs_idx = mapping["dmrs_indices"].ravel().astype(np.int64) - 1
    ptrs_idx = mapping["ptrs_indices"].ravel().astype(np.int64) - 1
    dmrs_ref = mapping["dmrs_symbols"].ravel()
    ptrs_ref = mapping["ptrs_symbols"].ravel()
    symbols, subcarriers = idx // 1740, idx % 1740
    assert len(idx) == 21867 and len(dmrs_idx) == 580 and len(ptrs_idx) == 905
    assert np.array_equal(np.unique(dmrs_idx // 1740), [2])
    assert len(np.unique(np.concatenate((idx, dmrs_idx, ptrs_idx)))) == len(idx) + 580 + 905
    assert int(mapping["G"].item()) == 43734 and int(mapping["layers"].item()) == 1
    cb_sizes = mapping["cb_rate_matched_bits"].ravel().astype(int)
    assert np.array_equal(cb_sizes, [14578] * 3)
    cb_for_re = np.repeat(np.arange(3), cb_sizes // 2)
    cb_payload_size = int(mapping["cb_segment_payload_bits"].item())
    assert cb_payload_size == 7176 and int(mapping["tb_payload_bits"].item()) == 21504
    (OUT / "per_capture").mkdir(exist_ok=True)
    captures, symbol_rows, symbol_cb_rows, payload_error_rows, provenance = [], [], [], [], []

    for slot, (phase, replicate) in SLOTS.items():
        receipt_path = REPO / f"results/e1_attenuation_campaign_001/receipts/SLOT_{slot:02d}.json"
        receipt = load(receipt_path)
        batch_path = checked(receipt["batch_result"])
        batch = load(batch_path)
        context_path = checked(batch["run_context"])
        context = load(context_path)
        manifest_path = checked(batch["decode"]["archive"])
        manifest = load(manifest_path)
        summary_path = checked(batch["decode"]["summary"])
        summary = load(summary_path)
        assert summary["run_manifest_sha256"] == sha256(manifest_path)
        assert summary["backend"]["sha256"] == BACKEND_SHA
        checked(summary["backend"])
        assert batch["batch_id"] == receipt["batch_id"] == context["batch_id"]
        for name, digest in PUBLIC_SHA.items():
            assert manifest["resolved"]["artifacts"][name]["sha256"] == digest
            assert sha256(manifest_path.parent / "public" / name) == digest
        provenance.append({"receipt": identity(receipt_path), "batch": identity(batch_path),
                           "context": identity(context_path), "manifest": identity(manifest_path),
                           "summary": identity(summary_path)})

        for chunk in context["chunks"]:
            c = chunk["wire_index"]
            p = next(p for p in summary["packets"] if p["packet_index"] == c)
            assert p["attempt_id"] == chunk["attempt_id"]
            assert p["bytes"] == p["expected_bytes"] == 97440
            label = f"{phase}_R{replicate}_C{c}"
            common = {"label": label, "slot": slot, "phase": phase, "replicate": replicate,
                      "chunk": c, "crc_pass": p["crc_pass"]}
            channel_path = checked(p["channel_identity"], summary_path.parent)
            decoded_path = checked(p["decoded_tb"], summary_path.parent)
            waveform_path = checked(chunk["waveform"])
            reference_path = checked(chunk["reference"])
            raw_path = manifest_path.parent / "raw" / f"Packet_{c}.bin"
            assert sha256(raw_path) == p["raw_sha256"]
            native_raw = Path(chunk["capture_root"]) / "engine/raw/Packet_0.bin"
            assert sha256(native_raw) == p["raw_sha256"]
            mat = readers.mat(channel_path)
            assert int(mat["packet_index"].item()) == c
            eq = mat["equalizedPDSCH"].ravel()
            assert eq.shape == (21867,) and np.all(np.isfinite(eq))
            h = mat["estChannelGrid"].ravel(order="F")
            nvar = float(mat["noiseVariance"].item())
            cpe = mat["cpeRadians"].ravel()
            raw = readers.complex_samples(raw_path, 97440) / 1024
            tx = readers.complex_samples(waveform_path, 97440)
            assert np.array_equal(np.unique(tx[idx].real), [-11585, 11585])
            assert np.array_equal(np.unique(tx[idx].imag), [-11585, 11585])
            for pilot_idx, pilot_ref in [(dmrs_idx, dmrs_ref), (ptrs_idx, ptrs_ref)]:
                assert np.max(abs(tx[pilot_idx] / 16384 - pilot_ref)) < 2.1e-5
            known = nearest_qpsk(tx[idx])
            dd = nearest_qpsk(eq)
            hard_errors = ((eq.real >= 0) != (known.real >= 0)).astype(int)
            hard_errors += ((eq.imag >= 0) != (known.imag >= 0)).astype(int)
            eq_replayed = raw[idx] * h[idx].conj() / (abs(h[idx]) ** 2 + nvar)
            eq_replayed *= np.exp(-1j * cpe[symbols])
            reconstruct_error = float(np.max(abs(eq_replayed - eq)))
            assert reconstruct_error < 1e-12, (label, reconstruct_error)
            dd_evm = evm(eq, dd)
            assert abs(dd_evm - p["evm_rms_percent"]) < 1e-9
            dmrs_raw_corr = corr(raw[dmrs_idx], dmrs_ref)
            dmrs_summary_delta = abs(dmrs_raw_corr - p["dmrs_correlation"])
            assert dmrs_summary_delta < 1e-7
            dmrs_eq = raw[dmrs_idx] * h[dmrs_idx].conj() / (abs(h[dmrs_idx]) ** 2 + nvar)
            ptrs_eq = raw[ptrs_idx] * h[ptrs_idx].conj() / (abs(h[ptrs_idx]) ** 2 + nvar)
            ptrs_eq *= np.exp(-1j * cpe[ptrs_idx // 1740])
            decoded = np.frombuffer(decoded_path.read_bytes(), dtype=np.uint8)
            reference = np.frombuffer(reference_path.read_bytes(), dtype=np.uint8)
            assert len(decoded) == len(reference) == 2688
            payload_errors = np.flatnonzero(np.unpackbits(decoded ^ reference, bitorder="big"))
            cb_payload_denoms = [7176, 7176, 7152]
            cb_payload_errors = [int(np.sum(payload_errors // cb_payload_size == k)) for k in range(3)]
            cb_hard_errors = [int(hard_errors[cb_for_re == k].sum()) for k in range(3)]
            if p["crc_pass"]:
                assert len(payload_errors) == 0 and p["nr_tb_crc_pass"]
            for bit in payload_errors:
                payload_error_rows.append({**common, "payload_bit_zero_based_msb_first": int(bit),
                                           "byte_zero_based": int(bit // 8), "bit_in_byte_msb_first": int(bit % 8),
                                           "code_block_zero_based": int(bit // cb_payload_size)})
            for sym in range(14):
                mask = symbols == sym
                dmask, pmask = dmrs_idx // 1740 == sym, ptrs_idx // 1740 == sym
                symbol_rows.append({**common, "symbol": sym, "pdsch_re_count": int(mask.sum()),
                                    "dd_evm_percent": evm(eq[mask], dd[mask]),
                                    "known_tx_evm_percent": evm(eq[mask], known[mask]),
                                    "hard_bit_errors": int(hard_errors[mask].sum()),
                                    "coded_bits": int(mask.sum() * 2),
                                    "dmrs_re_count": int(dmask.sum()),
                                    "dmrs_raw_correlation": corr(raw[dmrs_idx][dmask], dmrs_ref[dmask]),
                                    "dmrs_mmse_correlation": corr(dmrs_eq[dmask], dmrs_ref[dmask]),
                                    "ptrs_re_count": int(pmask.sum()),
                                    "ptrs_mmse_cpe_correlation": corr(ptrs_eq[pmask], ptrs_ref[pmask]),
                                    "cpe_radians": float(cpe[sym])})
                for cb in range(3):
                    sm = mask & (cb_for_re == cb)
                    symbol_cb_rows.append({**common, "symbol": sym, "code_block_zero_based": cb,
                                           "pdsch_re_count": int(sm.sum()), "coded_bits": int(2 * sm.sum()),
                                           "hard_bit_errors": int(hard_errors[sm].sum()),
                                           "known_tx_evm_percent": evm(eq[sm], known[sm])})
            npz_path = OUT / "per_capture" / f"{label}.npz"
            np.savez_compressed(npz_path, pdsch_index_zero_based=idx, symbol_zero_based=symbols,
                                subcarrier_zero_based=subcarriers, code_block_zero_based=cb_for_re,
                                equalized_pdsch=eq, known_tx_ideal_pdsch=known,
                                known_tx_quantized_pdsch=tx[idx] / 16384,
                                known_error_abs_grid=data_grid(abs(eq - known), idx),
                                dd_error_abs_grid=data_grid(abs(eq - dd), idx),
                                hard_bit_errors_grid=data_grid(hard_errors.astype(float), idx),
                                equalized_grid=data_grid(eq, idx), payload_error_bit_positions=payload_errors)
            captures.append({**common, "attempt_id": p["attempt_id"],
                             "dd_evm_percent": dd_evm, "known_tx_evm_percent": evm(eq, known),
                             "known_tx_quantized_evm_percent": evm(eq, tx[idx] / 16384),
                             "hard_bit_errors": int(hard_errors.sum()), "coded_bits": 43734,
                             "per_cb_hard_bit_errors": cb_hard_errors,
                             "per_cb_coded_bits": cb_sizes.tolist(),
                             "payload_error_bits": int(len(payload_errors)), "payload_bits": 21504,
                             "per_cb_payload_error_bits": cb_payload_errors,
                             "per_cb_payload_bits_in_saved_tb": cb_payload_denoms,
                             "cb_crc_pass": [v == 0 for v in p["code_block_crc_errors"]],
                             "dmrs_raw_correlation": dmrs_raw_corr,
                             "saved_dmrs_correlation_absolute_delta": dmrs_summary_delta,
                             "dmrs_mmse_correlation": corr(dmrs_eq, dmrs_ref),
                             "noise_variance": nvar,
                             "saved_eq_reconstruction_max_absolute_error": reconstruct_error,
                             "raw": identity(raw_path), "channel": identity(channel_path),
                             "waveform": identity(waveform_path), "reference_tb": identity(reference_path),
                             "decoded_tb": identity(decoded_path), "arrays": identity(npz_path)})

    assert len(captures) == 12 and sum(p["crc_pass"] for p in captures) == 10
    assert len(symbol_rows) == 168 and len(symbol_cb_rows) == 504
    for capture in captures:
        selected = [r for r in symbol_rows if r["label"] == capture["label"]]
        assert sum(r["hard_bit_errors"] for r in selected) == capture["hard_bit_errors"]
        assert sum(r["coded_bits"] for r in selected) == 43734
        assert sum(capture["per_cb_payload_error_bits"]) == capture["payload_error_bits"]
    write_csv(OUT / "per_symbol.csv", symbol_rows)
    write_csv(OUT / "per_symbol_cb.csv", symbol_cb_rows)
    write_csv(OUT / "payload_error_bits.csv", payload_error_rows)
    matlab_root = Path("/usr/local/MATLAB/R2025b/toolbox/5g/5g")
    sources = [matlab_root / n for n in ("nrRateMatchLDPC.m", "nrCodeBlockSegmentLDPC.m", "nrPDSCH.m")]
    methods = {
        "operation": "SAVED_CANONICAL_MAT_AND_RAW_OFFLINE_METRICS_ONLY",
        "new_rf_attempts": 0, "new_rx_decodes": 0, "new_channel_estimates": 0,
        "coordinate_system": "All symbols, subcarriers, code blocks and bit positions zero based; grid1740x14 column-major.",
        "dd_evm": "100*sqrt(sum(abs(saved_equalized-nearest_unit_QPSK)^2)/sum(abs(nearest_unit_QPSK)^2)). Matches saved decoder summary.",
        "known_tx_evm": "Same formula against unit QPSK determined by the exact receipt-bound measured TX waveform PDSCH I/Q signs. No gain/phase refit.",
        "known_quantized_evm": "Additional overall EVM against actual signed-int16 TX/16384, rather than ideal unit QPSK.",
        "hard_bit_errors": "Count sign errors on I and Q against exact known TX QPSK per RE; pre-FEC coded hard decisions, not decoded payload BER. Common scrambling XOR preserves Hamming differences.",
        "cb_assignment": "Single-layer PDSCH maps consecutive modulated bits. nrRateMatchLDPC concatenates 3 independent CB outputs, 14578 bits / 7289 QPSK RE each; per-CB internal interleaving does not cross CB boundaries.",
        "payload_error_bits": "Actual already-decoded 2688-byte TB XOR its receipt-bound expected TB; MSB-first bit positions. CB segmentation has7176 payload+TBCRC bits per block; saved TB excludes trailing24-bit TBCRC, so denominators7176/7176/7152.",
        "raw_dmrs_correlation": "abs(vdot(known_DMRS,raw_RX))/sqrt(sum(abs(raw_RX)^2)*sum(abs(known_DMRS)^2)); uncorrected frequency-selective channel can make this small even for PASS.",
        "dmrs_mmse_correlation": "Same normalized correlation after rx*conj(saved_H)/(abs(saved_H)^2+saved_nvar). In-sample: saved H was estimated from these same DMRS, not an independent RF-quality test. Only symbol2 contains580DMRS; all other symbols NA.",
        "ptrs_mmse_cpe_correlation": "Normalized reference correlation after same saved-H MMSE and exp(-j*savedCPE). In-sample: PTRS supplied the saved CPE; 13 non-DMRS symbols only.",
        "alignment_self_check": "Recompute only single-layer MMSE arithmetic plus saved CPE from saved raw/H/nvar and exact indices; compare to saved21867-element equalizedPDSCH. No channel estimation, demodulator/decoder or MATLAB RX invocation.",
        "rf_power": "No calibrated RF power, SNR, overload or clock inference from these metrics.",
    }
    result = {"schema": "HELIX_P1_EQUALIZED_METRICS_V1", "methods": methods,
              "source": identity(Path(__file__)), "mapping": identity(mapping_path),
              "mapping_metadata": identity(OUT / "reference_mapping_metadata.json"),
              "mapping_export_command": export_receipt,
              "mapping_export_source": identity(OUT / "export_reference_mapping.m"),
              "canonical_parser_sources": readers.provenance,
              "mapping_and_cb_source_identities": [identity(p) for p in sources],
              "batch_provenance": provenance, "capture_count": len(captures),
              "crc_pass_count": sum(p["crc_pass"] for p in captures), "captures": captures,
              "per_symbol": identity(OUT / "per_symbol.csv"),
              "per_symbol_cb": identity(OUT / "per_symbol_cb.csv"),
              "payload_error_positions": identity(OUT / "payload_error_bits.csv")}
    write_json(OUT / "RESULT.json", result)
    print(json.dumps({"captures": len(captures), "saved_eq_reconstruction_max_error":
                      max(c["saved_eq_reconstruction_max_absolute_error"] for c in captures),
                      "result": str(OUT / "RESULT.json")}, indent=2))


if __name__ == "__main__":
    main()
