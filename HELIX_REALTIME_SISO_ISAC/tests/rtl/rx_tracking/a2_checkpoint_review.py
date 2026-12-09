"""Grade the revised first checkpoint from the measured boundary, raw, gain, CRC and RD records."""
import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from a2_measure_gains import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    evidence = {}

    def read(relative):
        path = root / relative
        evidence[relative] = digest(path)
        return json.loads(path.read_bytes())

    stop = read("CHECKPOINT1_STOP.json")
    historical = read("BASELINE.json")
    fifo = read("edges_130/RECEIPT.json")
    miter = read("iq_130/RECEIPT.json")
    tail = read("TAIL_COMPARISON.json")
    off = read("OFF_REGRESSION.json")
    dynamic = read("COMM_DYNAMIC_DIFFERENCE.json")
    symbol_diff = read("COMM_SYMBOL_DIFFERENCE.json")
    front = read("frozen_comm/RECEIPT.json")
    feedback = read("agc_feedback/RECEIPT.json")
    read("comm_gains/RECEIPT.json")
    shadow_cp = read("comm_first_cp/RECEIPT.json")
    if shadow_cp["source_sha256"] != evidence["comm_gains/RECEIPT.json"]:
        raise ValueError("Earlier control-edge report is not bound to its isolated feedback replay")
    direct_gain = read("comm_direct_gains/RECEIPT.json")
    for mode in ("OFF","ON"):
        key = f"comm_data_{mode.lower()}/RECEIPT.json"
        direct_run = read(key)
        if (direct_run["status"]!="PASS" or direct_gain["modes"][mode]["receipt_sha256"]!=evidence[key]):
            raise ValueError("Unbound direct COMM multiplier trace")
    read("sense16_gains/RECEIPT.json")
    first_cp = {"COMM": read("comm_direct_first_cp/RECEIPT.json"), "SENSE": read("sense_first_cp/RECEIPT.json")}
    for role, source in (("COMM", "comm_direct_gains"), ("SENSE", "sense16_gains")):
        if first_cp[role]["source_sha256"] != evidence[source + "/RECEIPT.json"]:
            raise ValueError(f"{role} control-edge report uses a different closed loop")
    spectrum = read("sense16_rd/RECEIPT.json")
    failed_replay = read("gain_data_words/RECEIPT.json")
    phase = read("feedback_phase/RECEIPT.json")
    filter_witness = read("filter_105051/RECEIPT.json")
    position = read("DATA_END_ASSESSMENT.json")
    observed_path = position["measurement_file"]
    if Path(observed_path).is_absolute() or ".." in Path(observed_path).parts:
        raise ValueError("Invalid data-end receipt path")
    data_words = read(observed_path)
    if position["measurement_sha256"] != evidence[observed_path]:
        raise ValueError("Data-end decision belongs to a different experiment")
    if (filter_witness["original_failure_preserved"] != evidence["gain_data_words/RECEIPT.json"]
            or filter_witness["phase_receipt_sha256"] != evidence["feedback_phase/RECEIPT.json"]
            or filter_witness["direct_word_measurement_sha256"] != evidence[observed_path]):
        raise ValueError("Independent FIR diagnosis and directly captured inputs are not bound")
    decoded = read("crc_phase_sweep/RECEIPT.json")
    fixed = {role: read(f"FIXED_{role}.json") for role in ("COMM", "SENSE")}
    wrapper = read("wrapper_comm_off_002/RECEIPT.json")
    original_wrapper = read("wrapper_comm_parent/RECEIPT.json")
    checks = {k: read(f"{k}/RECEIPT.json") for k in ("controls", "gaps", "csr_002")}
    read("csr/RECEIPT.json")
    read("wrapper_comm_off/RECEIPT.json")
    if stop["status"] != "FAIL_STOP" or stop["observation_sha256"] != evidence["agc_feedback/RECEIPT.json"]:
        raise ValueError("Stop decision source changed")
    if [g["different_bytes"] for g in dynamic["grids"]] != [17974, 50216]:
        raise ValueError("Original dynamic ON/OFF observations changed")
    if symbol_diff["source_sha256"] != evidence["COMM_DYNAMIC_DIFFERENCE.json"]:
        raise ValueError("Different COMM inputs for the per-symbol comparison")
    cases = {}
    for i, (label, offset) in enumerate((("early",-32),("center",0),("late",32))):
        folder = f"comm_on_{label}"
        run = read(f"{folder}/RECEIPT.json")
        pair = decoded["packets"][2*i:2*i+2]
        if run["injected_second_C_offset"] != offset or len(pair) != 2:
            raise ValueError(f"Decoder group does not match {folder}")
        data = []
        for ordinal, pkt in enumerate(pair):
            rx = (root / folder / f"Packet_{ordinal}.bin").resolve()
            if (Path(pkt["input"]["path"]).resolve() != rx or digest(rx) != pkt["input"]["sha256"] or
                    pkt["input"]["sha256"] != run["raw"][ordinal]["wire_sha256"]):
                raise ValueError(f"Decoder raw binding failed for {rx}")
            data.append(dict(ordinal=ordinal, crc_pass=pkt["crc"], independent_tx_tb=pkt["held_out_equal"],
                             raw_sha256=pkt["input"]["sha256"]))
        cases[label] = {"second_C_offset_rf_ticks": offset, "actual_FIFO_tick": run["stamps"], "grids": data}
    if len(decoded["packets"]) != 6:
        raise ValueError("Unexpected COMM CRC denominator")
    reduced_rd = {
        mode: {k: spectrum["modes"][mode][k] for k in
               ("range_peak_bin", "peak_doppler_hz", "peak_abs", "doppler_floor_abs", "doppler_floor_dbc")}
        for mode in ("OFF", "ON")}
    window_bindings = {}
    for mode in ("OFF", "ON"):
        result = spectrum["modes"][mode]
        folder = (root.parent.parent / result["source"]).resolve()
        key = str((folder / "RECEIPT.json").relative_to(root))
        run = read(key)
        if result["raw_receipt_sha256"] != evidence[key] or run["mode"] != mode or run["n"] != 16:
            raise ValueError(f"Unbound SENSE {mode} opens and finishes")
        window_bindings[mode] = [{"seq":i+1, "fifo":tick, "open":start, "tlast":finish}
                for i, (tick, start, finish) in enumerate(zip(run["stamps"], run["agc_opens"],
                                                               run["agc_finishes"], strict=True))]
    gates = {
        "off_two_roles_byte_equal": off["status"] == "PASS" and off["bytes_compared"] == 389760
                and off["different_bytes"] == 0,
        "off_same_axi_origin": original_wrapper["status"] == "PASS" and original_wrapper["same_events"]
                and len(original_wrapper["raw"]) == 2
                and all(g["differences"] == 0 and g["bytes"] == 97440 for g in original_wrapper["raw"]),
        "physical_fifo_and_iq": (fifo["status"], fifo["trials"], fifo["physical_pops"], fifo["mismatch"])
                == ("PASS", 130, 1039, []) and miter["status"] == "PASS"
                and miter["mismatched_valid_IQ_marker_TLAST_beats"] == 0 and miter["retained_old_order_equal"]
                and miter["actual_fifo_seq_range"] == [1, 1039] and miter["retained_paired_64bit_beats"] == 15982591
                and (tail["identical"], tail["different"], tail["actual_extra_pops"],
                     tail["conservative_rtl_rule_status"]) == (121, 9, 0, "PASS"),
        "hold_gain_same_raw": all(row["status"] == "PASS" and row["positive_multiplier_q8"] == 128
                and len(row["grids"]) == 2 and all(g["different_bytes"] == 0 and g["bytes_compared"] == 97440
                    for g in row["grids"]) and all(delta == [32,32] for delta in row["on_minus_off_physical_ticks"].values())
                for row in fixed.values()),
        "identical_front": front["status"] == "PASS",
        "gain_step_at_demod_input": data_words["status"] == "MEASURED" and position["status"] == "PASS"
                and data_words["full_original_off_words_verified"] == 30944
                and data_words["full_direct_demod_words_checked_per_mode"] == 30944,
        "rf_105051_filter_difference_explained": filter_witness["status"] == "PASS"
                and failed_replay["status"] == "FAIL_GAIN_TRACE_REPLAY" and phase["status"] == "MEASURED"
                and filter_witness["original_off"]==filter_witness["measured_off"]
                and filter_witness["side_by_side"]["actual_off"]==filter_witness["measured_off"]
                and filter_witness["side_by_side"]["old_external_off"]!=filter_witness["measured_off"],
        "comm_three_positions": decoded["status"] == "PASS" and not decoded["reference_payload_used_for_decoding"]
                and all(p["crc"] and p["held_out_equal"] for p in decoded["packets"]),
        "sense_range_and_floor": spectrum["status"] == "PASS" and len(spectrum["per_window_range_peak_equal"]) == 16
                and spectrum["burst_range_peak_equal"] and spectrum["on_minus_off_stamp_ticks"] == [32]*16
                and all(mode["live_product_parity"]["identical_dB_values"] == 27840 for mode in spectrum["modes"].values()),
        "agc_follows_accepted_window": all(len(rows)==16 and all(w["open"] == w["fifo"]+1 and
                w["tlast"]-w["open"] == 123768 for w in rows) for rows in window_bindings.values()),
        "acceptance_and_missing_counters": all(v["status"] == "PASS" for v in checks.values())
                and [(r["requested"], r["stamp"], r["raw"], r["missing_window"], r["degraded"]) for r in checks["gaps"]["counts"]]
                == [(2,1,1,1,0),(2,2,1,0,1)]}
    zone = ZoneInfo("Asia/Taipei")
    observed_at = datetime.now(zone)
    deadline = datetime(2026, 12, 11, 12, tzinfo=zone)
    passed = all(gates.values()) and observed_at <= deadline
    summary = {
        "status": "PASS" if passed else "FAIL_STOP", "checkpoint": 1, "gates": gates,
        "recorded_at_taipei":observed_at.isoformat(), "deadline_taipei":deadline.isoformat(),
        "within_deadline":observed_at <= deadline,
        "previous_decision_commit":"54e8d520e",
        "previous_stop_replaced":passed, "previous_receipt_sha256":evidence["CHECKPOINT1_STOP.json"],
        "baseline_boot_sha256": stop["baseline_boot_sha256"],
        "first_failure_time_taipei": stop["recorded_failure_time_taipei"],
        "level": "offline functional XSim; deterministic matched TX/ADC plus released MATLAB decoder",
        "preserved_raw_differences_bytes": [g["different_bytes"] for g in dynamic["grids"]],
        "comm_differing_bytes_by_symbol": [g["differing_bytes_by_symbol"] for g in symbol_diff["windows"]],
        "boundary": {"status": miter["status"], "cases": fifo["trials"], "old_windows":miter["reference_windows"],
                     "offered_conservative_windows": miter["matched_windows"], "fifo_pops": fifo["physical_pops"],
                     "fifo_seq_range": miter["actual_fifo_seq_range"], "unchanged_cases":tail["identical"],
                     "specified_tail_omissions":tail["different"], "extra":tail["actual_extra_pops"],
                     "retained_iq_words":miter["retained_paired_64bit_beats"],
                     "changed_iq_words":miter["mismatched_valid_IQ_marker_TLAST_beats"],
                     "max_envelope_falling_delay_rf_ticks":tail["maximum_allowed_fall_lag_ticks"],
                     "dec08_physical_margins_rf_ticks":historical["physical_tail_right_margin_ticks"]},
        "off_vs_original": {"component_harness_status":off["status"], "component_raw_bytes":off["bytes_compared"],
                            "component_changed_bytes":off["different_bytes"],
                            "comm_same_axi_wrapper_setup":original_wrapper["status"],
                            "comm_same_axi_wrapper_grids":original_wrapper["raw"],
                            "comm_cross_harness_observation":wrapper["status"],
                            "comm_cross_harness_changed_bytes":wrapper["different_bytes"]},
        "fixed_multiplier_counterfactual": {role: {"status":v["status"],"q8":v["positive_multiplier_q8"],
                            "different_bytes":[g["different_bytes"] for g in v["grids"]],
                            "actual_physical_offsets":v["on_minus_off_physical_ticks"]}
                          for role,v in fixed.items()},
        "identical_front_input": {"status":front["status"], "comparison":front["comparison"]},
        "isolated_feedback": dict(shadow=feedback["counterfactual"],input_comparison=failed_replay["episodes"],
                                  historical_comm_cp=shadow_cp["windows"]),
        "data_end_gain_assessment":position,
        "independent_fir_witness": {k:filter_witness[k] for k in ("status","rf_tick","original_off",
                                   "measured_off","side_by_side","segments","phase_receipt_sha256")},
        "comm_direct_multiplier":{m:v["windows"] for m,v in direct_gain["modes"].items()},
        "direct_multiplier_cp_diagnostic": {r: {"first_cp_control_edge_result":v["status"], "first_cp_rf_ticks":v["cp"]["first_rf_ticks"],
                               "old_closed_window_grade":v["original_closed_window_grade"],
                               "windows":v["windows"]} for r,v in first_cp.items()},
        "comm_crc_and_independent_tb": {"status":decoded["status"],"tb_sha256":decoded["tx_tb_sha256"],
                                      "backend_sha256":decoded["backend_sha256"],"cases":cases},
        "sense_rd": {"range_status":spectrum["status"],"n":len(spectrum["per_window_range_peak_equal"]),
                     "per_window_range_equal":sum(spectrum["per_window_range_peak_equal"]),
                     "global_range_equal":spectrum["burst_range_peak_equal"], "modes":reduced_rd,
                     "on_minus_off_relative_floor_db":spectrum["floor_difference_dbc"],
                     "floor_definition":spectrum["floor_definition"]},
        "sense_physical_fifo_and_feedback":window_bindings,
        "other_units":{k:v["status"] for k,v in checks.items()}, "reset_ram_epoch":historical["physical_occurrence"],
        "physical_stamp_coordinate":"FIFO keeps the existing physical edge convention, +32 for the corresponding ON center",
        "onboard_300":"NOT_RUN","push":False,
        "intra_burst_spacing_rf_ticks":123776,"inter_burst_range_origin":"report-only, no new board data",
        "source_receipts_sha256": evidence}
    with (root/"CHECKPOINT1_REVISED.json").open("x") as f:
        json.dump(summary,f,indent=2)
        f.write("\n")
    print(summary["status"], gates, flush=True)


if __name__ == "__main__":
    main()
