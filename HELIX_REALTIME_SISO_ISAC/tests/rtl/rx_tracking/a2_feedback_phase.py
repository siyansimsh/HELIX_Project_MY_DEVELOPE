"""Test the recorded-marker replay separately from the actual closed-loop gain and FIR."""
import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

from a2_measure_gains import digest, read_changes
from boundary_capture import HERE, rx


def samples(changes, end):
    values = [256] * end
    for i, (first, _, code) in enumerate(changes):
        if first >= end:
            break
        last = min(end, changes[i+1][0]) if i+1 < len(changes) else end
        values[first:last] = [code] * (last-first)
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    old = root/"agc_feedback"
    old_rec = json.loads((old/"RECEIPT.json").read_bytes())
    dirs = [root/"comm_data_off", root/"comm_data_on"]
    direct = [json.loads((d/"RECEIPT.json").read_bytes()) for d in dirs]
    adc = Path((dirs[0]/"work.txt").read_text().strip())/"adc.bin"
    if (digest(adc) != old_rec["adc_sha256"] or any(r["adc_sha256"] != digest(adc) for r in direct)
            or digest(old/"changes.tsv") != old_rec["changes_sha256"]):
        raise ValueError("Different ADC or isolated reference")
    out = root/"feedback_phase"
    out.mkdir(exist_ok=False)
    work = Path(tempfile.mkdtemp(prefix="claude-a2-feedback-phase-"))
    (out/"work.txt").write_text(str(work)+"\n")
    (work/"adc.bin").symlink_to(adc.resolve())
    files = [rx.SRC/"agc.v", rx.SRC/"agc_S00_AXI.v", rx.CANDIDATE, rx.HISTORY/"agc_tb.sv", HERE/"a2_feedback_tb.sv"]
    hashes = {p.name:digest(p) for p in [*files,rx.DIV]}
    if hashes != old_rec["source_hashes"]:
        raise ValueError("External replay bench or AGC changed")
    # Rebuild the original bench once. Both runs differ only in the start-pulse
    # input file. Actual closed-loop signals and acceptance coordinates are untouched.
    rx.divider(work)
    rx.sim(work,"xvlog","--sv",*files)
    rx.sim(work,"xelab","work.a2_feedback_tb","--mt","off","-L","div_gen_v5_1_19","-s","agc")
    (work/"run.tcl").write_text("run all\nquit\n")
    end = max(direct[1]["agc_finishes"]) + 128
    direct_codes=[]
    for folder,record in zip(dirs,direct,strict=True):
        source=folder/"effective_gain.tsv.gz"
        if digest(source)!=record["effective_trace_sha256"]:
            raise ValueError("Direct multiplier trace changed")
        direct_codes.append(samples(read_changes(source),end))
    measured={}
    for shift,name in ((0,"published_edge"),(-1,"start_one_edge_earlier")):
        schedule="".join(f"{start+shift} {finish}\n" for record in direct
                         for start,finish in zip(record["agc_starts"],record["agc_finishes"],strict=True))
        if shift==0 and schedule!=(old/"feedback.txt").read_text():
            raise ValueError("External control does not reproduce historical stimuli")
        (work/"feedback.txt").write_text(schedule)
        logfile=work/"xsim.stdout"
        previous_size=logfile.stat().st_size if logfile.exists() else 0
        rx.sim(work,"xsim","agc","-tclbatch","run.tcl","-testplusarg",f"CYCLES={end}")
        log=logfile.read_bytes()[previous_size:]
        if b"FEEDBACK_END" not in log or b"Fatal:" in log:
            raise ValueError("Incomplete external replay")
        (out/(name+".stdout")).write_bytes(log)
        shutil.copyfile(work/"gains.tsv",out/(name+"_events.tsv"))
        path=work/"changes.tsv"
        if shift==0 and digest(path)!=old_rec["changes_sha256"]:
            raise ValueError("Control did not reproduce the archived gain trace")
        modes={}
        for lane,true_codes in enumerate(direct_codes):
            replay=samples(read_changes(path,lane),end)
            wrong=[t for t,(observed,actual) in enumerate(zip(replay,true_codes,strict=True)) if observed!=actual]
            modes[direct[lane]["mode"]]=dict(differing_ticks=len(wrong),first_difference=wrong[0] if wrong else None,
                differences_up_to_filter_witness=sum(t<=105051 for t in wrong),
                differences_through_published_windows=sum(t<=direct[lane]["agc_finishes"][-1] for t in wrong),
                at_104934=dict(actual_q8=true_codes[104934],replayed_q8=replay[104934]))
        measured[name]=dict(start_shift_rf_ticks=shift,finish_shift_rf_ticks=0,
            schedule=schedule.splitlines(),changes_sha256=digest(path),modes=modes)
    data=dict(status="MEASURED",role="diagnostic external-pulse experiment only",
              sampled_rf_edges_per_mode=end,adc_sha256=digest(adc),source_hashes=hashes,
              original_feedback_receipt=digest(old/"RECEIPT.json"),direct_receipts=[digest(d/"RECEIPT.json") for d in dirs],
              variants=measured,driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with (out/"RECEIPT.json").open("x") as f:
        json.dump(data,f,indent=2)
        f.write("\n")
    print(measured,flush=True)


if __name__=="__main__":
    main()
