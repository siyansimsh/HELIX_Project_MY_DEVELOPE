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

struct RunnerConfig {
    std::string mode = "loopback";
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
    float tx_ifs = 0.0f;
    int packets = 5;
    uint32_t udp_rx_mss = 1024 * 8;
    uint32_t udp_rx_ifg = (1024 * 8) / 10;
    uint64_t radio_tx_mss = 1024 * 8;
    uint32_t radio_tx_ifg = 0;
    bool ce_enable = false;
    bool energy_enable = false;
    bool cfo_enable = false;
    bool realtime = false;
    bool dry_run = false;
    int inter_packet_us = 100;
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
    std::string ssb_waveform;
    std::string tx_waveform;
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
        << "  --name NAME                Experiment name used in results folder.\n"
        << "  --ip ADDR                  RFSoC IP address. Default: 192.168.5.128\n"
        << "  --rx-split SPLIT           6, 7.3, 7.2, 7.2x, or 8.\n"
        << "  --tx-split SPLIT           7.3, 7.2, 7.2x, or 8 for normal TX.\n"
        << "  --mod MOD                  QPSK, 16QAM, 64QAM, or 256QAM.\n"
        << "  --n-re N                   Number of resource elements.\n"
        << "  --rate R                   Code rate as float or fraction, e.g. 490/1024.\n"
        << "  --packets N                Number of packets to capture.\n"
        << "  --result-root PATH         Output root. Default: results\n"
        << "  --tx-data-root PATH        TX waveform root. Default: matlab/TX_data\n"
        << "  --udp-mss BYTES            UDP RX MSS. Default: 8192\n"
        << "  --udp-ifg CYCLES           UDP RX IFG. Default: udp-mss/10\n"
        << "  --ce / --energy / --cfo    Enable side-information capture.\n"
        << "  --realtime                 Request FIFO scheduler/CPU affinity.\n";
}

RunnerConfig parse_args(int argc, char** argv) {
    RunnerConfig cfg;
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
            cfg.bandwidth_mode = (bw == "low" || bw == "bw_mode_low") ? BW_MODE_LOW : BW_MODE_HIGH;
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
    return cfg;
}

std::vector<helix::converter_conf> create_default_converter_config() {
    return {{400, RFDC_DAC_TYPE, 0, 0, true},
            {-400, RFDC_ADC_TYPE, 2, 0, true}};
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
    std::ofstream out(record.manifest_path);
    if (!out.is_open()) {
        throw std::runtime_error("Could not write manifest: " + record.manifest_path.string());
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
            out << std::setprecision(12) << values[i];
        }
        out << "]";
    };

    out << "{\n";
    out << "  \"schema_version\": 1,\n";
    out << "  \"experiment_name\": \"" << json_escape(cfg.experiment_name) << "\",\n";
    out << "  \"mode\": \"" << json_escape(cfg.mode) << "\",\n";
    out << "  \"created_local\": \"" << timestamp_string() << "\",\n";
    out << "  \"dry_run\": " << (cfg.dry_run ? "true" : "false") << ",\n";
    out << "  \"result_dir\": \"" << json_escape(relative_to_cwd(record.result_dir)) << "\",\n";
    out << "  \"rf\": {\n";
    out << "    \"fpga_ip\": \"" << json_escape(cfg.ip) << "\",\n";
    out << "    \"converter_config\": [\n";
    out << "      {\"freq\": 400, \"type\": \"DAC\", \"tile\": 0, \"block\": 0},\n";
    out << "      {\"freq\": -400, \"type\": \"ADC\", \"tile\": 2, \"block\": 0}\n";
    out << "    ]\n";
    out << "  },\n";
    out << "  \"phy\": {\n";
    out << "    \"rx_split\": \"" << split_name(cfg.rx_split) << "\",\n";
    out << "    \"tx_split\": \"" << split_name(cfg.tx_split) << "\",\n";
    out << "    \"modulation\": \"" << modulation_name(cfg.mod_order) << "\",\n";
    out << "    \"mod_order\": " << static_cast<int>(cfg.mod_order) << ",\n";
    out << "    \"rate\": " << std::setprecision(12) << cfg.rate << ",\n";
    out << "    \"rate_x1024\": " << static_cast<int>(std::round(cfg.rate * 1024.0f)) << ",\n";
    out << "    \"n_re\": " << cfg.n_re << ",\n";
    out << "    \"bandwidth_mode\": \"" << bandwidth_name(cfg.bandwidth_mode) << "\",\n";
    out << "    \"tx_ifs\": " << cfg.tx_ifs << "\n";
    out << "  },\n";
    out << "  \"streaming\": {\n";
    out << "    \"udp_rx_mss\": " << cfg.udp_rx_mss << ",\n";
    out << "    \"udp_rx_ifg\": " << cfg.udp_rx_ifg << ",\n";
    out << "    \"radio_tx_mss\": " << cfg.radio_tx_mss << ",\n";
    out << "    \"radio_tx_ifg\": " << cfg.radio_tx_ifg << "\n";
    out << "  },\n";
    out << "  \"metadata_flags\": {\n";
    out << "    \"channel_estimation\": " << (cfg.ce_enable ? "true" : "false") << ",\n";
    out << "    \"energy\": " << (cfg.energy_enable ? "true" : "false") << ",\n";
    out << "    \"cfo\": " << (cfg.cfo_enable ? "true" : "false") << "\n";
    out << "  },\n";
    out << "  \"capture\": {\n";
    out << "    \"requested_packets\": " << cfg.packets << ",\n";
    out << "    \"received_packets\": " << record.received_packets << ",\n";
    out << "    \"rx_bytes_per_packet\": " << record.rx_bytes_per_packet << ",\n";
    out << "    \"channel_estimation_bytes_per_packet\": " << record.channel_estimation_bytes_per_packet << ",\n";
    out << "    \"raw_packet_dtype\": \"uint8\",\n";
    out << "    \"recommended_complex_view\": \"split-dependent int16/uint16; see post_processing/helix_post_process.py\"\n";
    out << "  },\n";
    out << "  \"waveforms\": {\n";
    out << "    \"tx_data_root\": \"" << json_escape(cfg.tx_data_root) << "\",\n";
    out << "    \"ssb_waveform\": \"" << json_escape(record.ssb_waveform) << "\",\n";
    out << "    \"tx_waveform\": \"" << json_escape(record.tx_waveform) << "\"\n";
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
}

RunRecord prepare_result_dirs(const RunnerConfig& cfg) {
    RunRecord record;
    std::string dir_name = timestamp_string() + "_" + cfg.experiment_name;
    std::replace(dir_name.begin(), dir_name.end(), '/', '_');
    record.result_dir = fs::path(cfg.result_root) / dir_name;
    record.raw_dir = record.result_dir / "raw";
    record.metadata_dir = record.result_dir / "metadata";
    record.log_path = record.result_dir / "run.log";
    record.manifest_path = record.result_dir / "manifest.json";

    fs::create_directories(record.raw_dir);
    fs::create_directories(record.metadata_dir);
    return record;
}

std::string waveform_path(const RunnerConfig& cfg, uint8_t split) {
    return (fs::path(cfg.tx_data_root) / get_waveform_filename(cfg.mod_order, cfg.n_re, cfg.rate, split).substr(1)).string();
}

void save_packet(RunRecord& record, const fs::path& path, const std::vector<uint8_t>& data) {
    writeBinaryFile(path.string(), data);
    record.packet_files.push_back(relative_to_cwd(path));
}

void save_channel_estimation(RunRecord& record, const fs::path& path, const std::vector<uint8_t>& data) {
    writeBinaryFile(path.string(), data);
    record.channel_estimation_files.push_back(relative_to_cwd(path));
}

void configure_platform(const RunnerConfig& cfg, helix::helix& radio, std::ofstream& log) {
    helix::stream_str stream_config{};
    stream_config.udp_rx_mss = cfg.udp_rx_mss;
    stream_config.udp_rx_ifg = cfg.udp_rx_ifg;
    stream_config.radio_tx_mss = cfg.radio_tx_mss;
    stream_config.radio_tx_ifg = cfg.radio_tx_ifg;
    radio.control->set_streaming_param(stream_config);

    radio.control->configure_radio(cfg.rx_split, cfg.tx_split, cfg.bandwidth_mode,
                                   cfg.n_re, cfg.mod_order, cfg.rate, cfg.tx_ifs);

    std::vector<helix::converter_conf> conv_conf = create_default_converter_config();
    radio.control->set_freq_band(conv_conf);
    write_log(log, "Configured radio and RF converter defaults.");
}

void run_loopback(const RunnerConfig& cfg, RunRecord& record, std::ofstream& log) {
    if (cfg.realtime) {
        set_scheduler_options();
    }

    record.ssb_waveform = waveform_path(cfg, SSB_FILE);
    record.tx_waveform = waveform_path(cfg, cfg.tx_split);

    write_log(log, "Connecting to RFSoC at " + cfg.ip);
    auto radio = helix::helix(cfg.ip.c_str());
    configure_platform(cfg, radio, log);

    write_log(log, "Loading SSB waveform: " + record.ssb_waveform);
    std::vector<int16_t> ssb = load_waveform_from_file(record.ssb_waveform);
    radio.control->load_SSB(ssb);

    write_log(log, "Loading TX waveform: " + record.tx_waveform);
    std::vector<int16_t> tx_data = load_waveform_from_file(record.tx_waveform);

    auto radio_parameters = radio.control->get_radio_config();
    record.rx_bytes_per_packet = radio.control->get_num_of_rx_bytes(cfg.rx_split);
    record.channel_estimation_bytes_per_packet = radio_parameters->ofdm.num_sc * 4;
    helix::slot_str rx_data(record.rx_bytes_per_packet, record.channel_estimation_bytes_per_packet);

    radio.stream->transmit(tx_data.data(), tx_data.size() * sizeof(int16_t));
    radio.control->enable_rx_radio(true);

    for (int i = 0; i < cfg.packets; ++i) {
        radio.stream->transmit(tx_data.data(), tx_data.size() * sizeof(int16_t));
        radio.stream->receive(&rx_data, record.rx_bytes_per_packet,
                              cfg.ce_enable, cfg.energy_enable, cfg.cfo_enable);

        if (!rx_data.data.empty()) {
            fs::path packet_path = record.raw_dir / ("Packet_" + std::to_string(i) + ".bin");
            save_packet(record, packet_path, rx_data.data);
            record.received_packets++;
            if (cfg.ce_enable && !rx_data.channel_estimation.empty()) {
                fs::path ce_path = record.metadata_dir / ("Channel_Est_" + std::to_string(i) + ".bin");
                save_channel_estimation(record, ce_path, rx_data.channel_estimation);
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

    radio.control->enable_rx_radio(false);
    write_log(log, "Loopback capture finished. Received " + std::to_string(record.received_packets) +
                   "/" + std::to_string(cfg.packets) + " packets.");
}

void run_sensing_ce(const RunnerConfig& cfg, RunRecord& record, std::ofstream& log) {
    if (cfg.realtime) {
        set_scheduler_options();
    }

    write_log(log, "Connecting to RFSoC at " + cfg.ip);
    auto radio = helix::helix(cfg.ip.c_str());
    configure_platform(cfg, radio, log);

    auto radio_parameters = radio.control->get_radio_config();
    record.rx_bytes_per_packet = radio.control->get_num_of_rx_bytes(cfg.rx_split);
    record.channel_estimation_bytes_per_packet = radio_parameters->ofdm.num_sc * 4;
    helix::slot_str rx_data(record.rx_bytes_per_packet, record.channel_estimation_bytes_per_packet);
    std::vector<uint8_t> flattened_ce;
    flattened_ce.reserve(static_cast<size_t>(cfg.packets) * record.channel_estimation_bytes_per_packet);

    radio.control->enable_rx_radio(true);
    for (int i = 0; i < cfg.packets; ++i) {
        radio.stream->receive(&rx_data, record.rx_bytes_per_packet, true,
                              cfg.energy_enable, cfg.cfo_enable);
        if (!rx_data.data.empty()) {
            fs::path packet_path = record.raw_dir / ("Packet_" + std::to_string(i) + ".bin");
            save_packet(record, packet_path, rx_data.data);
            record.received_packets++;
        }
        if (!rx_data.channel_estimation.empty()) {
            fs::path ce_path = record.metadata_dir / ("Channel_Est_" + std::to_string(i) + ".bin");
            save_channel_estimation(record, ce_path, rx_data.channel_estimation);
            flattened_ce.insert(flattened_ce.end(), rx_data.channel_estimation.begin(), rx_data.channel_estimation.end());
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
    radio.control->enable_rx_radio(false);

    if (!flattened_ce.empty()) {
        fs::path ce_path = record.metadata_dir / "Channel_Est_All.bin";
        writeBinaryFile(ce_path.string(), flattened_ce);
        record.channel_estimation_files.push_back(relative_to_cwd(ce_path));
    }

    write_log(log, "Sensing CE capture finished. Received " + std::to_string(record.received_packets) +
                   "/" + std::to_string(cfg.packets) + " packets with CE metadata.");
}

} // namespace

int main(int argc, char** argv) {
    try {
        RunnerConfig cfg = parse_args(argc, argv);
        RunRecord record = prepare_result_dirs(cfg);
        std::ofstream log(record.log_path);
        if (!log.is_open()) {
            throw std::runtime_error("Could not open log file: " + record.log_path.string());
        }

        write_log(log, "HELIX experiment runner started.");
        write_log(log, "Result directory: " + record.result_dir.string());

        if (cfg.dry_run) {
            record.ssb_waveform = waveform_path(cfg, SSB_FILE);
            record.tx_waveform = waveform_path(cfg, cfg.tx_split);
            write_log(log, "Dry run requested; hardware connection skipped.");
        } else if (cfg.mode == "loopback") {
            run_loopback(cfg, record, log);
        } else if (cfg.mode == "sensing-ce") {
            run_sensing_ce(cfg, record, log);
        }

        write_manifest(cfg, record);
        write_log(log, "Wrote manifest: " + record.manifest_path.string());
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "experiment_runner error: " << ex.what() << std::endl;
        return 1;
    }
}
