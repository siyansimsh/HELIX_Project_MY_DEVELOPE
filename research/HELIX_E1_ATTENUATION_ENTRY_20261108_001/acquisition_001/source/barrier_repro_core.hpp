#pragma once
// Isolated successor three-process identity adapter shared by
// mock and hardware adapters. No firmware/RTL/BOOT change or retry lives here.
#include <boost/property_tree/json_parser.hpp>
#include <boost/property_tree/ptree.hpp>
#include <algorithm>
#include <cerrno>
#include <chrono>
#include <cstdint>
#include <csignal>
#include <cstring>
#include <fcntl.h>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <unistd.h>
#include <vector>

namespace campaign_a {
namespace fs = std::filesystem;
using Json = boost::property_tree::ptree;
inline constexpr const char* kCampaignId =
    "HELIX_MP4_RF_APPLICATION_BRIDGE_001";
inline constexpr const char* kProtocolId =
    "helix-mp4-rx72-chunk-v1";
inline constexpr const char* kSuccessorBootSha256 =
    "94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906";
inline volatile std::sig_atomic_t interrupted = 0;
inline void stop_signal(int) { interrupted = 1; }
inline void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}
inline Json read_json(const fs::path& path) {
    Json value;
    boost::property_tree::read_json(path.string(), value);
    return value;
}
inline std::string json_text(const Json& value) {
    std::ostringstream out;
    boost::property_tree::write_json(out, value, false);
    return out.str();
}
inline void write_all(int fd, const std::string& value) {
    size_t offset = 0;
    while (offset < value.size()) {
        const auto n = ::write(fd, value.data() + offset, value.size() - offset);
        if (n < 0 && errno == EINTR) continue;
        require(n > 0, "evidence write failed");
        offset += static_cast<size_t>(n);
    }
    require(::fsync(fd) == 0, "evidence fsync failed");
}
inline void sync_directory(const fs::path& directory) {
    const int fd = ::open(directory.c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    require(fd >= 0, "directory open failed");
    const int rc = ::fsync(fd);
    ::close(fd);
    require(rc == 0, "directory fsync failed");
}
inline void exclusive_text(const fs::path& path, const std::string& value) {
    const int fd = ::open(path.c_str(), O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0644);
    require(fd >= 0, "refuse overwrite/unavailable evidence path: " + path.string());
    try { write_all(fd, value); } catch (...) { ::close(fd); throw; }
    ::close(fd);
    sync_directory(path.parent_path());
}
inline void new_directory(const fs::path& path) {
    require(!fs::exists(path), "refuse output reuse: " + path.string());
    fs::create_directories(path.parent_path());
    require(fs::create_directory(path), "exclusive output directory failed");
    sync_directory(path.parent_path());
}

class Ledger {
    int fd_ = -1;
    bool finished_ = false;
    int attempts_ = 0;
    std::string scope_;
public:
    Ledger(const fs::path& path, const std::string& scope,
           const std::string& spec_hash, const std::string& approval_hash) : scope_(scope) {
        // Fixed campaign path, O_EXCL, and fsync before any board constructor.
        // Crash, signal, failure, or success all consume this one process lease.
        fd_ = ::open(path.c_str(), O_WRONLY | O_CREAT | O_EXCL | O_APPEND | O_CLOEXEC | O_NOFOLLOW, 0644);
        require(fd_ >= 0, "campaign already claimed or ledger unavailable");
        try {
            Json row;
            row.put("event", "PROCESS_CLAIM"); row.put("scope", scope_);
            row.put("spec_sha256", spec_hash); row.put("approval_sha256", approval_hash);
            row.put("pid", ::getpid()); row.put("live_process_budget", 1);
            write_all(fd_, json_text(row)); sync_directory(path.parent_path());
        } catch (...) { ::close(fd_); fd_ = -1; throw; }
    }
    Ledger(const Ledger&) = delete;
    Ledger& operator=(const Ledger&) = delete;
    ~Ledger() { if (fd_ >= 0) ::close(fd_); }
    int attempts() const { return attempts_; }
    void event(const std::string& event_name, const std::string& detail = "") {
        Json row; row.put("event", event_name); row.put("scope", scope_);
        row.put("attempts", attempts_); row.put("detail", detail);
        write_all(fd_, json_text(row));
    }
    void reserve_tx(int index, bool rx_enabled) {
        require(!finished_ && !interrupted, "campaign stopped or interrupted");
        require(attempts_ < 2 && index == attempts_ - 1, "TX budget/order violation");
        require(rx_enabled == (index >= 0), "RX state violates priming/measured contract");
        // Reservation is intentionally BEFORE transmit(): a trigger may take
        // effect even if its ACK/data send subsequently fails.
        ++attempts_;
        event("TX_ATTEMPT_RESERVED", index < 0 ? "PRIMING_RX_DISABLED" : "MEASURED_" + std::to_string(index));
    }
    void finish(bool passed, const std::string& detail) {
        require(!finished_, "ledger already terminal");
        finished_ = true;
        event(passed ? "CAPTURE_COMPLETE_NOT_B1_ACCEPTANCE" : "STOP_FAILED", detail);
    }
};

// Exact status contract from stream-manager register zero. Only bit zero is
// authoritative here. It means TX packet_fragmentation accepted its final
// configured transfer and returned to WAIT_TRIGGER; it is not FIFO/RF idle.
inline constexpr uint32_t kTxFragmentationCompletionMask = 0x1u;
inline constexpr uint32_t kTxFragmentationStatusAddress = 0xB000A000u;
inline constexpr int64_t kCompletionDeadlineUs = 25000;
inline constexpr int64_t kInitialPollBackoffUs = 100;
inline constexpr int64_t kMaximumPollBackoffUs = 1000;

struct BarrierSample {
    std::string phase;
    int64_t elapsed_us = 0;
    uint32_t raw_value = 0;
};

class TxFragmentationCompletionBarrier {
    bool baseline_zero_observed_ = false;
    bool transition_observed_ = false;
    std::vector<BarrierSample> samples_;
public:
    void observe_pre_priming_baseline(uint32_t raw_value) {
        samples_.push_back({"PRE_PRIMING_BASELINE", 0, raw_value});
        require((raw_value & kTxFragmentationCompletionMask) == 0,
            "stale TX transfer_completed=1 before priming; 0->1 transition not established");
        baseline_zero_observed_ = true;
    }
    template<class Reader, class Observer>
    void wait_after_priming(Reader&& read_status, Observer&& observe) {
        require(baseline_zero_observed_,
            "TX completion barrier was not armed with a zero baseline");
        require(!transition_observed_, "TX completion transition already consumed");
        const auto start = std::chrono::steady_clock::now();
        int64_t backoff_us = kInitialPollBackoffUs;
        while (true) {
            const auto before_read = std::chrono::steady_clock::now();
            const auto before_elapsed = std::chrono::duration_cast<std::chrono::microseconds>(
                before_read - start).count();
            require(before_elapsed < kCompletionDeadlineUs,
                "TX transfer_completed remained 0 until 25 ms deadline");

            const uint32_t raw_value = read_status();
            const auto after_read = std::chrono::steady_clock::now();
            const auto elapsed_us = std::chrono::duration_cast<std::chrono::microseconds>(
                after_read - start).count();
            samples_.push_back({"POST_PRIMING_POLL", elapsed_us, raw_value});
            observe(samples_.back());

            // A status read that returns after the deadline cannot turn a
            // timeout into PASS, even if its returned bit is one.
            require(elapsed_us <= kCompletionDeadlineUs,
                "TX completion status read exceeded 25 ms deadline");
            if ((raw_value & kTxFragmentationCompletionMask) != 0) {
                transition_observed_ = true;
                return;
            }
            const int64_t remaining_us = kCompletionDeadlineUs - elapsed_us;
            require(remaining_us > 0,
                "TX transfer_completed remained 0 until 25 ms deadline");
            const int64_t sleep_us = std::min(backoff_us, remaining_us);
            std::this_thread::sleep_for(std::chrono::microseconds(sleep_us));
            backoff_us = std::min(backoff_us * 2, kMaximumPollBackoffUs);
        }
    }
    bool baseline_zero_observed() const { return baseline_zero_observed_; }
    bool transition_observed() const { return transition_observed_; }
    const std::vector<BarrierSample>& samples() const { return samples_; }
};

struct Capture {
    bool receive_ok = false;
    bool desynchronized = false;
    bool counters_available = false;
    bool counters_clean = false;
    size_t received_bytes = 0;
    std::vector<size_t> lengths;
    std::string status;
};
inline bool complete(const Capture& capture) {
    const std::vector<size_t> expected{8192,8192,8192,8192,8192,8192,8192,8192,8192,8192,8192,7328};
    return capture.receive_ok && !capture.desynchronized && capture.counters_available &&
        capture.counters_clean && capture.received_bytes == 97440 &&
        capture.lengths == expected && capture.status == "complete";
}

template<class Adapter>
void acquire(Adapter& io, Ledger& ledger) {
    try {
        require(!interrupted, "interrupted before preflight");
        io.preflight(); // configured RFDC/PL/LDPC receipts and stale queues
        ledger.event("PREFLIGHT_COMPLETE");
        io.arm_priming_completion_barrier();
        ledger.event("TX_FRAGMENTATION_BASELINE_ZERO");
        ledger.reserve_tx(-1, false);
        io.transmit(-1);
        require(!interrupted, "interrupted after priming");
        io.wait_priming_completion_barrier();
        ledger.event("TX_FRAGMENTATION_COMPLETION_0_TO_1");
        io.enable_rx();
        for (int index = 0; index < 1; ++index) {
            ledger.reserve_tx(index, true);
            io.transmit(index);
            const Capture capture = io.receive_and_preserve(index);
            io.observe_after_measured();
            ledger.event("MEASURED_RECEIPT", std::to_string(index) + ":" + capture.status);
            require(complete(capture), "measured acquisition incomplete/transport evidence failed at " + std::to_string(index));
            require(!interrupted, "interrupted after receive");
            io.between_packets();
        }
        io.disable_rx();
        ledger.finish(true, "1 complete grid; CRC/BER/quality still require offline analysis");
    } catch (const std::exception& error) {
        try { io.disable_rx(); } catch (const std::exception& cleanup) {
            ledger.event("RX_DISABLE_UNCONFIRMED", cleanup.what());
        }
        ledger.finish(false, error.what());
        throw;
    }
}

// Shared real receipt validation, also used by the no-network negative tests.
inline void validate_host_receipt(const Json& receipt) {
    require(receipt.get<int>("implementation_version") == 2, "V1_REJECTED_REQUIRE_IMPLEMENTATION_VERSION_2");
    require(receipt.get<std::string>("receipt_kind") == "HELIX_B1_EXACT4900_HOST_GATE_V1", "wrong Host receipt kind");
    require(receipt.get<std::string>("status") == "PASS_HOST_ONLY_B1_READY", "Host gate not ready");
    require(receipt.get<std::string>("trust_anchor.status") == "CANONICAL_HARD_PINS_VERIFIED" &&
        receipt.get<bool>("trust_anchor.canonical_hashes_hard_pinned_in_binary"), "canonical trust anchor absent");
    require(!receipt.get<bool>("live_authorization") && !receipt.get<bool>("hardware_access"), "Host readiness is not authority");
    require(receipt.get<std::string>("bindings.host_gate_runner_sha256") ==
        "8c38be47b711cf29ba38080e4b261fd2757c43904ac2f2f7e5a8c87125bebe4d", "V2 binary pin mismatch");
}
} // namespace campaign_a
