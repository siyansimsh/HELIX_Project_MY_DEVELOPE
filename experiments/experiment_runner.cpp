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
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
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
};

constexpr std::array<BwLowProfileAllowance, 5> kBwLowProfileAllowList = {{
    {
        "2p4_qpsk_n145_r490_bw_low_tx7_2x_rx6",
        "9341619a2dd71481893425a3071e3472229a0879e6698afd75a8b7665c60afa0",
        SPLIT_6,
        2904U,
        false,
    },
    {
        "2p4_qpsk_n145_r490_bw_low_tx7_2x_rx8_diag",
        "fccd2a6d6a3be9992485da8f37e1d64ebfefe6fb43e1f0e49ddb1cef6608d07d",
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
    std::string replicate_id;
    int sequence_position = 0;
    std::string attenuator_id;
    std::string boot_image_sha256;
    std::string runner_sha256;
    std::string ssb_sha256;
    std::string tx_sha256;
    std::string mat_reference_sha256;
    std::string waveform_catalog_sha256;
    std::string post_decoder_sha256;
    std::string decoder_self_test_sha256;
    uint32_t expected_rx_bytes_per_packet = 0;
    bool require_all_packets = false;
    bool verify_rfdc_readback = true;
    int rfdc_program_passes = 1;
    int rfdc_settle_ms = 10;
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

struct RunRecord {
    fs::path result_dir;
    fs::path raw_dir;
    fs::path metadata_dir;
    fs::path transport_dir;
    fs::path log_path;
    fs::path manifest_path;
    fs::path executed_command_path;
    std::vector<std::string> packet_files;
    std::vector<std::string> channel_estimation_files;
    std::vector<std::string> transport_files;
    std::vector<double> signal_power;
    std::vector<double> noise_power;
    std::vector<double> cfo_hz;
    uint32_t rx_bytes_per_packet = 0;
    uint32_t channel_estimation_bytes_per_packet = 0;
    int received_packets = 0;
    int transmitted_waveforms = 0;
    int receive_failures = 0;
    int startup_acquisitions_received = 0;
    int startup_acquisition_failures = 0;
    uint64_t startup_discarded_bytes = 0;
    int transport_desynchronizations = 0;
    int valid_channel_estimation_packets = 0;
    std::string ssb_waveform;
    std::string tx_waveform;
    uintmax_t ssb_source_file_bytes = 0;
    uintmax_t tx_source_file_bytes = 0;
    uintmax_t mat_reference_file_bytes = 0;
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
    bool ssb_lbm_readback_performed = false;
    bool ssb_lbm_readback_passed = false;
    std::string ssb_lbm_readback_error;
    std::vector<RegisterReadback> ssb_lbm_registers;
    bool artifact_hashes_verified = false;
    std::string actual_runner_sha256;
    std::string actual_ssb_sha256;
    std::string actual_tx_sha256;
    std::string actual_mat_reference_sha256;
    std::string actual_waveform_profile_sha256;
    std::string waveform_profile_path;
    std::string waveform_profile_id;
    std::string waveform_profile_validation_status;
    std::string waveform_profile_validation_report;
    std::string waveform_profile_validation_report_sha256;
    std::string mat_reference_path;
    std::string network_interface;
    NicSnapshot nic_start;
    NicSnapshot nic_end;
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
        return {1600.0, 3100.0};
    }
    if (cfg.rf_profile == "4p95-hfb-4to5") return {4000.0, 5000.0};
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
        cfg.xm655_nominal_band = "1.6-3.1 GHz";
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
        cfg.xm655_nominal_band = "1.6-3.1 GHz";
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
            "4p95-hfb-4to5, 5p25-hfb-5to6, or 5p5-hfb.");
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
        << "  --rx-rearm-us N            Delay on each side of RX re-enable. Default: 100\n"
        << "  --ssb-post-load-settle-ms N  Guaranteed wait after SSB load completes and before any TX. Default: 0\n"
        << "  --initial-rx-settle-us N   Delay after initial RX enable and before measured TX. Default: 0\n"
        << "  --arm-rx-before-tx         Diagnostic: issue triggerRX before each measured TX, then collect without retriggering.\n"
        << "  --rx-prearm-settle-us N    Delay after pre-arming RX and before measured TX. Default: 0\n"
        << "  --rf-profile PROFILE       400-lfb, 1p8-mfb-diag, 2p4-mfb, 4p95-hfb-4to5, 5p25-hfb-5to6, or 5p5-hfb.\n"
        << "  --rf-path-confirmed        Confirm matching XM655 baluns and the declared RF path.\n"
        << "  --hfb-5to6-path-confirmed Confirm the physical XM655 HFB 5-6 GHz DAC/ADC ports; required for 5.25 GHz hardware access.\n"
        << "  --rf-environment MODE      conducted, controlled-indoor-ota, or shielded-ota.\n"
        << "  --attenuation-db DB        Conducted-path attenuation. At least 20 dB is required.\n"
        << "  --experiment-protocol ID  Enable a fail-closed controlled-test contract.\n"
        << "  --ab-cell LABEL            Controlled-test cell label recorded in the manifest.\n"
        << "  --run-note TEXT            Operator/context note recorded verbatim in the manifest.\n"
        << "  --fresh-boot-confirmed     Attest that this cell starts from a real board power cycle.\n"
        << "  --boot-session-id ID       Unique operator-assigned identifier for that power cycle.\n"
        << "  --replicate-id ID          Pre-declared independent boot replicate identifier.\n"
        << "  --sequence-position N      Pre-declared order within the controlled experiment.\n"
        << "  --attenuator-id ID         Operator-visible identifier for the physical attenuator.\n"
        << "  --boot-image-sha256 HEX    Operator-attested SD-card BOOT image fingerprint.\n"
        << "  --runner-sha256 HEX        Wrapper-computed host executable fingerprint.\n"
        << "  --ssb-sha256 HEX           Wrapper-computed SSB waveform fingerprint.\n"
        << "  --tx-sha256 HEX            Wrapper-computed TX waveform fingerprint.\n"
        << "  --mat-reference-sha256 HEX Wrapper-computed MATLAB reference fingerprint.\n"
        << "  --waveform-catalog-sha256 HEX Machine-readable catalog fingerprint.\n"
        << "  --waveform-profile PATH    Exact validated profile required for BW_MODE_LOW.\n"
        << "  --waveform-profile-sha256 HEX  Optional/for-live-TX required profile fingerprint.\n"
        << "  --post-decoder-sha256 HEX Manifest-pinned post-run decoder fingerprint.\n"
        << "  --decoder-self-test-sha256 HEX Host-only decoder self-test report fingerprint.\n"
        << "  --expected-rx-bytes N      Wrapper-pinned packet-size contract; zero means unspecified.\n"
        << "  --require-all-packets      Return exit code 2 unless every requested packet is captured.\n"
        << "  --allow-unverified-rfdc    Skip fail-closed raw RFDC register verification.\n"
        << "  --rfdc-program-passes N    Repeat the idempotent Nyquist/NCO sequence. Default: 1\n"
        << "  --rfdc-settle-ms N         Delay after Nyquist and NCO programming. Default: 10\n"
        << "  --result-root PATH         Output root. Default: results\n"
        << "  --tx-data-root PATH        TX waveform root. Default: matlab/TX_data\n"
        << "  --udp-mss BYTES            UDP RX MSS. Default: 8192\n"
        << "  --udp-ifg CYCLES           UDP RX IFG. Default: udp-mss/10\n"
        << "  --radio-tx-mss BYTES       Radio TX MSS. Default: 2^35-1 (unfragmented slot)\n"
        << "  --ce / --energy / --cfo    Enable side-information capture.\n"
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
        } else if (arg == "--replicate-id") {
            cfg.replicate_id = need_value(arg);
        } else if (arg == "--sequence-position") {
            cfg.sequence_position = std::stoi(need_value(arg));
        } else if (arg == "--attenuator-id") {
            cfg.attenuator_id = need_value(arg);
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
        } else if (arg == "--post-decoder-sha256") {
            cfg.post_decoder_sha256 = need_value(arg);
        } else if (arg == "--decoder-self-test-sha256") {
            cfg.decoder_self_test_sha256 = need_value(arg);
        } else if (arg == "--expected-rx-bytes") {
            cfg.expected_rx_bytes_per_packet = static_cast<uint32_t>(
                std::stoul(need_value(arg)));
        } else if (arg == "--require-all-packets") {
            cfg.require_all_packets = true;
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
    if (cfg.boot_session_id.find_first_not_of(" \t\r\n") == std::string::npos &&
        !cfg.boot_session_id.empty()) {
        throw std::invalid_argument("--boot-session-id cannot contain only whitespace");
    }
    if (cfg.fresh_boot_confirmed && cfg.boot_session_id.empty()) {
        throw std::invalid_argument(
            "--fresh-boot-confirmed requires a non-empty --boot-session-id");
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
    reject_whitespace_only(cfg.post_decoder_sha256, "--post-decoder-sha256");
    reject_whitespace_only(cfg.decoder_self_test_sha256, "--decoder-self-test-sha256");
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
    normalize_sha256(cfg.post_decoder_sha256, "--post-decoder-sha256");
    normalize_sha256(cfg.decoder_self_test_sha256, "--decoder-self-test-sha256");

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
    const bool hardware_tx =
        !cfg.dry_run && !cfg.preflight_only && cfg.mode == "loopback";
    const bool hardware_access = !cfg.dry_run;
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
        protocol_mismatch(cfg.ce_enable || cfg.energy_enable || cfg.cfo_enable,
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

std::string relative_to_cwd(const fs::path& path) {
    std::error_code ec;
    auto rel = fs::relative(path, fs::current_path(), ec);
    return ec ? path.string() : rel.string();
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
        << cfg.shell_escaped_command << "\n";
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
    out << "  \"schema_version\": 8,\n";
    out << "  \"experiment_name\": \"" << json_escape(cfg.experiment_name) << "\",\n";
    out << "  \"mode\": \"" << json_escape(cfg.mode) << "\",\n";
    out << "  \"created_local\": \"" << json_escape(record.started_local) << "\",\n";
    out << "  \"started_local\": \"" << json_escape(record.started_local) << "\",\n";
    out << "  \"finished_local\": \"" << json_escape(record.finished_local) << "\",\n";
    out << "  \"dry_run\": " << (cfg.dry_run ? "true" : "false") << ",\n";
    out << "  \"preflight_only\": " << (cfg.preflight_only ? "true" : "false") << ",\n";
    out << "  \"result_dir\": \"" << json_escape(relative_to_cwd(record.result_dir)) << "\",\n";
    out << "  \"execution\": {\n";
    out << "    \"working_directory\": \""
        << json_escape(cfg.working_directory) << "\",\n";
    out << "    \"argv\": ";
    write_string_array(cfg.original_argv);
    out << ",\n";
    out << "    \"shell_escaped_command\": \""
        << json_escape(cfg.shell_escaped_command) << "\",\n";
    out << "    \"command_file\": \""
        << json_escape(relative_to_cwd(record.executed_command_path))
        << "\"\n";
    out << "  },\n";
    out << "  \"control\": {\n";
    out << "    \"protocol\": \"" << json_escape(cfg.experiment_protocol) << "\",\n";
    out << "    \"ab_cell\": \"" << json_escape(cfg.ab_cell) << "\",\n";
    out << "    \"fresh_boot_confirmed\": "
        << (cfg.fresh_boot_confirmed ? "true" : "false") << ",\n";
    out << "    \"fresh_boot_confirmation_source\": \"operator assertion; not electrically observable by host software\",\n";
    out << "    \"boot_session_id\": \"" << json_escape(cfg.boot_session_id) << "\",\n";
    out << "    \"replicate_id\": \"" << json_escape(cfg.replicate_id) << "\",\n";
    out << "    \"sequence_position\": " << cfg.sequence_position << ",\n";
    out << "    \"attenuator_id\": \"" << json_escape(cfg.attenuator_id) << "\",\n";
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
    out << "    }\n";
    out << "  },\n";
    out << "  \"streaming\": {\n";
    out << "    \"udp_rx_mss\": " << cfg.udp_rx_mss << ",\n";
    out << "    \"udp_rx_ifg\": " << cfg.udp_rx_ifg << ",\n";
    out << "    \"radio_tx_mss\": " << cfg.radio_tx_mss << ",\n";
    out << "    \"radio_tx_ifg\": " << cfg.radio_tx_ifg << ",\n";
    out << "    \"inter_packet_us\": " << cfg.inter_packet_us << ",\n";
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
    out << "    }\n";
    out << "  },\n";
    out << "  \"metadata_flags\": {\n";
    out << "    \"channel_estimation\": " << (cfg.ce_enable ? "true" : "false") << ",\n";
    out << "    \"energy\": " << (cfg.energy_enable ? "true" : "false") << ",\n";
    out << "    \"cfo\": " << (cfg.cfo_enable ? "true" : "false") << "\n";
    out << "  },\n";
    out << "  \"capture\": {\n";
    out << "    \"status\": \"" << json_escape(record.capture_status) << "\",\n";
    out << "    \"error\": \"" << json_escape(record.error_message) << "\",\n";
    out << "    \"requested_packets\": " << cfg.packets << ",\n";
    out << "    \"require_all_packets\": " << (cfg.require_all_packets ? "true" : "false") << ",\n";
    out << "    \"warmup_packets\": " << cfg.warmup_packets << ",\n";
    out << "    \"direct_loopback_order\": "
        << (cfg.direct_loopback_order ? "true" : "false") << ",\n";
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
    out << "    \"received_packets\": " << record.received_packets << ",\n";
    out << "    \"receive_failures\": " << record.receive_failures << ",\n";
    out << "    \"transport_desynchronizations\": "
        << record.transport_desynchronizations << ",\n";
    out << "    \"valid_channel_estimation_packets\": "
        << record.valid_channel_estimation_packets << ",\n";
    out << "    \"expected_rx_bytes_per_packet\": "
        << cfg.expected_rx_bytes_per_packet << ",\n";
    out << "    \"rx_bytes_per_packet\": " << record.rx_bytes_per_packet << ",\n";
    out << "    \"channel_estimation_bytes_per_packet\": " << record.channel_estimation_bytes_per_packet << ",\n";
    out << "    \"raw_packet_dtype\": \"uint8\",\n";
    out << "    \"recommended_complex_view\": \"split-dependent int16/uint16; see post_processing/helix_post_process.py\"\n";
    out << "  },\n";
    out << "  \"waveforms\": {\n";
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
        << record.mat_reference_file_bytes << "\n";
    out << "  },\n";
    out << "  \"files\": {\n";
    out << "    \"log\": \"" << json_escape(relative_to_cwd(record.log_path)) << "\",\n";
    out << "    \"executed_command\": \""
        << json_escape(relative_to_cwd(record.executed_command_path))
        << "\",\n";
    out << "    \"packets\": ";
    write_string_array(record.packet_files);
    out << ",\n";
    out << "    \"channel_estimation\": ";
    write_string_array(record.channel_estimation_files);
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
    for (int suffix = 0;; ++suffix) {
        fs::path candidate = base_path;
        if (suffix > 0) {
            std::ostringstream candidate_name;
            candidate_name << base_path.string() << "_" << std::setw(3)
                           << std::setfill('0') << suffix;
            candidate = candidate_name.str();
        }
        std::error_code ec;
        if (fs::create_directory(candidate, ec)) {
            record.result_dir = candidate;
            break;
        }
        if (ec) {
            throw std::runtime_error("Could not claim result directory " +
                                     candidate.string() + ": " + ec.message());
        }
    }
    record.raw_dir = record.result_dir / "raw";
    record.metadata_dir = record.result_dir / "metadata";
    record.transport_dir = record.result_dir / "transport";
    record.log_path = record.result_dir / "run.log";
    record.manifest_path = record.result_dir / "manifest.json";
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
    require_string("rf.xm655_path", cfg.xm655_path);
    const auto path_bounds = xm655_path_bounds_mhz(cfg);
    require_double("rf.path_min_mhz", path_bounds.first);
    require_double("rf.path_max_mhz", path_bounds.second);
    require_string("phy.bandwidth_mode", bandwidth_name(cfg.bandwidth_mode));
    require_double("phy.subcarrier_spacing_khz", 30.0);
    require_string("phy.modulation", modulation_name(cfg.mod_order));
    require_integer("phy.n_re", cfg.n_re);
    require_integer(
        "phy.active_subcarriers", cfg.n_re * SUBCARRIERS_PER_RE);
    require_integer("phy.code_rate_x1024", cfg.code_rate_x1024);
    require_string("phy.tx_split", split_name(cfg.tx_split));
    require_string("phy.rx_split", split_name(cfg.rx_split));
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

void save_channel_estimation(RunRecord& record, const fs::path& path, const std::vector<uint8_t>& data) {
    writeBinaryFile(path.string(), data);
    record.channel_estimation_files.push_back(relative_to_cwd(path));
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
    out << "  \"packet_index_zero_based\": " << packet_index << ",\n";
    out << "  \"packet_position_one_based\": " << packet_index + 1 << ",\n";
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
    record.transport_files.push_back(relative_to_cwd(path));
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

void verify_pl_configuration_registers(const RunnerConfig& cfg,
                                       RunRecord& record,
                                       helix::helix& radio,
                                       std::ofstream& log) {
    record.pl_readback_performed = true;
    record.pl_registers.clear();

    auto verify = [&](const std::string& name, uint32_t address,
                      uint32_t expected) {
        RegisterReadback readback;
        readback.name = name;
        readback.address = address;
        readback.expected = expected;
        readback.actual = read_stable_register(radio, address, name);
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
}

void run_loopback(const RunnerConfig& cfg, RunRecord& record, std::ofstream& log) {
    record.capture_status = "running";
    if (cfg.realtime) {
        set_scheduler_options();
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
    if (cfg.direct_loopback_order) {
        // This is intentionally the order in directrf_OTA_loopback_test.cpp:
        // configure digital control, load SSB, complete RFDC settling, wait
        // 10 ms, prime TX, enable RX, then send the first measured grid.
        // Do not merge it with the generic instrumented ordering.
        configure_digital_platform(cfg, radio);
        radio.control->load_SSB(ssb);
        configure_rfdc_platform(cfg, record, radio, log);
        write_log(log, "Direct-loopback order selected: SSB loaded before RFDC programming; measured packet 0 follows RX enable without an added settle.");
    } else {
        configure_platform(cfg, record, radio, log);
        radio.control->load_SSB(ssb);
    }
    if (cfg.bandwidth_mode == BW_MODE_LOW) {
        verify_ssb_lbm_registers(
            record.ssb_sample_count, record, radio, log);
    }
    if (cfg.ssb_post_load_settle_ms > 0) {
        // The current bare-metal loadSSB command acknowledges before it has
        // received the UDP payload and completed the LBM DMA transaction.
        // A non-zero guard is therefore required when an experiment must
        // prove a control sequence in which SSB state is established before
        // the first TX trigger.  Default zero preserves historical runners.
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
    helix::slot_str rx_data(record.rx_bytes_per_packet, record.channel_estimation_bytes_per_packet);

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
                cfg.ce_enable, cfg.energy_enable, cfg.cfo_enable);
            timeline.receive_complete_ns = monotonic_timestamp_ns();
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
                    }
                    // initPlatform also drives LBM_START low. Reloading the
                    // already-selected SSB is required before RX can sync.
                    radio.control->load_SSB(ssb);
                    radio.control->enable_rx_radio(true);
                    std::this_thread::sleep_for(
                        std::chrono::microseconds(cfg.rx_rearm_us));
                } else if (cfg.reconfigure_digital_per_packet) {
                    configure_digital_platform(cfg, radio);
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
                    cfg.ce_enable, cfg.energy_enable, cfg.cfo_enable);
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
                    cfg.ce_enable, cfg.energy_enable, cfg.cfo_enable)
                : radio.stream->receive(
                    &rx_data, record.rx_bytes_per_packet,
                    cfg.ce_enable, cfg.energy_enable, cfg.cfo_enable);
            timeline.receive_complete_ns = monotonic_timestamp_ns();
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
                write_log(log, "RX packet " + std::to_string(i) + " timed out or failed validation.");
                rx_data.data.assign(record.rx_bytes_per_packet, 0);
                rx_data.channel_estimation.assign(record.channel_estimation_bytes_per_packet, 0);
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
            std::this_thread::sleep_for(std::chrono::microseconds(cfg.inter_packet_us));
        }
    } catch (...) {
        radio.control->enable_rx_radio(false);
        throw;
    }

    radio.control->enable_rx_radio(false);
    write_log(log, "Loopback capture finished. Received " + std::to_string(record.received_packets) +
                   "/" + std::to_string(cfg.packets) + " packets.");
    if (record.received_packets == cfg.packets) {
        record.capture_status = "complete";
    } else if (record.received_packets == 0) {
        record.capture_status = "no_packets";
    } else {
        record.capture_status = "partial";
    }
}

void run_preflight(const RunnerConfig& cfg, RunRecord& record, std::ofstream& log) {
    record.capture_status = "running";
    write_log(log, "Preflight-only mode: no SSB/TX waveform will be loaded or transmitted.");
    write_log(log, "Connecting to RFSoC at " + cfg.ip);
    auto radio = helix::helix(cfg.ip.c_str());
    configure_platform(cfg, record, radio, log);
    // Exercise the RX enable control after RFDC programming/readback without
    // starting a streamer or loading an SSB.  Always return to disabled so a
    // completed preflight cannot leave an unattended receive capture active.
    radio.control->enable_rx_radio(true);
    write_log(log, "Preflight RX enable control asserted (no streamer and no waveform loaded).");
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
        set_scheduler_options();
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
            if (cfg.dry_run) {
                if (cfg.mode == "loopback" && !cfg.preflight_only) {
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
                run_preflight(cfg, record, log);
            } else if (cfg.mode == "loopback") {
                run_loopback(cfg, record, log);
            } else if (cfg.mode == "sensing-ce") {
                run_sensing_ce(cfg, record, log);
            }
        } catch (const std::exception& ex) {
            record.capture_status = "failed";
            record.error_message = ex.what();
            record.finished_local = timestamp_string();
            record.nic_end = capture_nic_snapshot(record.network_interface);
            write_log(log, "Run failed: " + record.error_message);
            try {
                write_manifest(cfg, record);
                write_log(log, "Wrote failure manifest: " + record.manifest_path.string());
            } catch (const std::exception& manifest_error) {
                write_log(log, "Could not write failure manifest: " + std::string(manifest_error.what()));
            }
            throw;
        }

        record.finished_local = timestamp_string();
        record.nic_end = capture_nic_snapshot(record.network_interface);
        write_manifest(cfg, record);
        write_log(log, "Wrote manifest: " + record.manifest_path.string());
        if (!cfg.dry_run && !cfg.preflight_only && cfg.require_all_packets &&
            record.capture_status != "complete") {
            write_log(log, "Not all requested packets were captured; returning exit code 2.");
            return 2;
        }
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "experiment_runner error: " << ex.what() << std::endl;
        return 1;
    }
}
