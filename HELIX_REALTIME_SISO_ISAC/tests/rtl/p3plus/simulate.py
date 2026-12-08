"""Run the P1 CSR-to-DAC regression against the production P3+ RTL."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
SRC = PROJECT/'src/rtl/p3plus'
HIST = PROJECT/'results/tx_chain_019'
P3 = PROJECT.parent/'research/HELIX_P3_INTEGRATED_BUILD_20261110_001'
TOOLS = Path('/home/lab609/Xilinx/Vivado/2022.2/bin')
work = Path(tempfile.mkdtemp(prefix='claude-p3p-xsim-'))
parser=argparse.ArgumentParser()
parser.add_argument('output',type=Path)
mode=parser.add_mutually_exclusive_group()
mode.add_argument('--replay64',action='store_true')
mode.add_argument('--qualify',type=int,choices=[1,2,3,16,64])
mode.add_argument('--golden',action='store_true',help='capture the original known-good three-frame output')
mode.add_argument('--comm-index',type=Path,help='observe two copies of the same archived COMM waveform through the P3PDU transmitter')
parser.add_argument('--reference',type=Path,help='original three-frame reference receipt')
parser.add_argument('--capture-idle',type=int,help='also log physical DAC bus changes on invalid cycles and hold idle for this many RF clocks')
a=parser.parse_args()
if a.qualify and a.reference is None:
    parser.error('--qualify needs --reference')
if a.comm_index and a.reference:
    parser.error('a COMM observation has no independent frame101 DAC reference')
if a.capture_idle is not None and (not (a.qualify or a.comm_index) or not 512<=a.capture_idle<=248000):
    parser.error('--capture-idle requires a candidate run and 512..248000 post-burst clocks')
out = a.output.resolve()
out.mkdir(exist_ok=False, parents=True)
cpu = str(sorted(os.sched_getaffinity(0))[-3 if a.golden else -2 if a.qualify in (1,3,16) else -1])

def run(label, args):
    with (out/(label+'.log')).open('w') as log:
        subprocess.run(['nice','-n','10','taskset','-c',cpu,*args], cwd=work, stdout=log,
                       stderr=subprocess.STDOUT, check=True)

def recipe(label):
    return json.loads((HIST/label/'COMMAND.json').read_text())['argv']

fixture = PROJECT.parent/'research/HELIX_MP4_FAST_OPERATOR_PREP_20261105_001/package_47/application/waveforms/Waveform_0.bin'
long_test = a.replay64
frame101=long_test or a.qualify or a.golden
if frame101:
    fixture = PROJECT/'results/p3_replay_test_003/inputs/frame101_Waveform_0.bin'
expected_fixture_sha = '1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2' if frame101 else '46d6964f3c5c8a55a97f1662a8322bff4de6170b26d8b5e336d97b5d500a84b9'
if a.comm_index:
    index = json.loads(a.comm_index.read_text())
    burst = json.loads((a.comm_index.parent/'BURST.json').read_text())
    rows = index['rows']
    if (burst['role'], burst['status'], int(burst['replay_copies'])) != ('COMM','COMPLETE',2):
        raise ValueError('expected a complete two-window COMM burst')
    if len(rows) != 2 or rows[0]['tx_waveform'] != rows[1]['tx_waveform']:
        raise ValueError('the archived COMM windows must refer to the same TX waveform')
    fixture = Path(rows[0]['tx_waveform']['path'])
    expected_fixture_sha = rows[0]['tx_waveform']['sha256']
data = fixture.read_bytes()
if len(data)!=97440 or hashlib.sha256(data).hexdigest()!=expected_fixture_sha:
    raise ValueError('P3 input grid differs')
(work/'grid.hex').write_text(''.join(f'{v:016x}\n' for v, in struct.iter_unpack('<Q', data)))
shutil.copyfile(HIST/'work/FIR_UPSAMPLE_X8.mif', work/'FIR_UPSAMPLE_X8.mif')
vhdl = recipe('vhdl_compile_helix_txref')
for i, arg in enumerate(vhdl):
    if arg.endswith('/TxUpsampleIFS_top_observed.vhd'):
        vhdl[i] = (PROJECT/'src/rtl/p3pdu' if a.qualify or a.comm_index else P3/'src')/'TxUpsampleIFS_top.vhd'
    elif Path(arg).name in ('TxUpsampleIFS_AXI_LITE.vhd','TxUpsampleIFS_top_wrp.vhd'):
        vhdl[i] = SRC/Path(arg).name
run('vhdl',vhdl)
ver = [SRC/Path(x).name if Path(x).name in ('tx_buffer_top.v','p3_event_bridge.sv') else x
       for x in recipe('rtl_compile_helix_txref')]
run('verilog', [*ver, SRC/'telemetry.sv'])
run('bench',[TOOLS/'xvlog','--sv',HERE/'replay_tb.sv',TOOLS.parent/'data/verilog/src/glbl.v'])
elab = recipe('elaborate')
for src, dst in [('2','off'),('typical','off'),('work.tx_chain_tb','work.replay_tb'),('ps_data_sim','p3p_replay')]:
    elab[elab.index(src)] = dst
run('elab',elab)
if 'remains a black box' in (out/'elab.log').read_text():
    raise RuntimeError('unbound component in XSim')
(work/'run.tcl').write_text('run all\nquit\n')
plusargs = ['-testplusarg',f'QUALIFY={a.qualify or 3}'] if (a.qualify or a.golden) else []
if a.comm_index:
    plusargs = ['-testplusarg','QUALIFY=2']
if a.capture_idle is not None:
    plusargs += ['-testplusarg',f'CAPTURE_IDLE={a.capture_idle}']
run('run',[TOOLS/'xsim','p3p_replay','-tclbatch',work/'run.tcl', *(['-testplusarg','REPLAY64'] if long_test else plusargs)])
log = (out/'run.log').read_text()
if long_test:
    evidence = [l for l in log.splitlines() if l.startswith(('FIRST_', 'CP_END', 'DAC_END', 'LONG_END','Fatal:'))]
    complete = 'LONG_TRACE_COMPLETE' in log
    (out/'RECEIPT.json').write_text(json.dumps(dict(scope='RTL_XSIM_DAC_READY_HIGH', trace_complete=complete,
        fixture_sha256=hashlib.sha256(data).hexdigest(), evidence=evidence), indent=2)+'\n')
    sys.exit(0 if complete else 1)
if 'P1_TX_PASS' not in log or 'Fatal:' in log:
    raise RuntimeError('P1 full-chain scoreboard did not pass')
result=dict(status='PASS',evidence=[l for l in log.splitlines() if l.startswith('P1_')])
if a.qualify or a.golden or a.comm_index:
    n=2 if a.comm_index else a.qualify or 3
    words=123776
    oracle=None
    if a.qualify:
        ref=json.loads(a.reference.read_text())
        if ref['status']!='PASS' or ref['mode']!='P3PD_GOLDEN' or ref['fixture_sha256']!=hashlib.sha256(data).hexdigest():
            raise ValueError('wrong DAC reference')
        oracle=ref['dac_frame_sha256']
    hashes=[]
    reference_words=(Path(a.reference).parent/'dac_reference.bin').open('rb') if oracle else None
    captured_file=out/('dac_capture.bin' if a.comm_index else 'dac_reference.bin')
    golden_file=captured_file.open('xb') if a.golden or a.comm_index else None
    with (work/'dac.hex').open() as stream:
        for i in range(n):
            frame=bytes.fromhex(''.join(stream.readline().strip() for _ in range(words)))
            if len(frame)!=words*8: raise ValueError('truncated DAC frame')
            h=hashlib.sha256(frame).hexdigest()
            if oracle:
                which=min(i,2)
                reference_words.seek(which*words*8)
                if h!=oracle[which] or frame!=reference_words.read(words*8):
                    raise ValueError(f'DAC words differ in frame {i+1}')
            if golden_file: golden_file.write(frame)
            hashes.append(h)
        if stream.read(): raise ValueError('extra DAC beats')
    if golden_file: golden_file.close()
    if reference_words: reference_words.close()
    dut=next(Path(p) for p in vhdl if Path(p).name=='TxUpsampleIFS_top.vhd')
    result.update(mode='P3PDU' if oracle else 'P3PD_GOLDEN',n=n,dac_words=n*words,
                  dut_sha256=hashlib.sha256(dut.read_bytes()).hexdigest(),fixture_sha256=hashlib.sha256(data).hexdigest(),
                  dac_frame_sha256=hashes, golden_reference_sha256=hashlib.sha256(a.reference.read_bytes()).hexdigest() if oracle else None)
    if a.comm_index:
        result.update(mode='P3PDU_COMM_CAPTURE', archived_index=str(a.comm_index.resolve()),
                      archived_index_sha256=hashlib.sha256(a.comm_index.read_bytes()).hexdigest(),
                      dac_capture_sha256=hashlib.sha256(captured_file.read_bytes()).hexdigest())
    if a.golden and hashes[1]!=hashes[2]: raise ValueError('steady-state reference not periodic')
if a.capture_idle is not None:
    idle=out/'idle_bus.rle'
    shutil.copyfile(work/idle.name,idle)
    result.update(post_burst_clocks=a.capture_idle,idle_bus_sha256=hashlib.sha256(idle.read_bytes()).hexdigest())
(out/'RECEIPT.json').write_text(json.dumps(result,indent=2)+'\n')
