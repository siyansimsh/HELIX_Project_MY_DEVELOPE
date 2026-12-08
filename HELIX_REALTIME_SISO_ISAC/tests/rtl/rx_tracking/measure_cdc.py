"""Measure the rise and fall propagation of the proposed single-bit CDC in XSim."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "p3pdua"))
from check import TOOLS, sha, sim


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--burst-widths", action="store_true", help="measure N whole slots including sampling-edge variation")
    args = parser.parse_args()
    out = args.output
    out.mkdir(exist_ok=False, parents=True)
    work = Path(tempfile.mkdtemp(prefix="helix-track-cdc-"))
    top = "burst_cdc_tb" if args.burst_widths else "envelope_cdc_tb"
    bench = HERE / (top + ".sv")
    sim(work, "xvlog", "--sv", bench, TOOLS.parent / "data/verilog/src/glbl.v")
    sim(work, "xelab", "work." + top, "work.glbl", "--mt", "off", "-L", "xpm", "-s", "cdc")
    (work / "run.tcl").write_text("run all\nquit\n")
    sim(work, "xsim", "cdc", "-tclbatch", "run.tcl")
    log = (work / "xsim.stdout").read_text()
    for filename in ["xvlog.stdout", "xelab.stdout", "xsim.stdout"]:
        shutil.copyfile(work / filename, out / filename)
    if args.burst_widths:
        rows = [tuple(map(int, v)) for v in re.findall(r"^WINDOW n=(\d+) phase=(\d+) dest_edges=(\d+)$", log, re.M)]
        assert "BURST_CDC_PASS" in log and "Fatal:" not in log
        assert {(n, p) for n, p, _ in rows} == {(n, p) for n in (1, 2, 16, 64) for p in range(10)}
        assert len(rows) == 40 and all(w == n*123776 + (1 if p==8 else -1 if p==9 else 0) for n,p,w in rows)
        receipt = dict(result="PASS", scope="OFFLINE_XSIM_XPM_EDGE_SENSITIVITY", source_clock_period_ps=4069,
                       source_stages=1, destination_stages=3, testbench_sha256=sha(bench),
                       columns=["copies", "phase_case", "dest_high_edges"], rows=rows,
                       phase_cases="0..7 static; 8 leads at fall; 9 lags at fall; excursions are test stimuli",
                       physical_jitter_measured=False)
        (out / "RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n")
        print(len(rows), "pulse widths")
        return
    assert "CDC_PHASE_PASS" in log and "Fatal:" not in log
    rows = re.findall(r"^EDGE (\d+) (rise|fall) (\d+)$", log, re.M)
    assert len(rows) == 16
    for phase in range(8):
        edges = {e: int(t) for i, e, t in rows if int(i) == phase}
        assert set(edges) == {"rise", "fall"} and edges["rise"] == edges["fall"]
    receipt = dict(result="PASS", scope="OFFLINE_XSIM_XPM", testbench_sha256=sha(bench),
                   source_clock_period_ps=4070, source_stages=1, destination_stages=3,
                   latency_edges_ps=rows, digital_static_phase_only=True)
    (out / "RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(rows)


if __name__ == "__main__":
    main()
