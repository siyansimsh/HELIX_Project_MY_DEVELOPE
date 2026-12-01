"""Create an isolated SSB IP source tree from the P3/e81 synthesis inputs."""
import argparse
import csv
import hashlib
from pathlib import Path
import shutil

SRC = Path(__file__).resolve().parent
REPO = SRC.parents[3]
HISTORY = REPO/'research/HELIX_OFDM_LIVE_INPUT_REPLAY_001/pss_reset_ooc_boundary_001'
NAME = 'HELIX_exact4900_bwlow_rx6_atomic_candidate_016'
TOP = 'design_1_SSB_TOP_v3_0_0'
PSS_SHA = '3bf8f186c46808101a2d95341f7d559a44d5943b0eb005b0a4c8db626575089c'


def prepare(run):
    original = HISTORY/'patched_project'/NAME
    dest = run/NAME
    dest.mkdir(parents=True, exist_ok=False)
    design = Path(NAME+'.gen/sources_1/bd/design_1')
    ip = design/'ip'/TOP
    shared = design/'ipshared'
    source_ip = Path(NAME+'.srcs/sources_1/bd/design_1/ip')/TOP
    for subdir in [ip, shared, source_ip]:
        shutil.copytree(original/subdir, dest/subdir, dirs_exist_ok=True, copy_function=shutil.copyfile)
    manifest = REPO/'results/_cleanup_audit_20261124_project/staging/manifest.tsv'
    with manifest.open() as f:
        for row in csv.DictReader(f, delimiter='\t'):
            p = Path(row['orig_path'])
            if not p.is_relative_to(original):
                continue
            rel = p.relative_to(original)
            if not any(rel.is_relative_to(x) for x in (ip, shared, source_ip)) or (dest/rel).exists():
                continue
            data = Path(row['trash_path']).read_bytes()
            if hashlib.sha256(data).hexdigest() != row['sha256']:
                raise ValueError(str(p))
            (dest/rel).parent.mkdir(exist_ok=True, parents=True)
            (dest/rel).write_bytes(data)
    local = dest/shared/'9ecb/src'
    if hashlib.sha256((local/'packet_sync.vhd').read_bytes()).hexdigest() != PSS_SHA:
        raise ValueError('P3 packet_sync identity')
    for name in ['SSB_TOP_v2_wrp.vhd', 'SSB_AXI_LITE.vhd']:
        shutil.copyfile(SRC/name, local/name)
    shutil.copyfile(SRC/(TOP+'.vhd'), dest/ip/'synth'/(TOP+'.vhd'))
    shutil.copyfile(HISTORY/'patched/dont_touch.xdc', run/'ssb_original_synthesis.xdc')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path', type=Path)
    prepare(p.parse_args().path.resolve())
