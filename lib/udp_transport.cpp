#include "../include/udp_transport.h"
#include <iostream>
#include <string>
#include <arpa/inet.h> // For sockaddr_in
#include <sys/socket.h>
#include <algorithm>
#include <array>
#include <cerrno>
#include <climits>
#include <cstring>
#include <stdexcept>
#include <time.h>
#include <unistd.h>
#include <vector>

using namespace helix;

const char* helix::udp_receive_status_name(udp_receive_status status) {
    switch (status) {
        case udp_receive_status::not_started: return "not_started";
        case udp_receive_status::complete: return "complete";
        case udp_receive_status::timeout_no_data: return "timeout_no_data";
        case udp_receive_status::timeout_partial: return "timeout_partial";
        case udp_receive_status::socket_error: return "socket_error";
        case udp_receive_status::unexpected_source: return "unexpected_source";
        case udp_receive_status::unexpected_datagram_size: return "unexpected_datagram_size";
        case udp_receive_status::truncated: return "truncated";
        case udp_receive_status::queue_overflow: return "queue_overflow";
        case udp_receive_status::desynchronized: return "desynchronized";
    }
    return "unknown";
}

udp_socket::udp_socket(
    const char* _ip,
    int client_port,
    int server_port,
    int receive_timeout_us):
    ip(_ip),
    clientAddr(),
    serverAddr(),
    socket_(-1),
    receive_mss_(MAX_PAYLOAD_SIZE),
    receive_desynchronized_(false),
    overflow_reporting_enabled_(false),
    last_rxq_overflow_(0),
    last_receive_report_()
{
    if (client_port < 0 || client_port > USHRT_MAX ||
        server_port > USHRT_MAX || receive_timeout_us <= 0) {
        throw std::invalid_argument("Invalid UDP port or receive timeout");
    }
    if (server_port < 0) {
        server_port = client_port;
    }

    socket_ = socket(AF_INET, SOCK_DGRAM, 0);
    if (socket_ == -1) {
        throw std::runtime_error(
            "UDP socket creation failed: " + std::string(std::strerror(errno)));
    }

    clientAddr.sin_family = AF_INET;
    clientAddr.sin_addr.s_addr = INADDR_ANY;
    clientAddr.sin_port = htons(client_port);

    serverAddr.sin_family = AF_INET;
    if (inet_pton(AF_INET, ip.c_str(), &serverAddr.sin_addr) != 1) {
        close(socket_);
        socket_ = -1;
        throw std::invalid_argument("Invalid IPv4 address: " + ip);
    }
    serverAddr.sin_port = htons(server_port);

    //Timeout for the socket
    struct timeval tv;
    tv.tv_sec = receive_timeout_us / 1000000;
    tv.tv_usec = receive_timeout_us % 1000000;
    if (setsockopt(socket_, SOL_SOCKET, SO_RCVTIMEO,&tv,sizeof(tv)) < 0) {
        DEBUG_PRINT("UDP_DEBUG: " );
    }
#ifdef SO_RXQ_OVFL
    int enable_rxq_overflow = 1;
    if (setsockopt(socket_, SOL_SOCKET, SO_RXQ_OVFL,
                   &enable_rxq_overflow, sizeof(enable_rxq_overflow)) == 0) {
        overflow_reporting_enabled_ = true;
    } else {
        DEBUG_PRINT("UDP_DEBUG: unable to enable SO_RXQ_OVFL");
    }
#endif
    int val = IP_PMTUDISC_DO;
    if (setsockopt(socket_, IPPROTO_IP, IP_MTU_DISCOVER, &val, sizeof(val)) < 0) {
        DEBUG_PRINT("UDP_DEBUG: " );
    }

    if (bind(socket_, (sockaddr*)&clientAddr, sizeof(clientAddr)) == -1) {
        const std::string error = std::strerror(errno);
        close(socket_);
        socket_ = -1;
        throw std::runtime_error(
            "UDP bind failed on port " + std::to_string(client_port) + ": " + error);
    }
}

udp_socket::~udp_socket() {
    if (socket_ >= 0) {
        close(socket_);
    }
}

bool udp_socket::send(void* data, ssize_t num_bytes) {
    auto* ptr=(uint8_t*)data;
    size_t bytes_sent = 0;
    while (bytes_sent < num_bytes) {
        size_t chunk_size = (num_bytes - bytes_sent > MAX_PAYLOAD_SIZE) ? MAX_PAYLOAD_SIZE : (num_bytes - bytes_sent);
        ssize_t sent = sendto(socket_, ptr + bytes_sent, chunk_size, 0, (sockaddr*)(&serverAddr), sizeof(serverAddr));
        if (sent == -1) {
            DEBUG_PRINT("UDP_DEBUG: sendto failed");
            return false;
        }
        bytes_sent += sent;
    }
    return bytes_sent == static_cast<size_t>(num_bytes);
}


ssize_t udp_socket::recv(void* data, ssize_t num_bytes) {
    if (num_bytes < 0) {
        errno = EINVAL;
        return -1;
    }
    udp_receive_report report = recv_exact_datagrams(
        data, static_cast<size_t>(num_bytes), receive_mss_);
    return report.status == udp_receive_status::complete
        ? static_cast<ssize_t>(report.received_bytes)
        : -1;
}

void udp_socket::set_receive_mss(size_t mss) {
    if (mss == 0) {
        throw std::invalid_argument("UDP receive MSS must be non-zero");
    }
    receive_mss_ = mss;
}

size_t udp_socket::receive_mss() const {
    return receive_mss_;
}

bool udp_socket::receive_desynchronized() const {
    return receive_desynchronized_;
}

const udp_receive_report& udp_socket::last_receive_report() const {
    return last_receive_report_;
}

uint16_t udp_socket::local_port() const {
    sockaddr_in local{};
    socklen_t local_len = sizeof(local);
    if (getsockname(socket_, reinterpret_cast<sockaddr*>(&local), &local_len) < 0) {
        throw std::runtime_error(
            "UDP getsockname failed: " + std::string(std::strerror(errno)));
    }
    return ntohs(local.sin_port);
}

udp_drain_report udp_socket::drain_pending_datagrams() {
    udp_drain_report report;
    std::array<uint8_t, 1> byte{};
    for (;;) {
        iovec iov{};
        iov.iov_base = byte.data();
        iov.iov_len = byte.size();
        msghdr message{};
        message.msg_iov = &iov;
        message.msg_iovlen = 1;
        alignas(cmsghdr) char control[CMSG_SPACE(sizeof(uint32_t))]{};
        message.msg_control = control;
        message.msg_controllen = sizeof(control);

        errno = 0;
        const ssize_t wire_bytes =
            recvmsg(socket_, &message, MSG_DONTWAIT | MSG_TRUNC);
        const int receive_errno = errno;
        if (wire_bytes < 0) {
            if (receive_errno == EAGAIN || receive_errno == EWOULDBLOCK) {
                break;
            }
            throw std::runtime_error(
                "UDP nonblocking stale-queue drain failed: " +
                std::string(std::strerror(receive_errno)));
        }
        ++report.datagrams;
        report.bytes += static_cast<uint64_t>(wire_bytes);
#ifdef SO_RXQ_OVFL
        for (cmsghdr* control_message = CMSG_FIRSTHDR(&message);
             control_message != nullptr;
             control_message = CMSG_NXTHDR(&message, control_message)) {
            if (control_message->cmsg_level == SOL_SOCKET &&
                control_message->cmsg_type == SO_RXQ_OVFL &&
                control_message->cmsg_len >= CMSG_LEN(sizeof(uint32_t))) {
                std::memcpy(
                    &last_rxq_overflow_, CMSG_DATA(control_message),
                    sizeof(last_rxq_overflow_));
            }
        }
#endif
    }
    return report;
}

udp_receive_report udp_socket::recv_exact_datagrams(
    void* data,
    size_t num_bytes,
    size_t mss)
{
    udp_receive_report report;
    report.expected_bytes = num_bytes;
    report.mss = mss;
    report.socket_overflow_reporting_enabled =
        overflow_reporting_enabled_;
    report.overflow_start = last_rxq_overflow_;
    report.overflow_end = last_rxq_overflow_;

    socklen_t option_length = sizeof(report.socket_receive_buffer_bytes);
    if (getsockopt(socket_, SOL_SOCKET, SO_RCVBUF,
                   &report.socket_receive_buffer_bytes, &option_length) < 0) {
        report.socket_receive_buffer_bytes = -1;
    }

    if (receive_desynchronized_) {
        report.status = udp_receive_status::desynchronized;
        report.error = "socket already desynchronized by a previous partial or invalid receive";
        report.desynchronized = true;
        last_receive_report_ = report;
        return report;
    }
    if (data == nullptr || num_bytes == 0 || mss == 0) {
        report.status = udp_receive_status::socket_error;
        report.error = "invalid receive buffer, byte count, or MSS";
        report.error_number = EINVAL;
        report.desynchronized = true;
        receive_desynchronized_ = true;
        last_receive_report_ = report;
        return report;
    }

    for (size_t offset = 0; offset < num_bytes; offset += mss) {
        report.expected_datagram_lengths.push_back(
            std::min(mss, num_bytes - offset));
    }

    auto fail = [&](udp_receive_status status, const std::string& error,
                    int error_number = 0) {
        report.status = status;
        report.error = error;
        report.error_number = error_number;
        report.desynchronized =
            status != udp_receive_status::timeout_no_data;
        if (report.desynchronized) {
            receive_desynchronized_ = true;
        }
        report.overflow_end = last_rxq_overflow_;
        last_receive_report_ = report;
        return report;
    };

    auto* destination = static_cast<uint8_t*>(data);
    std::vector<uint8_t> fragment(mss);

    for (size_t fragment_index = 0;
         fragment_index < report.expected_datagram_lengths.size();
         ++fragment_index) {
        const size_t expected =
            report.expected_datagram_lengths[fragment_index];
        sockaddr_in source_addr{};
        iovec iov{};
        iov.iov_base = fragment.data();
        iov.iov_len = fragment.size();
        alignas(cmsghdr) char control[CMSG_SPACE(sizeof(uint32_t))]{};
        msghdr message{};
        message.msg_name = &source_addr;
        message.msg_namelen = sizeof(source_addr);
        message.msg_iov = &iov;
        message.msg_iovlen = 1;
        message.msg_control = control;
        message.msg_controllen = sizeof(control);

        errno = 0;
        const ssize_t wire_bytes = recvmsg(socket_, &message, MSG_TRUNC);
        const int receive_errno = errno;
        if (wire_bytes < 0) {
            if (receive_errno == EAGAIN || receive_errno == EWOULDBLOCK) {
                if (report.datagrams.empty()) {
                    return fail(
                        udp_receive_status::timeout_no_data,
                        "receive timeout before the first datagram",
                        receive_errno);
                }
                return fail(
                    udp_receive_status::timeout_partial,
                    "receive timeout after a partial logical payload",
                    receive_errno);
            }
            return fail(
                udp_receive_status::socket_error,
                "recvmsg failed: " + std::string(std::strerror(receive_errno)),
                receive_errno);
        }

        udp_datagram_record datagram;
        datagram.index = fragment_index;
        datagram.expected_bytes = expected;
        datagram.wire_bytes = wire_bytes;
        datagram.cumulative_offset = report.received_bytes;
        datagram.truncated =
            (message.msg_flags & MSG_TRUNC) != 0 ||
            static_cast<size_t>(wire_bytes) > fragment.size();

        timespec timestamp{};
        if (clock_gettime(CLOCK_MONOTONIC, &timestamp) == 0) {
            datagram.monotonic_timestamp_ns =
                static_cast<int64_t>(timestamp.tv_sec) * 1000000000LL +
                timestamp.tv_nsec;
        }
        char source_ip[INET_ADDRSTRLEN]{};
        if (inet_ntop(AF_INET, &source_addr.sin_addr,
                      source_ip, sizeof(source_ip)) != nullptr) {
            datagram.source_ip = source_ip;
        }
        datagram.source_port = ntohs(source_addr.sin_port);

#ifdef SO_RXQ_OVFL
        for (cmsghdr* control_message = CMSG_FIRSTHDR(&message);
             control_message != nullptr;
             control_message = CMSG_NXTHDR(&message, control_message)) {
            if (control_message->cmsg_level == SOL_SOCKET &&
                control_message->cmsg_type == SO_RXQ_OVFL &&
                control_message->cmsg_len >= CMSG_LEN(sizeof(uint32_t))) {
                std::memcpy(
                    &datagram.rxq_overflow,
                    CMSG_DATA(control_message),
                    sizeof(datagram.rxq_overflow));
                datagram.overflow_counter_present = true;
                last_rxq_overflow_ = datagram.rxq_overflow;
                report.overflow_end = datagram.rxq_overflow;
            }
        }
#endif
        report.datagrams.push_back(datagram);

        if (source_addr.sin_addr.s_addr != serverAddr.sin_addr.s_addr ||
            source_addr.sin_port != serverAddr.sin_port) {
            return fail(
                udp_receive_status::unexpected_source,
                "datagram received from an unexpected source");
        }
        if (datagram.truncated) {
            return fail(
                udp_receive_status::truncated,
                "datagram exceeded the receive fragment buffer");
        }
        if (datagram.overflow_counter_present &&
            datagram.rxq_overflow != report.overflow_start) {
            return fail(
                udp_receive_status::queue_overflow,
                "kernel reported dropped datagrams through SO_RXQ_OVFL");
        }
        if (static_cast<size_t>(wire_bytes) != expected) {
            return fail(
                udp_receive_status::unexpected_datagram_size,
                "datagram length does not match the expected fragment shape");
        }

        std::memcpy(destination + report.received_bytes,
                    fragment.data(), expected);
        report.datagrams.back().copied_bytes = expected;
        report.received_bytes += expected;
    }

    report.status = udp_receive_status::complete;
    report.desynchronized = false;
    report.overflow_end = last_rxq_overflow_;
    last_receive_report_ = report;
    return report;
}
