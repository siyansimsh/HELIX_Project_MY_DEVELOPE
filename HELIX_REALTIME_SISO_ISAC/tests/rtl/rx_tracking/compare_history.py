"""Probe the exact first backed IQ word after packet reset. No production RTL."""
import argparse
from pathlib import Path
import shutil
import tempfile
from boundary_capture import HERE,rx
from guard32 import FIFO_RTL,dump,rows,sha


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path)
    out=p.parse_args().output;out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-history-"));print(work,flush=True)
    packet=rx.BUILD/"ipshared/9ecb/src/packet_sync.vhd";mem=rx.MODEL/"ip_generated/PACKET_SYNC_MEM/sim/PACKET_SYNC_MEM.v"
    tb=HERE/"compare_history_tb.sv"
    rx.sim(work,"xvhdl","--2008",packet)
    rx.sim(work,"xvlog","--sv",mem,*FIFO_RTL,tb,rx.TOOLS.parent/"data/verilog/src/glbl.v")
    rx.sim(work,"xelab","work.compare_history_tb","work.glbl","--mt","off","--timescale","1ns/1ps","--relax",
           "-L","blk_mem_gen_v8_4_5","-L","unisims_ver","-L","secureip","-L","xpm","-s","history")
    (work/"run.tcl").write_text("run all\nquit\n")
    rx.sim(work,"xsim","history","-tclbatch","run.tcl")
    for name in ("xvhdl","xvlog","xelab","xsim"):
        shutil.copyfile(work/(name+".stdout"),out/(name+".stdout"))
    s=(out/"xsim.stdout").read_text()
    assert "HISTORY_END" in s and "Fatal:" not in s
    events=rows(s,"HISTORY");pops=rows(s,"HISTORY_POP")
    assert len(events)==8 and len(pops)==12
    dump(out/"RECEIPT.json",dict(status="PASS_WITH_CURRENT_EPOCH_IQ_HISTORY",
         stimulus="fill all BRAM addresses with SENSE tag 0x51; local reset; write COMM 0xc2; inject C",
         no_filter="wrong SENSE data admitted on COMM before first backed address",
         rows=events,pops=pops,log_sha256=sha(out/"xsim.stdout"),tb_sha256=sha(tb)))

if __name__=="__main__":
    main()
