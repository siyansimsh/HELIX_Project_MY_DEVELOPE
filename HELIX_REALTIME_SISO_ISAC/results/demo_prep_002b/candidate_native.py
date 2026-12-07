"""Build the V2.1 host from V2's verified compile/link inputs and a reviewable overlay."""
import shutil
import subprocess
import sys
from pathlib import Path

D=Path(__file__).resolve().parent;OLD=D.parent/'demo_prep_002/native_003'
sys.path.insert(0,str(D.parents[1]/'src'))
from helix_isac.storage import checked,descriptor,load,atomic_json

def build(dest):
    base=load(OLD/'BUILD_RECEIPT.json')
    for key in ('binary','shim','adapter_candidate','streamer_candidate','guard_candidate','boot_header','main',
                'drain_source','burst_source','tdm_source','tdm_files','burst_guard'):
        checked(base[key])
    for obj in base['linked_objects']:checked(obj)
    dest.mkdir(parents=True,exist_ok=False)
    for key in ('main','drain_source','burst_source','tdm_source'):
        src=checked(base[key]);shutil.copyfile(src,dest/src.name)
    subprocess.run(['patch','--batch','--fuzz=0','-p0','-i',D/'native.patch'],cwd=dest,check=True)
    commands=[list(x['command']) for x in base['steps'][:2]]
    commands[0][commands[0].index('-c')+1]=str(dest/'p3_session_main.cpp')
    commands[0][-1]=str(dest/'host.o')
    commands[1][1]=commands[0][-1]
    commands[1][2:2]=[str(dest/'sync.o'),'-Wl,--wrap=fsync']
    commands[1][-3]='-Wl,-Map='+str(dest/'link.map')
    commands[1][-1]=str(dest/'p3_continuous_session')
    commands.insert(0,['g++','-O2','-c',str(D/'sync_trace.cpp'),'-o',str(dest/'sync.o')])
    steps=[]
    for i,cmd in enumerate(commands):
        with (dest/f'build_{i}.log').open('x') as log:
            rc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT).returncode
        steps.append(dict(command=cmd,returncode=rc))
        if rc:raise RuntimeError(f'build failed: {dest}/build_{i}.log')
    atomic_json(dest/'BUILD_RECEIPT.json',dict(status='PASS',tdm_abi=2,iq_pack_abi=1,
        base=descriptor(OLD/'BUILD_RECEIPT.json'),inputs=base['linked_objects'],steps=steps,
        patch=descriptor(D/'native.patch'),trace=descriptor(D/'sync_trace.cpp'),binary=descriptor(dest/'p3_continuous_session'),
        shim=base['shim'],hardware_accessed=False,rf_operations=0))

if __name__=='__main__':build(D/'native')
