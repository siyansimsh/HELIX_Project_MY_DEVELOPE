#include "../include/helix.h"
#include "../include/defines.h"
#include "../examples/helpers.h"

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

struct RunnerConfig {
    std::string mode = "loopback";
    std::string runner_executable;
    std::string experiment_name = "loopback";
    std::string ip = "192.168.5.128";
    std::string result_root = "results";
    std::string tx_data_root = "matlab/TX_data";
    uint8_t rx_split = SPLIT_6;
    uint8_t tx_split = SPLIT_7_3;
    uint8_t mod_order = MOD_QPSK;
    uint8_t bandwidth_mode = BW_MODE_HIGH;
    int n_re = 145;
    float rate = 490.0f / 1024.0f;
    int rate_x1024 = 490;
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
    bool rearm_rx_per_packet = false;
    bool reinit_platform_per_packet = false;
    bool reconfigure_radio_per_packet = false;
    bool reconfigure_digital_per_packet = false;
    int rx_rearm_us = 100;
    std::string rf_profile = "400-lfb";
    float rf_center_mhz = 400.0f;
    float dac_nco_request_mhz = 400.0f;
    float adc_nco_request_mhz = -400.0f;
    uint32_t nyquist_zone = 1;
    std::string xm655_path = "LFB";
    std::string xm655_nominal_band = "10 MHz-1 GHz";
    bool rf_path_confirmed = false;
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
    bool require_all_packets = false;
    bool verify_rfdc_readback = true;
    int rfdc_program_passes = 1;
    int rfdc_settle_ms = 10;
};

struct RunRecord {
    fs::path result_dir;
    fs::path raw_dir;
    fs::path metadata_dir;
    fs::path log_path;
    fs::path manifest_path;
    std::vector<std::string> packet_files;
    std::vector<std::string> channel_estimation_files;
    std::vector<double> signal_power;
    std::vector<double> noise_power;
    std::vector<double> cfo_hz;
    uint32_t rx_bytes_per_packet = 0;
    uint32_t channel_estimation_bytes_per_packet = 0;
    int received_packets = 0;
    int transmitted_waveforms = 0;
    int receive_failures = 0;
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
    bool artifact_hashes_verified = false;
    std::string actual_runner_sha256;
    std::string actual_ssb_sha256;
    std::string actual_tx_sha256;
    std::string actual_mat_reference_sha256;
    std::string mat_reference_path;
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
    } else {
        throw std::invalid_argument(
            "Unknown RF profile: " + value +
            ". Use 400-lfb, 1p8-mfb-diag, 2p4-mfb, or 5p5-hfb.");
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

float parse_rate(const std::string& value) {
    auto slash = value.find('/');
    if (slash != std::string::npos) {
        float num = std::stof(value.substr(0, slash));
        float den = std::stof(value.substr(slash + 1));
        if (den == 0.0f) {
            throw std::invalid_argument("Rate denominator cannot be zero");
        }
        return num / den;
    }
    return std::stof(value);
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
        << "  --rx-split SPLIT           6, 7.3, 7.2, 7.2x, or 8.\n"
        << "  --tx-split SPLIT           7.3, 7.2, 7.2x, or 8 for normal TX.\n"
        << "  --mod MOD                  QPSK, 16QAM, 64QAM, or 256QAM.\n"
        << "  --n-re N                   Number of resource elements.\n"
        << "  --rate R                   Code rate as float or fraction, e.g. 490/1024.\n"
        << "  --packets N                Number of packets to capture.\n"
        << "  --warmup-packets N         Extra TX waveforms before RX enable. Default: 0\n"
        << "  --rearm-rx-per-packet      Pulse the PL RX reset/enable between requested packets.\n"
        << "  --reinit-platform-per-packet  Diagnostic: hard-reset both PL TX/RX between packets.\n"
        << "  --reconfigure-radio-per-packet  Diagnostic: repeat full radio setup after platform re-init.\n"
        << "  --reconfigure-digital-per-packet  Diagnostic: repeat PL/stream setup without RFDC writes.\n"
        << "  --rx-rearm-us N            Delay on each side of RX re-enable. Default: 100\n"
        << "  --rf-profile PROFILE       400-lfb, 1p8-mfb-diag, 2p4-mfb, or 5p5-hfb. Default: 400-lfb\n"
        << "  --rf-path-confirmed        Confirm matching XM655 baluns and conducted/shielded RF path.\n"
        << "  --rf-environment MODE      conducted or shielded-ota. Required for hardware TX.\n"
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
        } else if (arg == "--rx-split") {
            cfg.rx_split = parse_split(need_value(arg));
        } else if (arg == "--tx-split") {
            cfg.tx_split = parse_split(need_value(arg));
        } else if (arg == "--mod") {
            cfg.mod_order = parse_modulation(need_value(arg));
        } else if (arg == "--n-re") {
            cfg.n_re = std::stoi(need_value(arg));
        } else if (arg == "--rate") {
            cfg.rate = parse_rate(need_value(arg));
        } else if (arg == "--packets") {
            cfg.packets = std::stoi(need_value(arg));
        } else if (arg == "--warmup-packets") {
            cfg.warmup_packets = std::stoi(need_value(arg));
        } else if (arg == "--rearm-rx-per-packet") {
            cfg.rearm_rx_per_packet = true;
        } else if (arg == "--reinit-platform-per-packet") {
            cfg.reinit_platform_per_packet = true;
        } else if (arg == "--reconfigure-radio-per-packet") {
            cfg.reconfigure_radio_per_packet = true;
        } else if (arg == "--reconfigure-digital-per-packet") {
            cfg.reconfigure_digital_per_packet = true;
        } else if (arg == "--rx-rearm-us") {
            cfg.rx_rearm_us = std::stoi(need_value(arg));
        } else if (arg == "--rf-profile") {
            apply_rf_profile(cfg, need_value(arg));
        } else if (arg == "--rf-path-confirmed") {
            cfg.rf_path_confirmed = true;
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
    if (!std::isfinite(cfg.rate) || cfg.rate <= 0.0f || cfg.rate > 1.0f) {
        throw std::invalid_argument("--rate must be greater than 0 and at most 1");
    }
    if (!std::isfinite(cfg.tx_ifs)) {
        throw std::invalid_argument("--tx-ifs must be a finite value");
    }
    // HELIX waveform directory names and radio configuration use a 10-bit
    // code-rate value. Canonicalize once so the file and configured PHY cannot
    // disagree for decimal input such as --rate 0.9.
    cfg.rate_x1024 = static_cast<int>(std::floor(cfg.rate * 1024.0f));
    if (cfg.rate_x1024 <= 0) {
        throw std::invalid_argument("--rate is too small after 10-bit quantization");
    }
    cfg.rate = static_cast<float>(cfg.rate_x1024) / 1024.0f;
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
    if (cfg.rx_rearm_us < 0 || cfg.rx_rearm_us > 1000000) {
        throw std::invalid_argument("--rx-rearm-us must be between 0 and 1000000");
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
        cfg.rf_environment != "shielded-ota") {
        throw std::invalid_argument(
            "--rf-environment must be conducted or shielded-ota");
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
    const bool hardware_tx =
        !cfg.dry_run && !cfg.preflight_only && cfg.mode == "loopback";
    if (hardware_tx && !cfg.rf_path_confirmed) {
        throw std::invalid_argument(
            "Refusing RF transmission without --rf-path-confirmed. "
            "Confirm the matching XM655 balun path and a conducted or shielded setup first.");
    }
    if (hardware_tx && cfg.rf_environment == "unspecified") {
        throw std::invalid_argument(
            "RF transmission requires --rf-environment conducted or shielded-ota");
    }
    if (hardware_tx && cfg.rf_environment == "conducted" && cfg.attenuation_db < 20.0) {
        throw std::invalid_argument(
            "Conducted tests require --attenuation-db of at least 20");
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
        protocol_mismatch(cfg.rate_x1024 != 490, "--rate 490/1024");
        protocol_mismatch(cfg.bandwidth_mode != BW_MODE_HIGH, "--bandwidth high");
        protocol_mismatch(std::fabs(cfg.tx_ifs) > 1e-9f, "--tx-ifs 0");
        protocol_mismatch(cfg.packets != 5, "--packets 5");
        protocol_mismatch(cfg.warmup_packets != 0, "--warmup-packets 0");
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

    out << "{\n";
    out << "  \"schema_version\": 4,\n";
    out << "  \"experiment_name\": \"" << json_escape(cfg.experiment_name) << "\",\n";
    out << "  \"mode\": \"" << json_escape(cfg.mode) << "\",\n";
    out << "  \"created_local\": \"" << json_escape(record.started_local) << "\",\n";
    out << "  \"started_local\": \"" << json_escape(record.started_local) << "\",\n";
    out << "  \"finished_local\": \"" << json_escape(record.finished_local) << "\",\n";
    out << "  \"dry_run\": " << (cfg.dry_run ? "true" : "false") << ",\n";
    out << "  \"preflight_only\": " << (cfg.preflight_only ? "true" : "false") << ",\n";
    out << "  \"result_dir\": \"" << json_escape(relative_to_cwd(record.result_dir)) << "\",\n";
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
    out << "    \"rate\": " << std::setprecision(12) << cfg.rate << ",\n";
    out << "    \"rate_x1024\": " << cfg.rate_x1024 << ",\n";
    out << "    \"n_re\": " << cfg.n_re << ",\n";
    out << "    \"bandwidth_mode\": \"" << bandwidth_name(cfg.bandwidth_mode) << "\",\n";
    out << "    \"tx_ifs\": " << cfg.tx_ifs << "\n";
    out << "  },\n";
    out << "  \"streaming\": {\n";
    out << "    \"udp_rx_mss\": " << cfg.udp_rx_mss << ",\n";
    out << "    \"udp_rx_ifg\": " << cfg.udp_rx_ifg << ",\n";
    out << "    \"radio_tx_mss\": " << cfg.radio_tx_mss << ",\n";
    out << "    \"radio_tx_ifg\": " << cfg.radio_tx_ifg << ",\n";
    out << "    \"inter_packet_us\": " << cfg.inter_packet_us << "\n";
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
    out << "    \"rearm_rx_per_packet\": "
        << (cfg.rearm_rx_per_packet ? "true" : "false") << ",\n";
    out << "    \"reinit_platform_per_packet\": "
        << (cfg.reinit_platform_per_packet ? "true" : "false") << ",\n";
    out << "    \"reconfigure_radio_per_packet\": "
        << (cfg.reconfigure_radio_per_packet ? "true" : "false") << ",\n";
    out << "    \"reconfigure_digital_per_packet\": "
        << (cfg.reconfigure_digital_per_packet ? "true" : "false") << ",\n";
    out << "    \"rx_rearm_us\": " << cfg.rx_rearm_us << ",\n";
    out << "    \"inter_packet_us\": " << cfg.inter_packet_us << ",\n";
    out << "    \"transmitted_waveforms\": " << record.transmitted_waveforms << ",\n";
    out << "    \"received_packets\": " << record.received_packets << ",\n";
    out << "    \"receive_failures\": " << record.receive_failures << ",\n";
    out << "    \"valid_channel_estimation_packets\": "
        << record.valid_channel_estimation_packets << ",\n";
    out << "    \"rx_bytes_per_packet\": " << record.rx_bytes_per_packet << ",\n";
    out << "    \"channel_estimation_bytes_per_packet\": " << record.channel_estimation_bytes_per_packet << ",\n";
    out << "    \"raw_packet_dtype\": \"uint8\",\n";
    out << "    \"recommended_complex_view\": \"split-dependent int16/uint16; see post_processing/helix_post_process.py\"\n";
    out << "  },\n";
    out << "  \"waveforms\": {\n";
    out << "    \"tx_data_root\": \"" << json_escape(cfg.tx_data_root) << "\",\n";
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
    out << "    \"packets\": ";
    write_string_array(record.packet_files);
    out << ",\n";
    out << "    \"channel_estimation\": ";
    write_string_array(record.channel_estimation_files);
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
    record.log_path = record.result_dir / "run.log";
    record.manifest_path = record.result_dir / "manifest.json";

    fs::create_directories(record.raw_dir);
    fs::create_directories(record.metadata_dir);
    return record;
}

std::string waveform_path(const RunnerConfig& cfg, uint8_t split) {
    fs::path relative = fs::path(get_waveform_filename(cfg.mod_order, cfg.n_re, cfg.rate, split)).relative_path();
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

void resolve_and_validate_waveforms(const RunnerConfig& cfg, RunRecord& record) {
    record.ssb_waveform = waveform_path(cfg, SSB_FILE);
    record.tx_waveform = waveform_path(cfg, cfg.tx_split);
    record.ssb_source_file_bytes = validate_waveform_file(record.ssb_waveform, "SSB");
    record.tx_source_file_bytes = validate_waveform_file(record.tx_waveform, "TX");
    record.mat_reference_path =
        (fs::path(record.tx_waveform).parent_path() / "slotFR2_CH1.mat").string();
    if (cfg.experiment_protocol == kDirectRfAbProtocol) {
        record.mat_reference_file_bytes =
            validate_waveform_file(record.mat_reference_path, "MATLAB reference");
    }
}

void verify_protocol_artifact_hashes(const RunnerConfig& cfg, RunRecord& record) {
    if (cfg.experiment_protocol != kDirectRfAbProtocol) return;

    record.actual_runner_sha256 = sha256_file(fs::absolute(cfg.runner_executable));
    record.actual_ssb_sha256 = sha256_file(record.ssb_waveform);
    record.actual_tx_sha256 = sha256_file(record.tx_waveform);
    record.actual_mat_reference_sha256 = sha256_file(record.mat_reference_path);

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
        if ((cfg.rf_profile == "2p4-mfb" || cfg.rf_profile == "5p5-hfb") &&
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

    radio.control->configure_radio(cfg.rx_split, cfg.tx_split, cfg.bandwidth_mode,
                                   cfg.n_re, cfg.mod_order, cfg.rate, cfg.tx_ifs);
}

void configure_platform(const RunnerConfig& cfg, RunRecord& record,
                        helix::helix& radio, std::ofstream& log) {
    // Ensure that no receive capture is active while RFDC parity/NCO changes.
    configure_digital_platform(cfg, radio);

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
    std::ostringstream rf_log;
    rf_log << "Requested RF profile " << rf_profile_summary(cfg)
           << "; DAC(0,0) NCO=" << cfg.dac_nco_request_mhz
           << " MHz, ADC(2,0) NCO=" << cfg.adc_nco_request_mhz << " MHz.";
    write_log(log, rf_log.str());
    write_log(log, "RFDC commands are fire-and-forget; verify application using UART and/or a spectrum analyzer.");
}

void run_loopback(const RunnerConfig& cfg, RunRecord& record, std::ofstream& log) {
    record.capture_status = "running";
    if (cfg.realtime) {
        set_scheduler_options();
    }

    resolve_and_validate_waveforms(cfg, record);
    verify_protocol_artifact_hashes(cfg, record);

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
    configure_platform(cfg, record, radio, log);
    radio.control->load_SSB(ssb);

    auto radio_parameters = radio.control->get_radio_config();
    record.rx_bytes_per_packet = radio.control->get_num_of_rx_bytes(cfg.rx_split);
    record.channel_estimation_bytes_per_packet = radio_parameters->ofdm.num_sc * 4;
    helix::slot_str rx_data(record.rx_bytes_per_packet, record.channel_estimation_bytes_per_packet);

    for (int i = 0; i < cfg.warmup_packets; ++i) {
        if (!radio.stream->transmit(tx_data.data(), tx_data.size() * sizeof(int16_t))) {
            throw std::runtime_error("Warm-up TX trigger/data send failed");
        }
        record.transmitted_waveforms++;
    }
    radio.control->enable_rx_radio(true);

    try {
        for (int i = 0; i < cfg.packets; ++i) {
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
                    radio.control->enable_rx_radio(false);
                    std::this_thread::sleep_for(
                        std::chrono::microseconds(cfg.rx_rearm_us));
                    radio.control->enable_rx_radio(true);
                    std::this_thread::sleep_for(
                        std::chrono::microseconds(cfg.rx_rearm_us));
                }
            }
            if (!radio.stream->transmit(tx_data.data(), tx_data.size() * sizeof(int16_t))) {
                throw std::runtime_error("TX trigger/data send failed for packet " + std::to_string(i));
            }
            record.transmitted_waveforms++;
            const bool receive_ok = radio.stream->receive(
                &rx_data, record.rx_bytes_per_packet,
                cfg.ce_enable, cfg.energy_enable, cfg.cfo_enable);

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
    radio.control->enable_rx_radio(false);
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
    record.channel_estimation_bytes_per_packet = radio_parameters->ofdm.num_sc * 4;
    helix::slot_str rx_data(record.rx_bytes_per_packet, record.channel_estimation_bytes_per_packet);
    std::vector<uint8_t> flattened_ce;
    flattened_ce.reserve(static_cast<size_t>(cfg.packets) * record.channel_estimation_bytes_per_packet);

    radio.control->enable_rx_radio(true);
    try {
        for (int i = 0; i < cfg.packets; ++i) {
            const bool receive_ok = radio.stream->receive(
                &rx_data, record.rx_bytes_per_packet, true,
                cfg.energy_enable, cfg.cfo_enable);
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
        populate_expected_rfdc_words(cfg, record);
        std::ofstream log(record.log_path);
        if (!log.is_open()) {
            throw std::runtime_error("Could not open log file: " + record.log_path.string());
        }

        write_log(log, "HELIX experiment runner started.");
        write_log(log, "Result directory: " + record.result_dir.string());
        write_log(log, "Selected RF profile " + rf_profile_summary(cfg));
        if (cfg.rf_path_confirmed) {
            std::ostringstream safety_log;
            safety_log << "RF path confirmed: environment=" << cfg.rf_environment;
            if (cfg.attenuation_db >= 0.0) {
                safety_log << ", attenuation=" << cfg.attenuation_db << " dB";
            }
            write_log(log, safety_log.str());
        }

        try {
            if (cfg.dry_run) {
                if (cfg.mode == "loopback" && !cfg.preflight_only) {
                    resolve_and_validate_waveforms(cfg, record);
                    if (!cfg.runner_sha256.empty() || !cfg.ssb_sha256.empty() ||
                        !cfg.tx_sha256.empty() || !cfg.mat_reference_sha256.empty()) {
                        verify_protocol_artifact_hashes(cfg, record);
                    }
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
