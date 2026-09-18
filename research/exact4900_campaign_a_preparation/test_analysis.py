#!/usr/bin/env python3
"""Offline MATLAB integration for prepared runner schema and missing-input stop."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import time

ROOT = Path('/home/lab609/HELIX_Project_My_Develope')
BASE = Path(__file__).resolve().parent
out = BASE / 'tests' / sys.argv[1]
out.mkdir(parents=True, exist_ok=False)
source = BASE / 'tests/suite_002/host_fixture'
grid = ROOT / 'research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/runs/grid_003/analysis/rx7_2x_grid_sim.bin'
assert hashlib.sha256(grid.read_bytes()).hexdigest() == 'c0a2f2fec16eb0f0db07a943f0bab9c47a338d914d31dd70abaa7da8935d35c0'
fixture = out / 'synthetic_grid_with_prepared_dry_manifest'
shutil.copytree(source, fixture)
shutil.copy2(grid, fixture / 'raw/Packet_0.bin')
with (fixture / 'FIXTURE_ORIGIN.json').open('x') as stream:
    json.dump(dict(scope='SYNTHETIC_HOST_INTEGRATION_NOT_ACQUISITION',
        source_manifest=str(source / 'manifest.json'), simulation_grid=str(grid),
        grid_sha256=hashlib.sha256(grid.read_bytes()).hexdigest(),
        dry_manifest_unchanged=True, manifest_received_packets=0,
        hardware_access=False, rf_transmission=False), stream, indent=2)
command = ['matlab', '-batch',
    f"addpath('{BASE}'); a=finish_analysis('{source}', '{out / 'no_grid_analysis'}'); "
    "assert(strcmp(a.status,'NOT_RUN_INPUT_INCOMPLETE') && ~a.live_acceptance); "
    f"b=finish_analysis('{fixture}', '{out / 'simulation_grid_analysis'}'); "
    "assert(~b.live_acceptance && b.decode_totals.crc_pass_packets==1 && b.decode_totals.total_wrong_bits==0);"]
receipt = dict(command=command, cwd=str(ROOT), started=time.time(), hardware_access=False, rf_transmission=False)
with (out / 'command.json').open('x') as stream: json.dump(receipt, stream, indent=2)
with (out / 'process.log').open('xb') as log:
    p = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
receipt.update(exit_code=p.returncode, finished=time.time())
with (out / 'process.json').open('x') as stream: json.dump(receipt, stream, indent=2)
print(json.dumps(receipt, indent=2))
sys.exit(p.returncode)
