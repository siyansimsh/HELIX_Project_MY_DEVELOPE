"""Capture the actual matched, two-copy frame101 packet input and an independent IQ oracle."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from boundary_capture import HERE, SUB, SLOT, idle_samples, make_stimulus, tx_evidence, rx
from raw_pack import pack_frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    out.mkdir(parents=True, exist_ok=False)
    work = Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-front-"))
    print(work, flush=True)
    prior = SUB / "results/rx_tracking_boundary_002/frame101_tail"
    last = json.loads((prior / "RECEIPT.json").read_text())
    tx = SUB / "results/rx_tracking_boundary_001/tx2_allbus"
    first, end, digests, ref = tx_evidence(tx, 2)
    idle = idle_samples(tx, first, end, 2*SLOT)
    assert make_stimulus(work, first, end, digests, ref, 19, idle) >= last["simulated_ticks"]
    assert rx.sha(work / "adc.bin") == last["adc_sha256"]
    origin = HERE / "boundary_tb.sv"
    tap = HERE / "compare_front_tap_tb.sv"
    combined = work / "front_tap.sv"
    combined.write_bytes(origin.read_bytes()+b"\n"+tap.read_bytes())
    sources = rx.compile_sim(work, combined, "compare_front_tap_tb")
    (work / "run.tcl").write_text("run all\nquit\n")
    args = ["RF_PERIOD","CFO_BYPASS_REG","GATE_MITER","EXPECTED=2",
            f"RISE={last['gate_rise']}",f"FALL={last['gate_fall']}",f"CYCLES={last['simulated_ticks']}"]
    rx.sim(work,"xsim","rx","-tclbatch","run.tcl",*[x for arg in args for x in ("-testplusarg",arg)])
    log = (work / "xsim.stdout").read_text()
    assert "BOUNDARY_CAPTURE_END" in log and "Fatal:" not in log
    hashes = []
    with (work / "fft.tsv").open() as file:
        for frame in last["frames"]:
            grid = [file.readline().split() for _ in range(12180)]
            assert [i for i,r in enumerate(grid) if r[2]=="1"] == [12179]
            raw = pack_frame(bytes.fromhex("".join(r[1] for r in grid)))
            digest = hashlib.sha256(raw).hexdigest()
            assert digest == frame["wire_sha256"] and raw == (prior/f"Packet_{len(hashes)}.bin").read_bytes()
            hashes.append(digest)
        assert not file.read()
    artifacts = {}
    for name in ("front.tsv","packet.tsv","fft.tsv"):
        with (work/name).open("rb") as source, (out/(name+".gz")).open("xb") as target:
            with gzip.GzipFile(filename="",mode="wb",fileobj=target,mtime=0) as compressed:
                shutil.copyfileobj(source,compressed)
        artifacts[name] = dict(sha256=rx.sha(work/name),gzip_sha256=rx.sha(out/(name+".gz")))
    shutil.copyfile(work/"xsim.stdout",out/"xsim.stdout")
    result = dict(status="PASS",scope="XSIM_P3PDUA_MATCHED_FRAME101_TWO_COPY",
                  baseline_receipt_sha256=rx.sha(prior/"RECEIPT.json"), tx_sha256=rx.sha(tx/"RECEIPT.json"),
                  adc_sha256=last["adc_sha256"], waveform_sha256=json.loads((tx/"RECEIPT.json").read_text())["fixture_sha256"],
                  tx_source_rise=first-idle[0],tx_source_fall=end+1-idle[0],ticks=last["simulated_ticks"],
                  wire_sha256=hashes,artifacts=artifacts,source_sha256=sources,tap_sha256=rx.sha(tap),
                  log_sha256=rx.sha(out/"xsim.stdout"))
    (out/"RECEIPT.json").write_text(json.dumps(result,indent=2)+"\n")
    print("matched frontend and both archived wire grids",hashes,flush=True)


if __name__=="__main__":
    main()
