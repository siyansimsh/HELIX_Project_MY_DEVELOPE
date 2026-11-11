#!/usr/bin/env python3
"""Prepare/run the fixed P3 regression in a new research directory. No hardware API."""
import argparse
import concurrent.futures
import difflib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def extend_tail(root):
    source=root/'fixed/runs/S3';dest=root/'fixed_drain/runs/S3'
    shutil.copytree(source/'inputs',dest/'inputs')
    for name in ('logs','reports','receipts'):(dest/name).mkdir()
    for p in (dest/'inputs').rglob('*'):
        if p.is_file():p.write_text(p.read_text().replace(str(source),str(dest)))
    tb=dest/'inputs/prefix_tb.sv';old=tb.read_text()
    assert old.count('cycle==900000')==1
    new=old.replace('cycle==900000','cycle==1000000');tb.write_text(new)
    (dest/'inputs/final_tail_only.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='fixed_S3_original_stop',tofile='fixed_S3_extended_tail')))
    stimulus=json.loads((source/'STIMULUS.json').read_text())
    stimulus['stop_udp_cycle']=1000000
    stimulus['observation_tail_extension']=dict(original_stop_udp_cycle=900000,new_stop_udp_cycle=1000000,
        source_starts_payload_release_gaps_unchanged=True,reason='Final observation tail only; no new inputs or changed golden')
    (dest/'STIMULUS.json').write_text(json.dumps(stimulus,indent=2)+'\n')
    identity=json.loads((source/'SOURCE_IDENTITY.json').read_text());identity['parent']=str(source)
    identity['inputs']={str(p.relative_to(dest)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (dest/'inputs').rglob('*') if p.is_file()}
    (dest/'SOURCE_IDENTITY.json').write_text(json.dumps(identity,indent=2)+'\n')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--run',action='store_true',help='Compile, execute, and check the five offline model cases')
    args=parser.parse_args();out=args.output.resolve()
    if out.parent!=HERE.parent or out.exists():
        parser.error('output must be a NEW sibling directory under research; existing evidence is never overwritten')
    out.mkdir()
    for name in ('candidate','patches'):shutil.copytree(HERE/name,out/name)
    for name in ('src','rtl'):shutil.copytree(HERE/'original'/name,out/'original'/name)
    for name in ('prepare_runs.py','run_regression.py','run_compiled_host.py','analyze_regression.py','replay_offline.py'):
        shutil.copy2(HERE/name,out/name)
    (out/'receipts').mkdir()
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
    subprocess.run([sys.executable,str(out/'prepare_runs.py')],env=env,check=True)
    extend_tail(out)
    print('PREPARED:',out,flush=True)
    if not args.run:return
    spec=importlib.util.spec_from_file_location('fresh_p3_runner',out/'run_regression.py')
    runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
    arms=[out/'original/runs/S3']+[out/'fixed/runs'/n for n in ('S0','S1','S2')]+[out/'fixed_drain/runs/S3']
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:results=dict(pool.map(runner.execute,arms))
    runner.save(out/'PROCESS_SUMMARY.json',results)
    assert all(r['returncode']==0 and r['simulation_receipt'] for r in results.values()),results
    subprocess.run([sys.executable,str(out/'analyze_regression.py')],env=env,check=True)


if __name__=='__main__':main()
