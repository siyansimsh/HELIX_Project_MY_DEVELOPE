"""Build only the host native overlay against the V2.2 release's pinned objects."""
import argparse
from pathlib import Path
import subprocess
import shutil
import sys

D = Path(__file__).resolve().parent
BASE = D.parent / 'demo_prep_002b/native'
sys.path.insert(0, str(D.parents[1] / 'src'))
from helix_isac.storage import atomic_json, checked, descriptor, load

def build(dest):
    base = load(BASE/'BUILD_RECEIPT.json')
    checked(base['binary'])
    for pin in [base['trace'], base['shim'], base['base'], *base['inputs']]:
        checked(pin)
    upstream=load(checked(base['base']))
    for key in ('adapter_candidate','streamer_candidate','guard_candidate','boot_header','tdm_files','burst_guard'):
        checked(upstream[key])
    dest.mkdir(parents=True,exist_ok=False)
    sources = ['drain.hpp','burst.hpp','tdm_session.hpp','p3_session_main.cpp']
    expected=load(D/'BASE_SOURCES.json')
    for name in sources:
        shutil.copyfile(checked(expected[name]), dest/name)
    shutil.copyfile(D/'reservations.hpp',dest/'reservations.hpp')
    subprocess.run(['patch','--batch','--fuzz=0','-p0','-i',D/'native.patch'],cwd=dest,check=True)
    steps=[]
    for i,step in enumerate(base['steps']):
        argv=[a.replace(str(BASE)+'/',str(dest)+'/') for a in step['command']]
        with (dest/f'build_{i}.log').open('x') as log:
            subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,check=True)
        steps.append(dict(command=argv,returncode=0))
    atomic_json(dest/'BUILD_RECEIPT.json',dict(status='PASS',tdm_abi=2,iq_pack_abi=1,
                comm_group_abi=1,base=descriptor(BASE/'BUILD_RECEIPT.json'),
                overlay=descriptor(D/'native.patch'),reservation_source=descriptor(D/'reservations.hpp'),
                effective_sources=[descriptor(dest/n) for n in sources],steps=steps,
                binary=descriptor(dest/'p3_continuous_session'),shim=base['shim'],hardware_accessed=False,rf_operations=0))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=D/'native',help='fresh build directory')
    build(parser.parse_args().output.resolve())
