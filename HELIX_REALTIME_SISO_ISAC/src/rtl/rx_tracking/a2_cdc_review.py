"""Grade the only added clock crossing against the routed P3PDUA baseline."""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

from a2_package import ROUTED_P3PDUA


def sha(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def endpoint_bits(pin):
    # Vivado groups adjacent bus endpoints into one row. Compare actual bits.
    match = re.search(r"\[(\d+):(\d+)\](?=/[^/]+$)", pin)
    if match is None:
        return [pin]
    first, last = map(int, match.groups())
    return [pin[:match.start()] + f"[{i}]" + pin[match.end():]
            for i in range(min(first, last), max(first, last) + 1)]


def read_cdc(path):
    clocks = {}
    endpoints = {}
    envelope = []
    for line in path.read_text().splitlines():
        if line.startswith("Source Clock:") or line.startswith("Destination Clock:"):
            label, value = line.split(":", 1)
            clocks[label] = value.strip()
            continue
        row = re.match(r"^\s*\d+\s+(CDC-\d+)\s+(Critical|Warning|Info)\s+", line)
        if not row:
            continue
        launch, dest = line.split()[-2:]
        if "/" not in dest or "/" not in launch:
            raise ValueError(f"Cannot identify both endpoints in {line}")
        source_clock, dest_clock = clocks["Source Clock"], clocks["Destination Clock"]
        for bit in endpoint_bits(dest):
            node = (source_clock, dest_clock, bit)
            endpoints.setdefault(node, set()).add((row[1], row[2]))
        if "/tx_observer/" in dest:
            envelope.append(dict(rule=row[1], severity=row[2], source_clock=source_clock,
                                 destination_clock=dest_clock, launch=launch, dest=dest, text=line.strip()))
    if not endpoints:
        raise ValueError(f"No classified endpoint in {path}")
    return endpoints, envelope


def table(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def timed(row, fields):
    try:
        return all(float(row[field]) >= 0 for field in fields)
    except ValueError:
        return False


def report_changes(old, new):
    added = []
    removed = []
    reclassified = []
    for (src, dst, pin) in sorted(old.keys() | new.keys()):
        key = src, dst, pin
        entry = dict(source_clock=src, destination_clock=dst, endpoint=pin)
        if key not in old:
            added.append(dict(entry, candidate=sorted(new[key])))
        elif key not in new:
            removed.append(dict(entry, parent=sorted(old[key])))
        elif new[key] != old[key]:
            reclassified.append(dict(entry, parent=sorted(old[key]), candidate=sorted(new[key])))
    return added, removed, reclassified


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path, help="comparison report directory for the frozen DCP")
    parser.add_argument("implementation", type=Path)
    parser.add_argument("--routed-dcp", type=Path,
                        help="routed candidate checkpoint, if not <implementation>/a2_routed.dcp")
    args = parser.parse_args()
    base = Path(__file__).resolve().parents[3] / "results/p3pduA_agc_fix_001/p3pdua_routed.dcp"
    out = args.implementation.resolve()
    if sha(base) != ROUTED_P3PDUA:
        raise ValueError("Wrong parent routed checkpoint")
    routed = args.routed_dcp.resolve() if args.routed_dcp else out/"a2_routed.dcp"
    routed_sha = sha(routed)
    for role, folder, dcp, pin in (("parent",args.parent,base,ROUTED_P3PDUA),
                                   ("candidate",out,routed,routed_sha)):
        if table(folder/"CDC_SOURCE.tsv") != [dict(role=role,dcp=str(dcp.resolve()),sha256=pin)]:
            raise ValueError(f"{role} report did not open the expected checkpoint")
    before, unexpected = read_cdc(args.parent / "cdc_compare.rpt")
    after, env = read_cdc(out / "cdc_compare.rpt")
    if unexpected or table(args.parent / "ENVELOPE_CHAIN.tsv"):
        raise ValueError("Parent already has an envelope crossing")
    added, removed, changed = report_changes(before, after)
    new_critical = [r for r in [*added, *changed] if any(s == "Critical" for _, s in
                    set(r["candidate"]) - set(r.get("parent", ())))]
    severity = {"Info": 0, "Warning": 1, "Critical": 2}
    worsened = [r for r in changed if max(severity[s] for _, s in r["candidate"])
                > max(severity[s] for _, s in r["parent"])]
    chain = table(out / "ENVELOPE_CHAIN.tsv")
    firsts = table(out / "CDC_PATHS.tsv")
    consumers = table(out / "COMMAND_RF_PATHS.tsv")
    unexpected_added = [r for r in added if "/tx_observer/" not in r["endpoint"]]
    gates = {
        "only_added_endpoint_is_envelope": len(added) == 1 and not unexpected_added,
        "one_info_single_bit": len(env) == 1 and env[0]["rule"] == "CDC-3" and env[0]["severity"] == "Info",
        "three_async_reg_stages": [r["stage"] for r in chain] == ["0","1","2"] and all(
            r["async_reg"].upper() in {"1","TRUE"} and timed(r, ["setup_slack_ns"]) for r in chain),
        "rf_stages_setup_and_hold": len(chain) == 3 and chain[0]["hold_slack_ns"] == "ASYNC_FIRST_STAGE"
                and all(timed(row, ["hold_slack_ns"]) for row in chain[1:]),
        "same_envelope_endpoint": bool(chain and env) and env[0]["dest"] == chain[0]["receiving_ff"] + "/D"
                and env[0]["source_clock"] == chain[0]["source_clock"]
                and env[0]["destination_clock"] == chain[0]["destination_clock"],
        "no_new_critical": not new_critical,
        "no_increased_severity_on_existing_endpoints": not worsened,
        "first_stages_covered": len(firsts) == 21 and all(
            r["async_reg"].upper() in {"1","TRUE"} and timed(r, ["first_slack","destination_slack"]) for r in firsts),
        "rf_consumers_normally_timed": len(consumers) == 20 and all(
            timed(r, ["setup_slack_ns","hold_slack_ns"]) for r in consumers),
    }
    inputs = [args.parent / "cdc_compare.rpt", args.parent / "ENVELOPE_CHAIN.tsv", out / "cdc_compare.rpt",
              out / "ENVELOPE_CHAIN.tsv", out / "CDC_PATHS.tsv", out / "COMMAND_RF_PATHS.tsv",
              args.parent/"CDC_SOURCE.tsv", out/"CDC_SOURCE.tsv"]
    receipt = dict(status="PASS" if all(gates.values()) else "REVIEW_REQUIRED", gates=gates,
                   scope="routed clock pair and capture endpoint comparison without waivers",
                   parent_routed_sha256=ROUTED_P3PDUA, routed_dcp=str(routed), routed_dcp_sha256=routed_sha,
                   parent_endpoints=len(before), candidate_endpoints=len(after),
                   added=added, removed=removed, reclassified=changed, new_critical=new_critical,
                   increased_severity=worsened,
                   envelope=env, physical_chain=chain, files={str(p):sha(p) for p in inputs})
    with (out/"CDC_REVIEW.json").open("x") as f:
        json.dump(receipt, f, indent=2)
        f.write("\n")
    print(receipt["status"], gates)


if __name__ == "__main__":
    main()
