#ifndef HELIX_E1_FIRST_READ_STATUS_HPP
#define HELIX_E1_FIRST_READ_STATUS_HPP

#include <algorithm>
#include <array>
#include <cerrno>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <exception>
#include <filesystem>
#include <functional>
#include <iomanip>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <fcntl.h>
#include <sys/socket.h>
#include <unistd.h>

// Isolated E1 observation. It does not own a socket or change the TX path.
// The one active read uses radio_control::read_register -> the original cmd_manager
// and the original control socket. The transport callback runs immediately after
// recvmsg, before the existing parser can discard an invalid reply's bytes.
namespace e1_status {
inline constexpr unsigned kControlPort = 10000;
inline constexpr const char* kBaseline = "baseline_post_config_pre_priming";
inline constexpr const char* kPost = "post_receive_pre_disable";
struct Register {
    const char* name;
    std::uint32_t address;
    std::uint32_t read_clears_mask;
};
inline constexpr std::array<Register,13> kRegisters{{
    {"adc_dsa_slot0",0xB00DC244U,0}, {"adc_dsa_slot1",0xB00DC248U,0},
    {"adc_current_state",0xB00DC00CU,0}, {"dac_current_state",0xB00C400CU,0},
    {"adc_common_status",0xB00DC228U,0}, {"dac_common_status",0xB00C4228U,0},
    {"adc_reset_count",0xB00DC038U,0}, {"dac_reset_count",0xB00C4038U,0},
    {"adc_clock_detector",0xB00DC084U,0}, {"dac_clock_detector",0xB00C4084U,0},
    {"adc_converter0_interrupt",0xB00DC208U,4},
    {"adc_converter1_interrupt",0xB00DC210U,4},
    {"adc_tile_interrupt",0xB00DC200U,16}
}};
inline std::int64_t mono_ns() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}
inline std::int64_t utc_ns() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(
        std::chrono::system_clock::now().time_since_epoch()).count();
}
inline std::string quote(const std::string& x) {
    std::ostringstream o;o << '"';
    for (unsigned char c:x) {
        if(c=='"'||c=='\\') o << '\\' << c;
        else if(c<32) o << "\\u" << std::hex << std::setw(4) << std::setfill('0') << unsigned(c) << std::dec;
        else o << c;
    }
    o << '"';return o.str();
}
inline std::string hex32(std::uint32_t x) {
    std::ostringstream o;o << "0x" << std::hex << std::uppercase << std::setw(8) << std::setfill('0') << x;return o.str();
}
inline std::string bytes_hex(const std::uint8_t* p,std::size_t n) {
    std::ostringstream o;o << std::hex << std::setfill('0');
    for(std::size_t i=0;i<n;++i)o << std::setw(2) << unsigned(p[i]);
    return o.str();
}
inline void durable_write(int fd,const std::string& text) {
    std::size_t done=0;
    while(done<text.size()) {
        const ssize_t n=::write(fd,text.data()+done,text.size()-done);
        if(n<0 && errno==EINTR)continue;
        if(n<=0)throw std::runtime_error("E1_STATUS_PERSISTENCE_WRITE_FAILED");
        done+=static_cast<std::size_t>(n);
    }
    if(::fsync(fd)!=0)throw std::runtime_error("E1_STATUS_PERSISTENCE_FSYNC_FAILED");
}
inline void sync_parent(const std::filesystem::path& p) {
    const int fd=::open(p.parent_path().c_str(),O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    if(fd<0)throw std::runtime_error("E1_STATUS_PARENT_OPEN_FAILED");
    const int rc=::fsync(fd);::close(fd);
    if(rc!=0)throw std::runtime_error("E1_STATUS_PARENT_FSYNC_FAILED");
}
inline void exclusive_file(const std::filesystem::path& p,const std::string& text) {
    const int fd=::open(p.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
    if(fd<0)throw std::runtime_error("E1_STATUS_EXCLUSIVE_FILE_FAILED: "+p.string());
    try {durable_write(fd,text);::close(fd);}catch(...){::close(fd);throw;}
    sync_parent(p);
}
struct Reply {
    bool callback_seen=false;
    ssize_t wire_bytes=-1;
    std::size_t copied_bytes=0;
    int error_number=0;
    bool source_matches=false;
    bool truncated=false;
    std::string raw_hex,source_ip;
    unsigned source_port=0;
    std::uint32_t word=0;
};
class Collector;
inline thread_local Collector* active_collector=nullptr;
// Shared by both translation units. Once a control exchange fails, a later
// four-byte reply cannot restore transaction identity (the protocol has no ID).
inline thread_local bool control_channel_failed=false;
inline thread_local std::uint64_t control_successful_replies=0;
inline thread_local std::uint32_t last_control_word=0;
inline void mark_control_failure(unsigned port) {
    if(port==kControlPort)control_channel_failed=true;
}

class Collector {
    std::filesystem::path root_;
    std::string run_id_,session_id_,phase_,stop_reason_;
    int fd_=-1;
    bool stopped_=false,control_failed_=false,baseline_attempted_=false,post_attempted_=false;
    bool baseline_complete_=false,post_complete_=false,finalized_=false;
    unsigned attempted_reads_=0,complete_reads_=0;
    const Register* current_=nullptr;
    Reply reply_;
    std::string common(const char* event) const {
        return "{\"event\":"+quote(event)+",\"run_id\":"+quote(run_id_)+
            ",\"session_id\":"+quote(session_id_)+",\"phase\":"+quote(phase_)+
            ",\"sequence\":"+std::to_string(attempted_reads_)+
            ",\"name\":"+quote(current_?current_->name:"")+
            ",\"address\":"+quote(current_?hex32(current_->address):"")+
            ",\"read_clears_mask\":"+std::to_string(current_?current_->read_clears_mask:0)+
            ",\"monotonic_ns\":"+std::to_string(mono_ns())+
            ",\"utc_ns\":"+std::to_string(utc_ns());
    }
    void append(const std::string& line) {
        try {durable_write(fd_,line+"\n");}
        catch(...) {stopped_=true;control_failed_=true;stop_reason_="E1_STATUS_PERSISTENCE_FAILED";throw;}
    }
    void latch(const std::string& reason,bool control_failed) {
        if(stopped_)return;
        stopped_=true;control_failed_=control_failed;stop_reason_=reason;
        exclusive_file(root_/"E1_STOP.json", "{\"run_id\":"+quote(run_id_)+
            ",\"session_id\":"+quote(session_id_)+",\"phase\":"+quote(phase_)+
            ",\"stop_latched\":true,\"stop_reason\":"+quote(reason)+
            ",\"control_failed\":"+(control_failed?"true":"false")+"}\n");
    }
public:
    using Reader=std::function<std::uint32_t(std::uint32_t)>;
    Collector(const std::filesystem::path& root,const std::string& run_id,const std::string& session_id)
        :root_(root),run_id_(run_id),session_id_(session_id) {
        control_channel_failed=false;control_successful_replies=0;last_control_word=0;
        fd_=::open((root_/"E1_RFDC_FIRST_READ.jsonl").c_str(),O_WRONLY|O_CREAT|O_EXCL|O_APPEND|O_CLOEXEC,0600);
        if(fd_<0)throw std::runtime_error("E1_STATUS_JOURNAL_CREATE_FAILED");
        try {sync_parent(root_/"E1_RFDC_FIRST_READ.jsonl");}
        catch(...){::close(fd_);fd_=-1;throw;}
    }
    ~Collector(){if(fd_>=0)::close(fd_);}
    Collector(const Collector&)=delete;Collector& operator=(const Collector&)=delete;
    bool stopped()const{return stopped_;}
    bool control_failed()const{return control_failed_;}
    bool post_attempted()const{return post_attempted_;}
    bool post_complete()const{return post_complete_;}
    void ensure_can_transmit()const {
        if(stopped_ || control_channel_failed || !baseline_complete_)
            throw std::runtime_error("E1_TX_STOP_GATE: "+stop_reason_);
    }
    void on_reply(const std::uint8_t* bytes,std::size_t copied,ssize_t wire,int error_number,
                  bool source_matches,bool truncated,const std::string& source_ip,unsigned source_port) {
        if(!current_ || reply_.callback_seen) {
            latch("E1_DUPLICATE_OR_UNBOUND_REPLY_CALLBACK",true);
            throw std::runtime_error(stop_reason_);
        }
        reply_.callback_seen=true;reply_.wire_bytes=wire;reply_.copied_bytes=copied;
        reply_.error_number=error_number;reply_.source_matches=source_matches;
        reply_.truncated=truncated;reply_.source_ip=source_ip;reply_.source_port=source_port;
        reply_.raw_hex=bytes_hex(bytes,copied);
        if(copied==4 && wire==4)reply_.word=std::uint32_t(bytes[0])|(std::uint32_t(bytes[1])<<8U)|
            (std::uint32_t(bytes[2])<<16U)|(std::uint32_t(bytes[3])<<24U);
        append(common("raw_reply")+",\"wire_bytes\":"+std::to_string(wire)+
            ",\"copied_bytes\":"+std::to_string(copied)+",\"raw_bytes_hex\":"+quote(reply_.raw_hex)+
            ",\"errno\":"+std::to_string(error_number)+",\"source_ip\":"+quote(source_ip)+
            ",\"source_port\":"+std::to_string(source_port)+
            ",\"source_matches\":"+(source_matches?"true":"false")+
            ",\"truncated\":"+(truncated?"true":"false")+
            ",\"transport_validation\":\"PENDING_OR_FAILED\"}");
    }
    void collect(const std::string& phase,const Reader& read) {
        if(stopped_)throw std::runtime_error("E1_STATUS_ALREADY_STOPPED: "+stop_reason_);
        bool* attempted=phase==kBaseline?&baseline_attempted_:phase==kPost?&post_attempted_:nullptr;
        if(!attempted || *attempted || active_collector)throw std::runtime_error("E1_SNAPSHOT_REENTRY_FORBIDDEN");
        *attempted=true;phase_=phase;
        if(control_channel_failed) {
            current_=nullptr;
            append(common("phase_blocked")+",\"status\":\"UNKNOWN\",\"reason\":\"PRIOR_CONTROL_EXCHANGE_FAILED\",\"actual_new_status_reads\":0}");
            latch("E1_PRIOR_CONTROL_EXCHANGE_FAILED",true);
            throw std::runtime_error(stop_reason_);
        }
        for(const auto& spec:kRegisters) {
            current_=&spec;reply_=Reply{};++attempted_reads_;
            append(common("intent")+",\"command\":"+quote("readReg "+hex32(spec.address)+"  \n")+
                ",\"first_observed_read_in_phase\":true,\"prior_reader_unknown\":true,"
                "\"timestamp_scope\":\"before_single_read_register_call_not_kernel_tx\"}");
            active_collector=this;
            std::uint32_t returned=0;std::string error;
            try {returned=read(spec.address);}catch(const std::exception& e){error=e.what();}
            catch(...){error="NON_STD_READ_EXCEPTION";}
            active_collector=nullptr;
            const bool valid=!control_channel_failed && error.empty() && reply_.callback_seen && reply_.wire_bytes==4 &&
                reply_.copied_bytes==4 && reply_.source_matches && !reply_.truncated && returned==reply_.word;
            if(!valid) {
                append(common("outcome")+",\"status\":\"UNKNOWN\",\"reason\":"+
                    quote(spec.read_clears_mask?"FIRST_READ_REPLY_LOST_OR_NOT_EXECUTED_UNKNOWN":"CONTROL_READ_FAILED_UNKNOWN")+
                    ",\"error\":"+quote(error)+",\"retry_count\":0}");
                latch("E1_CONTROL_READ_FAILED",true);
                throw std::runtime_error("E1_CONTROL_READ_FAILED: "+std::string(spec.name)+": "+error);
            }
            ++complete_reads_;
            const bool converter=spec.address==0xB00DC208U || spec.address==0xB00DC210U;
            const bool over_voltage=converter && ((returned&4U)!=0);
            std::string decoded;
            if(converter)decoded=",\"over_voltage\":"+std::string(over_voltage?"true":"false")+
                ",\"overrange\":"+((returned&8U)?"true":"false")+
                ",\"datapath_overflow\":"+((returned&(1U<<14U))?"true":"false")+
                ",\"fifo_overflow\":"+((returned&(1U<<15U))?"true":"false");
            const bool dsa=spec.address==0xB00DC244U || spec.address==0xB00DC248U;
            if(dsa) {
                const auto code=returned&31U;
                decoded=",\"dsa_programmed_code\":"+std::to_string(code)+
                    ",\"dsa_code_valid\":"+(code<=27?"true":"false")+
                    ",\"dsa_disable_rts\":"+((returned&32U)?"true":"false")+
                    ",\"dsa_effective_override\":\"NOT_PROVIDED\"";
            }
            append(common("outcome")+",\"status\":\"COMPLETE\",\"raw_32bit\":"+quote(hex32(returned))+
                decoded+",\"retry_count\":0}");
            if(over_voltage){latch("E1_OVER_VOLTAGE_FIRST_READ",false);throw std::runtime_error(stop_reason_);}
            if(dsa && (returned&31U)>27U){latch("E1_INVALID_DSA_CODE",false);throw std::runtime_error(stop_reason_);}
        }
        current_=nullptr;
        if(phase==kBaseline)baseline_complete_=true;else post_complete_=true;
    }
    template<class Receive>
    auto receive_then_snapshot(Receive receive,const Reader& read)->decltype(receive()) {
        // The exact helper used by ApplicationHardware is also exercised by the
        // offline tests. A receive exception does not skip the pre-disable read.
        std::exception_ptr receive_error;
        using Result=decltype(receive());Result result{};
        const auto control_before=control_successful_replies;
        try {result=receive();}catch(...){receive_error=std::current_exception();}
        // streamer::receive begins with one triggerRX ACK=16. Without that
        // boundary a delayed ACK could be mistaken for the first RFDC reply.
        if(control_successful_replies!=control_before+1 || last_control_word!=16U)
            control_channel_failed=true;
        try {collect(kPost,read);}catch(...) {
            if(receive_error) {
                std::string first;
                try {std::rethrow_exception(receive_error);}catch(const std::exception& e){first=e.what();}
                catch(...){first="NON_STD_RECEIVE_EXCEPTION";}
                throw std::runtime_error("E1_RECEIVE_EXCEPTION_AND_STATUS_STOP: "+first+"; "+stop_reason_);
            }
            throw;
        }
        if(receive_error)std::rethrow_exception(receive_error);
        return result;
    }
    void finalize() {
        if(finalized_)throw std::runtime_error("E1_STATUS_FINALIZE_REENTRY");
        if(control_channel_failed && !stopped_)latch("E1_CONTROL_FAILURE_AFTER_STATUS_OR_DURING_CLEANUP",true);
        finalized_=true;
        const bool complete=baseline_complete_ && post_complete_ && !stopped_;
        exclusive_file(root_/"E1_STATUS_SUMMARY.json","{\"contract\":\"HELIX_E1_FIRST_READ_STATUS_V1\","
            "\"run_id\":"+quote(run_id_)+",\"session_id\":"+quote(session_id_)+
            ",\"status\":"+quote(stopped_?"STOPPED":complete?"COMPLETE":"INCOMPLETE")+
            ",\"stop_latched\":"+(stopped_?"true":"false")+
            ",\"stop_reason\":"+quote(stop_reason_)+
            ",\"baseline_complete\":"+(baseline_complete_?"true":"false")+
            ",\"post_complete\":"+(post_complete_?"true":"false")+
            ",\"baseline_attempted\":"+(baseline_attempted_?"true":"false")+
            ",\"post_attempted\":"+(post_attempted_?"true":"false")+
            ",\"status_reads\":"+std::to_string(attempted_reads_)+
            ",\"complete_reads\":"+std::to_string(complete_reads_)+
            ",\"raw_receipt_path\":"+quote((root_/"E1_RFDC_FIRST_READ.jsonl").string())+
            ",\"remaining_fields_policy\":\"NOT_ATTEMPTED_AFTER_STOP_OR_ACQUISITION_EXIT\""+
            ",\"retry_count\":0,\"scope\":\"RFDC_STATUS_ONLY_NOT_CRC_OR_RF_QUALIFICATION\"}\n");
    }
};

inline void capture_control_reply(unsigned local_port,const std::uint8_t* bytes,std::size_t copied,
                                  ssize_t wire,int error_number,bool source_matches,bool truncated,
                                  const std::string& source_ip,unsigned source_port) {
    if(local_port!=kControlPort)return;
    const bool valid=wire==4 && copied==4 && source_matches && !truncated;
    if(valid) {
        ++control_successful_replies;
        last_control_word=std::uint32_t(bytes[0])|(std::uint32_t(bytes[1])<<8U)|
            (std::uint32_t(bytes[2])<<16U)|(std::uint32_t(bytes[3])<<24U);
    } else control_channel_failed=true;
    if(active_collector)
        active_collector->on_reply(bytes,copied,wire,error_number,source_matches,truncated,source_ip,source_port);
}
} // namespace e1_status
#endif
