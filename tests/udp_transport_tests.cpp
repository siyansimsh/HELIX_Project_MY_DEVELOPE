#include "../include/udp_transport.h"
#include "../include/streamer.h"

#include <arpa/inet.h>
#include <chrono>
#include <cstring>
#include <functional>
#include <iostream>
#include <stdexcept>
#include <string>
#include <sys/socket.h>
#include <thread>
#include <unistd.h>
#include <vector>

namespace {

using helix::udp_receive_status;

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

class localhost_sender {
public:
    localhost_sender() {
        socket_ = socket(AF_INET, SOCK_DGRAM, 0);
        if (socket_ < 0) {
            throw std::runtime_error("sender socket creation failed");
        }
        sockaddr_in local{};
        local.sin_family = AF_INET;
        local.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        local.sin_port = 0;
        if (bind(socket_, reinterpret_cast<sockaddr*>(&local), sizeof(local)) < 0) {
            const std::string error = std::strerror(errno);
            close(socket_);
            throw std::runtime_error("sender bind failed: " + error);
        }
        socklen_t length = sizeof(local);
        if (getsockname(socket_, reinterpret_cast<sockaddr*>(&local), &length) < 0) {
            const std::string error = std::strerror(errno);
            close(socket_);
            throw std::runtime_error("sender getsockname failed: " + error);
        }
        port_ = ntohs(local.sin_port);
    }

    ~localhost_sender() {
        close(socket_);
    }

    localhost_sender(const localhost_sender&) = delete;
    localhost_sender& operator=(const localhost_sender&) = delete;

    uint16_t port() const {
        return port_;
    }

    void send_fragments(uint16_t destination_port,
                        const std::vector<size_t>& lengths) const {
        sockaddr_in destination{};
        destination.sin_family = AF_INET;
        destination.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        destination.sin_port = htons(destination_port);
        for (size_t index = 0; index < lengths.size(); ++index) {
            std::vector<uint8_t> payload(lengths[index],
                                         static_cast<uint8_t>(index + 1));
            const ssize_t sent = sendto(
                socket_,
                payload.data(),
                payload.size(),
                0,
                reinterpret_cast<sockaddr*>(&destination),
                sizeof(destination));
            if (sent != static_cast<ssize_t>(payload.size())) {
                throw std::runtime_error("localhost sendto failed");
            }
        }
    }

private:
    int socket_ = -1;
    uint16_t port_ = 0;
};

void exact_rx7_2x_boundary_test() {
    constexpr size_t slot_bytes = 97440;
    constexpr size_t mss = 8192;
    localhost_sender sender;
    helix::udp_socket receiver(
        "127.0.0.1", 0, sender.port(), 100000);
    std::vector<size_t> lengths(11, mss);
    lengths.push_back(7328);
    std::vector<uint8_t> output(slot_bytes, 0);

    std::thread producer([&]() {
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        sender.send_fragments(receiver.local_port(), lengths);
    });
    const auto report =
        receiver.recv_exact_datagrams(output.data(), output.size(), mss);
    producer.join();

    require(report.status == udp_receive_status::complete,
            "97,440-byte receive did not complete");
    require(report.datagrams.size() == 12,
            "RX7.2x slot was not recorded as 12 datagrams");
    require(report.expected_datagram_lengths == lengths,
            "expected fragment shape is incorrect");
    require(report.received_bytes == slot_bytes,
            "received byte total is incorrect");
    require(report.socket_receive_buffer_bytes > 0,
            "SO_RCVBUF was not recorded");
#ifdef SO_RXQ_OVFL
    require(report.socket_overflow_reporting_enabled,
            "SO_RXQ_OVFL reporting was not enabled");
#endif
    size_t offset = 0;
    for (size_t index = 0; index < lengths.size(); ++index) {
        const auto& fragment = report.datagrams[index];
        require(fragment.index == index, "fragment index mismatch");
        require(fragment.expected_bytes == lengths[index],
                "fragment expected length mismatch");
        require(fragment.wire_bytes == static_cast<ssize_t>(lengths[index]),
                "fragment wire length mismatch");
        require(fragment.copied_bytes == lengths[index],
                "fragment copied length mismatch");
        require(fragment.cumulative_offset == offset,
                "fragment offset mismatch");
        require(fragment.monotonic_timestamp_ns > 0,
                "fragment timestamp was not captured");
        require(output[offset] == static_cast<uint8_t>(index + 1),
                "fragment payload landed at the wrong offset");
        offset += lengths[index];
    }
}

void invalid_boundary_fails_closed_test() {
    localhost_sender sender;
    helix::udp_socket receiver(
        "127.0.0.1", 0, sender.port(), 100000);
    std::vector<uint8_t> output(16384, 0);

    std::thread producer([&]() {
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        sender.send_fragments(receiver.local_port(), {8192, 4096});
    });
    const auto report =
        receiver.recv_exact_datagrams(output.data(), output.size(), 8192);
    producer.join();

    require(report.status == udp_receive_status::unexpected_datagram_size,
            "short middle fragment was not rejected");
    require(report.desynchronized,
            "invalid fragment shape did not desynchronize the stream");
    require(report.datagrams.size() == 2,
            "invalid fragment was not recorded");
    require(report.received_bytes == 8192,
            "invalid fragment must not be copied into the logical payload");
}

void truncation_fails_closed_test() {
    localhost_sender sender;
    helix::udp_socket receiver(
        "127.0.0.1", 0, sender.port(), 100000);
    std::vector<uint8_t> output(8192, 0);

    std::thread producer([&]() {
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        sender.send_fragments(receiver.local_port(), {8193});
    });
    const auto report =
        receiver.recv_exact_datagrams(output.data(), output.size(), 8192);
    producer.join();

    require(report.status == udp_receive_status::truncated,
            "MSG_TRUNC condition was not rejected");
    require(report.datagrams.size() == 1 &&
            report.datagrams[0].wire_bytes == 8193 &&
            report.datagrams[0].truncated,
            "truncated wire length was not recorded");
    require(report.received_bytes == 0,
            "truncated datagram must not be copied");
}

void oversized_final_fragment_fails_closed_test() {
    constexpr size_t slot_bytes = 97440;
    localhost_sender sender;
    helix::udp_socket receiver(
        "127.0.0.1", 0, sender.port(), 100000);
    std::vector<uint8_t> output(slot_bytes, 0);
    std::vector<size_t> lengths(11, 8192);
    lengths.push_back(7329);

    std::thread producer([&]() {
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        sender.send_fragments(receiver.local_port(), lengths);
    });
    const auto report =
        receiver.recv_exact_datagrams(output.data(), output.size(), 8192);
    producer.join();

    require(report.status == udp_receive_status::unexpected_datagram_size,
            "oversized final fragment was not rejected");
    require(report.datagrams.size() == 12 &&
            report.datagrams.back().wire_bytes == 7329,
            "oversized final fragment was not recorded");
    require(report.received_bytes == 11 * 8192,
            "oversized final fragment must not be copied");
}

void unexpected_source_fails_closed_test() {
    localhost_sender expected_sender;
    localhost_sender unexpected_sender;
    helix::udp_socket receiver(
        "127.0.0.1", 0, expected_sender.port(), 100000);
    std::vector<uint8_t> output(128, 0);

    std::thread producer([&]() {
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        unexpected_sender.send_fragments(receiver.local_port(), {128});
    });
    const auto report =
        receiver.recv_exact_datagrams(output.data(), output.size(), 128);
    producer.join();

    require(report.status == udp_receive_status::unexpected_source,
            "unexpected source endpoint was not rejected");
    require(report.datagrams.size() == 1 &&
            report.datagrams[0].source_port == unexpected_sender.port(),
            "unexpected source endpoint was not recorded");
    require(report.received_bytes == 0,
            "unexpected source datagram must not be copied");
}

void no_data_timeout_is_retryable_test() {
    localhost_sender sender;
    helix::udp_socket receiver(
        "127.0.0.1", 0, sender.port(), 25000);
    std::vector<uint8_t> output(128, 0);

    const auto timeout =
        receiver.recv_exact_datagrams(output.data(), output.size(), 128);
    require(timeout.status == udp_receive_status::timeout_no_data,
            "empty socket did not report timeout_no_data");
    require(!timeout.desynchronized &&
            !receiver.receive_desynchronized(),
            "zero-fragment timeout must remain retryable");

    std::thread producer([&]() {
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        sender.send_fragments(receiver.local_port(), {128});
    });
    const auto retry =
        receiver.recv_exact_datagrams(output.data(), output.size(), 128);
    producer.join();
    require(retry.status == udp_receive_status::complete,
            "receive did not recover after a zero-fragment timeout");
}

void partial_timeout_blocks_stale_fragment_test() {
    localhost_sender sender;
    helix::udp_socket receiver(
        "127.0.0.1", 0, sender.port(), 25000);
    std::vector<uint8_t> output(16384, 0);

    std::thread partial_producer([&]() {
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        sender.send_fragments(receiver.local_port(), {8192});
    });
    const auto partial =
        receiver.recv_exact_datagrams(output.data(), output.size(), 8192);
    partial_producer.join();
    require(partial.status == udp_receive_status::timeout_partial,
            "partial payload did not report timeout_partial");
    require(partial.desynchronized &&
            receiver.receive_desynchronized(),
            "partial timeout did not desynchronize the stream");

    sender.send_fragments(receiver.local_port(), {8192, 8192});
    const auto stale =
        receiver.recv_exact_datagrams(output.data(), output.size(), 8192);
    require(stale.status == udp_receive_status::desynchronized,
            "stale/new fragments were allowed after a partial timeout");
    require(stale.datagrams.empty() && stale.received_bytes == 0,
            "desynchronized receive consumed stale fragments");
}

void nonblocking_stale_drain_reports_and_empties_test() {
    localhost_sender sender;
    helix::udp_socket receiver(
        "127.0.0.1", 0, sender.port(), 25000);

    sender.send_fragments(receiver.local_port(), {17, 31, 4097});
    const auto first = receiver.drain_pending_datagrams();
    require(first.datagrams == 3,
            "stale drain did not report every queued datagram");
    require(first.bytes == 17 + 31 + 4097,
            "stale drain did not preserve the queued wire-byte total");

    const auto second = receiver.drain_pending_datagrams();
    require(second.datagrams == 0 && second.bytes == 0,
            "stale drain did not leave the socket empty");
}

void zero_length_stale_datagram_is_counted_test() {
    localhost_sender sender;
    helix::udp_socket receiver(
        "127.0.0.1", 0, sender.port(), 25000);

    sender.send_fragments(receiver.local_port(), {0, 7});
    const auto report = receiver.drain_pending_datagrams();
    require(report.datagrams == 2,
            "zero-length stale datagram was mistaken for an empty queue");
    require(report.bytes == 7,
            "zero-length stale datagram changed the wire-byte total");
}

void streamer_stale_drain_excludes_control_socket_test() {
    localhost_sender sender;
    helix::udp_transport transport("127.0.0.1", 0, 0, 0);
    helix::streamer stream(&transport, nullptr);

    sender.send_fragments(transport.data_socket.local_port(), {29, 37});
    sender.send_fragments(transport.metadata_socket.local_port(), {41});
    sender.send_fragments(transport.control_socket.local_port(), {43});

    const auto report = stream.drain_stale_receive_datagrams();
    require(report.data.datagrams == 2 && report.data.bytes == 66,
            "streamer did not drain/report the complete stale data queue");
    require(report.metadata.datagrams == 1 && report.metadata.bytes == 41,
            "streamer did not drain/report the complete stale metadata queue");

    require(transport.data_socket.drain_pending_datagrams().datagrams == 0,
            "streamer left a stale data datagram queued");
    require(transport.metadata_socket.drain_pending_datagrams().datagrams == 0,
            "streamer left a stale metadata datagram queued");
    const auto control = transport.control_socket.drain_pending_datagrams();
    require(control.datagrams == 1 && control.bytes == 43,
            "streamer stale drain consumed the control response queue");
}

} // namespace

int main() {
    const std::vector<std::pair<std::string, std::function<void()>>> tests = {
        {"exact_rx7_2x_boundary", exact_rx7_2x_boundary_test},
        {"invalid_boundary_fails_closed", invalid_boundary_fails_closed_test},
        {"truncation_fails_closed", truncation_fails_closed_test},
        {"oversized_final_fragment_fails_closed",
         oversized_final_fragment_fails_closed_test},
        {"unexpected_source_fails_closed",
         unexpected_source_fails_closed_test},
        {"no_data_timeout_is_retryable", no_data_timeout_is_retryable_test},
        {"partial_timeout_blocks_stale_fragment",
         partial_timeout_blocks_stale_fragment_test},
        {"nonblocking_stale_drain_reports_and_empties",
         nonblocking_stale_drain_reports_and_empties_test},
        {"zero_length_stale_datagram_is_counted",
         zero_length_stale_datagram_is_counted_test},
        {"streamer_stale_drain_excludes_control_socket",
         streamer_stale_drain_excludes_control_socket_test},
    };

    int failures = 0;
    for (const auto& test : tests) {
        try {
            test.second();
            std::cout << "[PASS] " << test.first << '\n';
        } catch (const std::exception& error) {
            ++failures;
            std::cerr << "[FAIL] " << test.first << ": "
                      << error.what() << '\n';
        }
    }
    if (failures != 0) {
        std::cerr << failures << " UDP transport test(s) failed\n";
        return 1;
    }
    std::cout << "All UDP transport tests passed\n";
    return 0;
}
