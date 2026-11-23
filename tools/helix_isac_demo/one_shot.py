"""One acquisition-ready grid to persistent MATLAB, JPEG and DMRS web panels.

The service must be READY before a publisher may submit SOURCE_READY.json.
Only a complete, identity-checked 97,440-byte saved grid is copied into the
worker's receiver directory. The known TX JPEG is read after Host decoding.
"""
from __future__ import annotations

import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import threading
import time
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen

import numpy as np

from scripts.helix_host import archive as host_archive
from scripts.helix_host.common import MATLAB, REPO, descriptor, load, new_root, sha
from tools.helix_live_monitor.python.helix_monitor.canonical import CanonicalReaders

from .framing import FrameAssembler
from .tb_delivery import deliver_packet

FIXTURE = REPO / "results/isac_jpeg_offline_20261112_003"
PLAN = FIXTURE / "plan"
WORKER = REPO / "matlab/helix_isac_stream_worker.m"
HTML = Path(__file__).with_name("one_shot.html")
GRID_BYTES = 97_440
RUN_ID = re.compile(r"[A-Za-z0-9_-]{6,64}\Z")


def put(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def atomic_bytes(path: Path, content: bytes) -> None:
    temporary = path.with_name(path.name + f".pending.{os.getpid()}.{threading.get_ident()}")
    try:
        with temporary.open("xb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)  # atomic publication and no replacement of a prior session artifact
    finally:
        temporary.unlink(missing_ok=True)


def atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_bytes(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode())


def checked_desc(item: dict, *, root: Path | None = None, length: int | None = None) -> Path:
    candidate = Path(item["path"])
    if candidate.is_symlink():
        raise ValueError("source descriptor names a symlink")
    path = candidate.resolve(strict=True)
    if root is not None and not path.is_relative_to(root.resolve()):
        raise ValueError("source descriptor escapes the declared root")
    if (path.stat().st_size != item["size_bytes"] or sha(path) != item["sha256"]
            or (length is not None and path.stat().st_size != length)):
        raise ValueError("source descriptor size/SHA changed")
    return path


def check_fixture() -> tuple[dict, dict]:
    manifest = host_archive.validate_run(FIXTURE / "synthetic_rx", check_references=False)
    plan = load(PLAN / "plan.json")
    app = plan["application"]
    phy = manifest["phy"]
    if (plan["scope"] != "OFFLINE_ONLY_NOT_RF_VALIDATED" or
            plan["execution_authorized"] is not False or app["total_chunks"] != 1 or
            manifest["provenance_kind"] != "SYNTHETIC_DIGITAL_PATH_STIMULUS" or
            phy["expected_rx_bytes"] != GRID_BYTES or phy["n_re"] != 145 or
            phy["code_rate_x1024"] != 490 or phy["modulation"] != "QPSK" or
            phy["subcarrier_spacing_khz"] != 30 or phy["bandwidth_mode"] != "BW_MODE_LOW" or
            phy["tx_split"] != "SPLIT7_2x" or phy["rx_split"] != "SPLIT7_2x"):
        raise ValueError("frame101 offline fixture/profile changed")
    return manifest, plan


def check_service_code(config: dict) -> None:
    if (checked_desc(config["web_host"], root=REPO / "tools/helix_isac_demo") !=
            Path(__file__).resolve()):
        raise ValueError("one-shot service source changed after session creation")
    if checked_desc(config["web_page"], root=REPO / "tools/helix_isac_demo") != HTML.resolve():
        raise ValueError("one-shot web page changed after session creation")
    if checked_desc(config["worker"], root=REPO / "matlab") != WORKER.resolve():
        raise ValueError("one-shot MATLAB worker changed after session creation")
    checked_desc(config["worker_config"], root=Path(config["root"]))


def source_ready_offline(root: Path) -> Path:
    manifest, plan = check_fixture()
    config = load(root / "SESSION.json")
    check_service_code(config)
    if config["mode"] != "OFFLINE_FIXTURE":
        raise ValueError("session was not created for offline fixture")
    wait_live_ready(root, config)
    source_root = FIXTURE / "synthetic_rx"
    row = manifest["inputs"][0]
    raw = source_root / row["raw"]["path"]
    checked_desc(descriptor(raw), root=source_root, length=GRID_BYTES)
    if sha(raw) != row["raw"]["sha256"]:
        raise ValueError("fixture manifest/raw mismatch")
    item = dict(contract="HELIX_ISAC_SOURCE_READY_V1", source_kind="OFFLINE_SYNTHETIC_RX72X",
                session_id=config["session_id"], acquisition_id=config["acquisition_id"],
                source_acquisition_id=row["attempt_id"], source_root=str(source_root),
                source_manifest=descriptor(source_root / "manifest.json"), raw=descriptor(raw),
                source_plan=descriptor(PLAN / "plan.json"), hardware_accessed=False, rf_tx=0)
    atomic_json(root / "inbox/SOURCE_READY.json", item)
    return root / "inbox/SOURCE_READY.json"


def source_ready_conducted(root: Path, run_root: Path, parent_result: Path) -> Path:
    """Publish only a completed, explicitly named child run from this session."""
    config = load(root / "SESSION.json")
    check_service_code(config)
    if config["mode"] != "P3_CONDUCTED":
        raise ValueError("session is not conducted")
    wait_live_ready(root, config)
    run_root = run_root.resolve(strict=True)
    parent_result = parent_result.resolve(strict=True)
    row = dict(contract="HELIX_ISAC_SOURCE_READY_V1", source_kind="P3_CONDUCTED_RX72X",
               session_id=config["session_id"], acquisition_id=config["acquisition_id"],
               source_root=str(run_root), parent_result=descriptor(parent_result),
               run_result=descriptor(run_root / "RUN_RESULT.json"),
               usage_receipt=descriptor(run_root / "USAGE_RECEIPT.json"),
               e1_summary=descriptor(run_root / "E1_STATUS_SUMMARY.json"),
               run_binding=descriptor(run_root / "RUN_BINDING.json"),
               raw=descriptor(run_root / "engine/raw/Packet_0.bin"),
               hardware_accessed=True, rf_tx=2)
    row["p3_host_timing"] = load(parent_result)["host_timing"]
    validate_p3_source(row, config["acquisition_id"])
    marker = root / "inbox/SOURCE_READY.json"
    atomic_json(marker, row)
    return marker


def run_conducted(root: Path, run_root: Path, parent_result: Path,
                  command: list[str]) -> Path:
    """One authorized P3 invocation, then exact-source publication; no retry."""
    from .p3_capture_timing import observe

    root = root.resolve(strict=True)
    config = load(root / "SESSION.json")
    check_service_code(config)
    if config["mode"] != "P3_CONDUCTED":
        raise ValueError("session is not conducted")
    wait_live_ready(root, config)
    if run_root.exists() or parent_result.exists() or (root / "inbox/SOURCE_READY.json").exists():
        raise FileExistsError("fresh child/parent/source namespace required")
    if not command:
        raise ValueError("supply one separately authorized P3 parent command after --")
    if "execute-live" not in command or "--proposal" not in command or "--authorization" not in command:
        raise ValueError("expected the reviewed single-chunk P3 parent execute-live command")
    proposal_path = Path(command[command.index("--proposal") + 1]).resolve(strict=True)
    proposal = load(proposal_path)
    authorization = load(Path(command[command.index("--authorization") + 1]).resolve(strict=True))
    if (proposal.get("batch_id") != config["session_id"] or proposal.get("order") != [0] or
            len(proposal.get("chunks", [])) != 1 or
            Path(proposal["chunks"][0]["capture_root"]).resolve() != run_root.resolve() or
            Path(proposal["output_root"]).resolve() != parent_result.resolve().parent or
            parent_result.name != "CHUNK_0_RESULT.json" or
            authorization.get("live_execution_authorized") is not True or
            authorization.get("batch_id") != config["session_id"]):
        raise ValueError("P3 proposal is not bound to this web session and child run")
    timing = root / "P3_HOST_TIMING.json"
    rc = observe(run_root, timing, command, 10)
    if rc != 0:
        raise RuntimeError(f"P3 parent exited {rc}; raw remains unavailable to decoder, no retry")
    return source_ready_conducted(root, run_root, parent_result)


def wait_live_ready(root: Path, config: dict, *, timeout_s: float = 60) -> None:
    check_service_code(config)
    deadline = time.monotonic() + timeout_s
    url = f"http://127.0.0.1:{config['port']}/api/ready"
    while time.monotonic() < deadline:
        try:
            with urlopen(url, timeout=1) as response:
                value = json.load(response)
            if (value.get("session_id") == config["session_id"] and
                    value.get("acquisition_id") == config["acquisition_id"] and
                    value.get("state") == "READY" and
                    value.get("worker_ready") is True and
                    not (root / "inbox/SOURCE_READY.json").exists()):
                return
        except (OSError, TimeoutError, json.JSONDecodeError):
            pass
        time.sleep(0.1)
    raise TimeoutError("matching live service/worker READY not observed")


class Session:
    def __init__(self, root: Path, *, mode: str, session_id: str, port: int):
        if mode not in ("OFFLINE_FIXTURE", "P3_CONDUCTED") or not RUN_ID.fullmatch(session_id):
            raise ValueError("invalid mode/session ID")
        self.root = new_root(root, "helix_isac_one_shot")
        self.mode, self.session_id, self.port = mode, session_id, port
        self.acquisition_id = session_id + "_C0"
        self.lock = threading.RLock()
        self.ready = threading.Event()
        self.complete = threading.Event()
        self.frame_available = threading.Event()
        self.browser_rendered = threading.Event()
        self.events: list[dict] = []
        self.state = "PREHEATING"
        self.error: str | None = None
        self.packet: dict | None = None
        self.frame: dict | None = None
        self.cfr: dict | None = None
        self.process: subprocess.Popen | None = None
        self.output = self.root / "jobs/JOB_000/analysis/split7_2x"
        (self.output / "receiver").mkdir(parents=True)
        (self.root / "ipc").mkdir()
        (self.root / "inbox").mkdir()
        (self.root / "frames").mkdir()
        manifest, _ = check_fixture()
        self.phy = manifest["phy"]
        profile_dir = PLAN / "profile"
        self.profile = dict(id="QPSK_490_RX72X", public_dir=str(profile_dir), phy=self.phy,
                            public_phy_sha256=sha(profile_dir / "public_phy.mat"),
                            ptrs_sha256=sha(profile_dir / "ptrs.mat"))
        self.job_path = self.root / "ipc/JOB_000.json"
        config = dict(contract="HELIX_ISAC_STREAM_WORKER_V1", root=str(self.root),
                      production_matlab=str(REPO / "matlab"), max_jobs=1,
                      job_timeout_seconds=1800, ack_timeout_seconds=120,
                      worker_timeout_seconds=2400, profiles=[self.profile],
                      expected_jobs=[dict(ordinal=0, job_id="JOB_000", acquisition_id=self.acquisition_id,
                                          job_path=str(self.job_path), output=str(self.output))])
        put(self.root / "WORKER_CONFIG.json", config)
        put(self.root / "SESSION.json", dict(contract="HELIX_ISAC_ONE_SHOT_SESSION_V1",
            mode=mode, session_id=session_id, acquisition_id=self.acquisition_id,
            port=port, root=str(self.root), web_host=descriptor(Path(__file__)),
            web_page=descriptor(HTML), worker=descriptor(WORKER),
            worker_config=descriptor(self.root / "WORKER_CONFIG.json"),
            expected_profile="exact4900_BW_LOW_SCS30_nre145_QPSK_490_RX72X"))
        self.thread = threading.Thread(target=self._run, name="helix-isac-one-shot", daemon=True)

    def event(self, name: str, **fields) -> int:
        now = time.monotonic_ns()
        with self.lock:
            self.events.append(dict(name=name, monotonic_ns=now, unix_ns=time.time_ns(), **fields))
        return now

    def _wait(self, path: Path, seconds: float) -> dict:
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if path.is_file():
                return load(path)
            if self.process is not None and self.process.poll() is not None:
                raise RuntimeError(f"MATLAB exited {self.process.returncode} before {path.name}")
            time.sleep(0.01)
        raise TimeoutError(f"waited for {path.name}")

    def _source(self) -> tuple[dict, Path]:
        ready_path = self.root / "inbox/SOURCE_READY.json"
        row = self._wait(ready_path, 1800)
        if (row.get("contract") != "HELIX_ISAC_SOURCE_READY_V1" or
                row.get("session_id") != self.session_id or
                row.get("acquisition_id") != self.acquisition_id):
            raise ValueError("SOURCE_READY session/acquisition identity mismatch")
        if self.mode == "OFFLINE_FIXTURE":
            if (row.get("source_kind") != "OFFLINE_SYNTHETIC_RX72X" or
                    row.get("hardware_accessed") is not False or row.get("rf_tx") != 0 or
                    Path(row["source_root"]).resolve() != (FIXTURE / "synthetic_rx").resolve()):
                raise ValueError("offline source kind/path changed")
            manifest_path = checked_desc(row["source_manifest"], root=FIXTURE / "synthetic_rx")
            manifest = host_archive.validate_run(manifest_path.parent, check_references=False)
            if (len(manifest["inputs"]) != 1 or
                    row["source_acquisition_id"] != manifest["inputs"][0]["attempt_id"] or
                    row["raw"]["sha256"] != manifest["inputs"][0]["raw"]["sha256"]):
                raise ValueError("offline source manifest/raw identity mismatch")
            checked_desc(row["source_plan"], root=PLAN)
            raw = checked_desc(row["raw"], root=manifest_path.parent, length=GRID_BYTES)
        else:
            raw = validate_p3_source(row, self.acquisition_id)
        self.event("acquisition.ready.verified", source_kind=row["source_kind"],
                   acquisition_id=self.acquisition_id, raw_sha256=row["raw"]["sha256"])
        return row, raw

    def _stage(self, row: dict, raw: Path) -> Path:
        target = self.output / "receiver/Grid_0.bin"
        fresh = self.root / "jobs/JOB_000/source_archive"
        (fresh / "raw").mkdir(parents=True)
        content = raw.read_bytes()
        if len(content) != GRID_BYTES or hashlib.sha256(content).hexdigest() != row["raw"]["sha256"]:
            raise ValueError("source raw changed during staging")
        atomic_bytes(fresh / "raw/Packet_0.bin", content)
        atomic_bytes(target, content)
        raw_desc = dict(path="raw/Packet_0.bin", size_bytes=GRID_BYTES,
                        sha256=row["raw"]["sha256"])
        put(fresh / "manifest.json", dict(contract="HELIX_RUN_ARCHIVE_V1", schema_version=6,
            provenance_kind=row["source_kind"], hardware_accessed=self.mode == "P3_CONDUCTED",
            actual_tx_reservations=2 if self.mode == "P3_CONDUCTED" else 0,
            source_ready=descriptor(self.root / "inbox/SOURCE_READY.json"),
            source_raw=descriptor(raw), phy=self.phy,
            inputs=[dict(index=0, expected_chunk_index=0, attempt_id=self.acquisition_id,
                         raw=raw_desc)]))
        self.event("raw.staged.complete", target_sha256=sha(target), acquisition_id=self.acquisition_id)
        job = dict(contract="HELIX_HOST_JOB_V1", operation="decode", ordinal=0,
                   job_id="JOB_000", profile_id=self.profile["id"],
                   public_dir=self.profile["public_dir"], phy=self.phy,
                   inputs=[dict(index=0, attempt_id=self.acquisition_id, path=str(target),
                                sha256=row["raw"]["sha256"])], output=str(self.output))
        atomic_json(self.job_path, job)
        self.event("decoder.job.published", job_sha256=sha(self.job_path))
        return fresh

    def _accept(self, row: dict, fresh: Path) -> None:
        done_path = self.root / "ipc/DONE_000.json"
        done = self._wait(done_path, 120)
        if (done.get("status") not in ("JOB_DECODE_PASS", "JOB_CRC_FAIL") or
                done.get("ordinal") != 0 or done.get("job_id") != "JOB_000"):
            raise ValueError("worker did not return a valid packet terminal state")
        backend = load(self.output / "backend_summary.json")
        packet = backend["packets"][0]
        if (packet.get("attempt_id") != self.acquisition_id or
                packet.get("raw_sha256") != row["raw"]["sha256"]):
            raise ValueError("worker packet identity mismatch")
        self.event("decoder.done", worker_status=done["status"])
        dmrs_path = checked_desc(done["dmrs_export"], root=self.output)
        dmrs = load(dmrs_path)
        if (dmrs["contract"] != "HELIX_ISAC_DMRS_EXPORT_V1" or len(dmrs["rows"]) != 1):
            raise ValueError("DMRS export does not have one pilot row")
        pilot = dmrs["rows"][0]
        if ((pilot["acquisition_id"], pilot["raw_sha256"], pilot["pilot_count"]) !=
                (self.acquisition_id, row["raw"]["sha256"], 580)):
            raise ValueError("DMRS pilot/source identity mismatch")
        product = checked_desc(dict(path=pilot["product"], sha256=pilot["product_sha256"],
                                    size_bytes=Path(pilot["product"]).stat().st_size),
                               root=self.output / "dmrs")
        mat = CanonicalReaders().mat(product)
        cfr = mat["pilotCfr"].ravel()
        sub = mat["pilotSubcarrierZeroBased"].ravel()
        symbols = mat["pilotSymbolZeroBased"].ravel()
        if len(cfr) != 580 or len(sub) != 580 or any(int(x) != 2 for x in symbols):
            raise ValueError("pilot shape or symbol index changed")
        self.cfr = dict(acquisition_id=self.acquisition_id, raw_sha256=row["raw"]["sha256"],
                        source_kind=row["source_kind"], pilot_count=580, symbol_zero_based=2,
                        subcarrier_zero_based=sub.astype(int).tolist(),
                        amplitude_db_relative=(20*np.log10(np.maximum(np.abs(cfr),1e-12))).round(3).tolist(),
                        phase_rad=np.angle(cfr).round(5).tolist(), product=descriptor(product),
                        rf_pilot_time=None, doppler_hz=None)
        self.event("cfr.available", pilot_count=580, product_sha256=pilot["product_sha256"])
        put(self.output / "summary.json", dict(contract="HELIX_ANALYSIS_V1",
            run_manifest_sha256=sha(fresh / "manifest.json"), packets=[packet],
            source="HELIX_ISAC_STREAM_WORKER", source_kind=row["source_kind"],
            hardware_accessed=self.mode == "P3_CONDUCTED"))
        if done["status"] == "JOB_DECODE_PASS":
            delivered = deliver_packet(fresh, self.output, 0)
            if (delivered.acquisition_id, delivered.raw_sha256) != (self.acquisition_id, row["raw"]["sha256"]):
                raise ValueError("deliver_packet source identity mismatch")
            assembled = FrameAssembler(timeout_ns=20_000_000_000).ingest(delivered.payload,time.monotonic_ns())
            if assembled is None or assembled.frame_id != 101:
                raise ValueError("single TB did not form frame 101")
            target = self.root / "frames/frame_101.jpg"
            atomic_bytes(target, assembled.jpeg)
            if sha(target) != assembled.sha256:
                raise ValueError("RX JPEG changed after reconstruction")
            self.frame = dict(frame_id=101, jpeg=descriptor(target), capture_time_ns=assembled.capture_time_ns,
                              decoded_tb_sha256=delivered.decoded_tb_sha256,
                              acquisition_id=self.acquisition_id, raw_sha256=row["raw"]["sha256"])
            self.event("frame.web.available", frame_id=101, jpeg_sha256=assembled.sha256)
            self.frame_available.set()
        else:
            if packet.get("status") != "decoded" or "decoded_tb" in packet:
                raise ValueError("CRC gap still exposes decoded TB")
            self.event("payload.crc_gap", acquisition_id=self.acquisition_id)
        with self.lock:
            self.packet = dict(status=done["status"], acquisition_id=self.acquisition_id,
                               raw_sha256=row["raw"]["sha256"], crc_pass=packet.get("crc_pass"),
                               nr_tb_crc_pass=packet.get("nr_tb_crc_pass"),
                               code_block_crc_errors=packet.get("code_block_crc_errors"),
                               decoded_tb_sha256=(self.frame or {}).get("decoded_tb_sha256"))
        atomic_json(self.root / "ipc/ACK_000.json", dict(ordinal=0, job_id="JOB_000",
            done_sha256=sha(done_path),
            decision="ACCEPT" if done["status"] == "JOB_DECODE_PASS" else "RECORD_CRC_GAP"))

    def _run(self) -> None:
        try:
            prefs = self.root / "matlab_preferences"
            prefs.mkdir()
            job = str(self.root / "WORKER_CONFIG.json").replace("'", "''")
            source = str(REPO / "matlab").replace("'", "''")
            command = [str(MATLAB), "-batch",
                       f"addpath('{source}');helix_isac_stream_worker('{job}');"]
            put(self.root / "MATLAB_COMMAND.json", dict(argv=command, worker=descriptor(WORKER),
                hardware_accessed=False, rf_tx=0))
            env = dict(os.environ, MATLAB_PREFDIR=str(prefs))
            with (self.root / "matlab.stdout").open("x") as stdout, \
                    (self.root / "matlab.stderr").open("x") as stderr:
                self.event("worker.spawn")
                self.process = subprocess.Popen(command, cwd=REPO, env=env,stdout=stdout,stderr=stderr)
                ready = self._wait(self.root / "READY.json", 120)
                if ready["status"] != "READY" or ready["decoder_initializations"] != 1:
                    raise ValueError("MATLAB worker did not initialize decoder once")
                self.event("worker.ready", pid=self.process.pid)
                with self.lock:
                    self.state = "READY"
                self.ready.set()
                row, raw = self._source()
                with self.lock:
                    self.state = "DECODING"
                fresh = self._stage(row, raw)
                self._accept(row, fresh)
                self._wait(self.root / "WORKER_EXIT.json", 120)
                self.process.wait(timeout=120)
                if self.process.returncode != 0 or load(self.root / "WORKER_EXIT.json")["status"] != "COMPLETE":
                    raise ValueError("worker did not finish cleanly")
                self.event("worker.exit", returncode=self.process.returncode)
                with self.lock:
                    self.state = "WAIT_BROWSER" if self.frame else "CRC_GAP"
                if self.frame:
                    if not self.browser_rendered.wait(1800):
                        raise TimeoutError("browser did not render received JPEG")
                self.event("session.complete")
                self._receipt(row)
                with self.lock:
                    self.state = "COMPLETE"
        except Exception as exc:
            self.event("session.failed", reason=f"{type(exc).__name__}: {exc}")
            with self.lock:
                self.error = f"{type(exc).__name__}: {exc}"
                self.state = "FAILED"
            if self.process is not None and self.process.poll() is None:
                if not (self.root / "ABORT.json").exists():
                    atomic_json(self.root / "ABORT.json", dict(reason=self.error))
            atomic_json(self.root / "FAILED.json", dict(status="FAILED", error=self.error,
                session_id=self.session_id, acquisition_id=self.acquisition_id, events=self.events))
        finally:
            self.ready.set()
            self.complete.set()

    def _receipt(self, row: dict) -> None:
        frame = self.frame
        if frame is not None:
            known = FIXTURE / "inputs/frame_101_synthetic.jpg"
            frame["known_tx_jpeg_post_decode"] = descriptor(known)
            frame["post_decode_sha_match"] = sha(known) == frame["jpeg"]["sha256"]
            if not frame["post_decode_sha_match"]:
                raise ValueError("RX JPEG SHA differs from known TX JPEG")
        put(self.root / "EVENTS.json", dict(clock="Python time.monotonic_ns; same Host process", events=self.events))
        put(self.root / "RECEIPT.json", dict(contract="HELIX_ISAC_ONE_SHOT_RESULT_V1",
            status="RX_JPEG_AND_DMRS_BROWSER_PASS" if frame else "CRC_GAP_CFR_ONLY_PASS",
            source_kind=row["source_kind"], mode=self.mode, session_id=self.session_id,
            hardware_accessed=self.mode == "P3_CONDUCTED",
            rf_tx=row["rf_tx"],
            acquisition_id=self.acquisition_id, raw_sha256=row["raw"]["sha256"],
            source_ready=descriptor(self.root / "inbox/SOURCE_READY.json"),
            p3_host_timing=row.get("p3_host_timing"),
            worker=descriptor(WORKER), worker_exit=descriptor(self.root / "WORKER_EXIT.json"),
            packet=self.packet, frame=frame, cfr=self.cfr,
            source_ready_host_ns=next(x["monotonic_ns"] for x in self.events if x["name"]=="acquisition.ready.verified"),
            decoder_done_host_ns=next(x["monotonic_ns"] for x in self.events if x["name"]=="decoder.done"),
            web_image_get_host_ns=next((x["monotonic_ns"] for x in self.events if x["name"]=="frame.http.get"),None),
            browser_img_onload_host_ns=next((x["monotonic_ns"] for x in self.events if x["name"]=="frame.browser.onload"),None),
            events=descriptor(self.root / "EVENTS.json"), doppler_hz=None))

    def status(self) -> dict:
        with self.lock:
            return dict(mode=self.mode, state=self.state, error=self.error,
                session_id=self.session_id, acquisition_id=self.acquisition_id,
                raw_sha256=(self.packet or {}).get("raw_sha256"),
                worker_ready=self.ready.is_set() and self.state not in ("PREHEATING","FAILED"),
                packet=self.packet, frame=self.frame, cfr_available=self.cfr is not None,
                source_label="離線合成 RX7.2x grid" if self.mode=="OFFLINE_FIXTURE" else "本次 conducted 實板 RX7.2x grid")


def validate_p3_source(row: dict, acquisition_id: str) -> Path:
    """Validate a completed child acquisition; never accept a discovered latest file."""
    if (row.get("source_kind") != "P3_CONDUCTED_RX72X" or row.get("rf_tx") != 2 or
            row.get("hardware_accessed") is not True):
        raise ValueError("source marker is not a P3 conducted acquisition")
    root = Path(row["source_root"]).resolve(strict=True)
    if root.name != acquisition_id or row["acquisition_id"] != acquisition_id:
        raise ValueError("capture root does not match expected run ID")
    result_path = checked_desc(row["run_result"], root=root)
    usage_path = checked_desc(row["usage_receipt"], root=root)
    binding_path = checked_desc(row["run_binding"], root=root)
    result, usage = load(result_path), load(usage_path)
    binding = load(binding_path)
    if (binding.get("run_id") != acquisition_id or binding.get("offline") is not False or
            binding.get("output_root") != str(root) or
            Path(binding.get("raw_path", "")).resolve() != root / "engine/raw/Packet_0.bin"):
        raise ValueError("P3 run binding does not identify the current raw")
    plan_path = Path(binding["plan_path"]).resolve(strict=True)
    if sha(plan_path) != binding["plan_sha256"]:
        raise ValueError("P3 plan changed after run binding")
    plan = load(plan_path)
    fixture_plan = load(PLAN / "plan.json")["application"]
    expected_tb = fixture_plan["tbs"][0]["sha256"]
    expected_waveform = fixture_plan["waveforms"][0]["sha256"]
    if (plan.get("chunk_index") != 0 or plan.get("total_chunks") != 1 or
            plan.get("expected_tb",{}).get("sha256") != expected_tb or
            plan.get("measured_waveform",{}).get("sha256") != expected_waveform or
            plan.get("profile",{}).get("rf_mhz") != 4900 or
            plan.get("profile",{}).get("n_re") != 145 or
            plan.get("profile",{}).get("rate_x1024") != 490):
        raise ValueError("P3 source is not the selected single-TB frame 101 plan")
    parent_path = checked_desc(row["parent_result"])
    parent = load(parent_path)
    if (parent.get("status") != "ACQUISITION_RAW_READY" or
            parent.get("source_kind") != "LIVE_CONDUCTED" or
            parent.get("capture_root") != str(root) or
            not isinstance(parent.get("session_id"), str) or
            parent.get("session_id") != binding.get("session_id") or
            parent.get("session_id") != result.get("session_id") or
            parent.get("wire_index") != 0 or parent.get("attempt_id") != acquisition_id or
            parent.get("child_exit") != 0 or
            parent.get("classification") != "RX72_CAPTURE_CONTRACT_PASS" or
            parent.get("result",{}).get("sha256") != row["run_result"]["sha256"] or
            parent.get("raw",{}).get("sha256") != row["raw"]["sha256"] or
            parent.get("usage_receipt",{}).get("sha256") != row["usage_receipt"]["sha256"] or
            parent.get("p3_status_gate",{}).get("ok") is not True or
            parent.get("e1_status_gate",{}).get("ok") is not True or
            parent.get("host_timing") != row.get("p3_host_timing")):
        raise ValueError("P3 parent did not accept this exact child acquisition")
    checked_desc(row["p3_host_timing"])
    if (result.get("run_id") != acquisition_id or result.get("source_attempt_id") != acquisition_id or
            result.get("output_root") != str(root) or result.get("offline") is not False or
            result.get("classification") != "RX72_CAPTURE_CONTRACT_PASS" or
            result.get("eligible_for_live_result") is not True or
            result.get("acquisition_state") != "EXECUTED" or
            usage.get("acquisition_state") != "EXECUTED" or
            usage.get("triggerTX") != 2 or usage.get("triggerRX") != 1 or
            usage.get("tx_reservations") != 2 or
            result.get("control",{}).get("barrier_ok") is not True or
            result.get("control",{}).get("cleanup_ok") is not True or
            result.get("control",{}).get("runner_exit_code") != 0):
        raise ValueError("P3 source control/completion contract failed")
    transport = result.get("transport",{})
    if (transport.get("bytes") != GRID_BYTES or transport.get("complete") is not True or
            transport.get("raw_sha256") != row["raw"]["sha256"] or
            transport.get("pcap_equals_raw") is not True or
            transport.get("pcap_checksums") is not True or
            transport.get("pcap_kernel_drops") != 0):
        raise ValueError("P3 raw/PCAP transport contract failed")
    e1 = load(checked_desc(row["e1_summary"],root=root))
    if (e1.get("run_id") != acquisition_id or e1.get("status") != "COMPLETE" or
            e1.get("stop_latched") is not False or e1.get("post_complete") is not True):
        raise ValueError("E1 status is incomplete or stopped")
    if (root / "P3_STOP.json").exists():
        raise ValueError("P3_STOP present")
    raw = checked_desc(row["raw"],root=root,length=GRID_BYTES)
    if raw != root / "engine/raw/Packet_0.bin":
        raise ValueError("P3 raw location differs from this child acquisition")
    return raw


def handler(session: Session):
    class Handler(BaseHTTPRequestHandler):
        def send(self, body: bytes, kind: str, code: int=200):
            self.send_response(code)
            self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            parsed=urlsplit(self.path)
            try:
                if parsed.path=="/":
                    return self.send(HTML.read_bytes(),"text/html; charset=utf-8")
                if parsed.path in ("/api/status","/api/ready"):
                    return self.send(json.dumps(session.status()).encode(),"application/json")
                if parsed.path=="/api/cfr":
                    return self.send(json.dumps(session.cfr or {"status":"PENDING"}).encode(),"application/json")
                if parsed.path=="/api/frame.jpg":
                    if session.frame is None:
                        return self.send(b'{"status":"PENDING"}',"application/json",503)
                    path=checked_desc(session.frame["jpeg"],root=session.root)
                    data=path.read_bytes()
                    self.send(data,"image/jpeg")
                    session.event("frame.http.get",frame_id=101,sha256=session.frame["jpeg"]["sha256"])
                    return
                if parsed.path=="/api/rendered":
                    query=parse_qs(parsed.query)
                    if (session.frame is None or query.get("frame_id") != ["101"] or
                            query.get("sha256") != [session.frame["jpeg"]["sha256"]]):
                        raise ValueError("browser rendered marker does not match decoded JPEG")
                    session.event("frame.browser.onload",frame_id=101)
                    session.browser_rendered.set()
                    return self.send(b'{"status":"RENDERED"}',"application/json")
                if parsed.path=="/api/receipt":
                    p=session.root/"RECEIPT.json"
                    return self.send(p.read_bytes() if p.is_file() else b'{"status":"PENDING"}',"application/json",200 if p.is_file() else 503)
                self.send(b'{"error":"not found"}',"application/json",404)
            except BrokenPipeError:
                pass
            except Exception as exc:
                self.send(json.dumps({"error":str(exc)}).encode(),"application/json",500)

        def log_message(self,*_):
            pass
    return Handler


def main() -> None:
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="command",required=True)
    s=sub.add_parser("serve");s.add_argument("--root",type=Path,required=True)
    s.add_argument("--session-id",required=True);s.add_argument("--mode",choices=["offline","conducted"],required=True)
    s.add_argument("--port",type=int,default=8767)
    f=sub.add_parser("offline-ready");f.add_argument("--root",type=Path,required=True)
    c=sub.add_parser("conducted-ready");c.add_argument("--root",type=Path,required=True)
    c.add_argument("--run-root",type=Path,required=True)
    c.add_argument("--parent-result",type=Path,required=True)
    r=sub.add_parser("run-conducted");r.add_argument("--root",type=Path,required=True)
    r.add_argument("--run-root",type=Path,required=True)
    r.add_argument("--parent-result",type=Path,required=True)
    r.add_argument("p3_command",nargs=argparse.REMAINDER)
    a=ap.parse_args()
    if a.command=="offline-ready":
        print(source_ready_offline(a.root.resolve()))
        return
    if a.command=="conducted-ready":
        print(source_ready_conducted(a.root.resolve(),a.run_root,a.parent_result))
        return
    if a.command=="run-conducted":
        command=a.p3_command[1:] if a.p3_command and a.p3_command[0]=="--" else a.p3_command
        print(run_conducted(a.root,a.run_root,a.parent_result,command))
        return
    mode="OFFLINE_FIXTURE" if a.mode=="offline" else "P3_CONDUCTED"
    session=Session(a.root,mode=mode,session_id=a.session_id,port=a.port)
    server=ThreadingHTTPServer(("127.0.0.1",a.port),handler(session))
    session.thread.start()
    print(f"http://127.0.0.1:{a.port}/ session={session.session_id} root={session.root}",flush=True)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if session.process is not None and session.process.poll() is None:
            abort=session.root/"ABORT.json"
            if not abort.exists():
                put(abort,dict(reason="operator stopped local server"))
            session.process.terminate()
        session.thread.join(timeout=5)


if __name__=="__main__":
    main()
