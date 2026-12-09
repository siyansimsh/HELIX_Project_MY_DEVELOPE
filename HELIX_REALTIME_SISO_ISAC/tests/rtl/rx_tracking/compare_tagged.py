"""Verify copy identity using independent TX-side tags in every physical RAM word."""
import argparse
import csv
from pathlib import Path
import shutil
import tempfile
from boundary_capture import HERE,rx
from compare_models import T,RxDescriptor,evaluate
from guard32 import FIFO_RTL,dump,rows,sha


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path)
    out=p.parse_args().output;out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-tags-"));print(work,flush=True)
    packet=rx.BUILD/"ipshared/9ecb/src/packet_sync.vhd";mem=rx.MODEL/"ip_generated/PACKET_SYNC_MEM/sim/PACKET_SYNC_MEM.v"
    tb=HERE/"compare_tagged_tb.sv";m0=1024+10392*8+1
    cases=[("SENSE",16,[0]),("COMM",2,[]),("SENSE",64,[0,27]),("COMM",2,[0])]
    expected=[]
    with (work/"tagged.txt").open("x") as file:
        print(len(cases),file=file)
        for role,n,missing in cases:
            centers=[m0+j*T for j in range(n)]
            # First detected C anchors the burst; alternate +/-32 thereafter.
            first=next(j for j in range(n) if j not in missing)
            cs=[m+(0 if j==first else 32 if j==n-1 or j%2 else -32) for j,m in enumerate(centers) if j not in missing]
            decisions=[evaluate(mode,1027,1024+n*T+4,cs,m0%8,desc=RxDescriptor(1028,n,1))[0] for mode in ("A1","A2")]
            print(n,81 if role=="SENSE" else 194,m0,*[len(d) for d in decisions],file=file)
            for group in decisions:
                for _,physical in group: print(physical,file=file)
            expected.append([[(m-m0)//T for m,_ in group] for group in decisions])
    rx.sim(work,"xvhdl","--2008",packet)
    rx.sim(work,"xvlog","--sv",mem,*FIFO_RTL,tb,rx.TOOLS.parent/"data/verilog/src/glbl.v")
    rx.sim(work,"xelab","work.compare_tagged_tb","work.glbl","--mt","off","--timescale","1ns/1ps","--relax",
           "-L","blk_mem_gen_v8_4_5","-L","unisims_ver","-L","secureip","-L","xpm","-s","tags")
    (work/"run.tcl").write_text("run all\nquit\n")
    rx.sim(work,"xsim","tags","-tclbatch","run.tcl")
    for cmd in ("xvhdl","xvlog","xelab","xsim"): shutil.copyfile(work/(cmd+".stdout"),out/(cmd+".stdout"))
    log=(out/"xsim.stdout").read_text()
    assert "TAGGED_SLOT_END" in log and "Fatal:" not in log
    pops=rows(log,"TAG_POP")
    with (out/"IQ_SLOT_POP.tsv").open("x") as f:
        w=csv.DictWriter(f,fieldnames=list(pops[0]),delimiter="\t",lineterminator="\n")
        w.writeheader();w.writerows(pops)
    stats=[]
    for i,(role,n,missing) in enumerate(cases):
        for j,mode in enumerate(("A1","A2")):
            group=[r for r in pops if r["burst"]==i and r["lane"]==j]
            assert [r["tx_ordinal"] for r in group]==expected[i][j]
            assert len({r["tick"]-r["opened"] for r in group})==1
            stats.append(dict(burst=i,role=role,N=n,missing_pss=missing,method=mode,ordinals=expected[i][j],
                              checked_words=sum(r["words"] for r in group)))
    dump(out/"RECEIPT.json",dict(status="PASS",scope="independent synthetic TX tag on every IQ word through actual packet RAM/FIFO",
         decision_source="Python proposal output, separately tested by causal SystemVerilog monitors in slot_identity",
         rows=stats,pops=len(pops),total_checked_words=sum(r["words"] for r in pops),slot_words=15472,
         log_sha256=sha(out/"xsim.stdout"),pop_sha256=sha(out/"IQ_SLOT_POP.tsv"),tb_sha256=sha(tb)))
    print(len(pops),sum(r["words"] for r in pops))

if __name__=="__main__":
    main()
