#pragma once
#include "isq1.hpp"

namespace helix_isac::isq1::registers {
constexpr std::uint32_t id=0,version=4,status_offset=8,fault_offset=12,cookie_lo=16,cookie_hi=20,nonce_lo=24,nonce_hi=28,command=32,staging=36,info_base=64,bank_base=256;
constexpr std::uint32_t info_latch=1,info_release=2,bind=3,snapshot=4,release=5;
// offset is the logical transaction association supplied by the Bus adapter;
// AXI-Lite itself does not echo an address on its R/B response channels.
struct Reply {std::uint32_t offset=0,value=0;std::uint8_t response=0;};
struct Bus {
 std::function<Reply(std::uint32_t,std::int64_t)> read;
 std::function<Reply(std::uint32_t,std::uint32_t,std::uint8_t,std::int64_t)> write;
 // Transport batching, not an AXI4-Lite burst. Every reply is checked separately.
 std::function<std::vector<Reply>(std::uint32_t,unsigned,std::int64_t)> batch;
};
struct Context {
 std::array<std::uint32_t,16> raw{};
 std::uint32_t flags=0,faults=0;
 std::uint64_t generation=0,last_cookie=0,instance_nonce=0,bus_epoch=0;
};
struct Trace {
 std::uint64_t reads=0,writes=0,batches=0;
 std::array<Reply,32> batch_replies{};std::size_t batch_returned=0;
 std::uint32_t bank_mask=0;
 Words bank{};
 std::array<std::uint32_t,16> context{};std::uint16_t context_mask=0;
 std::string phase="NEW",first_error;
 Reply last_reply{};
};

class Adapter {
 Bus bus_;Reader::Now now_;Reader::Pause pause_;Reader::Stop stop_;
 Trace trace_;std::optional<Fatal> first_;std::optional<Context> context_;
 std::optional<std::int64_t> last_time_;
 std::uint64_t expected_nonce_=0,last_cookie_=0,active_cookie_=0,last_context_generation_=0;
 unsigned next_word_=0;bool active_=false,batch_valid_=false;
 [[noreturn]] void fail(const Fatal& error){if(!first_)first_=error;trace_.first_error=first_->what();throw *first_;}
 void alive(){if(first_)throw *first_;}
 std::int64_t time() {
  const auto n=now_();if(n<0 || (last_time_ && n<*last_time_))throw Fatal("REGISTER_CLOCK_REGRESSED");last_time_=n;return n;
 }
 void before(std::int64_t deadline){alive();if(stop_ && stop_())throw Fatal("STOPPED_BY_REQUEST");if(time()>=deadline)throw Fatal("REGISTER_DEADLINE");}
 void after(std::int64_t deadline){alive();if(stop_ && stop_())throw Fatal("STOPPED_BY_REQUEST");if(time()>deadline)throw Fatal("REGISTER_LATE_REPLY");}
 void check(const Reply& reply,std::uint32_t offset) {
  trace_.last_reply=reply;
  if(reply.offset!=offset)throw Fatal("REGISTER_REPLY_ASSOCIATION_MISMATCH");
  if(reply.response!=0)throw Fatal("REGISTER_RESPONSE_ERROR",std::to_string(offset)+":"+std::to_string(reply.response));
 }
 std::uint32_t read(std::uint32_t offset,std::int64_t deadline,bool defer_late=false) {
  before(deadline);++trace_.reads;auto reply=bus_.read(offset,deadline);check(reply,offset);
  if(offset==status_offset && (reply.value&4))throw Fatal("SNAPSHOT_COMMAND_FAULT");
  if(!defer_late)after(deadline);
  return reply.value;
 }
 void write(std::uint32_t offset,std::uint32_t value,std::int64_t deadline) {
  before(deadline);++trace_.writes;check(bus_.write(offset,value,15,deadline),offset);after(deadline);
 }
 std::uint32_t status(std::int64_t deadline) {
  const auto s=read(status_offset,deadline);
  if((s&~127u) || ((s&1) && ((s&2) || !(s&8) || (s&16) || (s&32) || !(s&64))))throw Fatal("REGISTER_STATUS_INCONSISTENT");
  return s;
 }
 void pace(std::int64_t deadline){before(deadline);auto remaining=deadline-time();if(remaining<=0)throw Fatal("REGISTER_DEADLINE");pause_(std::min(remaining,pacing_us));before(deadline);}
 template<class Predicate> std::uint32_t poll(std::int64_t deadline,Predicate predicate) {
  for(unsigned n=0;n<max_status_polls;++n){auto s=status(deadline);if(predicate(s))return s;pace(deadline);}throw Fatal("REGISTER_POLL_BOUND");
 }
 void stage_cookie(std::uint64_t cookie,std::int64_t deadline){write(cookie_lo,std::uint32_t(cookie),deadline);write(cookie_hi,std::uint32_t(cookie>>32),deadline);}
 Context context(std::int64_t deadline) {
  trace_.phase="CONTEXT";trace_.context_mask=0;
  if(read(id,deadline)!=0x49535152u || read(version,deadline)!=0x00010000u)throw Fatal("REGISTER_MAP_VERSION_MISMATCH");
  auto s=status(deadline);
  if(s&32)throw Fatal("ORPHAN_CONTEXT_NOT_ADOPTED");
  if((s&2) || (s&16) || !(s&64))throw Fatal("METADATA_NOT_QUIESCENT");
  if(read(staging,deadline)!=0)throw Fatal("ORPHAN_STAGING_NOT_ADOPTED");
  write(command,info_latch,deadline);poll(deadline,[](auto v){return v&32;});
  Context c;
  for(unsigned i=0;i<16;++i){c.raw[i]=read(info_base+4*i,deadline,i==15);trace_.context[i]=c.raw[i];trace_.context_mask|=std::uint16_t(1u<<i);}
  auto u64=[&](unsigned i){return std::uint64_t(c.raw[i]) | (std::uint64_t(c.raw[i+1])<<32);};
  if(c.raw[0]!=0x49535149u || c.raw[1]!=0x00010010u || c.raw[12]!=7 || c.raw[13]!=32 || c.raw[14] || c.raw[15])throw Fatal("REGISTER_CONTEXT_SCHEMA_MISMATCH");
  c.flags=c.raw[2];c.faults=c.raw[3];c.generation=u64(4);c.last_cookie=u64(6);c.instance_nonce=u64(8);c.bus_epoch=u64(10);
  if(c.faults || (c.flags&4))throw Fatal("SNAPSHOT_COMMAND_FAULT");
  if((c.flags&~127u) || !c.generation || !c.bus_epoch || (c.flags&32) || (c.flags&2) || (c.flags&16) || !(c.flags&64) || bool(c.flags&8)!=bool(c.instance_nonce))throw Fatal("REGISTER_CONTEXT_INCONSISTENT");
  if(c.generation<=last_context_generation_)throw Fatal("REGISTER_CONTEXT_GENERATION_REPLAY");
  after(deadline);stage_cookie(c.generation,deadline);write(command,info_release,deadline);
  poll(deadline,[](auto v){return !(v&32);});last_context_generation_=c.generation;return c;
 }
 template<class F> auto operation(const char* phase,std::int64_t deadline,F f)->decltype(f()) {
  alive();if(active_)fail(Fatal("REENTRANT_REGISTER_ADAPTER"));active_=true;trace_.phase=phase;
  try {
   auto start=time();if(deadline>start && deadline-start>budget_us)throw Fatal("REGISTER_BUDGET_EXCEEDS_25MS");before(deadline);
   auto result=f();after(deadline);active_=false;return result;
  }catch(const Fatal& e){active_=false;fail(e);}catch(const std::exception& e){active_=false;fail(Fatal("REGISTER_CALLBACK_EXCEPTION",e.what()));}catch(...){active_=false;fail(Fatal("REGISTER_CALLBACK_EXCEPTION","non-standard exception"));}
 }
 void require_context(){if(!context_ || !expected_nonce_ || context_->instance_nonce!=expected_nonce_)throw Fatal("REGISTER_CONTEXT_NOT_OPENED");}
 void inspect_complete_bank() {
  // A transport may have received the full bank before Reader receives a word.
  // Only the backend's complete, associated, successful reply mask permits this.
  if(trace_.bank_mask==0xFFFFFFFFu && Snapshot::decode(trace_.bank).faulted())throw Fatal("TX_OBSERVATION_FAULT");
 }
 public:
 Adapter(Bus bus,Reader::Now now,Reader::Pause pause,Reader::Stop stop={}):bus_(std::move(bus)),now_(std::move(now)),pause_(std::move(pause)),stop_(std::move(stop)) {
  if(!bus_.read || !bus_.write || !now_ || !pause_)throw Fatal("MISSING_REGISTER_CALLBACK");
 }
 Adapter(const Adapter&)=delete;Adapter& operator=(const Adapter&)=delete;
 const Trace& trace()const{return trace_;}
 bool failed()const{return bool(first_);}
 Context inspect(std::int64_t deadline){return operation("INSPECT",deadline,[&]{auto c=context(deadline);context_=c;return c;});}
 Context open(std::uint64_t nonce,std::int64_t deadline) {
  return operation("OPEN",deadline,[&]{auto c=context(deadline);if(!nonce || c.instance_nonce!=nonce || !(c.flags&8))throw Fatal("REGISTER_INSTANCE_MISMATCH");context_=c;expected_nonce_=nonce;last_cookie_=c.last_cookie;return c;});
 }
 Context bind_instance(std::uint64_t nonce,std::int64_t deadline) {
  return operation("BIND",deadline,[&]{
   auto c=context(deadline);if(!nonce || (c.flags&8) || c.last_cookie)throw Fatal("REGISTER_BIND_REQUIRES_FRESH_UNBOUND_CONTEXT");
   write(nonce_lo,std::uint32_t(nonce),deadline);write(nonce_hi,std::uint32_t(nonce>>32),deadline);write(command,bind,deadline);
   poll(deadline,[](auto v){return (v&8) && !(v&16);});auto bound=context(deadline);
   if(bound.instance_nonce!=nonce || bound.bus_epoch!=c.bus_epoch)throw Fatal("REGISTER_BIND_ACK_MISMATCH");
   context_=bound;expected_nonce_=nonce;last_cookie_=bound.last_cookie;return bound;
  });
 }
 Port port() {
  try{alive();require_context();}catch(const Fatal& error){fail(error);}return {
   [&](std::int64_t d){return operation("STATUS",d,[&]{auto s=status(d);return PortStatus{bool(s&1),bool(s&2),bool(s&4)};});},
   [&](std::uint64_t cookie,std::int64_t d){operation("REQUEST",d,[&]{
    require_context();if(active_cookie_ || !cookie || cookie<=last_cookie_)throw Fatal("REGISTER_REQUEST_COOKIE_ORDER");
    next_word_=0;batch_valid_=false;trace_.bank_mask=0;trace_.bank={};trace_.batch_replies={};trace_.batch_returned=0;
    stage_cookie(cookie,d);write(command,snapshot,d);last_cookie_=cookie;active_cookie_=cookie;return 0;
   });},
   [&](unsigned index,std::int64_t d){return operation("WORD",d,[&]{
    require_context();if(!active_cookie_ || index!=next_word_ || index>=32)throw Fatal("REGISTER_WORD_ORDER");
    if(bus_.batch && index==0){
     before(d);++trace_.batches;auto replies=bus_.batch(bank_base,32,d);trace_.batch_returned=replies.size();
     bool invalid=false;for(unsigned i=0;i<std::min<std::size_t>(32,replies.size());++i){trace_.batch_replies[i]=replies[i];if(replies[i].offset==bank_base+4*i && replies[i].response==0){trace_.bank[i]=replies[i].value;trace_.bank_mask|=(std::uint32_t(1)<<i);}else invalid=true;}
     if(replies.size()!=32)throw Fatal("REGISTER_BATCH_SIZE");
     if(invalid)throw Fatal("REGISTER_BATCH_RESPONSE_ERROR");
     inspect_complete_bank();after(d);batch_valid_=true;
    }
    if(!batch_valid_){trace_.bank[index]=read(bank_base+4*index,d,index==31);trace_.bank_mask|=(std::uint32_t(1)<<index);if(index==31)inspect_complete_bank();}
    ++next_word_;return trace_.bank[index];
   });},
   [&](std::uint64_t cookie,std::int64_t d){operation("RELEASE",d,[&]{
    require_context();if(cookie!=active_cookie_ || next_word_!=32 || trace_.bank_mask!=0xFFFFFFFFu)throw Fatal("REGISTER_RELEASE_REQUIRES_FULL_BANK");
    auto s=Snapshot::decode(trace_.bank);if(s.faulted())throw Fatal("TX_OBSERVATION_FAULT");if(s.cookie!=cookie || s.instance_nonce!=expected_nonce_)throw Fatal("REGISTER_RELEASE_IDENTITY_MISMATCH");
    stage_cookie(cookie,d);write(command,release,d);active_cookie_=0;batch_valid_=false;return 0;
   });}
  };
 }
};
} // namespace helix_isac::isq1::registers
