"""Independent TX ledger versus physical RX FIFO POPs from both proposal monitors."""
import argparse
import csv
import io
import json
from pathlib import Path
import tempfile

from compare_models import RxDescriptor, T, accepted_slot, evaluate
from guard32 import HERE, SUB, case, dump, rows, run, sha, width_and_role_controls

OLD=SUB/"results/rx_tracking_boundary_002"
MODES=("A1","A2")


def scenarios():
    base=[]
    for sub in ("admission_edges","controls_002"):
        record=json.loads((OLD/sub/"RECEIPT.json").read_text())
        for r in record["rows"]:
            keys=("name","role","n","phase","candidates","real_centers","expected_centers","controls")
            base.append({k:r[k] for k in keys})
    # Reverify the archive arrays, pop order, per-row hashes and TX binding.
    archived=width_and_role_controls(OLD/"original/FIXTURES.json")
    for source,dest in zip(archived[-3:],base[-3:]):
        assert source["name"]==dest["name"] and source["candidates"]==dest["candidates"]
        dest["archive"]=source["archive"]
    def extra(name,n,offset,delta,one,two,control=(),physical=False):
        real=[offset+j*T for j in range(n)]
        cs=sorted(real[j]+jit for j,jit in delta)
        v=case(name,"COMM" if n==2 else "SENSE",n,0,offset%8,cs,real,[],control)
        v.update(expected_A1=[real[j] for j in one],expected_A2=[real[j] for j in two],
                 physical_origin=physical)
        return v
    c=83266
    base.extend([
        extra("single_missing_inside",4,c,[(0,0),(2,32),(3,-32)],range(4),[0,2,3]),
        extra("K2_loss_and_reacquire",6,c,[(0,0),(4,0),(5,-32)],[0,1,2,4,5],[0,4,5]),
        extra("two_candidates_same_slot",3,c,[(0,0),(1,-32),(1,32),(2,0)],range(3),range(3)),
        extra("outside_aperture_40",3,c,[(0,0),(1,40),(2,0)],range(3),[0,2]),
        extra("tail_confirm_at_plus32",2,c,[(0,0),(1,32)],range(2),range(2)),
        extra("last_center_16_before_physical_end",2,T-16,[(0,0),(1,0)],range(2),[0],physical=True),
        extra("negative_quiet_C_in_expanded_gate",2,0,[(0,0),(1,0),(1,T)],[1],[1]),
        extra("soft_reset_second_C_same_slot",2,c,[(0,0),(0,128),(1,0)],range(2),range(2),
              [(c+40,1,0),(c+48,1,1)]),
        extra("reset_at_right_endpoint",2,c,[(0,0),(1,0)],range(2),[1],
              [(c+32,1,0),(c+48,1,1)]),
        extra("disable_pending_at_endpoint",2,c,[(0,0),(1,0)],range(2),[1],
              [(c+32,0,1),(c+48,1,1)]),
        extra("empty_burst_then_quiet",2,c,[],[],[]),
        extra("stale_descriptor",2,c,[(0,0),(1,0)],[],range(2)),
        extra("no_descriptor",2,c,[(0,0),(1,0)],[],range(2)),
        extra("unaligned_IQ_at_middle",3,c,[(0,0),(1,0),(2,0)],[0,2],[0,2]),
    ])
    return base


def observed(cdc,n,skew):
    # Only timing is borrowed across fixture lengths. The deployed contract uses
    # the TX commit snapshot; dedicated transport tests vary N after each commit.
    p={-1:9,0:0,1:8}[skew]
    matches=[v for v in cdc if v["phase"]==p and v["n"]==n]
    row=(matches or [v for v in cdc if v["phase"]==p])[0]
    rise=row["r"]-row["s"]
    return -rise, row["d"]-row["r"], n*T+skew, row


def trial(v,skew,cdc,token):
    n=v["n"]; s,arrive,fall,transport=observed(cdc,n,skew)
    # All timestamps given to the RX monitor are relative to the observed rise.
    offset=s if v.get("physical_origin") else 0
    cs=[t+offset for t in v["candidates"]]
    phase=(v["phase"]+offset)%8
    real=[x+offset for x in v["real_centers"]]
    ctrl=[(t+offset,en,rst) for t,en,rst in v["controls"]]
    bad=[real[1]] if v["name"]=="unaligned_IQ_at_middle" else []
    prev=token if v["name"]=="stale_descriptor" else 1-token
    desc=RxDescriptor(arrive,n,token) if v["name"]!="no_descriptor" else None
    journal={}
    for mode in MODES:
        result,closes=evaluate(mode,0,fall,cs,phase,ctrl,desc,invalid_iq=bad,previous_token=prev)
        physical=[p for m,p in result]
        logical=[m for m,p in result]
        expected=[t+offset for t in v.get("expected_"+mode,v["expected_centers"])]
        if logical!=expected:
            raise AssertionError((v["name"],mode,skew,logical,expected,closes))
        ords=[(t-s)//T for t in logical]
        assert all(0<=j<n and logical[i]==real[j] for i,j in enumerate(ords))
        assert len(ords)==len(set(ords))<=n
        journal[mode]=dict(logical=logical,physical=physical,ordinals=ords,
            missed_real_slots=[j for j in range(n) if j not in ords],
            endpoint_hits=sum(m+32 in hits for m,hits in closes))
    negative=None
    if v["name"]=="negative_quiet_C_in_expanded_gate" and skew==1:
        result,_=evaluate("A2_center",0,fall,cs,phase)
        negative=[m for m,_ in result if not s<=m<s+n*T]
        assert negative==[2*T]
    # Wakeups include every possible anchor from the stimulus, even rejected
    # and quiet anchors. The event file carries no output or expected count.
    horizon=fall+T+64
    wake={0,fall,arrive,*cs,*(t for t,_,_ in ctrl),horizon}
    for x in cs:
        for m in range(x,horizon+1,T):
            wake.update((m,m+32))
    wake=sorted(t for t in wake if 0<=t<=horizon)
    table={t:(en,rst) for t,en,rst in ctrl}; en=rst=1; inputs=[]
    for t in wake:
        en,rst=table.get(t,(en,rst))
        inputs.append((t,int(t in cs),int((t-phase)%8==0 and t not in bad),en,rst))
    header=(fall,arrive if desc else horizon+32,n,token,prev,len(inputs))
    trial=dict(case=v["name"],role=v["role"],n=n,cdc_stretch=skew,
               source_begin=s,source_end=s+n*T,actual_centers=real,
               xpm_trial=[transport["id"],transport["phase"]],results=journal)
    if "archive" in v:
        trial["archived_tx_sha256"]=v["archive"]["tx_sha256"]
    if negative:
        trial["negative_control_quiet_centers"]=negative
    return trial,header,inputs


def exhaustive():
    # Complete one residue period plus both burst boundaries. The middle
    # ordinals are translations by T. Evaluate all independent CDC bounds.
    import numpy as np
    time=np.arange(-6,3*T+7)
    actual=time//T
    checks=ambiguous=quiet=0
    for rise in range(2,6):
        for d in range(3,11):
            lo,hi=max(rise-5,d-10),min(rise-2,d-3)
            low=(time-hi)//T; high=(time-lo)//T
            accepted=(low==high)&(low>=0)&(low<3)&(time>=rise+32)
            assert not np.any(accepted & (low!=actual))
            checks+=len(time); ambiguous+=int(np.sum((low!=high)&(actual>=0)&(actual<3)))
            for fl in range(2,6):
                permit=(time>=rise+32)&(time+32<3*T+fl)
                assert not np.any(permit&((actual<0)|(actual>=3)))
                quiet+=len(time)
    return dict(source_slots=3,range_ticks=[int(time[0]),int(time[-1])],A1_clock_cases=checks,
                A1_ambiguous_real_ticks_over_all_latencies=ambiguous,A2_clock_cases=quiet,
                coverage="all residues; A1 source interval, A2 high gate through close, separated opens >=T",
                example_A1_ambiguous_last_tick=accepted_slot(2*T-1,3,RxDescriptor(5,2,1)) is None)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cdc",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--model-only",action="store_true")
    p.add_argument("--collect-work",type=Path,help="grade a completed immutable XSim log and original stimulus")
    a=p.parse_args(); cases=scenarios()
    cdc=json.loads(a.cdc.read_text())["rows"]
    data=[trial(v,skew,cdc,i%2) for i,v in enumerate(cases) for skew in (-1,0,1)]
    proof=exhaustive()
    if a.model_only:
        print(len(data),proof); return
    out=a.output
    params=io.StringIO()
    print(len(data),file=params)
    for _,hdr,stim in data:
        print(*hdr,file=params)
        for sample in stim: print(*sample,file=params)
    if a.collect_work:
        work=a.collect_work
        assert (work/"cases.txt").read_text()==params.getvalue()
        assert sha(work/"xsim.stdout")==sha(out/"xsim.stdout")
        log=(out/"xsim.stdout").read_text()
    else:
        out.mkdir(parents=True,exist_ok=False)
        work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-fifo-"));print(work,flush=True)
        (work/"cases.txt").write_text(params.getvalue())
        log=run(work,out,"compare_fifo_tb",HERE/"compare_fifo_tb.sv")
    assert "COMPARISON_FIFO_END" in log
    pops=rows(log,"POP"); final=rows(log,"CLOSED")
    assert len(final)==len(data)
    seen=[0,0]
    file=io.StringIO()
    w=csv.writer(file,delimiter="\t",lineterminator="\n")
    w.writerow(("burst","case","role","skew","method","source_slot_0based","seq","fifo_tick","origin","logical_from_gate","wire_from_gate"))
    for i,((v,_,_),closed) in enumerate(zip(data,final)):
        assert closed["id"]==i and closed["lost"]==0
        for j,method in enumerate(MODES):
            wanted=v["results"][method]; got=[x for x in pops if x["id"]==i and x["mode"]==j]
            assert [x["seq"] for x in got]==list(range(seen[j]+1,seen[j]+len(got)+1))
            assert closed["n"+str(j+1)]==len(got)
            assert [x["tick"]-closed["origin"] for x in got]==wanted["physical"],(i,v["case"],method,got,wanted)
            for row,slot,logical,wire in zip(got,wanted["ordinals"],wanted["logical"],wanted["physical"]):
                w.writerow((i,v["case"],v["role"],v["cdc_stretch"],method,slot,row["seq"],row["tick"],closed["origin"],logical,wire))
            seen[j]+=len(got)
    tab=out/"POP.tsv"
    if tab.exists():
        assert tab.read_bytes()==file.getvalue().encode()
    else:
        with tab.open("x") as f: f.write(file.getvalue())
    parents=[OLD/x/"RECEIPT.json" for x in ("admission_edges","controls_002")]
    dump(out/"RECEIPT.json",dict(status="PASS",case_count=len(cases),trials=len(data),real_fifo_pops=dict(zip(MODES,seen)),
         independent_oracle="position in physical TX burst; plus source-declared true center and slot uniqueness per POP",
         input_hashes={str(x.resolve().relative_to(SUB)):sha(x) for x in [*parents,a.cdc,HERE/"compare_fifo_tb.sv",HERE/"compare_models.py",Path(__file__).resolve()]},
         stimulation_sha256=sha(work/"cases.txt"),pop_sha256=sha(out/"POP.tsv"),xsim_sha256=sha(out/"xsim.stdout"),
         exhaustive=proof,rows=[v for v,_,_ in data]))
    print(len(data),seen,proof,flush=True)


if __name__=="__main__":
    main()
