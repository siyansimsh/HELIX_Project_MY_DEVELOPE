"""Run the aligned-candidate boundary experiment with the baseline stamp FIFO."""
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
    args = parser.parse_args()
    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    work = Path(tempfile.mkdtemp(prefix="claude-rxtracking-admission-"))
    print(work, flush=True)
    rtl = HERE.parents[2] / "src/rtl/p3plus"
    sources = [rtl / "stamp_from_trigger.sv", rtl / "telemetry.sv", HERE / "admission_edge_tb.sv"]
    sim(work, "xvlog", "--sv", *sources, TOOLS.parent / "data/verilog/src/glbl.v")
    sim(work, "xelab", "work.admission_edge_tb", "work.glbl", "--timescale", "1ns/1ps",
        "--mt", "off", "-L", "xpm", "-s", "admission")
    (work / "run.tcl").write_text("run all\nquit\n")
    sim(work, "xsim", "admission", "-tclbatch", "run.tcl")
    for tool in ("xvlog", "xelab", "xsim"):
        shutil.copyfile(work / f"{tool}.stdout", output / f"{tool}.stdout")
    log = (output / "xsim.stdout").read_text()
    if "ADMISSION_EXPERIMENT_END" not in log or "Fatal:" in log:
        raise RuntimeError(f"incomplete boundary experiment in {work}")
    rows = []
    for line in re.findall(r"^ADMISSION (.*)$", log, re.M):
        rows.append({key: int(value) for key, value in re.findall(r"(\w+)=(-?\d+)", line)})
    expected = [(2,0,1,2),(2,1,0,2),(2,1,1,3),(16,2,1,17),(64,2,1,65)]
    assert [(r["n"],r["scenario"],r["stretch"],r["fifo"]) for r in rows] == expected
    assert all(r["fifo"] == r["opens"] and r["lost"] == 0 for r in rows)
    receipt = dict(scope="OFFLINE_INTERFACE_COUNTEREXAMPLE",
                   result="COUNTEREXAMPLE_FOR_UNCONDITIONAL_MAX_N",
                   candidate_source="aligned C stimuli, no claim of a measured RF detector event at the first gate sample",
                   clock_excursion="zero-delay digital XPM model, 2 ps relative sampling phase change for stretch=1",
                   reference="approved timing rule at K=2, no production tracking RTL",
                   fifo="baseline p1_rx_records including actual 256x96 XPM FIFO; all entries checked by POP",
                   scenarios={"0":"within measured aperture","1":"one boundary C plus ordinary later candidates",
                              "2":"first C at gate opening and C confirmations for all N TX slots"},
                   sources={str(p.relative_to(HERE.parents[2])):sha(p) for p in sources},
                   log_sha256=sha(output / "xsim.stdout"), rows=rows)
    (output / "RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print([(r["n"], r["fifo"]) for r in rows], flush=True)


if __name__ == "__main__":
    main()
