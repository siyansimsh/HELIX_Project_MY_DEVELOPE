#pragma once
// Observation only. No poll, sleep, network configuration or hot-path output.
#include <sys/socket.h>
#include <time.h>
#include <cerrno>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <string>
#include <unistd.h>

#ifndef LOW_TIME_SENDTO
#define LOW_TIME_SENDTO ::sendto
#endif
#ifndef LOW_TIME_CLOCK
#define LOW_TIME_CLOCK ::clock_gettime
#endif

namespace low_time {
constexpr std::size_t capacity = 16384;
struct Record {
    std::uint64_t ordinal, send_call_id, related_control_send_id;
    std::int64_t enter_mono_ns, return_mono_ns, requested, returned;
    std::uintptr_t buffer_address, send_buffer_base, transaction_buffer_base;
    std::uint64_t buffer_offset;
    int fd, destination_port, call_errno, phase, last_phase, kind;
    unsigned char prefix[64];
    unsigned prefix_bytes;
};
struct Anchor { std::int64_t mono_before, realtime, mono_after; };
struct SendContext { const unsigned char* base = nullptr; std::int64_t total = 0; int port = 0; std::uint64_t id = 0; };
struct State {
    Record rows[capacity];
    std::size_t used = 0, overflow = 0;
    bool enabled = false, observation_error = false;
    int phase = -2, last_phase = -2; // -2 outside transmit, -1 priming, 0 measured
    const void* transaction_buffer = nullptr;
    std::uint64_t next_send_id = 0, last_control_send_id = 0;
    SendContext send;
    Anchor first{}, last{};
    char priming_sha[65]{}, measured_sha[65]{};
};
inline State state;

inline std::int64_t clock_ns(clockid_t clock) noexcept {
    timespec value{};
    return LOW_TIME_CLOCK(clock, &value) == 0 ? std::int64_t(value.tv_sec)*1000000000 + value.tv_nsec : -1;
}
inline Anchor anchor() noexcept {
    const int saved = errno;
    Anchor a{clock_ns(CLOCK_MONOTONIC), clock_ns(CLOCK_REALTIME), clock_ns(CLOCK_MONOTONIC)};
    errno = saved;
    return a;
}
inline void start(const char* priming_sha = "", const char* measured_sha = "") noexcept {
    const int saved = errno;
    // Pre-touch all storage before acquisition; no allocation/page first-touch in record append.
    std::memset(state.rows, 0, sizeof state.rows);
    state.used = state.overflow = 0;
    state.observation_error = false;
    state.next_send_id = state.last_control_send_id = 0;
    state.phase = state.last_phase = -2;
    state.transaction_buffer = nullptr;
    state.send = {};
    std::strncpy(state.priming_sha, priming_sha, 64);
    std::strncpy(state.measured_sha, measured_sha, 64);
    state.priming_sha[64] = state.measured_sha[64] = 0;
    state.first = anchor();
    state.enabled = true;
    errno = saved;
}
inline void stop() noexcept {
    const int saved = errno;
    state.last = anchor(); state.enabled = false; errno = saved;
}
struct TransactionScope {
    int previous; const void* previous_buffer;
    TransactionScope(int phase, const void* base) noexcept : previous(state.phase), previous_buffer(state.transaction_buffer) {
        state.phase = phase; state.last_phase = phase; state.transaction_buffer = base;
    }
    ~TransactionScope() noexcept { state.phase = previous; state.transaction_buffer = previous_buffer; }
};
struct SendScope {
    SendContext previous;
    SendScope(const void* data, std::int64_t total, int port) noexcept : previous(state.send) {
        state.send = {static_cast<const unsigned char*>(data), total, port, ++state.next_send_id};
    }
    ~SendScope() noexcept { state.send = previous; }
};
struct Ticket { Record* row = nullptr; };
inline Ticket begin(int kind, int fd, const void* buffer, std::int64_t requested, int port) noexcept {
    const int saved = errno;
    if (!state.enabled) return {};
    if (state.used == capacity) { ++state.overflow; return {}; }
    Record& r = state.rows[state.used++];
    r.ordinal = state.used-1; r.kind=kind; r.fd=fd; r.destination_port=port;
    r.phase=state.phase; r.last_phase=state.last_phase; r.buffer_address=reinterpret_cast<std::uintptr_t>(buffer);
    r.transaction_buffer_base=reinterpret_cast<std::uintptr_t>(state.transaction_buffer);
    r.send_call_id=state.send.id; r.send_buffer_base=reinterpret_cast<std::uintptr_t>(state.send.base);
    r.buffer_offset=kind==1 && state.send.base ? static_cast<const unsigned char*>(buffer)-state.send.base : 0;
    r.requested=requested; r.related_control_send_id=state.last_control_send_id;
    if (kind==1 && port==10000) {
        r.prefix_bytes=static_cast<unsigned>(requested < 64 ? requested : 64);
        if (r.prefix_bytes) std::memcpy(r.prefix, buffer, r.prefix_bytes);
        state.last_control_send_id=state.send.id;
    }
    r.enter_mono_ns=clock_ns(CLOCK_MONOTONIC);
    errno=saved; return {&r};
}
inline void end(Ticket t, std::int64_t returned, int call_errno, const void* receive_buffer=nullptr) noexcept {
    const int saved=errno;
    if (t.row) {
        t.row->return_mono_ns=clock_ns(CLOCK_MONOTONIC);
        t.row->returned=returned; t.row->call_errno=call_errno;
        if(t.row->kind==2 && receive_buffer && returned>0 && t.row->destination_port==10000) {
            t.row->prefix_bytes=static_cast<unsigned>(returned<64 ? returned:64);
            std::memcpy(t.row->prefix,receive_buffer,t.row->prefix_bytes);
        }
    }
    errno=saved;
}
inline ssize_t observed_sendto(int fd,const void* data,size_t bytes,int flags,const sockaddr* peer,socklen_t peerlen) {
    auto ticket=begin(1,fd,data,static_cast<std::int64_t>(bytes),state.send.port);
    const ssize_t result=LOW_TIME_SENDTO(fd,data,bytes,flags,peer,peerlen);
    const int call_errno=errno;
    end(ticket,result,call_errno); errno=call_errno; return result;
}
// Called only after original acquisition/control cleanup. Never from send/recv hooks.
inline bool write_csv(const std::string& path) noexcept {
    const int saved=errno;
    auto failed = [saved]() noexcept {
        state.observation_error=true;
        constexpr char message[]="LOW_TIME_OBSERVATION_ERROR dump_failed; original acquisition result retained\n";
        (void)::write(STDERR_FILENO,message,sizeof(message)-1);
        errno=saved; return false;
    };
    try {
        std::ofstream f(path); if(!f) return failed();
        f << "ordinal,kind,fd,destination_port,phase,last_phase,send_call_id,related_control_send_id,buffer_address,send_buffer_base,transaction_buffer_base,buffer_offset,requested,returned,errno,errno_relevant,enter_mono_ns,return_mono_ns,prefix_hex\n";
        for(std::size_t i=0;i<state.used;++i) {
            const auto& r=state.rows[i];
            f<<r.ordinal<<','<<r.kind<<','<<r.fd<<','<<r.destination_port<<','<<r.phase<<','<<r.last_phase<<','<<r.send_call_id<<','<<r.related_control_send_id<<','<<r.buffer_address<<','<<r.send_buffer_base<<','<<r.transaction_buffer_base<<','<<r.buffer_offset<<','<<r.requested<<','<<r.returned<<','<<r.call_errno<<','<<(r.returned<0)<<','<<r.enter_mono_ns<<','<<r.return_mono_ns<<',';
            for(unsigned j=0;j<r.prefix_bytes;++j) f<<std::hex<<std::setw(2)<<std::setfill('0')<<unsigned(r.prefix[j]);
            f<<std::dec<<'\n';
        }
        f.close();
        std::ofstream m(path+".meta.json");
        m<<"{\"records\":"<<state.used<<",\"capacity\":"<<capacity<<",\"overflow\":"<<state.overflow<<",\"single_thread_only\":true,\"priming_sha256\":\""<<state.priming_sha<<"\",\"measured_sha256\":\""<<state.measured_sha<<"\",\"anchors\":[["<<state.first.mono_before<<','<<state.first.realtime<<','<<state.first.mono_after<<"],["<<state.last.mono_before<<','<<state.last.realtime<<','<<state.last.mono_after<<"]],\"clock_relation\":\"realtime sampled between bracketed monotonic reads; no exact hot-event realtime or PL time inferred\"}\n";
        m.close(); if(!f||!m)return failed(); errno=saved; return true;
    } catch(...) {return failed();}
}
} // namespace low_time
