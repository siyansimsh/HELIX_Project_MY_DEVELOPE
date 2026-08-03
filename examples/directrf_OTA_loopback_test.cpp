#include "../include/helix.h"
#include "../include/defines.h"
#include "helpers.h"

#include <cmath>
#include <filesystem>
#include <iostream>
#include <stdexcept>
#include <string>
#include <unistd.h>
#include <vector>


const char* fpga_ip = "192.168.5.128";
const std::string experiments_folder = "matlab/";
const std::vector<std::string> split_string = {
    "SPLIT6", "SPLIT7_3", "SPLIT7_2", "SPLIT7_2x", "SPLIT8"};

std::vector<helix::converter_conf> create_conv_conf() {
    return {{-5250, RFDC_DAC_TYPE, 0, 0, true},
            {5250, RFDC_ADC_TYPE, 2, 0, true}};
}

uint8_t parse_split(const std::string& value) {
    if (value == "6") return SPLIT_6;
    if (value == "7.3") return SPLIT_7_3;
    if (value == "7.2") return SPLIT_7_2;
    if (value == "7.2x") return SPLIT_7_2x;
    if (value == "8") return SPLIT_8;
    throw std::invalid_argument("Unsupported split: " + value);
}


int main(int argc, char** argv) {
    uint8_t rx_split = SPLIT_6;
    uint8_t tx_split = SPLIT_7_3;
    int n_packets = 5;
    bool dry_run = false;
    std::string output_root =
        "matlab/RX_data/directrf_5p25_conducted_manual";

    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        if (arg == "--dry-run") {
            dry_run = true;
            continue;
        }
        if (i + 1 >= argc) {
            throw std::invalid_argument("Missing value after " + arg);
        }
        if (arg == "--rx-split") {
            rx_split = parse_split(argv[++i]);
        } else if (arg == "--tx-split") {
            tx_split = parse_split(argv[++i]);
        } else if (arg == "--packets") {
            n_packets = std::stoi(argv[++i]);
        } else if (arg == "--output-dir") {
            output_root = argv[++i];
        } else {
            throw std::invalid_argument("Unknown argument: " + arg);
        }
    }

    if (tx_split == SPLIT_6) {
        throw std::invalid_argument("TX SPLIT6 is not available");
    }
    if (n_packets <= 0 || n_packets > 1000) {
        throw std::invalid_argument("--packets must be in the range 1..1000");
    }

    if (dry_run) {
        std::cout << "Direct-RF 5.25 GHz conducted host-only dry run" << std::endl;
        std::cout << "TX split: " << split_string[tx_split - 1]
                  << ", RX split: " << split_string[rx_split - 1] << std::endl;
        std::cout << "QPSK, n_re=145 (1740 active subcarriers), "
                  << "code_rate=490/1024, BW_MODE_HIGH" << std::endl;
        std::cout << "Priming waveforms: 1, measured packets: "
                  << n_packets << std::endl;
        std::cout << "RX control: continuous; no per-packet rearm" << std::endl;
        std::cout << "Output root: " << output_root << std::endl;
        std::cout << "Hardware connection skipped; transmitted waveforms: 0"
                  << std::endl;
        return 0;
    }

    set_scheduler_options();
    auto radio = helix::helix(fpga_ip);

    uint8_t n_re = 145;
    float rate = 490.0 / 1024;
    uint8_t mod_order = MOD_QPSK;

    helix::stream_str stream_config{};
    stream_config.udp_rx_mss = 1024 * 8;
    stream_config.udp_rx_ifg = stream_config.udp_rx_mss / 10;
    stream_config.radio_tx_mss = pow(2, 32) * 8 - 1;
    stream_config.radio_tx_ifg = 0;
    radio.control->set_streaming_param(stream_config);

    radio.control->configure_radio(rx_split, tx_split, BW_MODE_HIGH,
                                   n_re, mod_order, rate, 0);
    auto radio_parameters = radio.control->get_radio_config();

    std::string ssb_filename =
        experiments_folder + "/TX_data/" +
        get_waveform_filename(mod_order, n_re, rate, SSB_FILE);
    std::vector<int16_t> ssb = load_waveform_from_file(ssb_filename);
    radio.control->load_SSB(ssb);

    // Direct-RF 5.25 GHz profile: even Nyquist zone, two programming passes,
    // and 100 ms settling time after both the zone and NCO updates.
    std::vector<helix::converter_conf> conv_conf = create_conv_conf();
    for (int pass = 0; pass < 2; pass++) {
        radio.control->set_nyquist_zone(RFDC_DAC_TYPE, 0, 0, 1);
        radio.control->set_nyquist_zone(RFDC_ADC_TYPE, 2, 0, 1);
        usleep(100000);

        radio.control->set_freq_band(conv_conf);
        usleep(100000);
    }

    std::string filename =
        experiments_folder + "/TX_data/" +
        get_waveform_filename(mod_order, n_re, rate, tx_split);
    std::vector<int16_t> tx_data = load_waveform_from_file(filename);

    uint32_t num_of_rx_bytes = radio.control->get_num_of_rx_bytes(rx_split);
    helix::slot_str rx_data(num_of_rx_bytes,
                            radio_parameters->ofdm.num_sc * 4);

    const std::string rx_output_folder =
        output_root + "/" + split_string[rx_split - 1];
    std::filesystem::create_directories(rx_output_folder);
    for (int i = 0; i < n_packets; ++i) {
        const std::filesystem::path packet_path =
            std::filesystem::path(rx_output_folder) /
            ("Packet_" + std::to_string(i) + ".bin");
        if (std::filesystem::exists(packet_path)) {
            throw std::runtime_error(
                "Output folder already contains packet files: " +
                rx_output_folder);
        }
    }

    int received_packets = 0;
    std::cout << "Starting Direct-RF 5.25 GHz conducted experiment" << std::endl;
    std::cout << "TX split: " << split_string[tx_split - 1]
              << ", RX split: " << split_string[rx_split - 1] << std::endl;
    std::cout << "RX output folder: " << rx_output_folder << std::endl;

    usleep(10000);
    radio.stream->transmit(tx_data.data(), tx_data.size() * 2);
    radio.control->enable_rx_radio(true);

    for (int i = 0; i < n_packets; i++) {
        radio.stream->transmit(tx_data.data(), tx_data.size() * 2);
        radio.stream->receive(&rx_data, num_of_rx_bytes, false, false, false);

        if (!rx_data.data.empty()) {
            std::string rx_packet_fn =
                rx_output_folder + "/Packet_" + std::to_string(i) + ".bin";
            writeBinaryFile(rx_packet_fn, rx_data.data);
            received_packets++;
            rx_data.data.clear();
            rx_data.data.resize(num_of_rx_bytes);
        }
        usleep(100);
    }

    radio.control->enable_rx_radio(false);
    std::cout << "Experiment finished: received " << received_packets
              << "/" << n_packets << " packets" << std::endl;

    return received_packets == n_packets ? 0 : 2;
}
