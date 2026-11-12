// Compiled Host test: synthetic callback port plus pinned saved XSim banks.
// No sockets, board device, register addresses, RF commands or automatic retry.
#include "isq1.hpp"
#include <cerrno>
#include <chrono>
#include <filesystem>
#include <fcntl.h>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <sstream>
#include <thread>
#include <unistd.h>
namespace fs=std::filesystem;
using namespace helix_isac::isq1;
constexpr std::uint64_t nonce=0x123456789abcdef0ull;
void require(bool ok,const std::string& why){if(!ok)throw std::runtime_error(why);}
std::string quote(const std::string& s){std::ostringstream o;o<<'"';for(unsigned char c:s){if(c=='"'||c=='\\')o<<'\\'<<c;else if(c<32)o<<"\\u"<<std::hex<<std::setw(4)<<std::setfill('0')<<unsigned(c)<<std::dec;else o<<c;}o<<'"';return o.str();}
std::string hex64(std::uint64_t n){std::ostringstream s;s<<std::hex<<std::setw(16)<<std::setfill('0')<<n;return s.str();}
template<class F> std::string rejected(F f){try{f();}catch(const Fatal& e){return e.code();}throw std::runtime_error("expected Fatal");}
Words load_bank(const fs::path& path){
 std::ifstream f(path);require(bool(f),"open vector "+path.string());Words w{};std::string line;
 for(auto& value:w){require(bool(std::getline(f,line)) && line.size()==8 && line.find_first_not_of("0123456789abcdefABCDEF")==std::string::npos,"exact eight-digit vector word");value=static_cast<std::uint32_t>(std::stoul(line,nullptr,16));}
 require(!std::getline(f,line),"extra vector words");return w;
}
void set64(Words& w,unsigned i,std::uint64_t n){w[i]=std::uint32_t(n);w[i+1]=std::uint32_t(n>>32);}
Words model_bank(std::array<std::uint64_t,4> count={},std::uint32_t flags=11,std::uint64_t epoch=1){
 Words w{};w[0]=0x49535131;w[1]=0x10020;w[2]=flags;set64(w,4,nonce);set64(w,6,epoch);set64(w,8,1);set64(w,10,100);w[20]=0xD3000000|((flags&8)?0x10000:0)|((flags&4)?0x20000:0);w[21]=15;w[22]=1;
 for(unsigned i=0;i<4;++i){set64(w,12+2*i,count[i]);w[20]|=std::uint32_t(count[i]&15)<<(12-4*i);}return w;
}
std::string json_receipt(const Receipt& r){
 std::ostringstream o;o<<"{\"operation\":"<<quote(r.operation)<<",\"decision\":"<<quote(r.decision)<<",\"first_error\":"<<quote(r.first_error)<<",\"secondary_error\":"<<quote(r.secondary_error)
 <<",\"deadline_us\":"<<r.deadline_us<<",\"accepted\":"<<(r.accepted?"true":"false")<<",\"durable_candidate_saved\":"<<(r.durable_candidate_saved?"true":"false")<<",\"attempts\":[";
 for(std::size_t i=0;i<r.attempts.size();++i){if(i)o<<',';const auto& a=r.attempts[i];o<<"{\"cookie\":"<<quote(hex64(a.cookie))<<",\"phase\":"<<quote(a.phase)<<",\"error\":"<<quote(a.error)<<",\"word_mask\":"<<a.word_mask<<",\"words\":[";
  for(unsigned j=0;j<32;++j){if(j)o<<',';o<<a.words[j];}o<<"],\"started_us\":"<<a.started_us<<",\"ended_us\":"<<(a.end_observed?std::to_string(a.ended_us):"null")<<",\"deadline_us\":"<<a.deadline_us<<",\"status_reads\":"<<a.status_reads
  <<",\"request_attempted\":"<<(a.request_attempted?"true":"false")<<",\"request_returned\":"<<(a.request_returned?"true":"false")
  <<",\"bank_observed\":"<<(a.bank_observed?"true":"false")<<",\"validated\":"<<(a.validated?"true":"false")
  <<",\"release_attempted\":"<<(a.release_attempted?"true":"false")<<",\"release_returned\":"<<(a.release_returned?"true":"false")<<",\"release_confirmed\":"<<(a.release_confirmed?"true":"false")
  <<",\"last_status\":{\"ready\":"<<(a.last_status.latch_ready?"true":"false")<<",\"valid\":"<<(a.last_status.bank_valid?"true":"false")<<",\"command_fault\":"<<(a.last_status.command_fault?"true":"false")<<"}}";
 }o<<"]}";return o.str();
}
struct Fd {int n;explicit Fd(int value):n(value){if(n<0)throw std::runtime_error("open errno="+std::to_string(errno));}~Fd(){if(n>=0)::close(n);}Fd(const Fd&)=delete;};
void persist_once(const fs::path& path,const std::string& data){
 const auto temporary=path.string()+".pending";Fd fd(::open(temporary.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600));std::size_t offset=0;
 while(offset<data.size()){auto count=::write(fd.n,data.data()+offset,data.size()-offset);if(count<0 && errno==EINTR)continue;if(count<=0)throw std::runtime_error("candidate write failed");offset+=std::size_t(count);}
 if(::fsync(fd.n))throw std::runtime_error("candidate fsync failed");
 if(::link(temporary.c_str(),path.c_str()))throw std::runtime_error("candidate immutable publish failed");
 if(::unlink(temporary.c_str()))throw std::runtime_error("candidate temporary unlink failed");
 Fd directory(::open(path.parent_path().c_str(),O_RDONLY|O_DIRECTORY|O_CLOEXEC));if(::fsync(directory.n))throw std::runtime_error("candidate directory fsync failed");
}

struct Boundary {
 Words raw=model_bank();std::int64_t time=0;
 unsigned requests=0,releases=0,reads=0,status_calls=0;
 int fail_word=-1,fail_status=-1;
 bool held=false,rewrite_cookie=true,never_ready=false,never_bank=false,hold_release=false,command_fault=false;
 bool fail_request=false,request_lands=false,fail_release=false,release_lands=false,lost_bank=false,stop=false;
 std::function<void(const char*,unsigned)> hook;
 void clear_counts(){requests=releases=reads=status_calls=0;}
 void event(const char* name,unsigned i){if(hook)hook(name,i);}
 Port port(){return {
  [&](std::int64_t){event("status",++status_calls);if(int(status_calls)==fail_status)throw std::runtime_error("INJECTED_STATUS_FAILURE");
   if(lost_bank && reads==32)held=false;
   return PortStatus{!held && !never_ready && !(never_bank && requests),held,command_fault};},
  [&](std::uint64_t cookie,std::int64_t){event("request",++requests);if(fail_request&&!request_lands)throw std::runtime_error("INJECTED_REQUEST_FAILURE");
   require(!held,"model bank already held");held=!never_bank;if(rewrite_cookie){set64(raw,8,cookie);set64(raw,10,100+cookie);}if(fail_request)throw std::runtime_error("INJECTED_REQUEST_FAILURE");},
  [&](unsigned i,std::int64_t){++reads;event("word",i);if(int(i)==fail_word)throw std::runtime_error("INJECTED_WORD_"+std::to_string(i));return raw.at(i);},
  [&](std::uint64_t cookie,std::int64_t){event("release",++releases);require(cookie==(std::uint64_t(raw[8])|(std::uint64_t(raw[9])<<32)),"release cookie mismatch");
   if(fail_release&&!release_lands)throw std::runtime_error("INJECTED_RELEASE_FAILURE");
   if(!hold_release)held=false;
   if(fail_release)throw std::runtime_error("INJECTED_RELEASE_FAILURE");}
 };}
 unsigned callbacks()const{return requests+releases+reads+status_calls;}
};
std::optional<Receipt> current_case_receipt;
unsigned saved_completed=0,saved_flushes=0,saved_requests=0,saved_releases=0;
struct Rig {
 Boundary b;unsigned flushes=0;bool persist_fail=false,freeze_clock=false;std::int64_t pause_jitter=0;std::function<void(const Receipt&)> on_flush;
 std::unique_ptr<Session> s;
 Rig(){s=std::make_unique<Session>(nonce,b.port(),[&]{return b.time;},[&](auto us){if(!freeze_clock)b.time+=us+pause_jitter;},[&](const Receipt& r){++flushes;require(!r.accepted,"flush must precede acceptance");if(on_flush)on_flush(r);if(persist_fail)throw std::runtime_error("INJECTED_PERSIST_FAILURE");},[&]{return b.stop;});}
 void pending(){b.raw=model_bank({},3);s->establish();b.raw=model_bank();s->arm();s->reserve();b.raw=model_bank({1,1,1,1});b.clear_counts();}
 void stopped_no_retry(const std::string& code){const auto calls=b.callbacks();require(s->failed(),"owner not failed");require(rejected([&]{s->reserve();})==code,"first error changed");require(rejected([&]{s->wait_output_complete();})==code,"failure resumed");require(b.callbacks()==calls,"I/O after failure");require(!s->receipt().accepted,"failed candidate accepted");current_case_receipt=s->receipt();}
};
struct CaseResult {std::string name,error;std::optional<Receipt> receipt;};
std::vector<CaseResult> cases;
template<class F> void test(const std::string& name,F f){current_case_receipt.reset();try{f();cases.push_back({name,{},current_case_receipt});std::cout<<"PASS "<<name<<'\n';}catch(const std::exception& e){cases.push_back({name,e.what(),current_case_receipt});std::cout<<"FAIL "<<name<<' '<<e.what()<<'\n';}}

int main(int argc,char** argv){try {
 require(argc==4 || argc==5,"usage: isq1_test <saved-banks> <result.json> <candidate-dir> [standby-stop-path]");
 const fs::path vectors=argv[1],result_path=argv[2],candidate_dir=argv[3];
 test("saved_xsim_20_frames_with_real_candidate_file_and_directory_fsync",[&]{
  Boundary b;b.rewrite_cookie=false;unsigned files=0;
  auto now=[](){return std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();};
  Session session(nonce,b.port(),now,[](auto us){std::this_thread::sleep_for(std::chrono::microseconds(us));},[&](const Receipt& r){require(!r.accepted,"premature commit");std::ostringstream name;name<<"CANDIDATE_"<<std::setw(3)<<std::setfill('0')<<files++<<".json";persist_once(candidate_dir/name.str(),json_receipt(r));});
  b.raw=load_bank(vectors/"baseline.hex");session.establish();b.raw=load_bank(vectors/"armed.hex");session.arm();
  for(unsigned i=1;i<=20;++i){std::ostringstream name;name<<"frame_"<<std::setw(2)<<std::setfill('0')<<i<<".hex";b.raw=load_bank(vectors/name.str());auto token=session.reserve();require(token[2]==i,"transaction skip");session.wait_output_complete();require(session.completed()==i && session.receipt().accepted && session.receipt().durable_candidate_saved,"not committed after persistence");}
  session.reserve();b.raw=load_bank(vectors/"valid_hole_fault.hex");require(rejected([&]{session.wait_output_complete();})=="TX_OBSERVATION_FAULT","saved XSim valid-hole fault lost");
  require(session.completed()==20 && b.held && files==23 && b.requests==23 && b.releases==22,"saved stream denominator/release");
  saved_completed=unsigned(session.completed());saved_flushes=files;saved_requests=b.requests;saved_releases=b.releases;
 });
 for(int i=0;i<32;++i)test("read_failure_word_"+std::to_string(i),[i]{
  Rig r;r.pending();r.b.fail_word=i;const auto code=rejected([&]{r.s->wait_output_complete();});
  require(code=="READ_WORD_EXCEPTION","wrong read failure reason");const auto& a=r.s->receipt().attempts.at(0);
  require(a.word_mask==(i?((std::uint32_t(1)<<i)-1):0) && r.b.reads==unsigned(i+1) && r.b.requests==1 && r.b.releases==0 && r.b.held,"partial bank mutated/retried/released");r.stopped_no_retry(code);
 });
 for(int i=1;i<=4;++i)test("status_failure_phase_"+std::to_string(i),[i]{Rig r;r.pending();r.b.fail_status=i;auto code=rejected([&]{r.s->wait_output_complete();});require(code.find("_EXCEPTION")!=std::string::npos,"status exception lost");r.stopped_no_retry(code);});
 for(bool land:{false,true})test(std::string("request_exception_")+(land?"landed":"not_landed"),[land]{Rig r;r.pending();r.b.fail_request=true;r.b.request_lands=land;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="REQUEST_EXCEPTION" && r.b.requests==1 && r.b.releases==0,"request retry");require(!r.s->receipt().attempts[0].request_returned,"request falsely confirmed");r.stopped_no_retry(code);});
 for(bool land:{false,true})test(std::string("release_exception_")+(land?"landed":"not_landed"),[land]{Rig r;r.pending();r.b.fail_release=true;r.b.release_lands=land;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="RELEASE_EXCEPTION" && r.b.releases==1 && r.b.status_calls==3 && r.s->completed()==0,"release retried/accepted");r.stopped_no_retry(code);});
 test("ready_deadline_no_request",[]{Rig r;r.pending();r.b.never_ready=true;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="SNAPSHOT_DEADLINE" && !r.b.requests && r.b.time==budget_us,"ready wait not bounded");r.stopped_no_retry(code);});
 test("response_deadline_one_request",[]{Rig r;r.pending();r.b.never_bank=true;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="SNAPSHOT_DEADLINE" && r.b.requests==1 && !r.b.reads && !r.b.releases,"response was retried");r.stopped_no_retry(code);});
 test("release_ack_deadline_not_complete",[]{Rig r;r.pending();r.b.hold_release=true;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="SNAPSHOT_DEADLINE" && r.b.releases==1 && r.s->completed()==0,"release ack invented");r.stopped_no_retry(code);});
 test("fault_precedes_late_final_word_and_wrong_cookie",[]{Rig r;r.pending();r.b.rewrite_cookie=false;r.b.raw[3]=1;r.b.hook=[&](const char* p,unsigned i){if(std::string(p)=="word" && i==31)r.b.time=budget_us+1;};auto code=rejected([&]{r.s->wait_output_complete();});require(code=="TX_OBSERVATION_FAULT" && !r.b.releases,"fault priority lost");r.stopped_no_retry(code);});
 test("command_fault_precedes_late_status",[]{Rig r;r.pending();r.b.hook=[&](const char* p,unsigned i){if(std::string(p)=="status" && i==2){r.b.command_fault=true;r.b.time=budget_us+1;}};require(rejected([&]{r.s->wait_output_complete();})=="SNAPSHOT_COMMAND_FAULT","late replaced fault");});
 test("wrong_cookie_keeps_bank",[]{Rig r;r.pending();r.b.rewrite_cookie=false;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="STALE_OR_WRONG_REQUEST_COOKIE" && !r.b.releases && r.b.held,"foreign bank released");r.stopped_no_retry(code);});
 test("wrong_epoch_is_validated_before_release",[]{Rig r;r.pending();set64(r.b.raw,6,2);auto code=rejected([&]{r.s->wait_output_complete();});require(code=="RESET_EPOCH_CHANGED" && !r.b.releases,"epoch mismatch released");r.stopped_no_retry(code);});
 test("orphan_bank_is_never_adopted",[]{Rig r;r.pending();r.b.held=true;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="ORPHAN_BANK_NOT_ADOPTED" && !r.b.requests && !r.b.releases,"adopted orphan");});
 test("bank_lost_after_full_read",[]{Rig r;r.pending();r.b.lost_bank=true;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="SNAPSHOT_BANK_LOST" && !r.b.releases && r.s->completed()==0,"lost bank accepted");});
 test("late_release_ack_retains_observed_clear_without_accepting",[]{Rig r;r.pending();r.b.hook=[&](const char* p,unsigned i){if(std::string(p)=="status" && i==4)r.b.time=budget_us+1;};auto code=rejected([&]{r.s->wait_output_complete();});require(code=="LATE_CONTROL_REPLY" && r.s->receipt().attempts[0].release_confirmed && r.s->completed()==0,"late ack mishandled");});
 test("exact_deadline_release_ack_can_qualify",[]{Rig r;r.pending();r.b.hook=[&](const char* p,unsigned i){if(std::string(p)=="status" && i==4)r.b.time=budget_us;};r.s->wait_output_complete();require(r.s->completed()==1,"boundary ack rejected");});
 test("deadline_is_shared_across_partial_snapshots",[]{Rig r;r.pending();r.b.raw=model_bank({1,0,0,0},15);auto code=rejected([&]{r.s->wait_output_complete();});require(code=="SNAPSHOT_DEADLINE" && r.b.time==budget_us && r.b.requests<=250 && r.s->completed()==0,"deadline reset per snapshot");});
 test("frozen_host_clock_still_has_attempt_bound",[]{Rig r;r.pending();r.freeze_clock=true;r.b.raw=model_bank({1,0,0,0},15);auto code=rejected([&]{r.s->wait_output_complete();});require(code=="SNAPSHOT_ATTEMPT_BOUND" && r.s->receipt().attempts.size()==max_attempts && r.b.requests==max_attempts,"unbounded read history");});
 test("clock_regression_stops_before_next_word",[]{Rig r;r.pending();r.b.hook=[&](const char* p,unsigned i){if(std::string(p)=="word" && i==7)r.b.time=-1;};auto code=rejected([&]{r.s->wait_output_complete();});require(code=="HOST_CLOCK_REGRESSED" && r.b.reads==8,"clock regression ignored");});
 test("deadline_addition_cannot_overflow",[]{Rig r;r.b.time=std::numeric_limits<std::int64_t>::max()-100;require(rejected([&]{r.s->establish();})=="HOST_DEADLINE_OVERFLOW","deadline overflow accepted");require(!r.b.callbacks(),"I/O after overflow");});
 test("persistence_failure_does_not_commit_completion",[]{Rig r;r.pending();r.persist_fail=true;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="PERSIST_EXCEPTION" && r.s->completed()==0 && r.b.releases==1 && r.s->receipt().attempts[0].word_mask==0xFFFFFFFFu,"completion published before fsync");r.stopped_no_retry(code);});
 test("first_read_failure_survives_persistence_failure",[]{Rig r;r.pending();r.b.fail_word=7;r.persist_fail=true;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="READ_WORD_EXCEPTION" && !r.s->receipt().secondary_error.empty(),"persistence replaced first failure");r.stopped_no_retry(code);});
 test("durable_save_after_decision_is_outside_control_deadline",[]{Rig r;r.pending();r.on_flush=[&](const Receipt&){r.b.time+=budget_us*2;};r.s->wait_output_complete();require(r.s->completed()==1 && r.s->receipt().accepted,"post-decision save misclassified as control reply");});
 test("stop_mid_words_preserves_mask_without_release",[]{Rig r;r.pending();r.b.hook=[&](const char* p,unsigned i){if(std::string(p)=="word" && i==15)r.b.stop=true;};auto code=rejected([&]{r.s->wait_output_complete();});require(code=="STOPPED_BY_REQUEST" && r.b.reads==16 && r.s->receipt().attempts[0].word_mask==0xFFFF && !r.b.releases,"stop continued I/O");r.stopped_no_retry(code);});
 test("persistence_callback_cannot_reenter_owner",[]{Rig r;r.pending();r.on_flush=[&](const Receipt&){(void)rejected([&]{r.s->reserve();});};auto code=rejected([&]{r.s->wait_output_complete();});require(code=="REENTRANT_SESSION_OPERATION" && r.s->completed()==0,"reentrant mutation committed");});
 test("receive_exception_still_qualifies_output",[]{Rig r;r.pending();try{r.s->receive_then_complete([]()->int{throw std::runtime_error("DATA_TIMEOUT");});throw std::runtime_error("missing timeout");}catch(const Fatal&){throw;}catch(const std::runtime_error& e){require(std::string(e.what())=="DATA_TIMEOUT" && r.s->completed()==1,"ordinary receive exception lost");}});
 test("output_fault_outranks_receive_timeout",[]{Rig r;r.pending();r.b.raw[3]=1;require(rejected([&]{r.s->receive_then_complete([]()->int{throw std::runtime_error("DATA_TIMEOUT");});})=="TX_OBSERVATION_FAULT","DATA timeout hid output fault");});
 test("caught_reentry_inside_request_cannot_continue_bank_reads",[]{Rig r;r.pending();r.b.hook=[&](const char* p,unsigned){if(std::string(p)=="request")(void)rejected([&]{r.s->wait_output_complete();});};auto code=rejected([&]{r.s->wait_output_complete();});require(code=="REENTRANT_SESSION_OPERATION" && r.b.requests==1 && !r.b.reads && !r.b.releases,"continued I/O after reentry");r.stopped_no_retry(code);});
 test("receive_callback_cannot_reenter_wait",[]{Rig r;r.pending();auto code=rejected([&]{r.s->receive_then_complete([&]{(void)rejected([&]{r.s->wait_output_complete();});return 0;});});require(code=="REENTRANT_SESSION_OPERATION" && !r.b.callbacks() && r.s->receipt().operation=="RECEIVE","receive reentry continued I/O");r.stopped_no_retry(code);});
 test("receive_control_fatal_has_its_own_stopped_receipt",[]{Rig r;r.pending();auto code=rejected([&]{r.s->receive_then_complete([]()->int{throw Fatal("UPSTREAM_CONTROL_FAULT");});});require(code=="UPSTREAM_CONTROL_FAULT" && !r.b.callbacks() && !r.s->receipt().accepted,"receive fatal reused old accepted receipt");r.stopped_no_retry(code);});
 test("unsupported_capability_cannot_release_or_commit",[]{Rig r;r.pending();r.b.raw[21]=31;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="UNSUPPORTED_SNAPSHOT_SCHEMA" && !r.b.releases && r.b.held,"unqualified schema released");r.stopped_no_retry(code);});
 test("byte_decoder_requires_exact_length_and_little_endian",[&]{auto w=load_bank(vectors/"frame_16.hex");std::array<std::uint8_t,128> bytes{};for(unsigned i=0;i<32;++i)for(unsigned j=0;j<4;++j)bytes[4*i+j]=std::uint8_t(w[i]>>(8*j));auto s=Snapshot::from_bytes(bytes.data(),bytes.size());require(s.counters==std::array<std::uint64_t,4>{16,16,16,16} && s.instance_nonce==nonce,"byte order differs");require(rejected([&]{Snapshot::from_bytes(bytes.data(),127);})=="EXACT_128_BYTES_REQUIRED","short byte bank accepted");});
 test("frozen_clock_status_bound_counts_only_actual_callbacks",[]{Rig r;r.pending();r.freeze_clock=true;r.b.never_ready=true;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="STATUS_POLL_BOUND" && r.b.status_calls==max_status_polls && r.s->receipt().attempts[0].status_reads==max_status_polls && !r.b.requests,"status bound denominator differs");r.stopped_no_retry(code);});
 test("pacing_overrun_is_deadline_not_late_control_reply",[]{Rig r;r.pending();r.b.never_ready=true;r.pause_jitter=20000;auto code=rejected([&]{r.s->wait_output_complete();});require(code=="SNAPSHOT_DEADLINE" && !r.b.requests,"pacing delay mislabeled as control reply");r.stopped_no_retry(code);});
 test("public_reader_rejects_budget_longer_than_25ms",[]{Boundary b;Reader reader(b.port(),[&]{return b.time;},[&](auto us){b.time+=us;});require(rejected([&]{reader.capture(1,budget_us+1,[](const Snapshot&,auto){});})=="SNAPSHOT_BUDGET_EXCEEDS_25MS" && !b.callbacks(),"extended deadline performed I/O");});
 test("explicit_cookie_floor_preserves_fresh_zero_baseline_protocol",[]{Boundary b;const auto floor=std::uint64_t(1)<<32;Session s(nonce,b.port(),[&]{return b.time;},[&](auto us){b.time+=us;},[](const Receipt&){},Reader::Stop{},floor);b.raw=model_bank({},3);s.establish();require(s.receipt().attempts[0].cookie==floor+1,"request cookie restarted at one");b.raw=model_bank();s.arm();require(s.reserve()[2]==1,"cookie floor fabricated TX prefix");b.raw=model_bank({1,1,1,1});s.wait_output_complete();require(s.completed()==1 && s.receipt().attempts[0].cookie==floor+3,"wide request cookie lost");});
 test("exhausted_cookie_floor_stops_before_port_io",[]{Boundary b;Session s(nonce,b.port(),[&]{return b.time;},[&](auto us){b.time+=us;},[](const Receipt&){},Reader::Stop{},max64);require(rejected([&]{s.establish();})=="REQUEST_COOKIE_EXHAUSTED" && !b.callbacks() && s.failed(),"cookie exhaustion wrapped or requested");});
 test("reader_rejects_cookie_below_explicit_floor",[]{Boundary b;Reader reader(b.port(),[&]{return b.time;},[&](auto us){b.time+=us;},Reader::Stop{},100);require(rejected([&]{reader.capture(100,budget_us,[](const Snapshot&,auto){});})=="STALE_OR_WRONG_REQUEST_COOKIE" && !b.callbacks(),"stale externally seeded cookie accepted");});

 std::ostringstream o;o<<"{\"schema\":\"HELIX_ISQ1_CPP_TEST_V1\",\"cases\":[";bool ok=true;
 for(std::size_t i=0;i<cases.size();++i){if(i)o<<',';const auto& c=cases[i];ok=ok&&c.error.empty();o<<"{\"name\":"<<quote(c.name)<<",\"status\":"<<quote(c.error.empty()?"PASS":"FAILED")<<",\"error\":"<<quote(c.error);if(c.receipt)o<<",\"receipt\":"<<json_receipt(*c.receipt);o<<'}';}
 o<<"],\"decoded_vectors\":[";bool first=true;
 for(const auto& item:fs::directory_iterator(vectors)){if(item.path().extension()!=".hex")continue;auto s=Snapshot::decode(load_bank(item.path()));if(!first)o<<',';first=false;
  o<<"{\"file\":"<<quote(item.path().filename().string())<<",\"instance_nonce\":"<<quote(hex64(s.instance_nonce))<<",\"epoch\":"<<quote(hex64(s.epoch))<<",\"cookie\":"<<quote(hex64(s.cookie))<<",\"fabric_cycles\":"<<quote(hex64(s.fabric_cycles))<<",\"counters\":[";
  for(unsigned j=0;j<4;++j){if(j)o<<',';o<<quote(hex64(s.counters[j]));}o<<"],\"flags\":"<<s.flags<<",\"faults\":"<<s.faults<<",\"p3_status\":"<<s.p3_status<<",\"last_fault_epoch\":"<<quote(hex64(s.last_fault_epoch))<<",\"last_fault_mask\":"<<s.last_fault_mask<<",\"lifetime_faults\":"<<s.lifetime_faults<<'}';
 }o<<"],\"saved_bank_validation\":{\"committed_monitor_frames\":"<<saved_completed<<",\"candidate_files\":"<<saved_flushes<<",\"requests\":"<<saved_requests<<",\"releases\":"<<saved_releases<<"},\"status\":"<<quote(ok?"PASS":"FAILED")<<",\"hardware_accessed\":false,\"rf_operations\":0}";
 persist_once(result_path,o.str());
 if(argc==5){std::cout<<"STANDBY_READY_NO_ACTIVE_READER_OPERATION"<<std::endl;const auto end=std::chrono::steady_clock::now()+std::chrono::seconds(60);
  while(!fs::exists(argv[4])){if(std::chrono::steady_clock::now()>=end)throw std::runtime_error("standby stop not received");std::this_thread::sleep_for(std::chrono::milliseconds(5));}
  std::cout<<"STANDBY_STOPPED_BY_REQUEST"<<std::endl;
 }
 return ok?0:1;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}}
