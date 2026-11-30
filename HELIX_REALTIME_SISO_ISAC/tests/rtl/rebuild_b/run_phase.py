"""Exercise the exact packetizer synchronizer and rising edge process at 32 clock phases."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
sub = here.parents[2]
work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True, exist_ok=False)
tools = Path('/home/lab609/Xilinx/Vivado/2022.2/bin')
pkt = sub/'board/ip_repo/packetizer_sid1_1_0/src'
top = pkt/'packetizer_top_sid1.vhd'
vhdl = top.read_text()
inst = vhdl[vhdl.index('vt_single_sync_inst_3 :'):vhdl.index('vt_single_sync_gen1:')].strip()
edge = vhdl[vhdl.rindex('process(clk)'):vhdl.rindex('end Behavioral;')].strip()
assert edge.count("if (triggerIN_s = '1' and previous_state = '0')")==1 and inst.count('STAGES => 2')==1
wrapper = work/'row7_receiver.vhd'
wrapper.write_text("""library ieee;
use ieee.std_logic_1164.all;
entity row7_receiver is port(clk, triggerIN: in std_logic; start: out std_logic); end;
architecture extracted of row7_receiver is
signal previous_state,triggerIN_s: std_logic;
begin
""" + inst.replace(': vt_single_sync', ': entity work.vt_single_sync') + '\n' + edge + '\nend;\n')
hdl = sub/'board/ip_repo/stream_manager_sid1_1_1/hdl'
sources = [hdl/'side_info_transfer_issue.sv',sub/'board/rebuild_b/rtl/stream_manager_rx_owner.sv',here/'row7_phase_tb.sv']
commands = [('xvhdl',[pkt/'vt_single_sync.vhd',wrapper]),('xvlog',['-sv',*sources]),
            ('xelab',['row7_phase_tb','-s','snap','-mt','off','-timescale','1ps/1fs']),
            ('xsim',['snap','-R'])]
receipt = {'status':'INCOMPLETE', 'sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [top,pkt/'vt_single_sync.vhd',wrapper,*sources]}, 'steps':[]}
try:
    for name, args in commands:
        command = ['nice','-n','10',str(tools/name),*map(str,args)]
        with (work/(name+'.log')).open('x') as f:
            rc = subprocess.run(command,cwd=work,stdout=f,stderr=subprocess.STDOUT,timeout=300).returncode
        receipt['steps'].append({'command':command,'rc':rc})
        if rc: raise SystemExit(name+' failed')
    logs=(work/'xsim.log').read_text()
    if 'PASS_ROW7_PHASE32' not in logs or 'Fatal:' in logs: raise SystemExit('phase test failed')
    receipt['status']='PASS_ROW7_PHASE32'
    receipt['cases']=[l for l in logs.splitlines() if l.startswith('ROW7_PHASE ')]
finally:
    (work/'RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(receipt['status'])
