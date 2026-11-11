#!/usr/bin/env python3
"""Execute the five compiled offline snapshots after sandbox startup failure."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE=Path(__file__).resolve().parent
XSIM='/home/lab609/Xilinx/Vivado/2022.2/bin/xsim'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def save(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2);f.write('\n')


def run(arm):
    assert not any((arm/f).exists() for f in ('udp.csv','rf.csv','upsample.csv','ofdm.csv','receipts/simulation.txt'))
    identity=json.loads((arm/'SOURCE_IDENTITY.json').read_text())
    for rel,pin in identity['inputs'].items():assert sha(arm/rel)==pin,rel
    work=arm/'project/tx_prefix.sim/sim_1/behav/xsim'
    assert 'Built simulation snapshot prefix_tb_behav' in (work/'elaborate.log').read_text()
    argv=[XSIM,'prefix_tb_behav','-tclbatch',str(arm/'inputs/run_all.tcl'),'-log','xsim_host_001.log']
    start=time.time()
    snap=work/'xsim.dir/prefix_tb_behav/xsimk'
    with (arm/'logs/host_run_001.log').open('x') as f:
        p=subprocess.Popen(argv,cwd=work,stdout=f,stderr=subprocess.STDOUT)
        save(arm/'receipts/host_started_001.json',dict(pid=p.pid,argv=argv,cwd=str(work),started_unix=start,
             compiled_kernel=dict(path=str(snap),sha256=sha(snap)),source_identity_sha256=sha(arm/'SOURCE_IDENTITY.json')))
        print(str(arm.relative_to(HERE)),p.pid,flush=True)
        rc=p.wait()
    result=dict(returncode=rc,seconds=time.time()-start,pid=p.pid,
                simulation_receipt=(arm/'receipts/simulation.txt').exists())
    save(arm/'receipts/host_process_001.json',result)
    print(str(arm.relative_to(HERE)),result,flush=True)
    return str(arm.relative_to(HERE)),result


if __name__=='__main__':
    arms=[HERE/'original/runs/S3']+[HERE/'fixed/runs'/n for n in ('S0','S1','S2','S3')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:results=dict(pool.map(run,arms))
    save(HERE/'HOST_PROCESS_SUMMARY.json',results)
    assert all(v['returncode']==0 and v['simulation_receipt'] for v in results.values()),results
