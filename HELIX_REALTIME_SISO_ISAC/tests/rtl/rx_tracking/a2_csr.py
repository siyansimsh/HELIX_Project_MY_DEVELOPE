"""Exercise the real 4 KiB SSB CSR, baseline synchronizers, loss channel, and FIFO."""
import argparse
import shutil
import sys
import tempfile
from pathlib import Path
from boundary_capture import HERE, SUB, rx
from guard32 import dump, rows, sha

RTL = SUB / "src/rtl/rx_tracking"
sys.path.insert(0, str(RTL))
from prepare_a2 import LEGACY, overlay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = Path(tempfile.mkdtemp(prefix="claude-rxtrack-a2-csr-"))
    (out / "work.txt").write_text(str(work) + "\n")
    wrappers = work / "wrappers"
    overlay(wrappers)
    vhdl = [rx.BUILD / "ipshared/9ecb/src/vt_single_sync.vhd",
            RTL / "a2_config_link.vhd", wrappers / "SSB_AXI_LITE.vhd"]
    verilog = [LEGACY / "stamp_from_trigger.sv", RTL / "a2_snapshot.sv",
               wrappers / "telemetry.sv", HERE / "a2_csr_tb.sv",
               rx.TOOLS.parent / "data/verilog/src/glbl.v"]
    rx.sim(work, "xvhdl", "--2008", *vhdl)
    rx.sim(work, "xvlog", "--sv", *verilog)
    rx.sim(work, "xelab", "work.a2_csr_tb", "work.glbl", "--mt", "off",
           "--relax", "-L", "xpm", "-L", "unisims_ver", "-s", "csr")
    (work / "run.tcl").write_text("run all\nquit\n")
    rx.sim(work, "xsim", "csr", "-tclbatch", "run.tcl")
    for name in ("xvhdl", "xvlog", "xelab", "xsim"):
        shutil.copyfile(work / (name + ".stdout"), out / (name + ".stdout"))
    log = (out / "xsim.stdout").read_text()
    result = rows(log, "A2_CSR_END")
    valid = len(result)==1 and "Fatal:" not in log and "remains a black box" not in (out/"xelab.stdout").read_text()
    dump(out/"RECEIPT.json", dict(status="PASS" if valid else "FAIL", results=result,
         source_sha256={str(f): sha(f) for f in vhdl+verilog}, log_sha256=sha(out/"xsim.stdout")))
    if not valid:
        raise ValueError("CSR or RF scoreboard failed")


if __name__ == "__main__":
    main()
