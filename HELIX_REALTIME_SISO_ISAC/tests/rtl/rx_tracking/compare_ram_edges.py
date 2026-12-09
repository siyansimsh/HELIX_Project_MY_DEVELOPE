"""Measure four-address retiming on periodic, missing and unpaired actual RAM inputs."""
import argparse
from pathlib import Path
import shutil
import tempfile
from boundary_capture import HERE, rx
from guard32 import FIFO_RTL, dump, rows, sha


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path)
    out=p.parse_args().output;out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-ram-"));print(work,flush=True)
    packet=rx.BUILD/"ipshared/9ecb/src/packet_sync.vhd"
    mem=rx.MODEL/"ip_generated/PACKET_SYNC_MEM/sim/PACKET_SYNC_MEM.v"
    tb=HERE/"compare_ram_edges_tb.sv"
    rx.sim(work,"xvhdl","--2008",packet)
    rx.sim(work,"xvlog","--sv",mem,*FIFO_RTL,tb,rx.TOOLS.parent/"data/verilog/src/glbl.v")
    rx.sim(work,"xelab","work.compare_ram_edges_tb","work.glbl","--mt","off","--timescale","1ns/1ps","--relax",
           "-L","blk_mem_gen_v8_4_5","-L","unisims_ver","-L","secureip","-L","xpm","-s","ram_edges")
    assert "remains a black box" not in (work/"xelab.stdout").read_text()
    (work/"run.tcl").write_text("run all\nquit\n")
    rx.sim(work,"xsim","ram_edges","-tclbatch","run.tcl")
    for cmd in ("xvhdl","xvlog","xelab","xsim"):
        shutil.copyfile(work/(cmd+".stdout"),out/(cmd+".stdout"))
    log=(out/"xsim.stdout").read_text()
    assert "RAM_EDGE_END" in log and "Fatal:" not in log
    result=rows(log,"RAM_EDGE"); assert len(result)==7
    assert result[0]["seq"]==result[-1]["seq"]==1 and result[1]["seq"]==2
    assert any(r["diff"]>0 for r in result[2:5])
    dump(out/"RECEIPT.json",dict(status="PASS",scope="actual packet_sync/RAM and stamp FIFO, tagged dual IQ",
         meaning=["SENSE","COMM","missing I/Q advance","I advance without Q write","missing word at right edge",
                  "local reset in admitted payload","new common epoch after reset"],
         rows=result,first_words=[l for l in log.splitlines() if l.startswith("RAM_FIRST ")],
         sha256={str(x):sha(x) for x in [tb,packet,mem,*FIFO_RTL]},log_sha256=sha(out/"xsim.stdout")))
    print(result,flush=True)

if __name__=="__main__":
    main()
