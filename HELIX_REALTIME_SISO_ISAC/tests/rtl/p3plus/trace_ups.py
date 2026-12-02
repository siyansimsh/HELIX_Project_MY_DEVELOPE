"""Record tagged half-word transfers at the actual UPS FIFO / vendor FIR boundary."""
import argparse
import hashlib
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile

here = Path(__file__).resolve().parent
project = here.parents[2]
hist = project/'results/tx_chain_019'
base = project.parent/'research/HELIX_P3_INTEGRATED_BUILD_20261110_001/src/TxUpsampleIFS_top.vhd'
tools = Path('/home/lab609/Xilinx/Vivado/2022.2/bin')
def recipe(phase):
    return json.loads((hist/phase/'COMMAND.json').read_text())['argv']

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',type=Path)
parser.add_argument('--words',type=int,choices=[128,256,512,15472],default=128)
parser.add_argument('--summarize',action='store_true',help='decode the existing VCD without rerunning XSim')
args=parser.parse_args()
out=args.output.resolve()
if not args.summarize:
    out.mkdir(exist_ok=False,parents=True)
    work=Path(tempfile.mkdtemp(prefix='helix-rd-ups-'))
    core = sorted(os.sched_getaffinity(0))[-2]
    def run(label,cmd):
        with (out/(label+'.log')).open('w') as log:
            subprocess.run(['nice','-n','10','taskset','-c',str(core),*cmd],cwd=work,stdout=log,stderr=subprocess.STDOUT,check=True)
    shutil.copyfile(hist/'work/FIR_UPSAMPLE_X8.mif',work/'FIR_UPSAMPLE_X8.mif')
    vhdl=recipe('vhdl_compile_helix_txref')
    vlog=recipe('rtl_compile_helix_txref')
    run('vhdl',[*vhdl[:vhdl.index(next(x for x in vhdl if x.endswith('.vhd')))],next(x for x in vhdl if x.endswith('/FIR_UPSAMPLE_X8.vhd')),base])
    run('fifo',[*vlog[:vlog.index(next(x for x in vlog if x.endswith('.v')))],next(x for x in vlog if x.endswith('/TxFIFOin.v'))])
    run('bench',[tools/'xvlog','--sv',here/'ups_handshake_tb.sv',tools.parent/'data/verilog/src/glbl.v'])
    cmd=recipe('elaborate')
    for key,val in [('2','off'),('work.tx_chain_tb','work.ups_handshake_tb'),('ps_data_sim','ups')]:
        cmd[cmd.index(key)]=val
    run('elab',cmd)
    signals='clk b1_validl b1_ready1 b1_ready2 b1_datal_re b1_tick_lbw b1_rd_en b0_empty b1_last b1_readpendingtrigger'.split()
    tcl=work/'trace.tcl'
    tcl.write_text('open_vcd {'+str(out/'trace.vcd')+'}\n'+''.join('log_vcd [get_objects /ups_handshake_tb/dut/'+sig+']\n' for sig in signals)+'run all\nclose_vcd\nquit\n')
    run('trace',[tools/'xsim','ups','-testplusarg',f'WORDS={args.words}','-tclbatch',tcl])
    if 'UPS_TRACE' not in (out/'trace.log').read_text() or not (out/'trace.vcd').is_file():
        raise RuntimeError('missing completed UPS diagnostic')

# Evaluate the setup values just before each active edge, before its VCD changes.
def analyze(path,words):
    names,values,changes={}, {}, {}
    transfers=0
    first_stall=first_violation=first_skip=None
    last_word=None
    held=None
    gaps=[]
    frame_counts=[0]*64
    time_ps=0
    in_data=False
    def edge():
        nonlocal transfers, first_stall, first_violation, first_skip, held, last_word
        sample=values.get('b1_datal_re')
        valid=values.get('b1_validl')==1
        ready=values.get('b1_ready1')==1 and values.get('b1_ready2')==1
        info=dict(t_ps=time_ps, valid=valid, ready=ready, sample=sample, fifo_pop=values.get('b1_rd_en'),
                  fifo_empty=values.get('b0_empty'), high_half=values.get('b1_tick_lbw'),
                  ready_i=values.get('b1_ready1'), ready_q=values.get('b1_ready2'))
        if held is not None and (not valid or sample!=held['sample']) and not first_violation:
            first_violation=dict(at=info,preceding_stall=held)
        held=info if valid and not ready else None
        if held and not first_stall:
            first_stall=held
        if valid and ready:
            expected=0 if last_word is None else last_word+1
            missing=(sample-expected+32768)%65536-32768
            absolute=expected+missing
            if missing:
                event=dict(t_ps=time_ps,first_missing=expected,observed=absolute,count=missing,frame=expected//(words*2)+1)
                gaps.append(event)
                if not first_skip:first_skip=event
            if absolute<64*words*2:frame_counts[absolute//(words*2)]+=1
            last_word=absolute
            transfers+=1
    def apply():
        if changes.get('clk')==1 and values.get('clk')==0:edge()
        values.update(changes)
        changes.clear()
    for line in path.open():
        line=line.strip()
        if line.startswith('$var'):
            _,_,_,symbol,name,*_=line.split()
            names[symbol]=name.lower()
        elif line.startswith('$enddefinitions'):
            in_data=True
        elif not in_data:
            continue
        elif line.startswith('#'):
            apply()
            time_ps=int(line[1:])
        elif line[:1] in ('0','1','x','z','b'):
            if line.startswith('b'):
                bits,symbol=line[1:].split()
            else:
                bits,symbol=line[0],line[1:]
            changes[names[symbol]]=int(bits,2) if set(bits)<=set('01') else None
    apply()
    return dict(words_per_frame=words,frames=64,expected_fir_samples=words*128,accepted_fir_samples=transfers,
                first_stall=first_stall,first_axis_violation=first_violation,first_skip=first_skip,
                accepted_per_frame=frame_counts,gaps=gaps)
receipt=analyze(out/'trace.vcd',args.words)
receipt['summary']=next(x for x in (out/'trace.log').read_text().splitlines() if x.startswith('UPS_TRACE'))
receipt['dut_sha256']=hashlib.sha256(base.read_bytes()).hexdigest()
receipt['vcd_sha256']=hashlib.sha256((out/'trace.vcd').read_bytes()).hexdigest()
(out/'UPS.json').write_text(json.dumps(receipt,indent=2)+'\n')
