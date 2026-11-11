#!/usr/bin/env python3
"""Run only prepared, isolated P3 behavioral simulation projects."""
from pathlib import Path
import concurrent.futures
import json
import subprocess
import time

HERE=Path(__file__).resolve().parent
VIVADO='/home/lab609/Xilinx/Vivado/2022.2/bin/vivado'


def save(p,obj):
    with p.open('x') as f:
        json.dump(obj,f,indent=2);f.write('\n')


def execute(arm):
    assert not (arm/'project').exists(), 'Refuse to overwrite a simulation attempt'
    argv=[VIVADO,'-mode','batch','-nojournal','-log',str(arm/'logs/vivado.log'),
          '-source',str(arm/'inputs/simulate_waveform.tcl'),'-tclargs',str(arm)]
    start=time.time()
    with (arm/'logs/outer.log').open('x') as f:
        p=subprocess.Popen(argv,cwd=arm,stdout=f,stderr=subprocess.STDOUT)
        save(arm/'receipts/process_started.json',dict(argv=argv,pid=p.pid,started_unix=start,cwd=str(arm)))
        print(str(arm.relative_to(HERE)),p.pid,flush=True)
        code=p.wait()
    result=dict(returncode=code,seconds=time.time()-start,pid=p.pid,
                simulation_receipt=(arm/'receipts/simulation.txt').exists())
    save(arm/'receipts/process.json',result)
    print(str(arm.relative_to(HERE)),result,flush=True)
    return str(arm.relative_to(HERE)),result


def main():
    arms=[HERE/'original/runs/S3']+[HERE/'fixed/runs'/n for n in ('S0','S1','S2','S3')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        results=dict(pool.map(execute,arms))
    save(HERE/'PROCESS_SUMMARY.json',results)
    assert all(r['returncode']==0 and r['simulation_receipt'] for r in results.values()),results


if __name__=='__main__':main()
