"""Config creation and offline execution for the P3 continuous session."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess
from ...storage import PROJECT, REPO, atomic_json, descriptor, load
from .emulator import P3BoardEmulator

PLAN_DIR = REPO/'research/HELIX_P3_LIVE_ENTRY_TIMING_20261111_001/p3/acquisition_001/plans'
DEFAULT_POLICY = dict(priming='SESSION_ONCE', rx_flush_per_grid=True, fragmenter_wait_per_grid=True)


def chunk_plan(index=0) -> Path:
    return PLAN_DIR/f'CHUNK_{index}_PLAN.json'


def plan_waveforms() -> list[dict]:
    """The three 11/11 measured grids (Waveform_0.bin of each chunk plan)."""
    return [load(chunk_plan(i))['measured_waveform'] for i in range(3)]


def write_config(run: Path, *, mode, run_id, max_seconds, max_grids, policy=None, waveforms=None, repeat=1,
                 runtime_timeout_ms=None, credits=None, authorization=None, encoder_config=None, replay_copies=0, burst_drain=False, rd_bursts=0, ila_identity=None) -> Path:
    run = Path(run).resolve()
    if not run.is_relative_to((PROJECT/'results').resolve()):
        raise ValueError('session run directory must be inside subproject results')
    run.mkdir(parents=True, exist_ok=False)
    config = dict(schema='HELIX_P3_CONTINUOUS_SESSION_V1', mode=mode, run_id=run_id,
                  plan=descriptor(chunk_plan(0)), max_seconds=max_seconds, max_grids=max_grids,
                  policy=dict(DEFAULT_POLICY, **(policy or {})))
    if waveforms is not None:
        config['input'] = dict(kind='STATIC', waveforms=waveforms, repeat=repeat)
    else:
        config['input'] = dict(kind='RUNTIME_JOBS', timeout_ms=runtime_timeout_ms)
    if burst_drain:
        if not replay_copies:
            raise ValueError('burst drain needs a finite replay')
        config['burst_drain'] = True
    if rd_bursts:
        if not (type(rd_bursts) is int and 1 <= rd_bursts <= 6250 and replay_copies == 16 and burst_drain):
            raise ValueError('RD loop requires P3PD and sixteen copies per burst')
        config['rd_bursts'] = rd_bursts
    if replay_copies:
        if (type(replay_copies) is not int or not 2 <= replay_copies <= 256 or
                max_grids != replay_copies * (rd_bursts or 1) or len(waveforms or []) != 1 or repeat != 1):
            raise ValueError('finite replay needs one input and an exact 2..256 copy budget')
        config['replay_copies'] = replay_copies
        config['policy'] = dict(priming='NO_PRIMING_BURST', rx_flush_per_grid=False, fragmenter_wait_per_grid=False)
    if encoder_config is not None:
        config['encoder_config'] = descriptor(Path(encoder_config))
    if credits:
        config['credits'] = credits
    if mode == 'PHYSICAL_CONDUCTED':
        config['authorization'] = descriptor(Path(authorization))
    if ila_identity is not None:
        config.update(session_id=ila_identity['session_id'], boot_sha256=ila_identity['boot_sha256'],
                      ila_arm_path=ila_identity['ila_arm_path'])
    path = run/'P3_SESSION_CONFIG.json'
    atomic_json(path, config)
    return path


def run_offline(build: Path, config: Path, *, rx_source='identity', replay_raw=None, faults=None, timeout=600):
    """Run the physical-path binary against the emulator through the LD_PRELOAD shim."""
    build = Path(build).resolve()
    receipt = load(build/'BUILD_RECEIPT.json')
    if receipt['status'] != 'PASS':
        raise ValueError('P3 continuous build is not PASS')
    binary, shim = Path(receipt['binary']['path']), Path(receipt['shim']['path'])
    run = Path(config).resolve().parent
    with P3BoardEmulator(run, rx_source=rx_source, replay_raw=replay_raw, faults=faults) as board:
        env = dict(os.environ, LD_PRELOAD=str(shim), HELIX_P3_OFFLINE_SHIM_MAP=board.shim_map)
        proc = subprocess.run([str(binary), '--offline-shim', str(config)], env=env, capture_output=True,
                              text=True, timeout=timeout)
    (run/'session.stdout').write_text(proc.stdout)
    (run/'session.stderr').write_text(proc.stderr)
    out = dict(returncode=proc.returncode, run=str(run))
    receipt_path = run/'p3_run/P3_SESSION_RECEIPT.json'
    if receipt_path.exists():
        out['receipt'] = load(receipt_path)
    out['emulator'] = load(run/'P3_EMULATOR_RECEIPT.json')
    return out


def grid_records(run: Path) -> list[dict]:
    root = Path(run)/'p3_run'
    rows = []
    i = 0
    while (root/f'Grid_{i}.json').exists():
        rows.append(json.loads((root/f'Grid_{i}.json').read_text()))
        i += 1
    return rows
