"""Bounded localhost-only comparison, same HTTP file producer and full data-packet disk load."""
import argparse
from contextlib import ExitStack
import json
import multiprocessing as mp
import os
from pathlib import Path
import subprocess
import sys
import threading


D=Path(__file__).resolve().parent
OLD=D.parent/'demo_prep_002b'
V22=D.parent/'demo_prep_002c'
sys.path.insert(0,str(V22))
from system_state import snapshot
sys.path.insert(0,str(OLD))
from producer import send
from benchmark import mirror


def measure(label, version, frames, cpu_competitors=0):
    base=D/label
    base.mkdir(exist_ok=False)
    session=base/'session'
    inputs=sorted((D.parent/'demo_prep_002/mixed30_final/fixtures').glob('*.jpg'))[:frames]
    argv=[sys.executable,'-B',str((V22 if version=='22' else D)/'demo.py'),str(session),'--cycles',str(frames),
          '--windows','16','--max-seconds','840','--camera-wait','120']
    if version!='22':argv.extend(['--encoder-schedule',version])
    (base/'command.json').write_text(json.dumps(dict(argv=argv,openblas=os.environ.get('OPENBLAS_NUM_THREADS')),indent=2))
    with ExitStack() as stack:
        stop=mp.Event()
        writer=mp.Process(target=mirror,args=(base,stop,False,True))
        writer.start()
        def stop_io():
            stop.set()
            writer.join()
        stack.callback(stop_io)
        sampling=threading.Event()
        f=stack.enter_context((base/'conditions.jsonl').open('x',buffering=1))
        def sample():
            while True:
                f.write(json.dumps(snapshot())+'\n')
                if sampling.wait(1):break
        worker=threading.Thread(target=sample);worker.start()
        def end_sampling():sampling.set();worker.join()
        stack.callback(end_sampling)
        log=stack.enter_context((base/'process.log').open('x'))
        proc=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT)
        try:
            sent=send(session,inputs,True,.1)
            rc=proc.wait(timeout=900)
        finally:
            if proc.poll() is None:
                (session/'STOP_REQUEST.json').touch()
                proc.wait(timeout=70)
    if rc or sent!=frames or writer.exitcode:raise RuntimeError((label,rc,sent,writer.exitcode))
    term=json.loads((session/'TDM_RECEIPT.json').read_bytes())
    assert term['status']=='COMPLETE' and term['jpeg_frames']==term['crc_pass']==term['rd_maps']==frames
    assert term['partial_bursts']==0
    (base/'condition.json').write_text(json.dumps(dict(version=version,frames=frames,exit=rc,sent=sent,affinity=sorted(os.sched_getaffinity(0)),
                         cpu_competitors=cpu_competitors,load='archived data packet writes aligned to first IQ'),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('label');p.add_argument('version',choices=['22','overlap','stagger','stagger-sync']);p.add_argument('frames',type=int)
    a=p.parse_args();measure(a.label,a.version,a.frames)
