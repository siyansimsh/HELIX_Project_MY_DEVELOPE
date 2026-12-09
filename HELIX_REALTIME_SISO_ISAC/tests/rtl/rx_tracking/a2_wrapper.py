"""End-to-end SSB wrapper test with real AXI programming and natural PSS candidates."""
import argparse
import gzip
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from boundary_capture import HERE,SUB,SLOT,tx_evidence,idle_samples,make_stimulus,rx
from guard32 import sha,dump
from raw_pack import pack_frame

RTL=SUB/"src/rtl/rx_tracking"
sys.path.insert(0,str(RTL))
from prepare_a2 import LEGACY,overlay


def inputs(work,n,fixture,role):
    if role == "COMM":
        if n != 2 or fixture != "matched":
            raise ValueError("The archived COMM fixture is a two-copy camera TB")
        parent = SUB / "results/rx_tracking_boundary_003"
        capture = parent / "tx_comm2"
        reference = parent / "comm_front"
        record = json.loads((reference / "RECEIPT.json").read_bytes())
        first, last, digests, dac = tx_evidence(capture, n)
        idle = idle_samples(capture, first, last, 2*SLOT)
        clocks = make_stimulus(work, first, last, digests, dac, 19, idle)
        if clocks < record["ticks"] or sha(work/"adc.bin") != record["adc_sha256"]:
            raise ValueError("Reconstructed COMM ADC differs from the frozen baseline")
        if sha(capture/"RECEIPT.json") != record["tx_receipt_sha256"]:
            raise ValueError("COMM TX replay identity")
        identity = dict(fixture=fixture, role=role, adc=record["adc_sha256"],
                        tx_waveform=record["waveform_sha256"], tx_receipt=record["tx_receipt_sha256"],
                        baseline=sha(reference/"RECEIPT.json"))
        return (record["ticks"], record["tx_source_rise"], record["tx_source_fall"], 10392,
                reference, identity)
    if fixture=="historic":
        if n not in (16,64):raise ValueError("Archived nominal AGC fixtures exist for 16/64")
        base=SUB/"results/p3pduA_agc_fix_001"
        source=base/f"RX_normal{n}.json"
        parent=json.loads(source.read_bytes())
        adc=Path(parent["work"])/"adc.bin"
        if sha(adc)!=parent["stim_sha256"]:raise ValueError("Archived ADC mismatch")
        (work/"adc.bin").symlink_to(adc)
        rise=32768+round(.18*245760000)%32768
        return (parent["adc_clocks"],rise,rise+n*SLOT,10447,base/f"normal{n}_raw",
                dict(fixture=fixture,baseline=sha(source),adc=sha(adc),coordinate="original nominal AGC XSim, 4 ns clock"))
    parent=SUB/"results/rx_tracking_boundary_001"
    source=parent/f"tx{n}_allbus" if n<=2 else SUB/f"results/p3pdu_tx{n}_001"
    first,last,hashes,reference=tx_evidence(source,n)
    idle_source=source if n<=2 else parent/"tx2_allbus"
    idle_n=json.loads((idle_source/"RECEIPT.json").read_bytes())["n"]
    initial,end,_,_=tx_evidence(idle_source,idle_n)
    if initial!=first:raise ValueError("TX origin mismatch")
    idle=idle_samples(idle_source,initial,end,2*SLOT)
    clocks=make_stimulus(work,first,last,hashes,reference,19,idle)
    # One clear slot past the true TX end covers the complete delayed last grid and quiet center.
    stop=last+1-idle[0]+SLOT
    if stop>clocks:raise ValueError("insufficient captured IQ tail")
    ref=SUB/"results/rx_tracking_boundary_002/frame101_tail" if n==2 else None
    return (stop,first-idle[0],last+1-idle[0],10392,ref,dict(fixture=fixture,n=n,
        tx_receipt=sha(source/"RECEIPT.json"),tx_frames_sha256=hashes,tx_reference=sha(reference),
        idle_trace=sha(idle_source/"idle_bus.rle"),adc=sha(work/"adc.bin"),
        coordinate="matched finite digital TX/RX, 19 ticks of modeled propagation, 4.069 ns RF tick"))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("n",type=int,choices=[1,2,16,64])
    parser.add_argument("mode",choices=["ON","OFF"])
    parser.add_argument("output",type=Path)
    parser.add_argument("--fixture",choices=["matched","historic"],default="matched")
    parser.add_argument("--role", choices=["SENSE","COMM"], default="SENSE")
    a=parser.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-a2-wrapper-"))
    (out/"work.txt").write_text(str(work)+"\n")
    wrappers=work/"wrappers";overlay(wrappers)
    ticks,rise,fall,delay,reference,identity=inputs(work,a.n,a.fixture,a.role)
    dump(out/"INPUTS.json",identity)
    vhdl=[rx.BUILD/"ipshared/9ecb/src/vt_single_sync.vhd",RTL/"a2_config_link.vhd",
          RTL/"a2_tracker.vhd",RTL/"a2_packet_sync.vhd",wrappers/"SSB_AXI_LITE.vhd",wrappers/"SSB_TOP_v2_wrp.vhd"]
    ver=[LEGACY/"stamp_from_trigger.sv",RTL/"a2_snapshot.sv",wrappers/"telemetry.sv",RTL/"a2_tx_envelope.sv"]
    hashes=rx.compile_sim(work,HERE/"a2_wrapper_tb.sv","a2_wrapper_tb",extra_vhdl=vhdl,extra_verilog=ver)
    (work/"run.tcl").write_text("run all\nquit\n")
    args=[f"N={a.n}",f"MODE={int(a.mode=='ON')}",f"RISE={rise}",f"FALL={fall}",f"DELAY={delay}",f"CYCLES={ticks}"]
    if a.fixture=="historic":args.append("HISTORIC")
    rx.sim(work,"xsim","rx","-tclbatch","run.tcl",*[part for arg in args for part in ("-testplusarg",arg)])
    for name in ("xvhdl.stdout","xvlog.stdout","xelab.stdout","xsim.stdout","events.tsv"):
        shutil.copyfile(work/name,out/name)
    with (work/"effective_gain.tsv").open("rb") as src, (out/"effective_gain.tsv.gz").open("xb") as dst:
        with gzip.GzipFile(fileobj=dst,mode="wb",mtime=0) as zipped:
            shutil.copyfileobj(src,zipped)
    if "A2_WRAPPER_END" not in (out/"xsim.stdout").read_text():
        raise ValueError("wrapper test did not reach final counts")
    events=[row.split() for row in (out/"events.tsv").read_text().splitlines()]
    values=lambda key:[int(row[1]) for row in events if row[0]==key]
    stamps=[int(row[2]) for row in events if row[0]=="FIFO"]
    opens=values("AGC_START")
    assert len(stamps)==len(opens)==a.n and values("FIFO")==list(range(1,a.n+1))
    if a.mode=="ON": assert all(y-x==SLOT for x,y in zip(stamps,stamps[1:]))
    frames=[]
    with (work/"fft.hex").open() as f:
        for i in range(a.n):
            raw=pack_frame(bytes.fromhex("".join(f.readline().strip() for _ in range(12180))))
            path=out/f"Packet_{i}.bin";path.write_bytes(raw)
            same=raw==(reference/path.name).read_bytes() if reference else None
            frames.append(dict(sha256=hashlib.sha256(raw).hexdigest(),baseline_equal=same))
            if a.mode=="OFF" and reference:assert same,(i,frames[-1])
        assert not f.read()
    dump(out/"RECEIPT.json",dict(status="PASS",scope="AXI to complete SSB/demod and back to AXI FIFO",
         mode=a.mode,role=a.role,n=a.n,fixture=identity,stamps=stamps,agc_opens=opens,agc_finishes=values("AGC_FINISH"),
         count=values("COUNT"),offset=values("OFFSET"),frames=frames,source_hashes=hashes,
         gain_trace_sha256=sha(out/"effective_gain.tsv.gz")))


if __name__=="__main__":
    main()
