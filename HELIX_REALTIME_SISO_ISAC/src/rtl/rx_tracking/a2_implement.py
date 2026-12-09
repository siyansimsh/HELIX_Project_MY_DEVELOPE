"""Run the approved A2 implementation and CDC reports offline, stopping before bitstream."""
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from a2_package import SUB, ROUTED_P3PDUA, parent, sha

RTL = Path(__file__).resolve().parent
ROOT = SUB / "results/rx_tracking_a2_impl_001"
JOB = ROOT / "implementation_background_001"
BOARD = ROOT / "board"
LINK = ROOT / "link_002"
PARENT = SUB / "results/p3pduA_agc_fix_001"
VIVADO = "/home/lab609/Xilinx/Vivado/2022.2/bin/vivado"
TAIPEI = ZoneInfo("Asia/Taipei")
DEADLINE = datetime(2026, 12, 12, 18, tzinfo=TAIPEI).timestamp()


def save(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def stage(name, **fields):
    row = dict(time=datetime.now(TAIPEI).isoformat(), stage=name, **fields)
    with (JOB / "STAGES.jsonl").open("a") as stream:
        print(json.dumps(row), file=stream)
    print(row, flush=True)


def execute(folder, name, command):
    remaining = int(DEADLINE - time.time())
    if remaining <= 0:
        raise RuntimeError("Checkpoint 2 deadline reached")
    stage(name, directory=str(folder), command=list(map(str, command)))
    with (folder / (name + ".stdout")).open("x") as stream:
        subprocess.run(["timeout", "--kill-after=30s", str(remaining), *command],
                       cwd=folder, stdout=stream, stderr=subprocess.STDOUT, check=True)


def vivado(folder, name, tcl, *args):
    execute(folder, name, [VIVADO, "-mode", "batch", "-log", name + ".log", "-journal",
                           name + ".jou", "-source", RTL / tcl, "-tclargs", *args])


def main():
    if os.getpriority(os.PRIO_PROCESS, 0) < 10 or len(os.sched_getaffinity(0)) > 4:
        raise RuntimeError("Launch with nice 10 and a maximum of four assigned CPUs")
    cp1 = ROOT / "CHECKPOINT1_REVISED.json"
    ooc = json.loads((BOARD / "OOC_RECEIPT.json").read_bytes())
    if (json.loads(cp1.read_bytes())["status"] != "PASS" or ooc["status"] != "PASS" or
            ooc["qualified_functional_checkpoint_sha256"] != sha(cp1) or
            ooc["child_dcp_sha256"] != sha(BOARD / "design_1_SSB_TOP_v3_0_0.dcp") or
            sha(PARENT / "p3pdua_routed.dcp") != ROUTED_P3PDUA):
        raise RuntimeError("Functional/OOC/parent identities do not match")
    LINK.mkdir()
    vivado(LINK, "a2_link", "a2_link.tcl", BOARD)
    for attempt in range(1, 4):
        route = ROOT / f"route_{attempt:03}"
        route.mkdir()
        vivado(route, "a2_route", "a2_route.tcl", LINK, str(attempt))
        result = parent.route(route, PARENT)
        result.update(attempt=attempt, parent_sha256=ROUTED_P3PDUA,
                      candidate_sha256=sha(route / "a2_routed.dcp"))
        save(route / "ROUTE.json", result)
        stage("ROUTED", attempt=attempt, closed=result["closed"], timing=result["timing_ns"])
        if result["closed"]:
            break
        counts = result["route"]
        if counts["fully routed nets"] != counts["routable nets"] or counts["nets with routing errors"]:
            raise RuntimeError("Incomplete routing; inspect this run")
    else:
        raise RuntimeError("Three completed timing strategies failed; stop A2")
    base = ROOT / "parent_cdc"
    base.mkdir()
    vivado(base, "parent_cdc", "a2_cdc.tcl", PARENT / "p3pdua_routed.dcp", base, "parent")
    vivado(route, "candidate_cdc", "a2_cdc.tcl", route / "a2_routed.dcp", route, "candidate")
    execute(route, "cdc_review", [sys.executable, "-B", RTL / "a2_cdc_review.py", base, route])
    cdc = json.loads((route / "CDC_REVIEW.json").read_bytes())
    if cdc["status"] != "PASS":
        raise RuntimeError("Routed CDC requires review; see CDC_REVIEW.json")
    return dict(status="ROUTE_AND_CDC_PASS", route=str(route), routed_sha256=result["candidate_sha256"],
                cdc_receipt_sha256=sha(route / "CDC_REVIEW.json"), boot="PENDING")


if __name__ == "__main__":
    try:
        result = main()
    except Exception as error:
        result = dict(status="STOPPED", reason=str(error), boot="PENDING")
        save(JOB / "IMPLEMENTATION_RESULT.json", result)
        stage("STOPPED", reason=str(error))
        raise
    save(JOB / "IMPLEMENTATION_RESULT.json", result)
    stage("DONE", **result)
