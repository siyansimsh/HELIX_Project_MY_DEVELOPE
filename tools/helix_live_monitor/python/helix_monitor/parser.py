"""Read saved RX7.2x artifacts; never bind or consume a HELIX socket."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

import numpy as np

from .canonical import CanonicalReaders, sha256
from .model import GRID_SCALE, GridContract, Snapshot

MAX_ARTIFACT_BYTES = 16 * 1024 * 1024
RUN_NAME = re.compile(r"run_(\d+)$")


def signature(path: Path) -> tuple[int, int, int] | None:
    try:
        stat = path.stat()
        return stat.st_ino, stat.st_size, stat.st_mtime_ns
    except FileNotFoundError:
        return None


def read_json(path: Path) -> dict[str, Any]:
    if path.stat().st_size > MAX_ARTIFACT_BYTES:
        raise ValueError(f"{path}: exceeds the 16 MiB artifact limit")

    def reject_constant(value: str) -> None:
        raise ValueError(f"{path}: nonfinite JSON number {value}")

    value = json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant)
    if not isinstance(value, dict):
        raise ValueError(f"{path}: JSON root must be an object")
    return value


def finite(value: Any) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
        return float(value)
    return None


def metadata(manifest: dict[str, Any], contract: GridContract | None) -> dict[str, Any]:
    phy, rf = manifest.get("phy", {}), manifest.get("rf", {})
    bw = phy.get("bandwidth_mode")
    scs = {"BW_MODE_LOW": 30, "BW_LOW": 30, "BW_MODE_HIGH": 240, "BW_HIGH": 240}.get(bw)
    return {
        "rf_carrier_mhz_recorded": rf.get("center_frequency_mhz"),
        "bw_mode": bw,
        "scs_khz_from_bw": scs,
        "n_re": phy.get("n_re"),
        "active_subcarriers": contract.subcarriers if contract else None,
        "rx_split": phy.get("rx_split"),
        "tx_split": phy.get("tx_split"),
        "modulation": phy.get("modulation"),
        "code_rate": phy.get("code_rate"),
        "experiment_name": manifest.get("experiment_name"),
        "manifest_capture_status": manifest.get("capture", {}).get("status"),
        "expected_bytes": contract.expected_bytes if contract else None,
        "received_bytes": None,
        "datagram_count": None,
        "expected_datagrams": None,
        "last_data_monotonic_ns": None,
        "signal_power_producer_units": None,
        "noise_power_producer_units": None,
        "cfo_hz": None,
        "snr_star_db_unit_signal": None,
        "decoder_artifact_state": "WAITING",
    }


def _same(expected: Any, actual: Any) -> bool:
    if isinstance(expected, str) and isinstance(actual, str):
        return expected.upper() == actual.upper()
    return expected == actual


def validate_profile(manifest: dict[str, Any], supplied: dict[str, Any]) -> None:
    """Fail closed on every monitor profile field that the operator supplied."""
    fields = {
        "phy": ("rx_split", "tx_split", "n_re", "symbols_per_slot", "active_subcarriers",
                "modulation", "code_rate", "bandwidth_mode"),
        "rf": ("center_frequency_mhz",),
        "capture": ("expected_rx_bytes_per_packet", "rx_bytes_per_packet"),
    }
    for section, names in fields.items():
        expected_section = supplied.get(section, {})
        actual_section = manifest.get(section, {})
        for name in names:
            if name in expected_section and not _same(expected_section[name], actual_section.get(name)):
                raise ValueError(f"published manifest conflicts with monitor contract: {section}.{name}")
    requirements = supplied.get("monitor_requirements", {})
    text = str(manifest.get("experiment_name", "")).lower()
    required_name = requirements.get("experiment_name_contains")
    if required_name and str(required_name).lower() not in text:
        raise ValueError("published manifest is not the required Fresh015 experiment family")
    protocol = str(manifest.get("control", {}).get("protocol", "")).lower()
    for token in requirements.get("control_protocol_contains", []):
        if str(token).lower() not in protocol:
            raise ValueError(f"published control protocol lacks required token: {token}")


def lifecycle(state: str, grid: np.ndarray | None, telem: dict[str, Any]) -> str:
    if grid is not None:
        return "COMPLETE"
    if state.startswith("timeout") or (str(telem.get("transport_status", "")).startswith("timeout")
                                       and telem.get("received_bytes") == 0):
        return "NO DATA"
    if (telem.get("capture_file_bytes") not in (None, 0)
            or telem.get("received_bytes") not in (None, 0)
            or state not in ("waiting_for_manifest", "waiting_for_capture")):
        return "PARTIAL"
    return "WAITING"


class CaptureParser:
    """Parse either a flat runner result or canonical ``run_N/engine`` layout."""

    def __init__(self, root: Path, readers: CanonicalReaders, mode: str,
                 supplied_contract: dict[str, Any] | None = None):
        self.root = root.resolve()
        self.readers = readers
        self.mode = mode
        self.supplied_contract = supplied_contract
        if self.root.name == "engine":
            self.layout = "canonical_run"
            self.capture_root = self.root
            self.run_root = self.root.parent
        elif RUN_NAME.fullmatch(self.root.name):
            self.layout = "canonical_run"
            self.run_root = self.root
            self.capture_root = self.root / "engine"
        elif (self.root / "engine").is_dir() and (self.root / "decode").exists():
            self.layout = "canonical_run"
            self.run_root = self.root
            self.capture_root = self.root / "engine"
        else:
            self.layout = "flat_runner"
            self.run_root = self.root
            self.capture_root = self.root
        if self.layout == "canonical_run":
            self.analysis_root = self.run_root / "decode" / "canonical"
            self.fixed_result_path = self.run_root / "decode" / "FIXED_10392_BARRIER_REPRO_RESULT.json"
            self.run_pass_path = self.run_root / "RUN_PASS.json"
        else:
            self.analysis_root = self.capture_root / "analysis" / "split7_2x"
            self.fixed_result_path = self.capture_root / "analysis" / "FIXED_10392_BARRIER_REPRO_RESULT.json"
            self.run_pass_path = self.capture_root / "RUN_PASS.json"
        self.manifest_path = self.capture_root / "manifest.json"
        self.raw_dir = self.capture_root / "raw"
        self.transport_dir = self.capture_root / "transport"
        self.metadata_dir = self.capture_root / "metadata"
        self.stage_evidence_path = self.capture_root / "stage_evidence.json"

    def manifest(self) -> tuple[dict[str, Any], GridContract | None, str]:
        if self.manifest_path.exists():
            manifest = read_json(self.manifest_path)
            contract = GridContract.from_manifest(manifest)
            if self.supplied_contract:
                specified = GridContract.from_manifest(self.supplied_contract)
                if contract != specified:
                    raise ValueError("published manifest conflicts with supplied monitor grid contract")
                validate_profile(manifest, self.supplied_contract)
            return manifest, contract, self.manifest_path.name
        if self.supplied_contract:
            return (self.supplied_contract, GridContract.from_manifest(self.supplied_contract),
                    "user-supplied monitor contract")
        return {}, None, "waiting_for_manifest"

    def paths(self, index: int | None) -> list[Path]:
        paths = [self.manifest_path, self.stage_evidence_path, self.fixed_result_path,
                 self.run_pass_path, self.analysis_root / "summary.json",
                 self.run_root / "decode" / "decoded_payload_msb_first.bin",
                 self.run_root / "decode" / "reference_payload_msb_first.bin"]
        if index is not None:
            paths.extend([
                self.raw_dir / f"Packet_{index}.bin",
                self.transport_dir / f"Packet_{index}_transport.json",
                self.metadata_dir / f"Channel_Est_{index}.bin",
                self.analysis_root / "channel" / f"Packet_{index}_channel.mat",
            ])
        return paths

    def _canonical_requirements(self, telem: dict[str, Any]) -> None:
        req = (self.supplied_contract or {}).get("monitor_requirements", {})
        delay = req.get("runtime_ssb_delay")
        if delay is None:
            return
        if not self.stage_evidence_path.exists():
            telem["canonical_runtime_gate"] = "PENDING: stage_evidence.json"
            return
        stage = read_json(self.stage_evidence_path)
        if stage.get("runtime_ssb_delay") != delay:
            raise ValueError(f"runtime_ssb_delay is not required value {delay}")
        telem["runtime_ssb_delay"] = delay
        telem["canonical_runtime_gate"] = "MATCH"

    def parse(self, index: int | None) -> Snapshot:
        errors: list[str] = []
        try:
            manifest, contract, contract_source = self.manifest()
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            telem = {"lifecycle_state": "PARTIAL", "processing_stage": "WAITING",
                     "decoder_artifact_state": "WAITING", "no_rx_data": False}
            return Snapshot(str(self.run_root), index, self.mode, "invalid_manifest",
                            telemetry=telem, errors=(str(exc),))
        telem = metadata(manifest, contract)
        mode = self.mode + (" | HOST-ONLY FIXTURE / NOT RF" if manifest.get("dry_run") else "")
        telem.update({
            "layout": self.layout,
            "capture_root": str(self.capture_root),
            "contract_source": contract_source,
            "raw_format": "little-endian int16; 64-bit beat I0 I1 Q0 Q1",
        })
        try:
            self._canonical_requirements(telem)
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            telem.update({"lifecycle_state": "PARTIAL", "processing_stage": "WAITING",
                          "no_rx_data": False})
            return Snapshot(str(self.run_root), index, mode, "canonical_profile_mismatch",
                            telemetry=telem, errors=(str(exc),))
        grid = cfr = equalized = None
        cfr_kind = "N/A"
        stage = "Raw / Pre-equalization constellation (all grid REs)"
        state = "waiting_for_capture" if contract else "waiting_for_manifest"
        before = [signature(path) for path in self.paths(index)]
        if index is not None:
            raw = self.raw_dir / f"Packet_{index}.bin"
            transport = self.transport_dir / f"Packet_{index}_transport.json"
            if transport.exists():
                try:
                    report = read_json(transport)
                    receive = report["receive"]
                    if report.get("packet_index_zero_based", index) != index:
                        raise ValueError("transport packet index mismatch")
                    profile = report.get("profile", {})
                    if str(profile.get("rx_split", "SPLIT7_2x")).upper() != "SPLIT7_2X":
                        raise ValueError("transport profile is not RX7.2x")
                    if contract and profile.get("n_re", contract.n_re) != contract.n_re:
                        raise ValueError("transport n_re conflicts with manifest")
                    for key in ("expected_bytes", "received_bytes", "observed_datagram_count",
                                "expected_datagram_count"):
                        value = receive.get(key)
                        if value is not None and (type(value) is not int or value < 0):
                            raise ValueError(f"transport {key} must be a nonnegative integer")
                    if contract and receive.get("expected_bytes") != contract.expected_bytes:
                        raise ValueError("transport byte contract conflicts with manifest")
                    telem.update({
                        "transport_status": receive.get("status"),
                        "expected_bytes": receive.get("expected_bytes"),
                        "received_bytes": receive.get("received_bytes"),
                        "datagram_count": receive.get("observed_datagram_count"),
                        "expected_datagrams": receive.get("expected_datagram_count"),
                        "transport_errno": receive.get("errno"),
                        "transport_error": receive.get("error"),
                        "transport_sha256": sha256(transport),
                    })
                    timeline = report.get("control_timeline", {})
                    start, end = timeline.get("receive_start_ns"), timeline.get("receive_complete_ns")
                    if isinstance(start, int) and isinstance(end, int) and end >= start > 0:
                        telem["receive_duration_ms"] = (end - start) / 1e6
                    stamps = [d.get("monotonic_timestamp_ns") for d in report.get("datagrams", [])]
                    stamps = [v for v in stamps if isinstance(v, int) and v > 0]
                    if stamps and receive.get("received_bytes", 0) > 0:
                        telem["last_data_monotonic_ns"] = max(stamps)
                    state = receive.get("status", "unknown_transport")
                except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
                    errors.append(f"transport: {exc}")
                    state = "malformed_transport"
            if raw.exists():
                size = raw.stat().st_size
                telem["capture_file_bytes"] = size
                telem["file_mtime_ns_not_rf_time"] = raw.stat().st_mtime_ns
                if contract:
                    if size > contract.expected_bytes or size % 8:
                        errors.append(f"raw: malformed length {size}; expected {contract.expected_bytes}")
                        state = "malformed_packet"
                    elif size < contract.expected_bytes:
                        state = "incomplete_packet"
                    else:
                        try:
                            grid = (self.readers.complex_samples(raw, contract.expected_bytes)
                                    .reshape((contract.subcarriers, contract.symbols), order="F") / GRID_SCALE)
                            telem["raw_sha256"] = sha256(raw)
                            state = "complete" if not errors else "complete_with_artifact_errors"
                            if telem["received_bytes"] is None:
                                telem["received_bytes"] = size
                                telem["received_bytes_source"] = "saved raw file; transport unavailable"
                            elif (telem["received_bytes"] != size
                                  or telem.get("transport_status") != "complete"):
                                errors.append("raw and transport evidence conflict")
                                state = "evidence_conflict"
                                grid = None
                        except (OSError, ValueError) as exc:
                            errors.append(f"raw: {exc}")
                            state = "malformed_packet"
                else:
                    state = "waiting_for_manifest"
            elif state == "complete":
                state = "capture_file_pending_or_missing"
            if contract and grid is not None:
                cfr, equalized, cfr_kind, product_errors = self.channel_products(index, contract, telem)
                errors.extend(product_errors)
                if equalized is not None:
                    stage = "Equalized PDSCH (verified canonical analysis artifact)"
                try:
                    self.scalars(index, manifest, telem)
                except (ValueError, TypeError, KeyError, AttributeError) as exc:
                    errors.append(f"manifest scalars: {exc}")
                errors.extend(self.fixed_decoder_metrics(index, contract, telem))
        telem["packet_complete"] = grid is not None
        telem["no_rx_data"] = (grid is None and telem.get("received_bytes") in (None, 0)
                               and telem.get("capture_file_bytes") in (None, 0))
        telem["lifecycle_state"] = lifecycle(state, grid, telem)
        if grid is None:
            telem["processing_stage"] = "WAITING" if telem["lifecycle_state"] == "WAITING" else "TRANSPORT"
        elif telem.get("decoder_artifact_state") == "DECODED RESULT":
            telem["processing_stage"] = "DECODED RESULT"
        elif equalized is not None:
            telem["processing_stage"] = "CANONICAL ANALYSIS"
        else:
            telem["processing_stage"] = "RAW GRID"
        if before != [signature(path) for path in self.paths(index)]:
            return Snapshot(str(self.run_root), index, self.mode, "files_changing",
                            telemetry=telem, errors=("Files changed during read; retrying on next poll",))
        return Snapshot(str(self.run_root), index, mode, state, grid=grid, cfr=cfr,
                        equalized=equalized, cfr_kind=cfr_kind, constellation_stage=stage,
                        telemetry=telem, errors=tuple(errors))

    def _product_path(self, value: str, expected: Path) -> Path:
        published = Path(value)
        if published.is_absolute():
            return published.resolve()
        candidates = [(self.analysis_root / published).resolve(),
                      (self.capture_root / published).resolve(),
                      (self.run_root / published).resolve()]
        expected = expected.resolve()
        return expected if expected in candidates else candidates[0]

    def channel_products(self, index: int, contract: GridContract,
                         telem: dict[str, Any]) -> tuple[np.ndarray | None, np.ndarray | None, str, list[str]]:
        errors: list[str] = []
        cfr = equalized = None
        kind = "N/A"
        ce = self.metadata_dir / f"Channel_Est_{index}.bin"
        if ce.exists():
            try:
                cfr = self.readers.complex_samples(ce, contract.subcarriers * 4)
                kind = "Exported CE (raw producer counts)"
                telem["ce_sha256"] = sha256(ce)
            except (OSError, ValueError) as exc:
                errors.append(f"CE: {exc}")
        channel = self.analysis_root / "channel" / f"Packet_{index}_channel.mat"
        summary_path = self.analysis_root / "summary.json"
        if channel.exists():
            try:
                summary = read_json(summary_path)
                packets = [p for p in summary["packets"] if p.get("packet_index") == index]
                if len(packets) != 1:
                    raise ValueError("canonical summary packet association is missing/ambiguous")
                packet = packets[0]
                if packet.get("status") != "decoded" or packet.get("raw_sha256") != telem.get("raw_sha256"):
                    raise ValueError("canonical product lacks matching decoded raw SHA-256")
                if self._product_path(packet["channel_product"], channel) != channel.resolve():
                    raise ValueError("canonical channel_product path does not match local product")
                cfg = summary["configuration"]
                expected = {"n_re": contract.n_re, "active_subcarriers": contract.subcarriers,
                            "symbols_per_slot": contract.symbols, "grid_scaling": GRID_SCALE,
                            "expected_grid_bytes": contract.expected_bytes}
                if any(cfg.get(key) != value for key, value in expected.items()):
                    raise ValueError("canonical product dimensions/scaling conflict with capture")
                if channel.stat().st_size > MAX_ARTIFACT_BYTES:
                    raise ValueError("channel MAT exceeds 16 MiB artifact limit")
                products = self.readers.mat(channel)
                if np.asarray(products["packet_index"]).size != 1 or int(products["packet_index"].item()) != index:
                    raise ValueError("MAT packet_index mismatch")
                host_cfr = np.squeeze(products["estChannelGrid"])
                eq = products["equalizedPDSCH"].reshape(-1)
                if host_cfr.shape != (contract.subcarriers, contract.symbols):
                    raise ValueError(f"MAT CFR shape mismatch: {host_cfr.shape}")
                if not 0 < eq.size <= contract.subcarriers * contract.symbols:
                    raise ValueError("MAT equalized symbol count outside grid bounds")
                if not np.all(np.isfinite(host_cfr)) or not np.all(np.isfinite(eq)):
                    raise ValueError("MAT channel/equalized data contain nonfinite values")
                if cfr is None:
                    cfr = host_cfr.astype(np.complex64)
                    kind = "Host DM-RS CFR (verified canonical analysis, normalized units)"
                equalized = eq.astype(np.complex64)
                telem["snr_star_db_unit_signal"] = finite(products["snrDbUnitSignalAssumption"].item())
                telem["canonical_noise_variance"] = finite(products["noiseVariance"].item())
                telem["canonical_channel_sha256"] = sha256(channel)
                telem["canonical_summary_sha256"] = sha256(summary_path)
                telem["canonical_channel_source"] = str(channel)
                telem["decoder_artifact_state"] = "CANONICAL ANALYSIS"
            except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
                errors.append(f"canonical channel: {exc}")
        return cfr, equalized, kind, errors

    def _local_declared_file(self, value: Any, label: str) -> Path:
        if not isinstance(value, str) or not value:
            raise ValueError(f"{label} path missing")
        path = Path(value)
        if not path.is_absolute():
            path = self.run_root / path
        path = path.resolve()
        try:
            path.relative_to(self.run_root.resolve())
        except ValueError as exc:
            raise ValueError(f"{label} path escapes selected run") from exc
        if not path.is_file():
            raise ValueError(f"{label} file missing")
        if path.stat().st_size > MAX_ARTIFACT_BYTES:
            raise ValueError(f"{label} exceeds the 16 MiB artifact limit")
        return path

    def fixed_decoder_metrics(self, index: int, contract: GridContract,
                              telem: dict[str, Any]) -> list[str]:
        if index != 0 or not self.fixed_result_path.exists():
            return []
        try:
            result = read_json(self.fixed_result_path)
            identity = result["identity"]
            gate = result["raw_format_gate"]
            expected_gate = {
                "pass": True, "bytes": contract.expected_bytes, "byte_order": "little-endian",
                "component_type": "int16", "beat_order": "I0 I1 Q0 Q1",
                "int16_components": contract.subcarriers * contract.symbols * 2,
                "complex_samples": contract.subcarriers * contract.symbols,
                "grid_rows": contract.subcarriers, "grid_columns": contract.symbols,
                "grid_scaling": int(GRID_SCALE), "alternate_formats_tried": 0,
            }
            if any(gate.get(key) != value for key, value in expected_gate.items()):
                raise ValueError("fixed decoder raw-format gate conflicts with RX7.2x contract")
            if identity.get("raw_grid_sha256") != telem.get("raw_sha256"):
                raise ValueError("fixed decoder raw SHA-256 does not match selected Packet_0")
            if identity.get("manifest_sha256") != sha256(self.manifest_path):
                raise ValueError("fixed decoder manifest SHA-256 mismatch")
            summary_path = self.analysis_root / "summary.json"
            if identity.get("canonical_summary_sha256") != sha256(summary_path):
                raise ValueError("fixed decoder canonical summary SHA-256 mismatch")
            transport = self.transport_dir / f"Packet_{index}_transport.json"
            if identity.get("transport_receipt_sha256") != sha256(transport):
                raise ValueError("fixed decoder transport SHA-256 mismatch")
            bits = result["bit_exact"]
            decoded = self._local_declared_file(bits.get("decoded_payload_path"), "decoded payload")
            reference = self._local_declared_file(bits.get("reference_payload_path"), "reference payload")
            decoded_hash, reference_hash = sha256(decoded), sha256(reference)
            if decoded_hash != bits.get("decoded_payload_sha256"):
                raise ValueError("decoded payload SHA-256 mismatch")
            if reference_hash != bits.get("reference_payload_sha256"):
                raise ValueError("reference payload SHA-256 mismatch")
            payload_equal = decoded.read_bytes() == reference.read_bytes()
            if payload_equal is not bits.get("payload_bit_exact"):
                raise ValueError("payload integrity declaration conflicts with local payload files")
            if self.run_pass_path.exists():
                run_pass = read_json(self.run_pass_path)
                fixed_hash = run_pass.get("evidence_sha256", {}).get("fixed_decode")
                if fixed_hash and fixed_hash != sha256(self.fixed_result_path):
                    raise ValueError("RUN_PASS fixed decoder SHA-256 mismatch")
                barrier = run_pass.get("barrier", {})
                telem["fragmentation_completion_barrier"] = (
                    "PASS" if barrier.get("pre_priming_zero") is True
                    and barrier.get("post_priming_one") is True
                    and barrier.get("transition_before_measured_reservation") is True else "NOT PROVEN")
                telem["run_pass_status"] = run_pass.get("status")
            channel = result["channel_equalization"]
            ldpc = result["ldpc"]
            values = {
                "dmrs_raw_normalized_correlation": finite(channel.get("dmrs_raw_normalized_correlation")),
                "dmrs_equalized_normalized_correlation": finite(channel.get("dmrs_equalized_normalized_correlation")),
                "evm_rms_percent": finite(channel.get("qpsk_exact_reference_evm_rms_percent")),
                "evm_per_symbol_percent": channel.get("qpsk_exact_reference_evm_per_symbol_percent"),
                "cb_crc_pass": ldpc.get("cb_crc_pass"),
                "all_cb_crc_pass": ldpc.get("all_cb_crc_pass"),
                "tb_crc_pass": ldpc.get("tb_crc_pass"),
                "ber": finite(bits.get("ber")),
                "error_bit_count": bits.get("error_bit_count"),
                "payload_integrity": "PASS" if payload_equal else "FAIL",
                "decoded_payload_sha256": decoded_hash,
                "fixed_decoder_terminal_result": result.get("terminal_result"),
                "fixed_decoder_sha256": sha256(self.fixed_result_path),
                "decoder_artifact_state": "DECODED RESULT",
            }
            if not isinstance(values["cb_crc_pass"], list) or not all(
                    isinstance(value, bool) for value in values["cb_crc_pass"]):
                raise ValueError("fixed decoder CB CRC array is malformed")
            if not values["cb_crc_pass"] or not isinstance(values["all_cb_crc_pass"], bool):
                raise ValueError("fixed decoder aggregate CB CRC is malformed")
            if not isinstance(values["tb_crc_pass"], bool):
                raise ValueError("fixed decoder TB CRC is malformed")
            if type(values["error_bit_count"]) is not int or values["error_bit_count"] < 0:
                raise ValueError("fixed decoder error bit count is malformed")
            evm_symbols = values["evm_per_symbol_percent"]
            if not isinstance(evm_symbols, list) or len(evm_symbols) != contract.symbols or any(
                    finite(value) is None for value in evm_symbols):
                raise ValueError("fixed decoder per-symbol EVM is malformed")
            if any(values[name] is None for name in ("dmrs_raw_normalized_correlation",
                                                      "dmrs_equalized_normalized_correlation",
                                                      "evm_rms_percent", "ber")):
                raise ValueError("fixed decoder scalar metric is missing or nonfinite")
            telem.update(values)
            return []
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
            telem["decoder_artifact_state"] = "INVALID"
            return [f"fixed decoder: {exc}"]

    def scalars(self, index: int, manifest: dict[str, Any], telem: dict[str, Any]) -> None:
        capture = manifest.get("capture", {})
        count = capture.get("received_packets")
        raw_indices = sorted(int(path.stem.split("_")[1]) for path in self.raw_dir.glob("Packet_*.bin")
                             if path.stem.split("_")[1].isdigit())
        paired = (manifest.get("mode") == "loopback" and capture.get("status") == "complete"
                  and capture.get("receive_failures") == 0 and type(count) is int
                  and count == len(raw_indices) and count == capture.get("requested_packets")
                  and raw_indices == list(range(count)) and index < count)
        telem["scalar_pairing"] = "complete contiguous run" if paired else "N/A: ambiguous or unpublished"
        if not paired:
            return
        flags, measurements = manifest.get("metadata_flags", {}), manifest.get("measurements", {})
        for field, label, flag in [("signal_power", "signal_power_producer_units", "energy"),
                                   ("noise_power", "noise_power_producer_units", "energy"),
                                   ("cfo_hz", "cfo_recorded_host_hz", "cfo")]:
            values = measurements.get(field, [])
            if flags.get(flag) is True and isinstance(values, list) and len(values) == count:
                telem[label] = finite(values[index])
        if telem.get("cfo_recorded_host_hz") is not None:
            if telem["scs_khz_from_bw"] == 240:
                telem["cfo_hz"] = telem["cfo_recorded_host_hz"]
                telem["cfo_note"] = "recorded Host estimate; fixed 240 kHz conversion"
            else:
                telem["cfo_note"] = "N/A: Host used fixed 240 kHz conversion; BW_LOW Hz not validated"
