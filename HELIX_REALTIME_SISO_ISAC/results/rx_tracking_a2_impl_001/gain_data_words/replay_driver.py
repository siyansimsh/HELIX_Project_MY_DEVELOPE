"""Locate measured AGC steps in valid OFDM input words through the real LOW filter and packet RAM."""
import argparse
from bisect import bisect_right
import gzip
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import tempfile

from a2_measure_gains import read_changes, digest
from boundary_capture import HERE, SUB, rx


RF_PER_WORD = 8
WORDS_PER_SLOT = 15472
SYMBOL_STARTS = [0] + [1224 + 1096*i for i in range(13)]


def write_json(path, obj):
    with path.open("x") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def run(wd, bench, kinds=(), args=()):
    files = rx.compile_sim(wd, HERE/(bench+".sv"), bench, extra_vhdl=kinds)
    (wd/"run.tcl").write_text("run all\nquit\n")
    pairs = [value for arg in args for value in ("-testplusarg", arg)]
    rx.sim(wd, "xsim", "rx", "-tclbatch", "run.tcl", *pairs)
    if "Fatal:" in (wd/"xsim.stdout").read_text():
        raise ValueError(f"XSim assertion in {wd}")
    return files


def ranges(off, on):
    # The last nonzero transition when the first bank locks and the ordinary
    # update opportunity at the first complete TLAST. The latter can write
    # an unchanged code in one mode.
    return [(off["agc_starts"][0], on["agc_starts"][0]),
            (off["agc_finishes"][0]+1, on["agc_finishes"][0]+1)]


def bank_reference(trace, edge, last):
    ticks = [row[0] for row in trace]
    values = [256] + [row[2] for row in trace]
    old = values[bisect_right(ticks, edge-1)]
    changes = [x for x in trace if edge <= x[0] <= last]
    return old, changes, lambda t: values[bisect_right(ticks, t)]


def segments(work, adc, phases, traces):
    by_event = {}
    with (work/"segments.txt").open("x") as seg, (work/"stim.txt").open("x") as stim:
        for index, (t0, t1) in enumerate(phases):
            old0, changes0, off = bank_reference(traces[0],t0,t0+1)
            old1, changes1, on = bank_reference(traces[1],t1,t1+1)
            by_event[index] = dict(ordinal=index, off_edge=t0, on_edge=t1, off_before=old0, on_before=old1,
                                   off_steps=changes0, on_steps=changes1)
            # Keep an identical interval after two independent FIR warmups.
            keep = (t0-128)//8*8
            end = t1 + 1792
            for repeat, warmup in enumerate((2048,4096)):
                first = keep-warmup
                print(2*index+repeat,first,end,keep,file=seg)
                for t in range(first,end+1):
                    actual0,actual1=off(t),on(t)
                    # Lane 4 isolates the first ON increment of a two-increment step.
                    first_step = changes1[0][2] if changes1 and t>=changes1[0][0] else actual1
                    print(f"{struct.unpack_from('>Q',adc,t*8)[0]:016x}",actual0,actual0 if t<t0 else old0,
                          actual1,actual1 if t<t1 else old1,first_step,file=stim)
    return by_event


def archive(root, name, record):
    with gzip.open(root/(name+".gz"),"rb") as stream:
        data=stream.read()
    if hashlib.sha256(data).hexdigest()!=record["artifacts"][name]["sha256"]:
        raise ValueError(f"Archived full XSim trace changed: {name}")
    return [line.split() for line in data.decode("ascii").splitlines()]


def prepare_ram(work, pairs, front):
    runs = [{} for _ in range(4)]
    for row in pairs.read_text().splitlines():
        idx, tick, *words = row.split()
        runs[int(idx)][int(tick)] = tuple(int(x,16) for x in words)
    if not (runs[0] and runs[2] and runs[0] == runs[1] and runs[2] == runs[3]):
        raise ValueError("The five filter outputs depend on preroll or on a different pair phase")
    changes = runs[0] | runs[2]
    touched = set()
    with (work/"ram_input.txt").open("x") as out:
        for t,v,i,q,c,_ in front:
            t = int(t)
            baseline = int(i+q,16)
            words=(baseline,)*5
            if t in changes:
                words=changes[t]
                if int(v)!=1 or words[0]!=baseline:
                    raise ValueError(f"Actual OFF FIR output differs from the archived chain at {t}")
                touched.add(t)
            print(t,v,c,*(f"{value:016x}" for value in words),file=out)
    if touched!=set(changes):
        raise ValueError("The local filter valid cadence differs from the archived receiver")
    return [len(runs[0]),len(runs[2])]


def word_location(word):
    symbol=bisect_right(SYMBOL_STARTS,word)-1
    rel=word-SYMBOL_STARTS[symbol]
    return dict(slot_word=word, ofdm_symbol=symbol, symbol_word=rel,
                in_cyclic_prefix=rel < (200 if symbol==0 else 72))


def iq_power(word):
    return sum(value*value for value in struct.unpack(">hhhh",word.to_bytes(8,"big")))


def compare_pair(lanes, ordinal, positive, held, roi):
    samples=lanes[positive][ordinal]
    reference=lanes[held][ordinal]
    if any(a[0]!=b[0] for a,b in zip(samples,reference,strict=True)):
        raise ValueError("Compared lanes have unequal valid edges")
    changed=[j for j,(a,b) in enumerate(zip(samples,reference,strict=True)) if a[1]!=b[1]]
    if not changed:
        return {"first_changed":None, "differing_words_in_segment":0, "plateau_rms_ratio_db":0.0}
    first=changed[0]
    if not roi[0] <= first <= roi[1]:
        raise ValueError("Data difference outside the measured step footprint")
    # A fixed aperture starts 64 paired words after the first change. Both
    # hypotheses have identical real ADC samples and a settled filter there.
    begin,end=first+64,first+128
    if end>roi[1]:
        raise ValueError("Incomplete post-step aperture")
    ratio=sum(iq_power(x[1]) for x in samples[begin:end])/sum(iq_power(x[1]) for x in reference[begin:end])
    tick,actual=samples[first]
    return dict(first_changed=dict(**word_location(first), rf_tick=tick,
                actual_iq_hex=f"{actual:016x}", counterfactual_iq_hex=f"{reference[first][1]:016x}"),
                differing_words_in_segment=len(changed),
                plateau_rms_ratio_db=10*math.log10(ratio), plateau_first_word=begin,plateau_last_word=end-1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    root=out.parent
    src=SUB/"results/rx_tracking_boundary_003/comm_front"
    old=json.loads((src/"RECEIPT.json").read_bytes())
    modes=[json.loads((root/name/"RECEIPT.json").read_bytes()) for name in ("comm_off","comm_on_center")]
    adcpath=Path((root/"comm_off/work.txt").read_text().strip())/"adc.bin"
    if any(m["adc_sha256"]!=digest(adcpath) for m in modes) or modes[0]["inputs"]!=modes[1]["inputs"]:
        raise ValueError("ADC or detector event identity")
    fb=root/"agc_feedback"
    feedback=json.loads((fb/"RECEIPT.json").read_bytes())
    if feedback["changes_sha256"]!=digest(fb/"changes.tsv") or feedback["adc_sha256"]!=digest(adcpath):
        raise ValueError("Effective gain trace identity")
    phases=ranges(*modes)
    if any(y-x!=32 for x,y in phases):
        raise ValueError("Expected the two measured AGC feedback edges to be 32 RF ticks apart")
    base=Path(tempfile.mkdtemp(prefix="claude-a2-data-gain-"))
    (out/"work.txt").write_text(str(base)+"\n")
    fir=base/"fir";ram=base/"ram";fir.mkdir();ram.mkdir()
    event=segments(fir,adcpath.read_bytes(),phases,[read_changes(fb/"changes.tsv",i) for i in range(2)])
    sources1=run(fir,"a2_gain_front_tb")
    if "GAIN_FRONT_END" not in (fir/"xsim.stdout").read_text():
        raise ValueError("Incomplete filter experiment")
    fronts=archive(src,"front.tsv",old)
    observations=prepare_ram(ram,fir/"pairs.tsv",fronts)
    rtl=SUB/"src/rtl/rx_tracking"
    sources2=run(ram,"a2_gain_packet_tb",[rtl/"a2_tracker.vhd",rtl/"a2_packet_sync.vhd"],
        [f"CYCLES={old['ticks']}",f"RISE={old['tx_source_rise']+3}",f"FALL={old['tx_source_fall']+3}"])
    if "GAIN_PACKET_END" not in (ram/"xsim.stdout").read_text():
        raise ValueError("Incomplete packet experiment")
    packets=archive(src,"packet.tsv",old)
    lanes=[[[],[]] for _ in range(5)]
    for line in (ram/"packet_words.tsv").read_text().splitlines():
        k,w,i,t,data=line.split()
        section=lanes[int(k)][int(w)]
        if int(i)!=len(section): raise ValueError("Word missing from actual presented data")
        section.append((int(t),int(data,16)))
    if any(len(w)!=WORDS_PER_SLOT for lane in lanes for w in lane):
        raise ValueError("Wrong data endpoint denominator")
    baseline=[(int(t),int(word,16)) for t,word,_,_ in packets]
    if lanes[0][0]+lanes[0][1]!=baseline:
        raise ValueError("The unmodified dynamic OFF lane differs from the independent full original capture")
    # Fit the RAM latency from *all* original valid IQ, with only the two
    # documented marker LSBs masked at its output. Keep a unique solution.
    payload_mask = ((1<<64)-1) ^ (0x10001<<32)
    incoming={int(t):int(i+q,16)&payload_mask for t,v,i,q,_,_ in fronts if int(v)}
    matches=[d for d in range(10392*8-24,10392*8+25)
             if all(incoming.get(t-d)==(word&payload_mask) for t,word in baseline)]
    if len(matches)!=1: raise ValueError(f"Ambiguous measured RAM latency: {matches}")
    for n,(off_edge,on_edge) in enumerate(phases):
        start0,start1=[m["agc_starts"][n] for m in modes]
        if [lanes[k][n][0][0] for k in range(5)] != [start0,start0,start1,start1,start1]:
            raise ValueError("Marker does not match the original closed-loop experiment")
        center=(off_edge+matches[0]-start0)//RF_PER_WORD
        roi=(center-16,center+222)
        result=event[n]
        result["off"]=compare_pair(lanes,n,0,1,roi)
        result["on"]=compare_pair(lanes,n,2,3,roi)
        result["on_first_increment"]=compare_pair(lanes,n,4,3,roi)
        result["on_second_increment"]=compare_pair(lanes,n,2,4,roi)
        for mode in ("off","on"):
            result[mode+"_steps_db"]=[20*math.log10(new/oldcode) for _,oldcode,new in result[mode+"_steps"]]
        left=result["off"]["first_changed"];right=result["on"]["first_changed"]
        if left and right:
            delta=right["slot_word"]-left["slot_word"]
            result["unshifted_difference"]=dict(ofdm_symbols=right["ofdm_symbol"]-left["ofdm_symbol"],
                   paired_words=delta, paired_words_after_subtracting_known_four=delta-4)
        result["off_has_visible_step"]=left is not None
        result["on_has_visible_step"]=right is not None
    for stage,directory in (("filter",fir),("packet",ram)):
        for tool in ("xvhdl","xvlog","xelab","xsim"):
            shutil.copyfile(directory/(tool+".stdout"),out/(stage+"_"+tool+".stdout"))
    with gzip.GzipFile(filename=str(out/"packet_words.tsv.gz"),mode="wb",mtime=0) as stream:
        stream.write((ram/"packet_words.tsv").read_bytes())
    shutil.copyfile(fir/"pairs.tsv",out/"filter_pairs.tsv")
    receipts=[root/"comm_off/RECEIPT.json",root/"comm_on_center/RECEIPT.json",fb/"RECEIPT.json",src/"RECEIPT.json"]
    result=dict(status="MEASURED",scope="COMM, identical ADC, actual gain codes and installed HBF, original OFF and A2 ON packet RAM, fixed original candidate events",
             units="zero-based OFDM symbols and valid 64-bit paired words at demod input, including CP",
             adc_sha256=digest(adcpath),source_receipts={str(x.relative_to(SUB)):digest(x) for x in receipts},
             ram_input_to_off_valid_ticks=matches[0],full_original_off_words_verified=len(baseline),
             off_full_front_checked_per_segment=observations,prerolls_rf=[2048,4096],
             words_after_known_four="coordinate comparison only; reported original word indices are unadjusted",
             episodes=list(event.values()), actual_source_hashes=dict(filter=sources1,packet=sources2),
             artifacts={p.name:digest(p) for p in out.iterdir() if p.is_file() and p.name!="work.txt"})
    write_json(out/"RECEIPT.json",result)
    for window in result["episodes"]:
        print(window["ordinal"],window["off"],window["on"],flush=True)


if __name__=="__main__":
    main()
