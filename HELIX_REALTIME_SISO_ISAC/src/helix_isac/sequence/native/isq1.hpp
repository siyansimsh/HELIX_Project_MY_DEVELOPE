#pragma once
// ISQ1 candidate. No sockets, MMIO addresses, RF entry, reset or automatic retry.
#include <algorithm>
#include <array>
#include <cstdint>
#include <exception>
#include <functional>
#include <limits>
#include <optional>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace helix_isac::isq1 {
using Words=std::array<std::uint32_t,32>;
constexpr std::uint64_t max64=std::numeric_limits<std::uint64_t>::max();
constexpr std::int64_t budget_us=25000,pacing_us=100;
constexpr std::size_t max_attempts=256,max_status_polls=512;

class Fatal:public std::runtime_error {
 std::string code_;
 public:
 explicit Fatal(std::string code,std::string detail={}):std::runtime_error(code+(detail.empty()?"":":"+detail.substr(0,1024))),code_(std::move(code)){}
 const std::string& code()const noexcept{return code_;}
};

struct Snapshot {
 Words raw{};
 std::uint32_t flags=0,faults=0,p3_status=0,last_fault_mask=0,lifetime_faults=0;
 std::uint64_t instance_nonce=0,epoch=0,cookie=0,fabric_cycles=0,last_fault_epoch=0;
 std::array<std::uint64_t,4> counters{};
 static Snapshot decode(const Words& w) {
  if(w[0]!=0x49535131u || w[1]!=0x00010020u || w[21]!=15 || w[22]!=1 || w[23] || w[28] || w[29] || w[30] || w[31])throw Fatal("UNSUPPORTED_SNAPSHOT_SCHEMA");
  if((w[2]&~15u) || (w[3]&~127u) || (w[26]&~127u) || (w[27]&~127u) || (w[20]>>24)!=0xD3)throw Fatal("UNSUPPORTED_FLAGS_OR_P3_SIGNATURE");
  if(bool(w[2]&4)!=bool(w[20]&(1u<<17)) || bool(w[2]&8)!=bool(w[20]&(1u<<16)))throw Fatal("P3_FLAGS_DISAGREE");
  auto u64=[&](unsigned i){return std::uint64_t(w[i]) | (std::uint64_t(w[i+1])<<32);};
  Snapshot s;s.raw=w;s.flags=w[2];s.faults=w[3];s.instance_nonce=u64(4);s.epoch=u64(6);s.cookie=u64(8);s.fabric_cycles=u64(10);
  for(unsigned i=0;i<4;++i)s.counters[i]=u64(12+2*i);
  s.p3_status=w[20];s.last_fault_epoch=u64(24);s.last_fault_mask=w[26];s.lifetime_faults=w[27];return s;
 }
 static Snapshot from_bytes(const std::uint8_t* bytes,std::size_t size) {
  if(!bytes || size!=128)throw Fatal("EXACT_128_BYTES_REQUIRED");
  Words w{};for(unsigned i=0;i<32;++i)for(unsigned j=0;j<4;++j)w[i]|=std::uint32_t(bytes[4*i+j])<<(8*j);
  return decode(w);
 }
 bool faulted()const{return faults || lifetime_faults || (p3_status&0xFC0000u) || (last_fault_epoch==epoch && last_fault_mask);}
};

class Guard {
 enum class Phase {New,Disarmed,Armed,Pending,Failed};
 Phase phase_=Phase::New;
 std::uint64_t nonce_,epoch_=0,cookie_=0,cycles_=0,done_=0;
 std::array<std::uint64_t,4> last_{};
 std::optional<Fatal> first_;
 [[noreturn]] void fail(const std::string& why){poison(Fatal(why));throw *first_;}
 void inspect(const Snapshot& s,std::uint64_t cookie) {
  if(first_)throw *first_;
  if(s.faulted())fail("TX_OBSERVATION_FAULT");
  if(!cookie || s.cookie!=cookie || cookie<=cookie_)fail("STALE_OR_WRONG_REQUEST_COOKIE");
  if(s.instance_nonce!=nonce_ || (s.flags&3)!=3 || !s.epoch)fail("UNBOUND_INSTANCE_OR_RESET_ACTIVE");
  if(epoch_ && s.epoch!=epoch_)fail("RESET_EPOCH_CHANGED");
  if(epoch_ && s.fabric_cycles<=cycles_)fail("FABRIC_CLOCK_NOT_ADVANCING");
  const auto& c=s.counters;
  if(!(c[0]>=c[1] && c[1]>=c[2] && c[2]>=c[3]) || c[0]-c[3]>1)fail("SEQUENCE_ORDER_SKIP_OR_REGRESSION");
  for(unsigned i=0;i<4;++i)if(c[i]<last_[i])fail("SEQUENCE_ORDER_SKIP_OR_REGRESSION");
  std::uint32_t low=0;for(unsigned i=0;i<4;++i)low|=std::uint32_t(c[i]&15)<<(12-4*i);
  if((s.p3_status&0xFFFFu)!=low)fail("WIDE_SEQUENCE_DIFFERS_FROM_P3_LOW_BITS");
 }
 void remember(const Snapshot& s){epoch_=s.epoch;cookie_=s.cookie;cycles_=s.fabric_cycles;last_=s.counters;}
 public:
 explicit Guard(std::uint64_t nonce):nonce_(nonce){if(!nonce)throw Fatal("NONZERO_INSTANCE_NONCE_REQUIRED");}
 Guard(const Guard&)=delete;Guard& operator=(const Guard&)=delete;
 void poison(const Fatal& error){if(!first_)first_=error;phase_=Phase::Failed;}
 std::uint64_t completed()const{return done_;}
 std::uint64_t epoch()const{return epoch_;}
 bool failed()const{return bool(first_);}
 void preview_baseline(const Snapshot& s,std::uint64_t cookie) {
  if(first_)throw *first_;
  if(phase_!=Phase::New)fail("BASELINE_ALREADY_ESTABLISHED");
  inspect(s,cookie);
  if(s.counters!=std::array<std::uint64_t,4>{} || (s.flags&12))fail("DISARMED_ZERO_BASELINE_REQUIRED");
 }
 void establish(const Snapshot& s,std::uint64_t cookie){preview_baseline(s,cookie);remember(s);phase_=Phase::Disarmed;}
 void preview_arm(const Snapshot& s,std::uint64_t cookie) {
  inspect(s,cookie);
  if(phase_!=Phase::Disarmed || s.counters!=std::array<std::uint64_t,4>{} || (s.flags&12)!=8)fail("ARMED_ZERO_BASELINE_REQUIRED");
 }
 void arm(const Snapshot& s,std::uint64_t cookie){preview_arm(s,cookie);remember(s);phase_=Phase::Armed;}
 std::array<std::uint64_t,3> reserve() {
  if(first_)throw *first_;
  if(phase_!=Phase::Armed || done_==max64)fail("RESERVATION_PENDING_OR_SEQUENCE_EXHAUSTED");
  phase_=Phase::Pending;return {nonce_,epoch_,done_+1};
 }
 bool preview_pending(const Snapshot& s,std::uint64_t cookie) {
  inspect(s,cookie);
  if(phase_!=Phase::Pending || !(s.flags&8))fail("RESERVATION_OR_PERMIT_MISSING");
  for(auto n:s.counters)if(n<done_ || n>done_+1)fail("UNRESERVED_OR_SKIPPED_SEQUENCE");
  return std::all_of(s.counters.begin(),s.counters.end(),[&](auto n){return n==done_+1;}) && !(s.flags&4);
 }
 bool observe(const Snapshot& s,std::uint64_t cookie) {
  const bool complete=preview_pending(s,cookie);remember(s);
  if(complete){++done_;phase_=Phase::Armed;}return complete;
 }
};

// One coherent abstract status reply. Register placement and atomic command
// staging are deliberately delegated to a future authorized hardware adapter.
struct PortStatus {bool latch_ready=false,bank_valid=false,command_fault=false;};
struct Port {
 std::function<PortStatus(std::int64_t)> status;
 std::function<void(std::uint64_t,std::int64_t)> request;
 std::function<std::uint32_t(unsigned,std::int64_t)> word;
 std::function<void(std::uint64_t,std::int64_t)> release;
};
struct Attempt {
 std::uint64_t cookie=0;
 std::int64_t started_us=0,deadline_us=0,ended_us=0;
 Words words{};std::uint32_t word_mask=0;
 std::size_t status_reads=0;
 PortStatus last_status{};
 bool request_attempted=false,request_returned=false,bank_observed=false,validated=false;
 bool release_attempted=false,release_returned=false,release_confirmed=false;
 bool end_observed=false;
 std::string phase="NEW",error;
};

class Reader {
 public:
 using Now=std::function<std::int64_t()>;
 using Pause=std::function<void(std::int64_t)>;
 using Stop=std::function<bool()>;
 using Validate=std::function<void(const Snapshot&,std::uint64_t)>;
 private:
 Port port_;Now now_;Pause pause_;Stop stop_;
 std::optional<Fatal> first_;std::optional<std::int64_t> clock_;
 std::uint64_t cookie_=0;
 Attempt attempt_;
 [[noreturn]] void fail(Fatal error){poison(error);throw *first_;}
 void alive(){if(first_)throw *first_;}
 std::int64_t stamp() {
  const auto value=now_();
  if(value<0 || (clock_ && value<*clock_))throw Fatal("HOST_CLOCK_REGRESSED");
  clock_=value;return value;
 }
 void before(std::int64_t deadline) {
  alive();
  if(stop_ && stop_())throw Fatal("STOPPED_BY_REQUEST");
  if(stamp()>=deadline)throw Fatal("SNAPSHOT_DEADLINE");
 }
 void after(std::int64_t deadline) {
  alive();
  if(stop_ && stop_())throw Fatal("STOPPED_BY_REQUEST");
  if(stamp()>deadline)throw Fatal("LATE_CONTROL_REPLY");
 }
 PortStatus status(std::int64_t deadline,const char* phase) {
  attempt_.phase=phase;before(deadline);
  if(attempt_.status_reads>=max_status_polls)throw Fatal("STATUS_POLL_BOUND");
  ++attempt_.status_reads;
  auto s=port_.status(deadline);attempt_.last_status=s;
  if(s.command_fault)throw Fatal("SNAPSHOT_COMMAND_FAULT");
  if(s.latch_ready && s.bank_valid)throw Fatal("PORT_STATUS_INCONSISTENT");
  if(attempt_.release_returned && !s.bank_valid && s.latch_ready)attempt_.release_confirmed=true;
  after(deadline);return s;
 }
 public:
 Reader(Port port,Now now,Pause pause,Stop stop={},std::uint64_t last_request_cookie=0):port_(std::move(port)),now_(std::move(now)),pause_(std::move(pause)),stop_(std::move(stop)),cookie_(last_request_cookie) {
  if(!port_.status || !port_.request || !port_.word || !port_.release || !now_ || !pause_)throw Fatal("MISSING_READER_CALLBACK");
 }
 Reader(const Reader&)=delete;Reader& operator=(const Reader&)=delete;
 void poison(const Fatal& error){if(!first_)first_=error;}
 const Attempt& attempt()const{return attempt_;}
 std::int64_t begin_deadline() {
  alive();try {const auto start=stamp();if(start>std::numeric_limits<std::int64_t>::max()-budget_us)throw Fatal("HOST_DEADLINE_OVERFLOW");return start+budget_us;}
  catch(const Fatal& error){fail(error);}catch(const std::exception& error){fail(Fatal("CLOCK_EXCEPTION",error.what()));}
  catch(...){fail(Fatal("CLOCK_EXCEPTION","non-standard exception"));}
 }
 void pace(std::int64_t deadline) {
  alive();try{before(deadline);const auto remaining=deadline-stamp();if(remaining<=0)throw Fatal("SNAPSHOT_DEADLINE");pause_(std::min(pacing_us,remaining));before(deadline);}
  catch(const Fatal& error){fail(error);}catch(const std::exception& error){fail(Fatal("PACE_EXCEPTION",error.what()));}
  catch(...){fail(Fatal("PACE_EXCEPTION","non-standard exception"));}
 }
 Snapshot capture(std::uint64_t cookie,std::int64_t deadline,const Validate& validate) {
  alive();attempt_=Attempt{};attempt_.cookie=cookie;attempt_.deadline_us=deadline;
  try {
   attempt_.started_us=stamp();
   if(deadline>attempt_.started_us && deadline-attempt_.started_us>budget_us)throw Fatal("SNAPSHOT_BUDGET_EXCEEDS_25MS");
   if(!cookie || cookie<=cookie_)throw Fatal("STALE_OR_WRONG_REQUEST_COOKIE");
   if(!validate)throw Fatal("MISSING_SNAPSHOT_VALIDATOR");
   for(;;){auto s=status(deadline,"WAIT_READY");if(s.bank_valid)throw Fatal("ORPHAN_BANK_NOT_ADOPTED");if(s.latch_ready)break;pace(deadline);}
   attempt_.phase="REQUEST";before(deadline);cookie_=cookie;attempt_.request_attempted=true;
   port_.request(cookie,deadline);attempt_.request_returned=true;after(deadline);
   for(;;){auto s=status(deadline,"WAIT_BANK");if(s.bank_valid){attempt_.bank_observed=true;break;}pace(deadline);}
   for(unsigned i=0;i<32;++i) {
    attempt_.phase="READ_WORD";before(deadline);attempt_.words[i]=port_.word(i,deadline);attempt_.word_mask|=(std::uint32_t(1)<<i);
    // A fully read faulted bank outranks a late final word or stale cookie.
    if(i!=31)after(deadline);
   }
   attempt_.phase="VALIDATE";auto snapshot=Snapshot::decode(attempt_.words);
   if(snapshot.faulted())throw Fatal("TX_OBSERVATION_FAULT");
   if(snapshot.cookie!=cookie)throw Fatal("STALE_OR_WRONG_REQUEST_COOKIE");
   validate(snapshot,cookie);attempt_.validated=true;after(deadline);
   if(!status(deadline,"BEFORE_RELEASE").bank_valid)throw Fatal("SNAPSHOT_BANK_LOST");
   attempt_.phase="RELEASE";before(deadline);attempt_.release_attempted=true;
   port_.release(cookie,deadline);attempt_.release_returned=true;after(deadline);
   for(;;) {
    auto s=status(deadline,"WAIT_RELEASE");
    if(!s.bank_valid && s.latch_ready){attempt_.release_confirmed=true;break;}pace(deadline);
   }
   attempt_.phase="RELEASE_CONFIRMED";attempt_.ended_us=stamp();attempt_.end_observed=true;return snapshot;
  }catch(const Fatal& error){poison(error);attempt_.error=first_->what();throw *first_;}
  catch(const std::exception& error){poison(Fatal(attempt_.phase+"_EXCEPTION",error.what()));attempt_.error=first_->what();throw *first_;}
  catch(...){poison(Fatal(attempt_.phase+"_EXCEPTION","non-standard exception"));attempt_.error=first_->what();throw *first_;}
 }
};

struct Receipt {
 std::string operation,decision="UNDECIDED",first_error,secondary_error;
 std::int64_t deadline_us=0;
 std::vector<Attempt> attempts;
 bool durable_candidate_saved=false,accepted=false;
};

class Session {
 public:using Flush=std::function<void(const Receipt&)>;
 private:
 Guard guard_;Reader reader_;Flush flush_;
 std::uint64_t cookie_=0;
 std::optional<Fatal> first_;
 bool active_=false;
 Receipt receipt_;
 void poison(const Fatal& error){if(!first_)first_=error;guard_.poison(*first_);reader_.poison(*first_);}
 void alive(){if(first_)throw *first_;if(active_){poison(Fatal("REENTRANT_SESSION_OPERATION"));throw *first_;}}
 [[noreturn]] void receive_abort(const Fatal& error) {
  poison(error);active_=true;receipt_=Receipt{};receipt_.operation="RECEIVE";receipt_.decision="STOPPED";receipt_.first_error=first_->what();
  try{flush_(receipt_);receipt_.durable_candidate_saved=true;}catch(const std::exception& e){receipt_.secondary_error=e.what();}catch(...){receipt_.secondary_error="non-standard persistence exception";}
  active_=false;throw *first_;
 }
 std::uint64_t next_cookie(){if(cookie_==max64)throw Fatal("REQUEST_COOKIE_EXHAUSTED");return ++cookie_;}
 template<class Preview,class Commit> void operation(const char* name,Preview preview,Commit commit,bool repeat) {
  alive();active_=true;receipt_=Receipt{};receipt_.operation=name;bool flush_called=false;
  try {
   receipt_.attempts.reserve(max_attempts);receipt_.deadline_us=reader_.begin_deadline();std::optional<Snapshot> final;
   for(;;) {
    if(receipt_.attempts.size()>=max_attempts)throw Fatal("SNAPSHOT_ATTEMPT_BOUND");
    const auto cookie=next_cookie();bool complete=false;
    try {
     auto snapshot=reader_.capture(cookie,receipt_.deadline_us,[&](const Snapshot& s,std::uint64_t c){complete=preview(s,c);});
     receipt_.attempts.push_back(reader_.attempt());
     if(!repeat || complete){final=std::move(snapshot);break;}
     guard_.observe(snapshot,cookie);reader_.pace(receipt_.deadline_us);
    }catch(...){
     if(receipt_.attempts.empty() || receipt_.attempts.back().cookie!=reader_.attempt().cookie)receipt_.attempts.push_back(reader_.attempt());
     throw;
    }
   }
   receipt_.decision=repeat?"OUTPUT_COMPLETE_CANDIDATE":std::string(name)+"_CANDIDATE";
   flush_called=true;
   try{flush_(receipt_);}catch(const std::exception& error){throw Fatal("PERSIST_EXCEPTION",error.what());}catch(...){throw Fatal("PERSIST_EXCEPTION","non-standard exception");}
   // A callback may try to re-enter this owner; never commit after that poison.
   if(first_)throw *first_;
   receipt_.durable_candidate_saved=true;commit(*final,final->cookie);receipt_.accepted=true;active_=false;
  }catch(const Fatal& error) {
   poison(error);receipt_.first_error=first_->what();receipt_.decision="STOPPED";
   if(!flush_called)try{flush_called=true;flush_(receipt_);receipt_.durable_candidate_saved=true;}catch(const std::exception& e){receipt_.secondary_error=e.what();}catch(...){receipt_.secondary_error="non-standard persistence exception";}
   active_=false;throw *first_;
  }catch(const std::exception& error) {
   poison(Fatal("SESSION_EXCEPTION",error.what()));receipt_.first_error=first_->what();active_=false;throw *first_;
  }
 }
 public:
 Session(std::uint64_t nonce,Port port,Reader::Now now,Reader::Pause pause,Flush flush,Reader::Stop stop={},std::uint64_t last_request_cookie=0):guard_(nonce),reader_(std::move(port),std::move(now),std::move(pause),std::move(stop),last_request_cookie),flush_(std::move(flush)),cookie_(last_request_cookie) {
  if(!flush_)throw Fatal("DURABLE_RECEIPT_CALLBACK_REQUIRED");
 }
 Session(const Session&)=delete;Session& operator=(const Session&)=delete;
 const Receipt& receipt()const{return receipt_;}
 std::uint64_t completed()const{return guard_.completed();}
 bool failed()const{return bool(first_);}
 void establish(){operation("BASELINE",[&](const Snapshot& s,auto c){guard_.preview_baseline(s,c);return true;},[&](const Snapshot& s,auto c){guard_.establish(s,c);},false);}
 void arm(){operation("ARMED",[&](const Snapshot& s,auto c){guard_.preview_arm(s,c);return true;},[&](const Snapshot& s,auto c){guard_.arm(s,c);},false);}
 std::array<std::uint64_t,3> reserve(){alive();try{return guard_.reserve();}catch(const Fatal& error){poison(error);throw *first_;}}
 void wait_output_complete(){operation("OUTPUT_COMPLETE",[&](const Snapshot& s,auto c){return guard_.preview_pending(s,c);},[&](const Snapshot& s,auto c){guard_.observe(s,c);},true);}
 template<class Receive> auto receive_then_complete(Receive receive)->decltype(receive()) {
  alive();active_=true;std::optional<decltype(receive())> result;
  try{result.emplace(receive());}
  catch(const Fatal& error){active_=false;receive_abort(error);}
  catch(...){auto original=std::current_exception();active_=false;if(first_)receive_abort(*first_);wait_output_complete();std::rethrow_exception(original);}
  active_=false;if(first_)receive_abort(*first_);
  wait_output_complete();return *result;
 }
};
} // namespace helix_isac::isq1
