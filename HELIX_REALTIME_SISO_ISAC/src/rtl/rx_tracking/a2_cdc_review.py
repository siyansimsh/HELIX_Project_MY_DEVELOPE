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


EXCEPTION = r"(False Path|Max Delay Datapath Only|Max Delay|Min Delay|Multicycle Path|Asynch Clock Groups|Exclusive Clock Groups|None)"


def read_cdc_exceptions(path):
    """Exception column of every classified row, keyed like read_cdc; unparsed rows are an error."""
    clocks = {}
    result = {}
    for line in path.read_text().splitlines():
        if line.startswith("Source Clock:") or line.startswith("Destination Clock:"):
            label, value = line.split(":", 1)
            clocks[label] = value.strip()
            continue
        if not re.match(r"^\s*\d+\s+CDC-\d+\s+(Critical|Warning|Info)\s+", line):
            continue
        m = re.search(r"\s\d+\s+" + EXCEPTION + r"\s+\S+\s+\S+\s*$", line)
        if m is None:
            raise ValueError(f"Cannot read the exception column in {line}")
        for bit in endpoint_bits(line.split()[-1]):
            result.setdefault((clocks["Source Clock"], clocks["Destination Clock"], bit), set()).add(m[1])
    return result


def bus_skew(path):
    """Every per-constraint bus-skew slack, plus the summary rows of named bundles."""
    text = path.read_text()
    status = re.findall(r"^Slack \((MET|VIOLATED)\)\s*:\s*(-?[\d.]+)ns", text, re.M)
    summary = text[text.index("1. Bus Skew Report Summary\n---"):text.index("2. Bus Skew Report Per Constraint\n---")]
    rows = [r for r in re.split(r"\n(?=\d+\s+\d+\s+\[)", summary) if re.match(r"\d+\s+\d+\s+\[", r)]
    named = {}
    for r in rows:
        for key, marker in (("command_bundle", "/b2/config_source/"), ("loss_snapshot", "/records/losses/x/")):
            if marker in r:
                m = re.search(r"(Slow|Fast)\s+([\d.]+)\s+([\d.]+)\s+(-?[\d.]+)", r)
                named[key] = dict(id=int(r.split()[0]), position=int(r.split()[1]), corner=m[1],
                                  requirement_ns=float(m[2]), actual_ns=float(m[3]), slack_ns=float(m[4]))
    return dict(constraints=len(rows), met=sum(s == "MET" for s, _ in status),
                violated=sum(s == "VIOLATED" for s, _ in status),
                worst_slack_ns=min(float(v) for _, v in status) if status else None, named=named)


def overriding_false_path(ignored, *markers):
    """Position of the false path that overrides the ignored exception whose text holds every marker.

    The report wraps long From/To columns across lines and interleaves them with the status column,
    so each marker must be a fragment that Vivado prints on one line.
    """
    blocks = re.split(r"\n(?=\d+\s)", ignored.read_text())
    for block in blocks:
        if all(marker in block for marker in markers):
            m = re.search(r"\bby\s+FP\s+(\d+)", block)
            if m:
                return int(block.split()[0]), int(m[1])
    return None


def coverage_row(exceptions, position):
    for line in exceptions.read_text().splitlines():
        if re.match(rf"^{position}\s", line):
            return " ".join(line.split())
    return None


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


CRITERIA = {
    "checkpoint2_original": dict(
        source="HANDOFF.md checkpoint 2 item 2 (2026-12-09)",
        rule="Only TX-valid added (CDC-3 Info, three ASYNC_REG stages, every stage setup-timed); no new Critical; "
             "no severity increase; all 21 first stages and 20 RF consumers carry numeric setup/hold slack."),
    "xpm_bus_skew_20261210": dict(
        decided_by="user",
        decided_at="2026-12-10 01:10 +08:00 (Taipei; user message in the session, first follow-up command at 01:10:54)",
        decision="Option 2: accept the XPM convention; grade on bus skew plus the two timed TX-valid stages. "
                 "No constraint change, no new place/route.",
        reason="report_exceptions -ignored on the routed DCP shows every max-delay bound a2_route.tcl added "
               "(positions 743, 745-765) is overridden by the P3PDUA false paths 67/68 on *vt_single_sync*/dff*, "
               "and the TX-valid first-stage bound (766) by the xpm_cdc_single scoped false path. The parent's 31 "
               "command lanes were already CDC-3 Info / False Path, so the original numeric-slack gates cannot be met "
               "without changing constraints.",
        supersedes=["three_async_reg_stages (stage-0 setup slack)", "first_stages_covered", "rf_consumers_normally_timed"],
        rule="TX-valid: stage 0 is the xpm_cdc_single False Path (accepted), stages 1 and 2 setup/hold >= 0, all three "
             "ASYNC_REG. Existing command lanes: CDC classification and exception identical to the parent, and every "
             "bus-skew constraint MET. Unchanged: only TX-valid added, no new Critical, no severity increase."),
}


def xpm_bus_skew_gates(args, original, before, after, chain, env):
    """Gates of the 2026-12-10 user decision; every input is a routed report, nothing is waived."""
    for name in ("bus_skew", "exceptions", "probe"):
        if getattr(args, name) is None:
            raise ValueError(f"--{name.replace('_', '-')} is required for xpm_bus_skew_20261210")
    exc_before = read_cdc_exceptions(args.parent / "cdc_compare.rpt")
    exc_after = read_cdc_exceptions(args.implementation.resolve() / "cdc_compare.rpt")
    lanes = sorted(k for k in after if "/SSB_TOP_v3_0/U0/b1_sync[" in k[2] and "vt_single_sync" in k[2])
    lane_rows = [dict(source_clock=k[0], destination_clock=k[1], endpoint=k[2],
                      candidate=sorted(after[k]), parent=sorted(before.get(k, ())),
                      candidate_exception=sorted(exc_after.get(k, ())), parent_exception=sorted(exc_before.get(k, ())))
                 for k in lanes]
    skew = bus_skew(args.bus_skew)
    probe_lanes = table(args.probe / "candidate_LANES.tsv")
    envelope_probe = {(r["path"], r["delay_type"]): r for r in probe_lanes if r["kind"] == "envelope_first"}
    xpm = overriding_false_path(args.probe / "candidate_ignored.rpt", "[get_cells design_1_i/rx_blocks/SSB_TOP_v3_0/U0/tx_observer/envelope/src_ff_reg]",
                                "tx_observer/envelope/syncstages_")
    xpm_row = coverage_row(args.exceptions, xpm[1]) if xpm else None
    env_text = env[0]["text"] if env else ""
    gates = {
        "only_added_endpoint_is_envelope": original["only_added_endpoint_is_envelope"],
        "one_info_single_bit": original["one_info_single_bit"],
        "same_envelope_endpoint": original["same_envelope_endpoint"],
        "envelope_three_async_reg": [r["stage"] for r in chain] == ["0", "1", "2"] and all(
            r["async_reg"].upper() in {"1", "TRUE"} for r in chain),
        "envelope_stage0_xpm_false_path": bool(
            len(chain) == 3 and chain[0]["setup_slack_ns"] == "" and chain[0]["hold_slack_ns"] == "ASYNC_FIRST_STAGE"
            and " False Path " in env_text
            and all(envelope_probe.get(("into", d), {}).get("exception") == "False Path" for d in ("max", "min"))
            and xpm is not None and xpm[1] not in (67, 68)
            and xpm_row is not None and re.match(rf"^{xpm[1]} False Path false false 1 cells 1 ", xpm_row)),
        "envelope_stages_1_2_setup_hold": len(chain) == 3 and all(
            timed(r, ["setup_slack_ns", "hold_slack_ns"]) for r in chain[1:]),
        "command_lanes_identical_to_parent": len(lane_rows) == 20 and all(
            r["candidate"] == r["parent"] and r["candidate_exception"] == r["parent_exception"] != [] for r in lane_rows),
        "bus_skew_all_met": (skew["constraints"] > 0 and skew["met"] == skew["constraints"] and skew["violated"] == 0
                             and "command_bundle" in skew["named"] and skew["named"]["command_bundle"]["slack_ns"] >= 0),
        "no_new_critical": original["no_new_critical"],
        "no_increased_severity_on_existing_endpoints": original["no_increased_severity_on_existing_endpoints"],
    }
    extra = dict(command_lanes=lane_rows, bus_skew=skew,
                 envelope_stage0=dict(overridden_position=xpm[0] if xpm else None,
                                      false_path_position=xpm[1] if xpm else None,
                                      false_path_coverage_row=xpm_row, cdc_row=env_text,
                                      probe=[envelope_probe.get(("into", d)) for d in ("max", "min")]))
    more = [args.bus_skew, args.exceptions, args.probe / "candidate_LANES.tsv", args.probe / "candidate_ignored.rpt"]
    return gates, extra, more


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path, help="comparison report directory for the frozen DCP")
    parser.add_argument("implementation", type=Path)
    parser.add_argument("--routed-dcp", type=Path,
                        help="routed candidate checkpoint, if not <implementation>/a2_routed.dcp")
    parser.add_argument("--criteria", choices=sorted(CRITERIA), default="checkpoint2_original")
    parser.add_argument("--receipt-dir", type=Path, help="where CDC_REVIEW.json goes, if not <implementation>")
    parser.add_argument("--bus-skew", type=Path, help="routed bus_skew.rpt (xpm_bus_skew_20261210)")
    parser.add_argument("--exceptions", type=Path, help="routed report_exceptions -coverage (xpm_bus_skew_20261210)")
    parser.add_argument("--probe", type=Path, help="a2_exception_probe.tcl output (xpm_bus_skew_20261210)")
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
    original_gates = gates
    extra = {}
    if args.criteria == "xpm_bus_skew_20261210":
        gates, extra, more = xpm_bus_skew_gates(args, original_gates, before, after, chain, env)
        inputs += more
    receipt_dir = (args.receipt_dir or out).resolve()
    receipt = dict(status="PASS" if all(gates.values()) else "REVIEW_REQUIRED", criteria=args.criteria,
                   criteria_record=CRITERIA[args.criteria], gates=gates,
                   original_checkpoint2_gates=dict(results=original_gates, binding=args.criteria == "checkpoint2_original"),
                   **extra,
                   scope="routed clock pair and capture endpoint comparison without waivers",
                   parent_routed_sha256=ROUTED_P3PDUA, routed_dcp=str(routed), routed_dcp_sha256=routed_sha,
                   parent_endpoints=len(before), candidate_endpoints=len(after),
                   added=added, removed=removed, reclassified=changed, new_critical=new_critical,
                   increased_severity=worsened,
                   envelope=env, physical_chain=chain, files={str(p):sha(p) for p in inputs})
    with (receipt_dir/"CDC_REVIEW.json").open("x") as f:
        json.dump(receipt, f, indent=2)
        f.write("\n")
    print(receipt["status"], gates)


if __name__ == "__main__":
    main()
