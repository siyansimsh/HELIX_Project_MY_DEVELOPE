#pragma once
// Offline-qualified adapter contract. No sockets or automatic reset/retry here.
#include <cstdint>
#include <exception>
#include <functional>
#include <stdexcept>
#include <string>
#include <optional>
namespace p3 {
struct Profile {int tx_split=4,rx_split=4,bw=1,mod_order=2,n_re=145,rate=490,words=12180; double rf_mhz=4900;};
class Fatal: public std::runtime_error {public:using std::runtime_error::runtime_error;};
class Guard {
 public:
 using Read=std::function<uint32_t(uint32_t)>;
 using Write=std::function<void(uint32_t,uint32_t)>;
 using Now=std::function<int64_t()>;
 using Pause=std::function<void(int64_t)>;
 using Record=std::function<void(const char*,uint32_t)>;
 static constexpr uint32_t key_addr=0xB000C008,status_addr=0xB000C00C,key=0x50330001;
 private:
 Read read;Write write;Now now;Pause pause;Record record;
 bool stopped_=false,armed=false,pending=false;unsigned done=0;
 [[noreturn]] void fail(const char* why){stopped_=true;throw Fatal(why);}
 uint32_t status(const char* phase) {
  if(stopped_)throw Fatal("P3_CAMPAIGN_ALREADY_STOPPED");
  try {
   auto v=read(status_addr);record(phase,v);
   if((v>>24)!=0xD3)fail("P3_INTERFACE_SIGNATURE_MISMATCH"); // not a BOOT identity proof
   if(v&0x00fc0000)fail("P3_TX_FAULT_STOP_CAMPAIGN");
   return v;
  }catch(...){stopped_=true;throw;}
 }
 void expect_reg(uint32_t a,uint32_t v){if(read(a)!=v)fail("P3_CONFIGURATION_READBACK_MISMATCH");}
 template<class Predicate> void poll(const char* phase,Predicate ready) {
  auto start=now();
  for(;;) {
   if(now()-start>=25000)fail("P3_COMPLETION_DEADLINE_STOP_CAMPAIGN");
   auto v=status(phase);
   if(now()-start>25000)fail("P3_LATE_CONTROL_REPLY_STOP_CAMPAIGN");
   if(ready(v))return;
   pause(100); // only pacing between condition reads, outside data datagrams
  }
 }
 public:
 Guard(Read r,Write w,Now n,Pause p,Record log):read(r),write(w),now(n),pause(p),record(log){}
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
  if(stopped_||!armed||pending||done>=2)fail("P3_TX_ORDER_OR_BUDGET_REJECTED");
  auto v=status("BEFORE_TX");
  if((v&0x3ffff)!=(0x10000u|done*0x1111u))fail("P3_NOT_IDLE_AT_EXPECTED_EPOCH");
  pending=true;
 }
 void wait_output_complete(const char* phase) {
  if(stopped_||!armed||!pending)fail("P3_WAIT_WITHOUT_RESERVED_TX");
  try {
   auto target=done+1;
   poll(phase,[&](uint32_t v){
    for(unsigned shift:{0,4,8,12}) {auto n=(v>>shift)&15;
      if(n<done||n>target)fail("P3_COUNTER_RESET_SKIP_OR_WRONG_TRANSACTION");}
    return (v&0x3ffff)==(0x10000u|target*0x1111u);
   });
   done=target;pending=false;
  }catch(...){stopped_=true;throw;}
 }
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
