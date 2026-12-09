"""Observe data, local reset and RF-epoch behavior of the actual packet RAM and stamp FIFO."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from boundary_capture import HERE, SUB, rx
from guard32 import FIFO_RTL, rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    out=p.parse_args().output
    out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack32-packet-"))
    print(work,flush=True)
    packet=rx.BUILD/"ipshared/9ecb/src/packet_sync.vhd"
    ram=rx.MODEL/"ip_generated/PACKET_SYNC_MEM/sim/PACKET_SYNC_MEM.v"
    baseline=json.loads((SUB/"results/rx_tracking_boundary_001/rx1_recorded/CAPTURE.json").read_text())
    for path in (packet,ram):
        assert baseline["sources"][str(path)]==rx.sha(path)
    bench=HERE/"packet_lifecycle_tb.sv"
    rx.sim(work,"xvhdl","--2008",packet)
    rx.sim(work,"xvlog","--sv",ram,*FIFO_RTL,bench,rx.TOOLS.parent/"data/verilog/src/glbl.v")
    rx.sim(work,"xelab","work.packet_lifecycle_tb","work.glbl","--mt","off","--timescale","1ns/1ps",
           "--relax","-L","blk_mem_gen_v8_4_5","-L","unisims_ver","-L","secureip","-L","xpm","-s","packet")
    assert "remains a black box" not in (work/"xelab.stdout").read_text()
    (work/"run.tcl").write_text("run all\nquit\n")
    rx.sim(work,"xsim","packet","-tclbatch","run.tcl")
    for tool in ("xvhdl","xvlog","xelab","xsim"):
        shutil.copyfile(work/(tool+".stdout"),out/(tool+".stdout"))
    log=(out/"xsim.stdout").read_text()
    assert "PACKET_LIFECYCLE_END" in log and "Fatal:" not in log
    results=rows(log,"LIFECYCLE")
    assert [(r["opens"],r["full"],r["aborted"]) for r in results]==[
        (16,16,0),(2,2,0),(16,16,0),(1,1,0),(2,1,1),(2,2,0)]
    assert len(rows(log,"LAST_IQ"))==sum(r["full"] for r in results)
    assert all(r["after_fall"]>0 and r["lost"]==0 for r in results)
    aborted=rows(log,"ABORTED")
    assert len(aborted)==1 and aborted[0]["id"]==5 and 0<aborted[0]["words"]<15472
    doc=dict(result="PASS",scope="XSim: deployed packet_sync, block memory and stamp FIFO; tagged dual-IQ and C stimuli",
             inputs={str(path):rx.sha(path) for path in (packet,ram,*FIFO_RTL,bench)},
             ordering="All valid Q words checked for consecutive serial number within each actual window; I carries role twice",
             reset="RX enable blocks new requests. Packet soft reset asserted in flight; stamp epoch continuously released.",
             rows=results,truncated=aborted[0],log_sha256=rx.sha(out/"xsim.stdout"))
    (out/"RECEIPT.json").write_text(json.dumps(doc,indent=2)+"\n")
    print("lifecycle",[(r["opens"],r["full"]) for r in results])


if __name__=="__main__":
    main()
