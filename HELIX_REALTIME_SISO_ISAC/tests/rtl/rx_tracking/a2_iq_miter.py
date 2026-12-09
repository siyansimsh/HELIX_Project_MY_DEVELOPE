"""Regenerate old IQ from the frozen M+5 POP schedule and compare each retained beat."""
import argparse
import shutil
import tempfile
from pathlib import Path

from a2_edges import PRIOR, RTL, cases, golden, stimulus
from boundary_capture import HERE, rx
from guard32 import FIFO_RTL, dump, rows, sha


def main():
    import csv
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);args=p.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-a2-iq-"));(out/"work.txt").write_text(str(work)+"\n")
    matrix=cases();target,drops=golden(matrix)
    stimulus(work,matrix)
    with (PRIOR/"tail_witness/POP.tsv").open() as f: old=list(csv.DictReader(f,delimiter="\t"))
    with (work/"expected.txt").open("x") as f:
        for i,v in enumerate(matrix):
            row=[r for r in old if (r["case"],int(r["skew"]))==(v["name"],v["skew"])]
            keep={(o,m) for j,o,m in target if j==i}
            print(len(row),file=f)
            for r in row:
                o,m=int(r["tx_ordinal"]),int(r["logical"])
                print(m+32,int((o,m) in keep),o,file=f)
    # Only the old unmodified RAM lane sees expected.txt. The production
    # candidate still receives only TX level, IQ, C, local, and epoch resets.
    base=HERE/"a2_edges_tb.sv"
    bench=work/"a2_iq_miter_tb.sv"
    text=base.read_text()
    insert=(HERE/"a2_iq_miter.svh").read_text()
    substitutions={
        "module a2_edges_tb;":"module a2_iq_miter_tb;",
        "  initial begin":insert+"\n  initial begin\n    exp_file=$fopen(\"expected.txt\",\"r\"); if(!exp_file) $fatal(1,\"reference file\");",
        "      cp=0;tp=0;":"      reference_case();\n      cp=0;tp=0;",
        "        di=t;dq=~di;":"        di=t;dq=~di;\n        reference_input();",
        "        if(marker) begin":"        compare_word();\n        if(marker) begin",
        "      gate=0;raw_c=0;":"      finish_window();\n      if(ref_index!=ref_count) $fatal(1,\"old schedule not exhausted\");\n      gate=0;raw_c=0;",
        '$display("A2_EDGES_END");':'$display("A2_IQ_MITER_END");'}
    for key,value in substitutions.items():
        assert text.count(key)==1,key
        text=text.replace(key,value)
    bench.write_text(text)
    shutil.copyfile(bench,out/bench.name)
    shutil.copyfile(work/"expected.txt",out/"old_schedule.txt")
    old_packet=rx.BUILD/"ipshared/9ecb/src/packet_sync.vhd"
    mem=rx.MODEL/"ip_generated/PACKET_SYNC_MEM/sim/PACKET_SYNC_MEM.v"
    rx.sim(work,"xvhdl","--2008",old_packet,RTL/"a2_tracker.vhd",RTL/"a2_packet_sync.vhd")
    rx.sim(work,"xvlog","--sv",mem,*FIFO_RTL,bench,rx.TOOLS.parent/"data/verilog/src/glbl.v")
    rx.sim(work,"xelab","work.a2_iq_miter_tb","work.glbl","--mt","off","--timescale","1ns/1ps","--relax",
           "-L","blk_mem_gen_v8_4_5","-L","unisims_ver","-L","xpm","-L","secureip","-s","iq")
    (work/"run.tcl").write_text("run all\nquit\n")
    rx.sim(work,"xsim","iq","-tclbatch","run.tcl")
    for name in ("xvhdl","xvlog","xelab","xsim"):shutil.copyfile(work/(name+".stdout"),out/(name+".stdout"))
    log=(out/"xsim.stdout").read_text()
    assert "A2_IQ_MITER_END" in log and "Fatal:" not in log and len(rows(log,"CLOSED"))==130
    windows=rows(log,"IQ_WINDOW");dropped=[r for r in windows if not r["kept"]]
    assert len(windows)==1048 and len(dropped)==9 and all(r["beats"]==15472 and r["last"]==1 for r in dropped)
    assert [(r["id"],r["ordinal"]) for r in dropped]==[(r[0],r[3]) for r in drops]
    byid={r[0] for r in drops}
    nine=[r for r in windows if r["id"] in byid and r["kept"]]
    assert len(nine)==9 and all(r["beats"]==15472 and r["last"]==1 for r in nine)
    pops=rows(log,"POP")
    if [p["seq"] for p in pops] != list(range(1,len(target)+1)):
        raise ValueError("Every read must advance the real FIFO sequence by one")
    retained=[(r["id"],r["ordinal"]) for r in windows if r["kept"]]
    if retained!=[(i,o) for i,o,m in target] or [p["id"] for p in pops]!=[i for i,o in retained]:
        raise ValueError("Order or TX identity changed after excluding the nine omitted tails")
    with (out/"IQ_WINDOWS.tsv").open("x") as f:
        wr=csv.DictWriter(f,fieldnames=["id","ordinal","kept","beats","last"],delimiter="\t",lineterminator="\n")
        wr.writeheader();wr.writerows(windows)
    dump(out/"RECEIPT.json",dict(status="PASS",cases=130,reference_windows=len(windows),matched_windows=len(windows)-len(dropped),
        retained_paired_64bit_beats=sum(r["beats"] for r in windows if r["kept"]),mismatched_valid_IQ_marker_TLAST_beats=0,
        actual_fifo_seq_range=[pops[0]["seq"],pops[-1]["seq"]],retained_old_order_equal=True,
        omitted_windows=dropped,nine_retained_windows=nine,local_reset_truncated_reference_windows=[r for r in windows if not r["last"]],
        old_packet_sha256=sha(old_packet),source_snapshot_sha256=sha(bench),monitor_sha256=sha(HERE/"a2_iq_miter.svh"),
        old_schedule_sha256=sha(PRIOR/"tail_witness/POP.tsv"),new_stimulus_sha256=sha(work/"cases.txt"),
        tracker_sha256=sha(RTL/"a2_tracker.vhd"),packet_sha256=sha(RTL/"a2_packet_sync.vhd"),log_sha256=sha(out/"xsim.stdout")))


if __name__=="__main__":
    main()
