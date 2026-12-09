"""Grade the saved FIFO identities and actual packet tails without rerunning XSim."""
import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SUB = ROOT.parents[1]
PREVIOUS = ROOT.parent / "rx_tracking_boundary_001"
TESTS = SUB / "tests/rtl/rx_tracking"
T = 123776


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize():
    inputs = [ROOT / p for p in (
        "original/FIXTURES.json", "admission_edges/RECEIPT.json",
        "controls_002/RECEIPT.json", "packet_lifecycle/RECEIPT.json",
        "frame101_tail/RECEIPT.json",
    )]
    original, trial, control, packet, tail = map(read, inputs)
    assert original["original_sha256"] == sha(TESTS / "admission_edge_tb.sv")
    assert original["parent_receipt_sha256"] == sha(PREVIOUS / "admission_edges_003/RECEIPT.json")
    assert original["xsim_sha256"] == sha(inputs[0].parent / "xsim.stdout")
    for receipt, path, field in zip((trial, control, packet, tail), inputs[1:],
                                    ("log_sha256", "log_sha256", "log_sha256", "xsim_sha256")):
        assert sha(path.parent / "xsim.stdout") == receipt[field]
    for receipt in (trial, control):
        assert receipt["bench_sha256"] == sha(TESTS / "guard32_tb.sv")
        assert receipt["input_sha256"] == sha(inputs[0])
        seq = []
        for row in receipt["rows"]:
            assert row["fifo_order_ok"] and row["lost"] == 0
            assert len(row["popped_centers"]) <= row["n"]
            seq.extend(row["seq"])
        assert seq == list(range(1, len(seq) + 1))
    tests = {r["name"]: r for r in trial["rows"]}
    originals = []
    for i, old in enumerate(original["rows"], 1):
        row = tests[f"original_{i}"]
        assert row["candidates"] == old["candidates"] and row["gate_width"] == old["width"]
        pops = row["popped_centers"]
        originals.append(dict(n=row["n"], width=row["gate_width"], original_pops=old["fifo"],
                              revised_pops=len(pops), valid_slot_pops=len(set(pops) & set(row["real_centers"])),
                              first_tick=pops[0], last_tick=pops[-1], quiet_ticks=row["quiet_stamps"]))
    assert [r["original_pops"] for r in originals] == [2, 2, 3, 17, 65]
    assert [r["revised_pops"] for r in originals] == [2, 2, 2, 16, 64]
    assert [r["valid_slot_pops"] for r in originals] == [2, 2, 2, 15, 63]
    assert trial["failures"] == ["original_4", "original_5", "two_edge_only_width_plus_1"]
    assert trial["grade"] == "FAIL_SLOT_IDENTITY" and control["grade"] == "PASS"
    for name in trial["failures"]:
        row = tests[name]
        n = row["n"]
        assert row["candidates"] == list(range(0, n*T, T))
        assert row["popped_centers"] == list(range(T, (n+1)*T, T))
        assert row["quiet_stamps"] == [n*T] and row["gate_width"] == n*T + 1
    for n, name in ((2, "comm_missing_first"), (16, "sense_missing_first"), (64, "long_sense_missing_first")):
        row = tests[name]
        assert row["popped_centers"] == row["real_centers"][1:] and len(row["seq"]) == n-1
    for age in (31, 32, 33):
        assert tests[f"age_{age}"]["popped_centers"] == ([] if age < 32 else [age])
    for offset, name in ((-32, "comm_early_last"), (32, "sense_late_last")):
        row = tests[name]
        assert row["candidates"][-1] == row["real_centers"][-1] + offset
        assert row["confirm"][-1]["center"] == row["popped_centers"][-1]
        assert row["confirm"][-1]["hit"] == 1
    controls = {r["name"]: r for r in control["rows"]}
    for n, row in ((2, tests["two_edge_only_width_plus_0"]), (16, controls["fixed_width_16"]),
                   (64, controls["fixed_width_64"])):
        assert row["gate_width"] == n*T and row["popped_centers"] == list(range(T, n*T, T))
    archive_seq = []
    for i in (119, 120, 121):
        archive = controls[f"archived_{i}"]["archive"]
        burst = SUB / archive["root"]
        assert sha(burst / "Grid.index.json") == archive["index_sha256"]
        assert sha(burst / "WINDOWS.json") == archive["windows_sha256"]
        assert sha(burst / "raw/iq.bin") == archive["container_sha256"]
        archive_seq.extend(row["seq"] for row in archive["rows"])
    assert archive_seq == list(range(1079, 1113))
    assert packet["result"] == "PASS" and sum(r["opens"] for r in packet["rows"]) == 39
    assert sum(r["full"] for r in packet["rows"]) == 38
    assert packet["truncated"]["words"] == 8 and packet["rows"][-1]["last_seq"] == 39
    assert tail["status"] == "PASS" and tail["centers"][1] - tail["centers"][0] == T
    assert tail["last_confirmation_tick"] == tail["centers"][-1] + 32
    assert tail["last_confirmation_tick"] + tail["worst_right_margin_ticks"] == tail["gate_fall"] - 1
    assert tail["compared_packet_words"] == 30944 and tail["compared_after_fall"] > 0
    assert tail["frames"][-1]["fft_tlast_tick"] > tail["gate_fall"]
    assert tail["baseline_packet_and_fft_each_word_equal"]
    assert tail["tail_bench_sha256"] == sha(TESTS / "guard32_tail_tb.sv")
    assert tail["tx_receipt_sha256"] == sha(PREVIOUS / "tx2_allbus/RECEIPT.json")
    baseline = read(PREVIOUS / "rx1_recorded/CAPTURE.json")["sources"]
    source = tail["compiled_sha256"]
    common = baseline.keys() & source.keys()
    assert all(baseline[path] == source[path] == sha(Path(path)) for path in common)
    assert {Path(p).name for p in baseline.keys()-common} == {"agc_parent.v", "boundary_tb.sv"}
    assert {Path(p).name for p in source.keys()-common} == {"agc_parent.v", "guard32_compilation.sv"}
    old_alias = next(v for p, v in baseline.items() if p.endswith("/agc_parent.v"))
    new_alias = next(v for p, v in source.items() if p.endswith("/agc_parent.v"))
    assert old_alias == new_alias
    combined = ((TESTS / "boundary_tb.sv").read_bytes() + b"\n" + (TESTS / "guard32_tail_tb.sv").read_bytes())
    assert hashlib.sha256(combined).hexdigest() == next(v for p, v in source.items() if p.endswith("/guard32_compilation.sv"))
    for i, frame in enumerate(tail["frames"]):
        assert frame["raw_bytes"] == 97440 and frame["reference_fft_sha256"] == frame["scheduled_fft_sha256"]
        data = (inputs[-1].parent / f"Packet_{i}.bin").read_bytes()
        assert len(data) == frame["raw_bytes"] and hashlib.sha256(data).hexdigest() == frame["wire_sha256"]
        assert data[-8:].hex() == frame["wire_last_8_bytes"]

    prior = ROOT.parent / "p3pduA_agc_fix_001"
    historical = []
    for n in (16, 64):
        rec = read(prior / f"RX_normal{n}.json")
        assert rec["status"] == "PASS" and rec["words_and_counts"]["tlast"] == n
        raw = prior / f"normal{n}_raw/Packet_{n-1}.bin"
        assert raw.stat().st_size == 97440 and sha(raw) == read(prior / f"normal{n}_WIRE.json")["hashes"][-1]
        historical.append(dict(n=n, last_wire_sha256=sha(raw), last_wire_8_bytes=raw.read_bytes()[-8:].hex(),
                               source=str(raw.relative_to(SUB))))

    approval = read(PREVIOUS / "APPROVAL.json")
    identity = read(prior / "BOOT_MANIFEST.json")["hashes"]
    assert identity["p3pdua_routed.dcp"] == approval["baseline_routed_sha256"]
    assert sha(ROOT.parent / "rx_tracking_design_001/PLAN.md") == approval["design_sha256"]
    return dict(stage="first_gate", decision="STOP_BEFORE_TRACKING_RTL", grade="FAIL_SLOT_IDENTITY",
                t0=approval["t0_observed_taipei"], deadline=approval["stop_at_taipei"],
                baseline_image_sha256=identity["BOOT_P3PDUA.bin"], baseline_routed_sha256=approval["baseline_routed_sha256"],
                scope="offline XSim, reference scheduler; no implemented tracking candidate or new board result",
                original_five=originals, revised_cases=len(tests), classification_failures=trial["failures"],
                static_width_and_archived_cases=len(controls), historical_source_seq=[1079, 1112],
                packet_lifecycle=dict(opens=39, completed=38, reset_aborted=1, words_before_abort=8),
                matched_frame101=dict(frames=2, final=tail["frames"][-1], last_confirmation=tail["last_confirmation_tick"],
                                      right_margin_ticks=tail["worst_right_margin_ticks"],
                                      post_fall_packet_words=tail["compared_after_fall"],
                                      shared_source_files_checked=len(common)),
                archived_baseline_tails_before_tracking=historical,
                future_board_acceptance=approval["future_board_acceptance"],
                evidence_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path, help="create a new review file; stdout by default")
    args = parser.parse_args()
    content = json.dumps(summarize(), indent=2) + "\n"
    if args.write:
        with args.write.open("x") as output:
            output.write(content)
    else:
        print(content, end="")
