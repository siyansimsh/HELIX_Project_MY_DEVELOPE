"""Rebuild the V3 host from the V2.3 release and its original link inputs."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

D = Path(__file__).resolve().parent
BASE = D.parent/'demo_prep_002d/native'
sys.path.insert(0, str(D.parents[1]/'src'))
from helix_isac.storage import checked, descriptor, load, atomic_json


def build(dest, ota=False):
    upstream = load(BASE/'BUILD_RECEIPT.json')
    if descriptor(checked(upstream['binary']))['sha256'] != '93ebb083499fb390638bf956c1db9dfb485cc5470a2a0eb5dab0a008315329f6':
        raise ValueError('V2.3 binary identity')
    sources = [checked(item) for item in upstream['effective_sources']]
    sources += [checked(upstream['reservation_source']),
                D.parent/'demo_prep_002/native_003/p3_continuous_guard.hpp']
    dest.mkdir(parents=True, exist_ok=False)
    for path in sources + [D/'lease.inc', D/'window_census.inc']:
        shutil.copyfile(path, dest/path.name)
    subprocess.run(['patch','--batch','--fuzz=0','-p0','-i',D/'native.patch'],cwd=dest,check=True)
    variant = {}
    if ota:
        patch = D/'ota_host.patch'
        subprocess.run(['patch','--batch','--fuzz=0','-p0','-i',patch],cwd=dest,check=True)
        variant = dict(physical_mode='PHYSICAL_OTA', ota_patch=descriptor(patch))
    steps = []
    for i,step in enumerate(upstream['steps']):
        argv = [a.replace(str(BASE)+'/', str(dest)+'/') for a in step['command']]
        with (dest/f'build_{i}.log').open('x') as log:
            subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,check=True)
        steps.append(dict(command=argv,returncode=0))
    atomic_json(dest/'BUILD_RECEIPT.json',dict(status='PASS',tdm_abi=2,comm_group_abi=1,continuous_abi=3,
                binary=descriptor(dest/'p3_continuous_session'),shim=descriptor(checked(upstream['shim'])),
                base=descriptor(BASE/'BUILD_RECEIPT.json'),inputs=[descriptor(p) for p in sources],
                effective_sources=[descriptor(p) for p in sorted(dest.iterdir()) if p.suffix in ('.inc','.cpp','.hpp')],
                patch=descriptor(D/'native.patch'),steps=steps,**variant,hardware_accessed=False,rf_operations=0))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,help='new build directory')
    parser.add_argument('--ota', action='store_true', help='build the V3 OTA Host variant')
    args = parser.parse_args()
    dest = args.output or D/('native_ota' if args.ota else 'native_final')
    build(dest.resolve(), args.ota)
