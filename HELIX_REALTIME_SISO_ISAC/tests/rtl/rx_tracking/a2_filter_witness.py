"""Diagnose RF edge 105051 by switching only gain histories inside a single FIR XSim."""
import argparse
import gzip
import json
import shutil
import tempfile
from pathlib import Path

from a2_data_gain import archive, run, write_json
from a2_feedback_phase import samples
from a2_measure_gains import digest, read_changes
from boundary_capture import SUB


def filter_pairs(path):
    groups = [{} for _ in range(4)]
    for line in path.read_text().splitlines():
        group,tick,*words=line.split()
        groups[int(group)][int(tick)]=words
    return groups


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    root=parser.parse_args().root.resolve()
    out=root/"filter_105051"
    out.mkdir(exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-a2-filter-105051-"))
    (out/"work.txt").write_text(str(work)+"\n")
    original=SUB/"results/rx_tracking_boundary_003/comm_front"
    original_rec=json.loads((original/"RECEIPT.json").read_bytes())
    old=root/"gain_data_words"
    old_rec=json.loads((old/"RECEIPT.json").read_bytes())
    direct=root/"gain_data_words_002"
    direct_rec=json.loads((direct/"RECEIPT.json").read_bytes())
    off,on=[root/p for p in ("comm_data_off","comm_data_on")]
    adcpath=Path((off/"work.txt").read_text().strip())/"adc.bin"
    if not digest(adcpath)==original_rec["adc_sha256"]==direct_rec["adc_sha256"]:
        raise ValueError("Different ADC")
    adc=adcpath.read_bytes()
    original_fir={int(t):(i+q).lower() for t,valid,i,q,_,_ in archive(original,"front.tsv",original_rec) if valid=="1"}
    feedback=root/"agc_feedback"
    phasepath=root/"feedback_phase/RECEIPT.json"
    phase=json.loads(phasepath.read_bytes())
    shadow_rec=json.loads((feedback/"RECEIPT.json").read_bytes())
    if (digest(feedback/"changes.tsv")!=shadow_rec["changes_sha256"]
            or digest(feedback/"RECEIPT.json")!=phase["original_feedback_receipt"]
            or phase["direct_receipts"]!=[digest(d/"RECEIPT.json") for d in (off,on)]):
        raise ValueError("Gain-history sources are not bound to the pulse experiment")
    mode_rec=[json.loads((d/"RECEIPT.json").read_bytes()) for d in (off,on)]
    end=max(mode_rec[1]["agc_finishes"])+128
    old_codes=[samples(read_changes(feedback/"changes.tsv",lane),end) for lane in (0,1)]
    true_codes=[]
    actual_fir=[]
    probes=[]
    for d,rec in zip((off,on),mode_rec,strict=True):
        if (digest(d/"effective_gain.tsv.gz")!=rec["effective_trace_sha256"] or
                digest(d/"data_probe.tsv.gz")!=rec["data_probe_sha256"]):
            raise ValueError("Changed direct data probe")
        true_codes.append(samples(read_changes(d/"effective_gain.tsv.gz"),end))
        fir={}; probe={}
        with gzip.open(d/"data_probe.tsv.gz","rt") as stream:
            for row in stream:
                tag,t,*fields=row.split()
                if tag=="F": fir[int(t)]=fields[0].lower()
                if tag=="G": probe[int(t)]=fields
        actual_fir.append(fir); probes.append(probe)
    if actual_fir[0]!=original_fir:
        raise ValueError("Instrumented OFF differs from the archived full FIR")
    old_pairs=filter_pairs(old/"filter_pairs.tsv")
    new_pairs=filter_pairs(direct/"filter_pairs.tsv")
    if (digest(old/"filter_pairs.tsv")!=old_rec["identities"][str((old/"filter_pairs.tsv").relative_to(SUB))]
            or digest(direct/"filter_pairs.tsv")!=direct_rec["artifacts"]["filter_pairs.tsv"]):
        raise ValueError("Stored FIR pairs changed")
    with (work/"stim.txt").open("x") as f, (work/"segments.txt").open("x") as seg:
        for index,group in enumerate(old_pairs):
            # The first valid pair is less than eight clocks past the original
            # keep boundary. Align the two prerolls to the same RF phase.
            keep=(min(group)//8)*8
            first=keep-(4096 if index%2 else 2048)
            last=max(group)
            print(index,first,last,keep,file=seg)
            for t in range(first,last+1):
                print(adc[t*8:t*8+8].hex(),old_codes[0][t],true_codes[0][t],
                      old_codes[1][t],true_codes[1][t],true_codes[0][t],file=f)
    source=run(work,"a2_gain_front_tb")
    if "GAIN_FRONT_END" not in (work/"xsim.stdout").read_text():
        raise ValueError("Missing FIR result")
    groups=filter_pairs(work/"pairs.tsv")
    if groups[0]!=groups[1] or groups[2]!=groups[3]:
        raise ValueError("FIR depends on preroll")
    stats=[]
    for i,group in enumerate(groups):
        if group.keys()!=old_pairs[i].keys() or group.keys()!=new_pairs[i].keys():
            raise ValueError("Different FIR valid interval")
        errors=[[],[]]
        for t,(shadow_off,true_off,shadow_on,true_on,duplicate) in group.items():
            if (true_off!=duplicate or [true_off,true_on]!=[f[t] for f in actual_fir]
                    or [shadow_off,shadow_on]!=old_pairs[i][t][::2][:2]
                    or [true_off,true_on]!=new_pairs[i][t][::2][:2]):
                raise ValueError(f"Side-by-side trial does not reproduce both sources at {t}")
            if shadow_off!=true_off: errors[0].append(t)
            if shadow_on!=true_on: errors[1].append(t)
        stats.append(dict(preroll_rf_ticks=4096 if i%2 else 2048,valid_pairs=len(group),
            off_different=len(errors[0]),on_different=len(errors[1]),
            off_first=errors[0][0] if errors[0] else None,
            on_first=errors[1][0] if errors[1] else None))
    edges={str(t):dict(pending_q8=int(probes[0][t][0]),actual_q8=true_codes[0][t],
                       shadow_q8=old_codes[0][t],adc=adc[t*8:t*8+8].hex(),
                       actual_registered_iq_on_next_edge=probes[0][t+1][-1])
           for t in range(104932,104936)}
    words=groups[0][105051]
    first=phase["variants"]["published_edge"]["modes"]["OFF"]
    early=phase["variants"]["start_one_edge_earlier"]["modes"]["OFF"]
    passed=(old_rec["status"]=="FAIL_GAIN_TRACE_REPLAY" and stats[0]["off_first"]==105051 and
            [s["off_different"] for s in stats]==[213,213,32,32] and
            first["first_difference"]==104934 and early["differences_up_to_filter_witness"]==0 and
            edges["104934"]["actual_q8"]==143 and edges["104934"]["shadow_q8"]==144 and
            words[0]=="000efe96ffae002a" and words[1]==original_fir[105051]=="000dfe96ffad002a")
    shutil.copyfile(work/"pairs.tsv",out/"FIR_AB.tsv")
    shutil.copyfile(work/"xsim.stdout",out/"xsim.stdout")
    result=dict(status="PASS" if passed else "FAIL_UNEXPLAINED",
        scope="Independent of the four-word position allowance. Same ADC, multiplier, FIR and clock; only the Q8 histories vary.",
        before_full_chain_first_gain_disagreement=first,one_edge_earlier=early,off_at_first_disagreement=edges,
        rf_tick=105051,offset_from_first_wrong_gain_rf_ticks=105051-104934,
        original_off=original_fir[105051],measured_off=actual_fir[0][105051],side_by_side={
          "old_external_off":words[0],"actual_off":words[1],"old_external_on":words[2],"actual_on":words[3]},
        segments=stats,original_failure_preserved=digest(old/"RECEIPT.json"),
        direct_closed_loop_sha256=direct_rec["source_receipts"],direct_word_measurement_sha256=digest(direct/"RECEIPT.json"),
        phase_receipt_sha256=digest(phasepath),adc_sha256=digest(adcpath),rtl_source_sha256=source,
        bytewise_fir_path_sha256=digest(out/"FIR_AB.tsv"),script_sha256=digest(Path(__file__)))
    write_json(out/"RECEIPT.json",result)
    print(result["status"],edges["104934"],result["side_by_side"],flush=True)


if __name__=="__main__":
    main()
