// Candidate native session owner. The only executable mode is UDP loopback.
// No physical endpoint, BOOT attestation or RF qualification is implemented.
#include "udp_transport.h"
#include "cmd_manager.h"
#include "streamer.h"
#include "radio_control.h"
#include "defines.h"
#include "p3_finite_candidate.hpp"
#include <boost/property_tree/ptree.hpp>
#include <boost/property_tree/json_parser.hpp>
#include <openssl/evp.h>
#include <chrono>
#include <csignal>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <memory>
#include <sstream>
#include <thread>
#include <fcntl.h>
#include <sys/file.h>
#include <unistd.h>
namespace fs=std::filesystem;
using Json=boost::property_tree::ptree;
using Guard=helix_isac_candidate_p3::Guard;
volatile std::sig_atomic_t interrupted=0;
void signal_stop(int){interrupted=1;}
void require(bool value,const std::string& reason){if(!value)throw std::runtime_error(reason);}
int64_t mono(){return std::chrono::duration_cast<std::chrono::nanoseconds>(
 std::chrono::steady_clock::now().time_since_epoch()).count();}
std::string quote(const std::string& value){
 std::ostringstream out;out<<'"';
 for(unsigned char c:value){
  if(c=='"'||c=='\\')out<<'\\'<<c;
  else if(c<32)out<<"\\u"<<std::hex<<std::setw(4)<<std::setfill('0')<<unsigned(c)<<std::dec;
  else out<<c;
 }out<<'"';return out.str();
}
std::string digest(const std::vector<uint8_t>& data){
 unsigned char output[EVP_MAX_MD_SIZE];unsigned size=0;
 require(EVP_Digest(data.data(),data.size(),output,&size,EVP_sha256(),nullptr)==1,"SHA256_FAILED");
 std::ostringstream out;for(unsigned i=0;i<size;++i)out<<std::hex<<std::setw(2)<<std::setfill('0')<<unsigned(output[i]);
 return out.str();
}
std::string descriptor_json(const Json& row){
 return "{\"path\":"+quote(row.get<std::string>("path"))+",\"size_bytes\":"+std::to_string(row.get<size_t>("size_bytes"))+
  ",\"sha256\":"+quote(row.get<std::string>("sha256"))+"}";
}
std::vector<uint8_t> read_descriptor(const Json& row,size_t expected){
 fs::path path=row.get<std::string>("path");
 require(path.is_absolute()&&!fs::is_symlink(path)&&fs::is_regular_file(path),"SOURCE_PATH_REJECTED");
 require(fs::file_size(path)==expected&&row.get<size_t>("size_bytes")==expected,"SOURCE_LENGTH_REJECTED");
 std::ifstream in(path,std::ios::binary);std::vector<uint8_t> bytes(expected);
 in.read(reinterpret_cast<char*>(bytes.data()),bytes.size());require(in.good(),"SOURCE_READ_FAILED");
 require(digest(bytes)==row.get<std::string>("sha256"),"SOURCE_SHA_REJECTED");return bytes;
}
void durable(const fs::path& path,const void* data,size_t bytes){
 require(!fs::exists(path),"OUTPUT_REUSE_REJECTED");
 const auto temporary=fs::path(path.string()+".pending");
 int fd=::open(temporary.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);require(fd>=0,"OUTPUT_OPEN_FAILED");
 try {
  const char* cursor=static_cast<const char*>(data);size_t offset=0;
  while(offset<bytes){auto n=::write(fd,cursor+offset,bytes-offset);require(n>0,"OUTPUT_WRITE_FAILED");offset+=size_t(n);}
  require(::fsync(fd)==0,"OUTPUT_FSYNC_FAILED");::close(fd);fd=-1;
  // link rather than replacing a previously published session artifact.
  require(::link(temporary.c_str(),path.c_str())==0,"OUTPUT_PUBLISH_FAILED");
  ::unlink(temporary.c_str());
  int dir=::open(path.parent_path().c_str(),O_RDONLY|O_DIRECTORY);require(dir>=0,"DIRECTORY_OPEN_FAILED");
  const int result=::fsync(dir);::close(dir);require(result==0,"DIRECTORY_FSYNC_FAILED");
 }catch(...){if(fd>=0)::close(fd);throw;}
}
void durable(const fs::path& path,const std::string& value){durable(path,value.data(),value.size());}

struct Bundle {
 helix::udp_transport transport;
 helix::cmd_manager command;
 helix::streamer stream;
 helix::radio_control control;
 Bundle(int data,int control_peer,int metadata)
  :transport("127.0.0.1",data,control_peer,metadata,200000,20000),
   command(&transport),stream(&transport,&command),control(&command,&stream){}
};
struct Session {
 fs::path root;Json config;std::vector<std::vector<uint8_t>> measured;std::vector<uint8_t> priming;
 std::vector<int16_t> ssb;std::unique_ptr<Bundle> io;std::unique_ptr<Guard> guard;
 int lease=-1;bool initialized=false,rx_enabled=false;unsigned tx=0,tx_calls=0,rx=0,event_id=0,published=0;
 int64_t started=mono(),deadline=0;std::string first_error,cleanup_error;bool requested_stop=false;
 std::vector<std::string> staged_status;unsigned status_batch=0;
 unsigned credit_window=0,credit_timeout_ms=0,credits_accepted=0;std::string config_sha;
 std::vector<std::string> published_raw_sha;
 bool dynamic=false,input_ended=false;unsigned measured_budget=0,admitted=0,job_timeout_ms=0;
 std::string last_transaction_sha;Json current_transaction;
 Session(const fs::path& config_path){
  boost::property_tree::read_json(config_path.string(),config);
  require(config.get<std::string>("mode")=="SYNTHETIC_UDP_LOOPBACK_ONLY"&&
          config.get<std::string>("peer_ip")=="127.0.0.1","LOOPBACK_ONLY_NO_PHYSICAL_ENDPOINT");
  root=fs::canonical(config_path).parent_path()/"native_run";
  require(fs::create_directory(root),"FRESH_NATIVE_ROOT_REQUIRED");
  dynamic=bool(config.get_child_optional("runtime_jobs"));
  if(dynamic){
   require(!config.get_child_optional("measured"),"STATIC_AND_RUNTIME_INPUTS_CONFLICT");
   measured_budget=config.get<unsigned>("runtime_jobs.max_grids");job_timeout_ms=config.get<unsigned>("runtime_jobs.timeout_ms");
   require(measured_budget>=1&&measured_budget<=12&&job_timeout_ms>=100&&job_timeout_ms<=120000,"RUNTIME_JOB_BOUNDS_REJECTED");
  }else{
   for(const auto& item:config.get_child("measured"))measured.push_back(read_descriptor(item.second,97440));
   require(!measured.empty()&&measured.size()<=14,"MEASURED_BUDGET_1_TO_14_REQUIRED");
   measured_budget=unsigned(measured.size());
  }
  if(config.get_child_optional("credits")){
   credit_window=config.get<unsigned>("credits.window");credit_timeout_ms=config.get<unsigned>("credits.timeout_ms");
   require(credit_window>=1&&credit_window<=2&&credit_timeout_ms>=100&&credit_timeout_ms<=30000,"CREDIT_BOUNDS_REJECTED");
  }
  if(dynamic||credit_window){
   std::ifstream input(config_path,std::ios::binary);
   std::vector<uint8_t> bytes((std::istreambuf_iterator<char>(input)),std::istreambuf_iterator<char>());
   require(!bytes.empty()&&bytes.size()<=1024*1024,"CONFIG_SIZE_REJECTED");config_sha=digest(bytes);
  }
  priming=read_descriptor(config.get_child("priming"),97440);
  const auto ssb_row=config.get_child("ssb");
  require(ssb_row.get<size_t>("size_bytes")<=1024*1024,"SSB_SIZE_LIMIT");
  const auto ssb_bytes=read_descriptor(ssb_row,ssb_row.get<size_t>("size_bytes"));
  require(ssb_bytes.size()<=1024*1024,"SSB_SIZE_LIMIT");
  std::istringstream ssb_text(std::string(ssb_bytes.begin(),ssb_bytes.end()));int value=0;
  while(ssb_text>>value){require(value>=-32768&&value<=32767,"SSB_VALUE_RANGE");ssb.push_back(int16_t(value));}
  require(ssb_text.eof()&&!ssb.empty(),"SSB_TEXT_FORMAT");
  const auto limit=config.get<int>("max_seconds");require(limit>=1&&limit<=300,"SESSION_DURATION_LIMIT");
  deadline=started+int64_t(limit)*1000000000;
  for(const char* name:{"data_port","control_port","metadata_port"}){
   const auto p=config.get<int>(name);require(p>1024&&p<=65535,"LOOPBACK_PEER_PORT_RANGE");
  }
  lease=::open((root/"session.lock").c_str(),O_CREAT|O_RDWR,0600);require(lease>=0,"LEASE_OPEN_FAILED");
  require(::flock(lease,LOCK_EX|LOCK_NB)==0,"SESSION_LEASE_BUSY");
 }
 ~Session(){io.reset();if(lease>=0)::close(lease);}
 void event(const std::string& name,const std::string& fields=""){
  std::ostringstream out;out<<"{\"event\":"<<quote(name)<<",\"host_monotonic_ns\":"<<mono()
   <<",\"scope\":\"SYNTHETIC_UDP_LOOPBACK\""<<fields<<"}\n";
  durable(root/("EVENT_"+std::to_string(event_id++)+".json"),out.str());
 }
 bool stop_requested(){
  if(interrupted||fs::exists(root.parent_path()/"STOP_REQUEST.json")||mono()>=deadline){requested_stop=true;return true;}
  return false;
 }
 void check_running(){require(!stop_requested(),"SESSION_STOP_REQUESTED");}
 void stage_status(const char* phase,uint32_t raw){
  std::ostringstream out;out<<"{\"phase\":"<<quote(phase)<<",\"raw\":"<<raw
   <<",\"host_monotonic_ns\":"<<mono()<<'}';staged_status.push_back(out.str());
 }
 void flush_status(){
  if(staged_status.empty())return;
  std::ostringstream out;out<<"{\"scope\":\"SYNTHETIC_UDP_LOOPBACK\",\"samples\":[";
  for(size_t i=0;i<staged_status.size();++i){if(i)out<<',';out<<staged_status[i];}out<<"]}\n";
  durable(root/("P3_STATUS_BATCH_"+std::to_string(status_batch++)+".json"),out.str());
  staged_status.clear();
 }
 void setup(){
  check_running();
  io=std::make_unique<Bundle>(config.get<int>("data_port"),config.get<int>("control_port"),config.get<int>("metadata_port"));
  event("SOCKETS_CREATED",",\"control_local_port\":"+std::to_string(io->transport.control_socket.local_port())+
   ",\"data_local_port\":"+std::to_string(io->transport.data_socket.local_port()));
  require(io->control.init_platform(),"INIT_PLATFORM_FAILED_NO_RETRY");initialized=true;
  event("INITIALIZED_ONCE");
  // Loopback control integration only. RFDC settling, E1 readback and NIC
  // attestation are not emulated as physical qualification.
  // Same byte/word register units as the archived _004 manifest. Do not use
  // 12,180 grid words as a byte-valued radio MSS argument.
  helix::stream_str streaming{(uint64_t{1}<<35)-1,0,8192,819};
  io->control.set_streaming_param(streaming);
  io->control.configure_radio(4,4,BW_MODE_LOW,145,2,490.0f/1024,0);
  for(const auto& expected:std::vector<std::pair<uint32_t,uint32_t>>{
   {0xB000A004,1024},{0xB000A008,102},{0xB000A010,0xffffffffu},{0xB000A014,0}})
   require(io->control.read_register(expected.first)==expected.second,"STREAM_CONFIG_READBACK_FAILED");
  io->command.writeReg(RX_SSB_ADDR,10392); // explicit audited timing override
  require(io->control.read_register(RX_SSB_ADDR)==10392,"SSB_TIMING_READBACK_FAILED");
  io->control.set_nyquist_zone(1,0,0,1);io->control.set_nyquist_zone(0,2,0,1);
  io->control.set_freq_band({{4900,true,0,0,false},{-4900,false,2,0,true}});
  io->control.load_SSB(ssb);
  require(io->control.get_num_of_rx_bytes(4)==97440,"RX_BYTE_CONTRACT");
  require(io->transport.data_socket.drain_pending_datagrams().datagrams==0,"STALE_DATA_BEFORE_SESSION");
  event("CONFIGURED_ONCE");
  guard=std::make_unique<Guard>([&](uint32_t a){return io->control.read_register(a);},
   [&](uint32_t a,uint32_t v){require(a==Guard::key_addr&&(v==0||v==Guard::key),"P3_ARM_WRITE_REJECTED");io->command.writeReg(a,v);},
   [](){return mono()/1000;},[](int64_t us){std::this_thread::sleep_for(std::chrono::microseconds(us));},
   [&](const char* phase,uint32_t raw){stage_status(phase,raw);},
   Guard::Trace{},[&](){flush_status();},measured_budget+1);
  guard->prepare(helix_isac_candidate_p3::Profile{});
 }
 void transmit(std::vector<uint8_t>& bytes,const std::string& role){
  check_running();guard->before_tx();flush_status();++tx;
  event("TX_RESERVATION",",\"ordinal\":"+std::to_string(tx)+",\"role\":"+quote(role)+",\"sha256\":"+quote(digest(bytes)));
  check_running();++tx_calls;
  require(io->stream.transmit(bytes.data(),bytes.size()),"TX_TRIGGER_OR_DATA_FAILED_NO_RETRY");
 }
 void prime(){
  require((io->control.read_register(STREAM_MANAGER_ADDR)&1u)==0,"FRAGMENTER_STALE_ONE");
  transmit(priming,"RX_DISABLED_PRIMING");
  const auto end=mono()+25000000;
  while(!(io->control.read_register(STREAM_MANAGER_ADDR)&1u)){
   require(mono()<end,"FRAGMENTER_COMPLETION_DEADLINE");
   std::this_thread::sleep_for(std::chrono::microseconds(100));
  }
  guard->wait_output_complete("PRIMING_OUTPUT_COMPLETE_BEFORE_RX_ENABLE");
  check_running();io->control.enable_rx_radio(true);rx_enabled=true;event("RX_ENABLED_ONCE");
 }
 void save_capture(size_t index,const helix::slot_str& slot,bool completion){
  std::ostringstream out;out<<"{\"schema\":\"HELIX_NATIVE_GRID_V1\",\"source_kind\":\"SYNTHETIC_UDP_LOOPBACK\","
   <<"\"ordinal\":"<<index<<",\"transport_status\":"<<quote(helix::udp_receive_status_name(slot.transport.status))
   <<",\"received_bytes\":"<<slot.transport.received_bytes<<",\"datagrams\":"<<slot.transport.datagrams.size()
   <<",\"p3_output_complete\":"<<(completion?"true":"false")<<",\"crc_evaluated\":false,\"rf_time\":null,\"phase_epoch\":null";
  if(slot.data.size()==97440&&slot.transport.status==helix::udp_receive_status::complete){
   auto raw=root/("Grid_"+std::to_string(index)+".bin");durable(raw,slot.data.data(),slot.data.size());
   out<<",\"raw\":{\"path\":"<<quote(raw.string())<<",\"size_bytes\":97440,\"sha256\":"<<quote(digest(slot.data))<<'}';
  }
  out<<",\"datagram_lengths\":[";
  for(size_t i=0;i<slot.transport.datagrams.size();++i){if(i)out<<',';out<<slot.transport.datagrams[i].wire_bytes;}
  out<<']';
  if(dynamic)out<<",\"runtime_transaction\":"<<descriptor_json(current_transaction);
  out<<"}\n";durable(root/("Grid_"+std::to_string(index)+".json"),out.str());
 }
 void run(){
  setup();prime();
  for(size_t index=0;index<measured_budget;++index){
   if(stop_requested())break;
   std::vector<uint8_t> runtime_wave;
   if(dynamic&&!await_runtime(index,runtime_wave))break;
   if(credit_window&&index>=credit_window)wait_credit(index-credit_window);
   require(io->transport.data_socket.drain_pending_datagrams().datagrams==0,"STALE_DATA_BETWEEN_GRIDS");
   transmit(dynamic?runtime_wave:measured[index],"MEASURED_"+std::to_string(index));
   helix::slot_str slot(97440,0);bool complete=false;
   try {
    ++rx;
    complete=guard->receive_then_complete([&](){return io->stream.receive(&slot,97440,false,false,false,false);});
   }catch(...){save_capture(index,slot,false);throw;}
   save_capture(index,slot,true);
   require(complete&&slot.transport.status==helix::udp_receive_status::complete&&slot.data.size()==97440,
    std::string("RX_TRANSPORT_STOP_NO_RETRY:")+helix::udp_receive_status_name(slot.transport.status));
   published_raw_sha.push_back(digest(slot.data));
   ++published;event("GRID_COMPLETED",",\"ordinal\":"+std::to_string(index));
  }
  if(dynamic&&!requested_stop&&!input_ended){
   std::vector<uint8_t> extra;require(!await_runtime(measured_budget,extra),"RUNTIME_JOB_BUDGET_EXCEEDED");
  }
 }
 bool await_runtime(size_t index,std::vector<uint8_t>& wave){
  event("RUNTIME_JOB_WAIT",",\"ordinal\":"+std::to_string(index));
  const auto path=root.parent_path()/("TX_"+std::to_string(index)+".json");
  const auto ending=root.parent_path()/"TX_END.json";
  const auto end=mono()+int64_t(job_timeout_ms)*1000000;
  while(true){
   check_running();
   if(fs::exists(ending)){
    require(!fs::is_symlink(ending)&&fs::is_regular_file(ending)&&fs::file_size(ending)<=4096,"RUNTIME_END_PATH_REJECTED");
    Json stop;boost::property_tree::read_json(ending.string(),stop);
    const auto count=stop.get<size_t>("count");
    require(stop.get<std::string>("schema")=="HELIX_NATIVE_TX_END_V1"&&stop.get<std::string>("config_sha256")==config_sha&&
     count>=index&&count<=measured_budget,"RUNTIME_END_IDENTITY_REJECTED");
    if(count==index){
     require(!fs::exists(path)&&stop.get<std::string>("last_transaction_sha256")==last_transaction_sha,"RUNTIME_END_CONFLICT");
     input_ended=true;event("RUNTIME_INPUT_ENDED",",\"count\":"+std::to_string(index));return false;
    }
   }
   if(fs::exists(path))break;
   require(mono()<end,"RUNTIME_JOB_TIMEOUT_NO_RETRY");std::this_thread::sleep_for(std::chrono::milliseconds(1));
  }
  require(index<measured_budget&&!fs::is_symlink(path)&&fs::is_regular_file(path)&&fs::file_size(path)<=16384,"RUNTIME_JOB_PATH_REJECTED");
  Json job;boost::property_tree::read_json(path.string(),job);
  require(job.get<std::string>("schema")=="HELIX_NATIVE_TX_JOB_V1"&&job.get<size_t>("ordinal")==index&&
   job.get<std::string>("config_sha256")==config_sha,"RUNTIME_JOB_IDENTITY_REJECTED");
  current_transaction=job.get_child("transaction");
  require(current_transaction.get<size_t>("size_bytes")<=1024*1024&&
   fs::path(current_transaction.get<std::string>("path"))==root.parent_path()/"transactions"/("TRANSACTION_"+std::to_string(index)+".json"),
   "RUNTIME_TRANSACTION_PATH_REJECTED");
  auto bytes=read_descriptor(current_transaction,current_transaction.get<size_t>("size_bytes"));
  Json transaction;std::istringstream text(std::string(bytes.begin(),bytes.end()));boost::property_tree::read_json(text,transaction);
  require(transaction.get<std::string>("schema")=="HELIX_RUNTIME_TRANSACTION_V1"&&transaction.get<size_t>("ordinal")==index&&
   transaction.get<std::string>("config_sha256")==config_sha&&transaction.get<std::string>("previous_transaction_sha256")==last_transaction_sha,
   "RUNTIME_TRANSACTION_CHAIN_REJECTED");
  wave=read_descriptor(transaction.get_child("transaction.tx_waveform"),97440);
  last_transaction_sha=current_transaction.get<std::string>("sha256");++admitted;
  std::ostringstream receipt;receipt<<"{\"ordinal\":"<<index<<",\"config_sha256\":"<<quote(config_sha)<<",\"transaction\":"
   <<descriptor_json(current_transaction)<<",\"tx_sha256\":"<<quote(digest(wave))<<"}\n";
  durable(root/("ADMITTED_"+std::to_string(index)+".json"),receipt.str());
  event("RUNTIME_JOB_ADMITTED",",\"ordinal\":"+std::to_string(index)+",\"transaction_sha256\":"+quote(last_transaction_sha));
  return true;
 }
 void wait_credit(size_t ordinal){
  event("BACKPRESSURE_WAIT",",\"ordinal\":"+std::to_string(ordinal));
  const auto path=root.parent_path()/("CREDIT_"+std::to_string(ordinal)+".json");
  const auto end=mono()+int64_t(credit_timeout_ms)*1000000;
  while(!fs::exists(path)){
   check_running();require(mono()<end,"CREDIT_TIMEOUT_NO_RETRY");
   std::this_thread::sleep_for(std::chrono::milliseconds(1));
  }
  check_running();require(!fs::is_symlink(path)&&fs::is_regular_file(path)&&fs::file_size(path)<=4096,"CREDIT_PATH_REJECTED");
  Json credit;boost::property_tree::read_json(path.string(),credit);
  require(credit.get<std::string>("schema")=="HELIX_NATIVE_CREDIT_V1"&&
   credit.get<unsigned>("ordinal")==ordinal&&credit.get<std::string>("decision")=="CONSUMED"&&
   credit.get<std::string>("config_sha256")==config_sha&&
   credit.get<std::string>("raw_sha256")==published_raw_sha.at(ordinal),"CREDIT_IDENTITY_REJECTED");
  ++credits_accepted;event("CREDIT_ACCEPTED",",\"ordinal\":"+std::to_string(ordinal));
 }
 int finish(){
  try {flush_status();}catch(const std::exception& e){cleanup_error=std::string("STATUS_SAVE:")+e.what();}
  if(io&&initialized){
   try {io->control.enable_rx_radio(false);rx_enabled=false;event("RX_DISABLED_CLEANUP");}
   catch(const std::exception& e){cleanup_error=e.what();}
  }
  io.reset(); // closes the three UDP sockets, including failure paths
  const std::string status=!first_error.empty()?"FAULT_STOPPED":!cleanup_error.empty()?"INTERRUPTED_OR_UNKNOWN":requested_stop?"STOPPED_BY_REQUEST":"COMPLETE";
  std::ostringstream out;out<<"{\"status\":"<<quote(status)<<",\"scope\":\"SYNTHETIC_UDP_LOOPBACK_ONLY\","
   <<"\"first_error\":"<<quote(first_error)<<",\"cleanup_error\":"<<quote(cleanup_error)
   <<",\"tx_reservations\":"<<tx<<",\"trigger_tx_calls\":"<<tx_calls<<",\"trigger_rx_calls\":"<<rx<<",\"completed_grids\":"<<published
   <<",\"initializations\":"<<(initialized?1:0)<<",\"sockets_closed\":true,\"credits_accepted\":"<<credits_accepted
   <<",\"credit_window\":"<<credit_window<<",\"runtime_jobs\":"<<(dynamic?"true":"false")
   <<",\"runtime_admitted\":"<<admitted<<",\"runtime_input_ended\":"<<(input_ended?"true":"false")
   <<",\"last_transaction_sha256\":"<<quote(last_transaction_sha)<<",\"hardware_accessed\":false,\"rf_operations\":0}\n";
  durable(root/"NATIVE_RECEIPT.json",out.str());
  return first_error.empty()&&cleanup_error.empty()?0:2;
 }
};
int main(int argc,char** argv){
 std::signal(SIGINT,signal_stop);std::signal(SIGTERM,signal_stop);
 try {
  require(argc==3&&std::string(argv[1])=="--loopback-session","ONLY --loopback-session CONFIG IS SUPPORTED; NO PHYSICAL RF MODE");
  Session session(argv[2]);
  try {session.run();}catch(const std::exception& e){
   if(!(session.requested_stop&&std::string(e.what())=="SESSION_STOP_REQUESTED"))session.first_error=e.what();
  }
  return session.finish();
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}
}
