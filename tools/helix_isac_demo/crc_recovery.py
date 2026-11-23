"""Host-only GOOD -> CRC FAIL -> GOOD persistent decoder recovery proof.

This constructs frame 102 with the normal HELIX TX7.2x and synthetic RX7.2x
chain. The middle grid is a damaged copy of frame 101's saved grid: symbol 2
(all 580 DMRS pilots) remains byte-for-byte intact while payload symbols are
blanked. Every grid enters the same persistent MATLAB worker and gets its own
acquisition identity and raw SHA. No board interface is opened.

Run from the repository root::

    python3 -m tools.helix_isac_demo.crc_recovery \
      --output results/isac_crc_recovery_<new-name>
"""
from __future__ import annotations

import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import threading
import time
from urllib.request import urlopen

import numpy as np
from PIL import Image, ImageDraw

from scripts.helix_host import application, archive
from scripts.helix_host.common import MATLAB, REPO, checked, descriptor, load, new_root, put, sha
from tools.helix_live_monitor.python.helix_monitor.canonical import CanonicalReaders

from .framing import FrameAssembler, fragment_frame
from .tb_delivery import deliver_packet


FIXTURE = REPO / "results/isac_jpeg_offline_20261112_003"
WORKER = REPO / "matlab/helix_isac_stream_worker.m"
REQUEST = dict(profile="exact4900_bwlow", modulation="QPSK", n_re=145,
               tx_split="7.2x", rx_split="7.2x")
GRID_BYTES = 97_440


def atomic_bytes(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".pending")
    with temporary.open("xb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def atomic_json(path: Path, value: dict) -> None:
    atomic_bytes(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode())


def wait_json(path: Path, process: subprocess.Popen, timeout_s: float = 180) -> dict:
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        if path.is_file():
            return load(path)
        if process.poll() is not None:
            raise RuntimeError(f"worker exited {process.returncode} before {path}; see worker.stderr")
        time.sleep(0.01)
    raise TimeoutError(f"worker receipt timeout: {path}")


class BrowserState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.frame_id: int | None = None
        self.jpeg: bytes | None = None
        self.sha256: str | None = None

    def update(self, frame_id: int, jpeg: bytes) -> None:
        with self.lock:
            self.frame_id = frame_id
            self.jpeg = jpeg
            self.sha256 = hashlib.sha256(jpeg).hexdigest()


def browser_server(state: BrowserState, port: int) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args) -> None:
            return

        def do_GET(self) -> None:
            with state.lock:
                frame_id, jpeg, digest = state.frame_id, state.jpeg, state.sha256
            if frame_id is None or jpeg is None:
                self.send_error(503, "no decoded RX frame")
                return
            if self.path.startswith("/frame.jpg"):
                body, kind = jpeg, "image/jpeg"
            elif self.path.startswith("/status.json"):
                body = json.dumps(dict(frame_id=frame_id, jpeg_sha256=digest)).encode()
                kind = "application/json"
            else:
                body = (f"<!doctype html><meta charset='utf-8'><title>ISAC CRC recovery</title>"
                        f"<p>HOST SYNTHETIC RX7.2x; no RF</p><p id='frame'>RX frame {frame_id}</p>"
                        f"<img id='rx' src='/frame.jpg?f={frame_id}' alt='RX JPEG'>"
                        f"<script>const image=document.getElementById('rx');"
                        f"const loaded=()=>document.body.dataset.loaded='frame-{frame_id}';"
                        f"if(image.complete && image.naturalWidth>0)loaded();else image.onload=loaded;"
                        f"</script>").encode()
                kind = "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def browser_get(port: int, frame_id: int, digest: str) -> dict:
    with urlopen(f"http://127.0.0.1:{port}/", timeout=5) as response:
        html = response.read()
    with urlopen(f"http://127.0.0.1:{port}/frame.jpg?f={frame_id}", timeout=5) as response:
        jpeg = response.read()
    if (f"RX frame {frame_id}".encode() not in html or
            hashlib.sha256(jpeg).hexdigest() != digest):
        raise ValueError("web response was not the newly decoded RX JPEG")
    return dict(frame_id=frame_id, jpeg_sha256=digest, jpeg_bytes=len(jpeg),
                html_contains_frame=True, http_jpeg_sha_matches=True,
                host_monotonic_ns=time.monotonic_ns())


def browser_render(root: Path, port: int, frame_id: int) -> dict:
    proof = root / "browser" / f"frame_{frame_id}"
    proof.mkdir(parents=True)
    screenshot = proof / "render.png"
    command = ["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu",
               "--disable-dev-shm-usage", f"--user-data-dir={proof / 'chrome_profile'}",
               "--window-size=800,600", "--virtual-time-budget=3000",
               f"--screenshot={screenshot}", "--dump-dom", f"http://127.0.0.1:{port}/"]
    result = subprocess.run(command, cwd=root, text=True, capture_output=True, timeout=30)
    (proof / "browser.stdout.html").write_text(result.stdout)
    (proof / "browser.stderr").write_text(result.stderr)
    if (result.returncode != 0 or
            f'data-loaded="frame-{frame_id}"' not in result.stdout or
            not screenshot.is_file()):
        raise ValueError(f"Chrome did not render decoded RX frame {frame_id}; see {proof}")
    return dict(frame_id=frame_id, browser_loaded=True,
                screenshot=descriptor(screenshot), dom=descriptor(proof / "browser.stdout.html"),
                host_monotonic_ns=time.monotonic_ns())


def make_frame102(root: Path) -> tuple[Path, dict]:
    source_jpeg = FIXTURE / "inputs/frame_101_synthetic.jpg"
    with Image.open(source_jpeg) as original:
        image = original.convert("RGB")
    draw = ImageDraw.Draw(image)
    draw.rectangle((5, 5, 90, 59), fill=(100, 36, 36), outline=(255, 234, 91), width=2)
    draw.text((12, 25), "FRAME 102", fill=(255, 255, 255))
    image_path = root / "inputs/frame_102_synthetic.jpg"
    image_path.parent.mkdir()
    image.save(image_path, "JPEG", quality=75, optimize=True)
    jpeg = image_path.read_bytes()
    payloads = fragment_frame(102, time.time_ns(), jpeg)
    if len(payloads) != 1 or len(jpeg) > 2544:
        raise ValueError("distinct frame 102 must fit one TB")
    fragment = root / "inputs/frame_102_fragment.bin"
    fragment.write_bytes(payloads[0])
    plan_root = application.prepare(fragment, "bytes", REQUEST, root / "frame102_plan", max_chunks=1)
    plan = load(plan_root / "plan.json")
    if plan["application"]["total_chunks"] != 1:
        raise ValueError("frame 102 plan changed TB count")
    run_root = archive.run(plan_root / "plan.json", root / "frame102_synthetic_rx", mode="synthetic", reference=False)
    manifest = archive.validate_run(run_root, check_references=False)
    if manifest["provenance_kind"] != "SYNTHETIC_DIGITAL_PATH_STIMULUS" or manifest["hardware_accessed"]:
        raise ValueError("frame 102 source is not synthetic")
    return checked(run_root, manifest["inputs"][0]["raw"], GRID_BYTES), manifest


def prepare(root: Path) -> tuple[list[dict], dict]:
    source_manifest = archive.validate_run(FIXTURE / "synthetic_rx", check_references=False)
    good_raw = checked(FIXTURE / "synthetic_rx", source_manifest["inputs"][0]["raw"], GRID_BYTES)
    frame102_raw, frame102_manifest = make_frame102(root)
    if source_manifest["phy"] != frame102_manifest["phy"]:
        raise ValueError("two good raw grids use different PHY contracts")
    public = FIXTURE / "synthetic_rx/public"
    first = good_raw.read_bytes()
    bad = bytearray(first)
    # RX grid is 1740 x 14 LE int16 I0 I1 Q0 Q1; keep symbol 2 intact.
    for symbol in range(14):
        if symbol != 2:
            start = symbol * 1740 * 4
            bad[start:start + 1740 * 4] = bytes(1740 * 4)
    if bad[2 * 1740 * 4:3 * 1740 * 4] != first[2 * 1740 * 4:3 * 1740 * 4]:
        raise AssertionError("DMRS symbol changed in bad grid")
    contents = [first, bytes(bad), frame102_raw.read_bytes()]
    source_refs = [good_raw, good_raw, frame102_raw]
    rows = []
    profiles = [dict(id="PROFILE_0", public_dir=str(public), phy=source_manifest["phy"],
                     public_phy_sha256=sha(public / "public_phy.mat"),
                     ptrs_sha256=sha(public / "ptrs.mat"))]
    (root / "ipc").mkdir()
    for ordinal, content in enumerate(contents):
        attempt_id = f"CRC_RECOVERY_C{ordinal}"
        job_root = root / "jobs" / f"JOB_{ordinal:03d}"
        source_archive = job_root / "source_archive"
        receiver = job_root / "analysis/split7_2x/receiver"
        receiver.mkdir(parents=True)
        (source_archive / "raw").mkdir(parents=True)
        raw_path = source_archive / "raw" / f"Packet_{ordinal}.bin"
        atomic_bytes(raw_path, content)
        digest = sha(raw_path)
        manifest = dict(contract="HELIX_RUN_ARCHIVE_V1", schema_version=6,
                        provenance_kind="HOST_SYNTHETIC_RX72X_CRC_INJECTION" if ordinal == 1
                        else "SYNTHETIC_DIGITAL_PATH_STIMULUS_REPLAY",
                        hardware_accessed=False, actual_tx_reservations=0,
                        phy=source_manifest["phy"],
                        original_source_grid=descriptor(source_refs[ordinal]),
                        inputs=[dict(index=ordinal, attempt_id=attempt_id, expected_chunk_index=0,
                                     raw=descriptor(raw_path, source_archive))])
        put(source_archive / "manifest.json", manifest)
        grid_path = receiver / f"Grid_{ordinal}.bin"
        atomic_bytes(grid_path, content)
        job = dict(contract="HELIX_HOST_JOB_V1", operation="decode", ordinal=ordinal,
                   job_id=f"JOB_{ordinal:03d}", profile_id="PROFILE_0", public_dir=str(public),
                   phy=source_manifest["phy"],
                   inputs=[dict(index=ordinal, attempt_id=attempt_id,
                                path=str(grid_path), sha256=digest)],
                   output=str(job_root / "analysis/split7_2x"))
        rows.append(dict(ordinal=ordinal, frame_id=101 if ordinal < 2 else 102,
                         attempt_id=attempt_id, raw_sha256=digest, source_archive=source_archive,
                         job=job, output=job_root / "analysis/split7_2x",
                         source_raw=source_refs[ordinal]))
    config = dict(contract="HELIX_ISAC_STREAM_WORKER_V1", root=str(root),
                  production_matlab=str(REPO / "matlab"), max_jobs=3,
                  job_timeout_seconds=180, ack_timeout_seconds=120,
                  worker_timeout_seconds=600, profiles=profiles,
                  expected_jobs=[dict(ordinal=r["ordinal"], job_id=r["job"]["job_id"],
                                      job_path=str(root / "ipc" / f"JOB_{r['ordinal']:03d}.json"),
                                      job_sha256=hashlib.sha256((json.dumps(r["job"], indent=2,
                                                                sort_keys=True) + "\n").encode()).hexdigest(),
                                      acquisition_id=r["attempt_id"], output=str(r["output"]))
                                 for r in rows])
    put(root / "WORKER_CONFIG.json", config)
    return rows, config


def run(output: Path, port: int) -> Path:
    root = new_root(output, "isac_crc_recovery")
    started = time.monotonic_ns()
    server = None
    process = None
    try:
        rows, config = prepare(root)
        state = BrowserState()
        server = browser_server(state, port)
        expression = (f"addpath('{str(REPO / 'matlab').replace(chr(39), chr(39)*2)}'); "
                      f"helix_isac_stream_worker('{str(root / 'WORKER_CONFIG.json').replace(chr(39), chr(39)*2)}');")
        argv = [MATLAB, "-batch", expression]
        prefs = root / "matlab_preferences"
        prefs.mkdir()
        put(root / "COMMAND.json", dict(argv=argv, hardware_accessed=False, actual_rf_tx=0,
                                        known_tx_jpeg_supplied_to_decoder=False))
        env = dict(os.environ, MATLAB_PREFDIR=str(prefs))
        with (root / "worker.stdout").open("xb") as stdout, (root / "worker.stderr").open("xb") as stderr:
            process = subprocess.Popen(argv, cwd=root, env=env, stdout=stdout, stderr=stderr)
            ready = wait_json(root / "READY.json", process)
            if ready["decoder_initializations"] != 1:
                raise ValueError("persistent decoder did not initialize once")
            assembler = FrameAssembler(timeout_ns=30_000_000_000)
            receipts = []
            browser = []
            rendered = []
            for row in rows:
                i = row["ordinal"]
                job = row["job"]
                atomic_json(root / "ipc" / f"JOB_{i:03d}.json", job)
                submitted_ns = time.monotonic_ns()
                done_path = root / "ipc" / f"DONE_{i:03d}.json"
                done = wait_json(done_path, process)
                completed_ns = time.monotonic_ns()
                summary = load(row["output"] / "backend_summary.json")
                packet = summary["packets"][0]
                dmrs = load(row["output"] / "DMRS_EXPORT.json")
                pilot = dmrs["rows"][0]
                if (pilot["pilot_count"] != 580 or pilot["raw_sha256"] != row["raw_sha256"]
                        or pilot["acquisition_id"] != row["attempt_id"]
                        or not Path(pilot["product"]).is_file()
                        or sha(Path(pilot["product"])) != pilot["product_sha256"]):
                    raise ValueError("DMRS source identity or product mismatch")
                atomic_json(row["output"] / "summary.json", dict(
                    contract="HELIX_ANALYSIS_V1", run_manifest_sha256=sha(row["source_archive"] / "manifest.json"),
                    source="ISAC_STREAM_CRC_RECOVERY", packets=[packet], actual_rf_tx=0))
                expected = "JOB_CRC_FAIL" if i == 1 else "JOB_DECODE_PASS"
                if done["status"] != expected:
                    raise ValueError(f"job {i} expected {expected}, got {done['status']}")
                if i == 1:
                    if packet["status"] != "decoded" or packet["crc_pass"] or packet["nr_tb_crc_pass"]:
                        raise ValueError("middle job did not produce a decoder CRC failure")
                    if (row["output"] / "decoded_tbs" / f"Attempt_{i}.tb").exists():
                        raise ValueError("CRC-failed TB was saved as deliverable")
                    try:
                        deliver_packet(row["source_archive"], row["output"], i)
                    except ValueError as error:
                        withheld_reason = str(error)
                    else:
                        raise ValueError("deliver_packet accepted bad TB")
                    payload_delivered = False
                    frame = None
                else:
                    delivered = deliver_packet(row["source_archive"], row["output"], i)
                    frame = assembler.ingest(delivered.payload, time.monotonic_ns())
                    if frame is None or frame.frame_id != row["frame_id"]:
                        raise ValueError("good decoded TB did not complete expected JPEG")
                    target = root / "frames" / f"frame_{frame.frame_id}.jpg"
                    atomic_bytes(target, frame.jpeg)
                    state.update(frame.frame_id, frame.jpeg)
                    browser.append(browser_get(port, frame.frame_id, frame.sha256))
                    rendered.append(browser_render(root, port, frame.frame_id))
                    payload_delivered = True
                    withheld_reason = None
                ack = dict(ordinal=i, job_id=job["job_id"],
                           done_sha256=sha(done_path), decision="RECORD_CRC_GAP" if i == 1 else "ACCEPT")
                atomic_json(root / "ipc" / f"ACK_{i:03d}.json", ack)
                receipts.append(dict(ordinal=i, acquisition_id=row["attempt_id"],
                                     source_raw_sha256=sha(row["source_raw"]),
                                     raw_sha256=row["raw_sha256"],
                                     status=done["status"], packet_status=packet["status"],
                                     cb_crc_errors=packet["code_block_crc_errors"],
                                     tb_crc_pass=packet["nr_tb_crc_pass"],
                                     payload_delivered=payload_delivered,
                                     withheld_reason=withheld_reason,
                                     dmrs_raw_sha256=pilot["raw_sha256"],
                                     dmrs_pilot_count=pilot["pilot_count"],
                                     dmrs_product=descriptor(Path(pilot["product"])),
                                     submitted_monotonic_ns=submitted_ns,
                                     completed_monotonic_ns=completed_ns,
                                     frame_id=frame.frame_id if frame else None,
                                     rx_jpeg_sha256=frame.sha256 if frame else None))
            worker_exit = wait_json(root / "WORKER_EXIT.json", process)
            process.wait(timeout=30)
            if (worker_exit["status"] != "COMPLETE" or worker_exit["attempt_count"] != 3
                    or worker_exit["accepted_count"] != 3 or process.returncode != 0):
                raise ValueError("worker did not continue through CRC gap")
            expected_jpeg_sha = {101: sha(FIXTURE / "inputs/frame_101_synthetic.jpg"),
                                 102: sha(root / "inputs/frame_102_synthetic.jpg")}
            if (len(browser) != 2 or [x["frame_id"] for x in browser] != [101, 102]
                    or any(x["jpeg_sha256"] != expected_jpeg_sha[x["frame_id"]] for x in browser)
                    or expected_jpeg_sha[101] == expected_jpeg_sha[102]):
                raise ValueError("good frames did not come from decoded raw grid")
            reader = CanonicalReaders()
            good_cfr = reader.mat(Path(receipts[0]["dmrs_product"]["path"]))["pilotCfr"]
            bad_cfr = reader.mat(Path(receipts[1]["dmrs_product"]["path"]))["pilotCfr"]
            if good_cfr.shape != (580, 1) or not np.array_equal(good_cfr, bad_cfr):
                raise ValueError("CRC-failed grid did not retain the same 580 DMRS CFR samples")
            receipt = dict(contract="HELIX_ISAC_CRC_RECOVERY_V1", status="HOST_SYNTHETIC_CRC_RECOVERY_PASS",
                           source_mode="HOST_SYNTHETIC_RX72X_CRC_INJECTION", actual_rf_tx=0,
                           hardware_accessed=False, raw_symbol_2_unchanged_for_bad_grid=True,
                           bad_grid_pilot_cfr_equal_good_grid=True,
                           worker_config=descriptor(root / "WORKER_CONFIG.json"),
                           worker_exit=descriptor(root / "WORKER_EXIT.json"),
                           known_tx_jpeg_sha256_post_decode=expected_jpeg_sha,
                           jobs=receipts, web_http_checks=browser, browser_render_checks=rendered,
                           frames_complete=assembler.frames_complete,
                           total_host_seconds=(time.monotonic_ns() - started) / 1e9)
            put(root / "RECEIPT.json", receipt)
            return root / "RECEIPT.json"
    except Exception as error:
        if process is not None and process.poll() is None:
            atomic_json(root / "ABORT.json", dict(reason=str(error)))
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.terminate()
        put(root / "FAILED.json", dict(error=str(error), hardware_accessed=False, actual_rf_tx=0))
        raise
    finally:
        if server is not None:
            server.shutdown()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8768)
    args = parser.parse_args()
    print(run(args.output, args.port))


if __name__ == "__main__":
    main()
