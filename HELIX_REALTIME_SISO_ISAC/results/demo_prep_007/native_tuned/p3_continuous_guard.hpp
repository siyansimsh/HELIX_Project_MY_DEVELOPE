#pragma once
// Offline-qualified adapter contract. No sockets or automatic reset/retry here.
#include <cstdint>
#include <exception>
#include <functional>
#include <stdexcept>
#include <string>
#include <optional>
namespace helix_isac_p3_continuous {
struct Profile {int tx_split=4,rx_split=4,bw=1,mod_order=2,n_re=145,rate=490,words=12180; double rf_mhz=4900;};
class Fatal: public std::runtime_error {public:using std::runtime_error::runtime_error;};
class Guard {
 public:
 using Read=std::function<uint32_t(uint32_t)>;
 using Write=std::function<void(uint32_t,uint32_t)>;
 using Now=std::function<int64_t()>;
 using Pause=std::function<void(int64_t)>;
 using Record=std::function<void(const char*,uint32_t)>;
 // Optional instrumentation; the original acceptance clock and 25 ms stay intact.
 using Trace=std::function<void(const char*,const char*,int64_t,int64_t,uint32_t)>;
 using Flush=std::function<void()>;
 static constexpr uint32_t key_addr=0xB000C008,status_addr=0xB000C00C,key=0x50330001;
 private:
 Read read;Write write;Now now;Pause pause;Record record;
 Trace trace;Flush flush;bool poll_active=false;int64_t deadline_us=-1;
 void event(const char* name,const char* phase,int64_t control_us=-1,uint32_t raw=0) {
  if(poll_active && trace)trace(name,phase,control_us,deadline_us,raw);
 }
 bool stopped_=false,armed=false,pending=false;unsigned done=0; unsigned max_tx_;
 [[noreturn]] void fail(const char* why){stopped_=true;throw Fatal(why);}
 uint32_t status(const char* phase) {
  if(stopped_)throw Fatal("P3_CAMPAIGN_ALREADY_STOPPED");
  try {
   event("READ_BEGIN",phase);
   auto v=read(status_addr);
   event("READ_RETURN",phase,-1,v);
   event("RECORD_BEGIN",phase,-1,v);
   record(phase,v);
   event("RECORD_RETURN",phase,-1,v);
   if((v>>24)!=0xD3)fail("P3_INTERFACE_SIGNATURE_MISMATCH"); // not a BOOT identity proof
   if(v&0x00fc0000)fail("P3_TX_FAULT_STOP_CAMPAIGN");
   return v;
  }catch(...){stopped_=true;event("STATUS_ERROR",phase);throw;}
 }
 void expect_reg(uint32_t a,uint32_t v){if(read(a)!=v)fail("P3_CONFIGURATION_READBACK_MISMATCH");}
 template<class Predicate> void poll(const char* phase,Predicate ready) {
  auto start=now();
  deadline_us=start+25000;poll_active=true;
  std::exception_ptr error;
  try {
   event("POLL_START",phase,start);
   for(;;) {
    const auto before=now();
    event("PRE_READ_DEADLINE_CHECK",phase,before);
    if(before-start>=25000)fail("P3_COMPLETION_DEADLINE_STOP_CAMPAIGN");
    auto v=status(phase);
    const auto after=now();
    event("POST_SAVE_DEADLINE_CHECK",phase,after,v);
    if(after-start>25000)fail("P3_LATE_CONTROL_REPLY_STOP_CAMPAIGN");
    if(ready(v)){event("QUALIFIED_ACCEPT",phase,after,v);break;}
    event("NOT_COMPLETE",phase,after,v);
    pause(100); // unchanged original pacing; never resets start/deadline
   }
  }catch(...) {
   error=std::current_exception();stopped_=true;event("POLL_ERROR",phase);
  }
  poll_active=false;
  // Extra telemetry is saved AFTER the original decision and BEFORE returning.
  // No disk writes for telemetry inside the timed loop. No next TX on save error.
  try {if(flush)flush();}
  catch(...) {stopped_=true;if(!error)throw;}
  if(error)std::rethrow_exception(error); // preserve the first original failure
 }
 public:
 Guard(Read r,Write w,Now n,Pause p,Record log,Trace t={},Flush f={},unsigned max_tx=2):read(r),write(w),now(n),pause(p),record(log),trace(t),flush(f),max_tx_(max_tx){if(max_tx_<2||max_tx_>200001)fail("P3_CONTINUOUS_TX_BUDGET_REJECTED");}
 void update_limit(unsigned bound) { if(bound<max_tx_) fail("LEASE_BUDGET_REGRESSION"); max_tx_=bound; }
 bool stopped()const{return stopped_;}
 unsigned completed()const{return done;}
 void prepare(const Profile& p) {
  try {
   if(stopped_||armed||pending)fail("P3_PREPARE_REUSE_FORBIDDEN");
   if(p.tx_split!=4||p.rx_split!=4||p.bw!=1||p.mod_order!=2||p.n_re!=145||p.rate!=490||p.words!=12180||p.rf_mhz!=4900)
    fail("P3_UNSUPPORTED_PROFILE");
   status("POST_CONFIG_INTERFACE_CHECK");
   expect_reg(0xB000C000,0);expect_reg(0xB000C004,1);
   expect_reg(0xB000B000,0x003890c8);expect_reg(0xB000B004,0x00026b66);
   // TX AXIS switch MI2<-SI0 and MI3<-SI3; other four MI ports disabled.
   expect_reg(0xB0011048,0);expect_reg(0xB001104c,3);
   for(auto a:{0xB0011040u,0xB0011044u,0xB0011050u,0xB0011054u})
    if(!(read(a)&0x80000000u))fail("P3_UNSUPPORTED_TX_ROUTE");
   write(key_addr,0);expect_reg(key_addr,0);
   poll("DISARMED_ZERO_BASELINE",[&](uint32_t v){return (v&0x0003ffff)==0;});
   write(key_addr,key);expect_reg(key_addr,key);
   poll("ARMED_ZERO_BASELINE",[&](uint32_t v){return (v&0x0003ffff)==0x10000;});
   armed=true;
  }catch(...){stopped_=true;throw;}
 }
 void before_tx() {
  if(stopped_||!armed||pending||done>=max_tx_)fail("P3_TX_ORDER_OR_BUDGET_REJECTED");
  auto v=status("BEFORE_TX");
  if((v&0x3ffff)!=(0x10000u|(done&15u)*0x1111u))fail("P3_NOT_IDLE_AT_EXPECTED_EPOCH");
  pending=true;
 }
 void wait_output_complete(const char* phase) {
  if(stopped_||!armed||!pending)fail("P3_WAIT_WITHOUT_RESERVED_TX");
  try {
   auto target=done+1;
   poll(phase,[&](uint32_t v){
    for(unsigned shift:{0,4,8,12}) {auto n=(v>>shift)&15;
      if(n!=(done&15u)&&n!=(target&15u))fail("P3_COUNTER_RESET_SKIP_OR_WRONG_TRANSACTION");}
    return (v&0x3ffff)==(0x10000u|(target&15u)*0x1111u);
   });
   done=target;pending=false;
  }catch(...){stopped_=true;throw;}
 }
#include "burst_guard.inc"
 // Call on normal return, DATA timeout and receive exception, before disableRX.
 // Fatal always takes precedence over ordinary capture status. No next TX.
 template<class Receive> auto receive_then_complete(Receive receive) -> decltype(receive()) {
  std::optional<decltype(receive())> result;
  try {result.emplace(receive());}
  catch(const Fatal&){throw;}
  catch(...) {auto receive_error=std::current_exception();wait_output_complete("POST_RECEIVE_EXCEPTION_OUTPUT_COMPLETE");std::rethrow_exception(receive_error);}
  wait_output_complete("POST_RECEIVE_OUTPUT_COMPLETE");
  return *result;
 }
};
}
