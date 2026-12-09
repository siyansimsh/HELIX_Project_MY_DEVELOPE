"""Check independent K=1..4 acquisition/loss, inclusive candidates, and IQ continuity."""
import shutil
import sys
import tempfile
from pathlib import Path
from boundary_capture import HERE,SUB,rx
from guard32 import dump,rows,sha

out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-a2-controls-"))
rtl=SUB/"src/rtl/rx_tracking/a2_tracker.vhd"
bench=HERE/"a2_controls_tb.sv"
rx.sim(work,"xvhdl","--2008",rtl)
rx.sim(work,"xvlog","--sv",bench)
rx.sim(work,"xelab","work.a2_controls_tb","--mt","off","-s","ctrl")
(work/"run.tcl").write_text("run all\nquit\n")
rx.sim(work,"xsim","ctrl","-tclbatch","run.tcl")
for name in ("xvhdl","xvlog","xelab","xsim"):
    shutil.copyfile(work/(name+".stdout"),out/(name+".stdout"))
log=(out/"xsim.stdout").read_text()
passed="A2_CONTROLS_END" in log and len(rows(log,"K_RESULT"))==4
dump(out/"RECEIPT.json",dict(status="PASS" if passed else "FAIL",results=rows(log,"K_RESULT"),
                             tracker_sha256=sha(rtl),bench_sha256=sha(bench),stdout_sha256=sha(out/"xsim.stdout")))
if not passed:raise ValueError("tracker control scoreboard failed")
