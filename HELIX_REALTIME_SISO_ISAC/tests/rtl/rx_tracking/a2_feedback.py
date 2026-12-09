"""Isolate the effect of the accepted start/finish edges on the unchanged P3PDUA AGC."""
import argparse
import csv
import json
import shutil
import sys
import tempfile
from pathlib import Path
from boundary_capture import HERE,rx
from guard32 import dump,rows,sha


def window_gains(changes, lane, starts, finishes):
    transition = [r for r in changes if r["lane"] == lane]
    result = []
    for i, (start, finish) in enumerate(zip(starts, finishes, strict=True)):
        before = [r for r in transition if r["first_used_tick"] <= start]
        code = before[-1]["new_q8"] if before else 256
        inside = [dict(r, relative_to_start=r["first_used_tick"]-start,
                       relative_to_tlast=r["first_used_tick"]-finish)
                  for r in transition if start <= r["first_used_tick"] <= finish]
        result.append(dict(ordinal=i, start=start, tlast=finish, start_q8=code,
                           end_q8=inside[-1]["new_q8"] if inside else code, inside=inside))
    return result


def main():
    args = argparse.ArgumentParser()
    args.add_argument("root", type=Path)
    args.add_argument("--role", choices=["COMM","SENSE"], default="COMM")
    opts=args.parse_args()
    root=opts.root.resolve()
    role=opts.role.lower()
    off_path=root/(role+"_off")
    on_path=root/(role+"_on_center")
    off,on=[json.loads((d/"RECEIPT.json").read_bytes()) for d in (off_path,on_path)]
    if off["adc_sha256"]!=on["adc_sha256"] or off["tx_sha256"]!=on["tx_sha256"]:
        raise ValueError("Unmatched closed-loop inputs")
    out=root/("agc_feedback" if role=="comm" else "agc_feedback_sense");out.mkdir(exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-a2-feedback-"))
    (out/"work.txt").write_text(str(work)+"\n")
    adc=Path((off_path/"work.txt").read_text().strip())/"adc.bin"
    if sha(adc)!=off["adc_sha256"]:raise ValueError("ADC identity")
    (work/"adc.bin").symlink_to(adc.resolve())
    with (work/"feedback.txt").open("x") as f:
        for rec in (off,on):
            for begin,end in zip(rec["agc_starts"],rec["agc_finishes"],strict=True):
                print(begin,end,file=f)
    rx.divider(work)
    rtl=[rx.SRC/"agc.v",rx.SRC/"agc_S00_AXI.v",rx.CANDIDATE,
         rx.HISTORY/"agc_tb.sv",HERE/"a2_feedback_tb.sv"]
    rx.sim(work,"xvlog","--sv",*rtl)
    rx.sim(work,"xelab","work.a2_feedback_tb","--mt","off","-L","div_gen_v5_1_19","-s","agc")
    (work/"run.tcl").write_text("run all\nquit\n")
    rx.sim(work,"xsim","agc","-tclbatch","run.tcl","-testplusarg",f"CYCLES={max(on['agc_finishes'])+128}")
    for name in ["xsim.stdout","feedback.txt","gains.tsv","changes.tsv"]:
        shutil.copyfile(work/name,out/name)
    result=rows((out/"xsim.stdout").read_text(),"FEEDBACK_END")
    assert len(result)==1
    with (out/"changes.tsv").open() as f:
        changes=[{k:int(v) for k,v in row.items()} for row in csv.DictReader(f,delimiter="\t")]
    windows={mode:window_gains(changes,i,r["agc_starts"],r["agc_finishes"])
             for i,(mode,r) in enumerate((("OFF",off),("ON",on)))}
    in_window=sum(len(v["inside"]) for lane in windows.values() for v in lane)
    dump(out/"RECEIPT.json",dict(status="OBSERVED",role=opts.role,
        scope="same ADC and actual AGC; only measured closed-loop feedback edges changed",
        effective_gain_definition="The pre-NBA gain_b1 sampled by the registered IQ multipliers on the listed RF edge; bypass=Q8 256. An NBA register update first affects IQ on the following edge.",
        interval="closed [AGC_START,AGC_FINISH], both edges included", windows=windows,
        any_in_window_transitions=in_window,stability_status="PASS" if in_window==0 else "FAIL",
        changes_sha256=sha(out/"changes.tsv"),adc_sha256=off["adc_sha256"],counterfactual=result[0],
        off_events=sha(off_path/"events.tsv"),on_events=sha(on_path/"events.tsv"),
        source_hashes={x.name:sha(x) for x in [*rtl,rx.DIV]}))


if __name__=="__main__":
    main()
