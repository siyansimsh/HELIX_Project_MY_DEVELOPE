#include "../host/p3_contract.hpp"
#include <cassert>
#include <iostream>
#include <map>
#include <memory>
struct Mock {
 std::map<uint32_t,uint32_t> regs{{0xB000C000,0},{0xB000C004,1},{0xB000B000,0x3890c8},{0xB000B004,0x26b66},
 {0xB0011040,0x80000000},{0xB0011044,0x80000000},{0xB0011048,0},{0xB001104c,3},{0xB0011050,0x80000000},{0xB0011054,0x80000000}};
 uint32_t status=0xd3000000;int64_t time=0;int reads=0,writes=0;bool lose=false,logfail=false;
 std::unique_ptr<p3::Guard> guard;
 Mock(){guard=std::make_unique<p3::Guard>([&](uint32_t a){++reads;if(lose)throw std::runtime_error("lost read");return a==p3::Guard::status_addr?status:regs[a];},
 [&](uint32_t a,uint32_t v){++writes;regs[a]=v;status=v?0xd3010000:0xd3000000;},[&](){return time;},[&](int64_t us){time+=us;},[&](const char*,uint32_t){if(logfail)throw std::runtime_error("save failure");});}
};
template<class F>void fails(F f){bool caught=false;try{f();}catch(...){caught=true;}assert(caught);}
int main(){int tests=0;
 {Mock m;m.guard->prepare({});m.guard->before_tx();m.status=0xd3011111;m.guard->wait_output_complete("PRIMING");m.guard->before_tx();m.status=0xd3012222;auto x=m.guard->receive_then_complete([]{return 97440;});assert(x==97440&&m.guard->completed()==2);fails([&]{m.guard->before_tx();});++tests;}
 for(int i=0;i<8;++i){Mock m;p3::Profile p;switch(i){case 0:p.tx_split=6;break;case 1:p.rx_split=6;break;case 2:p.bw=0;break;case 3:p.mod_order=4;break;case 4:p.n_re=144;break;case 5:p.rate=491;break;case 6:p.words=12000;break;case 7:p.rf_mhz=4901;break;}fails([&]{m.guard->prepare(p);});assert(m.reads==0&&m.writes==0);++tests;}
 {Mock m;m.regs[0xB001104c]=0;fails([&]{m.guard->prepare({});});assert(m.writes==0);++tests;}
 {Mock m;m.status=0;fails([&]{m.guard->prepare({});});assert(m.writes==0);++tests;}
 for(uint32_t flag:{1u<<21,1u<<20,1u<<19,1u<<18}){Mock m;m.guard->prepare({});m.guard->before_tx();m.status=0xd3010000|flag;fails([&]{m.guard->receive_then_complete([]{return 0;});});assert(m.guard->stopped());int n=m.reads;fails([&]{m.guard->before_tx();});assert(m.reads==n);++tests;}
 {Mock m;m.guard->prepare({});m.guard->before_tx();m.lose=true;fails([&]{m.guard->wait_output_complete("LOST");});assert(m.guard->stopped());++tests;}
 {Mock m;m.guard->prepare({});m.guard->before_tx();m.status=0xd3011111;auto x=m.guard->receive_then_complete([]{return 0;});assert(x==0&&!m.guard->stopped());++tests;}
 {Mock m;m.guard->prepare({});m.guard->before_tx();m.status=0xd3011111;fails([&]{m.guard->receive_then_complete([]()->int{throw std::runtime_error("capture exception");});});assert(m.guard->completed()==1);++tests;}
 {Mock m;m.guard->prepare({});m.guard->before_tx();fails([&]{m.guard->wait_output_complete("TIMEOUT");});assert(m.time==25000&&m.guard->stopped());++tests;}
 {Mock m;m.guard->prepare({});m.guard->before_tx();m.status=0xd3012222;fails([&]{m.guard->wait_output_complete("SKIP");});assert(m.guard->stopped());++tests;}
 {Mock m;m.guard->prepare({});m.logfail=true;fails([&]{m.guard->before_tx();});assert(m.guard->stopped());++tests;}
 std::cout<<"PASS "<<tests<<" Host guard cases; sockets=0 writes_to_hardware=0\n";
}
