#!/usr/bin/env python3
"""Finish the authorized five offline simulations; no retries or new stimuli."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / 'HELIX_P3_TX_FRAME_RESERVATION_20261109_001'
REPO = HERE.parents[1]
EXPECTED = {'original_S3': 5, 'S0': 6, 'S1': 6, 'S2': 6, 'S3': 6}


def load(p):
    return json.loads(p.read_text())


def save(p, obj):
    with p.open('x') as f:
        json.dump(obj, f, indent=2)
        f.write('\n')


def alive(pid):
    try:
        status = Path('/proc') / str(pid) / 'stat'
        return status.exists() and status.read_text().split(') ', 1)[1][0] != 'Z'
    except (OSError, IndexError):
        return False


def run():
    launch = load(PREVIOUS / 'receipts/REPLAY_20261110_001.launch.json')
    deadline = time.monotonic() + 8 * 3600
    summary = HERE / 'PROCESS_SUMMARY.json'
    counts = HERE / 'analysis/COUNTS.json'
    while alive(launch['pid']):
        if time.monotonic() > deadline:
            raise TimeoutError('Eight-hour finite offline run deadline')
        time.sleep(20)
    if not summary.exists() or not counts.exists():
        raise RuntimeError('Replay stopped before all simulation and analysis receipts; inspect launch log')
    result = load(summary)
    if not all(r['returncode'] == 0 and r['simulation_receipt'] for r in result.values()):
        raise RuntimeError('A simulation did not complete successfully; see PROCESS_SUMMARY.json')
    observed = load(counts)
    if observed != EXPECTED:
        raise RuntimeError('Fixed acceptance did not pass: ' + json.dumps(observed))
    with (HERE / 'receipts/FINALIZE.log').open('x') as f:
        subprocess.run([sys.executable, str(HERE / 'verify_preservation.py'), '--output',
                        str(HERE / 'receipts/PRESERVATION_CHECK_002.json')],
                       cwd=REPO, stdout=f, stderr=subprocess.STDOUT, check=True)
        subprocess.run([sys.executable, str(HERE / 'finalize.py')],
                       cwd=REPO, stdout=f, stderr=subprocess.STDOUT, check=True)
    result = load(HERE / 'FINAL_RESULT.json')
    assert result['status'] == 'P3_OFFLINE_FIX_VALIDATED_NOT_DEPLOYED'
    roadmap = REPO / 'docs/HELIX_CURRENT_ROADMAP.md'
    content = roadmap.read_text()
    prefix = ('2026-11-10 P3 最終狀態：**[固定 TX 供料修補的隔離模擬回歸]'
              '(../research/HELIX_P3_TX_REPLAY_20261110_001/REPORT.md)完成，'
              '`P3_OFFLINE_FIX_VALIDATED_NOT_DEPLOYED`。** 修正版 S0～S3 共 24/24 筆，'
              '原版 S3 重現既知缺陷；候選尚未整板整合或實板驗證。'
              '先前中斷的部分 trace 與收據保留於原研究目錄。\n\n')
    assert content.startswith('# HELIX 現行目標與下一步\n\n')
    roadmap.write_text(content.replace('# HELIX 現行目標與下一步\n\n',
                                       '# HELIX 現行目標與下一步\n\n' + prefix, 1))
    return result['status']


if __name__ == '__main__':
    try:
        status = run()
        save(HERE / 'receipts/AUTO_FINALIZER_STATUS.json',
             dict(status=status, completed_utc=datetime.now(timezone.utc).isoformat()))
    except Exception:
        error = traceback.format_exc()
        save(HERE / 'receipts/AUTO_FINALIZER_STATUS.json',
             dict(status='P3_OFFLINE_VALIDATION_NOT_COMPLETED', error=error,
                  completed_utc=datetime.now(timezone.utc).isoformat()))
        raise
