"""Package an accepted routed A2 candidate, then compare extracted ZynqMP partitions."""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[2]
spec = importlib.util.spec_from_file_location("p3pdua_package", HERE.parent / "p3pdua/package.py")
parent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parent)
sha = parent.sha
BOOT_P3PDUA = "af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb"
ROUTED_P3PDUA = "8482b8f5a6d29fe92a503cf83c4ceac746dba737d428e4e609a9aced93c34cfb"


def check_inputs(path, expected):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    if len(rows) != len(expected) or {row["role"] for row in rows} != set(expected):
        raise ValueError(f"Unexpected design input list in {path}")
    for row in rows:
        file, pinned = expected[row["role"]]
        if Path(row["path"]) != file or row["sha256"] != pinned or sha(file) != pinned:
            raise ValueError(f"Changed {row['role']} input at {path}")


def ila_map(path):
    cores = json.loads(path.read_bytes())["ltx_root"]["ltx_data"][0]["debug_cores"]
    return {core["name"]: dict(uuid=core["uuid"], pins=core["pins"])
            for core in cores if core["type"] == "ILA_V3"}


def clock_pair(path):
    clocks = {}
    for line in path.read_text().splitlines():
        columns = line.split()
        if columns and columns[0] in {"STARTPOINT_CLOCK", "ENDPOINT_CLOCK"}:
            clocks[columns[0]] = columns[-1]
    return {"launch": clocks["STARTPOINT_CLOCK"], "capture": clocks["ENDPOINT_CLOCK"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("implementation", type=Path)
    parser.add_argument("checkpoint1", type=Path)
    parser.add_argument("cdc_receipt", type=Path)
    parser.add_argument("--link-dir", type=Path, help="directory containing the actual link and its input receipts")
    args = parser.parse_args()
    out = args.implementation.resolve()
    ref = SUB / "results/p3pduA_agc_fix_001"
    prior = ref / "BOOT_P3PDUA.bin"
    old_dcp = ref / "p3pdua_routed.dcp"
    dcp = out / "a2_routed.dcp"
    board = args.checkpoint1.resolve().parent / "board"
    link_dir = args.link_dir.resolve() if args.link_dir else board
    if (sha(prior), sha(old_dcp)) != (BOOT_P3PDUA, ROUTED_P3PDUA):
        raise ValueError("P3PDUA identity")
    cdc = json.loads(args.cdc_receipt.read_bytes())
    if json.loads(args.checkpoint1.read_bytes())["status"] != "PASS" or cdc["status"] != "PASS" or cdc["routed_dcp_sha256"] != sha(dcp):
        raise ValueError("Missing or mismatched functional/CDC receipt")
    child = json.loads((board/"OOC_RECEIPT.json").read_bytes())
    lengths_path = board.parent / "REPLAY_LENGTHS.json"
    lengths = json.loads(lengths_path.read_bytes())
    if (lengths["status"] != "PASS" or [row["n"] for row in lengths["cases"]] != [1, 2, 16, 64] or
            any(sha(board.parent / row["receiver_receipt"]) != row["receiver_receipt_sha256"] for row in lengths["cases"])):
        raise ValueError("Nominal finite replay regression is incomplete")
    ssb = board/"design_1_SSB_TOP_v3_0_0.dcp"
    if (child["status"]!="PASS" or child["child_dcp_sha256"]!=sha(ssb)
            or child["qualified_functional_checkpoint_sha256"]!=sha(args.checkpoint1)):
        raise ValueError("OOC receipt differs from functional checkpoint or linked child")
    baseline = json.loads((ref / "BOOT_MANIFEST.json").read_bytes())["hashes"]
    linked_parent = SUB / "results/p3pdu_build_001/p3p_linked.dcp"
    agc = ref / "design_1_automatic_gain_contr_0_0.dcp"
    linked = link_dir / "a2_linked.dcp"
    check_inputs(link_dir / "LINK_INPUTS.tsv", {
        "parent": (linked_parent, baseline[linked_parent.name]),
        "agc": (agc, baseline[agc.name]),
        "ssb": (ssb, child["child_dcp_sha256"])})
    check_inputs(out / "ROUTE_INPUTS.tsv", {
        "linked": (linked, sha(linked)), "incremental_reference": (old_dcp, ROUTED_P3PDUA)})
    probes = ila_map(out / "a2.ltx")
    prior_probes = ila_map(ref / "p3pdua.ltx")
    if set(probes) != set(prior_probes) or not probes:
        raise ValueError("ILA core list changed")
    ila = {name: dict(parent_uuid=prior_probes[name]["uuid"], uuid=core["uuid"],
                      same_pin_map=core["pins"] == prior_probes[name]["pins"])
           for name, core in probes.items()}
    route = parent.route(out, ref)
    if not route["closed"]:
        raise ValueError("Routed timing or route status failed")
    bit = out / "a2.bit"
    bif = out / "a2.bif"
    boot = out / "BOOT_P3PDUA_A2.bin"
    with bif.open("x") as f:
        source = (ref / "p3pdua.bif").read_text()
        old_bit = str(ref / "p3pdua.bit")
        if source.count(old_bit) != 1:
            raise ValueError("Unexpected baseline BIF")
        f.write(source.replace(old_bit, str(bit)))
    if boot.exists():
        raise FileExistsError(boot)
    subprocess.run([parent.parent.p31.BOOTGEN, "-arch", "zynqmp", "-image", bif, "-o", boot],
                   cwd=out, check=True)
    original = parent.parent.partitions(prior, out)
    candidate = parent.parent.partitions(boot, out)
    if set(original) != set(candidate):
        raise ValueError("Partition layout changed")
    partitions = {}
    for k, data in candidate.items():
        same = data == original[k]
        if same != (k != "PL"):
            raise ValueError(f"Partition identity: {k}")
        partitions[k] = {"bytes": len(data), "equal_parent": same,
                         "sha256": hashlib.sha256(data).hexdigest(),
                         "parent_sha256": hashlib.sha256(original[k]).hexdigest()}
    _, payload = parent.parent.bits.parse_bit(bit.read_bytes())
    if len(candidate["PL"]) != len(payload) or not all(candidate["PL"][j::4] == payload[3-j::4] for j in range(4)):
        raise ValueError("Packaged PL does not match the routed bitstream")
    manifest = dict(status="PACKAGED_OFFLINE", parent_boot_sha256=sha(prior),
        physical_validation="PENDING", rf_tick_hz=245760000, slot_ticks=123776,
        timestamp="Existing physical stamp_from_trigger edge. Tracking publishes M+32; no PL subtraction.",
        ram_words=dict(off=10392, on=10396), track_cfg_reset=2, conservatively_omitted_edge_cases=9,
        maximum_assumed_fall_latency_rx_ticks=32, reference_dcp_sha256=sha(old_dcp),
        route=route, partitions=partitions, ila=ila, artifacts={p.name:sha(p) for p in (
            boot,bif,bit,dcp,out/"a2.ltx",args.checkpoint1,args.cdc_receipt,board/"OOC_RECEIPT.json",lengths_path,
            ssb, link_dir/"TAPS.tsv", link_dir/"PARENT_BOUNDARY.tsv", link_dir/"LINK_INPUTS.tsv", out/"ROUTE_INPUTS.tsv",
            link_dir/"debug/INPUT_PROBES.tsv", linked, agc, linked_parent)})
    manifest["worst_clock_pairs"] = {
        name: clock_pair(out / f"{name}.rpt") for name in ("worst_setup", "worst_hold")
    }
    with (out / "BOOT_MANIFEST.json").open("x") as stream:
        json.dump(manifest, stream, indent=2)
        stream.write("\n")
    print(sha(boot), flush=True)


if __name__ == "__main__":
    main()
