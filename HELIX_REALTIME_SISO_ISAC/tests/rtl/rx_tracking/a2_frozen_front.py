"""Isolate packet alignment and FFT from a change in closed-loop AGC feedback."""
import argparse
import gzip
import json
import shutil
import tempfile
from pathlib import Path

from boundary_capture import HERE, SUB, rx
from guard32 import dump, rows, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=["COMM", "SENSE"])
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    name = "comm_front" if args.role == "COMM" else "frame101_front"
    original = SUB / "results/rx_tracking_boundary_003" / name
    parent = json.loads((original / "RECEIPT.json").read_bytes())
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = Path(tempfile.mkdtemp(prefix="claude-rxtrack-a2-frozen-"))
    (out / "work.txt").write_text(str(work) + "\n")
    inputs = {}
    for filename in ("front.tsv", "packet.tsv", "fft.tsv"):
        with gzip.open(original / (filename + ".gz"), "rb") as src, (work / filename).open("xb") as dst:
            shutil.copyfileobj(src, dst)
        inputs[filename] = sha(work / filename)
        if inputs[filename] != parent["artifacts"][filename]["sha256"]:
            raise ValueError(f"Unmatched {filename}")
    rtl = SUB / "src/rtl/rx_tracking"
    bench = HERE / "a2_frozen_front_tb.sv"
    sources = rx.compile_sim(work, bench, "a2_frozen_front_tb",
                             extra_vhdl=[rtl / "a2_tracker.vhd", rtl / "a2_packet_sync.vhd"])
    (work / "run.tcl").write_text("run all\nquit\n")
    rx.sim(work, "xsim", "rx", "-tclbatch", "run.tcl",
           "-testplusarg", f"CYCLES={parent['ticks']}",
           "-testplusarg", f"RISE={parent['tx_source_rise']+3}",
           "-testplusarg", f"FALL={parent['tx_source_fall']+3}")
    for tool in ("xvhdl", "xvlog", "xelab", "xsim"):
        shutil.copyfile(work / (tool + ".stdout"), out / (tool + ".stdout"))
    log = (out / "xsim.stdout").read_text()
    measured = rows(log, "FROZEN_END")
    success = measured == [{"packet": 30944, "fft": 24360, "grid": 2, "offset": 32}] and "Fatal:" not in log
    dump(out / "RECEIPT.json", dict(status="PASS" if success else "FAIL", role=args.role,
         scope="P3PDUA archived post-AGC IQ into production A2 packet RAM and OFDM FFT",
         monitored="all valid 64-bit IQ words with marker and TLAST at baseline tick +32",
         comparison=measured, waveform_sha256=parent["waveform_sha256"], original_adc=parent["adc_sha256"],
         reference_raw_sha256=parent["wire_sha256"], parent_receipt_sha256=sha(original / "RECEIPT.json"),
         inputs_sha256=inputs, sources_sha256=sources, log_sha256=sha(out / "xsim.stdout")))
    if not success:
        raise ValueError("Frozen frontend does not reproduce the parent data")


if __name__ == "__main__":
    main()
