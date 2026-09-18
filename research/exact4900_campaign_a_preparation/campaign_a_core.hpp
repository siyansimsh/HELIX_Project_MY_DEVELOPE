#pragma once
// Single Campaign A state machine shared by the mock and hardware adapters.
// No hardware, RF, approval creation, or retry implementation in this header.
#include <boost/property_tree/json_parser.hpp>
#include <boost/property_tree/ptree.hpp>
#include <cerrno>
#include <csignal>
#include <cstring>
#include <fcntl.h>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unistd.h>
#include <vector>

namespace campaign_a {
namespace fs = std::filesystem;
using Json = boost::property_tree::ptree;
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
        require(attempts_ < 6 && index == attempts_ - 1, "TX budget/order violation");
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
        ledger.reserve_tx(-1, false);
        io.transmit(-1);
        require(!interrupted, "interrupted after priming");
        io.enable_rx();
        for (int index = 0; index < 5; ++index) {
            ledger.reserve_tx(index, true);
            io.transmit(index);
            const Capture capture = io.receive_and_preserve(index);
            ledger.event("MEASURED_RECEIPT", std::to_string(index) + ":" + capture.status);
            require(complete(capture), "measured acquisition incomplete/transport evidence failed at " + std::to_string(index));
            require(!interrupted, "interrupted after receive");
            io.between_packets();
        }
        io.disable_rx();
        ledger.finish(true, "5 complete grids; CRC/BER/quality still require offline analysis");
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
inline void validate_approval(const Json& a, const std::string& spec_hash,
                              const std::string& runner_hash, const Json& host) {
    require(a.get<int>("schema_version") == 1 &&
        a.get<std::string>("receipt_kind") == "HELIX_B1_LIVE_APPROVAL_V1", "wrong approval kind");
    require(a.get<std::string>("authorization_model") == "HELIX_BOUNDED_CAMPAIGN_V1", "campaign-level authority required");
    require(a.get<std::string>("campaign_id") == "A_EXACT4900_CONDUCTED_SMOKE_V1" &&
        a.get<int>("campaign_version") == 1, "campaign ID/version mismatch");
    require(a.get<std::string>("status") == "B1_LIVE_APPROVED" && a.get<bool>("live_authorization"), "LIVE_NOT_AUTHORIZED");
    require(a.get<std::string>("approval_scope") == "PREFLIGHT_1_PRIMING_5_MEASURED_CAPTURE_OFFLINE_ANALYSIS_REPORT", "scope mismatch");
    require(a.get<std::string>("protocol_id") == "helix-exact4900-b1-1plus5-v1", "protocol mismatch");
    require(a.get<std::string>("spec_sha256") == spec_hash, "approved spec hash mismatch");
    require(a.get<std::string>("bindings.runner_sha256") == runner_hash, "approved runner hash mismatch");
    for (const std::string field : {"profile_id", "profile_sha256", "policy_id", "policy_sha256", "boot_sha256"})
        require(a.get<std::string>("bindings." + field) == host.get<std::string>("bindings." + field), "approval binding mismatch: " + field);
    require(a.get<std::string>("bindings.host_gate_receipt_sha256") ==
        "96e23081909af8fee5a6ffb759ee2e4a7d9b2cd0bba5000e79d4fbbb83fe2685", "approved Host receipt mismatch");
    require(a.get<int>("sequence.warmup_packets") == 1 && a.get<int>("sequence.measured_packets") == 5 &&
        a.get<int>("sequence.max_live_process_attempts") == 1 && a.get<int>("sequence.max_tx_attempts") == 6, "campaign budget mismatch");
    require(a.get<int>("attenuation.attenuation_db") == 20 &&
        a.get<std::string>("attenuation.attenuator_id") == "lab609_fixed_20dB_dc8GHz_50ohm_reused_owner_attested", "fixed attenuation mismatch");
    require(a.get<std::string>("owner_approval_source").size() > 10 &&
        a.get<std::string>("owner_approval_statement").size() > 10 &&
        a.get<std::string>("authorization_id").size() > 5, "owner campaign approval must be separately recorded");
    // This parser cannot authenticate a human conversation. A receipt must
    // only be issued after actual owner approval; self-consistent JSON alone
    // is never an instruction to run it. No issuer is provided here.
}
} // namespace campaign_a
