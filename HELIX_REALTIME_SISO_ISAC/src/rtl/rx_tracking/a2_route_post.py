"""Finish the post-route reports of an already-routed A2 attempt; never place, route or write a bitstream.

Steps, one Vivado at a time: ROUTE.json from the saved reports, the reopened path tables
(a2_route_post.tcl), the same no-waiver CDC command on the frozen parent and on the candidate
(a2_cdc.tcl), then the CDC grading (a2_cdc_review.py). Nothing already in the route directory
is overwritten: CDC tables go to <route>/post_NNN, the parent CDC to <root>/parent_cdc.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from a2_package import SUB, ROUTED_P3PDUA, parent, sha

RTL = Path(__file__).resolve().parent
ROOT = SUB / "results/rx_tracking_a2_impl_001"
PARENT = SUB / "results/p3pduA_agc_fix_001"
VIVADO = "/home/lab609/Xilinx/Vivado/2022.2/bin/vivado"
TAIPEI = ZoneInfo("Asia/Taipei")
TIMEOUT_S = 2 * 3600


def save(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


class Job:
    def __init__(self, folder):
        self.folder = folder
        self.stages = folder / "STAGES.jsonl"

    def stage(self, name, **fields):
        row = dict(time=datetime.now(TAIPEI).isoformat(), stage=name, **fields)
        with self.stages.open("a") as stream:
            print(json.dumps(row), file=stream)
        print(row, flush=True)

    def vivado(self, folder, name, tcl, *args):
        # One Vivado at a time: refuse to start while another of this user's Vivado runs.
        mine = subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", "unwrapped/lnx64.o/vivado"],
                              capture_output=True, text=True).stdout.split()
        if mine:
            raise RuntimeError(f"Another Vivado of this user is running: {mine}")
        command = [VIVADO, "-mode", "batch", "-log", name + ".log", "-journal", name + ".jou",
                   "-source", str(RTL / tcl), "-tclargs", *map(str, args)]
        self.stage(name, directory=str(folder), command=command)
        with (folder / (name + ".stdout")).open("x") as stream:
            subprocess.run(["timeout", "--kill-after=30s", str(TIMEOUT_S), *command],
                           cwd=folder, stdout=stream, stderr=subprocess.STDOUT, check=True)
        self.stage(name + "_done")


def summary(path):
    """Design timing summary row, parsed exactly like p3pdua/package.py route()."""
    text = path.read_text()
    row = re.search(r'WNS\(ns\).*?\n\s*-+[^\n]*\n([^\n]+)', text, re.S)[1].split()
    keys = ['wns', 'tns', 'setup_failing', 'setup_total', 'whs', 'ths', 'hold_failing', 'hold_total',
            'wpws', 'tpws', 'pw_failing', 'pw_total']
    return dict(zip(keys, map(float, row), strict=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("route", type=Path, help="routed attempt directory, e.g. route_001")
    parser.add_argument("--post", default="post_001")
    args = parser.parse_args()
    route = args.route.resolve()
    attempt = int(re.fullmatch(r"route_(\d{3})", route.name)[1])
    post = route / args.post
    base = ROOT / "parent_cdc"
    dcp = route / "a2_routed.dcp"
    if os.getpriority(os.PRIO_PROCESS, 0) < 10 or len(os.sched_getaffinity(0)) > 4:
        raise RuntimeError("Launch with nice 10 and a maximum of four assigned CPUs")
    if route.parent != ROOT or sha(PARENT / "p3pdua_routed.dcp") != ROUTED_P3PDUA:
        raise RuntimeError("Unexpected route directory or parent routed checkpoint")
    post.mkdir()
    job = Job(post)
    try:
        routed_sha = sha(dcp)
        job.stage("start", route=str(route), routed_sha256=routed_sha, affinity=sorted(os.sched_getaffinity(0)),
                  nice=os.getpriority(os.PRIO_PROCESS, 0),
                  scripts={p.name: sha(p) for p in (RTL / "a2_route_post.tcl", RTL / "a2_cdc.tcl",
                                                    RTL / "a2_cdc_review.py", Path(__file__))})
        # Same content and identities as the driver's ROUTE.json; it was never written.
        result = parent.route(route, PARENT)
        result.update(attempt=attempt, parent_sha256=ROUTED_P3PDUA, candidate_sha256=routed_sha)
        save(route / "ROUTE.json", result)
        job.stage("ROUTE_JSON", closed=result["closed"], timing=result["timing_ns"])
        job.vivado(post, "a2_route_post", "a2_route_post.tcl", dcp, post)
        original, reopened = summary(route / "route_timing.rpt"), summary(post / "route_timing_reopen.rpt")
        if original != reopened:
            raise RuntimeError(f"Reopened timing differs from route_timing.rpt: {original} vs {reopened}")
        job.stage("REOPEN_TIMING_MATCH", timing=reopened)
        base.mkdir()
        job.vivado(base, "parent_cdc", "a2_cdc.tcl", PARENT / "p3pdua_routed.dcp", base, "parent")
        job.vivado(post, "candidate_cdc", "a2_cdc.tcl", dcp, post, "candidate")
        job.stage("cdc_review")
        with (post / "cdc_review.stdout").open("x") as stream:
            subprocess.run([sys.executable, "-B", str(RTL / "a2_cdc_review.py"), str(base), str(post),
                            "--routed-dcp", str(dcp)], cwd=post, stdout=stream, stderr=subprocess.STDOUT,
                           check=True)
        cdc = json.loads((post / "CDC_REVIEW.json").read_bytes())
        ssb_new, ssb_old = parent.resources(route / "ssb_util.rpt"), parent.resources(base / "ssb_util.rpt")
        if sha(dcp) != routed_sha:
            raise RuntimeError("Routed checkpoint changed during the post-route reports")
        outcome = dict(status="POST_ROUTE_REPORTS_DONE", route_closed=result["closed"], cdc_status=cdc["status"],
                       routed_sha256=routed_sha, reopened_timing_matches=True,
                       ssb_resources=ssb_new, parent_ssb_resources=ssb_old,
                       ssb_resources_delta={k: ssb_new[k] - ssb_old[k] for k in ssb_new},
                       route_json_sha256=sha(route / "ROUTE.json"),
                       cdc_review_sha256=sha(post / "CDC_REVIEW.json"), boot="NOT_STARTED")
    except Exception as error:
        outcome = dict(status="STOPPED", reason=str(error), boot="NOT_STARTED")
        save(post / "POST_RESULT.json", outcome)
        job.stage("STOPPED", reason=str(error))
        raise
    save(post / "POST_RESULT.json", outcome)
    job.stage("DONE", **{k: outcome[k] for k in ("status", "route_closed", "cdc_status")})


if __name__ == "__main__":
    main()
