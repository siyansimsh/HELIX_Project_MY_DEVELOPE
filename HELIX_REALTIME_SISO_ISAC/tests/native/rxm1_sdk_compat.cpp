// Compile the unmodified SDK udp_socket only. Every peer is literal loopback;
// no helix/control owner, platform initialization, board command or RF exists.
#include "udp_transport.h"
#include <arpa/inet.h>
#include <sys/socket.h>
#include <unistd.h>
#include <chrono>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

using Bytes=std::vector<unsigned char>;
void require(bool ok,const char* reason){if(!ok)throw std::runtime_error(reason);}
struct Peer{
 int fd=-1;uint16_t port=0;
 Peer(){
  fd=socket(AF_INET,SOCK_DGRAM,0);require(fd>=0,"peer socket");
  sockaddr_in a{};a.sin_family=AF_INET;a.sin_addr.s_addr=htonl(INADDR_LOOPBACK);a.sin_port=0;
  require(bind(fd,reinterpret_cast<sockaddr*>(&a),sizeof(a))==0,"peer bind");
  socklen_t n=sizeof(a);require(getsockname(fd,reinterpret_cast<sockaddr*>(&a),&n)==0,"peer port");port=ntohs(a.sin_port);
  timeval timeout{0,100000};require(setsockopt(fd,SOL_SOCKET,SO_RCVTIMEO,&timeout,sizeof(timeout))==0,"peer timeout");
 }
 ~Peer(){if(fd>=0)close(fd);}
 void send(uint16_t destination,const Bytes& bytes){
  sockaddr_in a{};a.sin_family=AF_INET;a.sin_addr.s_addr=htonl(INADDR_LOOPBACK);a.sin_port=htons(destination);
  require(sendto(fd,bytes.data(),bytes.size(),0,reinterpret_cast<sockaddr*>(&a),sizeof(a))==static_cast<ssize_t>(bytes.size()),"peer send");
 }
 Bytes receive(uint16_t expected_source){
  Bytes bytes(8320);sockaddr_in a{};socklen_t n=sizeof(a);
  auto count=recvfrom(fd,bytes.data(),bytes.size(),MSG_TRUNC,reinterpret_cast<sockaddr*>(&a),&n);
  require(count>=0 && count<=8320 && a.sin_addr.s_addr==htonl(INADDR_LOOPBACK) && ntohs(a.sin_port)==expected_source,"peer receive/source");
  bytes.resize(static_cast<size_t>(count));return bytes;
 }
};
std::thread sender(Peer& peer,uint16_t port,const std::vector<Bytes>& wires,size_t count){
 return std::thread([&peer,port,&wires,count]{for(size_t i=0;i<count;++i){peer.send(port,wires[i]);std::this_thread::sleep_for(std::chrono::milliseconds(1));}});
}
int main(int argc,char** argv){
 try{
  require(argc==2,"fresh root argument");std::string root=argv[1];std::vector<Bytes> wires;
  for(int i=0;i<24;++i){
   std::ifstream f(root+"/input_"+std::to_string(i)+".bin",std::ios::binary);require(f.good(),"input file");
   Bytes bytes((std::istreambuf_iterator<char>(f)),{});require(bytes.size()==(i%12==11 ? 7456U:8320U),"input length");wires.push_back(std::move(bytes));
  }
  {
   Peer peer;helix::udp_socket sdk("127.0.0.1",0,peer.port,100000);
   require(sdk.send(wires[0].data(),static_cast<ssize_t>(wires[0].size())),"SDK send");
   auto first=peer.receive(sdk.local_port()),second=peer.receive(sdk.local_port());
   require(first.size()==8192 && second.size()==128,"SDK did not resegment at8192");
   first.insert(first.end(),second.begin(),second.end());require(first==wires[0],"SDK send byte mismatch");
   std::cout<<"{\"case\":\"sdk_send\",\"status\":\"EXPECTED_RESEGMENTATION\",\"input_datagram_bytes\":8320,\"observed_lengths\":[8192,128],\"concatenated_bytes_equal\":true}\n";
  }
  {
   Peer peer;helix::udp_socket sdk("127.0.0.1",0,peer.port,100000);peer.send(sdk.local_port(),wires[0]);Bytes output(8320);
   auto r=sdk.recv_exact_datagrams(output.data(),output.size(),8192);
   require(r.status==helix::udp_receive_status::truncated && r.datagrams.size()==1 && r.datagrams[0].wire_bytes==8320 && r.desynchronized,"default MSS did not reject truncation");
   std::cout<<"{\"case\":\"default_mss\",\"status\":\"truncated\",\"observed_wire_bytes\":8320,\"copied_bytes\":"<<r.received_bytes<<",\"desynchronized\":true}\n";
  }
  {
   Peer peer;helix::udp_socket sdk("127.0.0.1",0,peer.port,100000);Bytes output(98976);auto worker=sender(peer,sdk.local_port(),wires,12);
   auto r=sdk.recv_exact_datagrams(output.data(),output.size(),8320);worker.join();
   require(r.status==helix::udp_receive_status::complete && r.datagrams.size()==12 && r.received_bytes==98976,"single grid explicit MSS receive");
   Bytes expected;for(size_t i=0;i<12;++i)expected.insert(expected.end(),wires[i].begin(),wires[i].end());require(output==expected,"single grid bytes");
   std::ofstream f(root+"/SDK_SINGLE_GRID.bin",std::ios::binary);f.write(reinterpret_cast<const char*>(output.data()),static_cast<std::streamsize>(output.size()));f.close();require(f.good(),"single grid output");
   std::cout<<"{\"case\":\"single_grid_explicit_mss\",\"status\":\"complete\",\"mss\":8320,\"datagrams\":12,\"received_bytes\":98976,\"rxm1_identity_parsed_by_sdk\":false}\n";
  }
  {
   Peer peer;helix::udp_socket sdk("127.0.0.1",0,peer.port,100000);Bytes output(197952);auto worker=sender(peer,sdk.local_port(),wires,24);
   auto r=sdk.recv_exact_datagrams(output.data(),output.size(),8320);worker.join();
   require(r.status==helix::udp_receive_status::unexpected_datagram_size && r.received_bytes==91520 && r.datagrams.size()==12 && r.datagrams.back().wire_bytes==7456 && r.desynchronized,"continuous grid boundary not rejected");
   auto next=sdk.recv_exact_datagrams(output.data(),output.size(),8320);require(next.status==helix::udp_receive_status::desynchronized && next.datagrams.empty(),"SDK did not fail closed");
   std::cout<<"{\"case\":\"two_grids_one_receive\",\"status\":\"unexpected_datagram_size\",\"mss\":8320,\"received_bytes\":91520,\"observed_datagrams\":12,\"short_wire_bytes\":7456,\"expected_wire_bytes\":8320,\"followup_status\":\"desynchronized\",\"followup_consumed_datagrams\":0,\"peer_sent_datagrams\":24}\n";
  }
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
