// Isolated three-process successor identity/budget adapter. Frozen runner/engine/libraries
// are never edited. Reuse readback/transport helpers, not the generic CLI.
#define main frozen_experiment_runner_embedded_main
#include "/home/lab609/HELIX_Project_My_Develope/research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_successor_001/source_overlay/experiment_runner_10392.cpp"
#undef main
#include "barrier_repro_core.hpp"
#include "campaign_pins.hpp" // generated from the immutable preparation spec
#include "/home/lab609/HELIX_Project_My_Develope/research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/helix_rfdc_runtime_snapshot_3run_pilot_successor_001/runtime_observer.hpp"

namespace campaign_a {
const fs::path root = "/home/lab609/HELIX_Project_My_Develope";
const fs::path base = root /
    "research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/"
    "HELIX_MP4_RF_APPLICATION_BRIDGE_001/candidate";
void check_hash(const fs::path& path, const std::string& expected) {
    require(expected.size() == 64 && fs::is_regular_file(path) && ::sha256_file(path) == expected,
        "pinned file mismatch: " + path.string());
}
Json verify_local() {
    check_hash(kSpecPath, kSpecSha256);
    const Json spec = read_json(kSpecPath);
    for (const auto& pair : spec.get_child("pinned_files"))
        check_hash(pair.second.get<std::string>("path"), pair.second.get<std::string>("sha256"));
    const Json host = read_json(spec.get<std::string>("rx73_host_receipt"));
    require(host.get<std::string>("contract.rx_split") == "SPLIT7_3" &&
            host.get<int>("contract.runtime_ssb_sync") == 10392 &&
            host.get<int>("contract.expected_rx_bytes") == 91088,
            "RX73 historical format receipt mismatch");
    for (const auto& pair : host.get_child("provenance"))
        check_hash(pair.second.get<std::string>("path"), pair.second.get<std::string>("sha256"));
    return host; // Format provenance only; never historical BOOT/session authority.
}
std::string artifact(const Json& host, const std::string& name, const std::string& member = "path") {
    return host.get<std::string>("provenance." + name + "." + member);
}
RunnerConfig fixed_config(const Json& host, int argc, char** argv, int run_index) {
    RunnerConfig cfg;
    cfg.runner_executable = fs::canonical("/proc/self/exe").string();
    cfg.runner_sha256 = ::sha256_file(cfg.runner_executable);
    cfg.original_argv.assign(argv, argv + argc);
    cfg.working_directory = root.string();
    for (const auto& value : cfg.original_argv) {
        if (!cfg.shell_escaped_command.empty()) cfg.shell_escaped_command += ' ';
        cfg.shell_escaped_command += shell_quote(value);
    }
    cfg.experiment_name = kCampaignId;
    cfg.experiment_protocol = kProtocolId;
    cfg.dry_run = true; // changed only after independent campaign approval
    apply_rf_profile(cfg, "4p9-hfb-4to5");
    cfg.rf_environment = "conducted";
    cfg.rf_path_confirmed = true;
    cfg.attenuation_db = 20;
    cfg.attenuator_id = "lab609_fixed_20dB_dc8GHz_50ohm_reused_owner_attested";
    cfg.bandwidth_mode = BW_MODE_LOW;
    cfg.rx_split = SPLIT_7_2x; cfg.tx_split = SPLIT_7_2x;
    cfg.mod_order = MOD_QPSK; cfg.n_re = 145; cfg.code_rate_x1024 = 490;
    cfg.warmup_packets = 1; cfg.packets = 1;
    cfg.expected_rx_bytes_per_packet = 97440; cfg.udp_rx_mss = 8192;
    cfg.udp_rx_ifg = 819; cfg.require_all_packets = true;
    cfg.rfdc_program_passes = 1; cfg.rfdc_settle_ms = 100;
    cfg.inter_packet_us = 100;
    cfg.replicate_id = "RX73_PTRS_SUCCESSOR_BRACKET_R" + std::to_string(run_index);
    cfg.sequence_position = run_index;
    cfg.boot_image_sha256 = read_json(kSpecPath).get<std::string>("boot_image.sha256");
    cfg.waveform_profile_path = artifact(host, "waveform_profile");
    cfg.waveform_profile_sha256 = artifact(host, "waveform_profile", "sha256");
    cfg.ssb_sha256 = artifact(host, "ssb", "sha256");
    cfg.tx_sha256 = artifact(host, "tx", "sha256");
    cfg.mat_reference_sha256 = artifact(host, "mat_reference", "sha256");
    cfg.post_decoder_sha256 = artifact(host, "post_decoder", "sha256");
    cfg.decoder_self_test_sha256 = artifact(host, "decoder_self_test", "sha256");
    cfg.waveform_catalog_sha256 = artifact(host, "waveform_catalog", "sha256");
    cfg.b1_threshold_policy_sha256 = artifact(host, "threshold_policy", "sha256");
    cfg.run_note = "successor current session to be operator-attested; three-process fixed-profile qualification; "
        "runtime RX SSB delay=10392; MTS_RUNTIME_UNVERIFIED; "
        "full power-on UART provenance incomplete, retained by owner decision; "
        "same conducted path 20 dB; passive UDP and runner timelines required; "
        "TX fragmentation completion barrier 0xB000A000[0], pre-priming 0 to post-priming 1; "
        "one priming and one measured, max two TX reservations; no retry; continue only under pilot safety policy.";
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
struct Hardware {
    RunnerConfig& cfg; RunRecord& record; std::ofstream& log;
    std::unique_ptr<helix::helix> radio;
    std::vector<int16_t> ssb, tx;
    NicSnapshot before;
    PacketControlTimeline timeline;
    TxFragmentationCompletionBarrier completion_barrier;
    bool after_observation_complete = false;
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
        const fs::path run_root = record.result_dir.parent_path();
        const auto read_reg = [&](std::uint32_t address) {
            return radio->control->read_register(address);
        };
        helix_rfdc_successor::capture_canonical_config(
            run_root / "config_baseline_post_program.tsv", read_reg, true);
        helix_rfdc_successor::capture_runtime_snapshot(
            run_root / "snapshot_before",
            "PILOT_SUCCESSOR_R" + std::to_string(cfg.sequence_position) + "_BEFORE",
            read_reg);
        write_log(log, "POST_PROGRAM_CONFIG_BASELINE_AND_RUNTIME_SNAPSHOT_BEFORE_PASS");
    }
    void observe_after_measured() {
        require(!after_observation_complete, "post-experiment observation already captured");
        const fs::path run_root = record.result_dir.parent_path();
        const auto read_reg = [&](std::uint32_t address) {
            return radio->control->read_register(address);
        };
        helix_rfdc_successor::capture_runtime_snapshot(
            run_root / "snapshot_after",
            "PILOT_SUCCESSOR_R" + std::to_string(cfg.sequence_position) + "_AFTER",
            read_reg);
        helix_rfdc_successor::capture_canonical_config(
            run_root / "config_verify_post_experiment.tsv", read_reg, true);
        after_observation_complete = true;
        write_log(log, "RUNTIME_SNAPSHOT_AFTER_AND_POST_EXPERIMENT_CONFIG_VERIFY_PASS");
    }
    void observe_after_if_missing() {
        if (!after_observation_complete && radio) observe_after_measured();
    }
    void transmit(int index) {
        low_time::TransactionScope observer_role(index,tx.data());
        before = capture_nic_snapshot(cfg.network_interface);
        require(before.valid, "NIC counters unavailable before TX");
        timeline = PacketControlTimeline{};
        timeline.tx_start_ns = monotonic_timestamp_ns();
        require(radio->stream->transmit(tx.data(), tx.size() * sizeof(int16_t)), "TX trigger/data send failed");
        timeline.tx_complete_ns = monotonic_timestamp_ns();
        ++record.transmitted_waveforms;
        write_log(log, "Campaign TX completed index=" + std::to_string(index));
    }
    static std::string status_text(const BarrierSample& sample) {
        std::ostringstream out;
        out << sample.phase << " elapsed_us=" << sample.elapsed_us
            << " address=0x" << std::hex << std::uppercase
            << kTxFragmentationStatusAddress << " raw=0x" << sample.raw_value
            << std::dec << " transfer_completed="
            << ((sample.raw_value & kTxFragmentationCompletionMask) ? 1 : 0);
        return out.str();
    }
    void arm_priming_completion_barrier() {
        const uint32_t raw = radio->control->read_register(
            STREAM_MANAGER_ADDR + CONTROL_REG_OFFSET);
        completion_barrier.observe_pre_priming_baseline(raw);
        write_log(log, status_text(completion_barrier.samples().back()));
    }
    void wait_priming_completion_barrier() {
        completion_barrier.wait_after_priming(
            [&]() {
                return radio->control->read_register(
                    STREAM_MANAGER_ADDR + CONTROL_REG_OFFSET);
            },
            [&](const BarrierSample& sample) { write_log(log, status_text(sample)); });
        require(completion_barrier.transition_observed(),
            "completion barrier returned without 0->1 transition");
        write_log(log, "TX fragmentation completion barrier PASS: observed 0->1 before RX enable/measured TX");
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
    TxFragmentationCompletionBarrier completion_barrier;
    size_t completion_poll_count = 0;
    bool after_observation_complete = false;
    void preflight() { calls.push_back("PREFLIGHT_MOCK"); require(scenario != "preflight_fail", "mock preflight fail"); }
    void transmit(int i) {
        require(enabled == (i >= 0), "mock actual RX state mismatch");
        calls.push_back("TX_" + std::to_string(i));
        require(scenario != "tx_fail_" + std::to_string(i), "mock ambiguous TX failure");
        if (scenario == "signal_after_" + std::to_string(i)) interrupted = 1;
    }
    void arm_priming_completion_barrier() {
        calls.push_back("BARRIER_BASELINE_READ");
        const uint32_t raw = scenario == "stale_one" ? 1u : 0u;
        completion_barrier.observe_pre_priming_baseline(raw);
        calls.push_back("BARRIER_BASELINE_ZERO");
    }
    void wait_priming_completion_barrier() {
        calls.push_back("BARRIER_WAIT_BEGIN");
        completion_barrier.wait_after_priming(
            [&]() {
                ++completion_poll_count;
                const uint32_t raw = scenario == "always_zero_timeout"
                    ? 0u : (completion_poll_count >= 3 ? 1u : 0u);
                calls.push_back("BARRIER_POLL_" + std::to_string(raw));
                return raw;
            },
            [&](const BarrierSample&) {});
        calls.push_back("BARRIER_TRANSITION_0_TO_1");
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
    void observe_after_measured() {
        calls.push_back("RUNTIME_SNAPSHOT_AFTER_CONFIG_VERIFY");
        after_observation_complete = true;
    }
    void observe_after_if_missing() {
        if (!after_observation_complete) observe_after_measured();
    }
    void between_packets() { calls.push_back("WAIT_100US_MOCK"); }
    void disable_rx() { calls.push_back("RX_DISABLE"); enabled = false; }
};
} // namespace campaign_a

