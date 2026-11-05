// Host-only qualification of per-datagram Linux TX timestamps. Never contacts HELIX.
#include <arpa/inet.h>
#include <linux/errqueue.h>
#include <linux/net_tstamp.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>

#include <cerrno>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <map>
#include <vector>

struct Events {
    int sched = 0;
    int software = 0;
    int other = 0;
    long long sched_ns = -1;
    long long software_ns = -1;
};

static long long ns(const timespec& t) { return 1000000000LL * t.tv_sec + t.tv_nsec; }

int main() {
    constexpr int n = 24; // HELIX: 12 priming + 12 measured datagrams on one socket.
    int receiver = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    int sender = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (receiver < 0 || sender < 0) { perror("socket"); return 2; }
    int rcvbuf = 1 << 20;
    setsockopt(receiver, SOL_SOCKET, SO_RCVBUF, &rcvbuf, sizeof rcvbuf);
    setsockopt(sender, SOL_SOCKET, SO_RCVBUF, &rcvbuf, sizeof rcvbuf);
    sockaddr_in dst{};
    dst.sin_family = AF_INET;
    dst.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    dst.sin_port = 0;
    if (bind(receiver, reinterpret_cast<sockaddr*>(&dst), sizeof dst) != 0) { perror("bind"); return 2; }
    socklen_t dstlen = sizeof dst;
    if (getsockname(receiver, reinterpret_cast<sockaddr*>(&dst), &dstlen) != 0) { perror("getsockname"); return 2; }
    int flags = SOF_TIMESTAMPING_TX_SCHED | SOF_TIMESTAMPING_TX_SOFTWARE |
                SOF_TIMESTAMPING_SOFTWARE | SOF_TIMESTAMPING_OPT_ID |
                SOF_TIMESTAMPING_OPT_TSONLY;
    if (setsockopt(sender, SOL_SOCKET, SO_TIMESTAMPING, &flags, sizeof flags) != 0) {
        perror("SO_TIMESTAMPING"); return 2;
    }
    std::vector<unsigned char> payload(8192, 0x5a);
    int sent = 0;
    for (int i = 0; i < n; ++i) {
        payload[0] = static_cast<unsigned char>(i);
        const size_t bytes = (i % 12 == 11) ? 7328 : payload.size();
        ssize_t ret = sendto(sender, payload.data(), bytes, 0,
                             reinterpret_cast<sockaddr*>(&dst), sizeof dst);
        if (ret != static_cast<ssize_t>(bytes)) { perror("sendto"); return 2; }
        ++sent;
    }
    std::map<unsigned, Events> rows;
    int malformed = 0, errors = 0, messages = 0;
    // Error-queue reads are outside the TX hot path. Exactly two events are expected per datagram.
    for (int attempt = 0; attempt < 100 && messages < 2*n; ++attempt) {
        char data[1], control[512]{};
        iovec iov{data, sizeof data};
        msghdr msg{};
        msg.msg_iov = &iov; msg.msg_iovlen = 1;
        msg.msg_control = control; msg.msg_controllen = sizeof control;
        ssize_t ret = recvmsg(sender, &msg, MSG_ERRQUEUE | MSG_DONTWAIT);
        if (ret < 0) {
            if (errno == EAGAIN || errno == EWOULDBLOCK) { usleep(1000); continue; }
            ++errors; break;
        }
        ++messages;
        if (msg.msg_flags & MSG_CTRUNC) { ++malformed; continue; }
        unsigned id = 0; int kind = -1; long long stamp = -1;
        bool have_err = false, have_time = false;
        for (cmsghdr* c = CMSG_FIRSTHDR(&msg); c; c = CMSG_NXTHDR(&msg, c)) {
            if (c->cmsg_level == SOL_SOCKET && c->cmsg_type == SCM_TIMESTAMPING &&
                c->cmsg_len >= CMSG_LEN(sizeof(scm_timestamping))) {
                auto* ts = reinterpret_cast<const scm_timestamping*>(CMSG_DATA(c));
                stamp = ns(ts->ts[0]); have_time = stamp > 0;
            }
            if (c->cmsg_level == SOL_IP && c->cmsg_type == IP_RECVERR &&
                c->cmsg_len >= CMSG_LEN(sizeof(sock_extended_err))) {
                auto* e = reinterpret_cast<const sock_extended_err*>(CMSG_DATA(c));
                if (e->ee_origin == SO_EE_ORIGIN_TIMESTAMPING) {
                    id = e->ee_data; kind = e->ee_info; have_err = true;
                }
            }
        }
        if (!have_err || !have_time || id >= static_cast<unsigned>(n)) { ++malformed; continue; }
        auto& row = rows[id];
        if (kind == SCM_TSTAMP_SCHED) { ++row.sched; row.sched_ns = stamp; }
        else if (kind == SCM_TSTAMP_SND) { ++row.software; row.software_ns = stamp; }
        else ++row.other;
    }
    int received = 0;
    for (int i = 0; i < n; ++i) {
        unsigned char buf[8192];
        ssize_t ret = recv(receiver, buf, sizeof buf, MSG_DONTWAIT);
        const size_t expected = (i % 12 == 11) ? 7328 : sizeof buf;
        if (ret == static_cast<ssize_t>(expected) && buf[0] == i) ++received;
    }
    bool pass = sent == n && received == n && errors == 0 && malformed == 0 && rows.size() == n;
    std::cout << "{\"sent\":" << sent << ",\"received\":" << received
              << ",\"error_queue_messages\":" << messages << ",\"malformed\":"
              << malformed << ",\"errors\":" << errors << ",\"rows\":[";
    for (int i = 0; i < n; ++i) {
        const auto& r = rows[i];
        if (i) std::cout << ',';
        std::cout << "{\"id\":" << i << ",\"sched_count\":" << r.sched
                  << ",\"software_count\":" << r.software
                  << ",\"other_count\":" << r.other
                  << ",\"sched_ns\":" << r.sched_ns
                  << ",\"software_ns\":" << r.software_ns << '}';
        pass &= r.sched == 1 && r.software == 1 && r.other == 0 &&
                r.sched_ns > 0 && r.software_ns >= r.sched_ns;
    }
    std::cout << "],\"pass\":" << (pass ? "true" : "false") << "}\n";
    close(sender); close(receiver);
    return pass ? 0 : 1;
}
