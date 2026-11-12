// SYNTHETIC CONTROL MODEL. Does not model RTL, FIFO, DAC, RF or UDP.
#include "p3_finite_candidate.hpp"
#include <iostream>
#include <map>
#include <memory>
#include <vector>
using helix_isac_candidate_p3::Guard;
using helix_isac_candidate_p3::Fatal;
using helix_isac_candidate_p3::Profile;

void require(bool v,const char* why){if(!v)throw std::runtime_error(why);}
template<class F> std::string rejected(F f) {
 try {f();}catch(const std::exception& e){return e.what();}
 throw std::runtime_error("expected rejection");
}
struct Boundary {
 int64_t now=0;unsigned frames=0,completed_actions=0;bool armed=false,stall=false,late=false,read_error=false;
 uint32_t fault=0;unsigned skip=0;bool save_error=false,flush_error=false;
 std::map<uint32_t,uint32_t> regs{{0xB000C000,0},{0xB000C004,1},
  {0xB000B000,0x003890c8},{0xB000B004,0x00026b66},
  {0xB0011048,0},{0xB001104c,3},{0xB0011040,0x80000000},
  {0xB0011044,0x80000000},{0xB0011050,0x80000000},{0xB0011054,0x80000000}};
 uint32_t read(uint32_t addr) {
  if(addr==Guard::status_addr){
   if(read_error)throw std::runtime_error("INJECTED_READ_FAILURE");
   if(late)now+=26000;
   return 0xD3000000u | (armed?0x10000u:0u) | ((frames+skip)*0x1111u) | fault;
  }
  return regs.at(addr);
 }
 void write(uint32_t addr,uint32_t value) {
  require(addr==Guard::key_addr,"unexpected write address");
  regs[addr]=value;armed=value!=0;
 }
 auto guard(unsigned limit=2) {
  return std::make_unique<Guard>([&](uint32_t a){return read(a);},[&](uint32_t a,uint32_t v){write(a,v);},
   [&](){return now;},[&](int64_t us){now+=us;},[&](const char*,uint32_t){if(save_error)throw std::runtime_error("INJECTED_SAVE_FAILURE");},
   Guard::Trace{},[&](){if(flush_error)throw std::runtime_error("INJECTED_FLUSH_FAILURE");},limit);
 }
 void finish(){if(!stall){++frames;++completed_actions;}}
};

int main(){try{
 unsigned tests=0;
 // Default still accepts precisely the reviewed priming+measured pair.
 {Boundary b;auto g=b.guard();g->prepare(Profile{});
  for(int i=0;i<2;++i){g->before_tx();b.finish();g->wait_output_complete("DONE");}
  require(g->completed()==2,"default count");rejected([&](){g->before_tx();});++tests;}
 // A bounded candidate can count prime + 14 measured frames without wrap.
 {Boundary b;auto g=b.guard(15);g->prepare(Profile{});
  for(int i=0;i<15;++i){g->before_tx();b.finish();g->wait_output_complete("DONE");}
  require(g->completed()==15,"finite count");rejected([&](){g->before_tx();});
  require(b.frames==15 && g->stopped(),"16th frame must never reserve");++tests;}
 {Boundary b;rejected([&](){b.guard(16);});rejected([&](){b.guard(1);});++tests;}
 {Boundary b;auto g=b.guard(3);auto p=Profile{};p.mod_order=4;rejected([&](){g->prepare(p);});++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});g->before_tx();
  rejected([&](){g->before_tx();});require(b.frames==0,"pending double reserve");++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});g->before_tx();b.skip=2;
  auto reason=rejected([&](){g->wait_output_complete("SKIP");});
  require(reason=="P3_COUNTER_RESET_SKIP_OR_WRONG_TRANSACTION","skip reason");++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});g->before_tx();b.finish();g->wait_output_complete("DONE");
  g->before_tx();b.frames=0;rejected([&](){g->wait_output_complete("RESET");});++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});g->before_tx();b.fault=1u<<20;
  require(rejected([&](){g->wait_output_complete("STARVATION");})=="P3_TX_FAULT_STOP_CAMPAIGN","fault reason");
  rejected([&](){g->before_tx();});++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});g->before_tx();b.read_error=true;
  require(rejected([&](){g->wait_output_complete("READ");})=="INJECTED_READ_FAILURE","first read error");++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});g->before_tx();b.late=true;b.finish();
  require(rejected([&](){g->wait_output_complete("LATE");})=="P3_LATE_CONTROL_REPLY_STOP_CAMPAIGN","late reason");++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});g->before_tx();b.stall=true;
  require(rejected([&](){g->wait_output_complete("DEADLINE");})=="P3_COMPLETION_DEADLINE_STOP_CAMPAIGN","deadline reason");++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});g->before_tx();b.save_error=true;b.finish();
  require(rejected([&](){g->wait_output_complete("SAVE");})=="INJECTED_SAVE_FAILURE","save reason");++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});g->before_tx();b.read_error=true;b.flush_error=true;
  require(rejected([&](){g->wait_output_complete("FIRST");})=="INJECTED_READ_FAILURE","preserve first error over telemetry");++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});g->before_tx();b.finish();
  auto reason=rejected([&](){g->receive_then_complete([&]()->int{throw std::runtime_error("DATA_TIMEOUT");});});
  require(reason=="DATA_TIMEOUT" && g->completed()==1,"ordinary receive error still checks completion");++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});g->before_tx();b.fault=1u<<20;
  auto reason=rejected([&](){g->receive_then_complete([&]()->int{throw std::runtime_error("DATA_TIMEOUT");});});
  require(reason=="P3_TX_FAULT_STOP_CAMPAIGN","fatal must override ordinary receive timeout");++tests;}
 {Boundary b;auto g=b.guard(3);g->prepare(Profile{});
  rejected([&](){g->prepare(Profile{});});++tests;}
 std::cout<<tests<<"/"<<tests<<" SYNTHETIC_CONTROL_TESTS_PASS\n";
 return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
