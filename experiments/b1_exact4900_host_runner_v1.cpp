#include <boost/property_tree/json_parser.hpp>
#include <boost/property_tree/ptree.hpp>

#include <algorithm>
#include <array>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;
namespace pt = boost::property_tree;

namespace {

constexpr const char* kProtocol = "helix-exact4900-b1-1plus5-v1";
constexpr const char* kProfileId =
    "4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x_b1_v1";
constexpr const char* kAttenuatorId =
    "lab609_fixed_20dB_dc8GHz_50ohm_reused_owner_attested";
constexpr const char* kGoldenBootSha256 =
    "0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c";

// This executable intentionally has no HELIX library dependency, socket API,
// IP-address option, or live mode.  It can validate and write a Host-only
// receipt, but cannot open a board connection or transmit a waveform.

class Sha256 {
public:
    Sha256() { reset(); }

    void update(const uint8_t* data, std::size_t length) {
        for (std::size_t i = 0; i < length; ++i) {
            buffer_[buffer_size_++] = data[i];
            if (buffer_size_ == 64U) {
                transform(buffer_.data());
                bit_length_ += 512U;
                buffer_size_ = 0U;
            }
        }
    }

    std::string finish() {
        bit_length_ += static_cast<uint64_t>(buffer_size_) * 8U;
        buffer_[buffer_size_++] = 0x80U;
        if (buffer_size_ > 56U) {
            while (buffer_size_ < 64U) buffer_[buffer_size_++] = 0U;
            transform(buffer_.data());
            buffer_size_ = 0U;
        }
        while (buffer_size_ < 56U) buffer_[buffer_size_++] = 0U;
        for (int shift = 56; shift >= 0; shift -= 8) {
            buffer_[buffer_size_++] =
                static_cast<uint8_t>((bit_length_ >> shift) & 0xffU);
        }
        transform(buffer_.data());

        std::ostringstream out;
        out << std::hex << std::setfill('0');
        for (uint32_t word : state_) out << std::setw(8) << word;
        return out.str();
    }

private:
    static uint32_t rotate_right(uint32_t value, uint32_t count) {
        return (value >> count) | (value << (32U - count));
    }

    void reset() {
        state_ = {{
            0x6a09e667U, 0xbb67ae85U, 0x3c6ef372U, 0xa54ff53aU,
            0x510e527fU, 0x9b05688cU, 0x1f83d9abU, 0x5be0cd19U,
        }};
        buffer_.fill(0U);
        buffer_size_ = 0U;
        bit_length_ = 0U;
    }

    void transform(const uint8_t* block) {
        static constexpr std::array<uint32_t, 64> constants = {{
            0x428a2f98U, 0x71374491U, 0xb5c0fbcfU, 0xe9b5dba5U,
            0x3956c25bU, 0x59f111f1U, 0x923f82a4U, 0xab1c5ed5U,
            0xd807aa98U, 0x12835b01U, 0x243185beU, 0x550c7dc3U,
            0x72be5d74U, 0x80deb1feU, 0x9bdc06a7U, 0xc19bf174U,
            0xe49b69c1U, 0xefbe4786U, 0x0fc19dc6U, 0x240ca1ccU,
            0x2de92c6fU, 0x4a7484aaU, 0x5cb0a9dcU, 0x76f988daU,
            0x983e5152U, 0xa831c66dU, 0xb00327c8U, 0xbf597fc7U,
            0xc6e00bf3U, 0xd5a79147U, 0x06ca6351U, 0x14292967U,
            0x27b70a85U, 0x2e1b2138U, 0x4d2c6dfcU, 0x53380d13U,
            0x650a7354U, 0x766a0abbU, 0x81c2c92eU, 0x92722c85U,
            0xa2bfe8a1U, 0xa81a664bU, 0xc24b8b70U, 0xc76c51a3U,
            0xd192e819U, 0xd6990624U, 0xf40e3585U, 0x106aa070U,
            0x19a4c116U, 0x1e376c08U, 0x2748774cU, 0x34b0bcb5U,
            0x391c0cb3U, 0x4ed8aa4aU, 0x5b9cca4fU, 0x682e6ff3U,
            0x748f82eeU, 0x78a5636fU, 0x84c87814U, 0x8cc70208U,
            0x90befffaU, 0xa4506cebU, 0xbef9a3f7U, 0xc67178f2U,
        }};
        std::array<uint32_t, 64> words{};
        for (std::size_t i = 0; i < 16U; ++i) {
            const std::size_t offset = i * 4U;
            words[i] = (static_cast<uint32_t>(block[offset]) << 24U) |
                       (static_cast<uint32_t>(block[offset + 1U]) << 16U) |
                       (static_cast<uint32_t>(block[offset + 2U]) << 8U) |
                       static_cast<uint32_t>(block[offset + 3U]);
        }
        for (std::size_t i = 16U; i < words.size(); ++i) {
            const uint32_t s0 = rotate_right(words[i - 15U], 7U) ^
                                rotate_right(words[i - 15U], 18U) ^
                                (words[i - 15U] >> 3U);
            const uint32_t s1 = rotate_right(words[i - 2U], 17U) ^
                                rotate_right(words[i - 2U], 19U) ^
                                (words[i - 2U] >> 10U);
            words[i] = words[i - 16U] + s0 + words[i - 7U] + s1;
        }

        uint32_t a = state_[0];
        uint32_t b = state_[1];
        uint32_t c = state_[2];
        uint32_t d = state_[3];
        uint32_t e = state_[4];
        uint32_t f = state_[5];
        uint32_t g = state_[6];
        uint32_t h = state_[7];
        for (std::size_t i = 0; i < words.size(); ++i) {
            const uint32_t sigma1 = rotate_right(e, 6U) ^
                                    rotate_right(e, 11U) ^
                                    rotate_right(e, 25U);
            const uint32_t choice = (e & f) ^ ((~e) & g);
            const uint32_t temp1 = h + sigma1 + choice + constants[i] + words[i];
            const uint32_t sigma0 = rotate_right(a, 2U) ^
                                    rotate_right(a, 13U) ^
                                    rotate_right(a, 22U);
            const uint32_t majority = (a & b) ^ (a & c) ^ (b & c);
            const uint32_t temp2 = sigma0 + majority;
            h = g;
            g = f;
            f = e;
            e = d + temp1;
            d = c;
            c = b;
            b = a;
            a = temp1 + temp2;
        }
        state_[0] += a;
        state_[1] += b;
        state_[2] += c;
        state_[3] += d;
        state_[4] += e;
        state_[5] += f;
        state_[6] += g;
        state_[7] += h;
    }

    std::array<uint32_t, 8> state_{};
    std::array<uint8_t, 64> buffer_{};
    std::size_t buffer_size_ = 0U;
    uint64_t bit_length_ = 0U;
};

std::string sha256_file(const fs::path& path) {
    std::ifstream stream(path, std::ios::binary);
    if (!stream) {
        throw std::runtime_error("cannot read provenance artifact: " +
                                 path.string());
    }
    Sha256 hash;
    std::array<char, 1024 * 1024> buffer{};
    while (stream) {
        stream.read(buffer.data(), static_cast<std::streamsize>(buffer.size()));
        const auto count = stream.gcount();
        if (count > 0) {
            hash.update(reinterpret_cast<const uint8_t*>(buffer.data()),
                        static_cast<std::size_t>(count));
        }
    }
    if (!stream.eof()) {
        throw std::runtime_error("failed while reading provenance artifact: " +
                                 path.string());
    }
    return hash.finish();
}

std::string normalize_sha256(std::string value, const std::string& option) {
    if (value.size() != 64U ||
        !std::all_of(value.begin(), value.end(), [](unsigned char c) {
            return std::isxdigit(c) != 0;
        })) {
        throw std::invalid_argument(
            option + " must contain exactly 64 hexadecimal characters");
    }
    std::transform(value.begin(), value.end(), value.begin(),
                   [](unsigned char c) { return std::tolower(c); });
    return value;
}

std::string json_escape(const std::string& value) {
    std::ostringstream out;
    for (unsigned char c : value) {
        switch (c) {
        case '\"': out << "\\\""; break;
        case '\\': out << "\\\\"; break;
        case '\b': out << "\\b"; break;
        case '\f': out << "\\f"; break;
        case '\n': out << "\\n"; break;
        case '\r': out << "\\r"; break;
        case '\t': out << "\\t"; break;
        default:
            if (c < 0x20U) {
                out << "\\u" << std::hex << std::setw(4) << std::setfill('0')
                    << static_cast<unsigned int>(c) << std::dec;
            } else {
                out << static_cast<char>(c);
            }
        }
    }
    return out.str();
}

struct Config {
    bool dry_run = false;
    bool require_all_packets = false;
    std::map<std::string, std::string> values;
};

const std::vector<std::string> kValueOptions = {
    "--protocol", "--rf-profile", "--center-frequency-mhz",
    "--bandwidth", "--modulation", "--n-re", "--code-rate-x1024",
    "--tx-split", "--rx-split", "--rf-environment", "--attenuation-db",
    "--attenuator-id", "--warmup-packets", "--measured-packets",
    "--expected-rx-bytes", "--expected-udp-datagrams", "--udp-mss",
    "--rfdc-program-passes", "--rfdc-settle-ms",
    "--rx-visible-startup-packets", "--rearm-before-startup-acquisition",
    "--rearm-rx-per-packet", "--rearm-before-first-packet",
    "--reinit-platform-per-packet", "--reconfigure-radio-per-packet",
    "--reconfigure-digital-per-packet", "--direct-loopback-order",
    "--source-faithful-2p4-order", "--arm-rx-before-tx", "--metadata-ce",
    "--metadata-energy", "--metadata-cfo", "--metadata-pre-ce-grid",
    "--verify-rfdc-readback", "--boot-image", "--boot-image-sha256",
    "--waveform-profile", "--waveform-profile-sha256", "--ssb",
    "--ssb-sha256", "--tx", "--tx-sha256", "--mat-reference",
    "--mat-reference-sha256", "--post-decoder", "--post-decoder-sha256",
    "--metrics-analyzer", "--metrics-analyzer-sha256", "--ptrs-reference",
    "--ptrs-reference-sha256", "--acceptance-analyzer",
    "--acceptance-analyzer-sha256", "--decoder-self-test",
    "--decoder-self-test-sha256", "--waveform-catalog",
    "--waveform-catalog-sha256", "--threshold-policy",
    "--b1-threshold-policy-sha256", "--profile-validation-report",
    "--profile-validation-report-sha256", "--a2-tx-off-receipt",
    "--a2-tx-off-receipt-sha256", "--a2-tx-off-manifest",
    "--a2-tx-off-manifest-sha256", "--runner-sha256", "--receipt",
};

void print_usage(const char* argv0) {
    std::cout
        << "Usage: " << argv0 << " --dry-run --require-all-packets [contract options]\n"
        << "\n"
        << "Host-only exact-4900 B1 contract gate v1. It has no live or board mode.\n"
        << "Protocol: " << kProtocol << "\n"
        << "Profile ID: " << kProfileId << "\n"
        << "A successful receipt is not live-RF authorization.\n";
}

Config parse_arguments(int argc, char** argv) {
    Config cfg;
    const std::set<std::string> value_options(kValueOptions.begin(),
                                               kValueOptions.end());
    for (int i = 1; i < argc; ++i) {
        const std::string arg(argv[i]);
        if (arg == "--help") {
            print_usage(argv[0]);
            std::exit(0);
        }
        if (arg == "--dry-run") {
            if (cfg.dry_run) throw std::invalid_argument("duplicate --dry-run");
            cfg.dry_run = true;
            continue;
        }
        if (arg == "--require-all-packets") {
            if (cfg.require_all_packets) {
                throw std::invalid_argument("duplicate --require-all-packets");
            }
            cfg.require_all_packets = true;
            continue;
        }
        if (value_options.count(arg) == 0U) {
            throw std::invalid_argument(
                "unsupported option (Host gate has no board/live mode): " + arg);
        }
        if (cfg.values.count(arg) != 0U) {
            throw std::invalid_argument("duplicate option: " + arg);
        }
        if (i + 1 >= argc) {
            throw std::invalid_argument("missing value for " + arg);
        }
        cfg.values.emplace(arg, argv[++i]);
    }
    if (!cfg.dry_run) {
        throw std::invalid_argument(
            "--dry-run is mandatory; B1 Host gate cannot execute hardware or RF");
    }
    if (!cfg.require_all_packets) {
        throw std::invalid_argument("--require-all-packets is mandatory");
    }
    for (const auto& option : kValueOptions) {
        if (cfg.values.count(option) == 0U) {
            throw std::invalid_argument("missing required option: " + option);
        }
    }
    return cfg;
}

const std::string& value(const Config& cfg, const std::string& option) {
    return cfg.values.at(option);
}

int parse_integer(const Config& cfg, const std::string& option) {
    const std::string& text = value(cfg, option);
    std::size_t consumed = 0U;
    int parsed = 0;
    try {
        parsed = std::stoi(text, &consumed, 10);
    } catch (const std::exception&) {
        throw std::invalid_argument(option + " must be an integer");
    }
    if (consumed != text.size()) {
        throw std::invalid_argument(option + " must be an integer");
    }
    return parsed;
}

double parse_double(const Config& cfg, const std::string& option) {
    const std::string& text = value(cfg, option);
    std::size_t consumed = 0U;
    double parsed = 0.0;
    try {
        parsed = std::stod(text, &consumed);
    } catch (const std::exception&) {
        throw std::invalid_argument(option + " must be numeric");
    }
    if (consumed != text.size() || !std::isfinite(parsed)) {
        throw std::invalid_argument(option + " must be finite numeric data");
    }
    return parsed;
}

void require_string(const Config& cfg, const std::string& option,
                    const std::string& expected) {
    if (value(cfg, option) != expected) {
        throw std::invalid_argument(option + " must equal " + expected);
    }
}

void require_integer(const Config& cfg, const std::string& option,
                     int expected) {
    if (parse_integer(cfg, option) != expected) {
        throw std::invalid_argument(option + " must equal " +
                                    std::to_string(expected));
    }
}

void require_double(const Config& cfg, const std::string& option,
                    double expected) {
    if (std::fabs(parse_double(cfg, option) - expected) > 1e-9) {
        throw std::invalid_argument(option + " must equal " +
                                    std::to_string(expected));
    }
}

fs::path canonical_regular_file(const std::string& raw,
                                const std::string& label) {
    std::error_code ec;
    const fs::path path = fs::weakly_canonical(fs::absolute(raw), ec);
    if (ec || !fs::is_regular_file(path)) {
        throw std::runtime_error(label + " is not a readable regular file: " + raw);
    }
    return path;
}

struct Artifact {
    fs::path path;
    std::string sha256;
};

Artifact verify_artifact(const Config& cfg, const std::string& path_option,
                         const std::string& hash_option) {
    Artifact artifact;
    artifact.path = canonical_regular_file(value(cfg, path_option), path_option);
    const std::string expected = normalize_sha256(value(cfg, hash_option), hash_option);
    artifact.sha256 = sha256_file(artifact.path);
    if (artifact.sha256 != expected) {
        throw std::runtime_error(hash_option + " mismatch for " +
                                 artifact.path.string() + ": expected " +
                                 expected + ", got " + artifact.sha256);
    }
    return artifact;
}

template <typename T>
void require_json(const pt::ptree& tree, const std::string& key,
                  const T& expected, const std::string& document) {
    T actual{};
    try {
        actual = tree.get<T>(key);
    } catch (const std::exception&) {
        throw std::runtime_error(document + " missing or invalid key " + key);
    }
    if (actual != expected) {
        std::ostringstream message;
        message << document << " mismatch at " << key << ": expected "
                << expected << ", got " << actual;
        throw std::runtime_error(message.str());
    }
}

void require_json_double(const pt::ptree& tree, const std::string& key,
                         double expected, const std::string& document) {
    double actual = 0.0;
    try {
        actual = tree.get<double>(key);
    } catch (const std::exception&) {
        throw std::runtime_error(document + " missing or invalid key " + key);
    }
    if (!std::isfinite(actual) || std::fabs(actual - expected) > 1e-9) {
        throw std::runtime_error(document + " mismatch at " + key);
    }
}

pt::ptree read_json(const fs::path& path, const std::string& label) {
    pt::ptree tree;
    try {
        pt::read_json(path.string(), tree);
    } catch (const std::exception& ex) {
        throw std::runtime_error(label + " is not valid JSON: " + ex.what());
    }
    return tree;
}

fs::path resolve_member(const fs::path& document_path,
                        const std::string& member) {
    fs::path path(member);
    if (path.is_relative()) path = document_path.parent_path() / path;
    return canonical_regular_file(path.string(), "profile member");
}

void require_same_path(const fs::path& expected, const fs::path& actual,
                       const std::string& label) {
    if (expected != actual) {
        throw std::runtime_error(label + " path mismatch: expected " +
                                 expected.string() + ", got " + actual.string());
    }
}

void validate_cli_contract(const Config& cfg) {
    require_string(cfg, "--protocol", kProtocol);
    require_string(cfg, "--rf-profile", "4p9-hfb-4to5");
    require_double(cfg, "--center-frequency-mhz", 4900.0);
    require_string(cfg, "--bandwidth", "BW_MODE_LOW");
    require_string(cfg, "--modulation", "QPSK");
    require_integer(cfg, "--n-re", 145);
    require_integer(cfg, "--code-rate-x1024", 490);
    require_string(cfg, "--tx-split", "SPLIT7_2x");
    require_string(cfg, "--rx-split", "SPLIT7_2x");
    require_string(cfg, "--rf-environment", "conducted");
    require_double(cfg, "--attenuation-db", 20.0);
    require_string(cfg, "--attenuator-id", kAttenuatorId);
    require_integer(cfg, "--warmup-packets", 1);
    require_integer(cfg, "--measured-packets", 5);
    require_integer(cfg, "--expected-rx-bytes", 97440);
    require_integer(cfg, "--expected-udp-datagrams", 12);
    require_integer(cfg, "--udp-mss", 8192);
    require_integer(cfg, "--rfdc-program-passes", 1);
    require_integer(cfg, "--rfdc-settle-ms", 100);
    require_integer(cfg, "--verify-rfdc-readback", 1);

    const std::array<const char*, 13> disabled_options = {{
        "--rx-visible-startup-packets",
        "--rearm-before-startup-acquisition",
        "--rearm-rx-per-packet",
        "--rearm-before-first-packet",
        "--reinit-platform-per-packet",
        "--reconfigure-radio-per-packet",
        "--reconfigure-digital-per-packet",
        "--direct-loopback-order",
        "--source-faithful-2p4-order",
        "--arm-rx-before-tx",
        "--metadata-ce",
        "--metadata-energy",
        "--metadata-cfo",
    }};
    for (const char* option : disabled_options) require_integer(cfg, option, 0);
    require_integer(cfg, "--metadata-pre-ce-grid", 0);
}

struct Evidence {
    Artifact boot;
    Artifact profile;
    Artifact ssb;
    Artifact tx;
    Artifact mat_reference;
    Artifact post_decoder;
    Artifact metrics_analyzer;
    Artifact acceptance_analyzer;
    Artifact ptrs_reference;
    Artifact decoder_self_test;
    Artifact waveform_catalog;
    Artifact threshold_policy;
    Artifact profile_validation_report;
    Artifact a2_tx_off_receipt;
    Artifact a2_tx_off_manifest;
    Artifact runner;
};

Evidence verify_evidence(const Config& cfg, const char* argv0) {
    Evidence evidence;
    evidence.boot = verify_artifact(cfg, "--boot-image", "--boot-image-sha256");
    if (evidence.boot.sha256 != kGoldenBootSha256) {
        throw std::runtime_error("BOOT hash is not the declared known-good image");
    }
    evidence.profile = verify_artifact(
        cfg, "--waveform-profile", "--waveform-profile-sha256");
    evidence.ssb = verify_artifact(cfg, "--ssb", "--ssb-sha256");
    evidence.tx = verify_artifact(cfg, "--tx", "--tx-sha256");
    evidence.mat_reference = verify_artifact(
        cfg, "--mat-reference", "--mat-reference-sha256");
    evidence.post_decoder = verify_artifact(
        cfg, "--post-decoder", "--post-decoder-sha256");
    evidence.metrics_analyzer = verify_artifact(
        cfg, "--metrics-analyzer", "--metrics-analyzer-sha256");
    evidence.acceptance_analyzer = verify_artifact(
        cfg, "--acceptance-analyzer", "--acceptance-analyzer-sha256");
    evidence.ptrs_reference = verify_artifact(
        cfg, "--ptrs-reference", "--ptrs-reference-sha256");
    evidence.decoder_self_test = verify_artifact(
        cfg, "--decoder-self-test", "--decoder-self-test-sha256");
    evidence.waveform_catalog = verify_artifact(
        cfg, "--waveform-catalog", "--waveform-catalog-sha256");
    evidence.threshold_policy = verify_artifact(
        cfg, "--threshold-policy", "--b1-threshold-policy-sha256");
    evidence.profile_validation_report = verify_artifact(
        cfg, "--profile-validation-report",
        "--profile-validation-report-sha256");
    evidence.a2_tx_off_receipt = verify_artifact(
        cfg, "--a2-tx-off-receipt", "--a2-tx-off-receipt-sha256");
    evidence.a2_tx_off_manifest = verify_artifact(
        cfg, "--a2-tx-off-manifest", "--a2-tx-off-manifest-sha256");

    std::error_code ec;
    fs::path executable = fs::canonical("/proc/self/exe", ec);
    if (ec || !fs::is_regular_file(executable)) {
        executable = canonical_regular_file(argv0, "Host gate runner");
    }
    evidence.runner.path = executable;
    evidence.runner.sha256 = sha256_file(executable);
    const std::string expected_runner =
        normalize_sha256(value(cfg, "--runner-sha256"), "--runner-sha256");
    if (evidence.runner.sha256 != expected_runner) {
        throw std::runtime_error("--runner-sha256 mismatch for Host gate binary");
    }
    return evidence;
}

void validate_profile(const Evidence& evidence) {
    const pt::ptree profile = read_json(evidence.profile.path, "waveform profile");
    require_json(profile, "schema_version", 1, "waveform profile");
    require_json(profile, "profile_id", std::string(kProfileId), "waveform profile");
    require_json(profile, "host_gate_status",
                 std::string("PASS_HOST_ONLY_B1_READY"), "waveform profile");
    require_json(profile, "safety.live_rf_authorized", false, "waveform profile");
    require_json(profile, "rf.profile", std::string("4p9-hfb-4to5"),
                 "waveform profile");
    require_json_double(profile, "rf.center_frequency_mhz", 4900.0,
                        "waveform profile");
    require_json(profile, "rf.intended_environment", std::string("conducted"),
                 "waveform profile");
    require_json(profile, "phy.bandwidth_mode", std::string("BW_MODE_LOW"),
                 "waveform profile");
    require_json(profile, "phy.modulation", std::string("QPSK"),
                 "waveform profile");
    require_json(profile, "phy.n_re", 145, "waveform profile");
    require_json(profile, "phy.code_rate_x1024", 490, "waveform profile");
    require_json(profile, "phy.tx_split", std::string("SPLIT7_2x"),
                 "waveform profile");
    require_json(profile, "phy.rx_split", std::string("SPLIT7_2x"),
                 "waveform profile");
    require_json(profile, "phy.expected_rx_bytes", 97440, "waveform profile");
    require_json(profile, "rx_grid_contract.udp_payload_bytes", 8192,
                 "waveform profile");
    require_json(profile, "rx_grid_contract.expected_udp_datagrams", 12,
                 "waveform profile");

    require_same_path(evidence.ssb.path,
                      resolve_member(evidence.profile.path,
                                     profile.get<std::string>("artifacts.ssb.path")),
                      "SSB");
    require_same_path(evidence.tx.path,
                      resolve_member(evidence.profile.path,
                                     profile.get<std::string>("artifacts.tx.path")),
                      "TX waveform");
    require_same_path(
        evidence.mat_reference.path,
        resolve_member(evidence.profile.path,
                       profile.get<std::string>("artifacts.mat_reference.path")),
        "MAT reference");
    require_same_path(
        evidence.post_decoder.path,
        resolve_member(evidence.profile.path,
                       profile.get<std::string>("host_receiver.analyzer.path")),
        "post decoder");
    require_same_path(
        evidence.metrics_analyzer.path,
        resolve_member(evidence.profile.path,
                       profile.get<std::string>("b1_acceptance.metrics_analyzer.path")),
        "B1 metrics analyzer");
    require_same_path(
        evidence.ptrs_reference.path,
        resolve_member(evidence.profile.path,
                       profile.get<std::string>("b1_acceptance.ptrs_reference.path")),
        "PTRS reference");
    require_same_path(
        evidence.acceptance_analyzer.path,
        resolve_member(
            evidence.profile.path,
            profile.get<std::string>("b1_acceptance.acceptance_analyzer.path")),
        "B1 acceptance analyzer");
    require_same_path(
        evidence.profile_validation_report.path,
        resolve_member(evidence.profile.path,
                       profile.get<std::string>("validation.report.path")),
        "profile validation report");
    require_same_path(
        evidence.a2_tx_off_receipt.path,
        resolve_member(evidence.profile.path,
                       profile.get<std::string>("a2_tx_off_provenance.receipt.path")),
        "A2 TX-off receipt");
    require_same_path(
        evidence.a2_tx_off_manifest.path,
        resolve_member(
            evidence.profile.path,
            profile.get<std::string>("a2_tx_off_provenance.manifest.path")),
        "A2 TX-off manifest");

    require_json(profile, "artifacts.ssb.sha256", evidence.ssb.sha256,
                 "waveform profile");
    require_json(profile, "artifacts.tx.sha256", evidence.tx.sha256,
                 "waveform profile");
    require_json(profile, "artifacts.mat_reference.sha256",
                 evidence.mat_reference.sha256, "waveform profile");
    require_json(profile, "host_receiver.analyzer.sha256",
                 evidence.post_decoder.sha256, "waveform profile");
    require_json(profile, "b1_acceptance.metrics_analyzer.sha256",
                 evidence.metrics_analyzer.sha256, "waveform profile");
    require_json(profile, "b1_acceptance.ptrs_reference.sha256",
                 evidence.ptrs_reference.sha256, "waveform profile");
    require_json(profile, "b1_acceptance.acceptance_analyzer.sha256",
                 evidence.acceptance_analyzer.sha256, "waveform profile");
    require_json(profile, "validation.report.sha256",
                 evidence.profile_validation_report.sha256, "waveform profile");
    require_json(profile, "a2_tx_off_provenance.receipt.sha256",
                 evidence.a2_tx_off_receipt.sha256, "waveform profile");
    require_json(profile, "a2_tx_off_provenance.manifest.sha256",
                 evidence.a2_tx_off_manifest.sha256, "waveform profile");
}

void validate_policy(const Evidence& evidence) {
    const pt::ptree policy =
        read_json(evidence.threshold_policy.path, "threshold policy");
    require_json(policy, "schema_version", 1, "threshold policy");
    require_json(policy, "policy_id",
                 std::string("exact4900_bw_low_rx7_2x_b1_thresholds_approved_v1"),
                 "threshold policy");
    require_json(policy, "approval_status", std::string("PREDECLARED_APPROVED"),
                 "threshold policy");
    require_json(
        policy, "approval_scope",
        std::string("THRESHOLDS_AND_HOST_GATE_ONLY_NO_LIVE_RF_AUTHORITY"),
        "threshold policy");
    require_json(policy, "live_tx_authorization", false, "threshold policy");
    require_json(policy, "profile.waveform_profile_id", std::string(kProfileId),
                 "threshold policy");
    require_json(policy, "profile.waveform_profile_sha256",
                 evidence.profile.sha256, "threshold policy");
    require_json_double(policy, "profile.center_frequency_mhz", 4900.0,
                        "threshold policy");
    require_json(policy, "profile.bandwidth_mode", std::string("BW_MODE_LOW"),
                 "threshold policy");
    require_json(policy, "profile.rx_split", std::string("SPLIT7_2x"),
                 "threshold policy");
    require_json(policy, "profile.tx_split", std::string("SPLIT7_2x"),
                 "threshold policy");
    require_json(policy, "profile.modulation", std::string("QPSK"),
                 "threshold policy");
    require_json(policy, "profile.n_re", 145, "threshold policy");
    require_json(policy, "profile.code_rate_x1024", 490, "threshold policy");
    require_json(policy, "profile.warmup_packets", 1, "threshold policy");
    require_json(policy, "profile.expected_packets", 5, "threshold policy");
    require_json(policy, "profile.max_live_process_attempts", 1,
                 "threshold policy");
    require_json(policy, "profile.expected_grid_bytes", 97440,
                 "threshold policy");
    require_json(policy, "profile.expected_udp_datagrams_per_grid", 12,
                 "threshold policy");
    require_json_double(policy, "profile.attenuation_db", 20.0,
                        "threshold policy");
    require_json(policy, "profile.attenuator_id", std::string(kAttenuatorId),
                 "threshold policy");
    require_json(policy, "profile.rfdc_program_passes", 1, "threshold policy");
    require_json(policy, "profile.rfdc_settle_ms", 100, "threshold policy");
    require_json(policy, "profile.golden_boot_sha256",
                 std::string(kGoldenBootSha256), "threshold policy");
    require_json(policy, "profile.metrics_analyzer_sha256",
                 evidence.metrics_analyzer.sha256, "threshold policy");
    require_json(policy, "profile.acceptance_analyzer_sha256",
                 evidence.acceptance_analyzer.sha256, "threshold policy");
    require_json(policy, "profile.canonical_decoder_sha256",
                 evidence.post_decoder.sha256, "threshold policy");
    require_json(policy, "profile.ptrs_reference_sha256",
                 evidence.ptrs_reference.sha256, "threshold policy");
    require_json(policy, "profile.a2_tx_off_receipt_sha256",
                 evidence.a2_tx_off_receipt.sha256, "threshold policy");
    require_json(policy, "profile.a2_tx_off_manifest_sha256",
                 evidence.a2_tx_off_manifest.sha256, "threshold policy");

    require_json_double(
        policy, "thresholds.min_dmrs_equalized_normalized_correlation_per_symbol",
        0.95, "threshold policy");
    require_json_double(policy, "thresholds.max_qpsk_evm_rms_percent", 30.0,
                        "threshold policy");
    require_json_double(policy,
                        "thresholds.max_qpsk_evm_per_symbol_rms_percent", 40.0,
                        "threshold policy");
    require_json_double(policy, "thresholds.min_raw_tail_mean_power_ratio", 0.85,
                        "threshold policy");
    require_json_double(policy,
                        "thresholds.min_raw_tail_per_symbol_power_ratio", 0.75,
                        "threshold policy");
    require_json(policy, "thresholds.max_exact_saturation_count", 0,
                 "threshold policy");
    require_json(policy, "selection_protocol.protocol_id", std::string(kProtocol),
                 "threshold policy");
    require_json(policy,
                 "selection_protocol.required_before_any_future_live_capture",
                 true, "threshold policy");
    require_json(policy,
                 "selection_protocol.required_host_gate_receipt_kind",
                 std::string("HELIX_B1_EXACT4900_HOST_GATE_V1"),
                 "threshold policy");
    require_json(policy,
                 "selection_protocol.required_future_live_approval_receipt_kind",
                 std::string("HELIX_B1_LIVE_APPROVAL_V1"),
                 "threshold policy");
    require_json(policy,
                 "selection_protocol.required_future_live_approval_status",
                 std::string("B1_LIVE_APPROVED"), "threshold policy");
}

void write_artifact(std::ostream& out, const std::string& name,
                    const Artifact& artifact, bool comma) {
    out << "      \"" << name << "\": {\"path\": \""
        << json_escape(artifact.path.string()) << "\", \"sha256\": \""
        << artifact.sha256 << "\"}" << (comma ? "," : "") << "\n";
}

void write_receipt(const Config& cfg, const Evidence& evidence) {
    const fs::path receipt = fs::absolute(value(cfg, "--receipt"));
    if (fs::exists(receipt)) {
        throw std::runtime_error("refusing to overwrite existing receipt: " +
                                 receipt.string());
    }
    if (!receipt.parent_path().empty() && !fs::exists(receipt.parent_path())) {
        throw std::runtime_error(
            "receipt parent directory must already exist: " +
            receipt.parent_path().string());
    }
    const fs::path temporary = receipt.string() + ".partial";
    if (fs::exists(temporary)) {
        throw std::runtime_error("refusing to overwrite partial receipt: " +
                                 temporary.string());
    }
    {
        std::ofstream out(temporary, std::ios::binary | std::ios::out);
        if (!out) {
            throw std::runtime_error("cannot create receipt: " + temporary.string());
        }
        out << "{\n"
            << "  \"schema_version\": 1,\n"
            << "  \"receipt_kind\": \"HELIX_B1_EXACT4900_HOST_GATE_V1\",\n"
            << "  \"status\": \"PASS_HOST_ONLY_B1_READY\",\n"
            << "  \"host_only\": true,\n"
            << "  \"dry_run\": true,\n"
            << "  \"network_access\": false,\n"
            << "  \"hardware_access\": false,\n"
            << "  \"rf_transmission\": false,\n"
            << "  \"live_authorization\": false,\n"
            << "  \"live_execution_possible\": false,\n"
            << "  \"hardware_dispatch_capability\": false,\n"
            << "  \"policy_verified_before_hardware\": true,\n"
            << "  \"protocol_id\": \"" << kProtocol << "\",\n"
            << "  \"bindings\": {\n"
            << "    \"profile_id\": \"" << kProfileId << "\",\n"
            << "    \"profile_sha256\": \"" << evidence.profile.sha256 << "\",\n"
            << "    \"policy_id\": \"exact4900_bw_low_rx7_2x_b1_thresholds_approved_v1\",\n"
            << "    \"policy_sha256\": \"" << evidence.threshold_policy.sha256 << "\",\n"
            << "    \"host_gate_runner_sha256\": \"" << evidence.runner.sha256 << "\",\n"
            << "    \"boot_sha256\": \"" << evidence.boot.sha256 << "\",\n"
            << "    \"metrics_analyzer_sha256\": \"" << evidence.metrics_analyzer.sha256 << "\",\n"
            << "    \"acceptance_analyzer_sha256\": \"" << evidence.acceptance_analyzer.sha256 << "\",\n"
            << "    \"ptrs_reference_sha256\": \"" << evidence.ptrs_reference.sha256 << "\",\n"
            << "    \"profile_validation_report_sha256\": \"" << evidence.profile_validation_report.sha256 << "\",\n"
            << "    \"a2_tx_off_receipt_sha256\": \"" << evidence.a2_tx_off_receipt.sha256 << "\",\n"
            << "    \"a2_tx_off_manifest_sha256\": \"" << evidence.a2_tx_off_manifest.sha256 << "\"\n"
            << "  },\n"
            << "  \"attenuation\": {\n"
            << "    \"attenuation_db\": 20,\n"
            << "    \"attenuator_id\": \"" << kAttenuatorId << "\",\n"
            << "    \"owner_attested\": true\n"
            << "  },\n"
            << "  \"sequence\": {\n"
            << "    \"warmup_packets\": 1,\n"
            << "    \"measured_packets\": 5,\n"
            << "    \"max_live_process_attempts\": 1,\n"
            << "    \"require_all_packets\": true\n"
            << "  },\n"
            << "  \"contract\": {\n"
            << "    \"center_frequency_mhz\": 4900,\n"
            << "    \"bandwidth_mode\": \"BW_MODE_LOW\",\n"
            << "    \"modulation\": \"QPSK\",\n"
            << "    \"n_re\": 145,\n"
            << "    \"code_rate_x1024\": 490,\n"
            << "    \"tx_split\": \"SPLIT7_2x\",\n"
            << "    \"rx_split\": \"SPLIT7_2x\",\n"
            << "    \"rf_environment\": \"conducted\",\n"
            << "    \"attenuation_db\": 20,\n"
            << "    \"attenuator_id\": \"" << kAttenuatorId << "\",\n"
            << "    \"warmup_packets\": 1,\n"
            << "    \"measured_packets\": 5,\n"
            << "    \"require_all_packets\": true,\n"
            << "    \"expected_rx_bytes\": 97440,\n"
            << "    \"expected_udp_datagrams\": 12,\n"
            << "    \"udp_mss\": 8192,\n"
            << "    \"rfdc_program_passes\": 1,\n"
            << "    \"rfdc_settle_ms\": 100,\n"
            << "    \"rfdc_readback_required_for_future_live\": true,\n"
            << "    \"startup_rearm_reinit_reconfigure_metadata_diagnostics\": false\n"
            << "  },\n"
            << "  \"provenance\": {\n";
        write_artifact(out, "host_gate_runner", evidence.runner, true);
        write_artifact(out, "golden_boot", evidence.boot, true);
        write_artifact(out, "waveform_profile", evidence.profile, true);
        write_artifact(out, "ssb", evidence.ssb, true);
        write_artifact(out, "tx", evidence.tx, true);
        write_artifact(out, "mat_reference", evidence.mat_reference, true);
        write_artifact(out, "post_decoder", evidence.post_decoder, true);
        write_artifact(out, "metrics_analyzer", evidence.metrics_analyzer, true);
        write_artifact(out, "acceptance_analyzer",
                       evidence.acceptance_analyzer, true);
        write_artifact(out, "ptrs_reference", evidence.ptrs_reference, true);
        write_artifact(out, "decoder_self_test", evidence.decoder_self_test, true);
        write_artifact(out, "waveform_catalog", evidence.waveform_catalog, true);
        write_artifact(out, "threshold_policy", evidence.threshold_policy, true);
        write_artifact(out, "profile_validation_report",
                       evidence.profile_validation_report, true);
        write_artifact(out, "a2_tx_off_receipt",
                       evidence.a2_tx_off_receipt, true);
        write_artifact(out, "a2_tx_off_manifest",
                       evidence.a2_tx_off_manifest, false);
        out << "  },\n"
            << "  \"next_gate\": \"SEPARATE_LIVE_APPROVAL_RECEIPT_REQUIRED\",\n"
            << "  \"network_note\": \"HELIX firmware does not answer ICMP; ICMP was not attempted\"\n"
            << "}\n";
        out.flush();
        if (!out) {
            throw std::runtime_error("failed to write receipt: " + temporary.string());
        }
    }
    std::error_code ec;
    fs::rename(temporary, receipt, ec);
    if (ec) {
        throw std::runtime_error("failed to finalize receipt: " + ec.message());
    }
    std::cout << "B1_HOST_GATE_PASS\n"
              << "receipt=" << receipt.string() << "\n"
              << "live_authorization=false\n"
              << "network_access=false\n"
              << "hardware_access=false\n"
              << "rf_transmission=false\n";
}

}  // namespace

int main(int argc, char** argv) {
    try {
        const Config cfg = parse_arguments(argc, argv);
        validate_cli_contract(cfg);
        const Evidence evidence = verify_evidence(cfg, argv[0]);
        validate_profile(evidence);
        validate_policy(evidence);
        write_receipt(cfg, evidence);
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "B1_HOST_GATE_REJECT: " << ex.what() << "\n"
                  << "live_authorization=false\n"
                  << "network_access=false\n"
                  << "hardware_access=false\n"
                  << "rf_transmission=false\n";
        return 2;
    }
}
