"""Probe the distinction between committed copies and an upstream abort/reset."""
import argparse
from pathlib import Path
import tempfile

from compare_models import T, RxDescriptor, evaluate
from guard32 import HERE, dump, rows, run, sha


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path)
    out=p.parse_args().output;out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-abort-"))
    # True source start -3, exactly two complete slots. Falling synchronizer
    # latency four ticks. The stale N=4 descriptor is deliberately real.
    end=2*T-3; fall=end+4; start=-3
    cs=[0,T]; wake=sorted({0,1,32,T-32,T,T+32,2*T-32,2*T,fall,2*T+32,3*T,3*T+32})
    variants=[("finite_N2",2,False),("TX_aborts_after_two_of_four",4,False),
              ("common_stop_visible_before_quiet_center",4,True)]
    with (work/"cases.txt").open("x") as f:
        print(len(variants),file=f)
        for _,n,stop in variants:
            print(fall,1,n,1,0,len(wake),file=f)
            for t in wake: print(t,int(t in cs),int(t%8==0),int(not stop or t<2*T),1,file=f)
    log=run(work,out,"compare_fifo_tb",HERE/"compare_fifo_tb.sv")
    assert "COMPARISON_FIFO_END" in log
    result=[]
    for i,(name,n,stop) in enumerate(variants):
        origin=rows(log,"CLOSED")[i]["origin"]
        record=dict(name=name,effective_N=n,actual_TX_slots=2,source_interval=[start,end],gate_fall=fall)
        for j,method in enumerate(("A1","A2")):
            pop=[r["tick"]-origin for r in rows(log,"POP") if r["id"]==i and r["mode"]==j]
            expected,_=evaluate(method,0,fall,cs,0,[(2*T,0,1)] if stop else [],RxDescriptor(1,n,1))
            assert pop==[physical for m,physical in expected]
            logical=[m for m,_ in expected]
            ghosts=[m for m in logical if m>=end]
            assert ghosts==([2*T] if name=="TX_aborts_after_two_of_four" and method=="A1" else [])
            record[method]=dict(physical=pop,logical=logical,quiet=ghosts)
        result.append(record)
    dump(out/"RECEIPT.json",dict(status="COUNTEREXAMPLE_A1_ON_UNANNOUNCED_TX_ABORT",rows=result,
        original_commit_intact=True,first_PSS_lost_to_32_tick_qualification=True,
        classification="off-contract unannounced TX abort while RX enabled vs common stop already visible",
        log_sha256=sha(out/"xsim.stdout"),stimulus_sha256=sha(work/"cases.txt")))
    print([(r["name"],r["A1"]["quiet"],r["A2"]["quiet"]) for r in result])

if __name__=="__main__":
    main()
