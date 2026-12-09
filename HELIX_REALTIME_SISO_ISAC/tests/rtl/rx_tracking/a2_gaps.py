"""Classify an unopened slot separately from a stamp whose demod produced no grid."""
import gzip
import json
import shutil
import sys
import tempfile
from pathlib import Path
from boundary_capture import HERE,SUB,rx
from guard32 import FIFO_RTL,dump,rows,sha


def main():
    out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-a2-gaps-"))
    (out/"work.txt").write_text(str(work)+"\n")
    src=SUB/"results/rx_tracking_boundary_003/comm_front";rec=json.loads((src/"RECEIPT.json").read_bytes())
    with gzip.open(src/"front.tsv.gz","rb") as f,(work/"front.tsv").open("xb") as dest:
        shutil.copyfileobj(f,dest)
    assert sha(work/"front.tsv")==rec["artifacts"]["front.tsv"]["sha256"]
    rtl=SUB/"src/rtl/rx_tracking"
    sources=rx.compile_sim(work,HERE/"a2_gaps_tb.sv","a2_gaps_tb",
                          extra_vhdl=[rtl/"a2_tracker.vhd",rtl/"a2_packet_sync.vhd"],extra_verilog=FIFO_RTL)
    (work/"run.tcl").write_text("run all\nquit\n")
    args=[f"CYCLES={rec['ticks']}",f"RISE={rec['tx_source_rise']+3}",f"FALL={rec['tx_source_fall']+3}"]
    rx.sim(work,"xsim","rx","-tclbatch","run.tcl",*[x for arg in args for x in ("-testplusarg",arg)])
    for name in ("xvhdl","xvlog","xelab","xsim"):shutil.copyfile(work/(name+".stdout"),out/(name+".stdout"))
    log=(out/"xsim.stdout").read_text();assert "A2_GAPS_END" in log
    measured=rows(log,"CENSUS")
    passes=[(r["stamp"],r["raw"],r["missing_window"],r["missing_iq"],r["degraded"]) for r in measured]==[(1,1,1,0,0),(2,1,0,1,1)]
    dump(out/"RECEIPT.json",dict(status="PASS" if passes else "FAIL", scope="matched XSim frontend trace through production packet_sync/demod/FIFO",
        lanes=["TRACK_ON_missing_second_PSS","TRACK_OFF_second_PSS_early_32"],counts=measured,
        fifo=rows(log,"POP"),source_hashes=sources,front_sha256=sha(work/"front.tsv"),log_sha256=sha(out/"xsim.stdout")))
    if not passes: raise ValueError(measured)


if __name__=="__main__":
    main()
