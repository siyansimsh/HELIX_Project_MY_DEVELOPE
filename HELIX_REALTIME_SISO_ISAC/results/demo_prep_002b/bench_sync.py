"""Instrument the original native object; deferred sync policies are offline diagnostics only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

D=Path(__file__).resolve().parent
OLD=D.parent/'demo_prep_002'
sys.path.insert(0,str(OLD))
import demo

def build():
    dest=D/'bench_native'
    dest.mkdir(exist_ok=False)
    old=demo.load(OLD/'native_003/BUILD_RECEIPT.json')
    cmd=old['steps'][1]['command'][:]
    obj=dest/'sync_trace.o'
    subprocess.run(['g++','-O2','-DOFFLINE_SYNC_EXPERIMENT','-c',D/'sync_trace.cpp','-o',obj],check=True)
    cmd[2:2]=[str(obj),'-Wl,--wrap=fsync']
    cmd[-3]='-Wl,-Map='+str(dest/'link.map')
    cmd[-1]=str(dest/'p3_continuous_session')
    subprocess.run(cmd,check=True)
    old.update(binary=demo.descriptor(Path(cmd[-1])),benchmark_only=True)
    demo.atomic_json(dest/'BUILD_RECEIPT.json',old)

if __name__=='__main__':
    if sys.argv[1:]==['build']:build()
    else:
        a=demo.parser().parse_args()
        if a.boot_dir or not a.jpeg: raise ValueError('fixture and localhost only')
        class TimedWorker(demo.RollingDecoderSession):
            def collect(self,*,wait=True):
                result=super().collect(wait=wait)
                if result is not None:
                    ordinal=self.acknowledged-1
                    product=self.slot_root(ordinal)/'analysis/split7_2x/PERSISTENT_EVENTS.json'
                    with (a.output/'worker_jobs.jsonl').open('a') as f:
                        f.write(json.dumps(dict(ordinal=ordinal,trace=demo.load(product)))+'\n')
                return result
        demo.RollingDecoderSession=TimedWorker
        demo.BUILD=D/'bench_native'
        os.environ['HELIX_TDM_SYNC_TRACE']=str(a.output/'native_sync.tsv')
        demo.run(a)
