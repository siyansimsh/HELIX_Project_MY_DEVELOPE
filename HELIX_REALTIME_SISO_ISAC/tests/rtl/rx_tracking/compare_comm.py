"""Match the archived camera TX input to its own finite DAC and RX frontend."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from boundary_capture import HERE, SUB, SLOT, idle_samples, make_stimulus, tx_evidence, rx
from guard32 import dump, sha
from raw_pack import pack_frame


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("tx",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-comm-"));print(work,flush=True)
    first,last,hashes,dac=tx_evidence(a.tx,2)
    idle=idle_samples(a.tx,first,last,2*SLOT)
    total=make_stimulus(work,first,last,hashes,dac,19,idle)
    s,end=first-idle[0],last+1-idle[0]
    # Keep the same post-TX horizon as the independent frame101 run.
    cycles=min(total,end+SLOT)
    bench=work/"front_tap.sv"
    bench.write_bytes((HERE/"boundary_tb.sv").read_bytes()+b"\n"+(HERE/"compare_front_tap_tb.sv").read_bytes())
    sources=rx.compile_sim(work,bench,"compare_front_tap_tb")
    (work/"run.tcl").write_text("run all\nquit\n")
    args=["RF_PERIOD","CFO_BYPASS_REG",f"CYCLES={cycles}"]
    rx.sim(work,"xsim","rx","-tclbatch","run.tcl",*[x for arg in args for x in ("-testplusarg",arg)])
    log=(work/"xsim.stdout").read_text()
    assert "BOUNDARY_CAPTURE_END" in log and "Fatal:" not in log
    artifacts={}
    for name in ("front.tsv","packet.tsv","fft.tsv"):
        with (work/name).open("rb") as src,(out/(name+".gz")).open("xb") as dst:
            with gzip.GzipFile(filename="",fileobj=dst,mode="wb",mtime=0) as compressed:
                shutil.copyfileobj(src,compressed)
        artifacts[name]=dict(sha256=sha(work/name),gzip_sha256=sha(out/(name+".gz")))
    grids=[]; packet=bytearray()
    with (work/"fft.tsv").open() as f:
        for line in f:
            t,word,final=line.split();packet.extend(bytes.fromhex(word))
            if final=="1":
                assert len(packet)==97440
                raw=pack_frame(packet);packet.clear()
                (out/f"Packet_{len(grids)}.bin").write_bytes(raw)
                grids.append(hashlib.sha256(raw).hexdigest())
    assert not packet
    tx=json.loads((a.tx/"RECEIPT.json").read_text())
    shutil.copyfile(work/"xsim.stdout",out/"xsim.stdout")
    shutil.copyfile(work/"rx_events.tsv",out/"rx_events.tsv")
    result=dict(status="PASS" if len(grids)==2 else "UNEXPECTED_BASELINE_GRID_COUNT",
                expected_grids=2,observed_grids=len(grids),scope="matched COMM stimulus/baseline observation",role="COMM",ticks=cycles,
                tx_source_rise=s,tx_source_fall=end,tx_receipt_sha256=sha(a.tx/"RECEIPT.json"),
                waveform_sha256=tx["fixture_sha256"],tx_dac_frame_sha256=hashes,adc_sha256=sha(work/"adc.bin"),
                wire_sha256=grids,artifacts=artifacts,sources=sources,runner_sha256=sha(Path(__file__)))
    dump(out/"RECEIPT.json",result)
    print("COMM baseline grids",grids,flush=True)

if __name__=="__main__":
    main()
