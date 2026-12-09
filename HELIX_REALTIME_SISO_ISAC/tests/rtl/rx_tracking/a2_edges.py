"""Drive the actual packetizer and stamp FIFO from the frozen 130-case inputs."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import tempfile
from boundary_capture import HERE, SUB, rx
from compare_boundary import observed, scenarios
from compare_models import T
from compare_witness import make_extra
from guard32 import FIFO_RTL, dump, rows, sha

PRIOR = SUB/"results/rx_tracking_boundary_003"
RTL = SUB/"src/rtl/rx_tracking"


def cases():
    cdc = json.loads((PRIOR/"cdc_002/RECEIPT.json").read_bytes())["rows"]
    matrix = []
    for v in scenarios():
        for skew in (-1, 0, 1):
            s, _, f, _ = observed(cdc, v["n"], skew)
            off = s if v.get("physical_origin") else 0
            real = [x+off for x in v["real_centers"]]
            matrix.append(dict(name=v["name"], skew=skew, source=s, end=s+v["n"]*T, fall=f, phase=(v["phase"]+off)%8,
                               real=real, candidates=[x+off for x in v["candidates"]],
                               controls=[(t+off,e,r) for t,e,r in v["controls"]],
                               bad=real[1:2] if v["name"]=="unaligned_IQ_at_middle" else []))
    for skew in (-1,0,1):
        s,_,f,_=observed(cdc,2,skew)
        for d in (-16,-4,-1):
            v=make_extra("late_C_after_fall_"+str(d),s,d)
            matrix.append(dict(name=v["name"],skew=skew,source=s,end=s+2*T,fall=f,phase=v["phase"],
                               real=v["real_centers"],candidates=v["candidates"],controls=[],bad=[]))
        matrix.append(dict(name="unannounced_TX_abort",skew=skew,source=s,end=s+2*T,fall=f,phase=0,
                           real=[0,T],candidates=[0,T],controls=[],bad=[]))
    s,_,f,_=observed(cdc,2,1)
    v=make_extra("new_role_before_close",s,-16)
    matrix.append(dict(name="new_role_before_close",skew=1,source=s,end=s+2*T,fall=f,phase=v["phase"],
                       real=v["real_centers"],candidates=v["candidates"],controls=[(f+2,0,1),(f+3,1,1)],bad=[],
                       next_rise=f+2))
    prior=json.loads((PRIOR/"tail_witness/RECEIPT.json").read_bytes())["rows"]
    assert [(r["case"],r["skew"],r["gate_fall"]) for r in prior]==[(v["name"],v["skew"],v["fall"]) for v in matrix]
    return matrix


def golden(matrix):
    with (PRIOR/"tail_witness/POP.tsv").open() as f:
        archive=list(csv.DictReader(f,delimiter="\t"))
    expected=[]; changed=[]
    for i,v in enumerate(matrix):
        entries=[(int(r["tx_ordinal"]),int(r["logical"])) for r in archive if (r["case"],int(r["skew"]))==(v["name"],v["skew"])]
        for ordinal,m in entries:
            assert v["source"]<=m<v["end"] and (m-v["source"])//T==ordinal and m==v["real"][ordinal]
            if m+32<v["fall"]:
                expected.append((i,ordinal,m))
            else:
                changed.append((i,v["name"],v["skew"],ordinal,m,v["fall"]))
    assert len(matrix)==130 and len(archive)==1048 and len(expected)==1039 and len(changed)==9
    return expected,changed


def stimulus(work, matrix):
    with (work/"cases.txt").open("x") as f:
        print(len(matrix),file=f)
        for v in matrix:
            print(v["fall"],v["phase"],v.get("next_rise",-1),len(v["candidates"]),len(v["controls"]),len(v["bad"]),file=f)
            for t in v["candidates"]: print(t,file=f)
            for control in v["controls"]: print(*control,file=f)
            for t in v["bad"]: print(t,file=f)


def main():
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);p.add_argument("--start",type=int,default=0)
    p.add_argument("--end",type=int,default=130);a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    matrix=cases();expected,changed=golden(matrix)
    subset=matrix[a.start:a.end]
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-a2-edges-"))
    (out/"work.txt").write_text(str(work)+"\n")
    stimulus(work,subset);shutil.copyfile(work/"cases.txt",out/"cases.txt")
    tb=HERE/"a2_edges_tb.sv"; mem=rx.MODEL/"ip_generated/PACKET_SYNC_MEM/sim/PACKET_SYNC_MEM.v"
    rtl=[RTL/"a2_tracker.vhd",RTL/"a2_packet_sync.vhd"]
    rx.sim(work,"xvhdl","--2008",*rtl)
    rx.sim(work,"xvlog","--sv",mem,*FIFO_RTL,tb,rx.TOOLS.parent/"data/verilog/src/glbl.v")
    rx.sim(work,"xelab","work.a2_edges_tb","work.glbl","--mt","off","--timescale","1ns/1ps","--relax",
           "-L","blk_mem_gen_v8_4_5","-L","unisims_ver","-L","xpm","-L","secureip","-s","edges")
    (work/"run.tcl").write_text("run all\nquit\n")
    rx.sim(work,"xsim","edges","-tclbatch","run.tcl")
    for name in ("xvhdl","xvlog","xelab","xsim"):
        shutil.copyfile(work/(name+".stdout"),out/(name+".stdout"))
    log=(out/"xsim.stdout").read_text();actual=[]
    closed=rows(log,"CLOSED");pops=rows(log,"POP")
    assert "A2_EDGES_END" in log and len(closed)==len(subset)
    for j,v in enumerate(subset):
        origin=closed[j]["origin"]
        for r in [item for item in pops if item["id"]==j]:
            # Numerically the stamp of the opening registered on edge P is P.
            # origin is the timer's previous_edge sampled before case tick 0.
            m=r["tick"]-origin-1-32
            actual.append((j+a.start,(m-v["source"])//T,m))
    seqs=[r["seq"] for r in pops]; assert seqs==list(range(1,len(seqs)+1))
    target=[line for line in expected if a.start<=line[0]<a.end]
    mismatch=[dict(id=j,name=matrix[j]["name"],skew=matrix[j]["skew"],expected=[x[1:] for x in target if x[0]==j],
                   actual=[x[1:] for x in actual if x[0]==j]) for j in range(a.start,a.end)
              if [x for x in actual if x[0]==j]!=[x for x in target if x[0]==j]]
    with (out/"POP.tsv").open("x") as f:
        print("case_id\tcase\tskew\tordinal\tcenter\tseq\tphysical_tick",file=f)
        for (j,ord_,m),r in zip(actual,pops):
            print(j,matrix[j]["name"],matrix[j]["skew"],ord_,m,r["seq"],r["tick"],sep="\t",file=f)
    receipt=dict(status="FAIL" if mismatch else "PASS", trials=len(subset), start=a.start,end=a.end, physical_pops=len(pops),
        mismatch=mismatch,approved_rule="same envelope high through M+32", old_tail_differences=changed,
        sha256={str(x):sha(x) for x in [*rtl,tb,mem,*FIFO_RTL,PRIOR/"tail_witness/POP.tsv",out/"cases.txt",out/"xsim.stdout"]})
    dump(out/"RECEIPT.json",receipt); print(receipt["status"],len(subset),len(pops),mismatch[:1],flush=True)
    if mismatch: raise SystemExit(1)


if __name__=="__main__":
    main()
