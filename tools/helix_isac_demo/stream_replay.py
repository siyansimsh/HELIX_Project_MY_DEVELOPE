"""Finite raw-grid replay into a persistent MATLAB decoder and JPEG web sink.

Only archived synthetic RX7.2x grids are accepted. A receiver thread stages
one complete 97,440-byte grid at a time while a second thread drives the
already qualified finite MATLAB worker. The saved-grid bytes, not the known
TX JPEG, enter the decoder. The last normal grid is held until the browser
reports the first decoded RX JPEG's ``img.onload``, making the rendered-before-
last-input ordering observable on one Python monotonic clock.

Run from the repository root::

  python3 -m tools.helix_isac_demo.stream_replay \
      --output results/isac_stream_replay_<new-name>

Open http://127.0.0.1:8766/ before the 120-second browser gate expires.
No board, UDP, camera, or RF interface is opened by this module.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading
import time
from urllib.parse import parse_qs, urlsplit

from scripts.helix_host import archive as host_archive
from scripts.helix_host import persistent_decode
from scripts.helix_host.common import MATLAB, REPO, checked, descriptor, load, new_root, put, sha

from .framing import FrameAssembler
from .tb_delivery import deliver_packet


FIXTURE = REPO / "results/isac_jpeg_offline_20261112_003"
ADAPTER = REPO / "research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/matlab_adapter/generated"
STREAM_HTML = Path(__file__).with_name("stream_replay.html")


def json_bytes(value: dict) -> bytes:
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()


def atomic_bytes(path: Path, content: bytes) -> None:
    temporary = path.with_name(path.name + ".pending")
    with temporary.open("xb") as stream:
        stream.write(content)
    temporary.replace(path)


@dataclass(frozen=True)
class Source:
    ordinal: int
    archive: Path
    wire_index: int
    frame_id: int
    attempt_id: str
    original_attempt_id: str
    raw_sha256: str
    raw_path: Path
    fresh_archive: Path
    profile_id: str
    job: dict
    job_bytes: bytes
    job_output: Path

    @property
    def grid_id(self) -> str:
        return f"frame{self.frame_id}:G{self.ordinal}:{self.attempt_id}"


class Replay:
    def __init__(self, output: Path, *, loss_middle: bool, feed_interval_s: float,
                 last_grid_delay_s: float, gate_timeout_s: float,
                 auto_browser_proof: bool = False):
        self.root = new_root(output, "isac_stream_replay")
        self.loss_middle = loss_middle
        self.feed_interval_s = feed_interval_s
        self.last_grid_delay_s = last_grid_delay_s
        self.gate_timeout_s = gate_timeout_s
        self.auto_browser_proof = auto_browser_proof
        self.lock = threading.RLock()
        self.ready = threading.Event()
        self.first_available = threading.Event()
        self.first_get = threading.Event()
        self.first_rendered = threading.Event()
        self.browser_probe_complete = threading.Event()
        self.stop = threading.Event()
        self.complete = threading.Event()
        self.mailbox: queue.Queue[Source | None] = queue.Queue(maxsize=8)
        self.assembler = FrameAssembler(timeout_ns=20_000_000_000)
        self.events: list[dict] = []
        self.packet_rows: list[dict] = []
        self.frame_rows: list[dict] = []
        self.drop_rows: list[dict] = []
        self.latest: dict | None = None
        self.max_queue_depth = 0
        self.process: subprocess.Popen | None = None
        self.error: str | None = None
        self.sources, self.profiles, config = self._prepare()
        put(self.root / "WORKER_CONFIG.json", config)
        self.worker_config_sha256 = sha(self.root / "WORKER_CONFIG.json")
        self.feeder = threading.Thread(target=self._feed, name="isac-grid-receiver", daemon=True)
        self.decoder = threading.Thread(target=self._decode, name="isac-matlab-decoder", daemon=True)

    def event(self, name: str, **fields) -> int:
        now = time.monotonic_ns()
        with self.lock:
            self.events.append(dict(event=name, monotonic_ns=now, unix_time_ns=time.time_ns(), **fields))
        return now

    def _prepare(self) -> tuple[list[Source], list[dict], dict]:
        if not (0 < self.feed_interval_s < 5 and 0 <= self.last_grid_delay_s <= 30 and
                1 <= self.gate_timeout_s <= 600):
            raise ValueError("invalid finite replay pacing or browser gate")
        persistent_decode.validate_adapter(ADAPTER)
        archive_order = [(FIXTURE / "loss_synthetic_rx", i, 100) for i in range(4)]
        archive_order.append((FIXTURE / "synthetic_rx", 0, 101))
        if self.loss_middle:
            archive_order.pop(1)
        archives = {}
        for path, _, _ in archive_order:
            if path in archives:
                continue
            manifest = host_archive.validate_run(path, check_references=False)
            if (manifest["provenance_kind"] != "SYNTHETIC_DIGITAL_PATH_STIMULUS" or
                    manifest["hardware_accessed"] is not False or
                    manifest["actual_tx_reservations"] != 0 or
                    manifest["phy"]["rx_split"] != "SPLIT7_2x" or
                    manifest["phy"]["modulation"] != "QPSK" or
                    manifest["phy"]["n_re"] != 145 or
                    manifest["phy"]["code_rate_x1024"] != 490 or
                    manifest["phy"]["subcarrier_spacing_khz"] != 30 or
                    manifest["phy"]["expected_rx_bytes"] != 97440 or
                    manifest["resolved"]["backend_identities"]["matlab/helix_host_backend.m"] !=
                    sha(REPO / "matlab/helix_host_backend.m")):
                raise ValueError(f"fixture/source identity or PHY mismatch: {path}")
            archives[path] = manifest
        source_rows = []
        profiles = []
        profile_keys = {}
        for ordinal, (archive, index, frame_id) in enumerate(archive_order):
            manifest = archives[archive]
            row = next(item for item in manifest["inputs"] if item["index"] == index)
            raw_path = checked(archive, row["raw"], 97440)
            public_sha = tuple(manifest["public"][name]["sha256"]
                               for name in ("public_phy.mat", "ptrs.mat"))
            profile_key = (*public_sha, json.dumps(manifest["phy"], sort_keys=True))
            if profile_key not in profile_keys:
                profile_id = f"PROFILE_{len(profiles)}"
                profile_keys[profile_key] = profile_id
                profiles.append(dict(id=profile_id, public_dir=str(archive / "public"),
                                     phy=manifest["phy"], public_phy_sha256=public_sha[0],
                                     ptrs_sha256=public_sha[1]))
            profile_id = profile_keys[profile_key]
            output = self.root / "jobs" / f"JOB_{ordinal:03d}" / "analysis" / "split7_2x"
            (output / "receiver").mkdir(parents=True)
            fresh_archive = self.root / "jobs" / f"JOB_{ordinal:03d}" / "source_archive"
            (fresh_archive / "raw").mkdir(parents=True)
            unique_attempt_id = f"ISAC_REPLAY_F{frame_id}_G{ordinal:03d}_C{index}"
            fresh_raw = dict(path=f"raw/Packet_{ordinal}.bin", size_bytes=97440,
                             sha256=row["raw"]["sha256"])
            put(fresh_archive / "manifest.json", dict(
                contract="HELIX_RUN_ARCHIVE_V1", schema_version=6,
                provenance_kind="SYNTHETIC_DIGITAL_PATH_STIMULUS_REPLAY",
                hardware_accessed=False, actual_tx_reservations=0,
                phy=manifest["phy"],
                original_source_manifest=descriptor(archive / "manifest.json"),
                original_source_grid=dict(archive=str(archive), wire_index=index,
                                          attempt_id=row["attempt_id"], raw_sha256=row["raw"]["sha256"]),
                inputs=[dict(index=ordinal, attempt_id=unique_attempt_id,
                             expected_chunk_index=index, raw=fresh_raw)]))
            job = dict(contract="HELIX_HOST_JOB_V1", operation="decode", ordinal=ordinal,
                       job_id=f"JOB_{ordinal:03d}", profile_id=profile_id,
                       public_dir=str(archive / "public"), phy=manifest["phy"],
                       inputs=[dict(index=ordinal, attempt_id=unique_attempt_id,
                                    path=str(output / "receiver" / f"Grid_{ordinal}.bin"),
                                    sha256=row["raw"]["sha256"])], output=str(output))
            source_rows.append(Source(ordinal, archive, index, frame_id, unique_attempt_id,
                                      row["attempt_id"], row["raw"]["sha256"], raw_path,
                                      fresh_archive, profile_id,
                                      job, json_bytes(job), output))
        (self.root / "ipc").mkdir()
        (self.root / "frames").mkdir()
        config = dict(contract="HELIX_PERSISTENT_MATLAB_WORKER_V1", root=str(self.root),
                      production_matlab=str(REPO / "matlab"), candidate_matlab=str(ADAPTER),
                      max_jobs=len(source_rows), job_timeout_seconds=180,
                      ack_timeout_seconds=120, worker_timeout_seconds=600,
                      profiles=profiles,
                      expected_jobs=[dict(ordinal=s.ordinal, job_id=s.job["job_id"],
                                          job_path=str(self.root / "ipc" / f"JOB_{s.ordinal:03d}.json"),
                                          job_sha256=hashlib.sha256(s.job_bytes).hexdigest(),
                                          output=str(s.job_output)) for s in source_rows])
        return source_rows, profiles, config

    def start(self) -> None:
        self.event("replay.start", source_grids=len(self.sources), loss_middle=self.loss_middle)
        self.decoder.start()
        self.feeder.start()

    def _feed_one(self, source: Source) -> None:
        target = source.job_output / "receiver" / f"Grid_{source.ordinal}.bin"
        fresh_raw = source.fresh_archive / "raw" / f"Packet_{source.ordinal}.bin"
        with source.raw_path.open("rb") as origin:
            content = origin.read()
        if len(content) != 97440 or hashlib.sha256(content).hexdigest() != source.raw_sha256:
            raise ValueError(f"raw identity changed before replay input: {source.grid_id}")
        atomic_bytes(fresh_raw, content)
        atomic_bytes(target, content)
        if sha(target) != source.raw_sha256 or sha(fresh_raw) != source.raw_sha256:
            raise ValueError(f"staged grid identity mismatch: {source.grid_id}")
        input_ns = self.event("grid.input.complete", ordinal=source.ordinal,
                              grid_id=source.grid_id, source_raw_sha256=source.raw_sha256,
                              staged_raw_sha256=sha(target), bytes=len(content))
        with self.lock:
            self.packet_rows.append(dict(ordinal=source.ordinal, grid_id=source.grid_id,
                                         frame_id=source.frame_id, archive=str(source.fresh_archive),
                                         source_archive=str(source.archive),
                                         source_manifest_sha256=sha(source.archive / "manifest.json"),
                                         original_wire_index=source.wire_index,
                                         original_attempt_id=source.original_attempt_id,
                                         packet_index=source.ordinal,
                                         acquisition_id=source.attempt_id,
                                         raw_sha256=source.raw_sha256, grid_input_ns=input_ns))
        try:
            self.mailbox.put_nowait(source)
        except queue.Full:
            self.drop_rows.append(dict(grid_id=source.grid_id, reason="receiver_queue_full",
                                       at_ns=self.event("grid.drop.queue_full", grid_id=source.grid_id)))
            raise RuntimeError("receiver queue full; finite worker cannot silently skip a planned job")
        depth = self.mailbox.qsize()
        with self.lock:
            self.max_queue_depth = max(depth, self.max_queue_depth)
        self.event("grid.queued", ordinal=source.ordinal, queue_depth=depth)

    def _feed(self) -> None:
        try:
            if not self.ready.wait(120):
                raise TimeoutError("MATLAB decoder did not become ready")
            for source in self.sources:
                if self.stop.is_set():
                    return
                if source is self.sources[-1] and not self.loss_middle:
                    self.event("last_grid.gate.wait.begin", grid_id=source.grid_id)
                    if not self.first_rendered.wait(self.gate_timeout_s):
                        raise TimeoutError("first decoded RX JPEG did not report browser img.onload")
                    self.event("last_grid.gate.first_rendered_observed", grid_id=source.grid_id)
                    if self.auto_browser_proof and not self.browser_probe_complete.wait(30):
                        raise TimeoutError("headless Chrome screenshot did not complete before last grid")
                    time.sleep(self.last_grid_delay_s)
                self._feed_one(source)
                if source is not self.sources[-1]:
                    time.sleep(self.feed_interval_s)
            self.mailbox.put(None)
            self.event("feeder.complete", queued=len(self.sources))
        except Exception as exc:
            self._fail("feeder", exc)

    def _wait_path(self, path: Path, *, timeout_s: float) -> dict:
        until = time.monotonic() + timeout_s
        while not self.stop.is_set() and time.monotonic() < until:
            if path.is_file():
                return load(path)
            if self.process is not None and self.process.poll() is not None:
                raise RuntimeError(f"MATLAB exited {self.process.returncode} before {path}")
            time.sleep(0.005)
        raise TimeoutError(f"worker receipt timeout: {path}")

    def _decode(self) -> None:
        try:
            escape = lambda value: str(value).replace("'", "''")
            expression = (f"addpath('{escape(REPO / 'matlab')}'); "
                          f"addpath('{escape(ADAPTER)}','-begin'); "
                          f"helix_persistent_decode_worker('{escape(self.root / 'WORKER_CONFIG.json')}');")
            argv = [MATLAB, "-batch", expression]
            prefs = self.root / "matlab_preferences"
            prefs.mkdir()
            env = dict(os.environ, MATLAB_PREFDIR=str(prefs))
            put(self.root / "COMMAND.json", dict(argv=argv,
                environment_overrides={"MATLAB_PREFDIR": str(prefs)},
                hardware_accessed=False, rf_tx=0,
                known_tx_jpeg_supplied_to_decoder=False))
            stdout = (self.root / "matlab.stdout").open("xb")
            stderr = (self.root / "matlab.stderr").open("xb")
            spawn_ns = self.event("matlab.spawn.before")
            self.process = subprocess.Popen(argv, cwd=self.root, env=env, stdout=stdout, stderr=stderr)
            self.event("matlab.spawn.after", pid=self.process.pid)
            self._wait_path(self.root / "READY_BEFORE_INIT.json", timeout_s=120)
            self.event("matlab.driver_ready.observed")
            ready = self._wait_path(self.root / "READY.json", timeout_s=120)
            ready_ns = self.event("matlab.initialized_ready.observed",
                                  decoder_initializations=ready["decoder_initializations"])
            self.ready.set()
            for source in self.sources:
                item = self.mailbox.get(timeout=240)
                if item is None or item.ordinal != source.ordinal:
                    raise ValueError("receiver queue order disagrees with finite worker schedule")
                queue_depth_after_take = self.mailbox.qsize()
                job_path = self.root / "ipc" / f"JOB_{source.ordinal:03d}.json"
                with self.lock:
                    packet_row = self.packet_rows[source.ordinal]
                take_ns = self.event("grid.decoder_take", ordinal=source.ordinal,
                                     queue_depth_after_take=queue_depth_after_take)
                packet_row["decoder_take_ns"] = take_ns
                atomic_bytes(job_path, source.job_bytes)
                submit_ns = self.event("grid.decode.submit", ordinal=source.ordinal)
                done_path = self.root / "ipc" / f"DONE_{source.ordinal:03d}.json"
                done = self._wait_path(done_path, timeout_s=120)
                observed_ns = self.event("grid.decode.done_observed", ordinal=source.ordinal,
                                         worker_status=done["status"])
                if (done["ordinal"] != source.ordinal or done["job_id"] != source.job["job_id"] or
                        done["status"] != "JOB_DECODE_PASS" or
                        done["no_reference_used_for_decoding"] is not True):
                    raise ValueError(f"MATLAB decoder failed or changed job identity: {done}")
                backend = load(source.job_output / "backend_summary.json")
                if len(backend["packets"]) != 1:
                    raise ValueError("worker did not return exactly one packet")
                packet = backend["packets"][0]
                source_manifest_sha = sha(source.fresh_archive / "manifest.json")
                put(source.job_output / "summary.json", dict(
                    contract="HELIX_ANALYSIS_V1", run_manifest_sha256=source_manifest_sha,
                    packets=[packet], source="PERSISTENT_GRID_WORKER_PER_PACKET",
                    source_grid_id=source.grid_id, actual_rf_tx=0))
                delivered = deliver_packet(source.fresh_archive, source.job_output, source.ordinal)
                if (delivered.raw_sha256 != source.raw_sha256 or
                        delivered.acquisition_id != source.attempt_id):
                    raise ValueError("validated packet did not bind to staged grid")
                delivery_ns = self.event("grid.validated_payload.delivered", ordinal=source.ordinal,
                                         payload_bytes=len(delivered.payload),
                                         decoded_tb_sha256=delivered.decoded_tb_sha256)
                packet_row.update(decode_submit_ns=submit_ns, decoder_done_observed_ns=observed_ns,
                                  validated_payload_ns=delivery_ns,
                                  decoded_tb_sha256=delivered.decoded_tb_sha256,
                                  payload_sha256=hashlib.sha256(delivered.payload).hexdigest(),
                                  payload_bytes=len(delivered.payload),
                                  decode_wait_seconds=(observed_ns - submit_ns) / 1e9,
                                  queue_wait_seconds=(take_ns - packet_row["grid_input_ns"]) / 1e9)
                frame = self.assembler.ingest(delivered.payload, delivery_ns)
                gaps = self.assembler.drain_gaps()
                if gaps:
                    with self.lock:
                        for gap in gaps:
                            self.drop_rows.append(dict(frame_id=gap.frame_id, reason=gap.reason,
                                                       expected_fragments=gap.expected_fragments,
                                                       received_fragments=gap.received_fragments,
                                                       at_ns=gap.dropped_at_ns))
                if frame is not None:
                    target = self.root / "frames" / f"frame_{frame.frame_id}.jpg"
                    atomic_bytes(target, frame.jpeg)
                    if sha(target) != frame.sha256:
                        raise ValueError("decoded JPEG output digest changed")
                    published_ns = self.event("frame.web_available", frame_id=frame.frame_id,
                                              jpeg_sha256=frame.sha256, bytes=len(frame.jpeg))
                    frame_row = dict(frame_id=frame.frame_id, capture_time_ns=frame.capture_time_ns,
                                     fragment_count=frame.fragment_count, jpeg_bytes=len(frame.jpeg),
                                     jpeg_sha256=frame.sha256, decoded_jpeg=descriptor(target),
                                     required_grid_ids=[r["grid_id"] for r in self.packet_rows
                                                        if r["frame_id"] == frame.frame_id],
                                     decoded_payload_delivered_ns=delivery_ns,
                                     web_available_ns=published_ns)
                    with self.lock:
                        self.latest = dict(frame_id=frame.frame_id, path=target,
                                           sha256=frame.sha256, bytes=len(frame.jpeg),
                                           web_available_ns=published_ns)
                        self.frame_rows.append(frame_row)
                    self.first_available.set()
                ack = dict(ordinal=source.ordinal, job_id=source.job["job_id"],
                           done_sha256=sha(done_path), decision="ACCEPT")
                atomic_bytes(self.root / "ipc" / f"ACK_{source.ordinal:03d}.json", json_bytes(ack))
                self.event("grid.decode.ack", ordinal=source.ordinal)
            exit_data = self._wait_path(self.root / "WORKER_EXIT.json", timeout_s=120)
            self.process.wait(timeout=120)
            self.event("matlab.process.exit", returncode=self.process.returncode)
            if (exit_data["status"] != "COMPLETE" or exit_data["accepted_count"] != len(self.sources)
                    or self.process.returncode != 0):
                raise ValueError("finite worker did not complete all scheduled grid jobs")
            if self.loss_middle:
                if ([f["frame_id"] for f in self.frame_rows] != [101] or
                        not any(d.get("frame_id") == 100 and d["reason"] == "superseded_by_complete_frame"
                                for d in self.drop_rows)):
                    raise ValueError("middle-grid loss did not recover at frame 101")
                if self.auto_browser_proof and not self.browser_probe_complete.wait(30):
                    raise TimeoutError("loss-recovery browser screenshot did not complete")
            elif [f["frame_id"] for f in self.frame_rows] != [100, 101]:
                raise ValueError("normal replay did not complete both decoded JPEG frames")
            self._finish(spawn_ns, ready_ns)
        except Exception as exc:
            self._fail("decoder", exc)
        finally:
            self.ready.set()
            self.complete.set()

    def _finish(self, spawn_ns: int, ready_ns: int) -> None:
        with self.lock:
            first = self.frame_rows[0]
            last = self.packet_rows[-1]
            first_get = first.get("first_http_get_ns")
            first_rendered = first.get("first_browser_rendered_ns")
            proof = None if self.loss_middle else bool(
                first["web_available_ns"] <= first_get <= first_rendered < last["grid_input_ns"]
            )
            if not self.loss_middle and not proof:
                raise ValueError("browser first-frame render was not before final grid input")
            source_images = {
                100: FIXTURE / "loss_fixture/frame_100_synthetic.jpg",
                101: FIXTURE / "inputs/frame_101_synthetic.jpg",
            }
            for frame in self.frame_rows:
                expected = source_images[frame["frame_id"]]
                frame["post_decode_known_tx_jpeg"] = descriptor(expected)
                frame["post_decode_sha_match"] = sha(expected) == frame["jpeg_sha256"]
                if not frame["post_decode_sha_match"]:
                    raise ValueError("decoded JPEG differs from known source after decode")
            events = list(self.events)
            packets = list(self.packet_rows)
            frames = list(self.frame_rows)
            drops = list(self.drop_rows)
        put(self.root / "EVENTS.json", dict(clock="Python time.monotonic_ns for all ordering/duration;"
            " unix_time_ns is a per-event wall-clock label, not an RF clock", events=events))
        put(self.root / "RECEIPT.json", dict(
            contract="HELIX_ISAC_STREAM_REPLAY_V1",
            status="HOST_STREAM_BROWSER_BEFORE_LAST_GRID_PASS" if proof else "HOST_STREAM_MIDDLE_GRID_LOSS_RECOVERY_PASS",
            provenance="SYNTHETIC_DIGITAL_PATH_STIMULUS_REPLAY",
            board_commands=0, rf_tx=0, camera_used=False, browser_get_required=not self.loss_middle,
            source_fixture=str(FIXTURE), worker_adapter=descriptor(ADAPTER / "helix_persistent_decode_worker.m"),
            canonical_decoder=descriptor(REPO / "matlab/helix_host_backend.m"),
            worker_config=descriptor(self.root / "WORKER_CONFIG.json"),
            matlab_processes=1, decoder_initializations=1,
            matlab_spawn_to_initialized_ready_s=(ready_ns-spawn_ns)/1e9,
            queue_capacity=self.mailbox.maxsize, max_queue_depth=self.max_queue_depth,
            queue_drop_count=sum(d.get("reason") == "receiver_queue_full" for d in drops),
            intentional_input_drop=("frame100:C1" if self.loss_middle else None),
            packets=packets, frames=frames, drops=drops,
            first_web_get_before_last_grid_input=proof,
            first_browser_render_before_last_grid_input=proof,
            first_frame_web_get_ns=first_get,
            first_frame_browser_rendered_ns=first_rendered,
            last_grid_input_ns=last["grid_input_ns"],
            first_get_to_last_input_s=((last["grid_input_ns"]-first_get)/1e9
                                       if first_get is not None and proof else None),
            forced_last_grid_delay_s=self.last_grid_delay_s,
            timing_note="Browser gate and optional deliberate delay are proof controls, not throughput measurements",
            browser_proof=(descriptor(self.root / "BROWSER_PROOF.json")
                           if (self.root / "BROWSER_PROOF.json").is_file() else None),
            timing_clock="Python monotonic_ns; receiver, decoder and HTTP server in one process; no RF time inference",
            events=descriptor(self.root / "EVENTS.json")))
        self.event("replay.receipt.saved", status="PASS")

    def _fail(self, part: str, exc: Exception) -> None:
        with self.lock:
            if self.error is not None:
                return
            self.error = f"{part}: {type(exc).__name__}: {exc}"
        self.event("replay.failed", error=self.error)
        self.stop.set()
        self.ready.set()
        if self.process is not None and self.process.poll() is None:
            abort = self.root / "ABORT.json"
            if not abort.exists():
                put(abort, dict(reason=self.error, hardware_accessed=False))
        failure = self.root / "FAILED.json"
        if not failure.exists():
            put(failure, dict(status="FAILED", error=self.error, rf_tx=0,
                              hardware_accessed=False, events=self.events))
        self.complete.set()

    def first_frame_get(self, frame_id: int, digest: str, size: int) -> None:
        with self.lock:
            if not self.frame_rows or self.frame_rows[0]["frame_id"] != frame_id:
                return
            row = self.frame_rows[0]
            if row.get("first_http_get_ns") is None:
                now = self.event("frame.first_http_get_complete", frame_id=frame_id,
                                 jpeg_sha256=digest, bytes=size)
                row["first_http_get_ns"] = now
                self.first_get.set()

    def frame_rendered(self, frame_id: int) -> dict:
        with self.lock:
            if not self.frame_rows or self.frame_rows[0]["frame_id"] != frame_id:
                raise ValueError("render beacon frame ID does not match first decoded JPEG")
            row = self.frame_rows[0]
            if row.get("first_http_get_ns") is None:
                raise ValueError("render beacon arrived before JPEG was served")
            if row.get("first_browser_rendered_ns") is None:
                row["first_browser_rendered_ns"] = self.event(
                    "frame.first_browser_img_onload", frame_id=frame_id,
                    jpeg_sha256=row["jpeg_sha256"])
                self.first_rendered.set()
            return dict(status="RENDER_RECORDED", frame_id=frame_id,
                        rendered_monotonic_ns=row["first_browser_rendered_ns"])

    def status(self) -> dict:
        with self.lock:
            latest = dict(self.latest) if self.latest else None
            packet_rows = len(self.packet_rows)
            packets = list(self.packet_rows)
            completed = len(self.frame_rows)
            drops = list(self.drop_rows)
            error = self.error
        return dict(mode="HOST_RAW_GRID_STREAM_REPLAY", source="Host synthetic RX7.2x raw grid replay",
                    rf_tx=0, hardware_accessed=False, decoder="one persistent MATLAB process",
                    status="FAILED" if error else "COMPLETE" if (self.root / "RECEIPT.json").is_file() else "RUNNING",
                    error=error, input_grid_count=packet_rows, planned_grid_count=len(self.sources),
                    decoded_grid_count=sum("validated_payload_ns" in p for p in packets),
                    rx_complete_frames=completed, latest_frame_id=latest["frame_id"] if latest else None,
                    latest_frame_sha256=latest["sha256"] if latest else None,
                    latest_frame_age_s=((time.monotonic_ns()-latest["web_available_ns"])/1e9 if latest else None),
                    queue_depth=self.mailbox.qsize(), max_queue_depth=self.max_queue_depth,
                    queue_drop_count=sum(d.get("reason") == "receiver_queue_full" for d in drops),
                    frame_gaps=drops, last_grid_held_for_first_browser_get=(not self.loss_middle and not self.first_get.is_set()),
                    first_browser_get_observed=self.first_get.is_set(),
                    first_browser_img_onload_observed=self.first_rendered.is_set(),
                    received_bytes_from_current_decoder=True, source_fixture=str(FIXTURE))


def browser_probe(replay: Replay, url: str) -> None:
    """Use a real headless browser; only a completed image GET releases G_last."""
    try:
        if not replay.first_available.wait(120):
            raise TimeoutError("no decoded JPEG became available for browser probe")
        if replay.stop.is_set():
            return
        screenshot = replay.root / "BROWSER_FIRST_FRAME.png"
        with tempfile.TemporaryDirectory(prefix="helix_isac_chrome_") as profile:
            command = ["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu",
                       "--disable-dev-shm-usage", f"--user-data-dir={profile}",
                       "--window-size=1300,900", f"--screenshot={screenshot}",
                       "--virtual-time-budget=3000", url]
            replay.event("browser_probe.spawn", command="headless Chrome localhost screenshot")
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        if result.returncode != 0 or not screenshot.is_file() or screenshot.stat().st_size == 0:
            raise RuntimeError(f"Chrome screenshot failed: rc={result.returncode}, stderr={result.stderr[-500:]}")
        if not replay.first_get.is_set() or not replay.first_rendered.is_set():
            raise RuntimeError("Chrome saved screenshot without decoded JPEG GET and img.onload beacon")
        screenshot_ns = replay.event("browser_probe.screenshot_saved", screenshot_sha256=sha(screenshot))
        put(replay.root / "BROWSER_PROOF.json", dict(
            contract="HELIX_ISAC_HEADLESS_BROWSER_PROOF_V1", status="CHROME_FIRST_RX_JPEG_RENDERED",
            browser="Google Chrome headless", url=url, screenshot=descriptor(screenshot),
            screenshot_saved_monotonic_ns=screenshot_ns,
            first_frame_http_get_monotonic_ns=replay.frame_rows[0]["first_http_get_ns"],
            first_frame_img_onload_monotonic_ns=replay.frame_rows[0]["first_browser_rendered_ns"],
            grid_input_count_at_browser_probe=len(replay.packet_rows),
            planned_grid_count=len(replay.sources),
            rendered_frame_id=replay.frame_rows[0]["frame_id"],
            rendered_jpeg_sha256=replay.frame_rows[0]["jpeg_sha256"],
            proof_scope="local browser rendering of decoded Host synthetic RX grid JPEG; not RF"))
        replay.browser_probe_complete.set()
    except Exception as exc:
        replay._fail("browser_probe", exc)


def handler(replay: Replay):
    class Handler(BaseHTTPRequestHandler):
        def send(self, body: bytes, content_type: str, status: int = 200):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802
            parsed = urlsplit(self.path)
            path = parsed.path
            try:
                if path == "/":
                    return self.send(STREAM_HTML.read_bytes(), "text/html; charset=utf-8")
                if path == "/api/status":
                    return self.send(json_bytes(replay.status()), "application/json; charset=utf-8")
                if path == "/api/frame.jpg":
                    with replay.lock:
                        latest = dict(replay.latest) if replay.latest else None
                    if latest is None:
                        return self.send(json_bytes({"error": "no complete decoded frame yet"}),
                                         "application/json", 503)
                    body = latest["path"].read_bytes()
                    if hashlib.sha256(body).hexdigest() != latest["sha256"]:
                        raise ValueError("web JPEG no longer matches decoder output")
                    self.send(body, "image/jpeg")
                    replay.first_frame_get(latest["frame_id"], latest["sha256"], len(body))
                    return
                if path == "/api/frame-rendered":
                    query = parse_qs(parsed.query)
                    frame_id = int(query["frame_id"][0])
                    return self.send(json_bytes(replay.frame_rendered(frame_id)),
                                     "application/json; charset=utf-8")
                if path == "/api/receipt":
                    receipt = replay.root / "RECEIPT.json"
                    if not receipt.is_file():
                        return self.send(json_bytes({"status": "PENDING"}), "application/json", 503)
                    return self.send(receipt.read_bytes(), "application/json; charset=utf-8")
                return self.send(json_bytes({"error": "not found"}), "application/json", 404)
            except BrokenPipeError:
                return
            except Exception as exc:
                return self.send(json_bytes({"error": str(exc)}), "application/json", 500)

        def log_message(self, fmt: str, *args) -> None:
            return

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new exclusive result root")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--loss-middle", action="store_true", help="omit frame100 middle raw grid C1")
    parser.add_argument("--feed-interval-s", type=float, default=0.1)
    parser.add_argument("--last-grid-delay-s", type=float, default=5.0)
    parser.add_argument("--gate-timeout-s", type=float, default=120.0)
    parser.add_argument("--auto-browser-proof", action="store_true",
                        help="launch local headless Chrome, save screenshot before final grid")
    parser.add_argument("--exit-after-proof", action="store_true",
                        help="stop the localhost server after a PASS or FAIL receipt")
    args = parser.parse_args()
    replay = Replay(args.output, loss_middle=args.loss_middle,
                    feed_interval_s=args.feed_interval_s,
                    last_grid_delay_s=args.last_grid_delay_s,
                    gate_timeout_s=args.gate_timeout_s,
                    auto_browser_proof=args.auto_browser_proof)
    server = ThreadingHTTPServer((args.host, args.port), handler(replay))
    replay.start()
    probe = None
    if args.auto_browser_proof:
        probe = threading.Thread(target=browser_probe,
            args=(replay, f"http://{args.host}:{args.port}/"),
            name="isac-browser-proof", daemon=True)
        probe.start()
    watcher = None
    if args.exit_after_proof or args.auto_browser_proof:
        def shutdown_after_complete():
            replay.complete.wait()
            server.shutdown()
        watcher = threading.Thread(target=shutdown_after_complete,
                                   name="isac-proof-shutdown", daemon=True)
        watcher.start()
    print(f"http://{args.host}:{args.port}/ | output={replay.root} | mode={'loss' if args.loss_middle else 'normal'}", flush=True)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        replay.stop.set()
        server.server_close()
        replay.feeder.join(timeout=3)
        replay.decoder.join(timeout=3)
        if probe is not None:
            probe.join(timeout=3)
        if watcher is not None:
            watcher.join(timeout=3)
        if replay.process is not None and replay.process.poll() is None:
            replay.process.terminate()
            try:
                replay.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                replay.process.kill()
        print(str(replay.root / ("FAILED.json" if replay.error else "RECEIPT.json")), flush=True)
    if replay.error:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
