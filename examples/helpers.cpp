#include "helpers.h"
#include <iostream>
#include <fstream>
#include <sstream>
#include <vector>
#include <string>
#include <cstring>
#include <cmath>
#include <filesystem>
#include <limits>
#include <stdexcept>
#include "../include/defines.h"

namespace fs = std::filesystem;

namespace {
void ensure_parent_directory(const std::string& filename) {
    fs::path path(filename);
    fs::path parent = path.parent_path();
    if (!parent.empty()) {
        fs::create_directories(parent);
    }
}
}

bool check_data(uint8_t * received_data, uint8_t* sent_data, int num_bytes){
    // Check if the echoed data matches the original data
    if (memcmp(received_data, sent_data, num_bytes) == 0) {
        //std::cout << "Data echoed correctly!" << std::endl;
        return true;
    } else {
        //std::cout << "Data mismatch!" << std::endl;
        return false;
    }
}

std::vector<uint8_t> convertToBytes(const std::vector<int16_t>& input) {
    std::vector<uint8_t> output;
    size_t size = input.size();

    // Ensure the input size is divisible by 8, as we're packing 8 int16 values into one byte
    if (size % 8 != 0) {
        std::cerr << "Input size must be a multiple of 8." << std::endl;
        return output;
    }

    // Process the input 8 bits at a time
    for (size_t i = 0; i < size; i += 8) {
        uint8_t byte = 0;

        // Pack 8 bits (0 or 1) into one byte
        for (int bit = 0; bit < 8; ++bit) {
            // Ensure that the int16 value is either 0 or 1
            if (input[i + bit] != 0 && input[i + bit] != 1) {
                std::cerr << "Input values must be binary (0 or 1)." << std::endl;
                return std::vector<uint8_t>();  // Return empty if input is invalid
            }

            // Shift and add the bit to the byte
            byte |= (input[i + bit] & 1) << (bit);  // Highest bit first
        }

        output.push_back(byte);  // Store the packed byte
    }

    return output;
}

void writeBinaryFile(const std::string &filename, const std::vector<uint8_t> &data) {
    // Create a binary file output stream
    if(data.empty())
        return;

    ensure_parent_directory(filename);
    std::ofstream file(filename, std::ios::binary);

    // Check if the file opened successfully
    if (!file.is_open()) {
        throw std::runtime_error("Could not open binary output file: " + filename);
    }

    file.write(reinterpret_cast<const char*>(data.data()), static_cast<std::streamsize>(data.size()));
    if (!file) {
        throw std::runtime_error("Failed while writing binary output file: " + filename);
    }

    file.close();
    if (!file) {
        throw std::runtime_error("Failed while closing binary output file: " + filename);
    }
}

void writeBinaryFileDouble(const std::string &filename, const std::vector<double> &data) {
    // Create a binary file output stream
    if(data.empty())
        return;

    ensure_parent_directory(filename);
    std::ofstream file(filename, std::ios::binary);

    // Check if the file opened successfully
    if (!file.is_open()) {
        throw std::runtime_error("Could not open double output file: " + filename);
    }

    file.write(reinterpret_cast<const char*>(data.data()),
               static_cast<std::streamsize>(data.size() * sizeof(double)));
    if (!file) {
        throw std::runtime_error("Failed while writing double output file: " + filename);
    }

    file.close();
    if (!file) {
        throw std::runtime_error("Failed while closing double output file: " + filename);
    }
}

std::string get_waveform_filename(uint8_t mod_order, uint8_t n_re,
                                  int code_rate_x1024, uint8_t split){
    if (code_rate_x1024 <= 0 || code_rate_x1024 > 1024) {
        throw std::invalid_argument(
            "code_rate_x1024 must be between 1 and 1024");
    }
    std::string filename;
    switch (mod_order) {
        case MOD_BPSK:
            filename = "/BPSK/";
            break;
        case MOD_QPSK:
            filename = "/QPSK/";
            break;
        case MOD_16QAM:
            filename = "/16QAM/";
            break;
        case MOD_64QAM:
            filename = "/64QAM/";
            break;
        case MOD_256QAM:
            filename = "/256QAM/";
            break;
        default:
            throw std::invalid_argument("Unsupported modulation order: " + std::to_string(mod_order));
    }

    filename = filename + "N_RE_" + std::to_string(n_re) + "_RATE_" +
               std::to_string(code_rate_x1024);

    switch (split) {
        case SPLIT_7_3:
            filename = filename + "/slotFR2_CH1_7.3_TX1.txt";
            break;
        case SPLIT_7_2:
            filename = filename + "/slotFR2_CH1_7.2_TX1.txt";
            break;
        case SPLIT_7_2x:
            filename = filename + "/slotFR2_CH1_7.2x_TX1.txt";
            break;
        case SPLIT_8:
            filename = filename + "/slotFR2_CH1_8_TX1.txt";
            break;
        case SSB_FILE:
            filename = filename + "/slotFR2_CH1_SSB_TX1.txt";
            break;
        case FFT_ACCEL:
            filename = filename + "/slotFR2_CH1_FFT_ACCEL_TX1.txt";
            break;
        case LDPC_ACCEL:
            filename = filename + "/slotFR2_CH1_LDPC_ACCEL_TX1.txt";
            break;
        default:
            throw std::invalid_argument("Unsupported TX waveform split: " + std::to_string(split));
    }
    return  filename;
}

std::string get_waveform_filename(uint8_t mod_order, uint8_t n_re,
                                  float legacy_rate, uint8_t split){
    if (!std::isfinite(legacy_rate) || legacy_rate <= 0.0f ||
        legacy_rate > 1.0f) {
        throw std::invalid_argument("legacy code rate must be in (0, 1]");
    }
    const int code_rate_x1024 =
        static_cast<int>(std::floor(legacy_rate * 1024.0f));
    return get_waveform_filename(mod_order, n_re, code_rate_x1024, split);
}


std::vector<int16_t> load_waveform_from_file(const std::string& filename) {
    std::ifstream file(filename);
    if (!file.is_open()) {
        throw std::runtime_error("Error opening waveform file: " + filename);
    }

    std::vector<int16_t> values;
    std::string line;

    while (std::getline(file, line)) {
        std::stringstream ss(line);
        long value;
        if (!(ss >> value)) {
            throw std::runtime_error("Invalid waveform value in " + filename + ": " + line);
        }
        ss >> std::ws;
        if (!ss.eof()) {
            throw std::runtime_error("Unexpected text in waveform file " + filename + ": " + line);
        }
        if (value < std::numeric_limits<int16_t>::min() ||
            value > std::numeric_limits<int16_t>::max()) {
            throw std::runtime_error("Waveform value is outside int16 range in " + filename);
        }
        values.push_back(static_cast<int16_t>(value));
    }

    file.close();
    if (values.empty()) {
        throw std::runtime_error("Waveform file is empty: " + filename);
    }
    return values;
}

void set_scheduler_options(){
    cpu_set_t mask;
    CPU_ZERO(&mask);
    CPU_SET(0, &mask);  // Bind process to core 0 -- No major impact
    if (sched_setaffinity(0, sizeof(mask), &mask)) {
        std::cerr << "Failed to set process affinity: " << strerror(errno) << std::endl;
    }
    sched_param param{};
    param.sched_priority = sched_get_priority_max(SCHED_FIFO);

    // Set the scheduling policy to FIFO (Real-time)
    if (sched_setscheduler(0, SCHED_FIFO, &param) == -1) {
        std::cerr << "Failed to set process priority: " << strerror(errno) << std::endl;
    }
}
