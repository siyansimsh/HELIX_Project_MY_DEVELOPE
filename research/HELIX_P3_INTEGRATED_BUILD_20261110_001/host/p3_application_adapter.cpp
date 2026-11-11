// Compile-only integration adapter. There is deliberately no P3 live main.
// A future launcher must bind new BOOT/binary/session/campaign authority and
// treat P3_STOP.json as a campaign-wide stop, including on DATA timeout.
#define MP4_NO_MAIN
#include "/home/lab609/HELIX_Project_My_Develope/research/HELIX_E1_ATTENUATION_ENTRY_20261108_001/acquisition_001/source/mp4_runner.cpp"
#include "p3_contract.hpp"
namespace p3_application {
using campaign_a::require;
struct Hardware : bracketed::ApplicationHardware {
 using bracketed::ApplicationHardware::ApplicationHardware;
 std::unique_ptr<p3::Guard> guard;
 unsigned read_ordinal=0;
 template<class Fn> auto guarded(Fn fn)->decltype(fn()) {
  try{return fn();}
  catch(const std::exception& e) {
   auto path=record.result_dir.parent_path()/"P3_STOP.json";
   if(!fs::exists(path)) {
    campaign_a::Json stop;stop.put("contract","P3_CAMPAIGN_FATAL_STOP");
    stop.put("reason",e.what());stop.put("retry_authorized",false);
    campaign_a::exclusive_text(path,campaign_a::json_text(stop));
   }
   throw;
  }
 }
 void preflight() {
  // Validate software profile before inherited initialization touches hardware.
  require(cfg.tx_split==4 && cfg.rx_split==4 && cfg.mod_order==2 && cfg.n_re==145 &&
          cfg.code_rate_x1024==490 && cfg.bandwidth_mode==1 && cfg.rf_center_mhz==4900 && tx.size()==48720 && measured.size()==48720,
          "P3_UNSUPPORTED_SOFTWARE_PROFILE");
  bracketed::ApplicationHardware::preflight();
  guard=std::make_unique<p3::Guard>(
   [&](uint32_t a){return radio->control->read_register(a);},
   [&](uint32_t a,uint32_t v){require(a==p3::Guard::key_addr,"P3_WRITE_ADDRESS");radio->control->p3_write_arm(v);},
   [&](){return monotonic_timestamp_ns()/1000;},
   [&](int64_t us){std::this_thread::sleep_for(std::chrono::microseconds(us));},
   [&](const char* phase,uint32_t raw){
    campaign_a::Json row;row.put("phase",phase);row.put("raw",raw);
    row.put("monotonic_ns",monotonic_timestamp_ns());row.put("ordinal",read_ordinal);
    auto path=record.result_dir.parent_path()/("p3_status_"+std::to_string(read_ordinal++)+".json");
    campaign_a::exclusive_text(path,campaign_a::json_text(row));
   });
  guarded([&](){guard->prepare(p3::Profile{});});
 }
 void transmit(int index) {
  guarded([&](){guard->before_tx();bracketed::ApplicationHardware::transmit(index);});
 }
 void wait_priming_completion_barrier() {
  guarded([&](){bracketed::ApplicationHardware::wait_priming_completion_barrier();
               guard->wait_output_complete("PRIMING_OUTPUT_COMPLETE_BEFORE_RX_ENABLE");});
 }
 campaign_a::Capture receive_and_preserve(int index) {
  // An ordinary receive exception retains its original classification if the
  // output contract completed. A P3/control/save failure is fatal campaign-wide.
  try {
   return guard->receive_then_complete([&](){return bracketed::ApplicationHardware::receive_and_preserve(index);});
  } catch(...) {
   if(guard->stopped())guarded([&]()->campaign_a::Capture{throw;});
   throw;
  }
 }
};
}
// Force compile-time checking of the actual inherited acquisition ordering.
template void campaign_a::acquire<p3_application::Hardware>(p3_application::Hardware&,campaign_a::Ledger&);
