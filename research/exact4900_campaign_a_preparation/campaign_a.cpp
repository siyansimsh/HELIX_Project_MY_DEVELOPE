// Isolated additive executable. Frozen engine and libraries are never edited.
// Reuse readback/transport/report helpers, NOT its generic CLI or retry loop.
#define main frozen_experiment_runner_embedded_main
#include "experiments/experiment_runner.cpp"
#undef main
#include "campaign_a_core.hpp"
#include "campaign_pins.hpp" // generated from the immutable preparation spec

namespace campaign_a {
const fs::path root = "/home/lab609/HELIX_Project_My_Develope";
const fs::path base = root / "research/exact4900_campaign_a_preparation";
const fs::path host_path = root / "results/host_validation_20260903/b1_host_gate_implementation_v2/evidence/B1_HOST_GATE_RECEIPT_v2.json";
constexpr const char* host_sha = "96e23081909af8fee5a6ffb759ee2e4a7d9b2cd0bba5000e79d4fbbb83fe2685";
void check_hash(const fs::path& path, const std::string& expected) {
    require(expected.size() == 64 && fs::is_regular_file(path) && ::sha256_file(path) == expected,
        "pinned file mismatch: " + path.string());
}
Json verify_local() {
    check_hash(kSpecPath, kSpecSha256);
    const Json spec = read_json(kSpecPath);
    for (const auto& pair : spec.get_child("pinned_files")) {
        const auto& item = pair.second;
        check_hash(item.get<std::string>("path"), item.get<std::string>("sha256"));
    }
    check_hash(host_path, host_sha);
    const auto host = read_json(host_path);
    validate_host_receipt(host);
    for (const auto& pair : host.get_child("provenance"))
        check_hash(pair.second.get<std::string>("path"), pair.second.get<std::string>("sha256"));
    return host;
}
std::string artifact(const Json& host, const std::string& name, const std::string& member = "path") {
    return host.get<std::string>("provenance." + name + "." + member);
}
RunnerConfig fixed_config(const Json& host, int argc, char** argv) {
    RunnerConfig cfg;
    cfg.runner_executable = fs::canonical("/proc/self/exe").string();
    cfg.runner_sha256 = ::sha256_file(cfg.runner_executable);
    cfg.original_argv.assign(argv, argv + argc);
    cfg.working_directory = root.string();
    for (const auto& value : cfg.original_argv) {
        if (!cfg.shell_escaped_command.empty()) cfg.shell_escaped_command += ' ';
        cfg.shell_escaped_command += shell_quote(value);
    }
    cfg.experiment_name = "A_EXACT4900_CONDUCTED_SMOKE_V1";
    cfg.experiment_protocol = "helix-exact4900-b1-1plus5-v1";
    cfg.dry_run = true; // changed only after independent campaign approval
    apply_rf_profile(cfg, "4p9-hfb-4to5");
    cfg.rf_environment = "conducted";
    cfg.rf_path_confirmed = true;
    cfg.attenuation_db = 20;
    cfg.attenuator_id = "lab609_fixed_20dB_dc8GHz_50ohm_reused_owner_attested";
    cfg.bandwidth_mode = BW_MODE_LOW;
    cfg.rx_split = SPLIT_7_2x; cfg.tx_split = SPLIT_7_2x;
    cfg.mod_order = MOD_QPSK; cfg.n_re = 145; cfg.code_rate_x1024 = 490;
    cfg.warmup_packets = 1; cfg.packets = 5;
    cfg.expected_rx_bytes_per_packet = 97440; cfg.udp_rx_mss = 8192;
    cfg.udp_rx_ifg = 819; cfg.require_all_packets = true;
    cfg.rfdc_program_passes = 1; cfg.rfdc_settle_ms = 100;
    cfg.inter_packet_us = 100;
    cfg.replicate_id = "B1_SMOKE_R1"; cfg.sequence_position = 1;
    cfg.boot_image_sha256 = artifact(host, "golden_boot", "sha256");
    cfg.waveform_profile_path = artifact(host, "waveform_profile");
    cfg.waveform_profile_sha256 = artifact(host, "waveform_profile", "sha256");
    cfg.ssb_sha256 = artifact(host, "ssb", "sha256");
    cfg.tx_sha256 = artifact(host, "tx", "sha256");
    cfg.mat_reference_sha256 = artifact(host, "mat_reference", "sha256");
    cfg.post_decoder_sha256 = artifact(host, "post_decoder", "sha256");
    cfg.decoder_self_test_sha256 = artifact(host, "decoder_self_test", "sha256");
    cfg.waveform_catalog_sha256 = artifact(host, "waveform_catalog", "sha256");
    cfg.b1_threshold_policy_sha256 = artifact(host, "threshold_policy", "sha256");
    cfg.run_note = "BW_LOW_PACKET_SYNC_SPARSE_VALID_OPEN; OFDM_RESET_RETAINED_VALID_OPEN. "
        "PSS/packet_sync internal events unavailable; first incomplete grid stops TX. "
        "Current-source candidate/10392 simulation is not deployed BOOT evidence.";
    return cfg;
}
RunRecord make_record(const RunnerConfig& cfg, const Json& host, const fs::path& out) {
    RunRecord r;
    r.result_dir = out; r.raw_dir = out / "raw"; r.metadata_dir = out / "metadata";
    r.transport_dir = out / "transport"; r.log_path = out / "run.log";
    r.manifest_path = out / "engine_manifest.json";
    r.executed_command_path = out / "executed_command.txt";
    fs::create_directories(r.raw_dir); fs::create_directories(r.metadata_dir);
    fs::create_directories(r.transport_dir);
    r.started_local = timestamp_string();
    r.waveform_profile_path = cfg.waveform_profile_path;
    r.waveform_profile_id = host.get<std::string>("bindings.profile_id");
    r.waveform_profile_validation_status = "PASS_HOST_ONLY";
    r.waveform_profile_validation_report = artifact(host, "profile_validation_report");
    r.waveform_profile_validation_report_sha256 = artifact(host, "profile_validation_report", "sha256");
    r.ssb_waveform = artifact(host, "ssb"); r.tx_waveform = artifact(host, "tx");
    r.mat_reference_path = artifact(host, "mat_reference");
    r.host_analyzer_path = artifact(host, "post_decoder");
    r.ssb_source_file_bytes = fs::file_size(r.ssb_waveform);
    r.tx_source_file_bytes = fs::file_size(r.tx_waveform);
    r.mat_reference_file_bytes = fs::file_size(r.mat_reference_path);
    r.host_analyzer_file_bytes = fs::file_size(r.host_analyzer_path);
    r.actual_host_analyzer_sha256 = cfg.post_decoder_sha256;
    r.actual_waveform_profile_sha256 = cfg.waveform_profile_sha256;
    compute_and_verify_artifact_hashes(cfg, r);
    r.ssb_sample_count = load_waveform_from_file(r.ssb_waveform).size();
    r.tx_sample_count = load_waveform_from_file(r.tx_waveform).size();
    require(r.ssb_sample_count == 2016 && r.tx_sample_count == 48720, "fixed waveform size mismatch");
    r.ssb_payload_bytes = r.ssb_sample_count * 2; r.tx_payload_bytes = r.tx_sample_count * 2;
    r.rx_bytes_per_packet = 97440;
    populate_expected_rfdc_words(cfg, r);
    initialize_scheduler_evidence(cfg, r);
    write_executed_command(cfg, r);
    return r;
}
std::string q(const std::string& value) { return "\"" + json_escape(value) + "\""; }
void insert_after(std::string& text, const std::string& marker, const std::string& addition) {
    const auto pos = text.find(marker);
    require(pos != std::string::npos && text.find(marker, pos + marker.size()) == std::string::npos,
        "manifest insertion must have exactly one source anchor");
    text.insert(pos + marker.size(), addition);
}
void finalize_manifest(const RunnerConfig& cfg, RunRecord& r, const Json& host,
                       const std::string& approval_sha, const Json& approval) {
    r.finished_local = timestamp_string();
    write_manifest(cfg, r); // preserve unchanged typed schema-10 engine report
    std::ifstream input(r.manifest_path);
    std::string text((std::istreambuf_iterator<char>(input)), {});
    const bool exact_rf = !cfg.dry_run && !approval_sha.empty() &&
        r.rfdc_readback_passed && r.pl_readback_passed && r.transmitted_waveforms > 0;
    insert_after(text, "  \"rf\": {\n", "    \"exact_4900_rf_evidence\": " + std::string(exact_rf ? "true" : "false") + ",\n");
    std::string fields;
    const std::vector<std::pair<std::string, std::string>> bindings{
        {"b1_host_gate_receipt", host_path.string()}, {"b1_host_gate_receipt_sha256", host_sha},
        {"actual_b1_host_gate_receipt_sha256", host_sha},
        {"b1_host_gate_runner", artifact(host, "host_gate_runner")},
        {"b1_host_gate_runner_sha256", artifact(host, "host_gate_runner", "sha256")},
        {"actual_b1_host_gate_runner_sha256", artifact(host, "host_gate_runner", "sha256")},
        {"campaign_spec", kSpecPath}, {"campaign_spec_sha256", kSpecSha256},
        {"b1_live_approval_receipt", approval_sha.empty() ? "" : (base / "LIVE_APPROVAL.json").string()},
        {"b1_live_approval_receipt_sha256", approval_sha},
        {"actual_b1_live_approval_receipt_sha256", approval_sha}};
    for (const auto& pair : bindings) fields += "      " + q(pair.first) + ": " + q(pair.second) + ",\n";
    insert_after(text, "    \"provenance\": {\n", fields);
    insert_after(text, "  \"control\": {\n", "    \"b1_live_authorization_id\": " + q(approval.get<std::string>("authorization_id", "")) + ",\n");
    exclusive_text(r.result_dir / "manifest.json", text);
    const std::string boundary = "{\n  \"campaign_id\": \"A_EXACT4900_CONDUCTED_SMOKE_V1\",\n"
        "  \"live_acceptance\": false,\n  \"capture_status\": " + q(r.capture_status) + ",\n"
        "  \"pss_detection\": \"unavailable\",\n  \"packet_sync_runtime\": \"unavailable\",\n"
        "  \"raw_rx8_slot\": \"unavailable_not_in_campaign\",\n"
        "  \"partial_raw_bytes\": \"unavailable_in_pinned_streamer_api; length/status preserved in transport receipt; no padded Packet file\",\n"
        "  \"host_decode\": \"not_run_by_acquisition; only complete grids eligible\",\n"
        "  \"deployed_image_source_equivalence\": \"unproven\",\n"
        "  \"stage_interpretation\": \"timeout does not identify an internal failing stage; no implicit RX8/retry/carrier/BW change\"\n}\n";
    exclusive_text(r.result_dir / "stage_evidence.json", boundary);
}

struct Hardware {
    RunnerConfig& cfg; RunRecord& record; std::ofstream& log;
    std::unique_ptr<helix::helix> radio;
    std::vector<int16_t> ssb, tx;
    NicSnapshot before;
    PacketControlTimeline timeline;
    Hardware(RunnerConfig& c, RunRecord& r, std::ofstream& l) : cfg(c), record(r), log(l),
        ssb(load_waveform_from_file(r.ssb_waveform)), tx(load_waveform_from_file(r.tx_waveform)) {}
    void preflight() {
        // This adapter is never constructed until approval + fixed ledger
        // have passed. No generic main/parse_args/dry-run-network helper runs.
        record.network_interface = cfg.network_interface;
        require(resolve_network_interface(cfg.ip) == cfg.network_interface, "route does not match approved runtime NIC");
        record.nic_start = capture_nic_snapshot(cfg.network_interface);
        require(record.nic_start.valid, "NIC counters unavailable before acquisition");
        record.network_mtu = static_cast<int>(read_unsigned_file(
            fs::path("/sys/class/net") / cfg.network_interface / "mtu", "RX route MTU"));
        require(record.network_mtu >= 8220, "RX route MTU cannot carry 8192-byte UDP payload without IP fragmentation");
        validate_stale_udp_prebind(record);
        radio = std::make_unique<helix::helix>(cfg.ip.c_str());
        configure_platform(cfg, record, *radio, log);
        radio->control->load_SSB(ssb);
        verify_ssb_lbm_registers(ssb.size(), record, *radio, log);
        require(radio->control->get_num_of_rx_bytes(cfg.rx_split) == 97440, "actual RX byte contract mismatch");
        drain_bound_receive_queues_or_throw(record, *radio, log);
    }
    void transmit(int index) {
        before = capture_nic_snapshot(cfg.network_interface);
        require(before.valid, "NIC counters unavailable before TX");
        timeline = PacketControlTimeline{};
        timeline.tx_start_ns = monotonic_timestamp_ns();
        require(radio->stream->transmit(tx.data(), tx.size() * sizeof(int16_t)), "TX trigger/data send failed");
        timeline.tx_complete_ns = monotonic_timestamp_ns();
        ++record.transmitted_waveforms;
        write_log(log, "Campaign TX completed index=" + std::to_string(index));
    }
    void enable_rx() { radio->control->enable_rx_radio(true); }
    Capture receive_and_preserve(int index) {
        helix::slot_str slot(97440, 1740 * 4);
        timeline.receive_start_ns = monotonic_timestamp_ns();
        const bool ok = radio->stream->receive(&slot, 97440, false, false, false, false);
        timeline.receive_complete_ns = monotonic_timestamp_ns();
        const NicSnapshot after = capture_nic_snapshot(cfg.network_interface);
        save_transport_report(record, cfg, index, slot.transport, timeline, before, after);
        Capture c;
        c.receive_ok = ok && slot.data.size() == 97440;
        c.received_bytes = slot.transport.received_bytes;
        c.status = helix::udp_receive_status_name(slot.transport.status);
        c.desynchronized = slot.transport.desynchronized;
        c.counters_available = before.valid && after.valid && slot.transport.socket_overflow_reporting_enabled;
        c.counters_clean = slot.transport.overflow_end == slot.transport.overflow_start;
        for (const std::string name : {"rx_dropped", "rx_errors", "tx_dropped", "tx_errors", "rx_missed_errors", "rx_fifo_errors"}) {
            const auto a = before.counters.find(name);
            const auto b = after.counters.find(name);
            if (a == before.counters.end() || b == after.counters.end()) c.counters_available = false;
            else if (a->second != b->second) c.counters_clean = false;
        }
        for (const auto& d : slot.transport.datagrams) {
            c.lengths.push_back(static_cast<size_t>(std::max<ssize_t>(d.wire_bytes, 0)));
            if (d.truncated || d.source_ip != cfg.ip) c.counters_clean = false;
        }
        // Preserve even a complete grid whose transport counter gate failed;
        // do not discard a failure or label partial/zero-padded bytes a grid.
        if (c.receive_ok && c.received_bytes == 97440) {
            save_packet(record, record.raw_dir / ("Packet_" + std::to_string(index) + ".bin"), slot.data);
            ++record.received_packets;
        }
        if (!complete(c)) ++record.receive_failures;
        if (c.desynchronized) ++record.transport_desynchronizations;
        return c;
    }
    void between_packets() { std::this_thread::sleep_for(std::chrono::microseconds(100)); }
    void disable_rx() { if (radio) radio->control->enable_rx_radio(false); }
};

struct Mock {
    std::string scenario;
    std::vector<std::string> calls;
    bool enabled = false;
    void preflight() { calls.push_back("PREFLIGHT_MOCK"); require(scenario != "preflight_fail", "mock preflight fail"); }
    void transmit(int i) {
        require(enabled == (i >= 0), "mock actual RX state mismatch");
        calls.push_back("TX_" + std::to_string(i));
        require(scenario != "tx_fail_" + std::to_string(i), "mock ambiguous TX failure");
        if (scenario == "signal_after_" + std::to_string(i)) interrupted = 1;
    }
    void enable_rx() { calls.push_back("RX_ENABLE"); enabled = true; }
    Capture receive_and_preserve(int i) {
        calls.push_back("RECEIVE_" + std::to_string(i));
        Capture c{true, false, true, true, 97440, {8192,8192,8192,8192,8192,8192,8192,8192,8192,8192,8192,7328}, "complete"};
        if (scenario == "timeout_" + std::to_string(i)) { c.receive_ok = false; c.received_bytes = 0; c.lengths.clear(); c.status = "timeout_no_data"; }
        if (i == 0 && scenario == "partial_20") { c.receive_ok = false; c.received_bytes = 20; c.lengths = {20}; c.status = "unexpected_datagram_size"; }
        if (i == 0 && scenario == "partial_fragment") { c.receive_ok = false; c.received_bytes = 8192; c.lengths = {8192}; c.status = "timeout_partial"; }
        if (i == 0 && scenario == "wrong_last") c.lengths.back() = 7320;
        if (i == 0 && scenario == "counter_missing") c.counters_available = false;
        if (i == 0 && scenario == "counter_drop") c.counters_clean = false;
        if (i == 0 && scenario == "desync") c.desynchronized = true;
        if (i == 0 && scenario == "receive_throw") throw std::runtime_error("mock receive exception");
        return c;
    }
    void between_packets() { calls.push_back("WAIT_100US_MOCK"); }
    void disable_rx() { calls.push_back("RX_DISABLE"); enabled = false; }
};
} // namespace campaign_a

int main(int argc, char** argv) {
    using namespace campaign_a;
    try {
        require(argc >= 2, "Default is NO ACTION. --host-check OUT | --mock OUT SCENARIO | --check-host-receipt FILE | --check-approval FILE SHA | --execute-approved SHA");
        const std::string mode = argv[1];
        if (mode == "--check-host-receipt") {
            require(argc == 3, "bad receipt-check arguments");
            validate_host_receipt(read_json(argv[2])); check_hash(argv[2], host_sha);
            std::cout << "HOST_RECEIPT_V2_VERIFIED_NO_NETWORK\n"; return 0;
        }
        const Json host = verify_local();
        const Json spec = read_json(kSpecPath);
        RunnerConfig cfg = fixed_config(host, argc, argv);
        std::signal(SIGINT, stop_signal); std::signal(SIGTERM, stop_signal);
        if (mode == "--host-check") {
            require(argc == 3, "host-check accepts only an output path; no RF overrides");
            const fs::path out = fs::absolute(argv[2]); new_directory(out);
            RunRecord r = make_record(cfg, host, out);
            r.capture_status = "dry_run";
            finalize_manifest(cfg, r, host, "", Json{});
            exclusive_text(out / "HOST_CHECK.json", "{\"status\":\"PASS_HOST_ONLY_PREPARATION\",\"hardware_access\":false,\"live_authorization\":false,\"spec_sha256\":" + q(kSpecSha256) + ",\"runner_sha256\":" + q(cfg.runner_sha256) + "}\n");
            return 0;
        }
        if (mode == "--mock") {
            require(argc == 4, "mock accepts output and scenario only");
            const std::set<std::string> scenarios{"pass", "preflight_fail", "partial_20", "partial_fragment", "wrong_last", "counter_missing", "counter_drop", "desync", "receive_throw", "timeout_0", "timeout_1", "timeout_2", "timeout_3", "timeout_4", "tx_fail_-1", "tx_fail_0", "tx_fail_1", "tx_fail_2", "tx_fail_3", "tx_fail_4", "signal_after_-1", "signal_after_0"};
            require(scenarios.count(argv[3]), "unknown mock scenario");
            const fs::path out = fs::absolute(argv[2]); new_directory(out);
            Ledger ledger(out / "budget.jsonl", "MOCK_NO_HARDWARE_NO_LIVE_AUTHORITY", kSpecSha256, "NOT_AN_APPROVAL");
            Mock io{argv[3], {}, false};
            std::string error;
            try { acquire(io, ledger); } catch (const std::exception& e) { error = e.what(); }
            Json result; result.put("scope", "MOCK_ONLY_NOT_BOARD_EVIDENCE");
            result.put("error", error); result.put("attempts", ledger.attempts());
            result.put("rx_enabled_final", io.enabled); result.put("hardware_access", false);
            Json calls;
            for (const auto& s : io.calls) { Json value; value.put("", s); calls.push_back({"", value}); }
            result.add_child("calls", calls); exclusive_text(out / "mock.json", json_text(result));
            return error.empty() ? 0 : 2;
        }
        require(mode == "--check-approval" || mode == "--execute-approved", "unknown mode; no hardware accessed");
        const bool execute = mode == "--execute-approved";
        require(argc == (execute ? 3 : 4), "wrong approval arguments");
        const fs::path approval_path = execute ? base / "LIVE_APPROVAL.json" : fs::path(argv[2]);
        const std::string approval_sha = execute ? argv[2] : argv[3];
        check_hash(approval_path, approval_sha);
        const Json approval = read_json(approval_path);
        validate_approval(approval, kSpecSha256, cfg.runner_sha256, host);
        require(approval.get<bool>("runtime.fresh_boot_confirmed"), "current boot attestation absent");
        cfg.boot_session_id = approval.get<std::string>("runtime.boot_session_id");
        cfg.network_interface = approval.get<std::string>("runtime.network_interface");
        require(cfg.boot_session_id.size() >= 6 && cfg.boot_session_id.find("PENDING") == std::string::npos,
            "new boot session must be recorded at physical checkpoint");
        require(!cfg.network_interface.empty() && safe_interface_name(cfg.network_interface) && cfg.network_interface != "PENDING",
            "runtime NIC not recorded");
        if (!execute) { std::cout << "APPROVAL_CONTRACT_VALID_NO_HARDWARE_NOT_AUTHORITY\n"; return 0; }
        require(!approval.get<bool>("test_only", false), "synthetic test receipt is never live authority");
        // First permitted external-state boundary. This turn creates no
        // LIVE_APPROVAL.json and never invokes this branch with authority.
        cfg.dry_run = false; cfg.fresh_boot_confirmed = true;
        const fs::path live_root = root / spec.get<std::string>("live_result_root");
        new_directory(live_root); // permanent campaign lease, including setup failures
        Ledger ledger(live_root / "budget.jsonl", "LIVE_CAMPAIGN_A", kSpecSha256, approval_sha);
        RunRecord r = make_record(cfg, host, live_root);
        std::ifstream approval_input(approval_path);
        const std::string approval_bytes((std::istreambuf_iterator<char>(approval_input)), {});
        exclusive_text(live_root / "approval_receipt.json", approval_bytes);
        check_hash(live_root / "approval_receipt.json", approval_sha);
        std::ofstream log(r.log_path);
        require(log.is_open(), "run log unavailable");
        Hardware io(cfg, r, log);
        std::string error;
        r.capture_status = "running";
        try { acquire(io, ledger); r.capture_status = "complete"; }
        catch (const std::exception& e) { error = e.what(); r.error_message = error; r.capture_status = "failed"; }
        r.nic_end = capture_nic_snapshot(cfg.network_interface);
        finalize_manifest(cfg, r, host, approval_sha, approval);
        log.flush(); fsync_file(r.log_path);
        return error.empty() ? 0 : 2;
    } catch (const std::exception& error) {
        std::cerr << "Campaign A stopped: " << error.what() << '\n'; return 1;
    }
}
