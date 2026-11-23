"""Shared helpers for the mailbox/PFS-hold ordering campaign.

All outputs go below RESULT_ROOT (a fresh results/ directory). Existing
results/ roots are only read, and every read source is pinned by SHA-256.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path

SUB = Path(__file__).resolve().parents[3]          # HELIX_REALTIME_SISO_ISAC
RESULTS = SUB / 'results'
RESULT_ROOT = RESULTS / 'ps_board_113_integrated_mailbox_pfs_hold_001'
V2 = RESULTS / ('rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/'
                'grid/wait_receipt/control_integration/cdc_adc_scope/profile_order_v2')
CODEX_MAILBOX = V2 / 'mailbox'
CODEX_PLAN = CODEX_MAILBOX / 'baseline001.json'
CODEX_BASELINE = RESULTS / 'ps_board_113_integrated_mailbox_verdict_baseline001'
VIVADO_BIN = Path('/home/lab609/Xilinx/Vivado/2022.2/bin')
LICENSE_PAT = re.compile(r'(?i)(license|FLEXnet|lmgrd).*(error|denied|unavailable|checkout|failed)|'
                         r'(error|denied|unavailable|failed).*(license|FLEXnet)')


class Blocked(RuntimeError):
    """Tool licence or environment failure: BLOCKED, never a design FAIL."""


def now() -> str:
    return _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=8))).isoformat()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def desc(path) -> dict:
    p = Path(path)
    return dict(path=str(p), size_bytes=p.stat().st_size, sha256=sha256(p))


def load(path):
    return json.loads(Path(path).read_text())


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.partial')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    os.replace(tmp, path)


def checked(d: dict) -> Path:
    """Return the path of a pinned descriptor after re-verifying its SHA."""
    p = Path(d['path'])
    got = sha256(p)
    if got != d['sha256']:
        raise RuntimeError(f'pinned source changed: {p} {got} != {d["sha256"]}')
    return p


def run_step(root: Path, name: str, argv: list[str], cwd: Path, timeout: int) -> dict:
    """Run one tool step, keep COMMAND/stdout/stderr/RESULT under root/name."""
    step = root / name
    if step.exists():
        raise RuntimeError(f'refusing to overwrite step {step}')
    step.mkdir(parents=True)
    write_json(step / 'COMMAND.json', dict(argv=argv, cwd=str(cwd), timeout_s=timeout))
    t0 = time.monotonic(); started = now()
    with open(step / 'stdout', 'wb') as out, open(step / 'stderr', 'wb') as err:
        try:
            proc = subprocess.run(argv, cwd=cwd, stdout=out, stderr=err, timeout=timeout,
                                  stdin=subprocess.DEVNULL)
            rc = proc.returncode; timed_out = False
        except subprocess.TimeoutExpired:
            rc = None; timed_out = True
    text = (step / 'stdout').read_text(errors='replace') + (step / 'stderr').read_text(errors='replace')
    licence = bool(LICENSE_PAT.search(text)) and rc != 0
    res = dict(name=name, returncode=rc, timed_out=timed_out, started=started, finished=now(),
               wall_s=round(time.monotonic() - t0, 3), licence_error=licence,
               stdout=desc(step / 'stdout'), stderr=desc(step / 'stderr'), hardware_accessed=False)
    write_json(step / 'RESULT.json', res)
    if licence:
        raise Blocked(f'{name}: licence error, classified BLOCKED (no retry)')
    return res


def kv_lines(text: str, tag: str) -> list[dict]:
    rows = []
    for line in text.splitlines():
        if line.startswith(tag + ' '):
            rows.append({k: int(v) for k, v in re.findall(r'(\w+)=(-?\d+)', line)})
    return rows
