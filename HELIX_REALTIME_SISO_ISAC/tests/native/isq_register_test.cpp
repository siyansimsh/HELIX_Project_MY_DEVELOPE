// Saved frontend RTL exports plus an explicit software register-transaction model.
#include "isq1_registers.hpp"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <sstream>
using namespace helix_isac::isq1;
namespace r=helix_isac::isq1::registers;
namespace fs=std::filesystem;
constexpr std::uint64_t tag=0x123456789abcdef0ull;
void check(bool b,const char* why){if(!b)throw std::runtime_error(why);}
template<class F> std::string rejected(F f){try{f();}catch(const Fatal& e){return e.code();}throw std::runtime_error("missing Fatal");}
template<std::size_t N> std::array<std::uint32_t,N> load(const fs::path& path){std::ifstream f(path);check(bool(f),"vector missing");std::array<std::uint32_t,N> v{};std::string line;for(auto& x:v){check(bool(std::getline(f,line))&&line.size()==8&&line.find_first_not_of("0123456789abcdefABCDEF")==std::string::npos,"bad word");x=std::uint32_t(std::stoul(line,nullptr,16));}check(!std::getline(f,line),"extra word");return v;}
template<class T> void words(std::ostream& o,const T& w){o<<'[';bool first=true;for(auto x:w){if(!first)o<<',';first=false;o<<x;}o<<']';}
std::string quoted(const std::string& s){std::ostringstream o;o<<'"';for(char c:s){if(c=='"'||c=='\\')o<<'\\';if(c=='\n')o<<"\\n";else o<<c;}o<<'"';return o.str();}
struct Model {
 std::array<std::uint32_t,16> page{};Words bank{};
 bool held=false,valid=false,bound=true,dirty=false,busy=false,rf_reset=true,fault=false,fixed=true;
 std::uint64_t cookie=0,nonce=tag,cs=0,ns=0;unsigned cm=0,nm=0,reads=0,writes=0,batches=0;
 int fail_write=-1,fail_info=-1,batch_bad=-1;bool wrong_tag=false,short_batch=false,late_fault=false,late_bank=false,never_info=false,never_bound=false;
 unsigned info_commands=0,bind_commands=0;
 std::int64_t time=0;std::function<void()> callback;
 explicit Model(const fs::path& root):page(load<16>(root/"register_context_after_reset.hex")),bank(load<32>(root/"register_new_epoch.hex")){cookie=std::uint64_t(page[6])|(std::uint64_t(page[7])<<32);}
 unsigned status()const{return ((!held&&!valid&&!busy&&bound&&!fault)?1:0)|(valid?2:0)|(fault?4:0)|(bound?8:0)|(busy?16:0)|(held?32:0)|((!valid&&!busy)?64:0);}
 r::Reply read(std::uint32_t a,std::int64_t){++reads;if(callback)callback();auto reply=r::Reply{a,0,0};
  if(a==r::id)reply.value=0x49535152;else if(a==r::version)reply.value=0x10000;else if(a==r::status_offset){reply.value=status();if(late_fault){reply.value|=4;time=25001;}}
  else if(a==r::staging)reply.value=dirty?1:0;
  else if(a>=r::info_base&&a<r::info_base+64){auto i=(a-r::info_base)/4;if(!held||int(i)==fail_info)reply.response=2;else reply.value=page[i];}
  else if(a>=r::bank_base&&a<r::bank_base+128){auto i=(a-r::bank_base)/4;if(!valid)reply.response=2;else reply.value=bank[i];if(i==31&&late_bank)time=25001;}
  else reply.response=2;
  return reply;
 }
 r::Reply write(std::uint32_t a,std::uint32_t d,std::uint8_t strobe,std::int64_t){++writes;if(callback)callback();if(int(writes)==fail_write)throw std::runtime_error("INJECTED_WRITE_ACK_FAILURE");check(strobe==15,"nonfull strobe");r::Reply reply{a,0,0};
  if(a==r::cookie_lo){cs=(cs&0xFFFFFFFF00000000ull)|d;cm|=1;}else if(a==r::cookie_hi){cs=(cs&0xFFFFFFFFull)|(std::uint64_t(d)<<32);cm|=2;}
  else if(a==r::nonce_lo){ns=(ns&0xFFFFFFFF00000000ull)|d;nm|=1;}else if(a==r::nonce_hi){ns=(ns&0xFFFFFFFFull)|(std::uint64_t(d)<<32);nm|=2;}
  else if(a==r::command){switch(d){
   case r::info_latch:++info_commands;if(held||cm||nm)reply.response=2;else{if(!fixed){++page[4];page[2]=status();page[6]=std::uint32_t(cookie);page[7]=std::uint32_t(cookie>>32);page[8]=std::uint32_t(nonce);page[9]=std::uint32_t(nonce>>32);}held=!never_info;}break;
   case r::info_release:if(!held||cm!=3||cs!=(std::uint64_t(page[4])|(std::uint64_t(page[5])<<32)))reply.response=2;else{held=false;cm=0;}break;
   case r::bind:++bind_commands;if(nm!=3||bound||!ns||!rf_reset){fault=true;reply.response=0;}else{bound=!never_bound;busy=never_bound;nonce=never_bound?0:ns;nm=0;}break;
   case r::snapshot:if(valid||held||cm!=3||cs<=cookie||!bound)reply.response=2;else{check(cs==(std::uint64_t(bank[8])|(std::uint64_t(bank[9])<<32)),"saved RTL cookie mismatch");cookie=cs;cm=0;valid=true;}break;
   case r::release:if(!valid||held||cm!=3||cs!=cookie)reply.response=2;else{valid=false;cm=0;}break;
   default:reply.response=2;
  }}else reply.response=2;return reply;
 }
 r::Bus bus(bool batch=false){r::Bus b;b.read=[&](auto a,auto d){return read(a,d);};b.write=[&](auto a,auto v,auto s,auto d){return write(a,v,s,d);};if(batch)b.batch=[&](auto a,unsigned n,auto d){++batches;std::vector<r::Reply> result;for(unsigned i=0;i<n;++i){auto v=read(a+4*i,d);if(int(i)==batch_bad){if(wrong_tag)v.offset+=4;else v.response=2;}result.push_back(v);}if(short_batch)result.pop_back();return result;};return b;}
 auto adapter(bool batch=false){return std::make_unique<r::Adapter>(bus(batch),[&]{return time;},[&](auto us){time+=us;});}
 unsigned calls()const{return reads+writes+batches;}
};
struct Test {std::string name,error;};std::vector<Test> tests;
template<class F> void test(std::string name,F f){try{f();tests.push_back({name,{}});std::cout<<"PASS "<<name<<'\n';}catch(const std::exception& e){tests.push_back({name,e.what()});std::cout<<"FAIL "<<name<<' '<<e.what()<<'\n';}}
std::array<std::uint32_t,16> actual_context{};std::vector<Words> actual_banks;
int main(int argc,char** argv){try{check(argc==3,"usage: register_test <rtl exports> <result>");const fs::path root=argv[1];
 for(bool bulk:{false,true})test(bulk?"rtl_exports_through_batched_adapter_and_reader":"rtl_exports_through_scalar_adapter_and_reader",[&]{
  Model m(root);auto a=m.adapter(bulk);auto c=a->open(tag,25000);actual_context=c.raw;check(c.last_cookie==0x100000001ull&&c.instance_nonce==tag&&c.bus_epoch==1,"coherent context identity");
  std::vector<Words> captured;Session s(tag,a->port(),[&]{return m.time;},[&](auto us){m.time+=us;},[&](const Receipt& rec){check(!rec.accepted,"early commit");captured.push_back(rec.attempts[0].words);},Reader::Stop{},c.last_cookie);
  s.establish();m.bank=load<32>(root/"register_armed.hex");s.arm();m.bank=load<32>(root/"register_frame.hex");s.reserve();s.wait_output_complete();check(s.completed()==1&&captured.size()==3&&!m.valid,"reader flow failed");
  if(bulk){check(m.batches==3,"batch count");actual_banks=captured;}else check(m.batches==0,"unexpected batching");
 });
 for(int i=0;i<16;++i)test("context_read_failure_"+std::to_string(i),[&,i]{Model m(root);m.fail_info=i;auto a=m.adapter();check(rejected([&]{a->open(tag,25000);})=="REGISTER_RESPONSE_ERROR","response failure lost");check(a->trace().context_mask==std::uint16_t((1u<<i)-1)&&m.held,"partial context released");auto n=m.calls();rejected([&]{a->open(tag,25000);});check(m.calls()==n,"retried failed context");});
 for(int n=1;n<=3;++n)test("snapshot_staging_failure_"+std::to_string(n),[&,n]{Model m(root);auto a=m.adapter();a->open(tag,25000);auto p=a->port();m.writes=0;m.fail_write=n;check(rejected([&]{p.request(0x100000002ull,25000);})=="REGISTER_CALLBACK_EXCEPTION","stage failure lost");check(!m.valid&&m.writes==unsigned(n),"snapshot command followed failed stage");});
 for(int n=1;n<=3;++n)test("release_staging_failure_"+std::to_string(n),[&,n]{Model m(root);auto a=m.adapter();a->open(tag,25000);auto p=a->port();p.request(0x100000002ull,25000);for(unsigned i=0;i<32;++i)(void)p.word(i,25000);m.writes=0;m.fail_write=n;rejected([&]{p.release(0x100000002ull,25000);});check(m.valid&&m.writes==unsigned(n),"release retried or bank cleared");});
 for(int n=1;n<=3;++n)test("next_request_stage_failure_clears_prior_trace_"+std::to_string(n),[&,n]{
  Model m(root);auto a=m.adapter(true);a->open(tag,25000);auto p=a->port();p.request(0x100000002ull,25000);for(unsigned i=0;i<32;++i)(void)p.word(i,25000);p.release(0x100000002ull,25000);
  check(a->trace().bank_mask==0xFFFFFFFFu&&a->trace().batch_returned==32,"prior batch absent");m.bank=load<32>(root/"register_armed.hex");m.writes=0;m.fail_write=n;
  check(rejected([&]{p.request(0x100000003ull,25000);})=="REGISTER_CALLBACK_EXCEPTION","stage failure changed");
  check(a->trace().bank_mask==0&&a->trace().batch_returned==0&&a->trace().bank==Words{}&&!m.valid&&m.writes==unsigned(n),"prior generation leaked into failed request evidence");
 });
 test("dirty_staging_cannot_be_adopted",[&]{Model m(root);m.dirty=true;auto a=m.adapter();check(rejected([&]{a->open(tag,25000);})=="ORPHAN_STAGING_NOT_ADOPTED"&&!m.writes,"dirty stage adopted");});
 test("orphan_context_cannot_be_adopted",[&]{Model m(root);m.held=true;auto a=m.adapter();check(rejected([&]{a->open(tag,25000);})=="ORPHAN_CONTEXT_NOT_ADOPTED"&&!m.writes,"orphan context released");});
 test("foreign_snapshot_cannot_be_adopted",[&]{Model m(root);m.valid=true;auto a=m.adapter();check(rejected([&]{a->open(tag,25000);})=="METADATA_NOT_QUIESCENT"&&!m.writes,"foreign snapshot adopted");});
 test("wrong_expected_instance_fails_before_request",[&]{Model m(root);auto a=m.adapter();check(rejected([&]{a->open(tag+1,25000);})=="REGISTER_INSTANCE_MISMATCH"&&!m.valid,"wrong identity accepted");});
 test("context_cookie_generation_mismatch_is_not_released",[&]{Model m(root);m.page[4]=0;auto a=m.adapter();check(rejected([&]{a->open(tag,25000);})=="REGISTER_CONTEXT_INCONSISTENT"&&m.held,"invalid context released");});
 test("late_status_fault_has_priority",[&]{Model m(root);m.late_fault=true;auto a=m.adapter();check(rejected([&]{a->open(tag,25000);})=="SNAPSHOT_COMMAND_FAULT","late hid command fault");});
 test("batch_wrong_size_preserves_partial_response_mask",[&]{Model m(root);m.short_batch=true;auto a=m.adapter(true);a->open(tag,25000);auto p=a->port();p.request(0x100000002ull,25000);check(rejected([&]{p.word(0,25000);})=="REGISTER_BATCH_SIZE"&&a->trace().bank_mask==0x7FFFFFFFu&&m.valid,"partial batch discarded or qualified");});
 for(bool wrong:{false,true})test(wrong?"batch_reply_association_mismatch":"batch_slverr_preserves_backend_mask",[&,wrong]{Model m(root);m.batch_bad=17;m.wrong_tag=wrong;auto a=m.adapter(true);a->open(tag,25000);auto p=a->port();p.request(0x100000002ull,25000);check(rejected([&]{p.word(0,25000);})=="REGISTER_BATCH_RESPONSE_ERROR"&&a->trace().bank_mask==(0xFFFFFFFFu^(1u<<17))&&m.valid,"batch failure data lost");});
 test("release_requires_all_words",[&]{Model m(root);auto a=m.adapter();a->open(tag,25000);auto p=a->port();p.request(0x100000002ull,25000);p.word(0,25000);check(rejected([&]{p.release(0x100000002ull,25000);})=="REGISTER_RELEASE_REQUIRES_FULL_BANK"&&m.valid,"partial bank released");});
 test("word_order_cannot_change_generation",[&]{Model m(root);auto a=m.adapter();a->open(tag,25000);auto p=a->port();p.request(0x100000002ull,25000);check(rejected([&]{p.word(1,25000);})=="REGISTER_WORD_ORDER","word reorder accepted");});
 test("explicit_binding_then_context_ack",[&]{Model m(root);m.fixed=false;m.bound=false;m.nonce=0;m.cookie=0;auto a=m.adapter();auto c=a->bind_instance(tag,25000);check(c.instance_nonce==tag&&(c.flags&8)&&m.bound,"bind ACK absent");});
 test("binding_rejected_when_rf_not_in_reset",[&]{Model m(root);m.fixed=false;m.bound=false;m.nonce=0;m.cookie=0;m.rf_reset=false;auto a=m.adapter();check(rejected([&]{a->bind_instance(tag,25000);})=="SNAPSHOT_COMMAND_FAULT"&&!m.bound,"active RF bind accepted");});
 test("reentry_poison_survives_caught_callback",[&]{Model m(root);auto a=m.adapter();m.callback=[&]{(void)rejected([&]{a->open(tag,25000);});};check(rejected([&]{a->open(tag,25000);})=="REENTRANT_REGISTER_ADAPTER"&&m.reads==1&&!m.writes,"continued after reentry");});
 test("port_requires_open_context",[&]{Model m(root);auto a=m.adapter();check(rejected([&]{(void)a->port();})=="REGISTER_CONTEXT_NOT_OPENED"&&!m.calls()&&a->failed(),"port used before open");});
 test("context_generation_replay_preserves_frozen_page",[&]{Model m(root);auto a=m.adapter();a->open(tag,25000);check(rejected([&]{a->open(tag,25000);})=="REGISTER_CONTEXT_GENERATION_REPLAY"&&m.held,"replayed context adopted or released");});
 for(bool bulk:{false,true})for(bool faulted:{false,true})test(std::string(bulk?"batch":"scalar")+(faulted?"_full_fault_precedes_late_reply":"_healthy_late_reply_is_rejected"),[&,bulk,faulted]{
  Model m(root);m.late_bank=true;if(faulted)m.bank[3]=1;auto a=m.adapter(bulk);auto c=a->open(tag,25000);
  Reader reader(a->port(),[&]{return m.time;},[&](auto us){m.time+=us;},Reader::Stop{},c.last_cookie);
  check(rejected([&]{reader.capture(c.last_cookie+1,25000,[](const auto&,auto){});})==(faulted?"TX_OBSERVATION_FAULT":"REGISTER_LATE_REPLY"),"full backend fault priority lost");
  check(a->trace().bank_mask==0xFFFFFFFFu&&reader.attempt().word_mask==(bulk?0:0x7FFFFFFFu)&&!reader.attempt().release_attempted&&m.valid,"backend/reader masks or release incorrect");
 });
 for(bool bind_wait:{false,true})for(bool frozen:{false,true})test(std::string(bind_wait?"bind":"info")+(frozen?"_missing_ack_frozen_clock_is_bounded":"_missing_ack_uses_one_deadline"),[&,bind_wait,frozen]{
  Model m(root);if(bind_wait){m.fixed=false;m.bound=false;m.nonce=0;m.cookie=0;m.never_bound=true;}else m.never_info=true;
  r::Adapter a(m.bus(),[&]{return m.time;},[&](auto us){if(!frozen)m.time+=us;});
  check(rejected([&]{if(bind_wait)(void)a.bind_instance(tag,25000);else (void)a.open(tag,25000);})==(frozen?"REGISTER_POLL_BOUND":"REGISTER_DEADLINE"),"missing ACK unbounded or budget renewed");
  check(m.info_commands==1&&m.bind_commands==unsigned(bind_wait)&&m.time==(frozen?0:25000),"command retried or time extended");auto n=m.calls();rejected([&]{a.open(tag,25000);});check(m.calls()==n,"I/O after missing ACK");
 });
 bool ok=true;std::ofstream out(argv[2]);out<<"{\"schema\":\"HELIX_ISQ1_REGISTER_CPP_V1\",\"cases\":[";
 for(std::size_t i=0;i<tests.size();++i){if(i)out<<',';auto& t=tests[i];ok=ok&&t.error.empty();out<<"{\"name\":"<<quoted(t.name)<<",\"status\":"<<quoted(t.error.empty()?"PASS":"FAILED")<<",\"error\":"<<quoted(t.error)<<'}';}
 out<<"],\"rtl_context\":";words(out,actual_context);out<<",\"rtl_banks\":[";for(std::size_t i=0;i<actual_banks.size();++i){if(i)out<<',';words(out,actual_banks[i]);}out<<"],\"status\":"<<quoted(ok?"PASS":"FAILED")<<",\"hardware_accessed\":false,\"rf_operations\":0}";out.close();return ok?0:1;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}}
