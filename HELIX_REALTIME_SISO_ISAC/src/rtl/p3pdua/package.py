"""Package only a closed P3PDUA route and compare all four sections to P3PDU."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess

HERE=Path(__file__).resolve().parent
SUB=HERE.parents[2]
spec=importlib.util.spec_from_file_location('ups_package',HERE.parent/'p3pdu/package.py')
parent=importlib.util.module_from_spec(spec)
spec.loader.exec_module(parent)
sha=parent.p31.sha
PARENT_SHA='4b759bd182f5724ed9f1c83a04c1d7bb5f5cb8db5f5da38c2141e8f6894ec959'


def resources(path):
    t=path.read_text()
    labels=('CLB LUTs','CLB Registers','Block RAM Tile','URAM','DSPs')
    return {k:float(re.search(r'^\| '+k+r'\s*\|\s*([\d.]+)',t,re.M)[1]) for k in labels}


def route(out,ref):
    txt=(out/'route_timing.rpt').read_text()
    f=re.search(r'WNS\(ns\).*?\n\s*-+[^\n]*\n([^\n]+)',txt,re.S)[1].split()
    keys=['wns','tns','setup_failing','setup_total','whs','ths','hold_failing','hold_total','wpws','tpws','pw_failing','pw_total']
    timing=dict(zip(keys,map(float,f),strict=True))
    util=resources(out/'util.rpt')
    old=resources(ref/'util.rpt')
    status=(out/'route_status.rpt').read_text()
    counts={k:int(re.search(r'# of '+k+r'\.+\s*:\s*(\d+)\s*:',status)[1])
            for k in ('routable nets','fully routed nets','nets with routing errors')}
    reuse=[l for l in (out/'reuse.rpt').read_text().splitlines() if re.match(r'^\| (Cells|Nets) +\|',l)]
    assert len(reuse)==2
    paths={}
    for fname in ('worst_setup','worst_hold'):
        lines=(out/(fname+'.rpt')).read_text().splitlines()
        paths[fname]=[l.strip() for l in lines if re.match(r'^\s*(STARTPOINT_PIN|ENDPOINT_PIN|SOURCE_CLOCK|DESTINATION_CLOCK|PATH_GROUP|SLACK)\s',l)]
    return dict(timing_ns=timing,route=counts,paths=paths,reuse= reuse,resources=util,
                resources_delta={k:util[k]-old[k] for k in util},
                closed=min(timing['wns'],timing['whs'])>=0 and timing['tns']==timing['ths']==0 and
                       counts['routable nets']==counts['fully routed nets'] and counts['nets with routing errors']==0)


def main(out):
    ref=SUB/'results/p3pdu_build_001'
    evidence=route(out,ref)
    (out/'ROUTE.json').write_text(json.dumps(evidence,indent=2)+'\n')
    if not evidence['closed']:raise SystemExit('timing or routing failed')
    old=ref/'BOOT_P3PDU.bin'
    assert sha(old)==PARENT_SHA
    bit=out/'p3pdua.bit'
    bif=out/'p3pdua.bif'
    source=(ref/'p3pdu.bif').read_text()
    assert source.count(str(ref/'p3pdu.bit'))==1
    bif.write_text(source.replace(str(ref/'p3pdu.bit'),str(bit)))
    boot=out/'BOOT_P3PDUA.bin'
    if boot.exists():raise FileExistsError(boot)
    subprocess.run([parent.p31.BOOTGEN,'-arch','zynqmp','-image',bif,'-o',boot],cwd=out,check=True)
    before=parent.partitions(old,out)
    after=parent.partitions(boot,out)
    parts={}
    for k,b in after.items():
        equal=b==before[k]
        assert equal==(k!='PL'),k
        parts[k]=dict(bytes=len(b),equal_parent=equal,sha256=hashlib.sha256(b).hexdigest(),
                      parent_sha256=hashlib.sha256(before[k]).hexdigest())
    _,raw=parent.bits.parse_bit(bit.read_bytes())
    assert len(raw)==len(after['PL']) and all(after['PL'][j::4]==raw[3-j::4] for j in range(4))
    paths=[old,boot,bif,bit,out/'p3pdua_routed.dcp',ref/'p3pdu_routed.dcp',ref/'p3p_linked.dcp',
           out/'design_1_automatic_gain_contr_0_0.dcp',HERE/'automatic_gain_control_v1_0.v',out/'ROUTE.json']
    result=dict(status='PACKAGED_OFFLINE',parent='P3PDU',parts=parts,hashes={p.name:sha(p) for p in paths})
    (out/'BOOT_MANIFEST.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['hashes'][boot.name])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    main(p.parse_args().out.resolve())
