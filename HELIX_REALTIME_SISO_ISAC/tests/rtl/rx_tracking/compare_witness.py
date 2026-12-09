"""A2 tail decision: at M+32, distinguish a genuine late C from a quiet center.

High from M through M+5 proves M < E for the conservative F-E <= 5 budget.
The first experiment (high through M+32) remains separately reproducible.
"""
import argparse
import csv
from pathlib import Path
import tempfile

from compare_boundary import MODES, observed, scenarios, trial
from compare_models import T,evaluate
from guard32 import HERE, case, dump, rows, run, sha

WITNESS=5


def confirmed(rise,fall,candidates,phase,controls=(),invalid_iq=(),next_rise=None):
    # Each burst has a fresh envelope. A second rising epoch before the close
    # invalidates an outstanding confirmation for the earlier epoch.
    pending,closes=evaluate("A2_center",rise,fall,candidates,phase,controls,invalid_iq=invalid_iq)
    return [(m,p) for m,p in pending
            if m+WITNESS<fall and (next_rise is None or p<next_rise)],closes


def bench_in(work):
    orig=HERE/"compare_fifo_tb.sv"
    source=orig.read_text()
    changes=[
        ("bit hit[2], center_ok[2];","bit hit[2], center_ok[2], owned_at_five;"),
        ("if(j==1) center_ok[j]=0;","if(j==1 && t<=center[j]+5) center_ok[j]=0;"),
        ("center_ok[j]=ok && aligned;","center_ok[j]=ok && aligned;\n            if(j==1) owned_at_five=0;"),
        ("if(t==center[j]+32) begin","if(j==1 && t==center[j]+5) owned_at_five=gate && center_ok[j];\n          if(t==center[j]+32) begin"),
        ("center_ok[j] && hit[j] && gate","center_ok[j] && hit[j] && owned_at_five"),
    ]
    for old,new in changes:
        assert source.count(old)==1,old
        source=source.replace(old,new)
    bench=work/"compare_fifo_tb.sv"
    bench.write_text(source)
    return bench


def make_extra(name,s,delta,n=2,quiet_after=None):
    # Source begins at s in the gate-rise coordinate. Pick true M near the
    # actual end independently of when the receiving synchronizer eventually drops.
    first=s+T+delta
    real=[first+j*T for j in range(n)]
    candidates=[first,real[1]+32]
    return dict(name=name,role="COMM",n=n,phase=first%8,candidates=candidates,
                real_centers=real,controls=[],expected_centers=real)


def main():
    import json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cdc",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=False)
    cdc=json.loads(a.cdc.read_text())["rows"]
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-witness-"));print(work,flush=True)
    cases=scenarios(); data=[]
    for i,v in enumerate(cases):
        for skew in (-1,0,1):
            row,header,events=trial(v,skew,cdc,i%2)
            s,arr,fall,_=observed(cdc,v["n"],skew)
            off=s if v.get("physical_origin") else 0
            cs=[t+off for t in v["candidates"]];ph=(v["phase"]+off)%8
            control=[(t+off,en,rst) for t,en,rst in v["controls"]]
            bad=row["actual_centers"][1:2] if v["name"]=="unaligned_IQ_at_middle" else []
            expected=row["results"]["A2"]["logical"]
            if v["name"]=="last_center_16_before_physical_end": expected=row["actual_centers"]
            data.append((row["case"],s,row["source_end"],v["n"],skew,arr,header,events,
                         cs,ph,control,bad,expected,row["actual_centers"],None))
    for skew in (-1,0,1):
        s,arr,fall,_=observed(cdc,2,skew)
        for delta in (-16,-4,-1):
            v=make_extra("late_C_after_fall_"+str(delta),s,delta)
            expected=[m for m in v["real_centers"] if m+WITNESS<fall]
            data.append((v["name"],s,s+2*T,2,skew,arr,(fall,arr,2,1,0,0),[],
                         v["candidates"],v["phase"],[],[],expected,v["real_centers"],None))
        # N=4 was committed; TX fell after only two complete slots.
        cs=[0,T];real=[0,T];expected=[T]
        data.append(("unannounced_TX_abort",s,s+2*T,4,skew,arr,(fall,arr,4,1,0,0),[],
                     cs,0,[],[],expected,real,None))
    # Two rapidly successive envelopes: RX sees a new epoch before the right
    # endpoint of the old pending window. At the rising edge cancel the pending
    # association. Fresh acquisition belongs to the new burst.
    s,arr,fall,_=observed(cdc,2,1)
    v=make_extra("new_role_before_close",s,-16)
    rise2=fall+2
    data.append((v["name"],s,s+2*T,2,1,arr,(fall,arr,2,1,0,0),[],v["candidates"],v["phase"],
                 [(rise2,0,1),(rise2+1,1,1)],[],v["real_centers"][:1],v["real_centers"],rise2))
    with (work/"cases.txt").open("x") as f:
        print(len(data),file=f)
        for (name,s,end,n,skew,arr,hdr,events,cs,ph,control,bad,expect,real,nr) in data:
            fall=hdr[0];hs=fall+T+65
            # These are independent calendar wakeups, not output events.
            wake={0,fall,arr,hs,*cs,*(t for t,en,rst in control)}
            for start in cs:
                for m in range(start,hs+1,T): wake.update((m,m+5,m+32))
            wake=sorted(t for t in wake if 0<=t<=hs)
            en=rst=1; changes={t:(e,r) for t,e,r in control}
            print(*hdr[:5],len(wake),file=f)
            for t in wake:
                en,rst=changes.get(t,(en,rst))
                print(t,int(t in cs),int((t-ph)%8==0 and t not in bad),en,rst,file=f)
            trial_pop,_=confirmed(0,fall,cs,ph,control,bad,nr)
            assert [m for m,p in trial_pop]==expect,(name,skew,trial_pop,expect)
    bench=bench_in(work)
    log=run(work,out,"compare_fifo_tb",bench)
    assert "COMPARISON_FIFO_END" in log
    pops=rows(log,"POP");closed=rows(log,"CLOSED");assert len(closed)==len(data)
    result=[];seq=0
    with (out/"POP.tsv").open("x") as f:
        writer=csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow(("case","skew","tx_ordinal","seq","fifo_tick","origin","logical"))
        for i,((name,s,end,n,skew,arr,hdr,_,cs,ph,control,bad,expect,real,nr),close) in enumerate(zip(data,closed)):
            acts=[x for x in pops if x["id"]==i and x["mode"]==1]
            logic=[x["tick"]-close["origin"]-32 for x in acts]
            assert logic==expect and close["lost"]==0 and close["n2"]==len(acts)
            ords=[(m-s)//T for m in logic]
            assert len(ords)==len(set(ords)) and all(s<=m<end and m==real[j] for j,m in zip(ords,logic))
            for j,m,x in zip(ords,logic,acts):
                seq+=1;assert seq==x["seq"]
                writer.writerow((name,skew,j,seq,x["tick"],close["origin"],m))
            result.append(dict(case=name,skew=skew,source=[s,end],gate_fall=hdr[0],ordinals=ords))
    dump(out/"RECEIPT.json",dict(status="PASS",trials=len(result),physical_POPS=seq,gate_witness=5,
         required_fall_delay_bound=[2,5],fall_after_witness="keep pending through inclusive M+32",
         later_burst_before_close="invalidate pending on new observed epoch",
         rows=result,xsim_sha256=sha(out/"xsim.stdout"),pop_sha256=sha(out/"POP.tsv"),
         base_bench_sha256=sha(HERE/"compare_fifo_tb.sv"),actual_bench_sha256=sha(bench),runner_sha256=sha(Path(__file__))))
    print(len(result),seq)

if __name__=="__main__":
    main()
