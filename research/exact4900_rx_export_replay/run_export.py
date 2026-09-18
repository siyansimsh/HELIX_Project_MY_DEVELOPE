#!/usr/bin/env python3
"""Fresh, isolated actual-IP export replay. No synthesis or hardware calls."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
VIVADO = Path('/home/lab609/Xilinx/Vivado/2022.2/bin/vivado')
IPS = {
    'fifo_0': 'fpga/IP_REPO/rx_controlled_buffer_1_0/src/fifo_0/fifo_0.xci',
    'fifo_CCD': 'fpga/IP_REPO/stream_manager_1_0/src/fifo_CCD/fifo_CCD.xci',
    'axis_register_slice_0': 'fpga/IP_REPO/stream_manager_1_0/src/axis_register_slice_0/axis_register_slice_0.xci',
}
SOURCES = [
    'fpga/IP_REPO/rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0.v',
    'fpga/IP_REPO/rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0_S00_AXI.v',
    'fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_top.v',
    'fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_v1_0_S00_AXI.v',
    'fpga/IP_REPO/stream_manager_1_0/hdl/packet_fragmentation.v',
    'fpga/IP_REPO/stream_manager_1_0/hdl/vt_single_sync.vhd',
]
PROTECTED = SOURCES + list(IPS.values()) + [
    'fpga/HELIX.tcl', 'arm_baremetal_app/rx_driver.c',
    'lib/radio_control.cpp', 'lib/streamer.cpp',
    'fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/packet_sync.vhd',
    'results/operator_campaigns/exact4900_campaign_a_retest_01/manifest.json',
    'results/operator_campaigns/exact4900_campaign_a_retest_01/REPORT.md',
    'results/operator_campaigns/exact4900_campaign_a_retest_01/transport/Packet_0_transport.json',
]

def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def save(p,v):
    Path(p).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')

def snapshot():
    return {s:digest(REPO/s) for s in PROTECTED}

def prepare_arm(root,fixture,arm,cycle):
    p=root/arm
    for d in ['inputs/src','inputs/ip','reports','logs','trace','receipts','manifest']:
        (p/d).mkdir(parents=True,exist_ok=False)
    for src in SOURCES: shutil.copy2(REPO/src,p/'inputs/src'/Path(src).name)
    for name,src in IPS.items():
        ipdir=p/'inputs/ip'/name
        ipdir.mkdir()
        obj=json.loads((REPO/src).read_text())
        obj['ip_inst']['gen_directory']=str(p/'generated'/name)
        params=obj['ip_inst']['parameters']
        params['runtime_parameters']['OUTPUTDIR'][0]['value']=str(p/'generated'/name)
        # Only standalone project/generation metadata may differ.
        params['project_parameters']['BASE_BOARD_PART'][0]['value']=''
        save(ipdir/(name+'.xci'),obj)
    for name in ['export_tb.sv','simulate_export.tcl','create_rx_route.tcl']:
        shutil.copy2(HERE/name,p/'inputs'/name)
    defines={
        'INPUT_PATH':fixture/'grid_cycles.txt',
        'TRACE_PATH':p/'trace/stages.csv',
        'STATE_PATH':p/'trace/state.csv',
        'RECEIPT_PATH':p/'receipts/simulation.txt',
    }
    (p/'inputs/run_config.vh').write_text('\n'.join(
        f'`define {key} "{value}"' for key,value in defines.items())+
        f'\n`define ARM_CYCLE {cycle}\n')
    cmd=[str(VIVADO),'-mode','batch','-nojournal','-log',str(p/'logs/vivado.log'),
         '-source',str(p/'inputs/simulate_export.tcl'),'-tclargs',str(p)]
    save(p/'manifest/command.json',dict(argv=cmd,cwd=str(p),arm_cycle=cycle,
        fixed_register_slice=0,nominal_rf_period_ps=4069,udp_period_ps=6400,
        ctrl_period_ps=10000,output_ready=1,scope='source-level actual IP; not deployed-image equivalence'))
    return p,cmd

def execute(p,cmd):
    start=time.time()
    with (p/'logs/outer.log').open('w') as f:
        proc=subprocess.Popen(cmd,cwd=p,stdout=f,stderr=subprocess.STDOUT)
        save(p/'receipts/process_started.json',dict(pid=proc.pid,started_unix=start,argv=cmd))
        print(f'{p.name}: Vivado pid={proc.pid}',flush=True)
        code=proc.wait()
    result=dict(exit_code=code,pid=proc.pid,elapsed_seconds=time.time()-start,
                simulation_receipt=(p/'receipts/simulation.txt').exists())
    save(p/'receipts/process.json',result)
    return p.name,result

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('output')
    ap.add_argument('--fixture',required=True)
    args=ap.parse_args()
    root=Path(args.output).resolve(); fixture=Path(args.fixture).resolve()
    if root.exists(): raise RuntimeError('refuse existing output root')
    if HERE not in root.parents: raise RuntimeError('output must be in isolated research tree')
    if not (fixture/'grid_cycles.txt').is_file(): raise RuntimeError('missing fixture')
    root.mkdir(parents=True)
    before=snapshot(); save(root/'source_before.json',before)
    save(root/'runner_identity.json',dict(pid=os.getpid(),argv=sys.argv,
        runner_sha=digest(__file__),fixture_sha=digest(fixture/'grid_cycles.txt'),
        git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()))
    try:
        arms=[prepare_arm(root,fixture,'early',149842),prepare_arm(root,fixture,'late',360508)]
        outcomes={}
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            for name,result in pool.map(lambda spec:execute(*spec),arms):
                outcomes[name]=result
                print(name,json.dumps(result),flush=True)
        save(root/'process_summary.json',outcomes)
        assert all(v['exit_code']==0 and v['simulation_receipt'] for v in outcomes.values()),'simulation workflow incomplete'
    except Exception:
        save(root/'workflow_failure.json',dict(traceback=traceback.format_exc()))
        raise
    finally:
        after=snapshot(); save(root/'source_after.json',after)
        save(root/'source_preservation.json',dict(unchanged=before==after,checked=len(before)))
        if before!=after: raise RuntimeError('protected source/evidence drift')

if __name__=='__main__': main()
