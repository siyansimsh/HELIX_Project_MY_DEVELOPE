#include "e1_status.hpp"
#include "../host/p3_contract.hpp"
#include "barrier_repro_core.hpp"
#include "udp_transport.h"
#include <arpa/inet.h>
#include <cassert>
#include <iostream>
#include <map>

// Link the actual isolated udp_transport_observed.cpp. Only OS networking calls
// are replaced; udp_socket::send and campaign_a::acquire are production bodies.
static int next_fd=100000;
static std::map<int,unsigned> virtual_ports;
static std::vector<std::vector<std::uint8_t>> sent;
extern "C" int __wrap_socket(int domain,int type,int protocol) {
    assert(domain==AF_INET && type==SOCK_DGRAM && protocol==0);
    const int fd=next_fd++;virtual_ports[fd]=0;return fd;
}
extern "C" int __wrap_bind(int fd,const sockaddr* p,socklen_t n) {
    assert(virtual_ports.count(fd) && n==sizeof(sockaddr_in));
    virtual_ports[fd]=ntohs(reinterpret_cast<const sockaddr_in*>(p)->sin_port);return 0;
}
extern "C" int __wrap_setsockopt(int fd,int,int,const void*,socklen_t) {
    assert(virtual_ports.count(fd));return 0;
}
extern "C" int __real_close(int);
extern "C" int __wrap_close(int fd) {
    if(virtual_ports.erase(fd))return 0;
    return __real_close(fd);
}
extern "C" ssize_t __wrap_sendto(int fd,const void* p,size_t n,int flags,const sockaddr* a,socklen_t len) {
    assert(virtual_ports.count(fd) && virtual_ports.at(fd)==10001 && flags==0 && len==sizeof(sockaddr_in));
    assert(ntohs(reinterpret_cast<const sockaddr_in*>(a)->sin_port)==10001);
    const auto* bytes=static_cast<const std::uint8_t*>(p);sent.emplace_back(bytes,bytes+n);return n;
}
extern "C" ssize_t __wrap_recvmsg(int,msghdr*,int) {assert(false && "unexpected networking receive");return -1;}
static std::vector<std::uint8_t> binary(const std::filesystem::path& p) {
    std::ifstream f(p,std::ios::binary);assert(f.good());
    std::vector<std::uint8_t> x(std::istreambuf_iterator<char>(f),{});assert(x.size()==97440);return x;
}
static void reply(std::uint32_t word) {
    const std::uint8_t b[]{static_cast<std::uint8_t>(word),static_cast<std::uint8_t>(word>>8U),
        static_cast<std::uint8_t>(word>>16U),static_cast<std::uint8_t>(word>>24U)};
    e1_status::capture_control_reply(10000,b,4,4,0,true,false,"192.0.2.1",10000);
}
struct Adapter {
    helix::udp_transport transport{"192.0.2.1",10001,10000,10002};
    std::vector<std::uint8_t> priming,measured;
    std::vector<std::string> calls;
    std::unique_ptr<e1_status::Collector> status;
    std::unique_ptr<p3::Guard> guard;
    uint32_t p3raw=0xd3000000;int64_t ticks=0;
    std::map<uint32_t,uint32_t> regs{{0xB000C000,0},{0xB000C004,1},{0xB000B000,0x3890c8},{0xB000B004,0x26b66},{0xB0011040,0x80000000},{0xB0011044,0x80000000},{0xB0011048,0},{0xB001104c,3},{0xB0011050,0x80000000},{0xB0011054,0x80000000}};
    Adapter(const std::filesystem::path& out,const std::vector<std::uint8_t>& prime,
            const std::vector<std::uint8_t>& measure,bool with_status):priming(prime),measured(measure) {
        if(with_status)guard=std::make_unique<p3::Guard>(
         [&](uint32_t a){return a==p3::Guard::status_addr?p3raw:regs[a];},
         [&](uint32_t a,uint32_t v){regs[a]=v;p3raw=v?0xd3010000:0xd3000000;},
         [&](){return ticks;},[&](int64_t d){ticks+=d;},[](const char*,uint32_t){});
        if(with_status)status=std::make_unique<e1_status::Collector>(out,"MOCK_C0","MOCK_SESSION");
    }
    static std::uint32_t read(std::uint32_t){reply(0);return 0;}
    void preflight(){calls.push_back("PREFLIGHT");if(status)status->collect(e1_status::kBaseline,read);if(guard)guard->prepare({});}
    void arm_priming_completion_barrier(){calls.push_back("BARRIER_ARM");if(status)status->ensure_can_transmit();}
    void transmit(int index){
        if(guard)guard->before_tx();
        calls.push_back(index<0?"TX_PRIMING":"TX_MEASURED");
        auto& bytes=index<0?priming:measured;
        campaign_a::require(transport.data_socket.send(bytes.data(),bytes.size()),"mock send");
    }
    void wait_priming_completion_barrier(){calls.push_back("BARRIER_WAIT");if(guard){p3raw=0xd3011111;guard->wait_output_complete("PRIMING");}}
    void enable_rx(){if(guard)assert(guard->completed()==1);calls.push_back("RX_ENABLE");}
    campaign_a::Capture receive_and_preserve(int){
        auto receive=[&](){calls.push_back("RECEIVE");reply(16);
            return campaign_a::Capture{true,false,true,true,97440,
                {8192,8192,8192,8192,8192,8192,8192,8192,8192,8192,8192,7328},"complete"};};
        auto capture=[&](){return status?status->receive_then_snapshot(receive,read):receive();};
        if(guard){p3raw=0xd3012222;return guard->receive_then_complete(capture);}
        return capture();
    }
    void observe_after_measured(){if(guard)assert(guard->completed()==2);calls.push_back("LEGACY_AFTER");}
    void between_packets(){calls.push_back("WAIT");}
    void disable_rx(){calls.push_back("RX_DISABLE");}
};
struct Result {std::vector<std::string> calls;std::vector<std::vector<std::uint8_t>> datagrams;};
static Result execute(const std::filesystem::path& out,const std::vector<std::uint8_t>& priming,
                      const std::vector<std::uint8_t>& measured,bool observed) {
    std::filesystem::create_directory(out);sent.clear();campaign_a::interrupted=0;
    Adapter io(out,priming,measured,observed);
    campaign_a::Ledger ledger(out/"budget.jsonl","OFFLINE_MOCK","NONE","NONE");
    campaign_a::acquire(io,ledger);assert(ledger.attempts()==2);
    if(io.status)io.status->finalize();
    return {io.calls,sent};
}
int main(int argc,char** argv) {
    assert(argc==3);const std::filesystem::path repo=argv[1],out=argv[2];
    assert(!std::filesystem::exists(out));std::filesystem::create_directories(out);
    const auto priming=binary(repo/"research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/application_plan/profile/canonical_waveform.bin");
    const auto waves=repo/"research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/live_pss_candidate_prep_001/application_plan_native_001/waveforms";
    for(int chunk=0;chunk<3;++chunk) {
        const auto measured=binary(waves/("Waveform_"+std::to_string(chunk)+".bin"));
        const auto a=execute(out/("C"+std::to_string(chunk)+"_original"),priming,measured,false);
        const auto b=execute(out/("C"+std::to_string(chunk)+"_observed"),priming,measured,true);
        assert(a.calls==b.calls && a.datagrams==b.datagrams && b.datagrams.size()==24);
        for(unsigned slot=0;slot<2;++slot) {
            std::vector<std::uint8_t> reassembled;
            for(unsigned i=0;i<12;++i) {
                const auto& d=b.datagrams[slot*12+i];assert(d.size()==(i==11?7328:8192));
                reassembled.insert(reassembled.end(),d.begin(),d.end());
            }
            assert(reassembled==(slot==0?priming:measured));
        }
        std::cout<<"PASS C"<<chunk<<" original_vs_observed_calls_exact=true datagrams_exact=true priming_fragments=12 measured_fragments=12\n";
    }
    std::cout<<"P3_TX_SEND_CORE_PRESERVATION_PASS chunks=3 logical_tx=6 virtual_datagrams=72 real_network_calls=0\n";
}
