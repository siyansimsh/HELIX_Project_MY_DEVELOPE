"""Drive actual AGC, detector, packet_sync and OFDM demod on the same RF clock."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import tempfile
import numpy as np
from check import BUILD, CANDIDATE, DIV, HISTORY, OLD, SRC, SUB, TOOLS, divider, sha, sim
from frontend_sensitivity import dac

TEST=Path(__file__).resolve().parent
R=SUB.parent/'research'
GEN=next((R/'HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/candidate/project').glob('*/*.gen/sources_1/bd/design_1'))
MODEL=R/'helix_tx_idle_rx_shadow/simulation/runs/idle_001/zero_idle/model'
OFDM=R/'HELIX_OFDM_LIVE_INPUT_REPLAY_001/replay_driver_smoke_001'
SLOT=123776


def compile_sim(wd, bench=TEST/'rx_tb.sv', top='rx_tb', *, extra_vhdl=(), extra_verilog=()):
    files=[]
    for p in (MODEL,OFDM):
        project=next(p.glob('project/*.sim/sim_1/behav/xsim'))
        config=next(project.glob('*_vhdl.prj'))
        for rel in re.findall(r'"([^"]+\.vhd)"',config.read_text()):
            name=Path(rel).name
            if name.lower().endswith(('_tb.vhd','_probe.vhd')) or name=='helix_rx6_shadow_chain.vhd':
                continue
            if 'snapshot/filter' in rel: src=GEN/'ipshared/f7d3/hdl'/name
            elif 'snapshot/ssb' in rel: src=BUILD/'ipshared/9ecb/src'/name
            elif '/inputs/src/' in rel: src=BUILD/'ipshared/981b/src'/name
            else: src=(project/rel).resolve()
            files.append(src)
        for mif in project.glob('*.mif'):
            shutil.copyfile(mif,wd/mif.name)
    files += [BUILD/'ipshared/9ecb/src/SSB_TOP_v3.vhd',TEST/'front.vhd', *extra_vhdl]
    sim(wd,'xvhdl','--2008',*files)
    divider(wd)
    old_alias=wd/'agc_parent.v'
    old_alias.write_text(re.sub(r'\bautomatic_gain_control_v1_0\b','agc_parent',OLD.read_text()))
    ver=[MODEL/'ip_generated/PACKET_SYNC_MEM/sim/PACKET_SYNC_MEM.v',
         *[OFDM/f'ip_generated/{s}/sim/{s}.v' for s in ('FFT_SHIFT_FIFO','FIFO_SYM_OFFSET')],
         SRC/'agc.v',SRC/'agc_S00_AXI.v',old_alias,CANDIDATE,HISTORY/'agc_tb.sv',
         *extra_verilog,bench,TOOLS.parent/'data/verilog/src/glbl.v']
    sim(wd,'xvlog','--sv',*ver)
    libs=('div_gen_v5_1_19','xbip_utils_v3_0_10','axi_utils_v2_0_6','fir_compiler_v7_2_18',
          'blk_mem_gen_v8_4_5','fifo_generator_v13_2_7','unisims_ver','unimacro_ver','secureip','xpm')
    sim(wd,'xelab','work.'+top,'work.glbl','--mt','off','--relax',
        *[arg for lib in libs for arg in ('-L',lib)],'-s','rx')
    assert 'remains a black box' not in (wd/'xelab.stdout').read_text()
    return {str(x):sha(x) for x in [*files,*ver,DIV,OLD]}


def stimulus(wd,n,nominal):
    x=dac()
    x*= (500 if nominal else 85)/np.sqrt(np.mean(np.abs(x)**2))
    rng=np.random.default_rng(2)
    def noise(length,level):
        return level/np.sqrt(2)*(rng.normal(size=length)+1j*rng.normal(size=length))
    def write(out,v):
        if nominal:
            v=v.copy()
            # Known out-of-band pilot at Nyquist keeps the estimator away from
            # clipping during the quiet part; rejected by the LOW decimator.
            v[::2]+=1400
            v[1::2]-=1400
        i=np.rint(v.real).astype('int16');q=np.rint(v.imag).astype('int16')
        np.stack((i[1::2],i[::2],q[1::2],q[::2]),axis=1).astype('>i2').tofile(out)
    idle=noise(65536,15)
    tail=int(round(.18*245760000))%32768
    with (wd/'adc.bin').open('wb') as out:
        write(out,np.r_[idle,idle[:2*tail]])
        for _ in range(n): write(out,x+noise(len(x),15))
        write(out,np.tile(idle,5))
    return (wd/'adc.bin').stat().st_size//8


def main():
    p=argparse.ArgumentParser()
    p.add_argument('output',type=Path)
    p.add_argument('name',choices=('legacy','candidate','normal16','normal64'))
    a=p.parse_args()
    wd=Path(tempfile.mkdtemp(prefix='p3pdua-rx-'+a.name+'-'))
    print(wd,flush=True)
    sources=compile_sim(wd)
    nominal=a.name.startswith('normal')
    n=64 if a.name=='normal64' else 16
    count=stimulus(wd,n,nominal)
    (wd/'run.tcl').write_text('run all\nquit\n')
    sim(wd,'xsim','rx','-tclbatch','run.tcl',*[x for kv in
         (f'OLD={int(a.name=="legacy")}',f'NOMINAL={int(nominal)}',f'N={n}',f'CLOCKS={count}') for x in ('-testplusarg',kv)])
    lines=(wd/'xsim.stdout').read_text()
    assert 'RX_PASS' in lines and 'Fatal:' not in lines, str(wd)
    m=re.search(r'RX_RESULT (.*)',lines)
    values={k:int(v) for k,v in (field.split('=') for field in m[1].split())}
    windows=[int(v) for v in (wd/'windows.txt').read_text().split()]
    frames=[]
    with (wd/'grid.hex').open() as inp:
        for j in range(values['raw_words']//12180):
            raw=bytes.fromhex(''.join(inp.readline().strip() for _ in range(12180)))
            assert len(raw)==97440
            frames.append(hashlib.sha256(raw).hexdigest())
    out=dict(status='PASS',scope='OFFLINE_XSIM',n=n,stim_sha256=sha(wd/'adc.bin'),
             adc_clocks=count,windows=windows,words_and_counts=values,raw_grid_word_order='I32 Q32 big endian',
             grid_sha256=frames,sources=sources,work=str(wd))
    (a.output/f'RX_{a.name}.json').write_text(json.dumps(out,indent=2)+'\n')

if __name__=='__main__':main()
