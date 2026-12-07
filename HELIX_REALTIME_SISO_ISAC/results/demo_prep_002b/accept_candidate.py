"""Serialize candidate verification after the V2 diagnostic sessions finish."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from benchmark import HERE,run

def invoke(script,*args):
    subprocess.run([sys.executable,'-B',HERE/script,*map(str,args)],check=True,
                   env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1'))

if __name__=='__main__':
    prerequisite=HERE/'bench/cpu_trace/condition.json'
    while not prerequisite.exists():
        for name in ('file','burst','session','io_trace','cpu_trace'):
            p=HERE/f'bench/{name}/condition.json'
            if p.exists() and json.loads(p.read_text())['exit']:raise RuntimeError(f'{name} diagnostic failed')
        time.sleep(2)
    invoke('sync_layout.py')
    invoke('metrics.py')
    run('candidate','v21','iocpu',30)
    invoke('validate.py',HERE/'bench/candidate/session',HERE/'CANDIDATE_CHECK.json')
    invoke('camera_test.py',HERE/'camera_test/session')
    invoke('replay.py','maps',HERE/'replay_maps')
    invoke('replay.py','jpeg',HERE/'replay_jpeg')
    invoke('metrics.py')
