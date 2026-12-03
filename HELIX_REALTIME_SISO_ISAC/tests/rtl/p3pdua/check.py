"""Verify the divider, two gain banks and IQ output. Reuse the frozen detector model."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from unittest.mock import patch

from model import HISTORY, SUB, encode, np, ratio_codes, signed
import agc_dynamics as dyn
from pss_model import BUILD

TOOLS = Path('/home/lab609/Xilinx/Vivado/2022.2/bin')
CANDIDATE = SUB / 'src/rtl/p3pdua/automatic_gain_control_v1_0.v'
SRC = BUILD / 'ipshared/7a09/src'
OLD = SRC / CANDIDATE.name
DIV = next((SUB.parent/'research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/candidate/project').glob(
    '*/*.gen/sources_1/bd/design_1/ip/design_1_automatic_gain_contr_0_0/src/div_gen_0/sim/div_gen_0.vhd'))


def sha(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(path.read_bytes()).hexdigest()


def sim(wd, tool, *args):
    cpu = sorted(os.sched_getaffinity(0))[int(os.environ.get('P3_SIM_CPU_INDEX', '0')) % len(os.sched_getaffinity(0))]
    with (wd / (tool + '.stdout')).open('a') as log:
        subprocess.run(['nice','-n','10','taskset','-c',str(cpu),TOOLS / tool,*args],
                       cwd=wd,stdout=log,stderr=subprocess.STDOUT,check=True)


def divider(wd):
    alias = wd / 'agc_vendor_div.vhd'
    alias.write_text(re.sub(r'\bdiv_gen_0\b','agc_vendor_div',DIV.read_text()))
    sim(wd,'xvhdl','--2008',alias)


def unit(out):
    qcodes = [0,1,2,2022,2047,2048,2049,2176,4070,4096,4097,8192,32767,2047,1,0]
    stim = np.loadtxt(HISTORY/'AGC_RTL_STIM.txt',dtype=np.int64)
    rows=[]
    for name,rtl in [('parent', OLD),('candidate', CANDIDATE)]:
        wd=Path(tempfile.mkdtemp(prefix='p3pdua-unit-'))
        # Boundary blocks precede the event-lock fixture, while lock is still clear.
        blocks=np.concatenate([np.tile([256,0,-512,300,0,0,0x80000000|q],(180,1)) for q in qcodes])
        data=np.vstack([blocks,stim])
        np.savetxt(wd/'stim.txt',data,fmt='%d')
        divider(wd)
        sim(wd,'xvlog','--sv',SRC/'agc.v',SRC/'agc_S00_AXI.v',rtl,HISTORY/'agc_tb.sv')
        sim(wd,'xelab','work.agc_tb','--mt','off','-L','div_gen_v5_1_19','-s','dut')
        (wd/'run.tcl').write_text('run all\nquit\n')
        sim(wd,'xsim','dut','-tclbatch','run.tcl')
        assert 'AGC_TRACE_DONE' in (wd/'xsim.log').read_text()
        values=np.array([[int(t,16) if not re.search('[xz]',t,re.I) else -2**31 for t in l.split()[1:]]
                         for l in (wd/'trace.txt').read_text().splitlines()],dtype=np.int64)
        _,raw,b0,b1,lock,yi,yq=values.T
        b0,b1=signed(b0,12),signed(b1,12)
        fn=encode if name=='candidate' else lambda x:signed(np.where(((x>>8)&32767)>8,2048,x&4095),12)
        cases=[]
        for i,q in enumerate(qcodes):
            sl=slice(i*180+110,(i+1)*180)
            assert np.all(raw[sl]==q) and np.all(b0[sl]==fn(np.array(q))) and np.all(b1[sl]==b0[sl])
            cases.append(dict(q8=q,gain=int(b0[sl][0]),stable_clocks=len(b0[sl])))
        j=np.arange(150,len(data)-1)
        assert np.array_equal(b0[j+1],np.where((lock[j]==0)|(data[j,4]==1),fn(raw[j]),b0[j]))
        assert np.array_equal(b1[j+1],np.where((lock[j]==0)|(data[j,5]==1),b0[j],b1[j]))
        for col,y in [([0,2],yi),([1,3],yq)]:
            v=np.where((data[j,6]>>31)[:,None],(data[j][:,col]*b1[j,None])>>8,data[j][:,col])
            assert np.array_equal(y[j+1],(v[:,0]&65535)|((v[:,1]&65535)<<16))
        z=(stim[:,[0,2]]+1j*stim[:,[1,3]]).ravel()
        q,_=(ratio_codes if name=='candidate' else dyn.ratio_codes)(z,800)
        assert np.array_equal(fn(raw[len(blocks)+150:]),q[150:])
        rows.append(dict(image=name,rtl_sha256=sha(rtl),stim_sha256=sha(wd/'stim.txt'),trace_sha256=sha(wd/'trace.txt'),
                         bank_and_output_cycles=len(j),dynamic_model_cycles=len(q)-150,cases=cases,work=str(wd),status='PASS'))
    (out/'UNIT.json').write_text(json.dumps(rows,indent=2)+'\n')


def closed(out):
    h=np.load(HISTORY/'FRONT_KERNEL.npy')
    runs={}
    for name,fn in [('parent',dyn.ratio_codes),('candidate',ratio_codes)]:
        with patch.object(dyn,'ratio_codes',fn):
            r=dyn.one(h,2,85,15,800,False,.18,False,16)
        runs[name]=r
    (out/'CLOSED_MODEL.json').write_text(json.dumps(runs,indent=2)+'\n')
    assert runs['parent']['windows']==0 and runs['candidate']['windows']==runs['candidate']['total_markers']==16
    assert all(s['g_range'][0]>0 and not s['wrap_fraction'] for s in runs['candidate']['slots'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['unit','closed'])
    p.add_argument('output',type=Path)
    args=p.parse_args()
    (unit if args.mode=='unit' else closed)(args.output)
