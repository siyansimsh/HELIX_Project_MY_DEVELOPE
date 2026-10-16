#include "../include/helix.h"
#include "../include/defines.h"
#include "../examples/helpers.h"

#include <arpa/inet.h>
#include <boost/property_tree/json_parser.hpp>
#include <boost/property_tree/ptree.hpp>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cctype>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cerrno>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <memory>
#include <optional>
#include <set>
#include <sched.h>
#include <sstream>
#include <stdexcept>
#include <string>
#include <sys/socket.h>
#include <fcntl.h>
#include <thread>
#include <unistd.h>
#include <vector>

namespace fs = std::filesystem;

namespace {

constexpr double kRfdcSampleRateMhz = 3932.16;
constexpr uint32_t kRfdcAxiBase = 0xB00C0000U;
constexpr uint32_t kRfdcTilesEnabledAddress = kRfdcAxiBase + 0x00A0U;
constexpr uint32_t kDacBlockBase = kRfdcAxiBase + 0x6000U;
constexpr uint32_t kAdcBlockBase = kRfdcAxiBase + 0x16000U + 2U * 0x4000U;
constexpr uint32_t kAdcPairedBlockBase = kAdcBlockBase + 0x0400U;
constexpr uint32_t kNcoUpperOffset = 0x0094U;
constexpr uint32_t kNcoMiddleOffset = 0x0098U;
constexpr uint32_t kNcoLowerOffset = 0x009CU;
constexpr uint32_t kDacNyquistOffset = 0x01C4U;
constexpr uint32_t kAdcNyquistOffset = 0x0154U;
constexpr uint32_t kAdcCalibrationModeOffset = 0x0168U;
constexpr uint32_t kDacDatapathOffset = 0x0034U;
constexpr uint32_t kMixerModeOffset = 0x0088U;
constexpr uint32_t kNcoUpdateOffset = 0x008CU;
constexpr uint32_t kNcoUpdateEventSourceMask = 0x00000007U;
constexpr uint64_t kNcoWordMask = (uint64_t{1} << 48U) - 1U;
constexpr uint32_t kPacketizerStatus0Address = 0xB001500CU;
// RX6 passive LDPC observability is a versioned RTL capability, not an
// inferred property of any BOOT image.  A live run must explicitly request
// it; the preflight then reads this word twice and fails closed before TX if
// the deployed image does not implement the expected page.
constexpr uint32_t kLdpcHandshakeObservabilityMagicMasked = 0x4C440100U;
constexpr uint32_t kLdpcHandshakeObservabilityMagicMask = 0xFFFFFF00U;
constexpr const char* kDirectRfAbProtocol =
    "directrf-2p4-attenuation-programming-v1";
constexpr const char* kDirectRfBootSha256 =
    "0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c";

struct BwLowProfileAllowance {
    const char* profile_id;
    const char* profile_sha256;
    uint8_t rx_split;
    uint32_t expected_rx_bytes;
    bool require_metadata_disabled;
    const char* required_rf_environment = nullptr;
    // Hardware access is split deliberately: a no-TX readback may be
    // authorized independently of any later waveform transmission.
    bool no_tx_preflight_allowed = true;
    bool live_tx_allowed = true;
};

constexpr std::array<BwLowProfileAllowance, 7> kBwLowProfileAllowList = {{
    {
        "2p4_qpsk_n145_r490_bw_low_tx7_2x_rx6",
        "5b65df73c7cdb5b2bc3dd1929640dba901b222a6e4290fb6c433d7bb44b3139f",
        SPLIT_6,
        2904U,
        false,
    },
    {
        "2p4_qpsk_n145_r490_bw_low_tx7_2x_rx8_diag",
        "c8aae92b4c4a8405fe74c171b83f72d7e86db95eb0eccad80f8ff96f56ae859e",
        SPLIT_8,
        15474U * 8U,
        true,
    },
    {
        "4p95_qpsk_n145_r490_bw_low_tx7_2x_rx6",
        "2882c558365962e0ded23f5a8c8395b444039ff7f7ed78db9f034b90a3e619c5",
        SPLIT_6,
        2904U,
        false,
    },
    {
        "4p9_qpsk_n145_r490_bw_low_tx7_2x_rx6",
        "ccb5784d4ee7580ca3e6b2cb63e31f5805ef83bdcf7429709d1af38d2b8feb59",
        SPLIT_6,
        2904U,
        false,
        "conducted",
        true,
        false,
    },
    {
        "4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x",
        "711b4650e13a81dbb3f49f9f10bd9630e8a4b8d27a520cc577d6f48ef96bbba9",
        SPLIT_7_2x,
        97440U,
        false,
        "conducted",
        true,
        false,
    },
    {
        "4p95_qpsk_n145_r490_bw_low_tx7_2x_rx8_diag",
        "6986ae1ddd66a67d180bd73a4634050f8d9bad9847787b25548235e0c598f419",
        SPLIT_8,
        15474U * 8U,
        true,
    },
    {
        "5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6",
        "b7f43be67c57a2c31002752a397b46807c2687d214a845472f91600d2a8bd9ad",
        SPLIT_6,
        2904U,
        false,
    },
}};

struct RunnerConfig {
    std::string mode = "loopback";
    std::string runner_executable;
    std::vector<std::string> original_argv;
    std::string shell_escaped_command;
    std::string working_directory;
    std::string experiment_name = "loopback";
    std::string ip = "192.168.5.128";
    std::string network_interface;
    std::string result_root = "results";
    std::string tx_data_root = "matlab/TX_data";
    std::string waveform_profile_path;
    std::string waveform_profile_sha256;
    std::string tx_sequence_manifest_path;
    std::string tx_sequence_manifest_sha256;
    bool tx_data_root_option_used = false;
    uint8_t rx_split = SPLIT_6;
    uint8_t tx_split = SPLIT_7_3;
    uint8_t mod_order = MOD_QPSK;
    uint8_t bandwidth_mode = BW_MODE_HIGH;
    int n_re = 145;
    int code_rate_x1024 = 490;
    bool legacy_rate_option_used = false;
    float tx_ifs = 0.0f;
    int packets = 5;
    uint32_t udp_rx_mss = 1024 * 8;
    uint32_t udp_rx_ifg = (1024 * 8) / 10;
    // Keep one RF waveform in a single radio-side transfer. Fragmenting the
    // time-domain SPLIT8 waveform changes slot boundaries and prevents RX sync.
    uint64_t radio_tx_mss = (uint64_t{1} << 35) - 1;
    uint32_t radio_tx_ifg = 0;
    bool ce_enable = false;
    bool energy_enable = false;
    bool cfo_enable = false;
    bool pre_ce_enable = false;
    bool realtime = false;
    bool dry_run = false;
    bool preflight_only = false;
    int inter_packet_us = 100;
    int warmup_packets = 0;
    int rx_visible_startup_packets = 0;
    bool rearm_before_startup_acquisition = false;
    bool rearm_rx_per_packet = false;
    bool rearm_before_first_packet = false;
    bool reinit_platform_per_packet = false;
    bool reconfigure_radio_per_packet = false;
    bool reconfigure_digital_per_packet = false;
    bool direct_loopback_order = false;
    bool source_faithful_2p4_order = false;
    bool require_ldpc_handshake_observability = false;
    int rx_rearm_us = 100;
    int ssb_post_load_settle_ms = 0;
    int initial_rx_settle_us = 0;
    bool arm_rx_before_tx = false;
    int rx_prearm_settle_us = 0;
    std::string rf_profile = "400-lfb";
    float rf_center_mhz = 400.0f;
    float dac_nco_request_mhz = 400.0f;
    float adc_nco_request_mhz = -400.0f;
    uint32_t nyquist_zone = 1;
    std::string xm655_path = "LFB";
    std::string xm655_nominal_band = "10 MHz-1 GHz";
    bool rf_path_confirmed = false;
    bool hfb_5to6_path_confirmed = false;
    std::string rf_environment = "unspecified";
    double attenuation_db = -1.0;
    std::string experiment_protocol;
    std::string ab_cell;
    std::string run_note;
    bool fresh_boot_confirmed = false;
    std::string boot_session_id;
    std::string boot_session_id_source = "operator-supplied";
    std::string replicate_id;
    int sequence_position = 0;
    std::string attenuator_id;
    std::string attenuator_id_source = "operator-supplied";
    std::string boot_image_sha256;
    std::string runner_sha256;
    std::string ssb_sha256;
    std::string tx_sha256;
    std::string mat_reference_sha256;
    std::string waveform_catalog_sha256;
    std::string post_decoder_sha256;
    std::string decoder_self_test_sha256;
    std::string b1_threshold_policy_sha256;
    uint32_t expected_rx_bytes_per_packet = 0;
    bool require_all_packets = false;
    bool verify_rfdc_readback = true;
    int rfdc_program_passes = 1;
    int rfdc_settle_ms = 10;
};

struct SequenceArtifact {
    fs::path path;
    std::string expected_sha256;
    std::string actual_sha256;
    uintmax_t expected_size_bytes = 0;
    uintmax_t actual_size_bytes = 0;
    std::vector<uint8_t> bytes;
    std::vector<int16_t> int16_samples;
};

struct SequenceEntry {
    std::string role;
    int packet_index = -1;
    int source_chunk_index = -1;
    SequenceArtifact tb;
    SequenceArtifact waveform;
    std::string capture_name;
};

struct SequencePlan {
    static constexpr const char* kStandardVariant = "p0_standard_1_plus_5";
    static constexpr const char* kTransitionDiagnosticKind =
        "p0_sacrificial_data_transition_chunk2_v1";

    fs::path manifest_path;
    std::string expected_manifest_sha256;
    std::string actual_manifest_sha256;
    fs::path profile_path;
    std::string expected_profile_sha256;
    std::string actual_profile_sha256;
    std::string profile_id;
    std::string xm655_path;
    int xm655_band_min_mhz = 0;
    int xm655_band_max_mhz = 0;
    std::string tx_port_label;
    std::string rx_port_label;
    std::string conducted_connection;
    fs::path validated_boot_path;
    std::string expected_validated_boot_sha256;
    std::string actual_validated_boot_sha256;
    SequenceArtifact ssb;
    std::vector<SequenceEntry> entries;
    std::string variant = kStandardVariant;
    int planned_transition = 0;

    bool has_transition() const { return planned_transition == 1; }
    size_t expected_entry_count() const {
        return has_transition() ? 7U : 6U;
    }
};

struct NicSnapshot {
    bool valid = false;
    std::string interface_name;
    std::string error;
    int64_t monotonic_timestamp_ns = 0;
    std::map<std::string, uint64_t> counters;
};

struct PacketControlTimeline {
    bool rearm_applied = false;
    int64_t rx_disable_command_ns = 0;
    int64_t rx_disable_return_ns = 0;
    int64_t rx_enable_command_ns = 0;
    int64_t rx_enable_return_ns = 0;
    bool rx_stream_prearm_applied = false;
    int64_t rx_stream_arm_command_ns = 0;
    int64_t rx_stream_arm_return_ns = 0;
    int64_t tx_start_ns = 0;
    int64_t tx_complete_ns = 0;
    int64_t receive_start_ns = 0;
    int64_t receive_complete_ns = 0;
};

struct RegisterReadback {
    std::string name;
    uint32_t address = 0;
    uint32_t expected = 0;
    uint32_t actual = 0;
};

struct PreCeDebugStatus {
    bool attempted = false;
    bool stable = false;
    std::string phase;
    int packet_index = -1;
    std::string error;
    uint32_t address = kPacketizerStatus0Address;
    uint32_t raw = 0;
    uint32_t valid_beat_count = 0;
    uint32_t valid_last_count = 0;
    bool valid_count_saturated = false;
    bool fifo_valid_seen = false;
    bool fifo_last_seen = false;
    bool packetizer_start_seen = false;
    uint32_t packetizer_state = 0;
    bool metadata_transfer_seen = false;
    bool metadata_tlast_seen = false;
    bool pre_ce_requested_seen = false;
    bool packetizer_enable_seen = false;
    bool fifo_read_seen = false;
};

struct RunRecord {
    struct LdpcRegisterReceipt {
        size_t verification_index = 0;
        std::string phase;
        size_t index = 0;
        uint32_t address = 0;
        uint32_t expected = 0;
        uint32_t read1 = 0;
        int64_t read1_monotonic_timestamp_ns = 0;
        bool read1_completed = false;
        uint32_t read2 = 0;
        int64_t read2_monotonic_timestamp_ns = 0;
        bool read2_completed = false;
        bool stable = false;
        bool match = false;
        std::string error;
    };

    struct SchedulerEvidence {
        bool requested = false;
        bool apply_attempted = false;
        std::string requested_policy = "SCHED_FIFO";
        int requested_priority = -1;
        std::vector<int> requested_cpu_affinity{0};
        bool affinity_apply_succeeded = false;
        std::string affinity_apply_error;
        bool policy_apply_succeeded = false;
        std::string policy_apply_error;
        bool effective_query_succeeded = false;
        std::string effective_query_error;
        int effective_policy_value = -1;
        std::string effective_policy = "unknown";
        int effective_priority = -1;
        std::vector<int> effective_cpu_affinity;
        bool request_fully_effective = false;
    };

    struct LdpcHandshakeSnapshot {
        int packet_index = -1;
        bool performed = false;
        uint32_t magic_and_flags = 0;
        uint32_t accepted_beats = 0;
        uint32_t stalled_cycles = 0;
        uint32_t lastin_snapshot = 0;
        std::array<uint32_t, 3> cb_input{};
        std::array<uint32_t, 3> cb_zero_value_bytes{};
        std::string error;
    };

    fs::path result_dir;
    fs::path final_result_dir;
    bool atomic_output = false;
    fs::path raw_dir;
    fs::path metadata_dir;
    fs::path transport_dir;
    fs::path log_path;
    fs::path manifest_path;
    fs::path receive_manifest_path;
    fs::path executed_command_path;
    std::vector<std::string> packet_files;
    std::vector<std::string> channel_estimation_files;
    std::vector<std::string> pre_ce_grid_files;
    std::vector<std::string> transport_files;
    std::vector<double> signal_power;
    std::vector<double> noise_power;
    std::vector<double> cfo_hz;
    uint32_t rx_bytes_per_packet = 0;
    uint32_t channel_estimation_bytes_per_packet = 0;
    uint32_t pre_ce_grid_bytes_per_packet = 0;
    int received_packets = 0;
    int transmitted_waveforms = 0;
    int receive_failures = 0;
    int startup_acquisitions_received = 0;
    int startup_acquisition_failures = 0;
    uint64_t startup_discarded_bytes = 0;
    int transport_desynchronizations = 0;
    int priming_received = 0;
    int transition_received = 0;
    int valid_channel_estimation_packets = 0;
    int valid_pre_ce_grid_packets = 0;
    std::string ssb_waveform;
    std::string tx_waveform;
    uintmax_t ssb_source_file_bytes = 0;
    uintmax_t tx_source_file_bytes = 0;
    uintmax_t mat_reference_file_bytes = 0;
    uintmax_t host_analyzer_file_bytes = 0;
    size_t ssb_sample_count = 0;
    size_t tx_sample_count = 0;
    uintmax_t ssb_payload_bytes = 0;
    uintmax_t tx_payload_bytes = 0;
    std::string capture_status = "created";
    std::string error_message;
    std::string started_local;
    std::string finished_local;
    bool rfdc_readback_performed = false;
    bool rfdc_readback_passed = false;
    std::string rfdc_readback_error;
    uint32_t rfdc_tiles_enabled = 0;
    uint32_t dac_datapath_register = 0;
    uint32_t dac_mixer_mode_register = 0;
    uint32_t adc_mixer_mode_register = 0;
    uint32_t adc_paired_mixer_mode_register = 0;
    uint32_t dac_nyquist_register = 0;
    uint32_t adc_nyquist_register = 0;
    uint32_t adc_paired_nyquist_register = 0;
    uint32_t adc_calibration_mode_register = 0;
    uint32_t dac_nco_update_register = 0;
    uint32_t adc_nco_update_register = 0;
    uint32_t adc_paired_nco_update_register = 0;
    uint64_t dac_nco_word = 0;
    uint64_t adc_nco_word = 0;
    uint64_t adc_paired_nco_word = 0;
    uint64_t expected_dac_nco_word = 0;
    uint64_t expected_adc_nco_word = 0;
    bool pl_readback_performed = false;
    bool pl_readback_passed = false;
    std::string pl_readback_error;
    std::vector<RegisterReadback> pl_registers;
    bool ldpc_register_receipt_performed = false;
    bool ldpc_register_receipt_passed = false;
    std::string ldpc_register_receipt_started_local;
    std::string ldpc_register_receipt_finished_local;
    std::string ldpc_register_receipt_error;
    std::vector<LdpcRegisterReceipt> ldpc_register_receipts;
    bool ssb_lbm_readback_performed = false;
    bool ssb_lbm_readback_passed = false;
    std::string ssb_lbm_readback_error;
    std::vector<RegisterReadback> ssb_lbm_registers;
    bool ldpc_handshake_observability_preflight_performed = false;
    bool ldpc_handshake_observability_preflight_passed = false;
    uint32_t ldpc_handshake_observability_magic_and_flags = 0;
    std::string ldpc_handshake_observability_preflight_error;
    std::vector<LdpcHandshakeSnapshot> ldpc_handshake_snapshots;
    bool artifact_hashes_verified = false;
    std::string actual_runner_sha256;
    std::string actual_ssb_sha256;
    std::string actual_tx_sha256;
    std::string actual_mat_reference_sha256;
    std::string actual_waveform_profile_sha256;
    std::string actual_host_analyzer_sha256;
    std::string waveform_profile_path;
    std::string waveform_profile_id;
    std::string waveform_profile_validation_status;
    std::string waveform_profile_validation_report;
    std::string waveform_profile_validation_report_sha256;
    std::string mat_reference_path;
    std::string host_analyzer_path;
    std::string network_interface;
    NicSnapshot nic_start;
    NicSnapshot nic_end;
    bool sequence_validated = false;
    std::string sequence_manifest_path;
    std::string actual_sequence_manifest_sha256;
    std::string sequence_profile_path;
    std::string actual_sequence_profile_sha256;
    std::string sequence_profile_id;
    std::string sequence_xm655_path;
    int sequence_xm655_band_min_mhz = 0;
    int sequence_xm655_band_max_mhz = 0;
    std::string sequence_tx_port_label;
    std::string sequence_rx_port_label;
    std::string sequence_conducted_connection;
    std::string sequence_validated_boot_path;
    std::string sequence_validated_boot_sha256;
    std::string sequence_variant = SequencePlan::kStandardVariant;
    int planned_transition = 0;
    std::vector<std::string> planned_capture_names;
    struct SequenceReceiveRecord {
        std::string role;
        int packet_index = -1;
        int source_chunk_index = -1;
        std::string capture_name;
        bool attempted = false;
        bool transport_complete = false;
        std::string transport_status = "planned";
        size_t expected_bytes = 0;
        size_t observed_bytes = 0;
        std::string transport_report;
        bool capture_saved = false;
    };
    std::vector<SequenceReceiveRecord> sequence_receives;
    bool network_preflight_performed = false;
    bool network_preflight_passed = false;
    std::string network_preflight_error;
    int network_mtu = 0;
    uint64_t rmem_default = 0;
    uint64_t rmem_max = 0;
    uint64_t wmem_default = 0;
    uint64_t wmem_max = 0;
    int probe_socket_rcvbuf = 0;
    uint64_t stale_udp_rx_queue_bytes = 0;
    bool stale_udp_queue_preflight_performed = false;
    bool stale_udp_queue_preflight_passed = false;
    std::string stale_udp_queue_preflight_error;
    uint16_t stale_udp_queue_preflight_port = UDP_DATA_PORT;
    int64_t stale_udp_queue_preflight_monotonic_timestamp_ns = 0;
    uint64_t stale_udp_queue_preflight_bytes = 0;
    bool stale_udp_prebind_check_passed = false;
    bool stale_udp_bound_drain_performed = false;
    int64_t stale_udp_bound_drain_monotonic_timestamp_ns = 0;
    uint64_t stale_udp_data_drained_datagrams = 0;
    uint64_t stale_udp_data_drained_bytes = 0;
    uint64_t stale_udp_metadata_drained_datagrams = 0;
    uint64_t stale_udp_metadata_drained_bytes = 0;
    SchedulerEvidence scheduler;
    std::vector<PreCeDebugStatus> pre_ce_debug_status;
};

std::string shell_capture(const std::string& command) {
    std::array<char, 256> buffer{};
    std::string result;
    std::unique_ptr<FILE, decltype(&pclose)> pipe(popen(command.c_str(), "r"), pclose);
    if (!pipe) {
        return "";
    }
    while (fgets(buffer.data(), static_cast<int>(buffer.size()), pipe.get()) != nullptr) {
        result += buffer.data();
    }
    while (!result.empty() && (result.back() == '\n' || result.back() == '\r')) {
        result.pop_back();
    }
    return result;
}

std::string shell_quote(const std::string& value) {
    std::string quoted = "'";
    for (char c : value) {
        if (c == '\'') {
            quoted += "'\\''";
        } else {
            quoted += c;
        }
    }
    quoted += "'";
    return quoted;
}

std::string shell_escape_command(const std::vector<std::string>& argv) {
    std::ostringstream command;
    for (size_t index = 0; index < argv.size(); ++index) {
        if (index) {
            command << " ";
        }
        command << shell_quote(argv[index]);
    }
    return command.str();
}

std::string sha256_file(const fs::path& path) {
    const std::string output = shell_capture(
        "sha256sum -- " + shell_quote(path.string()) + " 2>/dev/null");
    const size_t separator = output.find_first_of(" \t");
    const std::string digest = output.substr(0, separator);
    const bool valid = digest.size() == 64U &&
        std::all_of(digest.begin(), digest.end(),
                    [](unsigned char c) { return std::isxdigit(c); });
    if (!valid) {
        throw std::runtime_error("Could not compute SHA-256 for " + path.string());
    }
    std::string normalized = digest;
    std::transform(normalized.begin(), normalized.end(), normalized.begin(),
                   [](unsigned char c) { return std::tolower(c); });
    return normalized;
}

std::string json_escape(const std::string& input) {
    std::ostringstream out;
    for (char c : input) {
        switch (c) {
            case '\\': out << "\\\\"; break;
            case '"': out << "\\\""; break;
            case '\n': out << "\\n"; break;
            case '\r': out << "\\r"; break;
            case '\t': out << "\\t"; break;
            default: out << c; break;
        }
    }
    return out.str();
}

std::string normalized_sha256(const std::string& value,
                              const std::string& label) {
    const bool valid = value.size() == 64U &&
        std::all_of(value.begin(), value.end(),
                    [](unsigned char c) { return std::isxdigit(c); });
    if (!valid) {
        throw std::runtime_error(
            label + " must contain exactly 64 hexadecimal characters");
    }
    std::string normalized = value;
    std::transform(normalized.begin(), normalized.end(), normalized.begin(),
                   [](unsigned char c) { return std::tolower(c); });
    return normalized;
}

std::vector<uint8_t> read_binary_file_exact(const fs::path& path,
                                            uintmax_t expected_size,
                                            const std::string& label) {
    std::error_code ec;
    const uintmax_t actual_size = fs::file_size(path, ec);
    if (ec || actual_size != expected_size) {
        throw std::runtime_error(
            label + " size mismatch: expected " +
            std::to_string(expected_size) + ", got " +
            (ec ? std::string("unreadable") : std::to_string(actual_size)));
    }
    std::ifstream input(path, std::ios::binary);
    if (!input.is_open()) {
        throw std::runtime_error("Could not open " + label + ": " +
                                 path.string());
    }
    std::vector<uint8_t> bytes(static_cast<size_t>(actual_size));
    input.read(reinterpret_cast<char*>(bytes.data()),
               static_cast<std::streamsize>(bytes.size()));
    if (!input || input.gcount() != static_cast<std::streamsize>(bytes.size())) {
        throw std::runtime_error("Could not read complete " + label + ": " +
                                 path.string());
    }
    return bytes;
}

std::vector<int16_t> decode_little_endian_int16(
    const std::vector<uint8_t>& bytes,
    const std::string& label) {
    if (bytes.empty() || bytes.size() % 2U != 0U) {
        throw std::runtime_error(
            label + " must be a non-empty little-endian int16 binary");
    }
    std::vector<int16_t> samples(bytes.size() / 2U);
    for (size_t index = 0; index < samples.size(); ++index) {
        const uint16_t raw =
            static_cast<uint16_t>(bytes[index * 2U]) |
            (static_cast<uint16_t>(bytes[index * 2U + 1U]) << 8U);
        samples[index] = static_cast<int16_t>(raw);
    }
    return samples;
}

std::string split_name(uint8_t split) {
    switch (split) {
        case SPLIT_6: return "SPLIT6";
        case SPLIT_7_3: return "SPLIT7_3";
        case SPLIT_7_2: return "SPLIT7_2";
        case SPLIT_7_2x: return "SPLIT7_2x";
        case SPLIT_8: return "SPLIT8";
        case FFT_ACCEL: return "FFT_ACCEL";
        case LDPC_ACCEL: return "LDPC_ACCEL";
        case ALL_RX_ACCEL: return "ALL_RX_ACCEL";
        default: return "UNKNOWN";
    }
}

std::string modulation_name(uint8_t mod_order) {
    switch (mod_order) {
        case MOD_BPSK: return "BPSK";
        case MOD_QPSK: return "QPSK";
        case MOD_16QAM: return "16QAM";
        case MOD_64QAM: return "64QAM";
        case MOD_256QAM: return "256QAM";
        default: return "UNKNOWN";
    }
}

std::string bandwidth_name(uint8_t bw) {
    return bw == BW_MODE_HIGH ? "BW_MODE_HIGH" : "BW_MODE_LOW";
}

double nominal_grid_bandwidth_mhz(const RunnerConfig& cfg) {
    const double subcarrier_spacing_mhz =
        cfg.bandwidth_mode == BW_MODE_HIGH ? 0.240 : 0.030;
    return static_cast<double>(cfg.n_re) * SUBCARRIERS_PER_RE * subcarrier_spacing_mhz;
}

std::pair<double, double> xm655_path_bounds_mhz(const RunnerConfig& cfg) {
    if (cfg.rf_profile == "400-lfb") return {10.0, 1000.0};
    if (cfg.rf_profile == "1p8-mfb-diag" || cfg.rf_profile == "2p4-mfb") {
        return {1000.0, 4000.0};
    }
    if (cfg.rf_profile == "4p9-hfb-4to5" ||
        cfg.rf_profile == "4p95-hfb-4to5") {
        return {4000.0, 5000.0};
    }
    if (cfg.rf_profile == "5p25-hfb-5to6") return {5000.0, 6000.0};
    return {5000.0, 6000.0};
}

std::pair<double, double> nyquist_band_bounds_mhz(const RunnerConfig& cfg) {
    if (cfg.rf_profile == "400-lfb" || cfg.rf_profile == "1p8-mfb-diag") {
        return {0.0, kRfdcSampleRateMhz / 2.0};
    }
    if (cfg.rf_profile == "2p4-mfb") {
        return {kRfdcSampleRateMhz / 2.0, kRfdcSampleRateMhz};
    }
    return {kRfdcSampleRateMhz, 1.5 * kRfdcSampleRateMhz};
}

void validate_rf_bandwidth(const RunnerConfig& cfg) {
    const double half_bandwidth = nominal_grid_bandwidth_mhz(cfg) / 2.0;
    const double lower_edge = cfg.rf_center_mhz - half_bandwidth;
    const double upper_edge = cfg.rf_center_mhz + half_bandwidth;
    const auto path_bounds = xm655_path_bounds_mhz(cfg);
    const auto nyquist_bounds = nyquist_band_bounds_mhz(cfg);
    if (lower_edge < path_bounds.first || upper_edge > path_bounds.second) {
        std::ostringstream message;
        message << "Nominal OFDM grid " << lower_edge << "-" << upper_edge
                << " MHz exceeds the " << cfg.xm655_path << " path range "
                << path_bounds.first << "-" << path_bounds.second << " MHz";
        throw std::invalid_argument(message.str());
    }
    if (lower_edge < nyquist_bounds.first || upper_edge > nyquist_bounds.second) {
        std::ostringstream message;
        message << "Nominal OFDM grid " << lower_edge << "-" << upper_edge
                << " MHz crosses the selected RFDC Nyquist band "
                << nyquist_bounds.first << "-" << nyquist_bounds.second << " MHz";
        throw std::invalid_argument(message.str());
    }
}

std::string normalize_token(std::string value) {
    std::transform(value.begin(), value.end(), value.begin(),
                   [](unsigned char c) { return std::tolower(c); });
    std::replace(value.begin(), value.end(), '_', '-');
    return value;
}

void apply_rf_profile(RunnerConfig& cfg, const std::string& value) {
    const std::string profile = normalize_token(value);
    if (profile == "400" || profile == "400-lfb" || profile == "lfb") {
        cfg.rf_profile = "400-lfb";
        cfg.rf_center_mhz = 400.0f;
        cfg.dac_nco_request_mhz = 400.0f;
        cfg.adc_nco_request_mhz = -400.0f;
        cfg.nyquist_zone = 1;
        cfg.xm655_path = "LFB";
        cfg.xm655_nominal_band = "10 MHz-1 GHz";
    } else if (profile == "1800" || profile == "1.8" || profile == "1p8" ||
               profile == "1p8-mfb-diag") {
        cfg.rf_profile = "1p8-mfb-diag";
        cfg.rf_center_mhz = 1800.0f;
        cfg.dac_nco_request_mhz = 1800.0f;
        cfg.adc_nco_request_mhz = -1800.0f;
        cfg.nyquist_zone = 1;
        cfg.xm655_path = "MFB";
        cfg.xm655_nominal_band = "1-4 GHz";
    } else if (profile == "2400" || profile == "2.4" || profile == "2p4" ||
               profile == "2p4-mfb" || profile == "mfb") {
        cfg.rf_profile = "2p4-mfb";
        cfg.rf_center_mhz = 2400.0f;
        // PG269 NCO Frequency Conversion: preserving spectrum orientation in
        // an even Nyquist band requires a negative up-conversion request and
        // a positive down-conversion request.
        cfg.dac_nco_request_mhz = -2400.0f;
        cfg.adc_nco_request_mhz = 2400.0f;
        cfg.nyquist_zone = 2;
        cfg.xm655_path = "MFB";
        cfg.xm655_nominal_band = "1-4 GHz";
    } else if (profile == "5500" || profile == "5.5" || profile == "5p5" ||
               profile == "5p5-hfb" || profile == "hfb") {
        cfg.rf_profile = "5p5-hfb";
        cfg.rf_center_mhz = 5500.0f;
        cfg.dac_nco_request_mhz = 5500.0f;
        cfg.adc_nco_request_mhz = -5500.0f;
        // XRFdc_SetNyquistZone uses odd/even parity: 1 means odd zones,
        // including the third Nyquist zone that contains 5.5 GHz here.
        cfg.nyquist_zone = 1;
        cfg.xm655_path = "HFB";
        cfg.xm655_nominal_band = "5-6 GHz";
    } else if (profile == "4900" || profile == "4.9" || profile == "4p9" ||
               profile == "4p9-hfb" || profile == "4p9-hfb-4to5") {
        cfg.rf_profile = "4p9-hfb-4to5";
        cfg.rf_center_mhz = 4900.0f;
        cfg.dac_nco_request_mhz = 4900.0f;
        cfg.adc_nco_request_mhz = -4900.0f;
        // 4.9 GHz is in physical RFDC Nyquist zone 3. The XRFdc API
        // accepts odd/even parity, so physical zone 3 uses API value 1.
        cfg.nyquist_zone = 1;
        cfg.xm655_path = "HFB-4TO5";
        cfg.xm655_nominal_band = "4-5 GHz";
    } else if (profile == "4950" || profile == "4.95" || profile == "4p95" ||
               profile == "4p95-hfb" || profile == "4p95-hfb-4to5") {
        cfg.rf_profile = "4p95-hfb-4to5";
        cfg.rf_center_mhz = 4950.0f;
        cfg.dac_nco_request_mhz = 4950.0f;
        cfg.adc_nco_request_mhz = -4950.0f;
        // 4.95 GHz is in RFDC Nyquist zone 3. XRFdc_SetNyquistZone
        // accepts odd/even parity, so zone 3 uses API value 1.
        cfg.nyquist_zone = 1;
        cfg.xm655_path = "HFB-4TO5";
        cfg.xm655_nominal_band = "4-5 GHz";
    } else if (profile == "5250" || profile == "5.25" ||
               profile == "5p25" || profile == "5p25-hfb" ||
               profile == "5p25-hfb-5to6") {
        cfg.rf_profile = "5p25-hfb-5to6";
        cfg.rf_center_mhz = 5250.0f;
        cfg.dac_nco_request_mhz = 5250.0f;
        cfg.adc_nco_request_mhz = -5250.0f;
        // 5.25 GHz is in RFDC Nyquist zone 3. XRFdc_SetNyquistZone
        // accepts odd/even parity, so zone 3 uses API value 1.
        cfg.nyquist_zone = 1;
        cfg.xm655_path = "HFB-5TO6";
        cfg.xm655_nominal_band = "5-6 GHz";
    } else {
        throw std::invalid_argument(
            "Unknown RF profile: " + value +
            ". Use 400-lfb, 1p8-mfb-diag, 2p4-mfb, "
            "4p9-hfb-4to5, 4p95-hfb-4to5, 5p25-hfb-5to6, or 5p5-hfb.");
    }
}

uint8_t parse_split(const std::string& value) {
    std::string v = value;
    std::transform(v.begin(), v.end(), v.begin(), [](unsigned char c) { return std::toupper(c); });
    std::replace(v.begin(), v.end(), '.', '_');
    if (v == "6" || v == "SPLIT6" || v == "SPLIT_6") return SPLIT_6;
    if (v == "7_3" || v == "SPLIT7_3" || v == "SPLIT_7_3") return SPLIT_7_3;
    if (v == "7_2" || v == "SPLIT7_2" || v == "SPLIT_7_2") return SPLIT_7_2;
    if (v == "7_2X" || v == "SPLIT7_2X" || v == "SPLIT_7_2X") return SPLIT_7_2x;
    if (v == "8" || v == "SPLIT8" || v == "SPLIT_8") return SPLIT_8;
    if (v == "FFT_ACCEL") return FFT_ACCEL;
    if (v == "LDPC_ACCEL") return LDPC_ACCEL;
    throw std::invalid_argument("Unknown split: " + value);
}

uint8_t parse_modulation(const std::string& value) {
    std::string v = value;
    std::transform(v.begin(), v.end(), v.begin(), [](unsigned char c) { return std::toupper(c); });
    if (v == "BPSK" || v == "1") return MOD_BPSK;
    if (v == "QPSK" || v == "2") return MOD_QPSK;
    if (v == "16QAM" || v == "4") return MOD_16QAM;
    if (v == "64QAM" || v == "6") return MOD_64QAM;
    if (v == "256QAM" || v == "8") return MOD_256QAM;
    throw std::invalid_argument("Unknown modulation: " + value);
}

int parse_code_rate_x1024(const std::string& value) {
    auto slash = value.find('/');
    if (slash == std::string::npos || value.find('/', slash + 1) != std::string::npos) {
        throw std::invalid_argument(
            "--code-rate requires an exact numerator/1024 value, for example 490/1024");
    }
    const std::string numerator_text = value.substr(0, slash);
    const std::string denominator_text = value.substr(slash + 1);
    if (numerator_text.empty() || denominator_text != "1024" ||
        !std::all_of(numerator_text.begin(), numerator_text.end(),
                     [](unsigned char c) { return std::isdigit(c); })) {
        throw std::invalid_argument(
            "--code-rate requires an integer numerator and denominator 1024");
    }
    const int numerator = std::stoi(numerator_text);
    if (numerator <= 0 || numerator > 1024) {
        throw std::invalid_argument(
            "--code-rate numerator must be between 1 and 1024");
    }
    return numerator;
}

int parse_legacy_rate_x1024(const std::string& value) {
    auto slash = value.find('/');
    double rate = 0.0;
    if (slash != std::string::npos) {
        const double numerator = std::stod(value.substr(0, slash));
        const double denominator = std::stod(value.substr(slash + 1));
        if (denominator == 0.0) {
            throw std::invalid_argument("Legacy --rate denominator cannot be zero");
        }
        rate = numerator / denominator;
    } else {
        rate = std::stod(value);
    }
    if (!std::isfinite(rate) || rate <= 0.0 || rate > 1.0) {
        throw std::invalid_argument("Legacy --rate must be in (0, 1]");
    }
    const int numerator = static_cast<int>(std::floor(rate * 1024.0));
    if (numerator <= 0) {
        throw std::invalid_argument(
            "Legacy --rate is too small after 10-bit quantization");
    }
    return numerator;
}

std::string timestamp_string() {
    auto now = std::chrono::system_clock::now();
    std::time_t t = std::chrono::system_clock::to_time_t(now);
    std::tm local_tm{};
    localtime_r(&t, &local_tm);
    std::ostringstream out;
    out << std::put_time(&local_tm, "%Y%m%d_%H%M%S");
    return out.str();
}

std::string generated_boot_session_id() {
    const auto now = std::chrono::system_clock::now();
    const auto epoch_ms = std::chrono::duration_cast<std::chrono::milliseconds>(
        now.time_since_epoch()).count();
    const auto monotonic_ns = std::chrono::duration_cast<std::chrono::nanoseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
    std::ostringstream out;
    out << "auto_boot_" << timestamp_string()
        << "_pid" << static_cast<long long>(::getpid())
        << "_ms" << (epoch_ms % 1000)
        << "_mono" << monotonic_ns;
    return out.str();
}

std::string canonical_attenuator_descriptor(double attenuation_db) {
    if (!std::isfinite(attenuation_db) || attenuation_db < 0.0) {
        return "operator_attested_fixed_attenuator_descriptor_unavailable";
    }
    std::ostringstream value;
    value << std::fixed << std::setprecision(6) << attenuation_db;
    std::string db = value.str();
    while (!db.empty() && db.back() == '0') db.pop_back();
    if (!db.empty() && db.back() == '.') db.pop_back();
    std::replace(db.begin(), db.end(), '.', 'p');
    return "fixed_" + db + "dB_50ohm_operator_attested";
}

int64_t monotonic_timestamp_ns() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}

bool safe_interface_name(const std::string& name) {
    return !name.empty() &&
        std::all_of(name.begin(), name.end(), [](unsigned char c) {
            return std::isalnum(c) || c == '_' || c == '-' || c == '.';
        });
}

std::string resolve_network_interface(const std::string& destination_ip) {
    in_addr destination_address{};
    if (inet_pton(AF_INET, destination_ip.c_str(), &destination_address) != 1) {
        return "";
    }

    std::ifstream route_table("/proc/net/route");
    if (!route_table.is_open()) {
        return "";
    }
    std::string line;
    std::getline(route_table, line);
    std::string best_interface;
    int best_prefix_bits = -1;
    while (std::getline(route_table, line)) {
        std::istringstream fields(line);
        std::string interface_name;
        std::string destination_hex;
        std::string gateway_hex;
        std::string flags_hex;
        std::string ref_count;
        std::string use_count;
        std::string metric;
        std::string mask_hex;
        if (!(fields >> interface_name >> destination_hex >> gateway_hex >>
              flags_hex >> ref_count >> use_count >> metric >> mask_hex)) {
            continue;
        }
        try {
            const uint32_t route_destination =
                static_cast<uint32_t>(std::stoul(destination_hex, nullptr, 16));
            const uint32_t route_mask =
                static_cast<uint32_t>(std::stoul(mask_hex, nullptr, 16));
            const uint32_t flags =
                static_cast<uint32_t>(std::stoul(flags_hex, nullptr, 16));
            if ((flags & 0x1U) == 0 ||
                (destination_address.s_addr & route_mask) !=
                    (route_destination & route_mask)) {
                continue;
            }
            uint32_t bits = route_mask;
            int prefix_bits = 0;
            while (bits != 0) {
                prefix_bits += static_cast<int>(bits & 1U);
                bits >>= 1U;
            }
            if (prefix_bits > best_prefix_bits &&
                safe_interface_name(interface_name)) {
                best_prefix_bits = prefix_bits;
                best_interface = interface_name;
            }
        } catch (const std::exception&) {
            continue;
        }
    }
    return best_interface;
}

NicSnapshot capture_nic_snapshot(const std::string& interface_name) {
    NicSnapshot snapshot;
    snapshot.interface_name = interface_name;
    snapshot.monotonic_timestamp_ns = monotonic_timestamp_ns();
    if (!safe_interface_name(interface_name)) {
        snapshot.error = "no valid interface resolved for the RFSoC IPv4 route";
        return snapshot;
    }

    static const std::array<const char*, 12> counter_names = {
        "rx_bytes", "rx_packets", "rx_errors", "rx_dropped",
        "rx_fifo_errors", "rx_missed_errors",
        "tx_bytes", "tx_packets", "tx_errors", "tx_dropped",
        "tx_fifo_errors", "collisions"
    };
    for (const char* counter_name : counter_names) {
        const fs::path counter_path =
            fs::path("/sys/class/net") / interface_name /
            "statistics" / counter_name;
        std::ifstream input(counter_path);
        uint64_t value = 0;
        if (!(input >> value)) {
            snapshot.error = "could not read " + counter_path.string();
            snapshot.counters.clear();
            return snapshot;
        }
        snapshot.counters[counter_name] = value;
    }
    snapshot.valid = true;
    return snapshot;
}

uint64_t read_unsigned_file(const fs::path& path, const std::string& label) {
    std::ifstream input(path);
    uint64_t value = 0;
    if (!(input >> value)) {
        throw std::runtime_error(
            "Could not read " + label + " from " + path.string());
    }
    return value;
}

uint64_t stale_udp_receive_queue_bytes(uint16_t port) {
    uint64_t total = 0;
    const std::array<fs::path, 2> tables = {
        fs::path("/proc/net/udp"), fs::path("/proc/net/udp6")};
    for (const auto& table : tables) {
        std::ifstream input(table);
        if (!input.is_open()) continue;
        std::string line;
        std::getline(input, line);
        while (std::getline(input, line)) {
            std::istringstream fields(line);
            std::string slot;
            std::string local_address;
            std::string remote_address;
            std::string state;
            std::string queues;
            if (!(fields >> slot >> local_address >> remote_address >> state >>
                  queues)) {
                continue;
            }
            const size_t local_colon = local_address.rfind(':');
            const size_t queue_colon = queues.find(':');
            if (local_colon == std::string::npos ||
                queue_colon == std::string::npos) {
                continue;
            }
            try {
                const uint16_t local_port = static_cast<uint16_t>(
                    std::stoul(local_address.substr(local_colon + 1), nullptr,
                               16));
                if (local_port != port) continue;
                total += std::stoull(
                    queues.substr(queue_colon + 1), nullptr, 16);
            } catch (const std::exception&) {
                continue;
            }
        }
    }
    return total;
}

void validate_stale_udp_prebind(RunRecord& record) {
    record.stale_udp_queue_preflight_performed = true;
    record.stale_udp_queue_preflight_passed = false;
    record.stale_udp_queue_preflight_error.clear();
    record.stale_udp_queue_preflight_monotonic_timestamp_ns =
        monotonic_timestamp_ns();
    record.stale_udp_queue_preflight_bytes =
        stale_udp_receive_queue_bytes(record.stale_udp_queue_preflight_port);
    record.stale_udp_prebind_check_passed =
        record.stale_udp_queue_preflight_bytes == 0U;
    if (!record.stale_udp_prebind_check_passed) {
        record.stale_udp_queue_preflight_error =
            "pre-bind /proc UDP queue contains " +
            std::to_string(record.stale_udp_queue_preflight_bytes) +
            " bytes on port " +
            std::to_string(record.stale_udp_queue_preflight_port);
        throw std::runtime_error(
            "Stale UDP queue preflight failed before hardware connection: " +
            record.stale_udp_queue_preflight_error);
    }
}

void validate_sequence_network_preflight(RunRecord& record) {
    constexpr uint64_t kRequiredSocketBuffer = 134217728ULL;
    constexpr int kRequiredMtu = 9000;
    record.network_preflight_performed = true;
    auto fail = [&](const std::string& message) {
        record.network_preflight_passed = false;
        record.network_preflight_error = message;
        throw std::runtime_error("P0 network preflight failed: " + message);
    };
    if (!safe_interface_name(record.network_interface)) {
        fail("RFSoC route interface is unresolved");
    }
    try {
        record.network_mtu = static_cast<int>(read_unsigned_file(
            fs::path("/sys/class/net") / record.network_interface / "mtu",
            "RFSoC network MTU"));
        record.rmem_default = read_unsigned_file(
            "/proc/sys/net/core/rmem_default", "net.core.rmem_default");
        record.rmem_max = read_unsigned_file(
            "/proc/sys/net/core/rmem_max", "net.core.rmem_max");
        record.wmem_default = read_unsigned_file(
            "/proc/sys/net/core/wmem_default", "net.core.wmem_default");
        record.wmem_max = read_unsigned_file(
            "/proc/sys/net/core/wmem_max", "net.core.wmem_max");
        const int probe = ::socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
        if (probe < 0) {
            fail("could not create unbound UDP probe socket: " +
                 std::string(std::strerror(errno)));
        }
        socklen_t option_length = sizeof(record.probe_socket_rcvbuf);
        if (::getsockopt(
                probe, SOL_SOCKET, SO_RCVBUF, &record.probe_socket_rcvbuf,
                &option_length) != 0) {
            const std::string error = std::strerror(errno);
            ::close(probe);
            fail("could not read SO_RCVBUF on unbound probe socket: " +
                 error);
        }
        ::close(probe);
        record.stale_udp_rx_queue_bytes =
            stale_udp_receive_queue_bytes(UDP_DATA_PORT);
    } catch (const std::exception& ex) {
        if (!record.network_preflight_error.empty()) throw;
        fail(ex.what());
    }
    if (record.network_mtu < kRequiredMtu) {
        fail("MTU is " + std::to_string(record.network_mtu) +
             ", expected at least 9000");
    }
    if (record.rmem_default < kRequiredSocketBuffer ||
        record.rmem_max < kRequiredSocketBuffer ||
        record.wmem_default < kRequiredSocketBuffer ||
        record.wmem_max < kRequiredSocketBuffer) {
        fail("kernel socket buffers are below 134217728 bytes");
    }
    // Linux normally reports twice the configured receive buffer through
    // getsockopt().  Requiring at least the configured floor remains valid on
    // both doubled and non-doubled implementations.
    if (record.probe_socket_rcvbuf <
        static_cast<int>(kRequiredSocketBuffer)) {
        fail("unbound UDP probe socket SO_RCVBUF is below 134217728 bytes");
    }
    if (record.stale_udp_rx_queue_bytes != 0U) {
        fail("existing UDP socket(s) on the HELIX data port have " +
             std::to_string(record.stale_udp_rx_queue_bytes) +
             " queued bytes; no socket was bound or drained");
    }
    record.network_preflight_passed = true;
    record.network_preflight_error.clear();
}

void print_usage(const char* argv0) {
    std::cout
        << "Usage: " << argv0 << " [options]\n"
        << "\n"
        << "Modes:\n"
        << "  --mode loopback      Configure TX/RX, transmit known waveform, save RX packets.\n"
        << "  --mode sensing-ce    Capture channel-estimation metadata for sensing work.\n"
        << "\n"
        << "Common options:\n"
        << "  --dry-run                  Create result directory and manifest without hardware.\n"
        << "  --preflight-only           Configure/read back hardware without loading or transmitting a waveform.\n"
        << "  --name NAME                Experiment name used in results folder.\n"
        << "  --ip ADDR                  RFSoC IP address. Default: 192.168.5.128\n"
        << "  --network-interface IFACE  NIC used for per-packet counters; otherwise route-derived.\n"
        << "  --rx-split SPLIT           6, 7.3, 7.2, 7.2x, or 8.\n"
        << "  --tx-split SPLIT           7.3, 7.2, 7.2x, or 8 for normal TX.\n"
        << "  --mod MOD                  QPSK, 16QAM, 64QAM, or 256QAM.\n"
        << "  --n-re N                   HELIX grid units; active subcarriers are N*12.\n"
        << "  --code-rate N/1024         Exact LDPC code rate, e.g. 490/1024.\n"
        << "  --rate R                   Deprecated legacy code-rate alias.\n"
        << "  --packets N                Number of packets to capture.\n"
        << "  --warmup-packets N         Extra TX waveforms before RX enable. Default: 0\n"
        << "  --rx-visible-startup-packets N  TX, receive, and discard N complete packets before measured packet 0.\n"
        << "  --rearm-before-startup-acquisition  Pulse RX once before the first RX-visible startup packet.\n"
        << "  --rearm-rx-per-packet      Pulse the PL RX reset/enable between requested packets.\n"
        << "  --rearm-before-first-packet  Also pulse RX before measured packet 0; requires --rearm-rx-per-packet.\n"
        << "  --reinit-platform-per-packet  Diagnostic: hard-reset both PL TX/RX between packets.\n"
        << "  --reconfigure-radio-per-packet  Diagnostic: repeat full radio setup after platform re-init.\n"
        << "  --reconfigure-digital-per-packet  Diagnostic: repeat PL/stream setup without RFDC writes.\n"
        << "  --direct-loopback-order  Reproduce directrf_OTA_loopback_test ordering: digital config, SSB load, RFDC settle, priming TX, RX enable, then immediate measured TX.\n"
        << "  --source-faithful-2p4-order  Reproduce examples/loopback_test.cpp order: one digital RX reset, SSB load, one 2.4 GHz frequency command, 10 ms guard, priming TX, RX enable, then immediate measured TX.\n"
        << "  --rx-rearm-us N            Delay on each side of RX re-enable. Default: 100\n"
        << "  --ssb-post-load-settle-ms N  Guaranteed wait after SSB load completes and before any TX. Default: 0\n"
        << "  --initial-rx-settle-us N   Delay after initial RX enable and before measured TX. Default: 0\n"
        << "  --arm-rx-before-tx         Diagnostic: issue triggerRX before each measured TX, then collect without retriggering.\n"
        << "  --rx-prearm-settle-us N    Delay after pre-arming RX and before measured TX. Default: 0\n"
        << "  --rf-profile PROFILE       400-lfb, 1p8-mfb-diag, 2p4-mfb, 4p9-hfb-4to5, 4p95-hfb-4to5, 5p25-hfb-5to6, or 5p5-hfb.\n"
        << "  --rf-path-confirmed        Confirm matching XM655 baluns and the declared RF path.\n"
        << "  --hfb-5to6-path-confirmed Confirm the physical XM655 HFB 5-6 GHz DAC/ADC ports; required for 5.25 GHz hardware access.\n"
        << "  --rf-environment MODE      conducted, controlled-indoor-ota, or shielded-ota.\n"
        << "  --attenuation-db DB        Conducted-path attenuation. At least 20 dB is required.\n"
        << "  --experiment-protocol ID  Enable a fail-closed controlled-test contract.\n"
        << "  --ab-cell LABEL            Controlled-test cell label recorded in the manifest.\n"
        << "  --run-note TEXT            Operator/context note recorded verbatim in the manifest.\n"
        << "  --fresh-boot-confirmed     Attest that this cell starts from a real board power cycle.\n"
        << "  --boot-session-id ID       Optional override; omitted values get a host-generated run identity.\n"
        << "  --replicate-id ID          Pre-declared independent boot replicate identifier.\n"
        << "  --sequence-position N      Pre-declared order within the controlled experiment.\n"
        << "  --attenuator-id ID         Optional override; omitted values use the fixed dB/50-ohm descriptor.\n"
        << "  --boot-image-sha256 HEX    Operator-attested SD-card BOOT image fingerprint.\n"
        << "  --runner-sha256 HEX        Wrapper-computed host executable fingerprint.\n"
        << "  --ssb-sha256 HEX           Wrapper-computed SSB waveform fingerprint.\n"
        << "  --tx-sha256 HEX            Wrapper-computed TX waveform fingerprint.\n"
        << "  --mat-reference-sha256 HEX Wrapper-computed MATLAB reference fingerprint.\n"
        << "  --waveform-catalog-sha256 HEX Machine-readable catalog fingerprint.\n"
        << "  --waveform-profile PATH    Exact validated profile required for BW_MODE_LOW.\n"
        << "  --waveform-profile-sha256 HEX  Optional/for-live-TX required profile fingerprint.\n"
        << "  --tx-sequence-manifest PATH  P0 1+5 TX sequence manifest; requires its SHA-256.\n"
        << "  --tx-sequence-manifest-sha256 HEX  Required fingerprint paired with the P0 sequence manifest.\n"
        << "  --post-decoder-sha256 HEX Manifest-pinned post-run decoder fingerprint.\n"
        << "  --decoder-self-test-sha256 HEX Host-only decoder self-test report fingerprint.\n"
        << "  --b1-threshold-policy-sha256 HEX Acquisition-time B1 threshold-policy fingerprint.\n"
        << "  --expected-rx-bytes N      Wrapper-pinned packet-size contract; zero means unspecified.\n"
        << "  --require-all-packets      Return exit code 2 unless every requested packet is captured.\n"
        << "  --require-ldpc-handshake-observability  Require the versioned, read-only RX6 LDPC evidence page before any TX.\n"
        << "  --allow-unverified-rfdc    Skip fail-closed raw RFDC register verification.\n"
        << "  --rfdc-program-passes N    Repeat the idempotent Nyquist/NCO sequence. Default: 1\n"
        << "  --rfdc-settle-ms N         Delay after Nyquist and NCO programming. Default: 10\n"
        << "  --result-root PATH         Output root. Default: results\n"
        << "  --tx-data-root PATH        TX waveform root. Default: matlab/TX_data\n"
        << "  --udp-mss BYTES            UDP RX MSS. Default: 8192\n"
        << "  --udp-ifg CYCLES           UDP RX IFG. Default: udp-mss/10\n"
        << "  --radio-tx-mss BYTES       Radio TX MSS. Default: 2^35-1 (unfragmented slot)\n"
        << "  --ce / --energy / --cfo    Enable side-information capture.\n"
        << "  --pre-ce-grid              Capture the same-packet OFDM/DM-RS grid immediately before CE.\n"
        << "  --realtime                 Request FIFO scheduler/CPU affinity.\n";
}

RunnerConfig parse_args(int argc, char** argv) {
    RunnerConfig cfg;
    cfg.runner_executable = argv[0];
    cfg.working_directory = fs::current_path().string();
    cfg.original_argv.reserve(static_cast<size_t>(argc));
    for (int index = 0; index < argc; ++index) {
        cfg.original_argv.emplace_back(argv[index]);
    }
    cfg.shell_escaped_command = shell_escape_command(cfg.original_argv);
    bool canonical_code_rate_seen = false;
    bool legacy_rate_seen = false;
    bool boot_session_id_supplied = false;
    bool attenuator_id_supplied = false;
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        auto need_value = [&](const std::string& name) -> std::string {
            if (i + 1 >= argc) {
                throw std::invalid_argument("Missing value for " + name);
            }
            return argv[++i];
        };

        if (arg == "--help" || arg == "-h") {
            print_usage(argv[0]);
            std::exit(0);
        } else if (arg == "--mode") {
            cfg.mode = need_value(arg);
            cfg.experiment_name = cfg.mode;
        } else if (arg == "--name") {
            cfg.experiment_name = need_value(arg);
        } else if (arg == "--ip") {
            cfg.ip = need_value(arg);
        } else if (arg == "--network-interface") {
            cfg.network_interface = need_value(arg);
        } else if (arg == "--rx-split") {
            cfg.rx_split = parse_split(need_value(arg));
        } else if (arg == "--tx-split") {
            cfg.tx_split = parse_split(need_value(arg));
        } else if (arg == "--mod") {
            cfg.mod_order = parse_modulation(need_value(arg));
        } else if (arg == "--n-re") {
            cfg.n_re = std::stoi(need_value(arg));
        } else if (arg == "--code-rate") {
            if (legacy_rate_seen) {
                throw std::invalid_argument(
                    "--code-rate and deprecated --rate are mutually exclusive");
            }
            cfg.code_rate_x1024 = parse_code_rate_x1024(need_value(arg));
            canonical_code_rate_seen = true;
        } else if (arg == "--rate") {
            if (canonical_code_rate_seen) {
                throw std::invalid_argument(
                    "--code-rate and deprecated --rate are mutually exclusive");
            }
            cfg.code_rate_x1024 = parse_legacy_rate_x1024(need_value(arg));
            cfg.legacy_rate_option_used = true;
            legacy_rate_seen = true;
        } else if (arg == "--packets") {
            cfg.packets = std::stoi(need_value(arg));
        } else if (arg == "--warmup-packets") {
            cfg.warmup_packets = std::stoi(need_value(arg));
        } else if (arg == "--rx-visible-startup-packets") {
            cfg.rx_visible_startup_packets = std::stoi(need_value(arg));
        } else if (arg == "--rearm-before-startup-acquisition") {
            cfg.rearm_before_startup_acquisition = true;
        } else if (arg == "--rearm-rx-per-packet") {
            cfg.rearm_rx_per_packet = true;
        } else if (arg == "--rearm-before-first-packet") {
            cfg.rearm_before_first_packet = true;
        } else if (arg == "--reinit-platform-per-packet") {
            cfg.reinit_platform_per_packet = true;
        } else if (arg == "--reconfigure-radio-per-packet") {
            cfg.reconfigure_radio_per_packet = true;
        } else if (arg == "--reconfigure-digital-per-packet") {
            cfg.reconfigure_digital_per_packet = true;
        } else if (arg == "--direct-loopback-order") {
            cfg.direct_loopback_order = true;
        } else if (arg == "--source-faithful-2p4-order") {
            cfg.source_faithful_2p4_order = true;
        } else if (arg == "--rx-rearm-us") {
            cfg.rx_rearm_us = std::stoi(need_value(arg));
        } else if (arg == "--ssb-post-load-settle-ms") {
            cfg.ssb_post_load_settle_ms = std::stoi(need_value(arg));
        } else if (arg == "--initial-rx-settle-us") {
            cfg.initial_rx_settle_us = std::stoi(need_value(arg));
        } else if (arg == "--arm-rx-before-tx") {
            cfg.arm_rx_before_tx = true;
        } else if (arg == "--rx-prearm-settle-us") {
            cfg.rx_prearm_settle_us = std::stoi(need_value(arg));
        } else if (arg == "--rf-profile") {
            apply_rf_profile(cfg, need_value(arg));
        } else if (arg == "--rf-path-confirmed") {
            cfg.rf_path_confirmed = true;
        } else if (arg == "--hfb-5to6-path-confirmed") {
            cfg.hfb_5to6_path_confirmed = true;
        } else if (arg == "--rf-environment") {
            cfg.rf_environment = normalize_token(need_value(arg));
        } else if (arg == "--attenuation-db") {
            cfg.attenuation_db = std::stod(need_value(arg));
        } else if (arg == "--experiment-protocol") {
            cfg.experiment_protocol = normalize_token(need_value(arg));
        } else if (arg == "--ab-cell") {
            cfg.ab_cell = need_value(arg);
        } else if (arg == "--run-note") {
            cfg.run_note = need_value(arg);
        } else if (arg == "--fresh-boot-confirmed") {
            cfg.fresh_boot_confirmed = true;
        } else if (arg == "--boot-session-id") {
            cfg.boot_session_id = need_value(arg);
            boot_session_id_supplied = true;
        } else if (arg == "--replicate-id") {
            cfg.replicate_id = need_value(arg);
        } else if (arg == "--sequence-position") {
            cfg.sequence_position = std::stoi(need_value(arg));
        } else if (arg == "--attenuator-id") {
            cfg.attenuator_id = need_value(arg);
            attenuator_id_supplied = true;
        } else if (arg == "--boot-image-sha256") {
            cfg.boot_image_sha256 = need_value(arg);
        } else if (arg == "--runner-sha256") {
            cfg.runner_sha256 = need_value(arg);
        } else if (arg == "--ssb-sha256") {
            cfg.ssb_sha256 = need_value(arg);
        } else if (arg == "--tx-sha256") {
            cfg.tx_sha256 = need_value(arg);
        } else if (arg == "--mat-reference-sha256") {
            cfg.mat_reference_sha256 = need_value(arg);
        } else if (arg == "--waveform-catalog-sha256") {
            cfg.waveform_catalog_sha256 = need_value(arg);
        } else if (arg == "--waveform-profile") {
            cfg.waveform_profile_path = need_value(arg);
        } else if (arg == "--waveform-profile-sha256") {
            cfg.waveform_profile_sha256 = need_value(arg);
        } else if (arg == "--tx-sequence-manifest") {
            cfg.tx_sequence_manifest_path = need_value(arg);
        } else if (arg == "--tx-sequence-manifest-sha256") {
            cfg.tx_sequence_manifest_sha256 = need_value(arg);
        } else if (arg == "--post-decoder-sha256") {
            cfg.post_decoder_sha256 = need_value(arg);
        } else if (arg == "--decoder-self-test-sha256") {
            cfg.decoder_self_test_sha256 = need_value(arg);
        } else if (arg == "--b1-threshold-policy-sha256") {
            cfg.b1_threshold_policy_sha256 = need_value(arg);
        } else if (arg == "--expected-rx-bytes") {
            cfg.expected_rx_bytes_per_packet = static_cast<uint32_t>(
                std::stoul(need_value(arg)));
        } else if (arg == "--require-all-packets") {
            cfg.require_all_packets = true;
        } else if (arg == "--require-ldpc-handshake-observability") {
            cfg.require_ldpc_handshake_observability = true;
        } else if (arg == "--allow-unverified-rfdc") {
            cfg.verify_rfdc_readback = false;
        } else if (arg == "--rfdc-program-passes") {
            cfg.rfdc_program_passes = std::stoi(need_value(arg));
        } else if (arg == "--rfdc-settle-ms") {
            cfg.rfdc_settle_ms = std::stoi(need_value(arg));
        } else if (arg == "--result-root") {
            cfg.result_root = need_value(arg);
        } else if (arg == "--tx-data-root") {
            cfg.tx_data_root = need_value(arg);
            cfg.tx_data_root_option_used = true;
        } else if (arg == "--udp-mss") {
            cfg.udp_rx_mss = static_cast<uint32_t>(std::stoul(need_value(arg)));
            cfg.udp_rx_ifg = cfg.udp_rx_mss / 10;
        } else if (arg == "--udp-ifg") {
            cfg.udp_rx_ifg = static_cast<uint32_t>(std::stoul(need_value(arg)));
        } else if (arg == "--radio-tx-mss") {
            cfg.radio_tx_mss = static_cast<uint64_t>(std::stoull(need_value(arg)));
        } else if (arg == "--radio-tx-ifg") {
            cfg.radio_tx_ifg = static_cast<uint32_t>(std::stoul(need_value(arg)));
        } else if (arg == "--tx-ifs") {
            cfg.tx_ifs = std::stof(need_value(arg));
        } else if (arg == "--bandwidth") {
            std::string bw = need_value(arg);
            std::transform(bw.begin(), bw.end(), bw.begin(), [](unsigned char c) { return std::tolower(c); });
            if (bw == "low" || bw == "bw_mode_low") {
                cfg.bandwidth_mode = BW_MODE_LOW;
            } else if (bw == "high" || bw == "bw_mode_high") {
                cfg.bandwidth_mode = BW_MODE_HIGH;
            } else {
                throw std::invalid_argument("Unknown bandwidth mode: " + bw + ". Use high or low.");
            }
        } else if (arg == "--inter-packet-us") {
            cfg.inter_packet_us = std::stoi(need_value(arg));
        } else if (arg == "--ce") {
            cfg.ce_enable = true;
        } else if (arg == "--energy") {
            cfg.energy_enable = true;
        } else if (arg == "--cfo") {
            cfg.cfo_enable = true;
        } else if (arg == "--pre-ce-grid") {
            cfg.pre_ce_enable = true;
        } else if (arg == "--realtime") {
            cfg.realtime = true;
        } else if (arg == "--dry-run") {
            cfg.dry_run = true;
        } else if (arg == "--preflight-only") {
            cfg.preflight_only = true;
        } else {
            throw std::invalid_argument("Unknown argument: " + arg);
        }
    }

    if (cfg.mode == "sensing-ce") {
        cfg.ce_enable = true;
        if (cfg.experiment_name == "sensing-ce") {
            cfg.experiment_name = "sensing_ce";
        }
    } else if (cfg.mode != "loopback") {
        throw std::invalid_argument("Unsupported mode: " + cfg.mode);
    }

    if (cfg.packets <= 0) {
        throw std::invalid_argument("--packets must be positive");
    }
    if (cfg.n_re <= 0) {
        throw std::invalid_argument("--n-re must be positive");
    }
    if (cfg.n_re * SUBCARRIERS_PER_RE > 2048) {
        throw std::invalid_argument("--n-re is too large for the 2048-subcarrier HELIX grid");
    }
    if (!std::isfinite(cfg.tx_ifs)) {
        throw std::invalid_argument("--tx-ifs must be a finite value");
    }
    if (cfg.code_rate_x1024 <= 0 || cfg.code_rate_x1024 > 1024) {
        throw std::invalid_argument("code_rate_x1024 must be between 1 and 1024");
    }
    if (cfg.legacy_rate_option_used) {
        std::cerr
            << "WARNING: --rate is deprecated; use exact --code-rate N/1024. "
            << "Resolved legacy input to " << cfg.code_rate_x1024 << "/1024.\n";
    }
    if (cfg.mod_order == MOD_BPSK) {
        throw std::invalid_argument(
            "BPSK is not supported by the bundled runner waveforms/RX byte sizing; "
            "use QPSK, 16QAM, 64QAM, or 256QAM");
    }
    if (cfg.pre_ce_enable) {
        if (cfg.mode != "loopback" || cfg.rx_split != SPLIT_6 ||
            cfg.bandwidth_mode != BW_MODE_HIGH) {
            throw std::invalid_argument(
                "--pre-ce-grid requires loopback, RX split 6, and BW_HIGH");
        }
        if (!cfg.ce_enable || !cfg.energy_enable || !cfg.cfo_enable) {
            throw std::invalid_argument(
                "--pre-ce-grid requires --ce --energy --cfo so the existing RX6 evidence chain is retained");
        }
    }
    if (cfg.inter_packet_us < 0) {
        throw std::invalid_argument("--inter-packet-us cannot be negative");
    }
    if (cfg.warmup_packets < 0) {
        throw std::invalid_argument("--warmup-packets cannot be negative");
    }
    if (cfg.rx_visible_startup_packets < 0 ||
        cfg.rx_visible_startup_packets > 16) {
        throw std::invalid_argument(
            "--rx-visible-startup-packets must be between 0 and 16");
    }
    if (cfg.rx_rearm_us < 0 || cfg.rx_rearm_us > 1000000) {
        throw std::invalid_argument("--rx-rearm-us must be between 0 and 1000000");
    }
    if (cfg.ssb_post_load_settle_ms < 0 || cfg.ssb_post_load_settle_ms > 60000) {
        throw std::invalid_argument(
            "--ssb-post-load-settle-ms must be between 0 and 60000");
    }
    if (cfg.initial_rx_settle_us < 0 || cfg.initial_rx_settle_us > 1000000) {
        throw std::invalid_argument(
            "--initial-rx-settle-us must be between 0 and 1000000");
    }
    if (cfg.rx_prearm_settle_us < 0 || cfg.rx_prearm_settle_us > 1000000) {
        throw std::invalid_argument(
            "--rx-prearm-settle-us must be between 0 and 1000000");
    }
    if (cfg.rx_prearm_settle_us > 0 && !cfg.arm_rx_before_tx) {
        throw std::invalid_argument(
            "--rx-prearm-settle-us requires --arm-rx-before-tx");
    }
    if (cfg.udp_rx_mss == 0 || cfg.radio_tx_mss == 0) {
        throw std::invalid_argument("Streaming MSS values must be positive");
    }
    if (cfg.rfdc_program_passes < 1 || cfg.rfdc_program_passes > 5) {
        throw std::invalid_argument("--rfdc-program-passes must be between 1 and 5");
    }
    if (cfg.rfdc_settle_ms < 0 || cfg.rfdc_settle_ms > 5000) {
        throw std::invalid_argument("--rfdc-settle-ms must be between 0 and 5000");
    }
    if (cfg.rf_environment != "unspecified" && cfg.rf_environment != "conducted" &&
        cfg.rf_environment != "controlled-indoor-ota" &&
        cfg.rf_environment != "shielded-ota") {
        throw std::invalid_argument(
            "--rf-environment must be conducted, controlled-indoor-ota, or shielded-ota");
    }
    if (!std::isfinite(cfg.attenuation_db) ||
        (cfg.attenuation_db < 0.0 && cfg.attenuation_db != -1.0)) {
        throw std::invalid_argument("--attenuation-db must be a non-negative finite value");
    }
    if (cfg.ab_cell.find_first_not_of(" \t\r\n") == std::string::npos &&
        !cfg.ab_cell.empty()) {
        throw std::invalid_argument("--ab-cell cannot contain only whitespace");
    }
    if (cfg.run_note.find_first_not_of(" \t\r\n") == std::string::npos &&
        !cfg.run_note.empty()) {
        throw std::invalid_argument("--run-note cannot contain only whitespace");
    }
    if (cfg.boot_session_id.empty()) {
        cfg.boot_session_id = generated_boot_session_id();
        cfg.boot_session_id_source = cfg.fresh_boot_confirmed
            ? "host-generated-after-operator-fresh-boot-attestation"
            : "host-generated-run-identity; fresh boot not asserted";
    } else if (boot_session_id_supplied) {
        cfg.boot_session_id_source = "operator-supplied-override";
    }
    if (cfg.attenuator_id.empty() && cfg.attenuation_db >= 0.0) {
        cfg.attenuator_id = canonical_attenuator_descriptor(cfg.attenuation_db);
        cfg.attenuator_id_source =
            "canonical fixed dB/50-ohm descriptor; no serial supplied";
    } else if (attenuator_id_supplied) {
        cfg.attenuator_id_source = "operator-supplied-override";
    } else if (cfg.attenuator_id.empty()) {
        cfg.attenuator_id_source =
            "not-supplied; attenuation was not asserted for this run";
    }
    if (cfg.boot_session_id.find_first_not_of(" \t\r\n") == std::string::npos &&
        !cfg.boot_session_id.empty()) {
        throw std::invalid_argument("--boot-session-id cannot contain only whitespace");
    }
    auto reject_whitespace_only = [](const std::string& value, const std::string& option) {
        if (!value.empty() && value.find_first_not_of(" \t\r\n") == std::string::npos) {
            throw std::invalid_argument(option + " cannot contain only whitespace");
        }
    };
    reject_whitespace_only(cfg.replicate_id, "--replicate-id");
    reject_whitespace_only(cfg.attenuator_id, "--attenuator-id");
    reject_whitespace_only(cfg.boot_image_sha256, "--boot-image-sha256");
    reject_whitespace_only(cfg.runner_sha256, "--runner-sha256");
    reject_whitespace_only(cfg.ssb_sha256, "--ssb-sha256");
    reject_whitespace_only(cfg.tx_sha256, "--tx-sha256");
    reject_whitespace_only(cfg.mat_reference_sha256, "--mat-reference-sha256");
    reject_whitespace_only(cfg.waveform_catalog_sha256, "--waveform-catalog-sha256");
    reject_whitespace_only(cfg.waveform_profile_path, "--waveform-profile");
    reject_whitespace_only(
        cfg.waveform_profile_sha256, "--waveform-profile-sha256");
    reject_whitespace_only(
        cfg.tx_sequence_manifest_path, "--tx-sequence-manifest");
    reject_whitespace_only(
        cfg.tx_sequence_manifest_sha256,
        "--tx-sequence-manifest-sha256");
    reject_whitespace_only(cfg.post_decoder_sha256, "--post-decoder-sha256");
    reject_whitespace_only(cfg.decoder_self_test_sha256, "--decoder-self-test-sha256");
    reject_whitespace_only(
        cfg.b1_threshold_policy_sha256,
        "--b1-threshold-policy-sha256");
    if (cfg.sequence_position < 0) {
        throw std::invalid_argument("--sequence-position cannot be negative");
    }
    auto normalize_sha256 = [](std::string& value, const std::string& option) {
        if (value.empty()) return;
        const bool valid = value.size() == 64U &&
            std::all_of(value.begin(), value.end(),
                        [](unsigned char c) { return std::isxdigit(c); });
        if (!valid) {
            throw std::invalid_argument(
                option + " must contain exactly 64 hexadecimal characters");
        }
        std::transform(value.begin(), value.end(), value.begin(),
                       [](unsigned char c) { return std::tolower(c); });
    };
    normalize_sha256(cfg.boot_image_sha256, "--boot-image-sha256");
    normalize_sha256(cfg.runner_sha256, "--runner-sha256");
    normalize_sha256(cfg.ssb_sha256, "--ssb-sha256");
    normalize_sha256(cfg.tx_sha256, "--tx-sha256");
    normalize_sha256(cfg.mat_reference_sha256, "--mat-reference-sha256");
    normalize_sha256(cfg.waveform_catalog_sha256, "--waveform-catalog-sha256");
    normalize_sha256(
        cfg.waveform_profile_sha256, "--waveform-profile-sha256");
    normalize_sha256(
        cfg.tx_sequence_manifest_sha256,
        "--tx-sequence-manifest-sha256");
    normalize_sha256(cfg.post_decoder_sha256, "--post-decoder-sha256");
    normalize_sha256(cfg.decoder_self_test_sha256, "--decoder-self-test-sha256");
    normalize_sha256(
        cfg.b1_threshold_policy_sha256,
        "--b1-threshold-policy-sha256");

    const bool normal_rx = cfg.rx_split == SPLIT_6 || cfg.rx_split == SPLIT_7_3 ||
                           cfg.rx_split == SPLIT_7_2 || cfg.rx_split == SPLIT_7_2x ||
                           cfg.rx_split == SPLIT_8;
    const bool normal_tx = cfg.tx_split == SPLIT_7_3 || cfg.tx_split == SPLIT_7_2 ||
                           cfg.tx_split == SPLIT_7_2x || cfg.tx_split == SPLIT_8;
    if (!normal_rx) {
        throw std::invalid_argument(
            "Normal Direct-RF RX supports only split 6, 7.3, 7.2, 7.2x, or 8");
    }
    if (!normal_tx) {
        throw std::invalid_argument(
            "Normal Direct-RF TX supports only split 7.3, 7.2, 7.2x, or 8; "
            "TX split 6/accelerator modes require a different data path");
    }
    const bool sequence_path_present =
        !cfg.tx_sequence_manifest_path.empty();
    const bool sequence_sha_present =
        !cfg.tx_sequence_manifest_sha256.empty();
    if (sequence_path_present != sequence_sha_present) {
        throw std::invalid_argument(
            "--tx-sequence-manifest and "
            "--tx-sequence-manifest-sha256 must be provided together");
    }
    if (sequence_path_present) {
        if (cfg.tx_data_root_option_used || !cfg.tx_sha256.empty() ||
            !cfg.ssb_sha256.empty() || !cfg.mat_reference_sha256.empty() ||
            !cfg.waveform_profile_path.empty() ||
            !cfg.waveform_profile_sha256.empty()) {
            throw std::invalid_argument(
                "P0 sequence mode is mutually exclusive with legacy "
                "single-waveform inputs and waveform-profile options");
        }
        auto sequence_mismatch = [&](bool mismatch,
                                     const std::string& requirement) {
            if (mismatch) {
                throw std::invalid_argument(
                    "P0 sequence mode requires " + requirement);
            }
        };
        sequence_mismatch(cfg.mode != "loopback", "--mode loopback");
        sequence_mismatch(cfg.rf_profile != "2p4-mfb",
                          "--rf-profile 2p4-mfb");
        sequence_mismatch(cfg.rx_split != SPLIT_6, "--rx-split 6");
        sequence_mismatch(cfg.tx_split != SPLIT_7_2x,
                          "--tx-split 7.2x");
        sequence_mismatch(cfg.mod_order != MOD_QPSK, "--mod QPSK");
        sequence_mismatch(cfg.n_re != 145, "--n-re 145");
        sequence_mismatch(cfg.code_rate_x1024 != 490,
                          "--code-rate 490/1024");
        sequence_mismatch(cfg.bandwidth_mode != BW_MODE_HIGH,
                          "--bandwidth high");
        sequence_mismatch(cfg.packets != 5, "--packets 5");
        sequence_mismatch(cfg.expected_rx_bytes_per_packet != 2904U,
                          "--expected-rx-bytes 2904");
        sequence_mismatch(cfg.warmup_packets != 0,
                          "--warmup-packets 0");
        sequence_mismatch(cfg.rx_visible_startup_packets != 0,
                          "--rx-visible-startup-packets 0");
        sequence_mismatch(cfg.rearm_before_startup_acquisition ||
                              cfg.rearm_rx_per_packet ||
                              cfg.rearm_before_first_packet ||
                              cfg.reinit_platform_per_packet ||
                              cfg.reconfigure_radio_per_packet ||
                              cfg.reconfigure_digital_per_packet ||
                              cfg.direct_loopback_order ||
                              cfg.arm_rx_before_tx,
                          "continuous RX without legacy timing diagnostics");
        sequence_mismatch(cfg.ce_enable || cfg.energy_enable || cfg.cfo_enable ||
                              cfg.pre_ce_enable,
                          "metadata flags disabled for RX6 P0");
        sequence_mismatch(cfg.dry_run && cfg.preflight_only,
                          "only one of --dry-run or --preflight-only");
        const bool sequence_live = !cfg.dry_run && !cfg.preflight_only;
        if (sequence_live) {
            sequence_mismatch(!cfg.rf_path_confirmed,
                              "--rf-path-confirmed for live TX");
            sequence_mismatch(cfg.rf_environment != "conducted",
                              "--rf-environment conducted for live TX");
            sequence_mismatch(cfg.attenuation_db < 20.0,
                              "--attenuation-db of at least 20 for live TX");
            sequence_mismatch(cfg.boot_session_id.empty(),
                              "non-empty --boot-session-id for live TX");
            sequence_mismatch(cfg.attenuator_id.empty(),
                              "non-empty --attenuator-id for live TX");
            sequence_mismatch(cfg.run_note.empty(),
                              "non-empty --run-note for live TX");
        }
    }
    if (cfg.preflight_only && cfg.mode != "loopback") {
        throw std::invalid_argument(
            "--preflight-only is currently supported only with --mode loopback");
    }
    if (cfg.rearm_rx_per_packet && cfg.mode != "loopback") {
        throw std::invalid_argument(
            "--rearm-rx-per-packet is currently supported only with --mode loopback");
    }
    if (cfg.rx_visible_startup_packets > 0 && cfg.mode != "loopback") {
        throw std::invalid_argument(
            "--rx-visible-startup-packets is currently supported only with --mode loopback");
    }
    if (cfg.arm_rx_before_tx && cfg.mode != "loopback") {
        throw std::invalid_argument(
            "--arm-rx-before-tx is currently supported only with --mode loopback");
    }
    if (cfg.arm_rx_before_tx && cfg.rx_visible_startup_packets != 0) {
        throw std::invalid_argument(
            "--arm-rx-before-tx requires --rx-visible-startup-packets 0; "
            "it is a one-packet measured-capture diagnostic");
    }
    if (cfg.rearm_before_startup_acquisition &&
        cfg.rx_visible_startup_packets == 0) {
        throw std::invalid_argument(
            "--rearm-before-startup-acquisition requires "
            "--rx-visible-startup-packets N with N greater than zero");
    }
    if (cfg.rearm_before_first_packet && !cfg.rearm_rx_per_packet) {
        throw std::invalid_argument(
            "--rearm-before-first-packet requires --rearm-rx-per-packet");
    }
    if (cfg.reinit_platform_per_packet && cfg.mode != "loopback") {
        throw std::invalid_argument(
            "--reinit-platform-per-packet is currently supported only with --mode loopback");
    }
    if (cfg.reinit_platform_per_packet && cfg.rearm_rx_per_packet) {
        throw std::invalid_argument(
            "--reinit-platform-per-packet and --rearm-rx-per-packet are mutually exclusive");
    }
    if (cfg.reconfigure_radio_per_packet && !cfg.reinit_platform_per_packet) {
        throw std::invalid_argument(
            "--reconfigure-radio-per-packet requires --reinit-platform-per-packet");
    }
    if (cfg.reconfigure_digital_per_packet && cfg.reconfigure_radio_per_packet) {
        throw std::invalid_argument(
            "--reconfigure-digital-per-packet and --reconfigure-radio-per-packet are mutually exclusive");
    }
    if (cfg.direct_loopback_order && cfg.source_faithful_2p4_order) {
        throw std::invalid_argument(
            "--source-faithful-2p4-order and --direct-loopback-order are mutually exclusive");
    }
    if (cfg.direct_loopback_order) {
        if (cfg.mode != "loopback" || cfg.bandwidth_mode != BW_MODE_HIGH) {
            throw std::invalid_argument(
                "--direct-loopback-order requires --mode loopback and --bandwidth high");
        }
        if (cfg.warmup_packets != 1 || cfg.ssb_post_load_settle_ms != 10 ||
            cfg.initial_rx_settle_us != 0 || cfg.rfdc_program_passes != 2 ||
            cfg.rfdc_settle_ms != 100 || cfg.inter_packet_us != 100 ||
            !cfg.realtime) {
            throw std::invalid_argument(
                "--direct-loopback-order requires exactly one warm-up TX, "
                "--ssb-post-load-settle-ms 10, --initial-rx-settle-us 0, "
                "--rfdc-program-passes 2, --rfdc-settle-ms 100, "
                "--inter-packet-us 100, and --realtime");
        }
        if (cfg.rx_visible_startup_packets != 0 ||
            cfg.rearm_before_startup_acquisition || cfg.rearm_rx_per_packet ||
            cfg.rearm_before_first_packet || cfg.reinit_platform_per_packet ||
            cfg.reconfigure_radio_per_packet ||
            cfg.reconfigure_digital_per_packet) {
            throw std::invalid_argument(
                "--direct-loopback-order forbids startup acquisition, RX rearm, "
                "and per-packet reconfiguration diagnostics");
        }
    }
    if (cfg.source_faithful_2p4_order) {
        if (cfg.mode != "loopback" || cfg.rf_profile != "2p4-mfb" ||
            cfg.bandwidth_mode != BW_MODE_HIGH) {
            throw std::invalid_argument(
                "--source-faithful-2p4-order requires --mode loopback, --rf-profile 2p4-mfb, and --bandwidth high");
        }
        if (cfg.warmup_packets != 1 || cfg.ssb_post_load_settle_ms != 10 ||
            cfg.initial_rx_settle_us != 0 || cfg.rfdc_program_passes != 1 ||
            cfg.rfdc_settle_ms != 0 || cfg.inter_packet_us != 100 ||
            !cfg.realtime || cfg.verify_rfdc_readback) {
            throw std::invalid_argument(
                "--source-faithful-2p4-order requires exactly one warm-up TX, "
                "--ssb-post-load-settle-ms 10, --initial-rx-settle-us 0, "
                "--rfdc-program-passes 1, --rfdc-settle-ms 0, "
                "--inter-packet-us 100, --realtime, and --allow-unverified-rfdc");
        }
        if (cfg.rx_visible_startup_packets != 0 ||
            cfg.rearm_before_startup_acquisition || cfg.rearm_rx_per_packet ||
            cfg.rearm_before_first_packet || cfg.reinit_platform_per_packet ||
            cfg.reconfigure_radio_per_packet ||
            cfg.reconfigure_digital_per_packet || cfg.arm_rx_before_tx ||
            cfg.ce_enable || cfg.energy_enable || cfg.cfo_enable ||
            cfg.pre_ce_enable) {
            throw std::invalid_argument(
                "--source-faithful-2p4-order forbids startup acquisition, RX rearm, "
                "pre-arm, per-packet reconfiguration, and metadata diagnostics");
        }
    }
    if (cfg.require_ldpc_handshake_observability && cfg.rx_split != SPLIT_6) {
        throw std::invalid_argument(
            "--require-ldpc-handshake-observability requires --rx-split 6");
    }
    if (cfg.dry_run && cfg.preflight_only) {
        throw std::invalid_argument(
            "--dry-run and --preflight-only are mutually exclusive; "
            "combining them would skip exact profile and artifact validation");
    }
    const bool hardware_tx =
        !cfg.dry_run && !cfg.preflight_only && cfg.mode == "loopback";
    const bool hardware_access = !cfg.dry_run;
    if (cfg.rf_profile == "4p9-hfb-4to5" &&
        cfg.rf_environment != "conducted") {
        throw std::invalid_argument(
            "The exact 4900 MHz profile is locked to "
            "--rf-environment conducted");
    }
    if (hardware_tx && cfg.rf_profile == "4p9-hfb-4to5") {
        throw std::invalid_argument(
            "The exact 4900 MHz profile is LIVE_RF_NOT_AUTHORIZED; "
            "only an explicitly authorized --preflight-only no-TX readback "
            "is permitted at this gate");
    }
    // 5.25 GHz/BW_MODE_HIGH is an operator-selected, separately bounded
    // campaign.  The generic BW_MODE_HIGH catalog selector continues to
    // validate the exact normal-TX artifact; physical HFB 5-6 GHz gates are
    // still required for any non-dry-run hardware access below.  Antenna
    // suitability is recorded by the campaign as an operator assumption, not
    // inferred from the RF profile name.
    if (cfg.bandwidth_mode == BW_MODE_LOW && cfg.mode == "loopback" &&
        !cfg.preflight_only && cfg.waveform_profile_path.empty()) {
        throw std::invalid_argument(
            "BW_MODE_LOW loopback requires --waveform-profile; "
            "the legacy filename selector has no bandwidth dimension");
    }
    if (cfg.bandwidth_mode == BW_MODE_HIGH &&
        !cfg.waveform_profile_path.empty()) {
        throw std::invalid_argument(
            "--waveform-profile is reserved for exact BW_MODE_LOW mappings; "
            "omit it for the BW_MODE_HIGH catalog selector");
    }
    if (hardware_tx && cfg.bandwidth_mode == BW_MODE_LOW &&
        cfg.waveform_profile_sha256.empty()) {
        throw std::invalid_argument(
            "Live BW_MODE_LOW transmission requires "
            "--waveform-profile-sha256");
    }
    if (hardware_tx && cfg.bandwidth_mode == BW_MODE_LOW &&
        (cfg.runner_sha256.empty() || cfg.ssb_sha256.empty() ||
         cfg.tx_sha256.empty() || cfg.mat_reference_sha256.empty())) {
        throw std::invalid_argument(
            "Live BW_MODE_LOW transmission requires runner, SSB, TX, and "
            "MATLAB reference SHA-256 pins");
    }
    if (hardware_tx && cfg.bandwidth_mode == BW_MODE_LOW &&
        cfg.expected_rx_bytes_per_packet == 0) {
        throw std::invalid_argument(
            "Live BW_MODE_LOW transmission requires --expected-rx-bytes");
    }
    if (hardware_tx && !cfg.rf_path_confirmed) {
        throw std::invalid_argument(
            "Refusing RF transmission without --rf-path-confirmed. "
            "Confirm the matching XM655 balun path and declared RF setup first.");
    }
    if (hardware_tx && cfg.rf_environment == "unspecified") {
        throw std::invalid_argument(
            "RF transmission requires an explicit --rf-environment");
    }
    if (hardware_tx && cfg.rf_environment == "conducted" && cfg.attenuation_db < 20.0) {
        throw std::invalid_argument(
            "Conducted tests require --attenuation-db of at least 20");
    }
    if (hardware_access && cfg.rf_profile == "5p25-hfb-5to6" &&
        (!cfg.rf_path_confirmed || !cfg.hfb_5to6_path_confirmed)) {
        throw std::invalid_argument(
            "5p25-hfb-5to6 hardware access requires both "
            "--rf-path-confirmed and --hfb-5to6-path-confirmed after "
            "checking the physical XM655 HFB 5-6 GHz DAC/ADC ports");
    }

    if (!cfg.experiment_protocol.empty()) {
        if (cfg.experiment_protocol != kDirectRfAbProtocol) {
            throw std::invalid_argument(
                "Unknown --experiment-protocol: " + cfg.experiment_protocol);
        }

        std::transform(cfg.ab_cell.begin(), cfg.ab_cell.end(), cfg.ab_cell.begin(),
                       [](unsigned char c) { return std::toupper(c); });
        if (cfg.ab_cell != "A" && cfg.ab_cell != "B" && cfg.ab_cell != "C") {
            throw std::invalid_argument(
                std::string(kDirectRfAbProtocol) +
                " requires --ab-cell A, B, or C");
        }

        auto protocol_mismatch = [&](bool mismatch, const std::string& requirement) {
            if (mismatch) {
                throw std::invalid_argument(
                    std::string(kDirectRfAbProtocol) + " requires " + requirement);
            }
        };
        protocol_mismatch(cfg.mode != "loopback", "--mode loopback");
        protocol_mismatch(cfg.ip != "192.168.5.128", "--ip 192.168.5.128");
        protocol_mismatch(cfg.preflight_only,
                          "no --preflight-only run after the attested fresh boot");
        protocol_mismatch(cfg.rf_profile != "2p4-mfb", "--rf-profile 2p4-mfb");
        protocol_mismatch(!cfg.rf_path_confirmed, "--rf-path-confirmed");
        protocol_mismatch(cfg.rf_environment != "conducted",
                          "--rf-environment conducted");
        protocol_mismatch(cfg.rx_split != SPLIT_6, "--rx-split 6");
        protocol_mismatch(cfg.tx_split != SPLIT_7_3, "--tx-split 7.3");
        protocol_mismatch(cfg.mod_order != MOD_QPSK, "--mod QPSK");
        protocol_mismatch(cfg.n_re != 73, "--n-re 73");
        protocol_mismatch(cfg.code_rate_x1024 != 490, "--code-rate 490/1024");
        protocol_mismatch(cfg.bandwidth_mode != BW_MODE_HIGH, "--bandwidth high");
        protocol_mismatch(std::fabs(cfg.tx_ifs) > 1e-9f, "--tx-ifs 0");
        protocol_mismatch(cfg.packets != 5, "--packets 5");
        protocol_mismatch(cfg.warmup_packets != 0, "--warmup-packets 0");
        protocol_mismatch(
            cfg.rx_visible_startup_packets != 0,
            "--rx-visible-startup-packets 0");
        protocol_mismatch(
            cfg.rearm_before_startup_acquisition,
            "no RX re-arm before a startup acquisition");
        protocol_mismatch(cfg.rearm_rx_per_packet,
                          "RX re-arm disabled for the controlled baseline");
        protocol_mismatch(cfg.reinit_platform_per_packet,
                          "TX/RX platform re-init disabled for the controlled baseline");
        protocol_mismatch(cfg.reconfigure_radio_per_packet,
                          "per-packet radio reconfiguration disabled for the controlled baseline");
        protocol_mismatch(cfg.reconfigure_digital_per_packet,
                          "per-packet digital reconfiguration disabled for the controlled baseline");
        protocol_mismatch(cfg.rx_rearm_us != 100,
                          "the default --rx-rearm-us 100 metadata value");
        protocol_mismatch(cfg.realtime,
                          "default non-realtime host scheduling for every cell");
        protocol_mismatch(cfg.inter_packet_us != 100, "--inter-packet-us 100");
        protocol_mismatch(cfg.udp_rx_mss != 8192U, "--udp-mss 8192");
        protocol_mismatch(cfg.udp_rx_ifg != 819U, "--udp-ifg 819");
        protocol_mismatch(cfg.radio_tx_mss != ((uint64_t{1} << 35U) - 1U),
                          "--radio-tx-mss 34359738367");
        protocol_mismatch(cfg.radio_tx_ifg != 0U, "--radio-tx-ifg 0");
        protocol_mismatch(cfg.ce_enable || cfg.energy_enable || cfg.cfo_enable ||
                              cfg.pre_ce_enable,
                          "CE/energy/CFO metadata disabled");
        protocol_mismatch(!cfg.require_all_packets, "--require-all-packets");
        protocol_mismatch(!cfg.verify_rfdc_readback,
                          "fail-closed RFDC readback (no --allow-unverified-rfdc)");
        protocol_mismatch(cfg.rfdc_settle_ms != 100, "--rfdc-settle-ms 100");

        const double expected_attenuation = cfg.ab_cell == "C" ? 30.0 : 20.0;
        const int expected_passes = cfg.ab_cell == "A" ? 1 : 2;
        protocol_mismatch(std::fabs(cfg.attenuation_db - expected_attenuation) > 1e-9,
                          "the cell-mapped physical attenuation assertion");
        protocol_mismatch(cfg.rfdc_program_passes != expected_passes,
                          "the cell-mapped RFDC programming-pass count");
        protocol_mismatch(!cfg.boot_image_sha256.empty() &&
                              cfg.boot_image_sha256 != kDirectRfBootSha256,
                          "the validated Direct-RF BOOT image SHA-256");

        if (hardware_tx) {
            protocol_mismatch(!cfg.fresh_boot_confirmed,
                              "--fresh-boot-confirmed for every hardware cell");
            protocol_mismatch(cfg.boot_session_id.empty(),
                              "a non-empty --boot-session-id");
            protocol_mismatch(cfg.replicate_id.empty(),
                              "a pre-declared --replicate-id");
            protocol_mismatch(cfg.sequence_position <= 0,
                              "a positive --sequence-position");
            protocol_mismatch(cfg.attenuator_id.empty(),
                              "a physical --attenuator-id");
            protocol_mismatch(cfg.boot_image_sha256.empty(),
                              "an operator-attested --boot-image-sha256");
            protocol_mismatch(cfg.runner_sha256.empty(), "--runner-sha256");
            protocol_mismatch(cfg.ssb_sha256.empty(), "--ssb-sha256");
            protocol_mismatch(cfg.tx_sha256.empty(), "--tx-sha256");
            protocol_mismatch(cfg.mat_reference_sha256.empty(),
                              "--mat-reference-sha256");
            protocol_mismatch(cfg.run_note.empty(), "a non-empty --run-note");
        }
    }
    validate_rf_bandwidth(cfg);
    return cfg;
}

std::vector<helix::converter_conf> create_converter_config(const RunnerConfig& cfg) {
    return {{cfg.dac_nco_request_mhz, RFDC_DAC_TYPE, 0, 0, true},
            {cfg.adc_nco_request_mhz, RFDC_ADC_TYPE, 2, 0, true}};
}

std::string rf_profile_summary(const RunnerConfig& cfg) {
    std::ostringstream out;
    out << cfg.rf_profile << ": center=" << cfg.rf_center_mhz
        << " MHz, Nyquist=" << cfg.nyquist_zone << " ("
        << (cfg.nyquist_zone == 1 ? "odd" : "even") << "), XM655 path="
        << cfg.xm655_path << " " << cfg.xm655_nominal_band;
    return out.str();
}

double folded_nco_mhz(double requested_mhz, uint32_t nyquist_zone) {
    const double half_sample_rate = kRfdcSampleRateMhz / 2.0;
    const bool needs_folding = requested_mhz < -half_sample_rate ||
                               requested_mhz > half_sample_rate;
    double effective_mhz = requested_mhz;
    while (effective_mhz < -half_sample_rate) {
        effective_mhz += kRfdcSampleRateMhz;
    }
    while (effective_mhz > half_sample_rate) {
        effective_mhz -= kRfdcSampleRateMhz;
    }
    if (needs_folding && nyquist_zone == 2U && effective_mhz != 0.0) {
        effective_mhz *= -1.0;
    }
    return effective_mhz;
}

uint64_t expected_nco_word(double requested_mhz, uint32_t nyquist_zone) {
    // Keep double precision and operation order identical to XRFdc_SetMixerSettings.
    const double multiplier = static_cast<double>(uint64_t{1} << 48U);
    const double scaled = folded_nco_mhz(requested_mhz, nyquist_zone) *
                          multiplier / kRfdcSampleRateMhz;
    const int64_t signed_word = static_cast<int64_t>(scaled);
    return static_cast<uint64_t>(signed_word) & kNcoWordMask;
}

uint64_t nco_word_distance(uint64_t left, uint64_t right) {
    const uint64_t forward = (left - right) & kNcoWordMask;
    const uint64_t backward = (right - left) & kNcoWordMask;
    return std::min(forward, backward);
}

std::string hex_value(uint64_t value, int width) {
    std::ostringstream out;
    out << "0x" << std::hex << std::uppercase << std::setw(width)
        << std::setfill('0') << value;
    return out.str();
}

std::string adc_calibration_mode_name(uint32_t raw_mode) {
    switch (raw_mode & 0x3U) {
        case 0U: return "AutoCal";
        case 1U: return "Mode2";
        case 2U: return "Mode1";
        default: return "unknown";
    }
}

std::string nco_event_source_name(uint32_t raw_mode) {
    switch (raw_mode & kNcoUpdateEventSourceMask) {
        case 0U: return "group/immediate";
        case 1U: return "slice";
        case 2U: return "tile";
        case 3U: return "sysref";
        case 4U: return "marker";
        case 5U: return "fabric/PL";
        default: return "reserved";
    }
}

void populate_expected_rfdc_words(const RunnerConfig& cfg, RunRecord& record) {
    record.expected_dac_nco_word = expected_nco_word(cfg.dac_nco_request_mhz, cfg.nyquist_zone);
    record.expected_adc_nco_word = expected_nco_word(cfg.adc_nco_request_mhz, cfg.nyquist_zone);
}

void write_log(std::ofstream& log, const std::string& message) {
    std::cout << message << std::endl;
    log << message << std::endl;
}

std::string scheduler_policy_name(int policy) {
    switch (policy) {
        case SCHED_OTHER: return "SCHED_OTHER";
        case SCHED_FIFO: return "SCHED_FIFO";
        case SCHED_RR: return "SCHED_RR";
#ifdef SCHED_BATCH
        case SCHED_BATCH: return "SCHED_BATCH";
#endif
#ifdef SCHED_IDLE
        case SCHED_IDLE: return "SCHED_IDLE";
#endif
#ifdef SCHED_DEADLINE
        case SCHED_DEADLINE: return "SCHED_DEADLINE";
#endif
        default: return "unknown(" + std::to_string(policy) + ")";
    }
}

void capture_effective_scheduler(RunRecord::SchedulerEvidence& evidence) {
    evidence.effective_query_succeeded = false;
    evidence.effective_query_error.clear();
    evidence.effective_policy_value = -1;
    evidence.effective_policy = "unknown";
    evidence.effective_priority = -1;
    evidence.effective_cpu_affinity.clear();

    std::vector<std::string> errors;
    errno = 0;
    const int policy = ::sched_getscheduler(0);
    if (policy < 0) {
        errors.push_back(
            "sched_getscheduler: " + std::string(std::strerror(errno)));
    } else {
        evidence.effective_policy_value = policy;
        evidence.effective_policy = scheduler_policy_name(policy);
    }

    sched_param parameters{};
    errno = 0;
    if (::sched_getparam(0, &parameters) != 0) {
        errors.push_back(
            "sched_getparam: " + std::string(std::strerror(errno)));
    } else {
        evidence.effective_priority = parameters.sched_priority;
    }

    cpu_set_t affinity;
    CPU_ZERO(&affinity);
    errno = 0;
    if (::sched_getaffinity(0, sizeof(affinity), &affinity) != 0) {
        errors.push_back(
            "sched_getaffinity: " + std::string(std::strerror(errno)));
    } else {
        for (int cpu = 0; cpu < CPU_SETSIZE; ++cpu) {
            if (CPU_ISSET(cpu, &affinity)) {
                evidence.effective_cpu_affinity.push_back(cpu);
            }
        }
    }

    if (errors.empty()) {
        evidence.effective_query_succeeded = true;
    } else {
        std::ostringstream message;
        for (size_t index = 0; index < errors.size(); ++index) {
            if (index) message << "; ";
            message << errors[index];
        }
        evidence.effective_query_error = message.str();
    }
    evidence.request_fully_effective =
        evidence.requested && evidence.effective_query_succeeded &&
        evidence.effective_policy_value == SCHED_FIFO &&
        evidence.effective_priority == evidence.requested_priority &&
        evidence.effective_cpu_affinity == evidence.requested_cpu_affinity;
}

void initialize_scheduler_evidence(const RunnerConfig& cfg,
                                   RunRecord& record) {
    record.scheduler.requested = cfg.realtime;
    record.scheduler.requested_priority =
        ::sched_get_priority_max(SCHED_FIFO);
    capture_effective_scheduler(record.scheduler);
}

void apply_scheduler_request_and_capture(RunRecord& record,
                                         std::ofstream& log) {
    auto& evidence = record.scheduler;
    evidence.apply_attempted = true;

    cpu_set_t affinity;
    CPU_ZERO(&affinity);
    CPU_SET(0, &affinity);
    errno = 0;
    evidence.affinity_apply_succeeded =
        ::sched_setaffinity(0, sizeof(affinity), &affinity) == 0;
    if (!evidence.affinity_apply_succeeded) {
        evidence.affinity_apply_error = std::strerror(errno);
    } else {
        evidence.affinity_apply_error.clear();
    }

    sched_param parameters{};
    parameters.sched_priority = evidence.requested_priority;
    errno = 0;
    evidence.policy_apply_succeeded =
        evidence.requested_priority >= 0 &&
        ::sched_setscheduler(0, SCHED_FIFO, &parameters) == 0;
    if (!evidence.policy_apply_succeeded) {
        evidence.policy_apply_error = evidence.requested_priority < 0
            ? "sched_get_priority_max(SCHED_FIFO) failed"
            : std::strerror(errno);
    } else {
        evidence.policy_apply_error.clear();
    }

    capture_effective_scheduler(evidence);
    write_log(
        log,
        "Scheduler request attempted: requested=SCHED_FIFO/" +
            std::to_string(evidence.requested_priority) + " CPU{0}; effective=" +
            evidence.effective_policy + "/" +
            std::to_string(evidence.effective_priority) +
            (evidence.request_fully_effective
                 ? " CPU{0} (fully effective)."
                 : " (request not fully effective; see manifest)."));
}

void drain_bound_receive_queues_or_throw(RunRecord& record,
                                         helix::helix& radio,
                                         std::ofstream& log) {
    record.stale_udp_bound_drain_performed = true;
    record.stale_udp_bound_drain_monotonic_timestamp_ns =
        monotonic_timestamp_ns();
    record.stale_udp_queue_preflight_passed = false;
    try {
        const auto drained = radio.stream->drain_stale_receive_datagrams();
        record.stale_udp_data_drained_datagrams = drained.data.datagrams;
        record.stale_udp_data_drained_bytes = drained.data.bytes;
        record.stale_udp_metadata_drained_datagrams =
            drained.metadata.datagrams;
        record.stale_udp_metadata_drained_bytes = drained.metadata.bytes;
    } catch (const std::exception& ex) {
        record.stale_udp_queue_preflight_error =
            "bound data/metadata socket drain failed: " +
            std::string(ex.what());
        throw std::runtime_error(
            "Stale UDP queue preflight failed before TX/RX trigger: " +
            record.stale_udp_queue_preflight_error);
    }

    const uint64_t drained_datagrams =
        record.stale_udp_data_drained_datagrams +
        record.stale_udp_metadata_drained_datagrams;
    const uint64_t drained_bytes = record.stale_udp_data_drained_bytes +
                                   record.stale_udp_metadata_drained_bytes;
    if (drained_datagrams != 0U) {
        record.stale_udp_queue_preflight_error =
            "drained " + std::to_string(drained_datagrams) +
            " stale datagram(s), " + std::to_string(drained_bytes) +
            " bytes, from newly bound data/metadata sockets";
        write_log(log, "Stale receive queue detected and removed; run is "
                       "invalid and will stop before TX/RX trigger.");
        throw std::runtime_error(
            "Stale UDP queue preflight failed before TX/RX trigger: " +
            record.stale_udp_queue_preflight_error);
    }

    record.stale_udp_queue_preflight_passed = true;
    record.stale_udp_queue_preflight_error.clear();
    write_log(
        log,
        "Stale UDP queue preflight passed: pre-bind queue was empty and "
        "newly bound data/metadata sockets contained zero datagrams.");
}

std::string relative_to_cwd(const fs::path& path) {
    std::error_code ec;
    auto rel = fs::relative(path, fs::current_path(), ec);
    return ec ? path.string() : rel.string();
}

fs::path published_path(const RunRecord& record, const fs::path& path) {
    if (!record.atomic_output) {
        return path;
    }
    std::error_code ec;
    const fs::path relative = fs::relative(path, record.result_dir, ec);
    const std::string relative_text = relative.string();
    if (ec || relative.empty() || relative_text == ".." ||
        relative_text.rfind("../", 0) == 0) {
        throw std::runtime_error(
            "Atomic output path is outside the partial result directory: " +
            path.string());
    }
    return record.final_result_dir / relative;
}

std::string published_relative_to_cwd(
    const RunRecord& record, const fs::path& path) {
    return relative_to_cwd(published_path(record, path));
}

void fsync_file(const fs::path& path) {
    const int fd = ::open(path.c_str(), O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        throw std::runtime_error(
            "Could not open file for fsync " + path.string() + ": " +
            std::strerror(errno));
    }
    const int status = ::fsync(fd);
    const int saved_errno = errno;
    ::close(fd);
    if (status != 0) {
        throw std::runtime_error(
            "Could not fsync file " + path.string() + ": " +
            std::strerror(saved_errno));
    }
}

void fsync_directory(const fs::path& path) {
    const int fd = ::open(path.c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (fd < 0) {
        throw std::runtime_error(
            "Could not open directory for fsync " + path.string() + ": " +
            std::strerror(errno));
    }
    const int status = ::fsync(fd);
    const int saved_errno = errno;
    ::close(fd);
    if (status != 0) {
        throw std::runtime_error(
            "Could not fsync directory " + path.string() + ": " +
            std::strerror(saved_errno));
    }
}

void write_marker(const fs::path& path,
                  const std::string& status,
                  const RunRecord& record) {
    if (fs::exists(path)) {
        throw std::runtime_error(
            "Refusing to overwrite result marker: " + path.string());
    }
    const fs::path temporary = path.string() + ".tmp";
    if (fs::exists(temporary)) {
        throw std::runtime_error(
            "Refusing to overwrite temporary result marker: " +
            temporary.string());
    }
    std::ofstream out(temporary, std::ios::trunc);
    if (!out.is_open()) {
        throw std::runtime_error(
            "Could not open result marker: " + temporary.string());
    }
    out << "{\n"
        << "  \"schema_version\": 1,\n"
        << "  \"status\": \"" << json_escape(status) << "\",\n"
        << "  \"capture_status\": \""
        << json_escape(record.capture_status) << "\",\n"
        << "  \"error\": \"" << json_escape(record.error_message)
        << "\",\n"
        << "  \"transmitted_waveforms\": "
        << record.transmitted_waveforms << "\n"
        << "}\n";
    out.flush();
    if (!out) {
        throw std::runtime_error(
            "Could not write result marker: " + temporary.string());
    }
    out.close();
    fsync_file(temporary);
    std::error_code ec;
    fs::rename(temporary, path, ec);
    if (ec) {
        throw std::runtime_error(
            "Could not publish result marker " + path.string() + ": " +
            ec.message());
    }
    fsync_file(path);
}

bool p0_test_failure_injection_enabled(const char* name) {
    const char* value = std::getenv(name);
    return value != nullptr && std::string(value) == "1";
}

void finalize_atomic_output(RunRecord& record,
                            bool inject_failure_after_rename) {
    if (!record.atomic_output) return;
    if (fs::exists(record.final_result_dir)) {
        throw std::runtime_error(
            "Refusing to overwrite final result directory: " +
            record.final_result_dir.string());
    }
    for (const auto& item : fs::recursive_directory_iterator(record.result_dir)) {
        if (item.is_regular_file()) {
            fsync_file(item.path());
        }
    }
    fsync_directory(record.raw_dir);
    fsync_directory(record.metadata_dir);
    fsync_directory(record.transport_dir);
    fsync_directory(record.result_dir);
    const fs::path parent = record.result_dir.parent_path();
    std::error_code ec;
    fs::rename(record.result_dir, record.final_result_dir, ec);
    if (ec) {
        throw std::runtime_error(
            "Could not atomically finalize P0 result directory: " +
            ec.message());
    }
    if (inject_failure_after_rename) {
        throw std::runtime_error(
            "Injected P0 test failure after final directory rename");
    }
    fsync_directory(parent);
}

void remove_atomic_success_evidence(const fs::path& directory) {
    static const std::array<const char*, 4> success_files = {
        "SUCCESS.json", "SUCCESS.json.tmp", "manifest.json",
        "manifest.json.tmp"};
    for (const char* filename : success_files) {
        const fs::path path = directory / filename;
        std::error_code ec;
        fs::remove(path, ec);
        if (ec) {
            throw std::runtime_error(
                "Could not remove invalid P0 success evidence " +
                path.string() + ": " + ec.message());
        }
    }
}

void recover_atomic_output_as_failure(RunRecord& record,
                                      const std::string& reason) {
    // The hardest failure point is after partial -> final has succeeded but
    // the parent-directory fsync (or another finalization step) fails.  Move
    // the directory back when possible so all failures retain the .partial
    // suffix.  If recovery rename itself fails, sanitize every existing
    // directory in place rather than leaving a SUCCESS marker behind.
    if (fs::exists(record.final_result_dir) && !fs::exists(record.result_dir)) {
        std::error_code rename_error;
        fs::rename(
            record.final_result_dir, record.result_dir, rename_error);
        if (rename_error) {
            std::cerr
                << "P0 recovery warning: could not move final directory back "
                << "to .partial: " << rename_error.message() << std::endl;
        }
    }

    std::vector<fs::path> existing_directories;
    if (fs::exists(record.result_dir)) {
        existing_directories.push_back(record.result_dir);
    }
    if (fs::exists(record.final_result_dir) &&
        record.final_result_dir != record.result_dir) {
        existing_directories.push_back(record.final_result_dir);
    }
    if (existing_directories.empty()) {
        throw std::runtime_error(
            "P0 atomic recovery found neither partial nor final result directory");
    }

    for (const auto& directory : existing_directories) {
        remove_atomic_success_evidence(directory);
        const fs::path failed_tmp = directory / "FAILED.json.tmp";
        std::error_code remove_error;
        fs::remove(failed_tmp, remove_error);
        if (remove_error) {
            throw std::runtime_error(
                "Could not remove stale P0 failure marker temporary: " +
                remove_error.message());
        }
        const fs::path recovery_log = directory / "run.log";
        std::ofstream log(recovery_log, std::ios::app);
        if (log.is_open()) {
            log << "P0 atomic success finalization failed; recovered as "
                << "FAILED: " << reason << "\n";
            log.flush();
            log.close();
            fsync_file(recovery_log);
        }
        if (!fs::exists(directory / "FAILED.json")) {
            write_marker(directory / "FAILED.json", "FAILED", record);
        }
        fsync_directory(directory);
    }
    fsync_directory(record.result_dir.parent_path());
}

void write_executed_command(const RunnerConfig& cfg, const RunRecord& record) {
    const fs::path temporary =
        record.executed_command_path.string() + ".tmp";
    std::ofstream out(temporary, std::ios::trunc);
    if (!out.is_open()) {
        throw std::runtime_error(
            "Could not open temporary command record: " +
            temporary.string());
    }

    out << "# HELIX experiment command\n"
        << "# This file is written before any hardware operation.\n"
        << "# Working directory used by the runner:\n"
        << "cd " << shell_quote(cfg.working_directory) << "\n"
        << "# Exact argv rendered as a shell-safe command:\n"
        << cfg.shell_escaped_command << "\n"
        << "# Resolved BOOT/session identity (generated when omitted):\n"
        << "# boot_session_id=" << cfg.boot_session_id << "\n"
        << "# boot_session_id_source=" << cfg.boot_session_id_source << "\n"
        << "# Resolved attenuator descriptor (generated when omitted):\n"
        << "# attenuator_id=" << cfg.attenuator_id << "\n"
        << "# attenuator_id_source=" << cfg.attenuator_id_source << "\n";
    out.flush();
    if (!out) {
        throw std::runtime_error(
            "Failed while writing command record: " +
            record.executed_command_path.string());
    }
    out.close();

    std::error_code rename_error;
    fs::rename(temporary, record.executed_command_path, rename_error);
    if (rename_error) {
        throw std::runtime_error(
            "Could not atomically publish command record " +
            record.executed_command_path.string() + ": " +
            rename_error.message());
    }
}

void write_manifest(const RunnerConfig& cfg, const RunRecord& record) {
    const fs::path temporary_manifest = record.manifest_path.string() + ".tmp";
    std::ofstream out(temporary_manifest, std::ios::trunc);
    if (!out.is_open()) {
        throw std::runtime_error("Could not open temporary manifest: " +
                                 temporary_manifest.string());
    }

    auto write_string_array = [&](const std::vector<std::string>& values) {
        out << "[";
        for (size_t i = 0; i < values.size(); ++i) {
            if (i) out << ", ";
            out << "\"" << json_escape(values[i]) << "\"";
        }
        out << "]";
    };

    auto write_double_array = [&](const std::vector<double>& values) {
        out << "[";
        for (size_t i = 0; i < values.size(); ++i) {
            if (i) out << ", ";
            if (std::isfinite(values[i])) {
                out << std::setprecision(12) << values[i];
            } else {
                out << "null";
            }
        }
        out << "]";
    };

    auto write_int_array = [&](const std::vector<int>& values) {
        out << "[";
        for (size_t i = 0; i < values.size(); ++i) {
            if (i) out << ", ";
            out << values[i];
        }
        out << "]";
    };

    auto write_nic_snapshot = [&](const NicSnapshot& snapshot, int indent) {
        const std::string padding(static_cast<size_t>(indent), ' ');
        out << "{\n";
        out << padding << "  \"valid\": "
            << (snapshot.valid ? "true" : "false") << ",\n";
        out << padding << "  \"interface\": \""
            << json_escape(snapshot.interface_name) << "\",\n";
        out << padding << "  \"error\": \""
            << json_escape(snapshot.error) << "\",\n";
        out << padding << "  \"monotonic_timestamp_ns\": "
            << snapshot.monotonic_timestamp_ns << ",\n";
        out << padding << "  \"counters\": {";
        size_t counter_index = 0;
        for (const auto& counter : snapshot.counters) {
            if (counter_index++) out << ", ";
            out << "\"" << json_escape(counter.first) << "\": "
                << counter.second;
        }
        out << "}\n" << padding << "}";
    };

    auto write_register_readbacks =
        [&](const std::vector<RegisterReadback>& readbacks, int indent) {
            const std::string padding(static_cast<size_t>(indent), ' ');
            out << "[";
            if (!readbacks.empty()) out << "\n";
            for (size_t index = 0; index < readbacks.size(); ++index) {
                const RegisterReadback& readback = readbacks[index];
                out << padding << "  {\"name\": \""
                    << json_escape(readback.name) << "\", \"address\": \""
                    << hex_value(readback.address, 8) << "\", \"expected\": \""
                    << hex_value(readback.expected, 8) << "\", \"actual\": \""
                    << hex_value(readback.actual, 8) << "\"}";
                if (index + 1U != readbacks.size()) out << ",";
                out << "\n";
            }
            if (!readbacks.empty()) out << padding;
            out << "]";
        };

    out << "{\n";
    out << "  \"schema_version\": "
        << (record.atomic_output ? 11 : 10) << ",\n";
    out << "  \"experiment_name\": \"" << json_escape(cfg.experiment_name) << "\",\n";
    out << "  \"mode\": \"" << json_escape(cfg.mode) << "\",\n";
    out << "  \"created_local\": \"" << json_escape(record.started_local) << "\",\n";
    out << "  \"started_local\": \"" << json_escape(record.started_local) << "\",\n";
    out << "  \"finished_local\": \"" << json_escape(record.finished_local) << "\",\n";
    out << "  \"dry_run\": " << (cfg.dry_run ? "true" : "false") << ",\n";
    out << "  \"preflight_only\": " << (cfg.preflight_only ? "true" : "false") << ",\n";
    out << "  \"result_dir\": \""
        << json_escape(published_relative_to_cwd(record, record.result_dir))
        << "\",\n";
    out << "  \"execution\": {\n";
    out << "    \"working_directory\": \""
        << json_escape(cfg.working_directory) << "\",\n";
    out << "    \"argv\": ";
    write_string_array(cfg.original_argv);
    out << ",\n";
    out << "    \"shell_escaped_command\": \""
        << json_escape(cfg.shell_escaped_command) << "\",\n";
    out << "    \"command_file\": \""
        << json_escape(published_relative_to_cwd(
               record, record.executed_command_path))
        << "\",\n";
    out << "    \"scheduler\": {\n";
    out << "      \"requested\": "
        << (record.scheduler.requested ? "true" : "false") << ",\n";
    out << "      \"apply_attempted\": "
        << (record.scheduler.apply_attempted ? "true" : "false")
        << ",\n";
    out << "      \"requested_policy\": \""
        << json_escape(record.scheduler.requested_policy) << "\",\n";
    out << "      \"requested_priority\": "
        << record.scheduler.requested_priority << ",\n";
    out << "      \"requested_cpu_affinity\": ";
    write_int_array(record.scheduler.requested_cpu_affinity);
    out << ",\n";
    out << "      \"affinity_apply_succeeded\": "
        << (record.scheduler.affinity_apply_succeeded ? "true" : "false")
        << ",\n";
    out << "      \"affinity_apply_error\": \""
        << json_escape(record.scheduler.affinity_apply_error) << "\",\n";
    out << "      \"policy_apply_succeeded\": "
        << (record.scheduler.policy_apply_succeeded ? "true" : "false")
        << ",\n";
    out << "      \"policy_apply_error\": \""
        << json_escape(record.scheduler.policy_apply_error) << "\",\n";
    out << "      \"effective_query_succeeded\": "
        << (record.scheduler.effective_query_succeeded ? "true" : "false")
        << ",\n";
    out << "      \"effective_query_error\": \""
        << json_escape(record.scheduler.effective_query_error) << "\",\n";
    out << "      \"effective_policy_value\": "
        << record.scheduler.effective_policy_value << ",\n";
    out << "      \"effective_policy\": \""
        << json_escape(record.scheduler.effective_policy) << "\",\n";
    out << "      \"effective_priority\": "
        << record.scheduler.effective_priority << ",\n";
    out << "      \"effective_cpu_affinity\": ";
    write_int_array(record.scheduler.effective_cpu_affinity);
    out << ",\n";
    out << "      \"request_fully_effective\": "
        << (record.scheduler.request_fully_effective ? "true" : "false")
        << "\n";
    out << "    }\n";
    out << "  },\n";
    if (record.atomic_output) {
        out << "  \"sequence\": {\n";
        out << "    \"enabled\": "
            << (record.sequence_validated ? "true" : "false") << ",\n";
        out << "    \"validated_before_hardware\": "
            << (record.sequence_validated ? "true" : "false") << ",\n";
        out << "    \"manifest_path\": \""
            << json_escape(record.sequence_manifest_path) << "\",\n";
        out << "    \"manifest_sha256\": \""
            << json_escape(record.actual_sequence_manifest_sha256) << "\",\n";
        out << "    \"profile_path\": \""
            << json_escape(record.sequence_profile_path) << "\",\n";
        out << "    \"profile_sha256\": \""
            << json_escape(record.actual_sequence_profile_sha256) << "\",\n";
        out << "    \"profile_id\": \""
            << json_escape(record.sequence_profile_id) << "\",\n";
        out << "    \"physical_rf_contract\": {\n";
        out << "      \"xm655_path\": \""
            << json_escape(record.sequence_xm655_path) << "\",\n";
        out << "      \"nominal_band_mhz\": ["
            << record.sequence_xm655_band_min_mhz << ", "
            << record.sequence_xm655_band_max_mhz << "],\n";
        out << "      \"tx_port_label\": \""
            << json_escape(record.sequence_tx_port_label) << "\",\n";
        out << "      \"rx_port_label\": \""
            << json_escape(record.sequence_rx_port_label) << "\",\n";
        out << "      \"conducted_connection\": \""
            << json_escape(record.sequence_conducted_connection)
            << "\"\n";
        out << "    },\n";
        out << "    \"validated_local_boot_artifact\": {\n";
        out << "      \"path\": \""
            << json_escape(record.sequence_validated_boot_path) << "\",\n";
        out << "      \"sha256\": \""
            << json_escape(record.sequence_validated_boot_sha256) << "\",\n";
        out << "      \"scope\": \"local pinned BOOT artifact only; this does not prove active SD-card identity\",\n";
        out << "      \"active_sd_identity_source\": \"operator assertion via --boot-image-sha256 when supplied\"\n";
        out << "    },\n";
        out << "    \"planned_priming\": "
            << (record.sequence_validated ? 1 : 0) << ",\n";
        if (record.planned_transition == 1) {
            out << "    \"variant\": \""
                << json_escape(record.sequence_variant) << "\",\n";
            out << "    \"planned_transition\": 1,\n";
            out << "    \"planned_transmitted_waveforms\": 7,\n";
        }
        out << "    \"planned_measured\": "
            << (record.sequence_validated ? 5 : 0) << ",\n";
        out << "    \"planned_capture_names\": ";
        write_string_array(record.planned_capture_names);
        out << "\n";
        out << "  },\n";
    }
    out << "  \"control\": {\n";
    out << "    \"protocol\": \"" << json_escape(cfg.experiment_protocol) << "\",\n";
    out << "    \"ab_cell\": \"" << json_escape(cfg.ab_cell) << "\",\n";
    out << "    \"fresh_boot_confirmed\": "
        << (cfg.fresh_boot_confirmed ? "true" : "false") << ",\n";
    out << "    \"fresh_boot_confirmation_source\": \"operator assertion; not electrically observable by host software\",\n";
    out << "    \"boot_session_id\": \"" << json_escape(cfg.boot_session_id) << "\",\n";
    out << "    \"boot_session_id_source\": \""
        << json_escape(cfg.boot_session_id_source) << "\",\n";
    out << "    \"replicate_id\": \"" << json_escape(cfg.replicate_id) << "\",\n";
    out << "    \"sequence_position\": " << cfg.sequence_position << ",\n";
    out << "    \"attenuator_id\": \"" << json_escape(cfg.attenuator_id) << "\",\n";
    out << "    \"attenuator_id_source\": \""
        << json_escape(cfg.attenuator_id_source) << "\",\n";
    out << "    \"boot_image_sha256\": \"" << json_escape(cfg.boot_image_sha256) << "\",\n";
    out << "    \"boot_image_confirmation_source\": \"operator assertion; host cannot hash the active SD-card image\",\n";
    out << "    \"provenance\": {\n";
    out << "      \"runner_sha256\": \"" << json_escape(cfg.runner_sha256) << "\",\n";
    out << "      \"ssb_sha256\": \"" << json_escape(cfg.ssb_sha256) << "\",\n";
    out << "      \"tx_sha256\": \"" << json_escape(cfg.tx_sha256) << "\",\n";
    out << "      \"mat_reference_sha256\": \""
        << json_escape(cfg.mat_reference_sha256) << "\",\n";
    out << "      \"waveform_catalog_sha256\": \""
        << json_escape(cfg.waveform_catalog_sha256) << "\",\n";
    out << "      \"waveform_profile_sha256\": \""
        << json_escape(cfg.waveform_profile_sha256) << "\",\n";
    out << "      \"post_decoder_sha256\": \""
        << json_escape(cfg.post_decoder_sha256) << "\",\n";
    out << "      \"decoder_self_test_sha256\": \""
        << json_escape(cfg.decoder_self_test_sha256) << "\",\n";
    out << "      \"b1_threshold_policy_sha256\": \""
        << json_escape(cfg.b1_threshold_policy_sha256) << "\",\n";
    out << "      \"verified_before_hardware\": "
        << (record.artifact_hashes_verified ? "true" : "false") << ",\n";
    out << "      \"actual_runner_sha256\": \""
        << json_escape(record.actual_runner_sha256) << "\",\n";
    out << "      \"actual_ssb_sha256\": \""
        << json_escape(record.actual_ssb_sha256) << "\",\n";
    out << "      \"actual_tx_sha256\": \""
        << json_escape(record.actual_tx_sha256) << "\",\n";
    out << "      \"actual_mat_reference_sha256\": \""
        << json_escape(record.actual_mat_reference_sha256) << "\",\n";
    out << "      \"actual_waveform_profile_sha256\": \""
        << json_escape(record.actual_waveform_profile_sha256) << "\",\n";
    out << "      \"waveform_profile_validation_report_sha256\": \""
        << json_escape(record.waveform_profile_validation_report_sha256)
        << "\",\n";
    out << "      \"host_analyzer_sha256\": \""
        << json_escape(record.actual_host_analyzer_sha256) << "\",\n";
    out << "      \"source\": \"wrapper-computed before RF transmission; post-run validator recomputes local files\"\n";
    out << "    },\n";
    out << "    \"run_note\": \"" << json_escape(cfg.run_note) << "\",\n";
    out << "    \"realtime_requested\": " << (cfg.realtime ? "true" : "false") << ",\n";
    out << "    \"inference_scope\": \""
        << (cfg.experiment_protocol == kDirectRfAbProtocol
                ? "descriptive; A/B programming sequence and elapsed stage waits covary; B/C compares asserted attenuation"
                : "unspecified")
        << "\"\n";
    out << "  },\n";
    out << "  \"rf\": {\n";
    out << "    \"fpga_ip\": \"" << json_escape(cfg.ip) << "\",\n";
    out << "    \"profile\": \"" << json_escape(cfg.rf_profile) << "\",\n";
    out << "    \"center_frequency_mhz\": " << cfg.rf_center_mhz << ",\n";
    out << "    \"nyquist_api_value\": " << cfg.nyquist_zone << ",\n";
    out << "    \"nyquist_parity\": \"" << (cfg.nyquist_zone == 1 ? "odd" : "even") << "\",\n";
    out << "    \"xm655_path\": \"" << json_escape(cfg.xm655_path) << "\",\n";
    out << "    \"xm655_nominal_band\": \"" << json_escape(cfg.xm655_nominal_band) << "\",\n";
    const double nominal_bandwidth = nominal_grid_bandwidth_mhz(cfg);
    out << "    \"rfdc_sample_rate_mhz\": " << kRfdcSampleRateMhz << ",\n";
    out << "    \"nominal_grid_bandwidth_mhz\": " << nominal_bandwidth << ",\n";
    out << "    \"nominal_lower_edge_mhz\": " << cfg.rf_center_mhz - nominal_bandwidth / 2.0 << ",\n";
    out << "    \"nominal_upper_edge_mhz\": " << cfg.rf_center_mhz + nominal_bandwidth / 2.0 << ",\n";
    out << "    \"rf_path_confirmed\": " << (cfg.rf_path_confirmed ? "true" : "false") << ",\n";
    out << "    \"hfb_5to6_path_confirmed\": "
        << (cfg.hfb_5to6_path_confirmed ? "true" : "false") << ",\n";
    out << "    \"environment\": \"" << json_escape(cfg.rf_environment) << "\",\n";
    if (cfg.attenuation_db >= 0.0) {
        out << "    \"attenuation_db\": " << cfg.attenuation_db << ",\n";
    } else {
        out << "    \"attenuation_db\": null,\n";
    }
    out << "    \"attenuation_db_source\": \"operator assertion supplied to --attenuation-db; not electrically measured by software\",\n";
    out << "    \"ab_cell\": \"" << json_escape(cfg.ab_cell) << "\",\n";
    out << "    \"run_note\": \"" << json_escape(cfg.run_note) << "\",\n";
    out << "    \"configuration_delivery\": \"requested_fire_and_forget\",\n";
    out << "    \"program_passes\": " << cfg.rfdc_program_passes << ",\n";
    out << "    \"settle_ms_after_each_stage\": " << cfg.rfdc_settle_ms << ",\n";
    out << "    \"total_programmed_stage_wait_ms\": "
        << (cfg.rfdc_program_passes * 2 * cfg.rfdc_settle_ms) << ",\n";
    out << "    \"semantic_api_readback\": \"unavailable_with_current_firmware\",\n";
    out << "    \"spectral_orientation\": \""
        << (cfg.nyquist_zone == 2
                ? "preserved_by_even_zone_up_negative_down_positive_requests"
                : "non_inverted_odd_zone_sign_convention")
        << "\",\n";
    out << "    \"raw_register_readback\": {\n";
    out << "      \"enabled\": " << (cfg.verify_rfdc_readback ? "true" : "false") << ",\n";
    out << "      \"performed\": " << (record.rfdc_readback_performed ? "true" : "false") << ",\n";
    out << "      \"passed\": " << (record.rfdc_readback_passed ? "true" : "false") << ",\n";
    out << "      \"error\": \"" << json_escape(record.rfdc_readback_error) << "\",\n";
    out << "      \"tiles_enabled_register\": \""
        << hex_value(record.rfdc_tiles_enabled, 8) << "\",\n";
    out << "      \"dac_datapath_register\": \""
        << hex_value(record.dac_datapath_register, 8) << "\",\n";
    out << "      \"dac_mixer_mode_register\": \""
        << hex_value(record.dac_mixer_mode_register, 8) << "\",\n";
    out << "      \"adc_mixer_mode_register\": \""
        << hex_value(record.adc_mixer_mode_register, 8) << "\",\n";
    out << "      \"adc_paired_mixer_mode_register\": \""
        << hex_value(record.adc_paired_mixer_mode_register, 8) << "\",\n";
    out << "      \"dac_nyquist_register\": \""
        << hex_value(record.dac_nyquist_register, 8) << "\",\n";
    out << "      \"adc_nyquist_register\": \""
        << hex_value(record.adc_nyquist_register, 8) << "\",\n";
    out << "      \"adc_paired_nyquist_register\": \""
        << hex_value(record.adc_paired_nyquist_register, 8) << "\",\n";
    out << "      \"adc_calibration_mode_register\": \""
        << hex_value(record.adc_calibration_mode_register, 8) << "\",\n";
    out << "      \"adc_calibration_mode\": \""
        << (record.rfdc_readback_performed
                ? adc_calibration_mode_name(record.adc_calibration_mode_register)
                : "not_read")
        << "\",\n";
    out << "      \"dac_nco_update_register\": \""
        << hex_value(record.dac_nco_update_register, 8) << "\",\n";
    out << "      \"dac_nco_event_source\": \""
        << (record.rfdc_readback_performed
                ? nco_event_source_name(record.dac_nco_update_register)
                : "not_read")
        << "\",\n";
    out << "      \"adc_nco_update_register\": \""
        << hex_value(record.adc_nco_update_register, 8) << "\",\n";
    out << "      \"adc_nco_event_source\": \""
        << (record.rfdc_readback_performed
                ? nco_event_source_name(record.adc_nco_update_register)
                : "not_read")
        << "\",\n";
    out << "      \"adc_paired_nco_update_register\": \""
        << hex_value(record.adc_paired_nco_update_register, 8) << "\",\n";
    out << "      \"adc_paired_nco_event_source\": \""
        << (record.rfdc_readback_performed
                ? nco_event_source_name(record.adc_paired_nco_update_register)
                : "not_read")
        << "\",\n";
    out << "      \"expected_dac_nco_word\": \""
        << hex_value(record.expected_dac_nco_word, 12) << "\",\n";
    out << "      \"actual_dac_nco_word\": \""
        << hex_value(record.dac_nco_word, 12) << "\",\n";
    out << "      \"expected_adc_nco_word\": \""
        << hex_value(record.expected_adc_nco_word, 12) << "\",\n";
    out << "      \"actual_adc_nco_word\": \""
        << hex_value(record.adc_nco_word, 12) << "\",\n";
    out << "      \"actual_adc_paired_nco_word\": \""
        << hex_value(record.adc_paired_nco_word, 12) << "\",\n";
    out << "      \"limitation\": \"proves programming-register values, not analog RF output or mixer update event\"\n";
    out << "    },\n";
    out << "    \"converter_config\": [\n";
    out << "      {\"freq_mhz\": " << cfg.dac_nco_request_mhz
        << ", \"effective_nco_mhz\": " << folded_nco_mhz(cfg.dac_nco_request_mhz, cfg.nyquist_zone)
        << ", \"type\": \"DAC\", \"tile\": 0, \"block\": 0},\n";
    out << "      {\"freq_mhz\": " << cfg.adc_nco_request_mhz
        << ", \"effective_nco_mhz\": " << folded_nco_mhz(cfg.adc_nco_request_mhz, cfg.nyquist_zone)
        << ", \"type\": \"ADC\", \"tile\": 2, \"block\": 0}\n";
    out << "    ]\n";
    out << "  },\n";
    out << "  \"phy\": {\n";
    out << "    \"rx_split\": \"" << split_name(cfg.rx_split) << "\",\n";
    out << "    \"tx_split\": \"" << split_name(cfg.tx_split) << "\",\n";
    out << "    \"modulation\": \"" << modulation_name(cfg.mod_order) << "\",\n";
    out << "    \"mod_order\": " << static_cast<int>(cfg.mod_order) << ",\n";
    out << "    \"code_rate\": \"" << cfg.code_rate_x1024 << "/1024\",\n";
    out << "    \"code_rate_x1024\": " << cfg.code_rate_x1024 << ",\n";
    out << "    \"legacy_rate_cli_used\": "
        << (cfg.legacy_rate_option_used ? "true" : "false") << ",\n";
    out << "    \"rate\": " << std::setprecision(12)
        << static_cast<double>(cfg.code_rate_x1024) / 1024.0 << ",\n";
    out << "    \"rate_x1024\": " << cfg.code_rate_x1024 << ",\n";
    out << "    \"legacy_rate_fields_deprecated\": true,\n";
    out << "    \"n_re\": " << cfg.n_re << ",\n";
    out << "    \"bandwidth_mode\": \"" << bandwidth_name(cfg.bandwidth_mode) << "\",\n";
    out << "    \"tx_ifs\": " << cfg.tx_ifs << ",\n";
    out << "    \"pl_configuration_readback\": {\n";
    out << "      \"performed\": "
        << (record.pl_readback_performed ? "true" : "false") << ",\n";
    out << "      \"passed\": "
        << (record.pl_readback_passed ? "true" : "false") << ",\n";
    out << "      \"error\": \""
        << json_escape(record.pl_readback_error) << "\",\n";
    out << "      \"registers\": ";
    write_register_readbacks(record.pl_registers, 6);
    out << "\n";
    out << "    },\n";
    out << "    \"ldpc_register_receipt\": {\n";
    out << "      \"performed\": "
        << (record.ldpc_register_receipt_performed ? "true" : "false")
        << ",\n";
    out << "      \"passed\": "
        << (record.ldpc_register_receipt_passed ? "true" : "false")
        << ",\n";
    out << "      \"started_local\": \""
        << json_escape(record.ldpc_register_receipt_started_local)
        << "\",\n";
    out << "      \"finished_local\": \""
        << json_escape(record.ldpc_register_receipt_finished_local)
        << "\",\n";
    out << "      \"error\": \""
        << json_escape(record.ldpc_register_receipt_error) << "\",\n";
    out << "      \"registers_per_verification\": 11,\n";
    out << "      \"semantics\": \"two independent readReg commands per "
           "address after each LDPC rewrite; register-bank receipt only\",\n";
    out << "      \"limitation\": \"proves the desired stable AXI-Lite "
           "state at read time; an identical prior value cannot acknowledge "
           "which write established it, and this does not prove decoder "
           "consumption at a packet boundary\",\n";
    out << "      \"registers\": [";
    if (!record.ldpc_register_receipts.empty()) out << "\n";
    for (size_t index = 0;
         index < record.ldpc_register_receipts.size(); ++index) {
        const auto& receipt = record.ldpc_register_receipts[index];
        out << "        {\"verification_index\": "
            << receipt.verification_index << ", \"phase\": \""
            << json_escape(receipt.phase) << "\", \"index\": "
            << receipt.index << ", \"address\": \""
            << hex_value(receipt.address, 8) << "\", \"expected\": \""
            << hex_value(receipt.expected, 8) << "\", \"read1\": \""
            << hex_value(receipt.read1, 8)
            << "\", \"read1_monotonic_timestamp_ns\": "
            << receipt.read1_monotonic_timestamp_ns
            << ", \"read1_completed\": "
            << (receipt.read1_completed ? "true" : "false")
            << ", \"read2\": \"" << hex_value(receipt.read2, 8)
            << "\", \"read2_monotonic_timestamp_ns\": "
            << receipt.read2_monotonic_timestamp_ns
            << ", \"read2_completed\": "
            << (receipt.read2_completed ? "true" : "false")
            << ", \"stable\": " << (receipt.stable ? "true" : "false")
            << ", \"match\": " << (receipt.match ? "true" : "false")
            << ", \"error\": \"" << json_escape(receipt.error)
            << "\"}";
        if (index + 1U != record.ldpc_register_receipts.size()) out << ",";
        out << "\n";
    }
    if (!record.ldpc_register_receipts.empty()) out << "      ";
    out << "]\n";
    out << "    },\n";
    out << "    \"ssb_lbm_readback\": {\n";
    out << "      \"performed\": "
        << (record.ssb_lbm_readback_performed ? "true" : "false") << ",\n";
    out << "      \"passed\": "
        << (record.ssb_lbm_readback_passed ? "true" : "false") << ",\n";
    out << "      \"error\": \""
        << json_escape(record.ssb_lbm_readback_error) << "\",\n";
    out << "      \"registers\": ";
    write_register_readbacks(record.ssb_lbm_registers, 6);
    out << "\n";
    out << "    },\n";
    out << "    \"ldpc_handshake_observability\": {\n";
    out << "      \"requested\": "
        << (cfg.require_ldpc_handshake_observability ? "true" : "false")
        << ",\n";
    out << "      \"available\": "
        << (record.ldpc_handshake_observability_preflight_passed
                ? "true"
                : "false")
        << ",\n";
    out << "      \"unavailable_reason\": \""
        << (record.ldpc_handshake_observability_preflight_passed
                ? ""
                : (cfg.require_ldpc_handshake_observability
                       ? (record.ldpc_handshake_observability_preflight_performed
                              ? record.ldpc_handshake_observability_preflight_error
                              : "not performed (dry-run or no hardware phase)")
                       : "not requested"))
        << "\",\n";
    out << "      \"preflight\": {\"performed\": "
        << (record.ldpc_handshake_observability_preflight_performed
                ? "true"
                : "false")
        << ", \"passed\": "
        << (record.ldpc_handshake_observability_preflight_passed
                ? "true"
                : "false")
        << ", \"magic_and_flags\": \""
        << hex_value(record.ldpc_handshake_observability_magic_and_flags, 8)
        << "\", \"error\": \""
        << json_escape(record.ldpc_handshake_observability_preflight_error)
        << "\"},\n";
    out << "      \"register_map\": {\"magic_and_flags\": \""
        << hex_value(RX_LDCP_DECODER_ADDR +
                         RX_LDPC_OBSERVABILITY_MAGIC_OFFSET,
                     8)
        << "\", \"accepted_beats\": \""
        << hex_value(RX_LDCP_DECODER_ADDR +
                         RX_LDPC_ACCEPTED_COUNT_OFFSET,
                     8)
        << "\", \"stalled_cycles\": \""
        << hex_value(RX_LDCP_DECODER_ADDR +
                         RX_LDPC_STALLED_COUNT_OFFSET,
                     8)
        << "\", \"lastin_snapshot\": \""
        << hex_value(RX_LDCP_DECODER_ADDR +
                         RX_LDPC_LASTIN_SNAPSHOT_OFFSET,
                     8)
        << "\"},\n";
    out << "      \"counter_scope\": \"reset by each RX trigger\",\n";
    out << "      \"zero_value_semantics\": \"literal all-zero accepted SD-FEC payload bytes; not asserted to be artificial substitution without a FIFO-carried provenance tag\",\n";
    out << "      \"snapshots\": [";
    if (!record.ldpc_handshake_snapshots.empty()) out << "\n";
    for (size_t index = 0;
         index < record.ldpc_handshake_snapshots.size(); ++index) {
        const auto& snapshot = record.ldpc_handshake_snapshots[index];
        out << "        {\"packet_index\": " << snapshot.packet_index
            << ", \"performed\": "
            << (snapshot.performed ? "true" : "false")
            << ", \"magic_and_flags\": \""
            << hex_value(snapshot.magic_and_flags, 8)
            << "\""
            << ", \"accepted_beats\": " << snapshot.accepted_beats
            << ", \"stalled_cycles\": " << snapshot.stalled_cycles
            << ", \"lastin_snapshot\": \""
            << hex_value(snapshot.lastin_snapshot, 8)
            << "\", \"code_blocks\": [";
        for (size_t cb = 0; cb < snapshot.cb_input.size(); ++cb) {
            const uint32_t input_word = snapshot.cb_input.at(cb);
            out << "{\"index\": " << cb
                << ", \"input_raw\": \"" << hex_value(input_word, 8)
                << "\", \"accepted_bytes\": " << (input_word & 0xFFFFU)
                << ", \"tlast_count\": " << ((input_word >> 24U) & 0xFFU)
                << ", \"zero_value_accepted_bytes\": "
                << (snapshot.cb_zero_value_bytes.at(cb) & 0xFFFFU)
                << "}";
            if (cb + 1U != snapshot.cb_input.size()) out << ", ";
        }
        out << "]"
            << ", \"error\": \"" << json_escape(snapshot.error)
            << "\"}";
        if (index + 1U != record.ldpc_handshake_snapshots.size()) {
            out << ",";
        }
        out << "\n";
    }
    if (!record.ldpc_handshake_snapshots.empty()) out << "      ";
    out << "]\n";
    out << "    }\n";
    out << "  },\n";
    out << "  \"streaming\": {\n";
    out << "    \"udp_rx_mss\": " << cfg.udp_rx_mss << ",\n";
    out << "    \"udp_rx_ifg\": " << cfg.udp_rx_ifg << ",\n";
    out << "    \"radio_tx_mss\": " << cfg.radio_tx_mss << ",\n";
    out << "    \"radio_tx_ifg\": " << cfg.radio_tx_ifg << ",\n";
    out << "    \"inter_packet_us\": " << cfg.inter_packet_us << ",\n";
    out << "    \"stale_udp_queue_preflight\": {\n";
    out << "      \"performed\": "
        << (record.stale_udp_queue_preflight_performed ? "true" : "false")
        << ",\n";
    out << "      \"passed\": "
        << (record.stale_udp_queue_preflight_passed ? "true" : "false")
        << ",\n";
    out << "      \"error\": \""
        << json_escape(record.stale_udp_queue_preflight_error) << "\",\n";
    out << "      \"prebind_monotonic_timestamp_ns\": "
        << record.stale_udp_queue_preflight_monotonic_timestamp_ns
        << ",\n";
    out << "      \"prebind_proc_check_passed\": "
        << (record.stale_udp_prebind_check_passed ? "true" : "false")
        << ",\n";
    out << "      \"prebind_port\": "
        << record.stale_udp_queue_preflight_port << ",\n";
    out << "      \"prebind_queued_bytes\": "
        << record.stale_udp_queue_preflight_bytes << ",\n";
    out << "      \"bound_drain_performed\": "
        << (record.stale_udp_bound_drain_performed ? "true" : "false")
        << ",\n";
    out << "      \"bound_drain_monotonic_timestamp_ns\": "
        << record.stale_udp_bound_drain_monotonic_timestamp_ns << ",\n";
    out << "      \"data\": {\"port\": " << UDP_DATA_PORT
        << ", \"drained_datagrams\": "
        << record.stale_udp_data_drained_datagrams
        << ", \"drained_bytes\": " << record.stale_udp_data_drained_bytes
        << "},\n";
    out << "      \"metadata\": {\"port\": " << UDP_METADATA_PORT
        << ", \"drained_datagrams\": "
        << record.stale_udp_metadata_drained_datagrams
        << ", \"drained_bytes\": "
        << record.stale_udp_metadata_drained_bytes << "},\n";
    out << "      \"control_socket_drained\": false,\n";
    out << "      \"nonzero_drain_action\": \"discard stale datagrams, "
           "record evidence, and fail before any TX/RX trigger\"\n";
    out << "    },\n";
    out << "    \"transport_instrumentation\": {\n";
    out << "      \"enabled\": true,\n";
    out << "      \"receiver\": \"recvmsg(MSG_TRUNC)\",\n";
    out << "      \"fragment_policy\": \"exact ordered datagram lengths derived from rx_bytes and udp_rx_mss\",\n";
    const uint64_t transport_expected_bytes =
        cfg.expected_rx_bytes_per_packet != 0
            ? cfg.expected_rx_bytes_per_packet
            : record.rx_bytes_per_packet;
    const uint64_t expected_datagram_count =
        cfg.udp_rx_mss == 0
            ? 0
            : (transport_expected_bytes + cfg.udp_rx_mss - 1) /
                cfg.udp_rx_mss;
    out << "      \"expected_datagram_count\": "
        << expected_datagram_count << ",\n";
    out << "      \"expected_fragment_lengths\": [";
    for (uint64_t i = 0; i < expected_datagram_count; ++i) {
        if (i) out << ", ";
        const uint64_t offset = i * cfg.udp_rx_mss;
        out << std::min<uint64_t>(
            cfg.udp_rx_mss, transport_expected_bytes - offset);
    }
    out << "],\n";
    out << "      \"partial_timeout_action\": \"abort run and mark socket desynchronized\",\n";
    out << "      \"socket_overflow_source\": \"SO_RXQ_OVFL ancillary counter\",\n";
    out << "      \"network_interface\": \""
        << json_escape(record.network_interface) << "\",\n";
    out << "      \"nic_start\": ";
    write_nic_snapshot(record.nic_start, 6);
    out << ",\n";
    out << "      \"nic_end\": ";
    write_nic_snapshot(record.nic_end, 6);
    out << "\n";
    if (record.atomic_output) {
        out << "    },\n";
        out << "    \"network_preflight\": {\n";
        out << "      \"performed\": "
            << (record.network_preflight_performed ? "true" : "false")
            << ",\n";
        out << "      \"passed\": "
            << (record.network_preflight_passed ? "true" : "false")
            << ",\n";
        out << "      \"error\": \""
            << json_escape(record.network_preflight_error) << "\",\n";
        out << "      \"mtu\": " << record.network_mtu << ",\n";
        out << "      \"rmem_default\": " << record.rmem_default << ",\n";
        out << "      \"rmem_max\": " << record.rmem_max << ",\n";
        out << "      \"wmem_default\": " << record.wmem_default << ",\n";
        out << "      \"wmem_max\": " << record.wmem_max << ",\n";
        out << "      \"probe_socket_rcvbuf\": "
            << record.probe_socket_rcvbuf << ",\n";
        out << "      \"stale_udp_rx_queue_bytes\": "
            << record.stale_udp_rx_queue_bytes << "\n";
        out << "    }\n";
    } else {
        out << "    }\n";
    }
    out << "  },\n";
    out << "  \"metadata_flags\": {\n";
    out << "    \"channel_estimation\": " << (cfg.ce_enable ? "true" : "false") << ",\n";
    out << "    \"energy\": " << (cfg.energy_enable ? "true" : "false") << ",\n";
    out << "    \"cfo\": " << (cfg.cfo_enable ? "true" : "false") << ",\n";
    out << "    \"pre_ce_grid\": " << (cfg.pre_ce_enable ? "true" : "false") << "\n";
    out << "  },\n";
    out << "  \"pre_ce_debug\": {\n";
    out << "    \"semantics\": \"cumulative_since_packetizer_reset; passive counters and sticky flags only\",\n";
    out << "    \"status0_address\": \""
        << hex_value(kPacketizerStatus0Address, 8) << "\",\n";
    out << "    \"snapshots\": [";
    if (!record.pre_ce_debug_status.empty()) out << "\n";
    for (size_t index = 0; index < record.pre_ce_debug_status.size(); ++index) {
        const PreCeDebugStatus& status = record.pre_ce_debug_status[index];
        out << "      {\"phase\": \"" << json_escape(status.phase)
            << "\", \"packet_index_zero_based\": ";
        if (status.packet_index < 0) {
            out << "null";
        } else {
            out << status.packet_index;
        }
        out << ", \"attempted\": " << (status.attempted ? "true" : "false")
            << ", \"stable\": " << (status.stable ? "true" : "false")
            << ", \"error\": \"" << json_escape(status.error)
            << "\", \"raw\": \"" << hex_value(status.raw, 8)
            << "\", \"valid_beat_count\": " << status.valid_beat_count
            << ", \"valid_last_count\": " << status.valid_last_count
            << ", \"valid_count_saturated\": "
            << (status.valid_count_saturated ? "true" : "false")
            << ", \"fifo_valid_seen\": "
            << (status.fifo_valid_seen ? "true" : "false")
            << ", \"fifo_last_seen\": "
            << (status.fifo_last_seen ? "true" : "false")
            << ", \"packetizer_start_seen\": "
            << (status.packetizer_start_seen ? "true" : "false")
            << ", \"packetizer_state\": " << status.packetizer_state
            << ", \"metadata_transfer_seen\": "
            << (status.metadata_transfer_seen ? "true" : "false")
            << ", \"metadata_tlast_seen\": "
            << (status.metadata_tlast_seen ? "true" : "false")
            << ", \"pre_ce_requested_seen\": "
            << (status.pre_ce_requested_seen ? "true" : "false")
            << ", \"packetizer_enable_seen\": "
            << (status.packetizer_enable_seen ? "true" : "false")
            << ", \"fifo_read_seen\": "
            << (status.fifo_read_seen ? "true" : "false") << "}";
        if (index + 1U != record.pre_ce_debug_status.size()) out << ",";
        out << "\n";
    }
    if (!record.pre_ce_debug_status.empty()) out << "    ";
    out << "]\n";
    out << "  },\n";
    out << "  \"capture\": {\n";
    out << "    \"status\": \"" << json_escape(record.capture_status) << "\",\n";
    out << "    \"error\": \"" << json_escape(record.error_message) << "\",\n";
    out << "    \"requested_packets\": " << cfg.packets << ",\n";
    out << "    \"require_all_packets\": " << (cfg.require_all_packets ? "true" : "false") << ",\n";
    out << "    \"warmup_packets\": " << cfg.warmup_packets << ",\n";
    out << "    \"direct_loopback_order\": "
        << (cfg.direct_loopback_order ? "true" : "false") << ",\n";
    out << "    \"source_faithful_2p4_order\": "
        << (cfg.source_faithful_2p4_order ? "true" : "false") << ",\n";
    out << "    \"rx_visible_startup_packets_requested\": "
        << cfg.rx_visible_startup_packets << ",\n";
    out << "    \"rearm_before_startup_acquisition\": "
        << (cfg.rearm_before_startup_acquisition ? "true" : "false")
        << ",\n";
    out << "    \"startup_acquisitions_received\": "
        << record.startup_acquisitions_received << ",\n";
    out << "    \"startup_acquisition_failures\": "
        << record.startup_acquisition_failures << ",\n";
    out << "    \"startup_discarded_bytes\": "
        << record.startup_discarded_bytes << ",\n";
    out << "    \"rearm_rx_per_packet\": "
        << (cfg.rearm_rx_per_packet ? "true" : "false") << ",\n";
    out << "    \"rearm_before_first_packet\": "
        << (cfg.rearm_before_first_packet ? "true" : "false") << ",\n";
    out << "    \"reinit_platform_per_packet\": "
        << (cfg.reinit_platform_per_packet ? "true" : "false") << ",\n";
    out << "    \"reconfigure_radio_per_packet\": "
        << (cfg.reconfigure_radio_per_packet ? "true" : "false") << ",\n";
    out << "    \"reconfigure_digital_per_packet\": "
        << (cfg.reconfigure_digital_per_packet ? "true" : "false") << ",\n";
    out << "    \"rx_rearm_us\": " << cfg.rx_rearm_us << ",\n";
    out << "    \"ssb_post_load_settle_ms\": "
        << cfg.ssb_post_load_settle_ms << ",\n";
    out << "    \"initial_rx_settle_us\": " << cfg.initial_rx_settle_us << ",\n";
    out << "    \"arm_rx_before_tx\": "
        << (cfg.arm_rx_before_tx ? "true" : "false") << ",\n";
    out << "    \"rx_prearm_settle_us\": "
        << cfg.rx_prearm_settle_us << ",\n";
    out << "    \"inter_packet_us\": " << cfg.inter_packet_us << ",\n";
    out << "    \"transmitted_waveforms\": " << record.transmitted_waveforms << ",\n";
    if (record.atomic_output) {
        out << "    \"priming_received\": " << record.priming_received
            << ",\n";
        if (record.planned_transition == 1) {
            out << "    \"transition_received\": "
                << record.transition_received << ",\n";
        }
    }
    out << "    \"received_packets\": " << record.received_packets << ",\n";
    out << "    \"receive_failures\": " << record.receive_failures << ",\n";
    out << "    \"transport_desynchronizations\": "
        << record.transport_desynchronizations << ",\n";
    out << "    \"valid_channel_estimation_packets\": "
        << record.valid_channel_estimation_packets << ",\n";
    out << "    \"valid_pre_ce_grid_packets\": "
        << record.valid_pre_ce_grid_packets << ",\n";
    out << "    \"expected_rx_bytes_per_packet\": "
        << cfg.expected_rx_bytes_per_packet << ",\n";
    out << "    \"rx_bytes_per_packet\": " << record.rx_bytes_per_packet << ",\n";
    out << "    \"channel_estimation_bytes_per_packet\": " << record.channel_estimation_bytes_per_packet << ",\n";
    out << "    \"pre_ce_grid_bytes_per_packet\": "
        << record.pre_ce_grid_bytes_per_packet << ",\n";
    out << "    \"raw_packet_dtype\": \"uint8\",\n";
    out << "    \"recommended_complex_view\": \"split-dependent int16/uint16; see post_processing/helix_post_process.py\"\n";
    out << "  },\n";
    out << "  \"waveforms\": {\n";
    if (record.atomic_output) {
        out << "    \"sequence_manifest\": \""
            << json_escape(record.sequence_manifest_path) << "\",\n";
        out << "    \"sequence_manifest_sha256\": \""
            << json_escape(record.actual_sequence_manifest_sha256)
            << "\",\n";
    }
    out << "    \"tx_data_root\": \"" << json_escape(cfg.tx_data_root) << "\",\n";
    out << "    \"waveform_profile\": \""
        << json_escape(record.waveform_profile_path) << "\",\n";
    out << "    \"waveform_profile_id\": \""
        << json_escape(record.waveform_profile_id) << "\",\n";
    out << "    \"waveform_profile_validation_status\": \""
        << json_escape(record.waveform_profile_validation_status)
        << "\",\n";
    out << "    \"waveform_profile_validation_report\": \""
        << json_escape(record.waveform_profile_validation_report)
        << "\",\n";
    out << "    \"ssb_waveform\": \"" << json_escape(record.ssb_waveform) << "\",\n";
    out << "    \"ssb_source_file_bytes\": " << record.ssb_source_file_bytes << ",\n";
    out << "    \"ssb_sample_count\": " << record.ssb_sample_count << ",\n";
    out << "    \"ssb_payload_bytes\": " << record.ssb_payload_bytes << ",\n";
    out << "    \"tx_waveform\": \"" << json_escape(record.tx_waveform) << "\",\n";
    out << "    \"tx_source_file_bytes\": " << record.tx_source_file_bytes << ",\n";
    out << "    \"tx_sample_count\": " << record.tx_sample_count << ",\n";
    out << "    \"tx_payload_bytes\": " << record.tx_payload_bytes << ",\n";
    out << "    \"mat_reference\": \""
        << json_escape(record.mat_reference_path) << "\",\n";
    out << "    \"mat_reference_file_bytes\": "
        << record.mat_reference_file_bytes << ",\n";
    out << "    \"host_analyzer\": \""
        << json_escape(record.host_analyzer_path) << "\",\n";
    out << "    \"host_analyzer_file_bytes\": "
        << record.host_analyzer_file_bytes << "\n";
    out << "  },\n";
    out << "  \"files\": {\n";
    out << "    \"log\": \""
        << json_escape(published_relative_to_cwd(record, record.log_path))
        << "\",\n";
    out << "    \"executed_command\": \""
        << json_escape(published_relative_to_cwd(
               record, record.executed_command_path))
        << "\",\n";
    if (record.atomic_output) {
        out << "    \"receive_manifest\": \""
            << json_escape(published_relative_to_cwd(
                   record, record.receive_manifest_path))
            << "\",\n";
    }
    out << "    \"packets\": ";
    write_string_array(record.packet_files);
    out << ",\n";
    out << "    \"channel_estimation\": ";
    write_string_array(record.channel_estimation_files);
    out << ",\n";
    out << "    \"pre_ce_grid\": ";
    write_string_array(record.pre_ce_grid_files);
    out << ",\n";
    out << "    \"transport_diagnostics\": ";
    write_string_array(record.transport_files);
    out << "\n";
    out << "  },\n";
    out << "  \"measurements\": {\n";
    out << "    \"signal_power\": ";
    write_double_array(record.signal_power);
    out << ",\n";
    out << "    \"noise_power\": ";
    write_double_array(record.noise_power);
    out << ",\n";
    out << "    \"cfo_hz\": ";
    write_double_array(record.cfo_hz);
    out << "\n";
    out << "  },\n";
    out << "  \"git\": {\n";
    out << "    \"commit\": \"" << json_escape(shell_capture("git rev-parse HEAD 2>/dev/null")) << "\",\n";
    out << "    \"status_short\": \"" << json_escape(shell_capture("git status --short 2>/dev/null")) << "\"\n";
    out << "  }\n";
    out << "}\n";
    out.flush();
    if (!out) {
        throw std::runtime_error("Failed while writing manifest: " +
                                 record.manifest_path.string());
    }
    out.close();
    if (!out) {
        throw std::runtime_error("Failed while closing temporary manifest: " +
                                 temporary_manifest.string());
    }
    std::error_code rename_error;
    fs::rename(temporary_manifest, record.manifest_path, rename_error);
    if (rename_error) {
        throw std::runtime_error("Could not atomically publish manifest " +
                                 record.manifest_path.string() + ": " +
                                 rename_error.message());
    }
}

RunRecord prepare_result_dirs(const RunnerConfig& cfg) {
    RunRecord record;
    record.started_local = timestamp_string();
    std::ostringstream base_name;
    base_name << record.started_local << "_" << cfg.experiment_name
              << "_rf" << static_cast<int>(std::lround(cfg.rf_center_mhz))
              << "_rx" << split_name(cfg.rx_split)
              << "_tx" << split_name(cfg.tx_split);
    std::string dir_name = base_name.str();
    for (char& c : dir_name) {
        if (!std::isalnum(static_cast<unsigned char>(c)) && c != '-' && c != '_') {
            c = '_';
        }
    }

    fs::create_directories(cfg.result_root);
    const fs::path base_path = fs::path(cfg.result_root) / dir_name;
    const bool sequence_mode = !cfg.tx_sequence_manifest_path.empty();
    for (int suffix = 0;; ++suffix) {
        fs::path candidate = base_path;
        if (suffix > 0) {
            std::ostringstream candidate_name;
            candidate_name << base_path.string() << "_" << std::setw(3)
                           << std::setfill('0') << suffix;
            candidate = candidate_name.str();
        }
        const fs::path partial = candidate.string() + ".partial";
        if (sequence_mode &&
            (fs::exists(candidate) || fs::exists(partial))) {
            continue;
        }
        std::error_code ec;
        const fs::path claimed = sequence_mode ? partial : candidate;
        if (fs::create_directory(claimed, ec)) {
            record.result_dir = claimed;
            record.final_result_dir = candidate;
            record.atomic_output = sequence_mode;
            break;
        }
        if (ec) {
            throw std::runtime_error("Could not claim result directory " +
                                     claimed.string() + ": " + ec.message());
        }
    }
    record.raw_dir = record.result_dir / "raw";
    record.metadata_dir = record.result_dir / "metadata";
    record.transport_dir = record.result_dir / "transport";
    record.log_path = record.result_dir / "run.log";
    record.manifest_path = record.result_dir / "manifest.json";
    record.receive_manifest_path =
        record.result_dir / "receive_manifest.json";
    record.executed_command_path =
        record.result_dir / "executed_command.txt";

    fs::create_directories(record.raw_dir);
    fs::create_directories(record.metadata_dir);
    fs::create_directories(record.transport_dir);
    return record;
}

std::string waveform_path(const RunnerConfig& cfg, uint8_t split) {
    fs::path relative = fs::path(get_waveform_filename(
        cfg.mod_order, cfg.n_re, cfg.code_rate_x1024, split)).relative_path();
    return (fs::path(cfg.tx_data_root) / relative).string();
}

uintmax_t validate_waveform_file(const fs::path& path, const std::string& label) {
    std::error_code ec;
    if (!fs::exists(path, ec) || ec) {
        throw std::runtime_error(label + " waveform does not exist: " + path.string());
    }
    if (!fs::is_regular_file(path, ec) || ec) {
        throw std::runtime_error(label + " waveform is not a regular file: " + path.string());
    }
    const uintmax_t bytes = fs::file_size(path, ec);
    if (ec || bytes == 0) {
        throw std::runtime_error(label + " waveform is empty or unreadable: " + path.string());
    }
    return bytes;
}

bool contains_parent_path_component(const fs::path& path) {
    return std::any_of(
        path.begin(), path.end(),
        [](const fs::path& component) { return component == ".."; });
}

fs::path resolve_sequence_reference_path(
    const fs::path& manifest_directory,
    const std::string& value,
    const std::string& label,
    bool allow_repo_relative_fallback) {
    if (value.empty()) {
        throw std::runtime_error(label + " path is empty");
    }
    fs::path path(value);
    if (path.is_relative()) {
        const fs::path manifest_relative =
            fs::absolute(manifest_directory / path).lexically_normal();
        if (fs::exists(manifest_relative) ||
            !allow_repo_relative_fallback) {
            return manifest_relative;
        }
        path = fs::current_path() / path;
    }
    return fs::absolute(path).lexically_normal();
}

fs::path resolve_sequence_entry_path(
    const fs::path& manifest_directory,
    const std::string& value,
    const std::string& label) {
    if (value.empty()) {
        throw std::runtime_error(label + " path is empty");
    }
    const fs::path relative(value);
    if (relative.is_absolute() || contains_parent_path_component(relative)) {
        throw std::runtime_error(
            label +
            " path must be manifest-relative and contain no '..' component");
    }
    const fs::path base = fs::absolute(manifest_directory).lexically_normal();
    const fs::path resolved = fs::absolute(base / relative).lexically_normal();
    std::error_code ec;
    const fs::path check = fs::relative(resolved, base, ec);
    if (ec || check.empty() || check == ".." ||
        check.string().rfind("../", 0) == 0) {
        throw std::runtime_error(
            label + " path escapes the sequence manifest directory");
    }
    return resolved;
}

SequenceArtifact parse_sequence_artifact(
    const boost::property_tree::ptree& node,
    const fs::path& manifest_directory,
    const std::string& label,
    uintmax_t required_size,
    bool decode_int16) {
    SequenceArtifact artifact;
    artifact.path = resolve_sequence_entry_path(
        manifest_directory, node.get<std::string>("path"), label);
    artifact.expected_sha256 = normalized_sha256(
        node.get<std::string>("sha256"), label + " SHA-256");
    artifact.expected_size_bytes = node.get<uintmax_t>("size_bytes");
    if (artifact.expected_size_bytes != required_size) {
        throw std::runtime_error(
            label + " manifest size must be " +
            std::to_string(required_size) + " bytes");
    }
    artifact.actual_size_bytes = validate_waveform_file(artifact.path, label);
    std::error_code canonical_error;
    const fs::path canonical_base =
        fs::weakly_canonical(manifest_directory, canonical_error);
    if (canonical_error) {
        throw std::runtime_error(
            "Could not canonicalize P0 sequence directory: " +
            canonical_error.message());
    }
    const fs::path canonical_artifact =
        fs::weakly_canonical(artifact.path, canonical_error);
    if (canonical_error) {
        throw std::runtime_error(
            "Could not canonicalize " + label + ": " +
            canonical_error.message());
    }
    const fs::path canonical_relative =
        fs::relative(canonical_artifact, canonical_base, canonical_error);
    if (canonical_error || canonical_relative.empty() ||
        canonical_relative == ".." ||
        canonical_relative.string().rfind("../", 0) == 0) {
        throw std::runtime_error(
            label + " resolves outside the sequence manifest directory");
    }
    artifact.path = canonical_artifact;
    if (artifact.actual_size_bytes != artifact.expected_size_bytes) {
        throw std::runtime_error(
            label + " size mismatch: manifest=" +
            std::to_string(artifact.expected_size_bytes) + ", file=" +
            std::to_string(artifact.actual_size_bytes));
    }
    artifact.actual_sha256 = sha256_file(artifact.path);
    if (artifact.actual_sha256 != artifact.expected_sha256) {
        throw std::runtime_error(label + " SHA-256 mismatch");
    }
    artifact.bytes = read_binary_file_exact(
        artifact.path, artifact.expected_size_bytes, label);
    if (decode_int16) {
        artifact.int16_samples = decode_little_endian_int16(
            artifact.bytes, label);
    }
    return artifact;
}

SequencePlan resolve_and_validate_sequence(const RunnerConfig& cfg,
                                           RunRecord& record) {
    SequencePlan plan;
    plan.manifest_path = fs::absolute(cfg.tx_sequence_manifest_path)
                             .lexically_normal();
    validate_waveform_file(plan.manifest_path, "P0 sequence manifest");
    plan.expected_manifest_sha256 = cfg.tx_sequence_manifest_sha256;
    plan.actual_manifest_sha256 = sha256_file(plan.manifest_path);
    if (plan.actual_manifest_sha256 != plan.expected_manifest_sha256) {
        throw std::runtime_error("P0 sequence manifest SHA-256 mismatch");
    }

    boost::property_tree::ptree manifest;
    boost::property_tree::read_json(plan.manifest_path.string(), manifest);
    if (manifest.get<int>("schema_version") != 1) {
        throw std::runtime_error(
            "Unsupported P0 sequence manifest schema_version");
    }
    const fs::path manifest_directory = plan.manifest_path.parent_path();
    const auto& profile = manifest.get_child("profile");
    plan.profile_path = resolve_sequence_reference_path(
        manifest_directory, profile.get<std::string>("path"),
        "P0 immutable profile", true);
    plan.expected_profile_sha256 = normalized_sha256(
        profile.get<std::string>("sha256"), "P0 profile SHA-256");
    validate_waveform_file(plan.profile_path, "P0 immutable profile");
    plan.actual_profile_sha256 = sha256_file(plan.profile_path);
    if (plan.actual_profile_sha256 != plan.expected_profile_sha256) {
        throw std::runtime_error("P0 immutable profile SHA-256 mismatch");
    }
    boost::property_tree::ptree immutable_profile;
    boost::property_tree::read_json(
        plan.profile_path.string(), immutable_profile);
    if (immutable_profile.get<int>("schema_version") != 1) {
        throw std::runtime_error(
            "Unsupported P0 immutable profile schema_version");
    }
    plan.profile_id = immutable_profile.get<std::string>("profile_id");
    if (plan.profile_id.empty()) {
        throw std::runtime_error("P0 immutable profile_id is empty");
    }
    auto require_profile = [&](bool mismatch, const std::string& field) {
        if (mismatch) {
            throw std::runtime_error(
                "P0 immutable profile contract mismatch at " + field);
        }
    };
    require_profile(
        immutable_profile.get<std::string>("phy.tx_split") != "SPLIT7_2x",
        "phy.tx_split");
    require_profile(
        immutable_profile.get<std::string>("phy.rx_split") != "SPLIT6",
        "phy.rx_split");
    require_profile(
        immutable_profile.get<int>("phy.rf_center_mhz") != 2400,
        "phy.rf_center_mhz");
    plan.xm655_path =
        immutable_profile.get<std::string>("phy.xm655_path");
    require_profile(plan.xm655_path != "MFB", "phy.xm655_path");
    std::vector<int> xm655_band_mhz;
    for (const auto& child : immutable_profile.get_child(
             "phy.xm655_nominal_band_mhz")) {
        xm655_band_mhz.push_back(child.second.get_value<int>());
    }
    require_profile(
        xm655_band_mhz.size() != 2U || xm655_band_mhz[0] != 1000 ||
            xm655_band_mhz[1] != 4000,
        "phy.xm655_nominal_band_mhz");
    plan.xm655_band_min_mhz = xm655_band_mhz[0];
    plan.xm655_band_max_mhz = xm655_band_mhz[1];
    plan.tx_port_label =
        immutable_profile.get<std::string>("phy.tx_port_label");
    plan.rx_port_label =
        immutable_profile.get<std::string>("phy.rx_port_label");
    plan.conducted_connection =
        immutable_profile.get<std::string>("phy.conducted_connection");
    require_profile(
        plan.tx_port_label != "MFB_DAC_01", "phy.tx_port_label");
    require_profile(
        plan.rx_port_label != "MFB_ADC_01", "phy.rx_port_label");
    require_profile(
        plan.conducted_connection !=
            "MFB_DAC_01 -> SMA cable -> 20 dB inline attenuator -> "
            "SMA cable -> MFB_ADC_01",
        "phy.conducted_connection");
    require_profile(
        immutable_profile.get<std::string>("phy.modulation") != "QPSK",
        "phy.modulation");
    require_profile(
        immutable_profile.get<int>("phy.n_re") != 145,
        "phy.n_re");
    require_profile(
        immutable_profile.get<int>("phy.code_rate_x1024") != 490,
        "phy.code_rate_x1024");
    require_profile(
        immutable_profile.get<std::string>("phy.bandwidth_mode") !=
            "BW_MODE_HIGH",
        "phy.bandwidth_mode");
    require_profile(
        immutable_profile.get<uintmax_t>(
            "phy.expected_rx6_capture_bytes") != 2904U,
        "phy.expected_rx6_capture_bytes");
    require_profile(
        immutable_profile.get<uintmax_t>(
            "protocol.transport_block_size_bytes") != 2688U,
        "protocol.transport_block_size_bytes");
    require_profile(
        immutable_profile.get<uintmax_t>(
            "quantization.tx7_2x_waveform_bytes") != 97440U,
        "quantization.tx7_2x_waveform_bytes");

    const auto& boot_node = immutable_profile.get_child("validated_boot");
    plan.validated_boot_path = resolve_sequence_reference_path(
        plan.profile_path.parent_path(), boot_node.get<std::string>("path"),
        "P0 validated local BOOT artifact", true);
    plan.expected_validated_boot_sha256 = normalized_sha256(
        boot_node.get<std::string>("sha256"),
        "P0 validated local BOOT SHA-256");
    validate_waveform_file(
        plan.validated_boot_path, "P0 validated local BOOT artifact");
    plan.actual_validated_boot_sha256 =
        sha256_file(plan.validated_boot_path);
    require_profile(
        plan.actual_validated_boot_sha256 !=
            plan.expected_validated_boot_sha256,
        "validated_boot.sha256/local_file");
    if (!cfg.boot_image_sha256.empty()) {
        require_profile(
            cfg.boot_image_sha256 != plan.expected_validated_boot_sha256,
            "validated_boot.sha256/--boot-image-sha256");
    }

    const auto& ssb_node = manifest.get_child("ssb");
    plan.ssb.path = resolve_sequence_reference_path(
        manifest_directory, ssb_node.get<std::string>("path"),
        "canonical SSB", true);
    plan.ssb.expected_sha256 = normalized_sha256(
        ssb_node.get<std::string>("sha256"), "canonical SSB SHA-256");
    plan.ssb.expected_size_bytes = ssb_node.get<uintmax_t>("size_bytes");
    plan.ssb.actual_size_bytes = validate_waveform_file(
        plan.ssb.path, "canonical SSB");
    if (plan.ssb.expected_size_bytes == 0U ||
        plan.ssb.actual_size_bytes != plan.ssb.expected_size_bytes) {
        throw std::runtime_error("canonical SSB size mismatch");
    }
    plan.ssb.actual_sha256 = sha256_file(plan.ssb.path);
    if (plan.ssb.actual_sha256 != plan.ssb.expected_sha256) {
        throw std::runtime_error("canonical SSB SHA-256 mismatch");
    }
    require_profile(
        normalized_sha256(
            immutable_profile.get<std::string>("canonical.ssb_sha256"),
            "profile canonical SSB SHA-256") !=
            plan.ssb.expected_sha256,
        "canonical.ssb_sha256/manifest.ssb.sha256");
    require_profile(
        immutable_profile.get<uintmax_t>("canonical.ssb_size_bytes") !=
            plan.ssb.expected_size_bytes,
        "canonical.ssb_size_bytes/manifest.ssb.size_bytes");
    plan.ssb.int16_samples = load_waveform_from_file(plan.ssb.path.string());
    if (plan.ssb.int16_samples.empty()) {
        throw std::runtime_error("canonical ASCII int16 SSB parsed as empty");
    }

    const auto diagnostic_node = manifest.get_child_optional("diagnostic");
    if (diagnostic_node) {
        const std::string kind =
            diagnostic_node->get<std::string>("kind", "");
        if (kind != SequencePlan::kTransitionDiagnosticKind) {
            throw std::runtime_error(
                "Unsupported P0 sequence diagnostic kind: " + kind);
        }
        plan.variant = kind;
        plan.planned_transition = 1;
        const auto& planned = manifest.get_child("planned");
        if (planned.get<int>("priming") != 1 ||
            planned.get<int>("transition") != 1 ||
            planned.get<int>("measured") != 5 ||
            planned.get<int>("transmitted_waveforms") != 7) {
            throw std::runtime_error(
                "P0 transition diagnostic planned counts must be exactly "
                "1 priming + 1 transition + 5 measured / 7 TX");
        }
    }

    const auto& entry_nodes = manifest.get_child("entries");
    size_t entry_position = 0;
    for (const auto& child : entry_nodes) {
        const auto& node = child.second;
        SequenceEntry entry;
        entry.role = node.get<std::string>("role");
        const auto packet_index_text =
            node.get_optional<std::string>("packet_index");
        const auto source_chunk_index_text =
            node.get_optional<std::string>("source_chunk_index");
        const auto sequence_position_text =
            node.get_optional<std::string>("sequence_position");
        if (sequence_position_text) {
            size_t parsed = 0;
            int declared_position = -1;
            try {
                declared_position =
                    std::stoi(*sequence_position_text, &parsed);
            } catch (const std::exception&) {
                throw std::runtime_error(
                    "P0 sequence_position is not an integer");
            }
            if (parsed != sequence_position_text->size() ||
                declared_position != static_cast<int>(entry_position)) {
                throw std::runtime_error(
                    "P0 sequence_position does not match entry order");
            }
        }
        if (entry_position == 0U) {
            if (entry.role != "priming") {
                throw std::runtime_error(
                    "P0 sequence entry 0 must be the unique priming entry");
            }
            if (packet_index_text && !packet_index_text->empty() &&
                *packet_index_text != "null") {
                throw std::runtime_error(
                    "P0 priming packet_index must be null or absent");
            }
            entry.packet_index = -1;
            entry.capture_name = "Priming.bin";
        } else if (plan.has_transition() && entry_position == 1U) {
            if (entry.role != "transition") {
                throw std::runtime_error(
                    "P0 transition diagnostic entry 1 must have role transition");
            }
            if (packet_index_text && !packet_index_text->empty() &&
                *packet_index_text != "null") {
                throw std::runtime_error(
                    "P0 transition packet_index must be null or absent");
            }
            if (!source_chunk_index_text) {
                throw std::runtime_error(
                    "P0 transition source_chunk_index must be 2");
            }
            try {
                size_t parsed = 0;
                entry.source_chunk_index =
                    std::stoi(*source_chunk_index_text, &parsed);
                if (parsed != source_chunk_index_text->size()) {
                    throw std::invalid_argument("trailing characters");
                }
            } catch (const std::exception&) {
                throw std::runtime_error(
                    "P0 transition source_chunk_index must be 2");
            }
            if (entry.source_chunk_index != 2) {
                throw std::runtime_error(
                    "P0 transition source_chunk_index must be 2");
            }
            entry.packet_index = -1;
            entry.capture_name = "Transition.bin";
        } else {
            if (entry.role != "measured" || !packet_index_text) {
                throw std::runtime_error(
                    "P0 measured entries must have role measured and an index");
            }
            try {
                size_t parsed = 0;
                entry.packet_index = std::stoi(*packet_index_text, &parsed);
                if (parsed != packet_index_text->size()) {
                    throw std::invalid_argument("trailing characters");
                }
            } catch (const std::exception&) {
                throw std::runtime_error(
                    "P0 measured packet_index is not an integer");
            }
            const int expected_index =
                static_cast<int>(entry_position -
                    (plan.has_transition() ? 2U : 1U));
            if (entry.packet_index != expected_index) {
                throw std::runtime_error(
                    "P0 measured packet indices must be contiguous 0..4");
            }
            entry.capture_name =
                "Packet_" + std::to_string(entry.packet_index) + ".bin";
        }
        if (entry.role != "transition" && source_chunk_index_text &&
            !source_chunk_index_text->empty() &&
            *source_chunk_index_text != "null") {
            throw std::runtime_error(
                "P0 source_chunk_index is reserved for the transition entry");
        }
        const auto declared_capture_name =
            node.get_optional<std::string>("capture_name");
        if (declared_capture_name &&
            *declared_capture_name != entry.capture_name) {
            throw std::runtime_error(
                "P0 capture_name does not match the fixed sequence layout");
        }
        if (entry.role == "transition" && !declared_capture_name) {
            throw std::runtime_error(
                "P0 transition capture_name must be Transition.bin");
        }
        entry.tb = parse_sequence_artifact(
            node.get_child("tb"), manifest_directory,
            "P0 " + entry.role + " TB", 2688U, false);
        entry.waveform = parse_sequence_artifact(
            node.get_child("waveform"), manifest_directory,
            "P0 " + entry.role + " TX7.2x waveform", 97440U, true);
        plan.entries.push_back(std::move(entry));
        ++entry_position;
    }
    if (plan.entries.size() != plan.expected_entry_count()) {
        throw std::runtime_error(
            plan.has_transition()
                ? "P0 transition diagnostic requires exactly 1 priming + "
                  "1 transition + 5 measured entries"
                : "P0 sequence manifest must contain exactly 1 priming and "
                  "5 measured entries");
    }

    std::set<std::string> core_tb_hashes;
    std::set<std::string> core_waveform_hashes;
    const SequenceEntry* transition_entry = nullptr;
    const SequenceEntry* measured_chunk2 = nullptr;
    for (const auto& entry : plan.entries) {
        if (entry.role == "transition") {
            transition_entry = &entry;
            continue;
        }
        core_tb_hashes.insert(entry.tb.actual_sha256);
        core_waveform_hashes.insert(entry.waveform.actual_sha256);
        if (entry.role == "measured" && entry.packet_index == 2) {
            measured_chunk2 = &entry;
        }
    }
    if (core_tb_hashes.size() != 6U ||
        core_waveform_hashes.size() != 6U) {
        throw std::runtime_error(
            "P0 priming and five measured waveform hashes must be unique; "
            "TB hashes must also be unique");
    }
    if (plan.has_transition()) {
        if (transition_entry == nullptr || measured_chunk2 == nullptr ||
            transition_entry->tb.actual_sha256 !=
                measured_chunk2->tb.actual_sha256 ||
            transition_entry->waveform.actual_sha256 !=
                measured_chunk2->waveform.actual_sha256 ||
            transition_entry->tb.bytes != measured_chunk2->tb.bytes ||
            transition_entry->waveform.bytes != measured_chunk2->waveform.bytes) {
            throw std::runtime_error(
                "P0 transition TB/waveform must exactly duplicate measured Chunk 2");
        }
    } else if (transition_entry != nullptr) {
        throw std::runtime_error(
            "P0 standard sequence cannot contain a transition entry");
    }

    record.sequence_validated = true;
    record.sequence_manifest_path = plan.manifest_path.string();
    record.actual_sequence_manifest_sha256 = plan.actual_manifest_sha256;
    record.sequence_profile_path = plan.profile_path.string();
    record.actual_sequence_profile_sha256 = plan.actual_profile_sha256;
    record.sequence_profile_id = plan.profile_id;
    record.sequence_xm655_path = plan.xm655_path;
    record.sequence_xm655_band_min_mhz = plan.xm655_band_min_mhz;
    record.sequence_xm655_band_max_mhz = plan.xm655_band_max_mhz;
    record.sequence_tx_port_label = plan.tx_port_label;
    record.sequence_rx_port_label = plan.rx_port_label;
    record.sequence_conducted_connection = plan.conducted_connection;
    record.sequence_validated_boot_path =
        plan.validated_boot_path.string();
    record.sequence_validated_boot_sha256 =
        plan.actual_validated_boot_sha256;
    record.sequence_variant = plan.variant;
    record.planned_transition = plan.planned_transition;
    record.ssb_waveform = plan.ssb.path.string();
    record.ssb_source_file_bytes = plan.ssb.actual_size_bytes;
    record.ssb_sample_count = plan.ssb.int16_samples.size();
    record.ssb_payload_bytes =
        plan.ssb.int16_samples.size() * sizeof(int16_t);
    record.actual_ssb_sha256 = plan.ssb.actual_sha256;
    record.waveform_profile_path = plan.profile_path.string();
    record.waveform_profile_id = plan.profile_id;
    record.actual_waveform_profile_sha256 = plan.actual_profile_sha256;
    record.waveform_profile_validation_status = "PASS_PINNED_P0";
    record.tx_waveform = plan.manifest_path.string();
    record.tx_source_file_bytes = plan.entries.size() * 97440U;
    record.tx_sample_count =
        plan.entries.size() * (97440U / sizeof(int16_t));
    record.tx_payload_bytes = record.tx_source_file_bytes;
    record.actual_runner_sha256 = sha256_file(cfg.runner_executable);
    if (!cfg.runner_sha256.empty() &&
        record.actual_runner_sha256 != cfg.runner_sha256) {
        throw std::runtime_error("Runner executable SHA-256 mismatch");
    }
    record.artifact_hashes_verified = true;
    record.planned_capture_names.clear();
    record.sequence_receives.clear();
    for (const auto& entry : plan.entries) {
        record.planned_capture_names.push_back(entry.capture_name);
        RunRecord::SequenceReceiveRecord receive;
        receive.role = entry.role;
        receive.packet_index = entry.packet_index;
        receive.source_chunk_index = entry.source_chunk_index;
        receive.capture_name = entry.capture_name;
        receive.expected_bytes = 2904U;
        record.sequence_receives.push_back(std::move(receive));
    }
    return plan;
}

fs::path resolve_profile_member_path(const fs::path& profile_path,
                                     const std::string& member_path,
                                     const std::string& label) {
    if (member_path.empty()) {
        throw std::runtime_error(label + " path is empty in waveform profile");
    }
    fs::path path(member_path);
    if (path.is_relative()) {
        path = profile_path.parent_path() / path;
    }
    std::error_code ec;
    const fs::path resolved = fs::weakly_canonical(path, ec);
    if (ec) {
        throw std::runtime_error(
            "Could not resolve " + label + " path " + path.string() +
            ": " + ec.message());
    }
    return resolved;
}

void resolve_and_validate_bw_low_profile(const RunnerConfig& cfg,
                                         RunRecord& record) {
    fs::path profile_path = fs::absolute(cfg.waveform_profile_path);
    std::error_code ec;
    profile_path = fs::weakly_canonical(profile_path, ec);
    if (ec || !fs::is_regular_file(profile_path)) {
        throw std::runtime_error(
            "BW_MODE_LOW waveform profile does not exist or is unreadable: " +
            cfg.waveform_profile_path);
    }

    record.waveform_profile_path = profile_path.string();
    record.actual_waveform_profile_sha256 = sha256_file(profile_path);
    if (!cfg.waveform_profile_sha256.empty() &&
        record.actual_waveform_profile_sha256 !=
            cfg.waveform_profile_sha256) {
        throw std::runtime_error(
            "Waveform profile SHA-256 mismatch: expected " +
            cfg.waveform_profile_sha256 + ", got " +
            record.actual_waveform_profile_sha256);
    }

    boost::property_tree::ptree profile;
    boost::property_tree::read_json(profile_path.string(), profile);
    if (profile.get<int>("schema_version") != 1) {
        throw std::runtime_error(
            "Unsupported BW_MODE_LOW waveform profile schema");
    }
    record.waveform_profile_id =
        profile.get<std::string>("profile_id");
    record.waveform_profile_validation_status =
        profile.get<std::string>("validation.status");
    if (record.waveform_profile_id.empty() ||
        record.waveform_profile_validation_status != "PASS_HOST_ONLY") {
        throw std::runtime_error(
            "BW_MODE_LOW profile is not marked PASS_HOST_ONLY");
    }
    if (profile.get<std::string>("hardware_validation_status") !=
        "NOT_RUN") {
        throw std::runtime_error(
            "New BW_MODE_LOW profile must not claim hardware validation");
    }
    const auto allowance = std::find_if(
        kBwLowProfileAllowList.begin(),
        kBwLowProfileAllowList.end(),
        [&](const BwLowProfileAllowance& candidate) {
            return record.waveform_profile_id == candidate.profile_id;
        });
    if (allowance == kBwLowProfileAllowList.end()) {
        throw std::runtime_error(
            "BW_MODE_LOW profile_id is not in the runner allow-list: " +
            record.waveform_profile_id);
    }
    if (record.actual_waveform_profile_sha256 !=
        allowance->profile_sha256) {
        throw std::runtime_error(
            "BW_MODE_LOW allow-listed profile file SHA-256 mismatch for " +
            record.waveform_profile_id);
    }
    if (cfg.rx_split != allowance->rx_split) {
        throw std::runtime_error(
            "BW_MODE_LOW allow-list entry " +
            record.waveform_profile_id + " requires RX split " +
            split_name(allowance->rx_split));
    }
    if (cfg.expected_rx_bytes_per_packet !=
        allowance->expected_rx_bytes) {
        throw std::runtime_error(
            "BW_MODE_LOW allow-list entry " +
            record.waveform_profile_id +
            " requires --expected-rx-bytes " +
            std::to_string(allowance->expected_rx_bytes));
    }
    if (allowance->require_metadata_disabled &&
        (cfg.ce_enable || cfg.energy_enable || cfg.cfo_enable)) {
        throw std::runtime_error(
            "The exact RX8 BW_MODE_LOW diagnostic profile requires "
            "CE/energy/CFO metadata disabled");
    }
    if (allowance->required_rf_environment != nullptr &&
        cfg.rf_environment != allowance->required_rf_environment) {
        throw std::runtime_error(
            "BW_MODE_LOW allow-list entry " +
            record.waveform_profile_id +
            " requires --rf-environment " +
            allowance->required_rf_environment);
    }
    if (cfg.preflight_only && !allowance->no_tx_preflight_allowed) {
        throw std::runtime_error(
            "BW_MODE_LOW allow-list entry " +
            record.waveform_profile_id +
            " does not authorize no-TX hardware preflight");
    }
    if (!cfg.dry_run && !cfg.preflight_only && !allowance->live_tx_allowed) {
        throw std::runtime_error(
            "BW_MODE_LOW allow-list entry " +
            record.waveform_profile_id +
            " is host-only and does not authorize live RF transmission");
    }

    auto require_string = [&](const std::string& key,
                              const std::string& expected) {
        const std::string actual = profile.get<std::string>(key);
        if (actual != expected) {
            throw std::runtime_error(
                "Waveform profile mismatch at " + key + ": expected " +
                expected + ", got " + actual);
        }
    };
    auto require_integer = [&](const std::string& key, int64_t expected) {
        const int64_t actual = profile.get<int64_t>(key);
        if (actual != expected) {
            throw std::runtime_error(
                "Waveform profile mismatch at " + key + ": expected " +
                std::to_string(expected) + ", got " +
                std::to_string(actual));
        }
    };
    auto require_double = [&](const std::string& key, double expected) {
        const double actual = profile.get<double>(key);
        if (std::fabs(actual - expected) > 1e-6) {
            std::ostringstream message;
            message << "Waveform profile mismatch at " << key
                    << ": expected " << expected << ", got " << actual;
            throw std::runtime_error(message.str());
        }
    };

    require_string("rf.profile", cfg.rf_profile);
    require_double("rf.center_frequency_mhz", cfg.rf_center_mhz);
    require_integer("rf.nyquist_api_value", cfg.nyquist_zone);
    require_string(
        "rf.nyquist_parity", cfg.nyquist_zone == 1 ? "odd" : "even");
    require_string("rf.xm655_path", cfg.xm655_path);
    const auto path_bounds = xm655_path_bounds_mhz(cfg);
    require_double("rf.path_min_mhz", path_bounds.first);
    require_double("rf.path_max_mhz", path_bounds.second);
    const double nominal_bandwidth = nominal_grid_bandwidth_mhz(cfg);
    const double nominal_lower_edge =
        static_cast<double>(cfg.rf_center_mhz) - nominal_bandwidth / 2.0;
    const double nominal_upper_edge =
        static_cast<double>(cfg.rf_center_mhz) + nominal_bandwidth / 2.0;
    require_double("rf.nominal_lower_edge_mhz", nominal_lower_edge);
    require_double("rf.nominal_upper_edge_mhz", nominal_upper_edge);
    require_string("phy.bandwidth_mode", bandwidth_name(cfg.bandwidth_mode));
    require_double("phy.subcarrier_spacing_khz", 30.0);
    require_string("phy.modulation", modulation_name(cfg.mod_order));
    require_integer("phy.n_re", cfg.n_re);
    require_integer(
        "phy.active_subcarriers", cfg.n_re * SUBCARRIERS_PER_RE);
    require_integer("phy.code_rate_x1024", cfg.code_rate_x1024);
    require_string("phy.tx_split", split_name(cfg.tx_split));
    require_string("phy.rx_split", split_name(cfg.rx_split));
    if (allowance->required_rf_environment != nullptr) {
        require_string(
            "rf.intended_environment",
            allowance->required_rf_environment);
        require_double("rf.rfdc_sample_rate_mhz", kRfdcSampleRateMhz);
        require_integer("rf.physical_nyquist_zone", 3);
        require_double("rf.dac_nco_request_mhz", cfg.dac_nco_request_mhz);
        require_double("rf.adc_nco_request_mhz", cfg.adc_nco_request_mhz);
        require_double(
            "rf.dac_effective_nco_mhz",
            folded_nco_mhz(cfg.dac_nco_request_mhz, cfg.nyquist_zone));
        require_double(
            "rf.adc_effective_nco_mhz",
            folded_nco_mhz(cfg.adc_nco_request_mhz, cfg.nyquist_zone));
        require_string(
            "rf.expected_dac_nco_word_hex",
            hex_value(expected_nco_word(
                cfg.dac_nco_request_mhz, cfg.nyquist_zone), 12));
        require_string(
            "rf.expected_adc_nco_word_hex",
            hex_value(expected_nco_word(
                cfg.adc_nco_request_mhz, cfg.nyquist_zone), 12));
        require_string(
            "parameter_campaign_status",
            "HOST_ONLY_NOT_HARDWARE_AUTHORIZED");
        if (profile.get<bool>("safety.live_rf_authorized")) {
            throw std::runtime_error(
                "Host-only BW_MODE_LOW profile must not claim live-RF authorization");
        }
    }
    const uint32_t profile_expected_rx_bytes =
        profile.get<uint32_t>("phy.expected_rx_bytes");
    if (profile_expected_rx_bytes != allowance->expected_rx_bytes) {
        throw std::runtime_error(
            "BW_MODE_LOW profile expected-byte field does not match its "
            "runner allow-list entry");
    }
    if (cfg.expected_rx_bytes_per_packet != profile_expected_rx_bytes) {
        throw std::runtime_error(
            "Waveform profile requires --expected-rx-bytes " +
            std::to_string(profile_expected_rx_bytes));
    }
    if (cfg.rx_split == SPLIT_7_2x) {
        require_integer("rx_grid_contract.active_subcarriers", 1740);
        require_integer("rx_grid_contract.symbols_per_slot", 14);
        require_integer("rx_grid_contract.complex_components", 2);
        require_integer("rx_grid_contract.bytes_per_component", 2);
        require_integer("rx_grid_contract.expected_bytes", 97440);
        require_integer("rx_grid_contract.udp_payload_bytes", 8192);
        require_integer("rx_grid_contract.expected_udp_datagrams", 12);
        require_integer("rx_grid_contract.full_udp_datagrams", 11);
        require_integer("rx_grid_contract.last_udp_datagram_bytes", 7328);
    }

    const fs::path validation_report_path = resolve_profile_member_path(
        profile_path,
        profile.get<std::string>("validation.report.path"),
        "MATLAB validation report");
    record.waveform_profile_validation_report =
        validation_report_path.string();
    record.waveform_profile_validation_report_sha256 =
        sha256_file(validation_report_path);
    const std::string expected_validation_report_sha256 =
        profile.get<std::string>("validation.report.sha256");
    if (record.waveform_profile_validation_report_sha256 !=
        expected_validation_report_sha256) {
        throw std::runtime_error(
            "BW_MODE_LOW host validation report SHA-256 mismatch");
    }

    boost::property_tree::ptree validation_report;
    boost::property_tree::read_json(
        validation_report_path.string(), validation_report);
    if (validation_report.get<int>("schema_version") != 1 ||
        validation_report.get<std::string>("profile_id") !=
            record.waveform_profile_id ||
        validation_report.get<std::string>("status") != "PASS" ||
        validation_report.get<bool>("hardware_tx_executed") ||
        validation_report.get<std::string>("rx_split") !=
            split_name(cfg.rx_split) ||
        validation_report.get<uint32_t>("expected_rx_bytes") !=
            allowance->expected_rx_bytes) {
        throw std::runtime_error(
            "BW_MODE_LOW validation report is not a host-only PASS "
            "for the selected profile");
    }
    auto require_report_string = [&](const std::string& key,
                                     const std::string& expected) {
        const std::string actual =
            validation_report.get<std::string>(key);
        if (actual != expected) {
            throw std::runtime_error(
                "BW_MODE_LOW validation report mismatch at " + key +
                ": expected " + expected + ", got " + actual);
        }
    };
    auto require_report_double = [&](const std::string& key,
                                     double expected) {
        const double actual = validation_report.get<double>(key);
        if (std::fabs(actual - expected) > 1e-6) {
            std::ostringstream message;
            message << "BW_MODE_LOW validation report mismatch at " << key
                    << ": expected " << expected << ", got " << actual;
            throw std::runtime_error(message.str());
        }
    };
    require_report_string("rf_profile", cfg.rf_profile);
    require_report_double("center_frequency_mhz", cfg.rf_center_mhz);
    require_report_string("path", cfg.xm655_path);
    require_report_double("nominal_bandwidth_mhz", nominal_bandwidth);
    require_report_double("lower_edge_mhz", nominal_lower_edge);
    require_report_double("upper_edge_mhz", nominal_upper_edge);
    require_report_string(
        "artifacts.ssb_sha256",
        profile.get<std::string>("artifacts.ssb.sha256"));
    require_report_string(
        "artifacts.tx_sha256",
        profile.get<std::string>("artifacts.tx.sha256"));
    require_report_string(
        "artifacts.mat_reference_sha256",
        profile.get<std::string>("artifacts.mat_reference.sha256"));
    if (allowance->required_rf_environment != nullptr) {
        require_report_string(
            "intended_rf_environment",
            allowance->required_rf_environment);
        require_report_string(
            "antenna_model", "NOT_APPLICABLE_CONDUCTED");
        require_report_double("rfdc_sample_rate_mhz", kRfdcSampleRateMhz);
        require_report_double("physical_nyquist_zone", 3.0);
        require_report_double("nyquist_api_value", cfg.nyquist_zone);
        require_report_string("nyquist_parity", "odd");
        require_report_double(
            "dac_nco_request_mhz", cfg.dac_nco_request_mhz);
        require_report_double(
            "adc_nco_request_mhz", cfg.adc_nco_request_mhz);
        require_report_double(
            "dac_effective_nco_mhz",
            folded_nco_mhz(cfg.dac_nco_request_mhz, cfg.nyquist_zone));
        require_report_double(
            "adc_effective_nco_mhz",
            folded_nco_mhz(cfg.adc_nco_request_mhz, cfg.nyquist_zone));
        require_report_string(
            "expected_dac_nco_word_hex",
            hex_value(expected_nco_word(
                cfg.dac_nco_request_mhz, cfg.nyquist_zone), 12));
        require_report_string(
            "expected_adc_nco_word_hex",
            hex_value(expected_nco_word(
                cfg.adc_nco_request_mhz, cfg.nyquist_zone), 12));
        if (!validation_report.get<bool>("checks.rfdc_nco_math")) {
            throw std::runtime_error(
                "BW_MODE_LOW validation check failed: checks.rfdc_nco_math");
        }
    }
    static const std::array<const char*, 7> required_checks = {
        "checks.mat_semantics",
        "checks.source_artifacts_unchanged",
        "checks.frequency_grid_equivalence",
        "checks.dmrs_equivalence",
        "checks.ptrs_equivalence",
        "checks.tbs_ldpc_dimensions",
        "checks.rf_band_edges"
    };
    for (const char* check : required_checks) {
        if (!validation_report.get<bool>(check)) {
            throw std::runtime_error(
                std::string("BW_MODE_LOW validation check failed: ") +
                check);
        }
    }
    if (cfg.rx_split == SPLIT_7_2x) {
        if (!validation_report.get<bool>(
                "checks.rx7_2x_grid_byte_contract")) {
            throw std::runtime_error(
                "RX7.2x BW_MODE_LOW validation report lacks the required "
                "97,440-byte grid-contract check");
        }
        require_report_double("expected_rx7_2x_bytes", 97440.0);
        require_report_double(
            "rx_grid_contract.active_subcarriers", 1740.0);
        require_report_double("rx_grid_contract.symbols_per_slot", 14.0);
        require_report_double(
            "rx_grid_contract.complex_components", 2.0);
        require_report_double(
            "rx_grid_contract.bytes_per_component", 2.0);
        require_report_double("rx_grid_contract.expected_bytes", 97440.0);
        require_report_double(
            "rx_grid_contract.udp_payload_bytes", 8192.0);
        require_report_double(
            "rx_grid_contract.expected_udp_datagrams", 12.0);
        require_report_double(
            "rx_grid_contract.full_udp_datagrams", 11.0);
        require_report_double(
            "rx_grid_contract.last_udp_datagram_bytes", 7328.0);

        record.host_analyzer_path = resolve_profile_member_path(
            profile_path,
            profile.get<std::string>("host_receiver.analyzer.path"),
            "RX7.2x host analyzer").string();
        record.host_analyzer_file_bytes = validate_waveform_file(
            record.host_analyzer_path, "RX7.2x host analyzer");
        const uintmax_t expected_analyzer_bytes =
            profile.get<uintmax_t>(
                "host_receiver.analyzer.file_size_bytes");
        if (record.host_analyzer_file_bytes != expected_analyzer_bytes) {
            throw std::runtime_error(
                "RX7.2x host analyzer file size does not match waveform "
                "profile");
        }
        record.actual_host_analyzer_sha256 =
            sha256_file(record.host_analyzer_path);
        if (record.actual_host_analyzer_sha256 !=
            profile.get<std::string>(
                "host_receiver.analyzer.sha256")) {
            throw std::runtime_error(
                "RX7.2x host analyzer SHA-256 does not match waveform "
                "profile");
        }
    }
    if (cfg.rx_split == SPLIT_8) {
        if (!validation_report.get<bool>("checks.rx8_export_path") ||
            !validation_report.get<bool>(
                "checks.slot_length_byte_contract") ||
            validation_report.get<std::string>(
                "limitations.ssb_latency_status") != "UNPROVEN") {
            throw std::runtime_error(
                "RX8 BW_MODE_LOW validation report lacks the required "
                "diagnostic-path checks or honest SSB-latency limitation");
        }
        require_string(
            "diagnostic.role",
            "PSS/SSB-gated slot-aligned time-domain export");
        require_integer("diagnostic.expected_words_64bit", 15474);
        require_integer("diagnostic.expected_udp_datagrams_mss8192", 16);
        require_string("diagnostic.initial_metadata", "disabled");
    }

    auto resolve_artifact = [&](const std::string& prefix,
                                const std::string& label,
                                std::string& output_path,
                                uintmax_t& output_bytes) {
        const fs::path path = resolve_profile_member_path(
            profile_path,
            profile.get<std::string>(prefix + ".path"),
            label);
        output_path = path.string();
        output_bytes = validate_waveform_file(path, label);
        const uintmax_t expected_bytes =
            profile.get<uintmax_t>(prefix + ".file_size_bytes");
        if (output_bytes != expected_bytes) {
            throw std::runtime_error(
                label + " file size mismatch: expected " +
                std::to_string(expected_bytes) + ", got " +
                std::to_string(output_bytes));
        }
        const std::string expected_hash =
            profile.get<std::string>(prefix + ".sha256");
        const std::string actual_hash = sha256_file(path);
        if (actual_hash != expected_hash) {
            throw std::runtime_error(
                label + " SHA-256 does not match waveform profile");
        }
        return profile.get<size_t>(prefix + ".sample_count_int16", 0);
    };

    const size_t expected_ssb_samples = resolve_artifact(
        "artifacts.ssb", "SSB", record.ssb_waveform,
        record.ssb_source_file_bytes);
    const size_t expected_tx_samples = resolve_artifact(
        "artifacts.tx", "TX", record.tx_waveform,
        record.tx_source_file_bytes);
    const std::vector<int16_t> ssb = load_waveform_from_file(
        record.ssb_waveform);
    const std::vector<int16_t> tx = load_waveform_from_file(
        record.tx_waveform);
    if (ssb.size() != expected_ssb_samples ||
        tx.size() != expected_tx_samples) {
        throw std::runtime_error(
            "Strict int16 waveform sample count does not match profile");
    }
    const size_t expected_grid_samples =
        static_cast<size_t>(cfg.n_re) * SUBCARRIERS_PER_RE * 14U * 2U;
    if (cfg.tx_split != SPLIT_7_2x ||
        expected_tx_samples != expected_grid_samples) {
        throw std::runtime_error(
            "Initial BW_MODE_LOW profile requires one complete TX7.2x "
            "frequency grid");
    }

    record.mat_reference_path = resolve_profile_member_path(
        profile_path,
        profile.get<std::string>("artifacts.mat_reference.path"),
        "MATLAB reference").string();
    record.mat_reference_file_bytes = validate_waveform_file(
        record.mat_reference_path, "MATLAB reference");
    if (record.mat_reference_file_bytes !=
        profile.get<uintmax_t>(
            "artifacts.mat_reference.file_size_bytes")) {
        throw std::runtime_error(
            "MATLAB reference file size does not match waveform profile");
    }
    if (sha256_file(record.mat_reference_path) !=
        profile.get<std::string>(
            "artifacts.mat_reference.sha256")) {
        throw std::runtime_error(
            "MATLAB reference SHA-256 does not match waveform profile");
    }
}

void resolve_and_validate_waveforms(const RunnerConfig& cfg, RunRecord& record) {
    if (cfg.bandwidth_mode == BW_MODE_LOW) {
        resolve_and_validate_bw_low_profile(cfg, record);
        return;
    }
    record.ssb_waveform = waveform_path(cfg, SSB_FILE);
    record.tx_waveform = waveform_path(cfg, cfg.tx_split);
    record.ssb_source_file_bytes = validate_waveform_file(record.ssb_waveform, "SSB");
    record.tx_source_file_bytes = validate_waveform_file(record.tx_waveform, "TX");
    const fs::path profile_dir = fs::path(record.tx_waveform).parent_path();
    const std::vector<fs::path> reference_candidates = {
        profile_dir / "slotFR2_CH1.mat",
        profile_dir / ("slotFR2_CH1_NRE" + std::to_string(cfg.n_re) + ".mat")
    };
    for (const auto& candidate : reference_candidates) {
        std::error_code ec;
        if (fs::is_regular_file(candidate, ec) && !ec) {
            record.mat_reference_path = candidate.string();
            break;
        }
    }
    if (record.mat_reference_path.empty()) {
        throw std::runtime_error(
            "No normal-TX MATLAB reference mapping for modulation=" +
            modulation_name(cfg.mod_order) + ", n_re=" + std::to_string(cfg.n_re) +
            ", code_rate=" + std::to_string(cfg.code_rate_x1024) +
            "/1024 below " + profile_dir.string() +
            ". Accelerator-only MAT files are not substitutes for normal TX.");
    }
    record.mat_reference_file_bytes =
        validate_waveform_file(record.mat_reference_path, "MATLAB reference");
}

void compute_and_verify_artifact_hashes(const RunnerConfig& cfg, RunRecord& record) {
    record.actual_runner_sha256 = sha256_file(fs::absolute(cfg.runner_executable));
    record.actual_ssb_sha256 = sha256_file(record.ssb_waveform);
    record.actual_tx_sha256 = sha256_file(record.tx_waveform);
    record.actual_mat_reference_sha256 = sha256_file(record.mat_reference_path);

    const bool any_expected = !cfg.runner_sha256.empty() || !cfg.ssb_sha256.empty() ||
                              !cfg.tx_sha256.empty() ||
                              !cfg.mat_reference_sha256.empty();
    const bool all_expected = !cfg.runner_sha256.empty() && !cfg.ssb_sha256.empty() &&
                              !cfg.tx_sha256.empty() &&
                              !cfg.mat_reference_sha256.empty();
    if (any_expected && !all_expected) {
        throw std::runtime_error(
            "Artifact pinning requires runner, SSB, TX, and MATLAB reference SHA-256 values together");
    }
    if (!all_expected) {
        if (cfg.bandwidth_mode == BW_MODE_LOW &&
            !record.actual_waveform_profile_sha256.empty()) {
            // The exact BW-low profile already pinned and verified all three
            // waveform/reference artifacts plus its MATLAB validation report.
            record.artifact_hashes_verified = true;
        }
        return;
    }

    auto require_hash = [](const std::string& actual, const std::string& expected,
                           const std::string& label) {
        if (actual != expected) {
            throw std::runtime_error(
                label + " SHA-256 changed after the controlled run was declared: expected " +
                expected + ", got " + actual);
        }
    };
    require_hash(record.actual_runner_sha256, cfg.runner_sha256, "Runner executable");
    require_hash(record.actual_ssb_sha256, cfg.ssb_sha256, "SSB waveform");
    require_hash(record.actual_tx_sha256, cfg.tx_sha256, "TX waveform");
    require_hash(record.actual_mat_reference_sha256, cfg.mat_reference_sha256,
                 "MATLAB reference");
    if (!cfg.waveform_profile_sha256.empty()) {
        require_hash(
            record.actual_waveform_profile_sha256,
            cfg.waveform_profile_sha256,
            "Waveform profile");
    }
    record.artifact_hashes_verified = true;
}

void save_packet(RunRecord& record, const fs::path& path, const std::vector<uint8_t>& data) {
    writeBinaryFile(path.string(), data);
    record.packet_files.push_back(relative_to_cwd(path));
}

void write_binary_no_clobber(const fs::path& path,
                             const std::vector<uint8_t>& data) {
    if (fs::exists(path)) {
        throw std::runtime_error(
            "Refusing to overwrite P0 capture: " + path.string());
    }
    const fs::path temporary = path.string() + ".tmp";
    const int fd = ::open(
        temporary.c_str(), O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0644);
    if (fd < 0) {
        throw std::runtime_error(
            "Could not exclusively create P0 capture " +
            temporary.string() + ": " + std::strerror(errno));
    }
    size_t offset = 0;
    bool fd_open = true;
    try {
        while (offset < data.size()) {
            const ssize_t written = ::write(
                fd, data.data() + offset, data.size() - offset);
            if (written <= 0) {
                throw std::runtime_error(
                    "Could not write P0 capture " + temporary.string() +
                    (written < 0
                         ? ": " + std::string(std::strerror(errno))
                         : ": zero-byte write"));
            }
            offset += static_cast<size_t>(written);
        }
        if (::fsync(fd) != 0) {
            throw std::runtime_error(
                "Could not fsync P0 capture " + temporary.string() +
                ": " + std::strerror(errno));
        }
        ::close(fd);
        fd_open = false;
    } catch (...) {
        if (fd_open) ::close(fd);
        throw;
    }
    if (fs::exists(path)) {
        throw std::runtime_error(
            "P0 capture appeared before publish; refusing overwrite: " +
            path.string());
    }
    std::error_code ec;
    fs::rename(temporary, path, ec);
    if (ec) {
        throw std::runtime_error(
            "Could not publish P0 capture " + path.string() + ": " +
            ec.message());
    }
}

void save_sequence_packet(RunRecord& record,
                          const fs::path& path,
                          const std::vector<uint8_t>& data) {
    write_binary_no_clobber(path, data);
    record.packet_files.push_back(published_relative_to_cwd(record, path));
}

void write_receive_manifest(const RunRecord& record) {
    if (!record.atomic_output) return;
    const bool transition_diagnostic = record.planned_transition == 1;
    const size_t expected_records = transition_diagnostic ? 7U : 6U;
    if (record.sequence_receives.size() != expected_records) {
        throw std::runtime_error(
            transition_diagnostic
                ? "P0 transition receive manifest requires exactly 1 priming, "
                  "1 transition, and 5 measured records"
                : "P0 receive manifest requires exactly 1 priming and 5 measured records");
    }
    if (fs::exists(record.receive_manifest_path)) {
        throw std::runtime_error(
            "Refusing to overwrite P0 receive manifest: " +
            record.receive_manifest_path.string());
    }
    const fs::path temporary =
        record.receive_manifest_path.string() + ".tmp";
    std::ofstream out(temporary, std::ios::trunc);
    if (!out.is_open()) {
        throw std::runtime_error(
            "Could not open P0 receive manifest: " + temporary.string());
    }
    auto write_record = [&](const RunRecord::SequenceReceiveRecord& item,
                            int indent) {
        const std::string pad(static_cast<size_t>(indent), ' ');
        out << pad << "{\n";
        if (item.packet_index < 0) {
            out << pad << "  \"packet_index\": null,\n";
        } else {
            out << pad << "  \"packet_index\": " << item.packet_index
                << ",\n";
        }
        if (item.role == "transition") {
            out << pad << "  \"source_chunk_index\": "
                << item.source_chunk_index << ",\n";
        }
        out << pad << "  \"capture\": \""
            << json_escape(item.capture_name) << "\",\n";
        out << pad << "  \"transport\": {\n"
            << pad << "    \"attempted\": "
            << (item.attempted ? "true" : "false") << ",\n"
            << pad << "    \"complete\": "
            << (item.transport_complete ? "true" : "false") << ",\n"
            << pad << "    \"status\": \""
            << json_escape(item.transport_status) << "\",\n"
            << pad << "    \"expected_bytes\": " << item.expected_bytes
            << ",\n"
            << pad << "    \"observed_bytes\": " << item.observed_bytes
            << ",\n"
            << pad << "    \"report\": \""
            << json_escape(item.transport_report) << "\",\n"
            << pad << "    \"capture_saved\": "
            << (item.capture_saved ? "true" : "false") << "\n"
            << pad << "  },\n"
            << pad << "  \"decode\": {\"status\": \"not_run\"}\n"
            << pad << "}";
    };
    int priming_attempted = 0;
    int priming_complete = 0;
    int transition_attempted = 0;
    int transition_complete = 0;
    int measured_attempted = 0;
    int measured_complete = 0;
    const RunRecord::SequenceReceiveRecord* priming = nullptr;
    const RunRecord::SequenceReceiveRecord* transition = nullptr;
    std::array<const RunRecord::SequenceReceiveRecord*, 5> measured{};
    for (const auto& item : record.sequence_receives) {
        if (item.role == "priming") {
            if (priming != nullptr || item.packet_index != -1) {
                throw std::runtime_error(
                    "P0 receive records contain an invalid priming entry");
            }
            priming = &item;
            priming_attempted += item.attempted ? 1 : 0;
            priming_complete += item.transport_complete ? 1 : 0;
        } else if (item.role == "transition") {
            if (!transition_diagnostic || transition != nullptr ||
                item.packet_index != -1 || item.source_chunk_index != 2) {
                throw std::runtime_error(
                    "P0 receive records contain an invalid transition entry");
            }
            transition = &item;
            transition_attempted += item.attempted ? 1 : 0;
            transition_complete += item.transport_complete ? 1 : 0;
        } else if (item.role == "measured" && item.packet_index >= 0 &&
                   item.packet_index < 5 &&
                   measured[static_cast<size_t>(item.packet_index)] == nullptr) {
            measured[static_cast<size_t>(item.packet_index)] = &item;
            measured_attempted += item.attempted ? 1 : 0;
            measured_complete += item.transport_complete ? 1 : 0;
        } else {
            throw std::runtime_error(
                "P0 receive records do not match the fixed sequence roles");
        }
    }
    if (priming == nullptr ||
        (transition_diagnostic && transition == nullptr) ||
        (!transition_diagnostic && transition != nullptr) ||
        std::any_of(measured.begin(), measured.end(),
                    [](const auto* item) { return item == nullptr; })) {
        throw std::runtime_error(
            "P0 receive records do not match the fixed 1(+1)+5 layout");
    }
    out << "{\n"
        << "  \"schema_version\": 1,\n"
        << "  \"priming\": ";
    write_record(*priming, 2);
    if (transition_diagnostic) {
        out << ",\n  \"transition\": ";
        write_record(*transition, 2);
    }
    out << ",\n  \"measured\": [\n";
    for (size_t index = 0; index < measured.size(); ++index) {
        write_record(*measured[index], 4);
        if (index + 1U != measured.size()) out << ",";
        out << "\n";
    }
    out << "  ],\n"
        << "  \"statistics\": {\n"
        << "    \"priming_transport\": {\"planned\": 1, \"attempted\": "
        << priming_attempted << ", \"complete\": " << priming_complete
        << "},\n";
    if (transition_diagnostic) {
        out << "    \"transition_transport\": {\"planned\": 1, \"attempted\": "
            << transition_attempted << ", \"complete\": "
            << transition_complete << "},\n";
    }
    out << "    \"measured_transport\": {\"planned\": 5, \"attempted\": "
        << measured_attempted << ", \"complete\": " << measured_complete
        << "},\n"
        << "    \"priming_decode\": {\"planned\": 1, \"completed\": 0},\n";
    if (transition_diagnostic) {
        out << "    \"transition_decode\": {\"planned\": 1, \"completed\": 0, "
               "\"gating\": false},\n";
    }
    out << "    \"measured_decode\": {\"planned\": 5, \"completed\": 0}\n"
        << "  }\n"
        << "}\n";
    out.flush();
    if (!out) {
        throw std::runtime_error(
            "Could not write P0 receive manifest: " + temporary.string());
    }
    out.close();
    fsync_file(temporary);
    std::error_code ec;
    fs::rename(temporary, record.receive_manifest_path, ec);
    if (ec) {
        throw std::runtime_error(
            "Could not publish P0 receive manifest: " + ec.message());
    }
}

void save_channel_estimation(RunRecord& record, const fs::path& path, const std::vector<uint8_t>& data) {
    writeBinaryFile(path.string(), data);
    record.channel_estimation_files.push_back(relative_to_cwd(path));
}

void save_pre_ce_grid(RunRecord& record, const fs::path& path,
                      const std::vector<uint8_t>& data) {
    writeBinaryFile(path.string(), data);
    record.pre_ce_grid_files.push_back(relative_to_cwd(path));
}

void save_transport_report(
    RunRecord& record,
    const RunnerConfig& cfg,
    int packet_index,
    const helix::udp_receive_report& report,
    const PacketControlTimeline& timeline,
    const NicSnapshot& nic_before,
    const NicSnapshot& nic_after,
    const std::string& packet_role = "measured",
    const std::string& file_stem = "")
{
    const std::string resolved_file_stem =
        file_stem.empty()
            ? "Packet_" + std::to_string(packet_index)
            : file_stem;
    const fs::path path =
        record.transport_dir /
        (resolved_file_stem + "_transport.json");
    const fs::path temporary = path.string() + ".tmp";
    if (record.atomic_output &&
        (fs::exists(path) || fs::exists(temporary))) {
        throw std::runtime_error(
            "Refusing to overwrite P0 transport diagnostic: " +
            path.string());
    }
    std::ofstream out(temporary, std::ios::trunc);
    if (!out.is_open()) {
        throw std::runtime_error(
            "Could not open transport diagnostic: " + temporary.string());
    }

    auto write_counter_map = [&](const std::map<std::string, uint64_t>& counters) {
        out << "{";
        size_t index = 0;
        for (const auto& counter : counters) {
            if (index++) out << ", ";
            out << "\"" << json_escape(counter.first) << "\": "
                << counter.second;
        }
        out << "}";
    };
    auto write_nic = [&](const NicSnapshot& snapshot) {
        out << "{";
        out << "\"valid\": " << (snapshot.valid ? "true" : "false") << ", ";
        out << "\"interface\": \"" << json_escape(snapshot.interface_name)
            << "\", ";
        out << "\"error\": \"" << json_escape(snapshot.error) << "\", ";
        out << "\"monotonic_timestamp_ns\": "
            << snapshot.monotonic_timestamp_ns << ", ";
        out << "\"counters\": ";
        write_counter_map(snapshot.counters);
        out << "}";
    };

    std::map<std::string, uint64_t> nic_delta;
    if (nic_before.valid && nic_after.valid &&
        nic_before.interface_name == nic_after.interface_name) {
        for (const auto& after : nic_after.counters) {
            const auto before = nic_before.counters.find(after.first);
            if (before != nic_before.counters.end() &&
                after.second >= before->second) {
                nic_delta[after.first] = after.second - before->second;
            }
        }
    }

    out << "{\n";
    const int64_t first_datagram_ns =
        report.datagrams.empty()
            ? 0
            : report.datagrams.front().monotonic_timestamp_ns;
    const int64_t tx_to_first_datagram_ns =
        timeline.tx_complete_ns > 0 && first_datagram_ns > 0
            ? first_datagram_ns - timeline.tx_complete_ns
            : 0;
    const int64_t rx_enable_to_tx_ns =
        timeline.rx_enable_return_ns > 0 && timeline.tx_start_ns > 0
            ? timeline.tx_start_ns - timeline.rx_enable_return_ns
            : 0;
    const int64_t rx_stream_arm_to_tx_ns =
        timeline.rx_stream_arm_return_ns > 0 && timeline.tx_start_ns > 0
            ? timeline.tx_start_ns - timeline.rx_stream_arm_return_ns
            : 0;

    out << "  \"schema_version\": 4,\n";
    out << "  \"packet_role\": \"" << json_escape(packet_role)
        << "\",\n";
    out << "  \"payload_persistence\": \""
        << (packet_role == "rx_visible_startup_discard"
                ? "discarded_after_complete_receive"
                : "saved_on_complete_receive")
        << "\",\n";
    if (packet_role == "priming") {
        out << "  \"packet_index_zero_based\": null,\n";
        out << "  \"packet_position_one_based\": null,\n";
    } else {
        out << "  \"packet_index_zero_based\": " << packet_index << ",\n";
        out << "  \"packet_position_one_based\": " << packet_index + 1 << ",\n";
    }
    out << "  \"profile\": {\n";
    out << "    \"rx_split\": \"" << split_name(cfg.rx_split) << "\",\n";
    out << "    \"tx_split\": \"" << split_name(cfg.tx_split) << "\",\n";
    out << "    \"modulation\": \"" << modulation_name(cfg.mod_order)
        << "\",\n";
    out << "    \"code_rate\": \"" << cfg.code_rate_x1024
        << "/1024\",\n";
    out << "    \"n_re\": " << cfg.n_re << ",\n";
    out << "    \"udp_rx_mss\": " << cfg.udp_rx_mss << "\n";
    out << "  },\n";
    out << "  \"control_timeline\": {\n";
    out << "    \"clock\": \"host_monotonic\",\n";
    out << "    \"host_command_timestamps_only\": true,\n";
    out << "    \"rearm_applied\": "
        << (timeline.rearm_applied ? "true" : "false") << ",\n";
    out << "    \"rx_disable_command_ns\": "
        << timeline.rx_disable_command_ns << ",\n";
    out << "    \"rx_disable_return_ns\": "
        << timeline.rx_disable_return_ns << ",\n";
    out << "    \"rx_enable_command_ns\": "
        << timeline.rx_enable_command_ns << ",\n";
    out << "    \"rx_enable_return_ns\": "
        << timeline.rx_enable_return_ns << ",\n";
    out << "    \"rx_stream_prearm_applied\": "
        << (timeline.rx_stream_prearm_applied ? "true" : "false")
        << ",\n";
    out << "    \"rx_stream_arm_command_ns\": "
        << timeline.rx_stream_arm_command_ns << ",\n";
    out << "    \"rx_stream_arm_return_ns\": "
        << timeline.rx_stream_arm_return_ns << ",\n";
    out << "    \"tx_start_ns\": " << timeline.tx_start_ns << ",\n";
    out << "    \"tx_complete_ns\": " << timeline.tx_complete_ns << ",\n";
    out << "    \"receive_start_ns\": "
        << timeline.receive_start_ns << ",\n";
    out << "    \"receive_complete_ns\": "
        << timeline.receive_complete_ns << ",\n";
    out << "    \"first_datagram_ns\": " << first_datagram_ns << ",\n";
    out << "    \"rx_enable_return_to_tx_start_ns\": "
        << rx_enable_to_tx_ns << ",\n";
    out << "    \"rx_stream_arm_return_to_tx_start_ns\": "
        << rx_stream_arm_to_tx_ns << ",\n";
    out << "    \"tx_complete_to_first_datagram_ns\": "
        << tx_to_first_datagram_ns << "\n";
    out << "  },\n";
    out << "  \"receive\": {\n";
    out << "    \"status\": \""
        << helix::udp_receive_status_name(report.status) << "\",\n";
    out << "    \"error\": \"" << json_escape(report.error) << "\",\n";
    out << "    \"errno\": " << report.error_number << ",\n";
    out << "    \"desynchronized\": "
        << (report.desynchronized ? "true" : "false") << ",\n";
    out << "    \"expected_bytes\": " << report.expected_bytes << ",\n";
    out << "    \"received_bytes\": " << report.received_bytes << ",\n";
    out << "    \"expected_datagram_count\": "
        << report.expected_datagram_lengths.size() << ",\n";
    out << "    \"observed_datagram_count\": "
        << report.datagrams.size() << ",\n";
    out << "    \"expected_fragment_lengths\": [";
    for (size_t i = 0; i < report.expected_datagram_lengths.size(); ++i) {
        if (i) out << ", ";
        out << report.expected_datagram_lengths[i];
    }
    out << "],\n";
    out << "    \"socket_counters\": {\n";
    out << "      \"so_rcvbuf_bytes\": "
        << report.socket_receive_buffer_bytes << ",\n";
    out << "      \"so_rxq_ovfl_enabled\": "
        << (report.socket_overflow_reporting_enabled ? "true" : "false")
        << ",\n";
    out << "      \"so_rxq_ovfl_start\": " << report.overflow_start
        << ",\n";
    out << "      \"so_rxq_ovfl_end\": " << report.overflow_end
        << ",\n";
    out << "      \"so_rxq_ovfl_delta\": "
        << static_cast<uint32_t>(
               report.overflow_end - report.overflow_start)
        << "\n";
    out << "    }\n";
    out << "  },\n";
    out << "  \"datagrams\": [\n";
    for (size_t i = 0; i < report.datagrams.size(); ++i) {
        const auto& datagram = report.datagrams[i];
        out << "    {\"index\": " << datagram.index
            << ", \"expected_bytes\": " << datagram.expected_bytes
            << ", \"wire_bytes\": " << datagram.wire_bytes
            << ", \"copied_bytes\": " << datagram.copied_bytes
            << ", \"cumulative_offset\": " << datagram.cumulative_offset
            << ", \"monotonic_timestamp_ns\": "
            << datagram.monotonic_timestamp_ns
            << ", \"source_ip\": \"" << json_escape(datagram.source_ip)
            << "\", \"source_port\": " << datagram.source_port
            << ", \"truncated\": "
            << (datagram.truncated ? "true" : "false")
            << ", \"overflow_counter_present\": "
            << (datagram.overflow_counter_present ? "true" : "false")
            << ", \"rxq_overflow\": " << datagram.rxq_overflow << "}";
        if (i + 1 != report.datagrams.size()) out << ",";
        out << "\n";
    }
    out << "  ],\n";
    out << "  \"nic\": {\n";
    out << "    \"before\": ";
    write_nic(nic_before);
    out << ",\n";
    out << "    \"after\": ";
    write_nic(nic_after);
    out << ",\n";
    out << "    \"delta\": ";
    write_counter_map(nic_delta);
    out << "\n";
    out << "  }\n";
    out << "}\n";
    out.flush();
    if (!out) {
        throw std::runtime_error(
            "Failed while writing transport diagnostic: " +
            temporary.string());
    }
    out.close();
    std::error_code rename_error;
    fs::rename(temporary, path, rename_error);
    if (rename_error) {
        throw std::runtime_error(
            "Could not publish transport diagnostic " + path.string() +
            ": " + rename_error.message());
    }
    record.transport_files.push_back(
        published_relative_to_cwd(record, path));
}

uint32_t read_stable_register(helix::helix& radio, uint32_t address,
                              const std::string& label) {
    const uint32_t first = radio.control->read_register(address);
    const uint32_t second = radio.control->read_register(address);
    if (first != second) {
        throw std::runtime_error(
            label + " register is unstable at " + hex_value(address, 8) +
            ": " + hex_value(first, 8) + " then " + hex_value(second, 8));
    }
    return first;
}

void verify_ldpc_register_receipts(helix::helix& radio, RunRecord& record,
                                   const std::string& phase,
                                   std::ofstream& log) {
    record.ldpc_register_receipt_performed = true;
    record.ldpc_register_receipt_passed = false;
    record.ldpc_register_receipt_error.clear();
    if (record.ldpc_register_receipt_started_local.empty()) {
        record.ldpc_register_receipt_started_local = timestamp_string();
    }

    const auto* radio_parameters = radio.control->get_radio_config();
    const auto ldpc_config = get_LDPC_config(
        static_cast<int>(radio_parameters->tbs),
        radio_parameters->code_rate,
        static_cast<int>(radio_parameters->num_sch *
                         radio_parameters->mod_order),
        radio_parameters->mod_order);
    const auto expected_words = pack_LDPC_register_words(ldpc_config.regs);
    const size_t verification_index =
        record.ldpc_register_receipts.size() / expected_words.size();

    auto fail = [&](RunRecord::LdpcRegisterReceipt& receipt,
                    const std::string& error) {
        receipt.error = error;
        record.ldpc_register_receipt_finished_local = timestamp_string();
        record.ldpc_register_receipt_error =
            phase + ": register " + std::to_string(receipt.index) +
            " at " + hex_value(receipt.address, 8) + ": " + error;
        throw std::runtime_error(
            "RX LDPC register receipt failed before TX: " +
            record.ldpc_register_receipt_error);
    };

    for (size_t index = 0; index < expected_words.size(); ++index) {
        RunRecord::LdpcRegisterReceipt receipt;
        receipt.verification_index = verification_index;
        receipt.phase = phase;
        receipt.index = index;
        receipt.address = RX_LDCP_DECODER_ADDR +
                          static_cast<uint32_t>(index * sizeof(uint32_t));
        receipt.expected = expected_words[index];
        // Publish the partial ledger entry before either read.  If a readReg
        // command times out, the failure manifest still identifies the exact
        // address and which read never completed.
        record.ldpc_register_receipts.push_back(receipt);
        auto& stored = record.ldpc_register_receipts.back();

        stored.read1_monotonic_timestamp_ns = monotonic_timestamp_ns();
        try {
            stored.read1 = radio.control->read_register(stored.address);
            stored.read1_completed = true;
        } catch (const std::exception& ex) {
            fail(stored, "read1 failed: " + std::string(ex.what()));
        }

        stored.read2_monotonic_timestamp_ns = monotonic_timestamp_ns();
        try {
            stored.read2 = radio.control->read_register(stored.address);
            stored.read2_completed = true;
        } catch (const std::exception& ex) {
            fail(stored, "read2 failed: " + std::string(ex.what()));
        }

        stored.stable = stored.read1 == stored.read2;
        stored.match = stored.stable && stored.read1 == stored.expected;
        if (!stored.stable) {
            fail(stored,
                 "unstable: read1=" + hex_value(stored.read1, 8) +
                     ", read2=" + hex_value(stored.read2, 8));
        }
        if (!stored.match) {
            fail(stored,
                 "mismatch: expected=" + hex_value(stored.expected, 8) +
                     ", read1=read2=" + hex_value(stored.read1, 8));
        }
    }

    record.ldpc_register_receipt_passed = true;
    record.ldpc_register_receipt_finished_local = timestamp_string();
    write_log(
        log,
        "RX LDPC register receipt passed before TX: verification " +
            std::to_string(verification_index) + " (" + phase +
            "), 11/11 addresses stable across two reads and equal to the "
            "host-computed image.");
}

void capture_pre_ce_debug_status(RunRecord& record, helix::helix& radio,
                                 const std::string& phase, int packet_index,
                                 std::ofstream& log) {
    PreCeDebugStatus status;
    status.attempted = true;
    status.phase = phase;
    status.packet_index = packet_index;
    try {
        status.raw = read_stable_register(
            radio, kPacketizerStatus0Address, "packetizer STATUS0");
        status.stable = true;
        status.valid_beat_count = status.raw & 0x0000ffffU;
        status.valid_last_count = (status.raw >> 16U) & 0x0fU;
        status.valid_count_saturated = (status.raw & (1U << 20U)) != 0U;
        status.fifo_valid_seen = (status.raw & (1U << 21U)) != 0U;
        status.fifo_last_seen = (status.raw & (1U << 22U)) != 0U;
        status.packetizer_start_seen = (status.raw & (1U << 23U)) != 0U;
        status.packetizer_state = (status.raw >> 24U) & 0x07U;
        status.metadata_transfer_seen = (status.raw & (1U << 27U)) != 0U;
        status.metadata_tlast_seen = (status.raw & (1U << 28U)) != 0U;
        status.pre_ce_requested_seen = (status.raw & (1U << 29U)) != 0U;
        status.packetizer_enable_seen = (status.raw & (1U << 30U)) != 0U;
        status.fifo_read_seen = (status.raw & (1U << 31U)) != 0U;
        write_log(
            log,
            "Passive pre-CE STATUS0 " + phase +
                (packet_index < 0
                    ? std::string()
                    : " packet " + std::to_string(packet_index)) +
                ": raw=" + hex_value(status.raw, 8) +
                ", valid_beats=" + std::to_string(status.valid_beat_count) +
                ", valid_last=" + std::to_string(status.valid_last_count) +
                ", FIFO(valid,last,read)=" +
                std::to_string(status.fifo_valid_seen) + "," +
                std::to_string(status.fifo_last_seen) + "," +
                std::to_string(status.fifo_read_seen) +
                ", packetizer(start,state)=" +
                std::to_string(status.packetizer_start_seen) + "," +
                std::to_string(status.packetizer_state) +
                ", metadata(transfer,tlast)=" +
                std::to_string(status.metadata_transfer_seen) + "," +
                std::to_string(status.metadata_tlast_seen) + ".");
    } catch (const std::exception& ex) {
        status.error = ex.what();
        write_log(log, "Passive pre-CE STATUS0 read failed: " + status.error);
    }
    record.pre_ce_debug_status.push_back(status);
}

void verify_pl_configuration_registers(const RunnerConfig& cfg,
                                       RunRecord& record,
                                       helix::helix& radio,
                                       std::ofstream& log) {
    record.pl_readback_performed = true;
    record.pl_registers.clear();

    auto verify = [&](const std::string& name, uint32_t address,
                      uint32_t expected, bool single_read = false) {
        RegisterReadback readback;
        readback.name = name;
        readback.address = address;
        readback.expected = expected;
        if (single_read) {
            try {
                readback.actual = radio.control->read_register(address);
            } catch (const std::exception& ex) {
                throw std::runtime_error(
                    name + " read failed at " + hex_value(address, 8) +
                    ": expected " + hex_value(expected, 8) +
                    ", actual=NOT_OBSERVED: " + ex.what());
            }
        } else {
            readback.actual = read_stable_register(radio, address, name);
        }
        record.pl_registers.push_back(readback);
        if (readback.actual != readback.expected) {
            throw std::runtime_error(
                name + " mismatch at " + hex_value(address, 8) +
                ": expected " + hex_value(expected, 8) + ", got " +
                hex_value(readback.actual, 8));
        }
    };

    try {
        const uint32_t num_sc =
            static_cast<uint32_t>(cfg.n_re) * SUBCARRIERS_PER_RE;
        if (num_sc > OFDM_FFT_SIZE) {
            throw std::runtime_error(
                "Cannot form PL readback expectations for more than 2048 "
                "active subcarriers");
        }
        const uint32_t null_sc = OFDM_FFT_SIZE - num_sc;
        constexpr uint32_t cp1 = 400U;
        constexpr uint32_t cp2 = 144U;
        constexpr uint32_t symbols = 14U;
        constexpr uint32_t ssb_sync = 10447U;
        constexpr uint32_t slot_len = 30944U;

        const uint32_t tx_ofdm_r0 =
            (cp1 / SSR_ADC) |
            ((cp2 / SSR_ADC) << 9U) |
            (symbols << 18U);
        const uint32_t tx_ofdm_r1 =
            (num_sc / SSR_ADC) |
            ((null_sc / SSR_ADC) << 10U);
        const uint32_t rx_ofdm_r0 =
            cp1 | (cp2 << 9U) | (symbols << 18U);
        const uint32_t rx_ofdm_r1 =
            (OFDM_FFT_SIZE / SSR_ADC - num_sc / SSR_ADC - 1U) |
            ((OFDM_FFT_SIZE / SSR_ADC + num_sc / SSR_ADC) << 12U);
        const uint32_t offset_ssb =
            ((num_sc / SUBCARRIERS_PER_RE) % 2U == 0U) ? 0U : 6U;
        const uint32_t ssb_index0 =
            num_sc / 2U -
            (SSB_BLOCK_RE * SUBCARRIERS_PER_RE / 2U) -
            offset_ssb;
        const uint32_t ssb_index1 =
            num_sc / 2U +
            (SSB_BLOCK_RE * SUBCARRIERS_PER_RE / 2U) +
            offset_ssb;

        verify("stream UDP RX MSS", STREAM_MANAGER_ADDR + CONTROL_UDP_MSS_OFFSET,
               cfg.udp_rx_mss / STREAM_MANAGER_DATA_WIDTH_BYTES);
        verify("stream UDP RX IFG", STREAM_MANAGER_ADDR + CONTROL_UDP_IFG_OFFSET,
               cfg.udp_rx_ifg / STREAM_MANAGER_DATA_WIDTH_BYTES);
        verify("stream radio TX MSS",
               STREAM_MANAGER_ADDR + CONTROL_TX_RADIO_MSS_OFFSET,
               static_cast<uint32_t>(
                   cfg.radio_tx_mss / STREAM_MANAGER_DATA_WIDTH_BYTES));
        verify("stream radio TX IFG",
               STREAM_MANAGER_ADDR + CONTROL_TX_RADIO_IFG_OFFSET,
               cfg.radio_tx_ifg / STREAM_MANAGER_DATA_WIDTH_BYTES);

        verify("TX OFDM R0", TX_OFDM_MOD_ADDR, tx_ofdm_r0);
        verify("TX OFDM R1", TX_OFDM_MOD_ADDR + 0x4U, tx_ofdm_r1);
        verify("TX upsample IFS", TX_UPSAMPLING_ADDR,
               static_cast<uint32_t>(cfg.tx_ifs * SAMPLING_CLK_DAC));
        verify("TX upsample BW", TX_UPSAMPLING_ADDR + 0x4U,
               cfg.bandwidth_mode);

        verify("TX grid DMRS first", TX_BUILD_GRID_ADDR + 0x10U, 2U);
        verify("TX grid DMRS repeat", TX_BUILD_GRID_ADDR + 0x18U, 2U);
        verify("TX grid SSB first symbol", TX_BUILD_GRID_ADDR + 0x20U, 7U);
        verify("TX grid SSB last symbol", TX_BUILD_GRID_ADDR + 0x28U, 12U);
        verify("TX grid last active index", TX_BUILD_GRID_ADDR + 0x30U,
               num_sc - 4U);
        verify("TX grid last symbol", TX_BUILD_GRID_ADDR + 0x38U,
               symbols - 1U);
        verify("TX grid DMRS stride", TX_BUILD_GRID_ADDR + 0x40U, 2U);
        verify("TX grid DMRS offset", TX_BUILD_GRID_ADDR + 0x48U, 0U);
        verify("TX grid PTRS offset", TX_BUILD_GRID_ADDR + 0x50U, 0U);
        verify("TX grid SSB lower edge", TX_BUILD_GRID_ADDR + 0x58U,
               ssb_index0 - 2U);
        verify("TX grid SSB upper edge", TX_BUILD_GRID_ADDR + 0x60U,
               ssb_index1);
        verify("TX grid enable", TX_BUILD_GRID_ADDR + 0x68U, 1U);

        verify("RX CFO control", RX_CFO_CORRECTION_ADDR,
               cfg.bandwidth_mode);
        verify("RX filter BW", RX_FILTER_ADDR, cfg.bandwidth_mode);
        verify("RX SSB delay", RX_SSB_ADDR, ssb_sync);
        verify("RX SSB BW/slot", RX_SSB_ADDR + 0x4U,
               cfg.bandwidth_mode |
                   ((slot_len / SSR_ADC) << 1U));
        verify("RX OFDM R0", RX_OFDM_DEMOD_ADDR, rx_ofdm_r0);
        verify("RX OFDM R1", RX_OFDM_DEMOD_ADDR + 0x4U, rx_ofdm_r1);
        verify("RX AGC", RX_AGC_ADDR, 800U | (1U << 31U));
        if (cfg.expected_rx_bytes_per_packet != 0U) {
            verify("RX dynamic buffer", RX_DYNAMIC_BUFFER_ADDR,
                   64U * 1024U -
                       cfg.expected_rx_bytes_per_packet /
                           STREAM_MANAGER_DATA_WIDTH_BYTES);
        }

        if (cfg.rx_split == SPLIT_6) {
            const auto& params = *radio.control->get_radio_config();
            const auto& dmrs = params.equalization;
            const auto& ptrs = params.phase_tracking;
            const auto& ofdm = params.ofdm;
            // Match set_rx_phase_tracking_param(), including its integer
            // division of SSB indices before ceil().  For BW_LOW/n145 these
            // words are 0xB8B58C42, 0x62D49366 and 0x001F1174.
            const uint32_t ptrs_r1 =
                (dmrs.scs / SSR_ADC - dmrs.offset / SSR_ADC - 1U) |
                ((dmrs.scs / SSR_ADC - 1U) << 5U) |
                (static_cast<uint32_t>(dmrs.symbol_index) << 10U) |
                ((ptrs.scs / SSR_ADC - 1U - ptrs.offset / SSR_ADC) << 15U) |
                ((ptrs.scs / SSR_ADC - 1U) << 20U) |
                (static_cast<uint32_t>(ptrs.even) << 25U) |
                (static_cast<uint32_t>(ofdm.num_OFDM_syms) << 26U) |
                (static_cast<uint32_t>(params.bw) << 31U);
            const uint32_t ptrs_r2 =
                (ofdm.num_sc / SSR_ADC) |
                (static_cast<uint32_t>(ptrs.SSB_symbols[0]) << 12U) |
                (static_cast<uint32_t>(ptrs.SSB_symbols[1]) << 17U) |
                (static_cast<uint32_t>(ptrs.SSB_symbols[2]) << 22U) |
                (static_cast<uint32_t>(ptrs.SSB_symbols[3]) << 27U);
            const uint32_t ptrs_r3 =
                (ptrs.SSB_index[0] / SSR_ADC) |
                ((ptrs.SSB_index[1] / SSR_ADC - 1U) << 12U);

            // One hardware read per word, RX disabled and before priming.
            // A mismatch/read error propagates to the existing failure
            // manifest before any TX.  No retry or corrective write.
            verify("RX PTRS R1", RX_PTRS_BLOCK_ADDR, ptrs_r1, true);
            verify("RX PTRS R2", RX_PTRS_BLOCK_ADDR + 0x4U, ptrs_r2, true);
            verify("RX PTRS R3", RX_PTRS_BLOCK_ADDR + 0x8U, ptrs_r3, true);
            write_log(log,
                      "PTRS_REGISTER_READBACK_PASS: R1/R2/R3 match; "
                      "one hardware read per register. Confirms the AXI "
                      "register bank only, not downstream CDC or PTRS state.");
        }

        record.pl_readback_passed = true;
        write_log(
            log,
            "PL configuration readback passed for " +
                std::to_string(record.pl_registers.size()) +
                " acquisition/streaming registers, including TX/RX "
                "BW_MODE, SSB timing, OFDM, grid insertion, AGC and packet "
                "buffer settings.");
    } catch (const std::exception& ex) {
        record.pl_readback_passed = false;
        record.pl_readback_error = ex.what();
        throw std::runtime_error(
            "PL configuration readback failed before TX: " +
            record.pl_readback_error);
    }
}

void verify_ssb_lbm_registers(size_t ssb_sample_count, RunRecord& record,
                              helix::helix& radio, std::ofstream& log) {
    record.ssb_lbm_readback_performed = true;
    record.ssb_lbm_registers.clear();
    try {
        if (ssb_sample_count > static_cast<size_t>(UINT32_MAX)) {
            throw std::runtime_error("SSB sample count exceeds 32-bit LBM contract");
        }
        static constexpr std::array<uint32_t, 8> remainder_lookup = {
            6U, 0U, 0U, 2U, 2U, 4U, 4U, 6U};
        const uint32_t sample_count =
            static_cast<uint32_t>(ssb_sample_count);
        const uint32_t expected =
            (sample_count / 16U) |
            (remainder_lookup[sample_count % 8U] << 16U);
        RegisterReadback readback;
        readback.name = "TX SSB LBM length";
        readback.address = TX_LBM_ADDR;
        readback.expected = expected;
        readback.actual = read_stable_register(
            radio, readback.address, readback.name);
        record.ssb_lbm_registers.push_back(readback);
        if (readback.actual != readback.expected) {
            throw std::runtime_error(
                readback.name + " mismatch at " +
                hex_value(readback.address, 8) + ": expected " +
                hex_value(readback.expected, 8) + ", got " +
                hex_value(readback.actual, 8));
        }
        record.ssb_lbm_readback_passed = true;
        write_log(
            log,
            "SSB LBM length readback passed before TX: " +
                hex_value(readback.actual, 8) + ".");
    } catch (const std::exception& ex) {
        record.ssb_lbm_readback_passed = false;
        record.ssb_lbm_readback_error = ex.what();
        throw std::runtime_error(
            "SSB LBM readback failed before TX: " +
            record.ssb_lbm_readback_error);
    }
}

uint64_t read_nco_word(helix::helix& radio, uint32_t block_base,
                       const std::string& label) {
    const uint64_t upper = read_stable_register(
        radio, block_base + kNcoUpperOffset, label + " NCO upper") & 0xFFFFU;
    const uint64_t middle = read_stable_register(
        radio, block_base + kNcoMiddleOffset, label + " NCO middle") & 0xFFFFU;
    const uint64_t lower = read_stable_register(
        radio, block_base + kNcoLowerOffset, label + " NCO lower") & 0xFFFFU;
    return (upper << 32U) | (middle << 16U) | lower;
}

void verify_rfdc_registers(const RunnerConfig& cfg, RunRecord& record,
                           helix::helix& radio, std::ofstream& log) {
    record.rfdc_readback_performed = true;
    try {
        record.rfdc_tiles_enabled = read_stable_register(
            radio, kRfdcTilesEnabledAddress, "RFDC tiles-enabled");
        if ((record.rfdc_tiles_enabled & 0xFFU) != 0x14U) {
            throw std::runtime_error(
                "RFDC tiles-enabled sentinel mismatch: expected low byte 0x14, got " +
                hex_value(record.rfdc_tiles_enabled & 0xFFU, 2));
        }

        record.dac_datapath_register = read_stable_register(
            radio, kDacBlockBase + kDacDatapathOffset, "DAC datapath");
        if ((record.dac_datapath_register & 0x3U) != 0U) {
            throw std::runtime_error(
                "DAC0 block0 is not in full-Nyquist/full-bandwidth mode: " +
                hex_value(record.dac_datapath_register, 8));
        }

        record.dac_mixer_mode_register = read_stable_register(
            radio, kDacBlockBase + kMixerModeOffset, "DAC mixer mode");
        record.adc_mixer_mode_register = read_stable_register(
            radio, kAdcBlockBase + kMixerModeOffset, "ADC mixer mode");
        record.adc_paired_mixer_mode_register = read_stable_register(
            radio, kAdcPairedBlockBase + kMixerModeOffset,
            "ADC paired-block mixer mode");
        if ((record.dac_mixer_mode_register & 0xFU) != 0x3U ||
            (record.adc_mixer_mode_register & 0xFU) != 0x5U ||
            (record.adc_paired_mixer_mode_register & 0xFU) != 0x5U) {
            throw std::runtime_error(
                "Direct-RF mixer-mode mismatch: expected DAC C2R low nibble 0x3 and "
                "ADC pair R2C low nibble 0x5/0x5; got DAC " +
                hex_value(record.dac_mixer_mode_register & 0xFU, 1) + " and ADC " +
                hex_value(record.adc_mixer_mode_register & 0xFU, 1) + "/" +
                hex_value(record.adc_paired_mixer_mode_register & 0xFU, 1));
        }

        record.dac_nyquist_register = read_stable_register(
            radio, kDacBlockBase + kDacNyquistOffset, "DAC Nyquist");
        record.adc_nyquist_register = read_stable_register(
            radio, kAdcBlockBase + kAdcNyquistOffset, "ADC Nyquist");
        record.adc_paired_nyquist_register = read_stable_register(
            radio, kAdcPairedBlockBase + kAdcNyquistOffset,
            "ADC paired-block Nyquist");
        const uint32_t dac_zone = (record.dac_nyquist_register & 0x2U) ? 2U : 1U;
        const uint32_t adc_zone = (record.adc_nyquist_register & 0x4U) ? 2U : 1U;
        const uint32_t adc_paired_zone =
            (record.adc_paired_nyquist_register & 0x4U) ? 2U : 1U;
        if (dac_zone != cfg.nyquist_zone || adc_zone != cfg.nyquist_zone ||
            adc_paired_zone != cfg.nyquist_zone) {
            throw std::runtime_error(
                "Nyquist parity mismatch: requested " + std::to_string(cfg.nyquist_zone) +
                ", DAC read " + std::to_string(dac_zone) +
                ", ADC read " + std::to_string(adc_zone) +
                ", ADC paired block read " + std::to_string(adc_paired_zone));
        }

        // ADC tile 2 is a high-speed dual ADC. For logical block 0, the Gen-3
        // calibration-mode register is held in paired physical block 1.
        record.adc_calibration_mode_register = read_stable_register(
            radio, kAdcPairedBlockBase + kAdcCalibrationModeOffset,
            "ADC paired-block calibration mode");
        const uint32_t adc_calibration_mode =
            record.adc_calibration_mode_register & 0x3U;
        if (cfg.experiment_protocol == kDirectRfAbProtocol &&
            adc_calibration_mode != 1U) {
            throw std::runtime_error(
                "Controlled A/B/C requires ADC calibration Mode2 on every cell; got " +
                adc_calibration_mode_name(record.adc_calibration_mode_register));
        }
        if ((cfg.rf_profile == "2p4-mfb" ||
             cfg.rf_profile == "4p9-hfb-4to5" ||
             cfg.rf_profile == "4p95-hfb-4to5" ||
             cfg.rf_profile == "5p25-hfb-5to6" ||
             cfg.rf_profile == "5p5-hfb") &&
            adc_calibration_mode == 2U) {
            throw std::runtime_error(
                "ADC calibration is Mode1, but the aliased target is below 0.4*Fs; "
                "use Mode2 or AutoCal before this RF profile");
        }

        record.dac_nco_update_register = read_stable_register(
            radio, kDacBlockBase + kNcoUpdateOffset, "DAC NCO update mode");
        record.adc_nco_update_register = read_stable_register(
            radio, kAdcBlockBase + kNcoUpdateOffset, "ADC NCO update mode");
        record.adc_paired_nco_update_register = read_stable_register(
            radio, kAdcPairedBlockBase + kNcoUpdateOffset,
            "ADC paired-block NCO update mode");
        const uint32_t dac_event_source =
            record.dac_nco_update_register & kNcoUpdateEventSourceMask;
        const uint32_t adc_event_source =
            record.adc_nco_update_register & kNcoUpdateEventSourceMask;
        const uint32_t adc_paired_event_source =
            record.adc_paired_nco_update_register & kNcoUpdateEventSourceMask;
        if ((cfg.experiment_protocol == kDirectRfAbProtocol && dac_event_source != 2U) ||
            (cfg.experiment_protocol != kDirectRfAbProtocol && dac_event_source > 2U)) {
            throw std::runtime_error(
                "DAC NCO update source is not allowed for this run (" +
                nco_event_source_name(record.dac_nco_update_register) +
                (cfg.experiment_protocol == kDirectRfAbProtocol
                    ? "); controlled A/B/C requires the tile event observed at baseline"
                    : "); the current firmware cannot confirm that event before TX"));
        }
        // ADC tile 2 is a 4-GSPS high-speed dual ADC. The RFdc driver rejects
        // slice/immediate events for this datapath, so both physical blocks of
        // logical ADC0 must use the tile event selected by the Vivado design.
        if (adc_event_source != 2U || adc_paired_event_source != 2U) {
            throw std::runtime_error(
                "ADC high-speed pair must use tile NCO update events; got block0=" +
                nco_event_source_name(record.adc_nco_update_register) +
                ", paired block1=" +
                nco_event_source_name(record.adc_paired_nco_update_register));
        }

        record.dac_nco_word = read_nco_word(radio, kDacBlockBase, "DAC");
        record.adc_nco_word = read_nco_word(radio, kAdcBlockBase, "ADC");
        record.adc_paired_nco_word = read_nco_word(
            radio, kAdcPairedBlockBase, "ADC paired block");
        if (nco_word_distance(record.dac_nco_word, record.expected_dac_nco_word) > 1U ||
            nco_word_distance(record.adc_nco_word, record.expected_adc_nco_word) > 1U ||
            nco_word_distance(record.adc_paired_nco_word,
                              record.expected_adc_nco_word) > 1U) {
            throw std::runtime_error(
                "NCO readback mismatch: DAC expected " +
                hex_value(record.expected_dac_nco_word, 12) + " got " +
                hex_value(record.dac_nco_word, 12) + "; ADC expected " +
                hex_value(record.expected_adc_nco_word, 12) + " got " +
                hex_value(record.adc_nco_word, 12) + "; ADC paired got " +
                hex_value(record.adc_paired_nco_word, 12));
        }

        record.rfdc_readback_passed = true;
        write_log(log, "RFDC raw readback passed: DAC NCO=" +
                       hex_value(record.dac_nco_word, 12) + ", ADC NCO=" +
                       hex_value(record.adc_nco_word, 12) + ", ADC paired NCO=" +
                       hex_value(record.adc_paired_nco_word, 12) +
                       ", ADC calibration=" +
                       adc_calibration_mode_name(record.adc_calibration_mode_register) +
                       ", NCO events DAC=" +
                       nco_event_source_name(record.dac_nco_update_register) +
                       ", ADC pair=tile/tile.");
    } catch (const std::exception& ex) {
        record.rfdc_readback_passed = false;
        record.rfdc_readback_error = ex.what();
        throw std::runtime_error("RFDC raw readback failed before TX: " +
                                 record.rfdc_readback_error);
    }
}

void configure_digital_platform(const RunnerConfig& cfg, helix::helix& radio) {
    radio.control->enable_rx_radio(false);

    helix::stream_str stream_config{};
    stream_config.udp_rx_mss = cfg.udp_rx_mss;
    stream_config.udp_rx_ifg = cfg.udp_rx_ifg;
    stream_config.radio_tx_mss = cfg.radio_tx_mss;
    stream_config.radio_tx_ifg = cfg.radio_tx_ifg;
    radio.control->set_streaming_param(stream_config);

    radio.control->configure_radio(
        cfg.rx_split, cfg.tx_split, cfg.bandwidth_mode, cfg.n_re, cfg.mod_order,
        static_cast<float>(cfg.code_rate_x1024) / 1024.0f, cfg.tx_ifs);
}

void configure_digital_platform_source_faithful_2p4(
    const RunnerConfig& cfg, helix::helix& radio) {
    // examples/loopback_test.cpp configures the stream and radio directly.
    // Do not add the generic runner's outer enable_rx_radio(false) here:
    // configure_radio() supplies the source flow's one RX-disable/reset.
    helix::stream_str stream_config{};
    stream_config.udp_rx_mss = cfg.udp_rx_mss;
    stream_config.udp_rx_ifg = cfg.udp_rx_ifg;
    stream_config.radio_tx_mss = cfg.radio_tx_mss;
    stream_config.radio_tx_ifg = cfg.radio_tx_ifg;
    radio.control->set_streaming_param(stream_config);

    radio.control->configure_radio(
        cfg.rx_split, cfg.tx_split, cfg.bandwidth_mode, cfg.n_re, cfg.mod_order,
        static_cast<float>(cfg.code_rate_x1024) / 1024.0f, cfg.tx_ifs);
}

void configure_rfdc_source_faithful_2p4(
    const RunnerConfig& cfg, helix::helix& radio, std::ofstream& log) {
    // The original 2.4-GHz loopback source invokes only set_freq_band(), with
    // no explicit Nyquist write and no post-command register reads.  The
    // mandatory 10-ms guard is applied by the shared SSB guard below, after
    // this call and before the RX-disabled priming waveform.
    radio.control->set_freq_band(create_converter_config(cfg));
    write_log(log,
              "Source-faithful 2.4-GHz order: one set_freq_band command "
              "after SSB load; no generic outer RX reset, Nyquist rewrite, "
              "or readback command before the priming TX.");
}

void configure_rfdc_platform(const RunnerConfig& cfg, RunRecord& record,
                             helix::helix& radio, std::ofstream& log) {
    std::vector<helix::converter_conf> conv_conf = create_converter_config(cfg);
    for (int pass = 1; pass <= cfg.rfdc_program_passes; ++pass) {
        radio.control->set_nyquist_zone(RFDC_DAC_TYPE, 0, 0, cfg.nyquist_zone);
        radio.control->set_nyquist_zone(RFDC_ADC_TYPE, 2, 0, cfg.nyquist_zone);
        std::this_thread::sleep_for(std::chrono::milliseconds(cfg.rfdc_settle_ms));
        radio.control->set_freq_band(conv_conf);
        std::this_thread::sleep_for(std::chrono::milliseconds(cfg.rfdc_settle_ms));
        write_log(log, "RFDC programming pass " + std::to_string(pass) + "/" +
                       std::to_string(cfg.rfdc_program_passes) + " completed.");
    }
    if (cfg.verify_rfdc_readback) {
        verify_rfdc_registers(cfg, record, radio, log);
    } else {
        write_log(log, "WARNING: RFDC raw readback was explicitly skipped.");
    }
    // The same control registers select both BW_MODE_HIGH and BW_MODE_LOW
    // datapaths.  Read them back for every live profile so an A/B bandwidth
    // comparison cannot mistake an unverified high-band programming state for
    // a waveform or RF-path effect.
    verify_pl_configuration_registers(cfg, record, radio, log);
    std::ostringstream rf_log;
    rf_log << "Requested RF profile " << rf_profile_summary(cfg)
           << "; DAC(0,0) NCO=" << cfg.dac_nco_request_mhz
           << " MHz, ADC(2,0) NCO=" << cfg.adc_nco_request_mhz << " MHz.";
    write_log(log, rf_log.str());
    write_log(log, "RFDC commands are fire-and-forget; raw register readback is the host-side verification boundary.");
}

void configure_platform(const RunnerConfig& cfg, RunRecord& record,
                        helix::helix& radio, std::ofstream& log) {
    // Ensure that no receive capture is active while RFDC parity/NCO changes.
    configure_digital_platform(cfg, radio);
    configure_rfdc_platform(cfg, record, radio, log);
    // configure_radio() writes the eleven LDPC AXI-Lite words using
    // fire-and-forget UDP commands.  Two explicit reads per word are the
    // completion/receipt boundary; no TX path may proceed without it.
    verify_ldpc_register_receipts(
        radio, record, "post_digital_and_rfdc_configuration", log);
}

void verify_ldpc_handshake_observability_capability(
    const RunnerConfig& cfg, RunRecord& record, helix::helix& radio,
    std::ofstream& log) {
    if (!cfg.require_ldpc_handshake_observability) return;

    record.ldpc_handshake_observability_preflight_performed = true;
    try {
        const uint32_t magic_and_flags = read_stable_register(
            radio,
            RX_LDCP_DECODER_ADDR + RX_LDPC_OBSERVABILITY_MAGIC_OFFSET,
            "LDPC RX6 observability magic/version");
        record.ldpc_handshake_observability_magic_and_flags =
            magic_and_flags;
        if ((magic_and_flags & kLdpcHandshakeObservabilityMagicMask) !=
            kLdpcHandshakeObservabilityMagicMasked) {
            throw std::runtime_error(
                "expected masked magic " +
                hex_value(kLdpcHandshakeObservabilityMagicMasked, 8) +
                ", got " + hex_value(magic_and_flags, 8));
        }
        record.ldpc_handshake_observability_preflight_passed = true;
        write_log(log,
                  "LDPC RX6 observability preflight passed; magic/flags=" +
                      hex_value(magic_and_flags, 8) + ".");
    } catch (const std::exception& ex) {
        record.ldpc_handshake_observability_preflight_error = ex.what();
        throw std::runtime_error(
            "LDPC RX6 observability preflight failed before any TX: " +
            record.ldpc_handshake_observability_preflight_error);
    }
}

void capture_ldpc_handshake_snapshot(
    const RunnerConfig& cfg, RunRecord& record, helix::helix& radio,
    int packet_index, std::ofstream& log) {
    if (cfg.rx_split != SPLIT_6) return;
    if (!cfg.require_ldpc_handshake_observability) return;

    RunRecord::LdpcHandshakeSnapshot snapshot;
    snapshot.packet_index = packet_index;
    try {
        snapshot.magic_and_flags = read_stable_register(
            radio,
            RX_LDCP_DECODER_ADDR + RX_LDPC_OBSERVABILITY_MAGIC_OFFSET,
            "LDPC RX6 observability magic/flags");
        if ((snapshot.magic_and_flags & kLdpcHandshakeObservabilityMagicMask) !=
            kLdpcHandshakeObservabilityMagicMasked) {
            throw std::runtime_error(
                "LDPC RX6 observability magic changed after preflight: " +
                hex_value(snapshot.magic_and_flags, 8));
        }
        snapshot.accepted_beats = read_stable_register(
            radio,
            RX_LDCP_DECODER_ADDR + RX_LDPC_ACCEPTED_COUNT_OFFSET,
            "LDPC accepted-beat counter");
        snapshot.stalled_cycles = read_stable_register(
            radio,
            RX_LDCP_DECODER_ADDR + RX_LDPC_STALLED_COUNT_OFFSET,
            "LDPC stalled-cycle counter");
        snapshot.lastin_snapshot = read_stable_register(
            radio,
            RX_LDCP_DECODER_ADDR + RX_LDPC_LASTIN_SNAPSHOT_OFFSET,
            "LDPC lastIn/state snapshot");
        constexpr std::array<uint32_t, 3> kCbInputOffsets = {
            RX_LDPC_CB0_INPUT_OFFSET,
            RX_LDPC_CB1_INPUT_OFFSET,
            RX_LDPC_CB2_INPUT_OFFSET,
        };
        constexpr std::array<uint32_t, 3> kCbZeroValueOffsets = {
            RX_LDPC_CB0_ZERO_VALUE_BYTES_OFFSET,
            RX_LDPC_CB1_ZERO_VALUE_BYTES_OFFSET,
            RX_LDPC_CB2_ZERO_VALUE_BYTES_OFFSET,
        };
        for (size_t cb = 0; cb < kCbInputOffsets.size(); ++cb) {
            snapshot.cb_input.at(cb) = read_stable_register(
                radio, RX_LDCP_DECODER_ADDR + kCbInputOffsets.at(cb),
                "LDPC SD-FEC input CB" + std::to_string(cb));
            snapshot.cb_zero_value_bytes.at(cb) = read_stable_register(
                radio,
                RX_LDCP_DECODER_ADDR + kCbZeroValueOffsets.at(cb),
                "LDPC literal-zero input bytes CB" + std::to_string(cb));
        }
        snapshot.performed = true;
        write_log(
            log,
            "LDPC handshake snapshot packet " +
                std::to_string(packet_index) + ": accepted=" +
                std::to_string(snapshot.accepted_beats) + " stalled=" +
                std::to_string(snapshot.stalled_cycles) + " lastIn=" +
                hex_value(snapshot.lastin_snapshot, 8) + ".");
    } catch (const std::exception& ex) {
        snapshot.error = ex.what();
        write_log(
            log,
            "LDPC handshake snapshot packet " +
                std::to_string(packet_index) + " failed: " +
                snapshot.error);
    }
    record.ldpc_handshake_snapshots.push_back(snapshot);
}

void run_loopback(const RunnerConfig& cfg, RunRecord& record, std::ofstream& log) {
    record.capture_status = "running";
    if (cfg.realtime) {
        apply_scheduler_request_and_capture(record, log);
    }

    resolve_and_validate_waveforms(cfg, record);
    compute_and_verify_artifact_hashes(cfg, record);

    write_log(log, "Reading SSB waveform: " + record.ssb_waveform);
    std::vector<int16_t> ssb = load_waveform_from_file(record.ssb_waveform);
    if (ssb.empty()) {
        throw std::runtime_error("SSB waveform parsed as empty: " + record.ssb_waveform);
    }
    record.ssb_sample_count = ssb.size();
    record.ssb_payload_bytes = ssb.size() * sizeof(int16_t);

    write_log(log, "Reading TX waveform: " + record.tx_waveform);
    std::vector<int16_t> tx_data = load_waveform_from_file(record.tx_waveform);
    if (tx_data.empty()) {
        throw std::runtime_error("TX waveform parsed as empty: " + record.tx_waveform);
    }
    record.tx_sample_count = tx_data.size();
    record.tx_payload_bytes = tx_data.size() * sizeof(int16_t);

    write_log(log, "Connecting to RFSoC at " + cfg.ip);
    auto radio = helix::helix(cfg.ip.c_str());
    if (cfg.source_faithful_2p4_order) {
        // Keep the ordering and command surface of examples/loopback_test.cpp
        // separate from both the generic path and the later 5.25-GHz
        // direct-loopback-order reconstruction.
        configure_digital_platform_source_faithful_2p4(cfg, radio);
        radio.control->load_SSB(ssb);
        configure_rfdc_source_faithful_2p4(cfg, radio, log);
        write_log(log,
                  "Source-faithful 2.4-GHz order selected: SSB then one "
                  "frequency command, 10-ms guard, RX-disabled priming TX, "
                  "continuous RX, and immediate measured packet 0.");
    } else if (cfg.direct_loopback_order) {
        // This is intentionally the order in directrf_OTA_loopback_test.cpp:
        // configure digital control, load SSB, complete RFDC settling, wait
        // 10 ms, prime TX, enable RX, then send the first measured grid.
        // Do not merge it with the generic instrumented ordering.
        configure_digital_platform(cfg, radio);
        radio.control->load_SSB(ssb);
        configure_rfdc_platform(cfg, record, radio, log);
        verify_ldpc_register_receipts(
            radio, record, "post_direct_order_digital_configuration", log);
        write_log(log, "Direct-loopback order selected: SSB loaded before RFDC programming; measured packet 0 follows RX enable without an added settle.");
    } else {
        configure_platform(cfg, record, radio, log);
        radio.control->load_SSB(ssb);
    }
    // This optional capability check is intentionally after the digital
    // configuration and before every warm-up/measurement TX.  A legacy or
    // mismatched BOOT therefore fails closed rather than producing zeroes
    // that could be mistaken for RTL evidence.
    verify_ldpc_handshake_observability_capability(cfg, record, radio, log);
    if (cfg.bandwidth_mode == BW_MODE_LOW) {
        verify_ssb_lbm_registers(
            record.ssb_sample_count, record, radio, log);
    }
    if (cfg.ssb_post_load_settle_ms > 0) {
        // The current bare-metal loadSSB command acknowledges before it has
        // received the UDP payload and completed the LBM DMA transaction.
        // A non-zero guard is therefore required when an experiment must
        // prove a control sequence in which SSB state is established before
        // the first TX trigger.  Default zero preserves the generic runner's
        // legacy behavior; the historical DirectRF loopback sequence instead
        // requires a 10-ms guard plus its separate priming TX step.
        write_log(log, "Waiting " +
                       std::to_string(cfg.ssb_post_load_settle_ms) +
                       " ms after SSB load before any TX trigger.");
        std::this_thread::sleep_for(
            std::chrono::milliseconds(cfg.ssb_post_load_settle_ms));
    }

    auto radio_parameters = radio.control->get_radio_config();
    record.rx_bytes_per_packet = radio.control->get_num_of_rx_bytes(cfg.rx_split);
    if (cfg.expected_rx_bytes_per_packet != 0 &&
        record.rx_bytes_per_packet != cfg.expected_rx_bytes_per_packet) {
        throw std::runtime_error(
            "Configured RX packet size " +
            std::to_string(record.rx_bytes_per_packet) +
            " does not match wrapper contract " +
            std::to_string(cfg.expected_rx_bytes_per_packet));
    }
    record.channel_estimation_bytes_per_packet = radio_parameters->ofdm.num_sc * 4;
    record.pre_ce_grid_bytes_per_packet = cfg.pre_ce_enable
        ? radio_parameters->ofdm.num_sc *
              radio_parameters->ofdm.num_OFDM_syms * 4U
        : 0U;
    helix::slot_str rx_data(record.rx_bytes_per_packet,
                            record.channel_estimation_bytes_per_packet,
                            record.pre_ce_grid_bytes_per_packet);

    auto pulse_rx_rearm = [&](PacketControlTimeline& timeline) {
        timeline.rearm_applied = true;
        timeline.rx_disable_command_ns = monotonic_timestamp_ns();
        radio.control->enable_rx_radio(false);
        timeline.rx_disable_return_ns = monotonic_timestamp_ns();
        std::this_thread::sleep_for(
            std::chrono::microseconds(cfg.rx_rearm_us));
        timeline.rx_enable_command_ns = monotonic_timestamp_ns();
        radio.control->enable_rx_radio(true);
        timeline.rx_enable_return_ns = monotonic_timestamp_ns();
        std::this_thread::sleep_for(
            std::chrono::microseconds(cfg.rx_rearm_us));
    };

    // This is the last operation before the first possible TX trigger.  Any
    // queued data/metadata belongs to an earlier experiment and invalidates
    // this run even though the datagrams are removed here.
    drain_bound_receive_queues_or_throw(record, radio, log);
    for (int i = 0; i < cfg.warmup_packets; ++i) {
        if (!radio.stream->transmit(tx_data.data(), tx_data.size() * sizeof(int16_t))) {
            throw std::runtime_error("Warm-up TX trigger/data send failed");
        }
        record.transmitted_waveforms++;
    }
    radio.control->enable_rx_radio(true);
    if (cfg.initial_rx_settle_us > 0) {
        write_log(log, "Waiting " + std::to_string(cfg.initial_rx_settle_us) +
                       " us after initial RX enable before the first "
                       "RX-visible startup or measured TX.");
        std::this_thread::sleep_for(
            std::chrono::microseconds(cfg.initial_rx_settle_us));
    }

    try {
        for (int startup_index = 0;
             startup_index < cfg.rx_visible_startup_packets;
             ++startup_index) {
            PacketControlTimeline timeline;
            if (startup_index == 0 &&
                cfg.rearm_before_startup_acquisition) {
                pulse_rx_rearm(timeline);
            }

            const NicSnapshot nic_before =
                capture_nic_snapshot(record.network_interface);
            timeline.tx_start_ns = monotonic_timestamp_ns();
            if (!radio.stream->transmit(
                    tx_data.data(), tx_data.size() * sizeof(int16_t))) {
                record.startup_acquisition_failures++;
                throw std::runtime_error(
                    "RX-visible startup TX trigger/data send failed for "
                    "startup packet " +
                    std::to_string(startup_index));
            }
            timeline.tx_complete_ns = monotonic_timestamp_ns();
            record.transmitted_waveforms++;
            timeline.receive_start_ns = monotonic_timestamp_ns();
            const bool receive_ok = radio.stream->receive(
                &rx_data, record.rx_bytes_per_packet,
                cfg.ce_enable, cfg.energy_enable, cfg.cfo_enable,
                cfg.pre_ce_enable);
            timeline.receive_complete_ns = monotonic_timestamp_ns();
            if (cfg.pre_ce_enable) {
                // Read while RX/packetizer reset is still deasserted.  The
                // final fail-safe disable below intentionally clears these
                // cumulative counters.
                capture_pre_ce_debug_status(
                    record, radio,
                    "post_startup_receive_" +
                        std::to_string(startup_index),
                    -1, log);
            }
            const NicSnapshot nic_after =
                capture_nic_snapshot(record.network_interface);
            save_transport_report(
                record, cfg, startup_index, rx_data.transport, timeline,
                nic_before, nic_after,
                "rx_visible_startup_discard",
                "Startup_discard_" + std::to_string(startup_index));

            if (rx_data.transport.desynchronized) {
                record.transport_desynchronizations++;
                record.startup_acquisition_failures++;
                throw std::runtime_error(
                    "RX transport desynchronized during startup acquisition " +
                    std::to_string(startup_index) + ": " +
                    helix::udp_receive_status_name(
                        rx_data.transport.status) +
                    (rx_data.transport.error.empty()
                        ? std::string()
                        : " (" + rx_data.transport.error + ")"));
            }
            if (!receive_ok ||
                rx_data.data.size() != record.rx_bytes_per_packet) {
                record.startup_acquisition_failures++;
                throw std::runtime_error(
                    "RX-visible startup acquisition " +
                    std::to_string(startup_index) +
                    " did not produce one complete packet; measured capture "
                    "will not start");
            }

            record.startup_acquisitions_received++;
            record.startup_discarded_bytes += rx_data.data.size();
            write_log(
                log,
                "RX-visible startup packet " +
                    std::to_string(startup_index) + " received completely (" +
                    std::to_string(rx_data.data.size()) +
                    " bytes) and deliberately discarded; no raw Packet file "
                    "was written.");
            rx_data.data.assign(record.rx_bytes_per_packet, 0);
            rx_data.channel_estimation.assign(
                record.channel_estimation_bytes_per_packet, 0);
            rx_data.pre_ce_grid.assign(
                record.pre_ce_grid_bytes_per_packet, 0);
            std::this_thread::sleep_for(
                std::chrono::microseconds(cfg.inter_packet_us));
        }

        for (int i = 0; i < cfg.packets; ++i) {
            PacketControlTimeline timeline;
            if (i > 0) {
                if (cfg.reinit_platform_per_packet) {
                    radio.control->enable_rx_radio(false);
                    if (!radio.control->init_platform()) {
                        throw std::runtime_error(
                            "TX/RX platform re-init failed before packet " + std::to_string(i));
                    }
                    std::this_thread::sleep_for(
                        std::chrono::microseconds(cfg.rx_rearm_us));
                    if (cfg.reconfigure_radio_per_packet) {
                        configure_platform(cfg, record, radio, log);
                    } else if (cfg.reconfigure_digital_per_packet) {
                        configure_digital_platform(cfg, radio);
                        verify_ldpc_register_receipts(
                            radio, record,
                            "post_per_packet_digital_reconfiguration_" +
                                std::to_string(i),
                            log);
                    } else {
                        // Even without a requested rewrite, initPlatform
                        // toggles the TX/RX hard-reset domain.  Re-establish
                        // the stored LDPC image as an observed fact before
                        // allowing the next packet to transmit.
                        verify_ldpc_register_receipts(
                            radio, record,
                            "post_per_packet_platform_reinit_" +
                                std::to_string(i),
                            log);
                    }
                    // initPlatform also drives LBM_START low. Reloading the
                    // already-selected SSB is required before RX can sync.
                    radio.control->load_SSB(ssb);
                    radio.control->enable_rx_radio(true);
                    std::this_thread::sleep_for(
                        std::chrono::microseconds(cfg.rx_rearm_us));
                } else if (cfg.reconfigure_digital_per_packet) {
                    configure_digital_platform(cfg, radio);
                    verify_ldpc_register_receipts(
                        radio, record,
                        "post_per_packet_digital_reconfiguration_" +
                            std::to_string(i),
                        log);
                    radio.control->load_SSB(ssb);
                    std::this_thread::sleep_for(
                        std::chrono::microseconds(cfg.rx_rearm_us));
                    radio.control->enable_rx_radio(true);
                    std::this_thread::sleep_for(
                        std::chrono::microseconds(cfg.rx_rearm_us));
                } else if (cfg.rearm_rx_per_packet) {
                    pulse_rx_rearm(timeline);
                }
            } else if (cfg.rearm_before_first_packet) {
                pulse_rx_rearm(timeline);
            }
            const NicSnapshot nic_before =
                capture_nic_snapshot(record.network_interface);
            if (cfg.arm_rx_before_tx) {
                timeline.rx_stream_prearm_applied = true;
                timeline.rx_stream_arm_command_ns = monotonic_timestamp_ns();
                const bool arm_ok = radio.stream->arm_receive(
                    record.rx_bytes_per_packet,
                    cfg.ce_enable, cfg.energy_enable, cfg.cfo_enable, 1,
                    cfg.pre_ce_enable);
                timeline.rx_stream_arm_return_ns = monotonic_timestamp_ns();
                if (!arm_ok) {
                    throw std::runtime_error(
                        "RX pre-arm trigger failed for packet " +
                        std::to_string(i));
                }
                if (cfg.rx_prearm_settle_us > 0) {
                    write_log(
                        log,
                        "RX stream pre-armed for packet " +
                            std::to_string(i) + "; waiting " +
                            std::to_string(cfg.rx_prearm_settle_us) +
                            " us before TX.");
                    std::this_thread::sleep_for(
                        std::chrono::microseconds(cfg.rx_prearm_settle_us));
                }
            }
            timeline.tx_start_ns = monotonic_timestamp_ns();
            if (!radio.stream->transmit(tx_data.data(), tx_data.size() * sizeof(int16_t))) {
                throw std::runtime_error("TX trigger/data send failed for packet " + std::to_string(i));
            }
            timeline.tx_complete_ns = monotonic_timestamp_ns();
            record.transmitted_waveforms++;
            timeline.receive_start_ns = monotonic_timestamp_ns();
            const bool receive_ok = cfg.arm_rx_before_tx
                ? radio.stream->collect_armed_receive(
                    &rx_data, record.rx_bytes_per_packet,
                    cfg.ce_enable, cfg.energy_enable, cfg.cfo_enable,
                    cfg.pre_ce_enable)
                : radio.stream->receive(
                    &rx_data, record.rx_bytes_per_packet,
                    cfg.ce_enable, cfg.energy_enable, cfg.cfo_enable,
                    cfg.pre_ce_enable);
            timeline.receive_complete_ns = monotonic_timestamp_ns();
            // These passive counters are reset by the RX trigger.  Read them
            // immediately after the corresponding receive returns, before
            // the next trigger can erase the per-packet evidence.  A failed
            // counter read is recorded by the helper and never replaces the
            // packet/transport outcome.
            capture_ldpc_handshake_snapshot(cfg, record, radio, i, log);
            if (cfg.pre_ce_enable) {
                // Snapshot before fail-safe RX disable/reset and before any
                // metadata-failure branch can continue to the next packet.
                capture_pre_ce_debug_status(
                    record, radio, "post_receive", i, log);
            }
            const NicSnapshot nic_after =
                capture_nic_snapshot(record.network_interface);
            save_transport_report(
                record, cfg, i, rx_data.transport, timeline,
                nic_before, nic_after);
            if (rx_data.transport.desynchronized) {
                record.transport_desynchronizations++;
                throw std::runtime_error(
                    "RX transport desynchronized at packet " +
                    std::to_string(i) + ": " +
                    helix::udp_receive_status_name(rx_data.transport.status) +
                    (rx_data.transport.error.empty()
                        ? std::string()
                        : " (" + rx_data.transport.error + ")"));
            }

            if (!receive_ok) {
                record.receive_failures++;
                if (rx_data.transport.status ==
                        helix::udp_receive_status::complete &&
                    rx_data.data.size() == record.rx_bytes_per_packet) {
                    fs::path packet_path = record.raw_dir /
                        ("Packet_" + std::to_string(i) + ".bin");
                    save_packet(record, packet_path, rx_data.data);
                    record.received_packets++;
                    write_log(
                        log,
                        "RX packet " + std::to_string(i) +
                            " data transport completed, but metadata "
                            "validation failed; preserved the raw payload.");
                } else {
                    write_log(
                        log,
                        "RX packet " + std::to_string(i) +
                            " timed out or failed data validation.");
                }
                rx_data.data.assign(record.rx_bytes_per_packet, 0);
                rx_data.channel_estimation.assign(record.channel_estimation_bytes_per_packet, 0);
                rx_data.pre_ce_grid.assign(record.pre_ce_grid_bytes_per_packet, 0);
                std::this_thread::sleep_for(std::chrono::microseconds(cfg.inter_packet_us));
                continue;
            }

            if (rx_data.data.size() == record.rx_bytes_per_packet) {
                fs::path packet_path = record.raw_dir / ("Packet_" + std::to_string(i) + ".bin");
                save_packet(record, packet_path, rx_data.data);
                record.received_packets++;
                if (cfg.ce_enable && !rx_data.channel_estimation.empty()) {
                    fs::path ce_path = record.metadata_dir / ("Channel_Est_" + std::to_string(i) + ".bin");
                    save_channel_estimation(record, ce_path, rx_data.channel_estimation);
                    record.valid_channel_estimation_packets++;
                }
                if (cfg.pre_ce_enable && !rx_data.pre_ce_grid.empty()) {
                    fs::path pre_ce_path = record.metadata_dir /
                        ("Pre_CE_Grid_" + std::to_string(i) + ".bin");
                    save_pre_ce_grid(record, pre_ce_path,
                                     rx_data.pre_ce_grid);
                    record.valid_pre_ce_grid_packets++;
                }
                if (cfg.energy_enable) {
                    record.signal_power.push_back(rx_data.signal_pow);
                    record.noise_power.push_back(rx_data.noise_pow);
                }
                if (cfg.cfo_enable) {
                    record.cfo_hz.push_back(rx_data.cfo);
                }
            }

            rx_data.data.assign(record.rx_bytes_per_packet, 0);
            rx_data.channel_estimation.assign(record.channel_estimation_bytes_per_packet, 0);
            rx_data.pre_ce_grid.assign(record.pre_ce_grid_bytes_per_packet, 0);
            std::this_thread::sleep_for(std::chrono::microseconds(cfg.inter_packet_us));
        }
    } catch (...) {
        radio.control->enable_rx_radio(false);
        throw;
    }

    radio.control->enable_rx_radio(false);
    write_log(log, "Loopback capture finished. Received " + std::to_string(record.received_packets) +
                   "/" + std::to_string(cfg.packets) + " packets.");
    if (record.received_packets == cfg.packets &&
        record.receive_failures == 0) {
        record.capture_status = "complete";
    } else if (record.received_packets == 0) {
        record.capture_status = "no_packets";
    } else {
        record.capture_status = "partial";
    }
}

void enforce_p0_sequence_transport_or_throw(
    RunRecord& record,
    const SequenceEntry& entry,
    RunRecord::SequenceReceiveRecord& receive_record,
    const helix::udp_receive_report& report,
    bool receive_ok,
    size_t received_data_size) {
    receive_record.expected_bytes = report.expected_bytes;
    receive_record.observed_bytes = report.received_bytes;
    receive_record.transport_status =
        helix::udp_receive_status_name(report.status);
    receive_record.transport_complete =
        receive_ok && report.status == helix::udp_receive_status::complete &&
        !report.desynchronized &&
        received_data_size == record.rx_bytes_per_packet;
    if (receive_record.transport_complete) return;

    record.receive_failures++;
    if (report.desynchronized) {
        record.transport_desynchronizations++;
    }
    throw std::runtime_error(
        "P0 fail-stop transport error for " + entry.capture_name + ": " +
        receive_record.transport_status +
        (report.error.empty() ? std::string() : " (" + report.error + ")"));
}

void maybe_inject_p0_host_transport_failure(
    const SequencePlan& plan, RunRecord& record) {
    const char* value = std::getenv("HELIX_P0_TEST_TRANSPORT_FAIL_AT");
    if (value == nullptr) return;
    size_t parsed = 0;
    int position = -1;
    try {
        position = std::stoi(value, &parsed);
    } catch (const std::exception&) {
        throw std::runtime_error(
            "HELIX_P0_TEST_TRANSPORT_FAIL_AT must be an integer within the "
            "validated sequence");
    }
    if (parsed != std::string(value).size() || position < 0 ||
        static_cast<size_t>(position) >= plan.entries.size()) {
        throw std::runtime_error(
            "HELIX_P0_TEST_TRANSPORT_FAIL_AT must be in range 0.." +
            std::to_string(plan.entries.size() - 1U));
    }
    // Test-only, dry-run-only injection.  It calls the exact fail-stop policy
    // used by the live sequence loop, without opening a socket or touching
    // hardware.  A thrown failure must leave all later entries unattempted.
    record.rx_bytes_per_packet = 2904U;
    auto& receive = record.sequence_receives[static_cast<size_t>(position)];
    receive.attempted = true;
    helix::udp_receive_report report;
    report.status = helix::udp_receive_status::timeout_partial;
    report.error = "injected host-only partial transport";
    report.expected_bytes = 2904U;
    report.received_bytes = 1024U;
    report.desynchronized = true;
    enforce_p0_sequence_transport_or_throw(
        record, plan.entries[static_cast<size_t>(position)], receive, report,
        false, report.received_bytes);
    throw std::runtime_error(
        "Internal error: P0 transport failure injection did not fail-stop");
}

void run_loopback_sequence(const RunnerConfig& cfg,
                           const SequencePlan& plan,
                           RunRecord& record,
                           std::ofstream& log) {
    record.capture_status = "running";
    if (cfg.realtime) {
        apply_scheduler_request_and_capture(record, log);
    }
    if (!record.sequence_validated ||
        plan.entries.size() != plan.expected_entry_count() ||
        record.sequence_receives.size() != plan.expected_entry_count()) {
        throw std::runtime_error(
            "P0 sequence was not fully validated before hardware connection");
    }

    write_log(log, "Connecting to RFSoC at " + cfg.ip);
    auto radio = helix::helix(cfg.ip.c_str());
    configure_platform(cfg, record, radio, log);
    radio.control->load_SSB(plan.ssb.int16_samples);
    if (cfg.ssb_post_load_settle_ms > 0) {
        std::this_thread::sleep_for(
            std::chrono::milliseconds(cfg.ssb_post_load_settle_ms));
    }

    const auto radio_parameters = radio.control->get_radio_config();
    record.rx_bytes_per_packet =
        radio.control->get_num_of_rx_bytes(cfg.rx_split);
    if (record.rx_bytes_per_packet != 2904U ||
        record.rx_bytes_per_packet != cfg.expected_rx_bytes_per_packet) {
        throw std::runtime_error(
            "P0 RX6 packet size must read back as exactly 2904 bytes; got " +
            std::to_string(record.rx_bytes_per_packet));
    }
    record.channel_estimation_bytes_per_packet =
        radio_parameters->ofdm.num_sc * 4;
    helix::slot_str rx_data(
        record.rx_bytes_per_packet,
        record.channel_estimation_bytes_per_packet);

    drain_bound_receive_queues_or_throw(record, radio, log);
    const int64_t initial_rx_enable_command_ns = monotonic_timestamp_ns();
    radio.control->enable_rx_radio(true);
    const int64_t initial_rx_enable_return_ns = monotonic_timestamp_ns();
    if (cfg.initial_rx_settle_us > 0) {
        write_log(
            log,
            "P0 sequence RX enabled; waiting " +
                std::to_string(cfg.initial_rx_settle_us) +
                " us before the RX-visible priming acquisition.");
        std::this_thread::sleep_for(
            std::chrono::microseconds(cfg.initial_rx_settle_us));
    }
    try {
        for (size_t position = 0; position < plan.entries.size(); ++position) {
            const SequenceEntry& entry = plan.entries[position];
            auto& receive_record = record.sequence_receives[position];
            receive_record.attempted = true;
            PacketControlTimeline timeline;
            if (position == 0U) {
                // Preserve the one-time continuous-RX enable boundary in the
                // Priming transport report.  Later entries intentionally keep
                // these fields at zero because RX remains enabled throughout
                // the validated standard or transition-diagnostic sequence.
                timeline.rx_enable_command_ns =
                    initial_rx_enable_command_ns;
                timeline.rx_enable_return_ns =
                    initial_rx_enable_return_ns;
            }
            timeline.rx_stream_prearm_applied = true;
            timeline.rx_stream_arm_command_ns = monotonic_timestamp_ns();
            const bool arm_ok = radio.stream->arm_receive(
                record.rx_bytes_per_packet, false, false, false);
            timeline.rx_stream_arm_return_ns = monotonic_timestamp_ns();
            if (!arm_ok) {
                receive_record.transport_status = "arm_failed";
                throw std::runtime_error(
                    "P0 RX arm failed for " + entry.capture_name);
            }
            if (cfg.rx_prearm_settle_us > 0) {
                std::this_thread::sleep_for(
                    std::chrono::microseconds(cfg.rx_prearm_settle_us));
            }

            const NicSnapshot nic_before =
                capture_nic_snapshot(record.network_interface);
            timeline.tx_start_ns = monotonic_timestamp_ns();
            if (!radio.stream->transmit(
                    const_cast<int16_t*>(
                        entry.waveform.int16_samples.data()),
                    entry.waveform.int16_samples.size() * sizeof(int16_t))) {
                receive_record.transport_status = "tx_failed";
                throw std::runtime_error(
                    "P0 TX failed for " + entry.capture_name);
            }
            timeline.tx_complete_ns = monotonic_timestamp_ns();
            record.transmitted_waveforms++;
            timeline.receive_start_ns = monotonic_timestamp_ns();
            const bool receive_ok = radio.stream->collect_armed_receive(
                &rx_data, record.rx_bytes_per_packet, false, false, false);
            timeline.receive_complete_ns = monotonic_timestamp_ns();
            const NicSnapshot nic_after =
                capture_nic_snapshot(record.network_interface);
            const std::string transport_stem =
                entry.role == "priming"
                    ? "Priming"
                    : (entry.role == "transition"
                           ? "Transition"
                           : "Packet_" +
                                 std::to_string(entry.packet_index));
            save_transport_report(
                record, cfg, entry.packet_index, rx_data.transport, timeline,
                nic_before, nic_after, entry.role, transport_stem);
            const fs::path report_path =
                record.transport_dir /
                (transport_stem + "_transport.json");
            receive_record.transport_report =
                published_relative_to_cwd(record, report_path);
            enforce_p0_sequence_transport_or_throw(
                record, entry, receive_record, rx_data.transport,
                receive_ok, rx_data.data.size());

            const fs::path capture_path = record.raw_dir / entry.capture_name;
            save_sequence_packet(record, capture_path, rx_data.data);
            receive_record.capture_saved = true;
            if (entry.role == "priming") {
                record.priming_received++;
            } else if (entry.role == "transition") {
                record.transition_received++;
            } else if (entry.role == "measured") {
                record.received_packets++;
            } else {
                throw std::runtime_error(
                    "P0 live sequence encountered an unvalidated role");
            }
            rx_data.data.assign(record.rx_bytes_per_packet, 0);
            rx_data.channel_estimation.assign(
                record.channel_estimation_bytes_per_packet, 0);
            if (position + 1U != plan.entries.size() &&
                cfg.inter_packet_us > 0) {
                std::this_thread::sleep_for(
                    std::chrono::microseconds(cfg.inter_packet_us));
            }
        }
    } catch (...) {
        radio.control->enable_rx_radio(false);
        throw;
    }
    radio.control->enable_rx_radio(false);

    const int expected_transition = plan.has_transition() ? 1 : 0;
    const int expected_transmissions =
        static_cast<int>(plan.expected_entry_count());
    if (record.priming_received != 1 ||
        record.transition_received != expected_transition ||
        record.received_packets != 5 ||
        record.transmitted_waveforms != expected_transmissions) {
        throw std::runtime_error(
            plan.has_transition()
                ? "P0 transition sequence did not complete the exact "
                  "1 priming + 1 transition + 5 measured contract"
                : "P0 sequence did not complete the exact 1 priming + "
                  "5 measured contract");
    }
    record.capture_status = "complete";
    if (plan.has_transition()) {
        write_log(
            log,
            "P0 transition capture complete: priming 1/1, transition 1/1, "
            "measured 5/5; seven transmissions using six distinct artifacts.");
    } else {
        write_log(
            log,
            "P0 sequence capture complete: priming 1/1, measured 5/5; "
            "six distinct waveforms transmitted.");
    }
}

void run_preflight(const RunnerConfig& cfg, RunRecord& record, std::ofstream& log) {
    record.capture_status = "running";
    write_log(log, "Preflight-only mode: no SSB/TX waveform will be loaded or transmitted.");
    // A no-TX hardware preflight still validates the complete immutable
    // profile/artifact contract before touching the board.  It deliberately
    // does not load or stream the validated waveforms.
    if (cfg.bandwidth_mode == BW_MODE_LOW) {
        resolve_and_validate_bw_low_profile(cfg, record);
        compute_and_verify_artifact_hashes(cfg, record);
    }
    write_log(log, "Connecting to RFSoC at " + cfg.ip);
    auto radio = helix::helix(cfg.ip.c_str());
    configure_platform(cfg, record, radio, log);
    if (record.sequence_validated) {
        record.rx_bytes_per_packet =
            radio.control->get_num_of_rx_bytes(cfg.rx_split);
        if (record.rx_bytes_per_packet != 2904U) {
            throw std::runtime_error(
                "P0 preflight RX6 size readback must be 2904 bytes; got " +
                std::to_string(record.rx_bytes_per_packet));
        }
        write_log(
            log,
            "P0 RX6 packet-size readback passed: 2904 bytes; local pinned "
            "BOOT/profile/sequence artifacts were already verified before connection.");
    }
    drain_bound_receive_queues_or_throw(record, radio, log);
    // Exercise the RX enable control after RFDC programming/readback without
    // starting a streamer or loading an SSB.  Always return to disabled so a
    // completed preflight cannot leave an unattended receive capture active.
    radio.control->enable_rx_radio(true);
    write_log(log, "Preflight RX enable control asserted (no streamer and no waveform loaded).");
    if (cfg.pre_ce_enable) {
        capture_pre_ce_debug_status(
            record, radio, "preflight_no_tx", -1, log);
    }
    radio.control->enable_rx_radio(false);
    write_log(log, "Preflight RX returned to disabled fail-safe state.");
    if (record.transmitted_waveforms != 0) {
        throw std::runtime_error(
            "Internal error: preflight unexpectedly recorded an RF waveform");
    }
    record.capture_status = "preflight_complete";
    write_log(log, "Hardware preflight completed with zero transmitted waveforms.");
}

void run_sensing_ce(const RunnerConfig& cfg, RunRecord& record, std::ofstream& log) {
    record.capture_status = "running";
    if (cfg.realtime) {
        apply_scheduler_request_and_capture(record, log);
    }

    write_log(log, "Connecting to RFSoC at " + cfg.ip);
    auto radio = helix::helix(cfg.ip.c_str());
    configure_platform(cfg, record, radio, log);

    auto radio_parameters = radio.control->get_radio_config();
    record.rx_bytes_per_packet = radio.control->get_num_of_rx_bytes(cfg.rx_split);
    if (cfg.expected_rx_bytes_per_packet != 0 &&
        record.rx_bytes_per_packet != cfg.expected_rx_bytes_per_packet) {
        throw std::runtime_error(
            "Configured RX packet size " +
            std::to_string(record.rx_bytes_per_packet) +
            " does not match wrapper contract " +
            std::to_string(cfg.expected_rx_bytes_per_packet));
    }
    record.channel_estimation_bytes_per_packet = radio_parameters->ofdm.num_sc * 4;
    helix::slot_str rx_data(record.rx_bytes_per_packet, record.channel_estimation_bytes_per_packet);
    std::vector<uint8_t> flattened_ce;
    flattened_ce.reserve(static_cast<size_t>(cfg.packets) * record.channel_estimation_bytes_per_packet);

    drain_bound_receive_queues_or_throw(record, radio, log);
    radio.control->enable_rx_radio(true);
    try {
        for (int i = 0; i < cfg.packets; ++i) {
            const NicSnapshot nic_before =
                capture_nic_snapshot(record.network_interface);
            const bool receive_ok = radio.stream->receive(
                &rx_data, record.rx_bytes_per_packet, true,
                cfg.energy_enable, cfg.cfo_enable);
            const NicSnapshot nic_after =
                capture_nic_snapshot(record.network_interface);
            const PacketControlTimeline timeline;
            save_transport_report(
                record, cfg, i, rx_data.transport, timeline,
                nic_before, nic_after);
            if (rx_data.transport.desynchronized) {
                record.transport_desynchronizations++;
                throw std::runtime_error(
                    "Sensing RX transport desynchronized at packet " +
                    std::to_string(i) + ": " +
                    helix::udp_receive_status_name(rx_data.transport.status) +
                    (rx_data.transport.error.empty()
                        ? std::string()
                        : " (" + rx_data.transport.error + ")"));
            }
            if (!receive_ok) {
                record.receive_failures++;
                write_log(log, "Sensing RX packet " + std::to_string(i) +
                               " timed out or failed metadata validation.");
                rx_data.data.assign(record.rx_bytes_per_packet, 0);
                rx_data.channel_estimation.assign(record.channel_estimation_bytes_per_packet, 0);
                continue;
            }
            if (rx_data.data.size() == record.rx_bytes_per_packet) {
                fs::path packet_path = record.raw_dir / ("Packet_" + std::to_string(i) + ".bin");
                save_packet(record, packet_path, rx_data.data);
                record.received_packets++;
            }
            if (!rx_data.channel_estimation.empty()) {
                fs::path ce_path = record.metadata_dir / ("Channel_Est_" + std::to_string(i) + ".bin");
                save_channel_estimation(record, ce_path, rx_data.channel_estimation);
                flattened_ce.insert(flattened_ce.end(), rx_data.channel_estimation.begin(), rx_data.channel_estimation.end());
                record.valid_channel_estimation_packets++;
            }
            if (cfg.energy_enable) {
                record.signal_power.push_back(rx_data.signal_pow);
                record.noise_power.push_back(rx_data.noise_pow);
            }
            if (cfg.cfo_enable) {
                record.cfo_hz.push_back(rx_data.cfo);
            }
            rx_data.data.assign(record.rx_bytes_per_packet, 0);
            rx_data.channel_estimation.assign(record.channel_estimation_bytes_per_packet, 0);
        }
    } catch (...) {
        radio.control->enable_rx_radio(false);
        throw;
    }
    radio.control->enable_rx_radio(false);

    if (!flattened_ce.empty()) {
        fs::path ce_path = record.metadata_dir / "Channel_Est_All.bin";
        writeBinaryFile(ce_path.string(), flattened_ce);
        record.channel_estimation_files.push_back(relative_to_cwd(ce_path));
    }

    write_log(log, "Sensing CE capture finished. Received " + std::to_string(record.received_packets) +
                   "/" + std::to_string(cfg.packets) + " packets with CE metadata.");
    if (record.received_packets == cfg.packets &&
        record.valid_channel_estimation_packets == cfg.packets) {
        record.capture_status = "complete";
    } else if (record.received_packets == 0) {
        record.capture_status = "no_packets";
    } else {
        record.capture_status = "partial";
    }
}

} // namespace

int main(int argc, char** argv) {
    try {
        RunnerConfig cfg = parse_args(argc, argv);
        RunRecord record = prepare_result_dirs(cfg);
        write_executed_command(cfg, record);
        populate_expected_rfdc_words(cfg, record);
        record.network_interface = cfg.network_interface.empty()
            ? resolve_network_interface(cfg.ip)
            : cfg.network_interface;
        if (!record.network_interface.empty() &&
            !safe_interface_name(record.network_interface)) {
            throw std::invalid_argument(
                "Invalid --network-interface value: " +
                record.network_interface);
        }
        record.nic_start = capture_nic_snapshot(record.network_interface);
        std::ofstream log(record.log_path);
        if (!log.is_open()) {
            throw std::runtime_error("Could not open log file: " + record.log_path.string());
        }

        // Always record the process state that actually exists.  A dry run
        // never mutates scheduling even when --realtime was requested; live
        // modes update this snapshot immediately after their apply attempt.
        initialize_scheduler_evidence(cfg, record);

        write_log(log, "HELIX experiment runner started.");
        write_log(log, "Result directory: " + record.result_dir.string());
        write_log(
            log,
            "Saved exact command: " +
                record.executed_command_path.string());
        write_log(log, "Selected RF profile " + rf_profile_summary(cfg));
        write_log(
            log,
            "Transport instrumentation: recvmsg(MSG_TRUNC), exact fragment shape, "
            "SO_RXQ_OVFL; route interface=" +
                (record.network_interface.empty()
                    ? std::string("<unresolved>")
                    : record.network_interface));
        if (cfg.rf_path_confirmed) {
            std::ostringstream safety_log;
            safety_log << "RF path confirmed: environment=" << cfg.rf_environment;
            if (cfg.attenuation_db >= 0.0) {
                safety_log << ", attenuation=" << cfg.attenuation_db << " dB";
            }
            write_log(log, safety_log.str());
        }
        if (cfg.hfb_5to6_path_confirmed) {
            write_log(
                log,
                "Operator confirmed physical XM655 HFB 5-6 GHz DAC/ADC ports.");
        }

        try {
            std::optional<SequencePlan> sequence_plan;
            if (!cfg.tx_sequence_manifest_path.empty()) {
                sequence_plan = resolve_and_validate_sequence(cfg, record);
                if (sequence_plan->has_transition()) {
                    write_log(
                        log,
                        "P0 transition diagnostic validated and preloaded "
                        "before hardware: 1 priming + 1 transition + "
                        "5 measured entries; captures Priming.bin, "
                        "Transition.bin, Packet_0.bin..Packet_4.bin.");
                } else {
                    write_log(
                        log,
                        "P0 sequence validated and preloaded before hardware: "
                        "1 priming + 5 measured entries; captures Priming.bin, "
                        "Packet_0.bin..Packet_4.bin.");
                }
            }
            if (!cfg.dry_run) {
                validate_stale_udp_prebind(record);
                write_log(
                    log,
                    "Pre-bind stale UDP queue check passed for HELIX data "
                    "port " +
                        std::to_string(
                            record.stale_udp_queue_preflight_port) +
                        ". Bound data/metadata sockets will be drained and "
                        "checked before any TX/RX trigger.");
            }
            if (cfg.dry_run) {
                if (sequence_plan) {
                    maybe_inject_p0_host_transport_failure(
                        *sequence_plan, record);
                }
                if (cfg.mode == "loopback" && !cfg.preflight_only &&
                    !sequence_plan) {
                    resolve_and_validate_waveforms(cfg, record);
                    compute_and_verify_artifact_hashes(cfg, record);
                    const std::vector<int16_t> ssb = load_waveform_from_file(record.ssb_waveform);
                    const std::vector<int16_t> tx_data = load_waveform_from_file(record.tx_waveform);
                    if (ssb.empty() || tx_data.empty()) {
                        throw std::runtime_error("Dry-run waveform parsing produced an empty waveform");
                    }
                    record.ssb_sample_count = ssb.size();
                    record.ssb_payload_bytes = ssb.size() * sizeof(int16_t);
                    record.tx_sample_count = tx_data.size();
                    record.tx_payload_bytes = tx_data.size() * sizeof(int16_t);
                }
                record.capture_status = "dry_run";
                write_log(log, "Dry run requested; hardware connection skipped.");
            } else if (cfg.preflight_only) {
                if (sequence_plan) {
                    validate_sequence_network_preflight(record);
                    write_log(
                        log,
                        "P0 host network preflight passed: MTU/socket buffers "
                        "valid and stale UDP queue is empty (no socket bound or drained).");
                }
                run_preflight(cfg, record, log);
            } else if (cfg.mode == "loopback") {
                if (sequence_plan) {
                    run_loopback_sequence(
                        cfg, *sequence_plan, record, log);
                } else {
                    run_loopback(cfg, record, log);
                }
            } else if (cfg.mode == "sensing-ce") {
                run_sensing_ce(cfg, record, log);
            }
        } catch (const std::exception& ex) {
            record.capture_status = "failed";
            record.error_message = ex.what();
            record.finished_local = timestamp_string();
            record.nic_end = capture_nic_snapshot(record.network_interface);
            write_log(log, "Run failed: " + record.error_message);
            if (record.atomic_output) {
                try {
                    // A live failure manifest is evidence, not a success
                    // marker.  In particular, preserve partial LDPC read
                    // receipts so timeout/mismatch failures remain
                    // diagnosable.  Host-only P0 validation failures retain
                    // their established marker-only atomic contract.
                    if (!cfg.dry_run) {
                        write_manifest(cfg, record);
                    }
                    if (record.sequence_validated &&
                        (record.sequence_receives.size() == 6U ||
                         record.sequence_receives.size() == 7U)) {
                        write_receive_manifest(record);
                    }
                    write_marker(
                        record.result_dir / "FAILED.json", "FAILED", record);
                    log.flush();
                    fsync_file(record.log_path);
                    fsync_directory(record.result_dir);
                } catch (const std::exception& marker_error) {
                    write_log(
                        log,
                        "Could not finish P0 failure evidence: " +
                            std::string(marker_error.what()));
                }
            } else {
                try {
                    write_manifest(cfg, record);
                    write_log(log, "Wrote failure manifest: " + record.manifest_path.string());
                } catch (const std::exception& manifest_error) {
                    write_log(log, "Could not write failure manifest: " + std::string(manifest_error.what()));
                }
            }
            throw;
        }

        record.finished_local = timestamp_string();
        record.nic_end = capture_nic_snapshot(record.network_interface);
        if (!cfg.dry_run && !cfg.preflight_only && cfg.require_all_packets &&
            record.capture_status != "complete") {
            if (!record.atomic_output) {
                write_manifest(cfg, record);
                write_log(
                    log,
                    "Wrote incomplete-run manifest before returning a "
                    "non-zero status: " + record.manifest_path.string());
            }
            write_log(log, "Not all requested packets were captured; returning exit code 2.");
            return 2;
        }
        if (record.atomic_output) {
            try {
                write_receive_manifest(record);
                write_manifest(cfg, record);
                write_log(
                    log,
                    "P0 success evidence complete; atomically finalizing " +
                        record.final_result_dir.string());
                log.flush();
                if (!log) {
                    throw std::runtime_error("Could not flush P0 run log");
                }
                log.close();
                fsync_file(record.log_path);
                write_marker(
                    record.result_dir / "SUCCESS.json", "SUCCESS", record);
                const bool inject_after_rename =
                    cfg.dry_run && p0_test_failure_injection_enabled(
                        "HELIX_P0_TEST_FAIL_AFTER_FINAL_RENAME");
                finalize_atomic_output(record, inject_after_rename);
            } catch (const std::exception& finalize_error) {
                record.capture_status = "failed";
                record.error_message =
                    "P0 atomic finalization failed: " +
                    std::string(finalize_error.what());
                if (log.is_open()) {
                    write_log(log, record.error_message);
                    log.flush();
                    log.close();
                } else {
                    std::cerr << record.error_message << std::endl;
                }
                try {
                    recover_atomic_output_as_failure(
                        record, record.error_message);
                } catch (const std::exception& recovery_error) {
                    throw std::runtime_error(
                        record.error_message +
                        "; atomic failure recovery also failed: " +
                        recovery_error.what());
                }
                throw std::runtime_error(record.error_message);
            }
        } else {
            write_manifest(cfg, record);
            write_log(log, "Wrote manifest: " + record.manifest_path.string());
        }
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "experiment_runner error: " << ex.what() << std::endl;
        return 1;
    }
}
