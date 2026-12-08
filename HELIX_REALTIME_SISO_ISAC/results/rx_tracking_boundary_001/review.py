"""Reconcile frozen first-gate evidence without starting XSim or opening a DCP."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
SUB = ROOT.parents[1]
sys.path.insert(0, str(SUB / "tests/rtl/rx_tracking"))
from check_boundary import inspect


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def review():
    approval_path = ROOT / "APPROVAL.json"
    approval = read(approval_path)
    design = ROOT.parent / "rx_tracking_design_001/PLAN.md"
    assert sha(design) == approval["design_sha256"]
    edges_path = ROOT / "admission_edges_003/RECEIPT.json"
    edges = read(edges_path)
    for source, fingerprint in edges["sources"].items():
        assert sha(SUB / source) == fingerprint
    assert sha(edges_path.parent / "xsim.stdout") == edges["log_sha256"]
    rows = [(r["n"], r["anchor"], r["stretch"], r["fifo"], r["lost"]) for r in edges["rows"]]
    assert rows == [(2,83271,1,2,0), (2,0,0,2,0), (2,0,1,3,0), (16,0,1,17,0), (64,0,1,65,0)]
    cdc_path = ROOT / "cdc_bursts/RECEIPT.json"
    widths = read(cdc_path)["rows"]
    assert len(widths) == 40
    assert all(width==n*123776+(1 if phase==8 else -1 if phase==9 else 0)
               for n,phase,width in widths)
    n1_path = ROOT / "rx1_recorded/CAPTURE.json"
    n1 = read(n1_path)
    check = inspect(n1_path, 2, 5)
    assert n1["n"] == 1 and n1["packet_miter"]["matched_iq_words"] == 15472
    assert check["minimum_edge_margins"] == {"head":83234, "tail":40474, "quiet":83234}
    # The interface experiment's relative cadence is present in archived
    # receiver runs. Their absolute phase with respect to a new TX gate is
    # not supplied by these records.
    reference = {}
    for n in (16,64):
        path = ROOT.parent / f"p3pduA_agc_fix_001/RX_normal{n}.json"
        record = read(path)
        stamps = record["windows"]
        assert record["status"] == "PASS" and len(stamps) == n
        assert [s-stamps[0] for s in stamps] == [j*123776 for j in range(n)]
        reference[str(n)] = dict(path=str(path.relative_to(SUB)), sha256=sha(path),
                                 original_first_marker=stamps[0], intervals=n-1, interval_ticks=123776)
    stop = {}
    for name in ("rx2_allbus", "rx16_allbus", "rx64_allbus", "tx16_allbus", "tx64_allbus", "tx_comm2_allbus"):
        path = ROOT / name / "STOPPED.json"
        record = read(path)
        assert record["status"] == "STOPPED_AT_FIRST_GATE" and not record["completed_xsim"]
        if name.startswith("rx"):
            assert sha(path.parent / "PREFIX.tsv") == record["prefix_sha256"]
        stop[name] = {"sha256":sha(path), "persisted_events":record.get("persisted_events")}
    archived_path = ROOT / "ARCHIVED_REPLAY.json"
    archived = read(archived_path)
    assert sha(ROOT / "CAPTURE_BOUNDS.tsv") == archived["source_sha256"]
    assert (archived["roles"]["SENSE"]["bursts"], archived["roles"]["COMM"]["bursts"]) == (226,225)
    vendor = Path("/home/lab609/Xilinx/Vivado/2022.2/data/ip/xpm/xpm_cdc/tcl/xpm_cdc_single.tcl")
    assert "set_false_path -to [get_cells syncstages_ff_reg[0]]" in vendor.read_text()
    return dict(decision="STOP_BEFORE_TRACKING_RTL", stage="finite burst boundary",
                approval=approval, scope="offline; no board or RF",
                unconditional_max_n="counterexample at the aligned detector-event interface",
                physically_observed_extra_stamp=None,
                edge_sources={"candidate":"test stimulus", "gate":"XPM simulation", "decision":"K=2 plan scoreboard",
                              "output":"real baseline timestamp logic and FIFO including readout"},
                fifo_rows=edges["rows"], xpm_width_cases=len(widths), first_hop_constraints={"path":str(vendor),"sha256":sha(vendor)},
                n1_detector_loop=dict(first_tx_valid=n1["first_tx_valid"], first_tx_invalid=n1["first_tx_invalid"],
                                      marker=check["anchor"], next_quiet=check["first_quiet_center"],
                                      last_grid_beat=check["last_grid_tlast"], minimum_margins=check["minimum_edge_margins"],
                                      packet_miter=n1["packet_miter"]),
                min_spacing_count_formula="For a non-empty [0,W), first admitted at a, subsequent centers at least T apart: 1+floor((W-1-a)/T). For W=N*T+delta, a>=max(delta,0) is sufficient to cap the count.",
                conditional_aperture_d_ticks=[37,123745], conditional_archives=archived["roles"],
                reference_cadence_only=reference, stopped_jobs=stop,
                not_started=["candidate RTL", "candidate unit/full XSim", "OOC", "implementation", "image", "physical acceptance"],
                input_sha256={str(p.relative_to(SUB)):sha(p) for p in (design, approval_path, edges_path, cdc_path, n1_path,
                                   archived_path, ROOT/"FIELD_REFERENCE.json", ROOT/"PARENT.tsv", ROOT/"SOURCE_EQUIVALENCE.tsv")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path)
    dest = parser.parse_args().output
    doc = review()
    if dest:
        with dest.open("x") as f:
            f.write(json.dumps(doc, indent=2)+"\n")
    else:
        assert read(ROOT/"REVIEW.json") == doc
    print(doc["decision"], "FIFO", [r["fifo"] for r in doc["fifo_rows"]])
