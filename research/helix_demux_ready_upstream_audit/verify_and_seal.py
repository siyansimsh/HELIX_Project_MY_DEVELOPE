#!/usr/bin/env python3
"""Independent evidence verification. No hardware, network, or simulation calls."""
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RUN = HERE / "demux_candidate/runs/selected_ready_001"


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def sha(path):
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1048576), b""):
            value.update(chunk)
    return value.hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def main():
    outputs = [HERE / name for name in ("FINAL_CHECKS.json", "SHA256SUMS", "SEAL_VERIFICATION.json")]
    require(not any(p.exists() for p in outputs), "refuse to replace final verification")
    checks = {}
    payload = (RUN / "tx_payload.bin").read_bytes()
    require(len(payload) == 97440 and sha(RUN / "tx_payload.bin") ==
            "b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b", "fixture pin")
    observed = {}
    for arm in ("original", "candidate"):
        with (RUN / arm / "udp.csv").open() as handle:
            udp = list(csv.DictReader(handle))
        with (RUN / arm / "rf.csv").open() as handle:
            rf = list(csv.DictReader(handle))
        stages = {}
        for name, rows, prefix, ready in (
                ("input", udp, "in", True), ("demux", udp, "demux", True),
                ("fragmenter", udp, "frag", True), ("cdc", rf, "cdc", True),
                ("tx_buffer", rf, "buffer", False)):
            # Final buffer sink is fixed ready1; all other stages test both handshake signals.
            accepted = [r for r in rows if r["reset"] == "0" and r[prefix + "_valid"] == "1"
                        and (not ready or r[prefix + "_ready"] == "1")]
            data = b"".join(int(r[prefix + "_data"], 16).to_bytes(8, "little") for r in accepted)
            expected = payload if arm == "candidate" or name == "input" else payload[528:]
            require(data == expected, "independent accepted-byte mismatch: " + arm + "/" + name)
            lasts = sum(r[prefix + "_last"] == "1" for r in accepted)
            expected_lasts = 12 if name in ("input", "demux") else (1 if arm == "candidate" else 0)
            require(lasts == expected_lasts, "TLAST mismatch")
            violations = []
            if ready:
                for previous, current in zip(rows, rows[1:]):
                    if previous["reset"] != "0" or current["reset"] != "0":
                        continue
                    if previous[prefix + "_valid"] == "1" and previous[prefix + "_ready"] == "0":
                        if current[prefix + "_valid"] != "1" or any(
                                current[prefix + suffix] != previous[prefix + suffix]
                                for suffix in ("_data", "_last")):
                            violations.append(int(current["cycle"]))
            if arm == "candidate" or name != "demux":
                require(not violations, "unexpected AXIS stability violation")
            stages[name] = {"words": len(accepted), "bytes": len(data), "TLAST": lasts,
                            "sha256": hashlib.sha256(data).hexdigest(),
                            "stall_hold_violations": violations}
        require(udp[-1]["completed"].lower() == ("x" if arm == "original" else "1"), "completion evidence")
        observed[arm] = {"stages": stages,
                         "final_state": udp[-1]["state"], "final_count": udp[-1]["count"],
                         "completed_raw": udp[-1]["completed"]}
    checks["independent_full_stage_csv_extraction"] = observed
    before = (RUN / "original/inputs/src/actual_demux.v").read_bytes()
    after = (RUN / "candidate/inputs/src/actual_demux.v").read_bytes()
    original = b" || no_match_reg_rf || no_match_reg_ps;"
    replacement = b" || (no_match_reg_rf && no_match_reg_ps);"
    # Restrict replacement to the one complete payload-ready assignment; header unchanged.
    lines = before.splitlines(keepends=True)
    hits = [i for i, line in enumerate(lines) if line.startswith(b"assign rx_udp_payload_axis_tready = ")]
    require(len(hits) == 1 and original in lines[hits[0]], "DUT assignment not unique")
    lines[hits[0]] = lines[hits[0]].replace(original, replacement)
    require(b"".join(lines) == after, "more than the authorized payload-ready expression changed")
    old_tb = REPO / "research/helix_ssb_transaction_tx_audit/tx_path/runs/prefix_002/late64/inputs/prefix_tb.sv"
    for arm in ("original", "candidate"):
        require((RUN / arm / "inputs/prefix_tb.sv").read_bytes() == old_tb.read_bytes(), "changed fixture scheduler")
    checks["single_DUT_delta_and_unchanged_old_TB"] = True
    # Independently re-hash public downloads and compare Git blob identities from the official tree.
    upstream = read_json(HERE / "upstream/collection_manifest.json")
    identity = []
    for entry in upstream["files"]:
        path = HERE / "upstream/source" / entry["branch"] / entry["path"]
        data = path.read_bytes()
        require(sha(path) == entry["sha256"], "changed public source download")
        blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        require(blob == entry["tree"]["sha"], "public raw file does not match official Git blob")
        if entry["path"].endswith(("udp_stack_64b_top.v", "packet_sync.vhd", "packet_fragmentation.v")):
            require(data == (REPO / entry["path"]).read_bytes(), "upstream/local RTL mismatch")
            identity.append({"branch": entry["branch"], "commit": entry["commit"],
                             "path": entry["path"], "sha256": entry["sha256"], "byte_equal_local": True})
    require(len(identity) == 6, "expected 3 RTL files on both main/dev")
    checks["official_source_identity"] = identity
    seals = {}
    for folder in ("helix_ssb_transaction_tx_audit", "exact4900_rx_export_replay"):
        manifest = REPO / "research" / folder / "SHA256SUMS"
        command = ["sha256sum", "--check", "--quiet", str(manifest)]
        result = subprocess.run(command, cwd=REPO, capture_output=True, text=True)
        require(result.returncode == 0, "older sealed evidence changed: " + folder + result.stdout + result.stderr)
        seals[folder] = {"command": command, "returncode": result.returncode,
                         "entries": len(manifest.read_text().splitlines()), "sha256": sha(manifest)}
    checks["previous_evidence_seals"] = seals
    checked_links = 0
    broken = []
    for report in HERE.rglob("*.md"):
        if "source" in report.parts or "sources" in report.parts:
            continue  # downloaded upstream README may legitimately point beyond this partial snapshot
        for link in re.findall(r"\[[^\]]*\]\(([^)]+)\)", report.read_text()):
            value = link.split("#", 1)[0].split("?", 1)[0].strip("<>")
            if not value or "://" in value or value.startswith("mailto:"):
                continue
            path = (report.parent / unquote(value)).resolve()
            checked_links += 1
            if path not in outputs and not path.exists():
                broken.append({"report": str(report.relative_to(REPO)), "link": link})
    require(not broken, "broken local evidence links: " + json.dumps(broken))
    checks["report_links"] = {"count": checked_links, "broken": broken}
    command = ["git", "diff", "--name-only", "--", "fpga", "arm_baremetal_app", "lib", "include", "examples", "sdimage", "matlab"]
    result = subprocess.run(command, cwd=REPO, capture_output=True, text=True, check=True)
    require(not result.stdout.strip(), "tracked production files changed")
    checks["production_diff"] = {"command": command, "stdout": result.stdout,
                                  "scope": "tracked production diff; not active-board attestation"}
    checks["status"] = "PASS"
    outputs[0].write_text(json.dumps(checks, indent=2) + "\n")
    pins = [(sha(p), str(p.relative_to(REPO))) for p in sorted(HERE.rglob("*"))
            if p.is_file() and p not in outputs[1:]]
    outputs[1].write_text("".join(f"{value}  {path}\n" for value, path in pins))
    verified = subprocess.run(["sha256sum", "--check", "--quiet", str(outputs[1])], cwd=REPO,
                              capture_output=True, text=True)
    require(verified.returncode == 0, "new evidence seal failed")
    outputs[2].write_text(json.dumps({"status": "PASS", "entries": len(pins),
                                    "manifest_sha256": sha(outputs[1]), "returncode": verified.returncode,
                                    "excludes": [p.name for p in outputs[1:]]}, indent=2) + "\n")
    print(json.dumps({"status": "PASS", "new_seal_entries": len(pins), "report_links_checked": checked_links,
                      "old_seals_verified": {k: v["entries"] for k, v in seals.items()},
                      "candidate_output_bytes": observed["candidate"]["stages"]["tx_buffer"]["bytes"],
                      "candidate_output_slot_TLAST": observed["candidate"]["stages"]["tx_buffer"]["TLAST"]}, indent=2))


if __name__ == "__main__":
    main()
