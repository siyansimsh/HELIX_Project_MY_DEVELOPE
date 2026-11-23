"""Run the one-shot offline acquisition-ready to browser test in a fresh root."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from .one_shot import source_ready_offline


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--port", type=int, default=8767)
    args = parser.parse_args()
    root = args.root.resolve()
    if root.exists():
        raise ValueError(f"fresh output root required: {root}")
    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise RuntimeError("google-chrome is required for actual browser onload verification")
    command = [sys.executable, "-m", "tools.helix_isac_demo.one_shot", "serve",
               "--root", str(root), "--session-id", args.session_id,
               "--mode", "offline", "--port", str(args.port)]
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               cwd=Path(__file__).resolve().parents[2], env=os.environ.copy())
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not (root / "SESSION.json").exists():
            if process.poll() is not None:
                raise RuntimeError(f"one-shot service exited {process.returncode} before SESSION.json")
            time.sleep(0.02)
        if not (root / "SESSION.json").exists():
            raise TimeoutError("one-shot service did not create SESSION.json")
        # SOURCE_READY publication itself waits for the matching service + worker READY.
        source_ready_offline(root)
        # A headless Chrome virtual-time budget can expire before MATLAB's
        # wall-clock decode completes. Start the browser once the RX JPEG is
        # available; the JPEG still comes only from this newly decoded raw.
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline and not (root / "frames/frame_101.jpg").is_file():
            if (root / "FAILED.json").exists():
                raise RuntimeError((root / "FAILED.json").read_text())
            time.sleep(0.05)
        if not (root / "frames/frame_101.jpg").is_file():
            raise TimeoutError("newly decoded RX JPEG did not become available")
        browser = subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
            "--disable-dev-shm-usage", "--virtual-time-budget=5000", "--window-size=1500,900",
            f"--screenshot={root / 'browser.png'}", f"http://127.0.0.1:{args.port}/"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)
        (root / "browser.stdout").write_text(browser.stdout)
        (root / "browser.stderr").write_text(browser.stderr)
        if browser.returncode:
            raise RuntimeError(f"headless browser exited {browser.returncode}")
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline and not (root / "RECEIPT.json").exists():
            if (root / "FAILED.json").exists():
                raise RuntimeError((root / "FAILED.json").read_text())
            time.sleep(0.05)
        receipt = json.loads((root / "RECEIPT.json").read_text())
        if (receipt["status"] != "RX_JPEG_AND_DMRS_BROWSER_PASS" or
                receipt["source_kind"] != "OFFLINE_SYNTHETIC_RX72X" or
                receipt["frame"]["post_decode_sha_match"] is not True or
                receipt["frame"]["raw_sha256"] != receipt["cfr"]["raw_sha256"] or
                receipt["frame"]["acquisition_id"] != receipt["cfr"]["acquisition_id"] or
                receipt["browser_img_onload_host_ns"] is None or
                receipt["cfr"]["pilot_count"] != 580):
            raise ValueError("browser/JPEG/CFR source binding did not pass")
        print(root / "RECEIPT.json")
    finally:
        process.terminate()
        try:
            out, err = process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            out, err = process.communicate()
        if root.exists():
            (root / "service.stdout").write_bytes(out)
            (root / "service.stderr").write_bytes(err)


if __name__ == "__main__":
    main()
