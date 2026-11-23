"""Local, receive-only ISAC demonstration page.

``conducted-replay`` serves the SHA-verified R1 received MP4 and saved DMRS
pilots from the same RX7.2x batch.  It does not acquire RF or claim Doppler.
``synthetic`` exercises P0-wrapped JPEG fragments and a known-frequency FFT.
Neither mode starts a board, TX, RX, MATLAB, or a camera.
"""

from __future__ import annotations

import argparse
from collections import deque
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
import math
from pathlib import Path
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit

import numpy as np

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
MONITOR_PYTHON = REPO / "tools/helix_live_monitor/python"
if str(MONITOR_PYTHON) not in sys.path:
    sys.path.insert(0, str(MONITOR_PYTHON))

from helix_monitor.canonical import CanonicalReaders  # noqa: E402
from tools.helix_isac_demo.framing import (  # noqa: E402
    FrameAssembler, fragment_frame, pack_frame_tbs, validated_fragment_payload,
)


ARCHIVE = REPO / ("results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/"
                  "P3MOV_bf67d7cb66a0_A10_R1/decoded_batch")
PILOTS = REPO / "results/isac_host_20261112_001/conducted_r1_dmrs_bound"
RECEIVED = REPO / "results/p3_mp4_30s_conducted_20261111_003/received/R1"
OFFLINE_JPEG = REPO / "results/isac_jpeg_offline_20261112_003"
OFFLINE_PILOTS = REPO / "results/isac_host_20261112_001/synthetic_jpeg_dmrs_003"
STATIC = Path(__file__).resolve().parent / "static"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text())


def checked_file(path: Path, expected: str, *, root: Path | None = None) -> Path:
    path = path.resolve(strict=True)
    if root is not None and not path.is_relative_to(root.resolve()):
        raise ValueError(f"path escapes source root: {path}")
    if sha256(path) != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return path


def checked_descriptor(descriptor: dict, *, root: Path, expected_path: Path | None = None) -> Path:
    path = Path(descriptor["path"])
    if not path.is_absolute():
        path = root / path
    path = checked_file(path, descriptor["sha256"], root=root)
    if "size_bytes" in descriptor and path.stat().st_size != descriptor["size_bytes"]:
        raise ValueError(f"file size disagrees with receipt: {path}")
    if expected_path is not None and path != expected_path.resolve():
        raise ValueError(f"receipt points to a different file: {path}")
    return path


class ConductedReplay:
    """Bind video and pilots to one saved batch before exposing either."""

    mode = "CONDUCTED_REPLAY"

    def __init__(self, *, archive: Path = ARCHIVE, pilots: Path = PILOTS,
                 received: Path = RECEIVED, interval_s: float = 1.0):
        self.archive = archive.resolve()
        self.pilots = pilots.resolve()
        self.received = received.resolve()
        if interval_s <= 0:
            raise ValueError("replay interval must be positive")
        self.interval_s = interval_s
        self.lock = threading.RLock()
        self.started = time.monotonic()
        self.last_update = self.started
        self.replay_position = 0
        self.reader = CanonicalReaders()

        manifest_path = self.archive / "manifest.json"
        manifest = read_json(manifest_path)
        binding = read_json(self.pilots / "BINDING.json")
        export_path = self.pilots / "DMRS_EXPORT.json"
        export = read_json(checked_file(export_path, binding["product_summary_sha256"], root=self.pilots))
        summary = read_json(self.archive / "analysis/split7_2x/summary.json")
        verified = read_json(self.received / "VERIFIED.json")
        if manifest["contract"] != "HELIX_RUN_ARCHIVE_V1" or binding["contract"] != "HELIX_ISAC_DMRS_BINDING_V1":
            raise ValueError("unexpected archive or pilot binding contract")
        if (verified.get("status") != "CURRENT_TRANSFER_CRC_AND_FILE_SHA_PASS" or
                verified.get("source_is_current_transfer") is not True):
            raise ValueError("received MP4 lacks current-transfer CRC/SHA verification")
        if summary.get("decode_status") != "PASS":
            raise ValueError("Host decode summary is not PASS")
        batch_path = checked_descriptor(verified["result"], root=self.archive.parent,
                                        expected_path=self.archive.parent / "BATCH_RESULT.json")
        batch_result = read_json(batch_path)
        if (batch_result.get("status") != "FULL_FILE_SHA_PASS_ONCE" or
                batch_result.get("decode", {}).get("status") != "FULL_FILE_SHA_PASS_ONCE" or
                batch_result.get("batch_id") != verified["batch_id"]):
            raise ValueError("batch result lacks full-file SHA PASS for the received MP4")
        decode = batch_result["decode"]
        checked_descriptor(decode["archive"], root=self.archive,
                           expected_path=self.archive / "manifest.json")
        checked_descriptor(decode["summary"], root=self.archive,
                           expected_path=self.archive / "analysis/split7_2x/summary.json")
        assembly_path = checked_descriptor(decode["assembly"], root=self.archive / "application")
        checked_descriptor(verified["assembly"], root=self.archive / "application",
                           expected_path=assembly_path)
        assembly = read_json(assembly_path)
        if (assembly.get("status") != "OFFLINE_FILE_INTEGRITY_PASS" or
                assembly.get("run_manifest_sha256") != sha256(manifest_path) or
                assembly.get("file_sha256") != verified["received"]["sha256"] or
                assembly.get("recovered", {}).get("sha256") != verified["received"]["sha256"] or
                assembly.get("analysis_summary", {}).get("sha256") != decode["summary"]["sha256"]):
            raise ValueError("MP4 assembly receipt does not bind this archive and file")
        checked_descriptor(assembly["recovered"], root=assembly_path.parent,
                           expected_path=assembly_path.parent / "recovered.mp4")
        manifest_sha = sha256(manifest_path)
        if binding["archive"] != str(self.archive) or binding["source_manifest_sha256"] != manifest_sha:
            raise ValueError("pilot export belongs to a different source archive")
        if summary["run_manifest_sha256"] != manifest_sha:
            raise ValueError("decoded summary belongs to a different source archive")
        if export["contract"] != "HELIX_ISAC_DMRS_EXPORT_V1" or export["time_source"] != "NONE_IN_GRID":
            raise ValueError("unexpected pilot export contract or time source")
        if export["cross_acquisition_phase_comparable"] is not False:
            raise ValueError("this viewer requires the explicit unknown cross-packet phase state")
        if export["public_phy_sha256"] != binding["public_phy_sha256"]:
            raise ValueError("public PHY identity mismatch")
        batch = verified["batch_id"]
        if not batch or not all(row["attempt_id"].startswith(batch + "_C") for row in manifest["inputs"]):
            raise ValueError("received MP4 and RX grids do not name the same batch")
        self.movie = checked_file(Path(verified["received"]["path"]), verified["received"]["sha256"], root=self.received)
        if self.movie.stat().st_size != verified["received"]["size_bytes"]:
            raise ValueError("received MP4 size mismatch")
        self.batch_id = batch
        self.cfr_source = "MEASURED_CONDUCTED_RX72X_GRID"
        self.movie_sha256 = verified["received"]["sha256"]
        self.rows = {int(row["wire_index"]): row for row in export["rows"]}
        inputs = {int(row["index"]): row for row in manifest["inputs"]}
        decoded = {int(row["packet_index"]): row for row in summary["packets"]}
        if not self.rows or sorted(self.rows) != sorted(binding["selected_indices"]):
            raise ValueError("pilot row selection mismatch")
        if set(self.rows) != set(inputs) or set(decoded) != set(inputs):
            raise ValueError("conducted replay requires all source grids and decoded TBs")
        if any(packet.get("status") != "decoded" or packet.get("crc_pass") is not True or
               packet.get("nr_tb_crc_pass") is not True or packet.get("nr_tb_crc_remainder") != 0 or
               packet.get("code_block_crc_errors") != [0, 0, 0]
               for packet in decoded.values()):
            raise ValueError("one or more Host decoded TBs did not pass CRC")
        batch_chunks = {int(row["wire_index"]): row for row in decode["chunks"]}
        if set(batch_chunks) != set(inputs) or any(
                item.get("status") != "PASS" or item.get("tb_crc_pass") is not True or
                item.get("cb_crc_errors") != [0, 0, 0] or item.get("target_identity_pass") is not True or
                item.get("decoded_tb_sha256") != decoded[i]["decoded_tb"]["sha256"] or
                item.get("expected_tb_sha256") != item.get("decoded_tb_sha256")
                for i, item in batch_chunks.items()):
            raise ValueError("batch per-TB receipt disagrees with Host decode/identity")
        for i, row in self.rows.items():
            source = inputs[i]
            if (row["acquisition_id"], row["raw_sha256"]) != (source["attempt_id"], source["raw"]["sha256"]):
                raise ValueError(f"pilot grid identity mismatch at {i}")
            packet = decoded.get(i)
            if packet is None or (packet["attempt_id"], packet["raw_sha256"]) != (row["acquisition_id"], row["raw_sha256"]):
                raise ValueError(f"decode/pilot identity mismatch at {i}")
            product = Path(row["product"]).resolve()
            if product.parent != self.pilots / "products":
                raise ValueError("pilot product path escapes output root")
            checked_file(product, row["product_sha256"], root=self.pilots)
        self.indices = sorted(self.rows)
        self.missing = list(binding.get("missing_grid_indices", sorted(set(inputs) - set(self.rows))))
        if set(self.missing) != set(inputs) - set(self.rows):
            raise ValueError("missing-grid receipt disagrees with source archive")
        self.command_times = {int(row["wire_index"]): row["measured_trigger_command_ns"]
                              for row in binding.get("host_command_times", [])}
        self.binding_sha256 = sha256(self.pilots / "BINDING.json")
        self.manifest_sha256 = manifest_sha
        self.pilot_count = len(self.indices)
        self.rx_complete_tb_count = len(decoded)
        self._pilot_cache: dict[int, dict] = {}
        self.cfr_for(self.indices[0])  # Fail before serving if the first MAT is unusable.

    def run(self, stop: threading.Event) -> None:
        while not stop.wait(self.interval_s):
            with self.lock:
                self.replay_position = (self.replay_position + 1) % self.pilot_count
                self.last_update = time.monotonic()

    def cfr_for(self, index: int) -> dict:
        if index not in self.rows:
            raise KeyError(index)
        with self.lock:
            if index in self._pilot_cache:
                return self._pilot_cache[index]
        row = self.rows[index]
        mat = self.reader.mat(checked_file(Path(row["product"]), row["product_sha256"], root=self.pilots))
        required = ("pilotCfr", "pilotSubcarrierZeroBased", "pilotSymbolZeroBased", "wireIndex")
        if any(name not in mat for name in required):
            raise ValueError(f"missing measured pilot field in {row['product']}")
        cfr = mat["pilotCfr"].ravel()
        subcarriers = mat["pilotSubcarrierZeroBased"].ravel()
        symbols = mat["pilotSymbolZeroBased"].ravel()
        if (len(cfr) != row["pilot_count"] or len(cfr) != len(subcarriers) or
                len(cfr) != len(symbols) or int(mat["wireIndex"].ravel()[0]) != index):
            raise ValueError(f"pilot dimensions or wire identity mismatch at {index}")
        command_ns = self.command_times.get(index)
        previous_ns = self.command_times.get(index - 1)
        result = {
            "source": self.cfr_source, "batch_id": self.batch_id,
            "wire_index": index, "acquisition_id": row["acquisition_id"],
            "raw_sha256": row["raw_sha256"], "product_sha256": row["product_sha256"],
            "subcarrier_zero_based": subcarriers.astype(int).tolist(),
            "symbol_zero_based": symbols.astype(int).tolist(),
            "amplitude_db_relative": (20 * np.log10(np.maximum(np.abs(cfr), 1e-12))).round(3).tolist(),
            "phase_rad": np.angle(cfr).round(5).tolist(),
            "pilot_count": len(cfr), "scs_hz": 30000,
            "host_measured_trigger_command_ns": command_ns,
            "previous_host_command_gap_s": ((command_ns - previous_ns) / 1e9
                                            if command_ns is not None and previous_ns is not None else None),
            "rf_pilot_time": None, "rf_pilot_interval_s": None,
            "cross_acquisition_phase_comparable": False,
            "doppler_hz": None,
        }
        with self.lock:
            self._pilot_cache[index] = result
        return result

    def status(self) -> dict:
        with self.lock:
            index = self.indices[self.replay_position]
            age = time.monotonic() - self.last_update
        return {
            "mode": self.mode, "label": "實測資料重播：conducted R1（非即時 OTA）",
            "video_source": "RX/Host 解碼後整檔 MP4；非 JPEG 串流",
            "sensing_source": "同批 RX7.2x grid 均衡前 DMRS 複數 CFR",
            "batch_id": self.batch_id, "same_batch_verified": True,
            "source_manifest_sha256": self.manifest_sha256, "pilot_binding_sha256": self.binding_sha256,
            "movie_sha256": self.movie_sha256,
            "rx_complete_tb_count": self.rx_complete_tb_count, "rx_complete_frames": None,
            "actual_fps": None, "last_frame_age_s": None,
            "media_frame_metrics_source": "browser playback; historical decoded MP4",
            "current_wire_index": index, "pilot_count": self.pilot_count,
            "first_wire_index": self.indices[0], "last_wire_index": self.indices[-1],
            "expected_grid_count": self.pilot_count + len(self.missing),
            "missing_grid_indices": self.missing, "sensing_gap_count": len(self.missing),
            "sensing_replay_update_age_s": round(age, 3),
            "replay_step_s": self.interval_s, "replay_step_is_rf_time": False,
            "rf_pilot_interval_s": None, "cross_acquisition_phase_comparable": False,
            "real_doppler_hz_available": False,
            "live_ota_available": False,
        }


class CfrOnlyReplay(ConductedReplay):
    """Saved-pilot replay with no video or TB CRC dependency.

    This accepts a grid even when its payload decode failed CRC. It verifies
    each available raw-grid binding and pilot MAT before displaying the CFR.
    """

    mode = "CFR_ONLY_REPLAY"

    def __init__(self, *, archive: Path = ARCHIVE, pilots: Path = PILOTS,
                 interval_s: float = 1.0):
        self.archive = archive.resolve()
        self.pilots = pilots.resolve()
        if interval_s <= 0:
            raise ValueError("replay interval must be positive")
        self.interval_s = interval_s
        self.lock = threading.RLock()
        self.started = time.monotonic()
        self.last_update = self.started
        self.replay_position = 0
        self.reader = CanonicalReaders()
        manifest_path = self.archive / "manifest.json"
        manifest = read_json(manifest_path)
        binding = read_json(self.pilots / "BINDING.json")
        export = read_json(checked_file(self.pilots / "DMRS_EXPORT.json",
                                        binding["product_summary_sha256"], root=self.pilots))
        if (manifest["contract"] != "HELIX_RUN_ARCHIVE_V1" or
                binding["contract"] != "HELIX_ISAC_DMRS_BINDING_V1" or
                export["contract"] != "HELIX_ISAC_DMRS_EXPORT_V1" or
                export["time_source"] != "NONE_IN_GRID" or
                export["cross_acquisition_phase_comparable"] is not False):
            raise ValueError("unexpected saved-grid or DMRS contract")
        manifest_sha = sha256(manifest_path)
        if (binding["archive"] != str(self.archive) or
                binding["source_manifest_sha256"] != manifest_sha or
                binding["public_phy_sha256"] != export["public_phy_sha256"]):
            raise ValueError("pilot export does not belong to selected source archive")
        inputs = {int(row["index"]): row for row in manifest["inputs"]}
        self.rows = {int(row["wire_index"]): row for row in export["rows"]}
        if (not self.rows or set(self.rows) - set(inputs) or
                sorted(self.rows) != sorted(binding["selected_indices"])):
            raise ValueError("pilot rows do not match selected saved grids")
        for index, row in self.rows.items():
            source = inputs[index]
            if (row["acquisition_id"], row["raw_sha256"]) != (source["attempt_id"], source["raw"]["sha256"]):
                raise ValueError(f"pilot/raw-grid identity mismatch at {index}")
            product = Path(row["product"]).resolve()
            if product.parent != self.pilots / "products":
                raise ValueError("pilot product path escapes output root")
            checked_file(product, row["product_sha256"], root=self.pilots)
        self.indices = sorted(self.rows)
        self.pilot_count = len(self.indices)
        self.missing = list(binding.get("missing_grid_indices", []))
        self.unexported = sorted(set(inputs) - set(self.rows))
        if set(self.missing) & (set(inputs) | set(self.rows)):
            raise ValueError("missing-grid indices overlap saved grids")
        self.expected_grid_count = int(binding.get("requested_grid_count",
                                                   len(inputs) + len(self.missing)))
        if self.expected_grid_count < len(set(inputs) | set(self.missing)):
            raise ValueError("requested-grid count smaller than saved/missing index set")
        self.batch_id = self.archive.parent.name
        if not all(row["acquisition_id"].startswith(self.batch_id + "_C") for row in self.rows.values()):
            raise ValueError("pilot acquisition ID disagrees with selected batch")
        self.cfr_source = ("MEASURED_SAVED_RX72X_GRID_NO_TB_CRC_GATE"
                           if manifest.get("hardware_accessed") is True else
                           "SYNTHETIC_SAVED_RX72X_GRID_NO_TB_CRC_GATE")
        self.is_hardware = manifest.get("hardware_accessed") is True
        self.manifest_sha256 = manifest_sha
        self.binding_sha256 = sha256(self.pilots / "BINDING.json")
        self.command_times = {int(row["wire_index"]): row["measured_trigger_command_ns"]
                              for row in binding.get("host_command_times", [])}
        self._pilot_cache = {}
        self.cfr_for(self.indices[0])

    def status(self) -> dict:
        with self.lock:
            index = self.indices[self.replay_position]
            age = time.monotonic() - self.last_update
        return {
            "mode": self.mode,
            "label": ("實測資料重播：CFR-only（payload CRC 不設感測門檻）"
                      if self.is_hardware else "合成資料重播：CFR-only（payload CRC 不設感測門檻）"),
            "video_source": "此模式未載入可驗證的影像 payload",
            "sensing_source": "封存 RX7.2x grid 均衡前 DMRS；獨立於 TB CRC",
            "batch_id": self.batch_id, "same_batch_verified": False,
            "source_manifest_sha256": self.manifest_sha256,
            "pilot_binding_sha256": self.binding_sha256,
            "rx_complete_frames": None, "actual_fps": None, "last_frame_age_s": None,
            "current_wire_index": index, "pilot_count": self.pilot_count,
            "first_wire_index": self.indices[0], "last_wire_index": self.indices[-1],
            "expected_grid_count": self.expected_grid_count,
            "missing_grid_indices": self.missing,
            "unexported_grid_indices": self.unexported,
            "sensing_gap_count": len(self.missing) + len(self.unexported),
            "sensing_replay_update_age_s": round(age, 3),
            "replay_step_s": self.interval_s, "replay_step_is_rf_time": False,
            "rf_pilot_interval_s": None, "cross_acquisition_phase_comparable": False,
            "real_doppler_hz_available": False, "live_ota_available": False,
        }


class OfflineJpegReplay(ConductedReplay):
    """One received JPEG and CFR from the same saved synthetic RX7.2x grid."""

    mode = "OFFLINE_JPEG_REPLAY"

    def __init__(self, *, root: Path = OFFLINE_JPEG, pilots: Path = OFFLINE_PILOTS):
        self.root = root.resolve()
        self.archive = self.root / "synthetic_rx"
        self.pilots = pilots.resolve()
        self.lock = threading.RLock()
        self.started = time.monotonic()
        self.last_update = self.started
        self.replay_position = 0
        self.reader = CanonicalReaders()
        receipt = read_json(self.root / "RECEIPT.json")
        correction = read_json(self.root / "RECEIPT_CORRECTION.json")
        if (receipt.get("contract") != "HELIX_ISAC_JPEG_HOST_SMOKE_V1" or
                receipt.get("status") != "HOST_SYNTHETIC_JPEG_FRAME_PASS" or
                receipt.get("hardware_accessed") is not False or
                receipt.get("actual_rf_tx") != 0):
            raise ValueError("offline JPEG receipt lacks Host synthetic PASS")
        if (correction.get("contract") != "HELIX_ISAC_JPEG_RECEIPT_CORRECTION_V1" or
                correction.get("status") != "HOST_SUMMARY_RECHECK_PASS"):
            raise ValueError("offline JPEG CRC attribution correction is missing")
        checked_descriptor(correction["original_receipt"], root=self.root,
                           expected_path=self.root / "RECEIPT.json")
        frame = receipt["frame"]
        if receipt["loss_injection"]["next_frame_delivered"] is not True:
            raise ValueError("offline JPEG loss recovery receipt is not PASS")
        self.jpeg = checked_file(Path(frame["received_jpeg"]["path"]),
                                 frame["received_jpeg"]["sha256"], root=self.root)
        manifest_path = checked_file(Path(receipt["evidence"]["manifest"]["path"]),
                                     receipt["evidence"]["manifest"]["sha256"], root=self.archive)
        summary_path = checked_file(Path(receipt["evidence"]["summary"]["path"]),
                                    receipt["evidence"]["summary"]["sha256"], root=self.archive)
        checked_descriptor(correction["frame_101_summary"], root=self.archive,
                           expected_path=summary_path)
        checked_descriptor(correction["frame_101_decoded_tb"], root=self.archive,
                           expected_path=Path(frame["decoded_tb"]["path"]))
        manifest = read_json(manifest_path)
        summary = read_json(summary_path)
        binding = read_json(self.pilots / "BINDING.json")
        export = read_json(checked_file(self.pilots / "DMRS_EXPORT.json",
                                        binding["product_summary_sha256"], root=self.pilots))
        manifest_sha = sha256(manifest_path)
        if (binding["archive"] != str(self.archive) or binding["source_manifest_sha256"] != manifest_sha or
                summary["run_manifest_sha256"] != manifest_sha or summary["decode_status"] != "PASS"):
            raise ValueError("offline JPEG pilot/decoder source binding mismatch")
        if export["time_source"] != "NONE_IN_GRID" or export["cross_acquisition_phase_comparable"] is not False:
            raise ValueError("offline pilot phase/time state differs from viewer contract")
        if len(export["rows"]) != 1 or len(manifest["inputs"]) != 1 or len(summary["packets"]) != 1:
            raise ValueError("offline JPEG requires the single-grid Host smoke receipt")
        row = export["rows"][0]
        source = manifest["inputs"][0]
        packet = summary["packets"][0]
        if (row["wire_index"] != source["index"] or row["acquisition_id"] != source["attempt_id"] or
                row["raw_sha256"] != source["raw"]["sha256"] or packet["raw_sha256"] != row["raw_sha256"] or
                packet["crc_pass"] is not True or packet["nr_tb_crc_pass"] is not True or
                packet["nr_tb_crc_remainder"] != 0 or packet["code_block_crc_errors"] != [0, 0, 0] or
                correction["frame_101_crc"] != {key: packet[key] for key in
                                                   ("code_block_crc_errors", "nr_tb_crc_remainder",
                                                    "nr_tb_crc_pass", "crc_pass")} or
                correction["frame_id"] != frame["frame_id"] or
                packet["decoded_tb"]["sha256"] != correction["frame_101_decoded_tb"]["sha256"]):
            raise ValueError("offline JPEG decoded TB and DMRS grid identity mismatch")
        decoded_tb_path = checked_descriptor(frame["decoded_tb"], root=self.archive,
                                             expected_path=Path(correction["frame_101_decoded_tb"]["path"]))
        inner_payload = validated_fragment_payload(decoded_tb_path.read_bytes())
        recovered_frame = FrameAssembler().ingest(inner_payload, 1)
        if (recovered_frame is None or recovered_frame.frame_id != frame["frame_id"] or
                recovered_frame.capture_time_ns != frame["capture_time_ns"] or
                recovered_frame.jpeg != self.jpeg.read_bytes()):
            raise ValueError("Host decoded TB does not reconstruct the displayed received JPEG")
        self.batch_id = row["acquisition_id"]
        self.cfr_source = "SYNTHETIC_RX72X_GRID_HOST_EXTRACTED"
        self.movie_sha256 = frame["received_jpeg"]["sha256"]
        self.manifest_sha256 = manifest_sha
        self.binding_sha256 = sha256(self.pilots / "BINDING.json")
        self.rows = {int(row["wire_index"]): row}
        self.indices = [int(row["wire_index"])]
        self.pilot_count = 1
        self.missing = []
        self.command_times = {}
        self._pilot_cache = {}
        self.frame_id = frame["frame_id"]
        self.capture_time_ns = frame["capture_time_ns"]
        self.loss = receipt["loss_injection"]
        self.cfr_for(self.indices[0])

    def run(self, stop: threading.Event) -> None:
        stop.wait()

    def status(self) -> dict:
        return {
            "mode": self.mode, "label": "離線合成 PHY 重播：Host 解碼 JPEG + 同 grid CFR",
            "video_source": "合成 TX7.2x → 合成 RX7.2x grid → MATLAB Host CB/TB CRC PASS → JPEG",
            "sensing_source": "同一合成 RX7.2x grid 的複數 DMRS CFR",
            "batch_id": self.batch_id, "same_batch_verified": True,
            "source_manifest_sha256": self.manifest_sha256, "pilot_binding_sha256": self.binding_sha256,
            "jpeg_sha256": self.movie_sha256, "frame_id": self.frame_id,
            "capture_time_ns": self.capture_time_ns,
            "rx_complete_tb_count": 1, "rx_complete_frames": 1,
            "actual_fps": None, "last_frame_age_s": None,
            "media_frame_metrics_source": "saved Host decoded single JPEG; no frame rate",
            "current_wire_index": self.indices[0], "pilot_count": 1,
            "expected_grid_count": 1, "missing_grid_indices": [], "sensing_gap_count": 0,
            "loss_fixture_gap_count": 1,
            "loss_fixture_skip_frame_id": self.loss["frame_id"],
            "loss_fixture_next_frame_delivered": self.loss["next_frame_delivered"],
            "rf_pilot_interval_s": None, "cross_acquisition_phase_comparable": False,
            "real_doppler_hz_available": False, "live_ota_available": False,
        }


def fft_peak_hz(samples: np.ndarray, sample_rate_hz: float) -> tuple[np.ndarray, np.ndarray, float]:
    """Complex FFT; signed bins make a synthetic +10 Hz tone peak at +10 Hz."""
    if samples.ndim != 1 or len(samples) < 2 or sample_rate_hz <= 0:
        raise ValueError("need a one-dimensional time series and positive sample rate")
    frequencies = np.fft.fftshift(np.fft.fftfreq(len(samples), d=1 / sample_rate_hz))
    spectrum = np.abs(np.fft.fftshift(np.fft.fft(samples))) / len(samples)
    return frequencies, spectrum, float(frequencies[int(np.argmax(spectrum))])


class SyntheticDemo:
    """Concurrent Host-only feeder. All JPEG TBs are synthetic and P0 checked."""

    mode = "SYNTHETIC_TEST"
    sample_rate_hz = 100.0
    known_doppler_hz = 10.0
    frame_interval_s = 0.25
    fft_length = 100

    def __init__(self):
        self.lock = threading.RLock()
        self.assembler = FrameAssembler(timeout_ns=1_000_000_000)
        self.started = time.monotonic()
        self.last_frame_at: float | None = None
        self.frame_times: deque[float] = deque(maxlen=200)
        self.frame_id = 0
        self.latest_jpeg: bytes | None = None
        self.drop_frame_id = 3
        self.deliberate_fragment_skipped = False
        self.sensing_samples: deque[complex] = deque(maxlen=self.fft_length)
        self.sensing_columns: deque[dict] = deque(maxlen=120)
        self.sample_index = 0
        self.sensing_last_at: float | None = None
        self.peak_hz: float | None = None

    def _make_jpeg(self, frame_id: int) -> bytes:
        from PIL import Image, ImageDraw
        # Deterministic pixel texture keeps the JPEG above one P0 payload.
        width, height = 320, 180
        rng = np.random.default_rng(frame_id)
        pixels = rng.integers(30, 115, size=(height, width, 3), dtype=np.uint8)
        pixels[:, :, 2] = np.clip(pixels[:, :, 2] + 70, 0, 255)
        picture = Image.fromarray(pixels, mode="RGB")
        draw = ImageDraw.Draw(picture)
        centre = (width // 2, height // 2)
        angle = frame_id * 0.62
        for blade in range(3):
            direction = angle + 2 * math.pi * blade / 3
            tip = (centre[0] + 65 * math.cos(direction), centre[1] + 65 * math.sin(direction))
            draw.line((centre, tip), fill=(238, 234, 186), width=12)
        draw.ellipse((centre[0]-10, centre[1]-10, centre[0]+10, centre[1]+10), fill=(250, 194, 90))
        draw.rectangle((5, 5, 150, 31), fill=(13, 26, 43))
        draw.text((10, 10), f"SYNTHETIC  frame {frame_id}", fill=(255, 255, 255))
        stream = BytesIO()
        picture.save(stream, format="JPEG", quality=75)
        return stream.getvalue()

    def step_frame(self, *, now_ns: int | None = None) -> dict:
        now_ns = time.monotonic_ns() if now_ns is None else now_ns
        with self.lock:
            frame_id = self.frame_id
            self.frame_id += 1
        jpeg = self._make_jpeg(frame_id)
        capture_time_ns = time.time_ns()
        fragments = fragment_frame(frame_id, capture_time_ns, jpeg)
        encoded_tbs = pack_frame_tbs(frame_id, capture_time_ns, jpeg)
        if len(fragments) != len(encoded_tbs):
            raise AssertionError("P0 TB count differs from JPEG fragment count")
        expected_file_id = hashlib.sha256(b"".join(fragments)).digest()[:16]
        if frame_id == self.drop_frame_id and len(fragments) < 2:
            raise AssertionError("test JPEG unexpectedly fits in one P0 TB")
        completed = None
        for index, encoded_tb in enumerate(encoded_tbs):
            if frame_id == self.drop_frame_id and index == 1:
                self.deliberate_fragment_skipped = True
                continue
            payload = validated_fragment_payload(encoded_tb, expected_file_id=expected_file_id)
            with self.lock:
                got = self.assembler.ingest(payload, now_ns)
                if got is not None:
                    completed = got
        with self.lock:
            self.assembler.expire(now_ns)
            if completed is not None:
                self.latest_jpeg = completed.jpeg
                self.last_frame_at = time.monotonic()
                self.frame_times.append(self.last_frame_at)
            stats = self.assembler.stats()
        return {"frame_id": frame_id, "fragment_count": len(fragments),
                "completed": completed is not None, "stats": stats}

    def step_sensor(self) -> None:
        n = self.sample_index
        self.sample_index += 1
        t = n / self.sample_rate_hz
        sample = complex(math.cos(2 * math.pi * self.known_doppler_hz * t),
                         math.sin(2 * math.pi * self.known_doppler_hz * t))
        with self.lock:
            self.sensing_samples.append(sample)
            if len(self.sensing_samples) == self.fft_length and n % 10 == 0:
                frequencies, spectrum, peak = fft_peak_hz(
                    np.asarray(self.sensing_samples), self.sample_rate_hz)
                use = (frequencies >= -20) & (frequencies <= 20)
                self.sensing_columns.append({
                    "synthetic_time_s": round(t, 3),
                    "power_db": (20 * np.log10(np.maximum(spectrum[use], 1e-8))).round(2).tolist(),
                })
                self.peak_hz = peak
                self.sensing_last_at = time.monotonic()

    def run(self, stop: threading.Event) -> None:
        next_sensor = time.monotonic()
        next_frame = next_sensor
        while not stop.is_set():
            now = time.monotonic()
            if now >= next_frame:
                self.step_frame()
                next_frame += self.frame_interval_s
            if now >= next_sensor:
                self.step_sensor()
                next_sensor += 1 / self.sample_rate_hz
            stop.wait(max(0.001, min(next_frame, next_sensor) - time.monotonic()))

    def status(self) -> dict:
        now = time.monotonic()
        with self.lock:
            while self.frame_times and now - self.frame_times[0] > 5:
                self.frame_times.popleft()
            fps = ((len(self.frame_times) - 1) / (self.frame_times[-1] - self.frame_times[0])
                   if len(self.frame_times) > 1 and self.frame_times[-1] > self.frame_times[0] else 0.0)
            stats = self.assembler.stats()
            gaps = [gap.__dict__ for gap in self.assembler._gaps[-5:]]
            return {
                "mode": self.mode, "label": "合成測試：Host JPEG/P0 + 已知 10 Hz 複數訊號",
                "video_source": "Host 產生 JPEG → P0 bytes 驗證 → 分片重組；無 RX7.2x 或 MATLAB Host 解碼，無 RF",
                "sensing_source": "100 samples/s 合成複數訊號；無 RF",
                "same_batch_verified": False, "batch_id": "SYNTHETIC_HOST_ONLY",
                "rx_complete_frames": stats["frames_complete"],
                "actual_fps": round(fps, 3),
                "last_frame_age_s": round(now - self.last_frame_at, 3) if self.last_frame_at else None,
                "latest_frame_id": self.assembler.last_completed_frame_id,
                "deliberate_missing_fragment_frame_id": self.drop_frame_id,
                "deliberate_fragment_skipped": self.deliberate_fragment_skipped,
                "frame_gap_count": stats["frames_dropped"], "recent_frame_gaps": gaps,
                "sensing_gap_count": 0,
                "sensing_update_age_s": round(now - self.sensing_last_at, 3) if self.sensing_last_at else None,
                "known_doppler_hz": self.known_doppler_hz,
                "measured_fft_peak_hz": self.peak_hz,
                "sample_rate_hz": self.sample_rate_hz,
                "rf_pilot_interval_s": None,
                "real_doppler_hz_available": False,
                "live_ota_available": False,
            }

    def sensing(self) -> dict:
        with self.lock:
            return {
                "source": "SYNTHETIC_COMPLEX_TONE", "known_doppler_hz": self.known_doppler_hz,
                "sample_rate_hz": self.sample_rate_hz, "fft_length": self.fft_length,
                "frequency_hz": list(range(-20, 21)),
                "columns": list(self.sensing_columns), "peak_hz": self.peak_hz,
                "time_source": "synthetic sample index / 100 samples per second",
                "rf_measurement": False,
            }


def make_handler(demo: ConductedReplay | CfrOnlyReplay | OfflineJpegReplay | SyntheticDemo):
    class Handler(BaseHTTPRequestHandler):
        def _bytes(self, body: bytes, content_type: str, status: int = 200, *,
                   headers: dict[str, str] | None = None):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, payload: dict, status: int = 200):
            self._bytes(json.dumps(payload, ensure_ascii=False).encode(), "application/json; charset=utf-8", status)

        def do_GET(self):  # noqa: N802
            parsed = urlsplit(self.path)
            path = parsed.path
            try:
                if path in ("/", "/index.html"):
                    return self._bytes((STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
                if path == "/app.js":
                    return self._bytes((STATIC / "app.js").read_bytes(), "text/javascript; charset=utf-8")
                if path == "/style.css":
                    return self._bytes((STATIC / "style.css").read_bytes(), "text/css; charset=utf-8")
                if path == "/api/status":
                    return self._json(demo.status())
                if path == "/api/sensing":
                    if isinstance(demo, SyntheticDemo):
                        return self._json(demo.sensing())
                    query = parse_qs(parsed.query)
                    index = int(query.get("index", [demo.status()["current_wire_index"]])[0])
                    return self._json(demo.cfr_for(index))
                if path == "/api/frame.jpg" and isinstance(demo, SyntheticDemo):
                    with demo.lock:
                        jpeg = demo.latest_jpeg
                    return self._bytes(jpeg, "image/jpeg") if jpeg else self._json({"error": "frame not ready"}, 503)
                if path == "/media/received.jpg" and isinstance(demo, OfflineJpegReplay):
                    return self._bytes(demo.jpeg.read_bytes(), "image/jpeg")
                if path == "/media/received.mp4" and type(demo) is ConductedReplay:
                    media = demo.movie
                    size = media.stat().st_size
                    start, end = 0, size - 1
                    request = self.headers.get("Range")
                    if request:
                        if not request.startswith("bytes=") or "," in request:
                            return self._json({"error": "unsupported range"}, 416)
                        bounds = request[6:].split("-", 1)
                        start = int(bounds[0]) if bounds[0] else 0
                        end = min(size - 1, int(bounds[1])) if bounds[1] else size - 1
                        if start < 0 or start > end or start >= size:
                            return self._json({"error": "range outside file"}, 416)
                    with media.open("rb") as source:
                        source.seek(start)
                        body = source.read(end - start + 1)
                    headers = {"Accept-Ranges": "bytes"}
                    if request:
                        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
                    return self._bytes(body, "video/mp4", 206 if request else 200, headers=headers)
                return self._json({"error": "not found"}, 404)
            except (ValueError, KeyError) as exc:
                return self._json({"error": str(exc)}, 400)
            except BrokenPipeError:
                return

        def log_message(self, format: str, *args):  # noqa: A002
            sys.stderr.write("%s %s\n" % (self.address_string(), format % args))

    return Handler


def self_check() -> dict:
    demo = SyntheticDemo()
    steps = [demo.step_frame(now_ns=1_000_000_000 + i * 250_000_000) for i in range(5)]
    for _ in range(110):
        demo.step_sensor()
    result = demo.status()
    if [item["completed"] for item in steps] != [True, True, True, False, True]:
        raise AssertionError("JPEG missing-fragment recovery failed")
    if result["rx_complete_frames"] != 4 or result["latest_frame_id"] != 4 or not result["deliberate_fragment_skipped"]:
        raise AssertionError("synthetic frame counters incorrect")
    if demo.peak_hz != 10.0:
        raise AssertionError(f"known Doppler FFT peak is {demo.peak_hz}")
    return {"status": "PASS", "scope": "HOST_SYNTHETIC_ONLY",
            "frame_complete_pattern": [step["completed"] for step in steps],
            "fragment_count_of_dropped_frame": steps[3]["fragment_count"],
            "complete_frames": result["rx_complete_frames"],
            "dropped_frames": result["frame_gap_count"],
            "latest_frame_id": result["latest_frame_id"],
            "sample_rate_hz": 100, "fft_length": 100,
            "known_doppler_hz": 10, "fft_peak_hz": demo.peak_hz}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("conducted-replay", "cfr-only", "offline-jpeg", "synthetic"), default="conducted-replay")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--pilot-root", type=Path, default=PILOTS)
    parser.add_argument("--received-root", type=Path, default=RECEIVED)
    parser.add_argument("--offline-root", type=Path, default=OFFLINE_JPEG)
    parser.add_argument("--offline-pilot-root", type=Path, default=OFFLINE_PILOTS)
    parser.add_argument("--replay-step-s", type=float, default=1.0)
    parser.add_argument("--self-check", action="store_true", help="check synthetic drop recovery and FFT, then exit")
    args = parser.parse_args()
    if args.self_check:
        print(json.dumps(self_check(), indent=2))
        return
    if args.mode == "conducted-replay":
        demo = ConductedReplay(archive=args.archive, pilots=args.pilot_root,
                               received=args.received_root, interval_s=args.replay_step_s)
    elif args.mode == "cfr-only":
        demo = CfrOnlyReplay(archive=args.archive, pilots=args.pilot_root,
                             interval_s=args.replay_step_s)
    elif args.mode == "offline-jpeg":
        demo = OfflineJpegReplay(root=args.offline_root, pilots=args.offline_pilot_root)
    else:
        demo = SyntheticDemo()
    stop = threading.Event()
    producer = threading.Thread(target=demo.run, args=(stop,), daemon=True, name="isac-demo-feeder")
    producer.start()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(demo))
    print(f"{demo.status()['label']} http://{args.host}:{args.port}/", flush=True)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()
        producer.join(timeout=2)


if __name__ == "__main__":
    main()
