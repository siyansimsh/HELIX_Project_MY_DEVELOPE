"""Read back registered RF-window events over the production P3+ AXI CSR."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
src = here.parents[2]/'src/rtl/p3plus'
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=False)
work = Path(tempfile.mkdtemp(prefix='claude-p3p-rx-'))
tools = Path('/home/lab609/Xilinx/Vivado/2022.2/bin')
(work/'run.tcl').write_text('run all\nquit\n')
steps = [
    [tools/'xvhdl', '--2008', src/'SSB_AXI_LITE.vhd', src/'TxUpsampleIFS_AXI_LITE.vhd'],
    [tools/'xvlog', '--sv', src/'telemetry.sv', src/'stamp_from_trigger.sv', here/'csr_tb.sv', tools.parent/'data/verilog/src/glbl.v'],
    [tools/'xelab', '--relax', '--mt', 'off', '--debug', 'off', '-L', 'xpm', '-L', 'unisims_ver',
     'work.csr_tb', 'work.glbl', '--snapshot', 'rx_csr'],
    [tools/'xsim', 'rx_csr', '-tclbatch', work/'run.tcl']]
with (out/'xsim.log').open('w') as log:
    for cmd in steps:
        subprocess.run(['nice','-n','10','taskset','-c',str(max(os.sched_getaffinity(0))),*cmd],
                       cwd=work, check=True, stdout=log, stderr=subprocess.STDOUT)
lines = (out/'xsim.log').read_text().splitlines()
verdict = [s for s in lines if s.startswith('P1_CSR_PASS')]
if len(verdict)!=1 or any('Fatal:' in x or 'remains a black box' in x for x in lines):
    raise RuntimeError('RF timestamp or CSR scoreboard failed')
(out/'RECEIPT.json').write_text(json.dumps(dict(status='PASS',result=verdict[0]),indent=2)+'\n')
