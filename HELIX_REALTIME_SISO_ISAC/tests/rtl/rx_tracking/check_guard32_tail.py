"""Compare a real frame101 tail and its nominal/right-edge confirmations in XSim."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile

from boundary_capture import HERE, SUB, SLOT, idle_samples, make_stimulus, tx_evidence, rx
from raw_pack import pack_frame


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    out=p.parse_args().output
    out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack32-tail-"))
    print(work,flush=True)
    tx=SUB/"results/rx_tracking_boundary_001/tx2_allbus"
    first,last,hashes,ref=tx_evidence(tx,2)
    idle=idle_samples(tx,first,last,2*SLOT)
    rise,fall=first-idle[0],last+1-idle[0]
    available=make_stimulus(work,first,last,hashes,ref,19,idle)
    # Continue one whole RF slot past the real TX fall, through the first
    # quiet center, its right edge and the last FFT output word.
    clocks=fall+SLOT
    assert available>=clocks
    bench=work/"guard32_compilation.sv"
    original=HERE/"boundary_tb.sv"
    wrapper=HERE/"guard32_tail_tb.sv"
    bench.write_text(original.read_text()+"\n"+wrapper.read_text())
    sources=rx.compile_sim(work,bench,"guard32_tail_tb")
    (work/"run.tcl").write_text("run all\nquit\n")
    options=("RF_PERIOD","CFO_BYPASS_REG","GATE_MITER","EXPECTED=2",
             f"RISE={rise+5}",f"FALL={fall+2}",f"CYCLES={clocks}")
    rx.sim(work,"xsim","rx","-tclbatch","run.tcl",
           *[a for item in options for a in ("-testplusarg",item)])
    for name in ("xsim.stdout","rx_events.tsv","packet_tail.tsv"):
        shutil.copyfile(work/name,out/name)
    log=(out/"xsim.stdout").read_text()
    if "TAIL_VERIFIED" not in log or "BOUNDARY_CAPTURE_END" not in log or "Fatal:" in log:
        raise RuntimeError(f"incomplete tail experiment: {work}")
    markers=list(map(int,re.findall(r"^TAIL_OPEN t=(\d+)$",log,re.M)))
    assert len(markers)==2 and markers[1]-markers[0]==SLOT
    right,remaining=map(int,re.search(r"^TAIL_RIGHT t=(\d+) remaining_high=(\d+)$",log,re.M).groups())
    assert right==markers[-1]+32 and remaining==fall+2-1-right and remaining>=0
    counts=list(map(int,re.search(r"^TAIL_VERIFIED packet_words=(\d+) after_fall=(\d+) grids=(\d+)$",log,re.M).groups()))
    assert counts[0]==2*15472 and counts[1]>0 and counts[2]==2
    last_words=[(int(t),int(i),word) for t,i,word in re.findall(r"^TAIL_GRID t=(\d+) ordinal=(\d+) word=([0-9a-fA-F]{16})$",log,re.M)]
    packet=[line.split() for line in (out/"packet_tail.tsv").read_text().splitlines()]
    assert [int(row[1]) for row in packet]==[15472,30944] and len(last_words)==2
    ref_grid=work/"reference_grid.hex"
    test_grid=work/"selected_grid.hex"
    frames=[]
    with ref_grid.open() as rf, test_grid.open() as tf:
        for i,(t,ordinal,last_word) in enumerate(last_words):
            r=bytes.fromhex("".join(rf.readline().strip() for _ in range(12180)))
            s=bytes.fromhex("".join(tf.readline().strip() for _ in range(12180)))
            assert len(r)==97440 and r==s and s[-8:].hex()==last_word.lower() and ordinal==i+1
            wire=pack_frame(s)
            assert len(wire)==97440
            with (out / f"Packet_{i}.bin").open("xb") as saved:
                saved.write(wire)
            frames.append(dict(ordinal=ordinal,marker=markers[i],packet_tlast_tick=int(packet[i][0]),
                    packet_last_IQ_word=packet[i][2],fft_tlast_tick=t,fft_last_IQ_word=last_word,
                    wire_last_8_bytes=wire[-8:].hex(),raw_bytes=len(wire),
                    reference_fft_sha256=hashlib.sha256(r).hexdigest(),
                    scheduled_fft_sha256=hashlib.sha256(s).hexdigest(),wire_sha256=hashlib.sha256(wire).hexdigest()))
        assert not rf.read() and not tf.read()
    assert int(packet[-1][0])>fall+5 and last_words[-1][0]>fall+5
    lower_quiet=markers[-1]+SLOT-32
    assert lower_quiet>fall+5 and lower_quiet+64<clocks
    result=dict(status="PASS",scope="OFFLINE_MATCHED_TWO_COPY_FRAME101_RX_RTL",
         model="actual finite TX DAC vectors, digital baseband transport, 19 ticks modeled delay; RFDC analog path unmeasured",
         guard="first qualified C; 32 prior high samples; align checked at marker",
         confirmations="second actual aligned C delayed 32 ticks only on confirmation path; scheduled packet opens at center",
         clock_period_ps=4069,n=2,source_tx_rise=rise,source_tx_fall=fall,
         gate_rise=rise+5,gate_fall=fall+2,first_raw_to_open=markers[0]-int(re.search(
                 r"^PSS\s+(\d+)",(out/"rx_events.tsv").read_text(),re.M)[1]),centers=markers,
         last_confirmation_tick=right,worst_right_margin_ticks=remaining,
         min_first_quiet_aperture_gap_ticks=lower_quiet-(fall+5),
         simulated_ticks=clocks,compared_packet_words=counts[0],compared_after_fall=counts[1],
         baseline_packet_and_fft_each_word_equal=True,frames=frames,tx_dac_frame_sha256=hashes,
         tx_receipt_sha256=rx.sha(tx/"RECEIPT.json"),idle_sha256=rx.sha(tx/"idle_bus.rle"),
         adc_sha256=rx.sha(work/"adc.bin"),baseline_bench_sha256=rx.sha(original),tail_bench_sha256=rx.sha(wrapper),
         xsim_sha256=rx.sha(out/"xsim.stdout"),compiled_sha256=sources)
    (out/"RECEIPT.json").write_text(json.dumps(result,indent=2)+"\n")
    print("two actual grids equal through final IQ",frames[-1]["wire_sha256"],flush=True)


if __name__=="__main__":
    main()
