/* Test-only client, real original streamer/cmd_manager/UDP implementations.
 * The isolated header overlay adds only an ephemeral-local-port constructor. */
#include "streamer.h"
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
int main(int argc,char **argv){
 try{
  if(argc!=3)throw std::runtime_error("port + pinned binary required");
  int port=std::stoi(argv[1]);if(port<1 || port>65535)throw std::runtime_error("port range");
  std::ifstream file(argv[2],std::ios::binary);if(!file)throw std::runtime_error("input missing");
  std::vector<char> data((std::istreambuf_iterator<char>(file)),std::istreambuf_iterator<char>());
  if(data.empty() || data.size()>262144 || data.size()%16)throw std::runtime_error("SSB geometry");
  helix::udp_transport udp("127.0.0.1",port);helix::cmd_manager command(&udp);helix::streamer stream(&udp,&command);
  if(!stream.load_SSB_data(data.data(),static_cast<ssize_t>(data.size())))throw std::runtime_error("SSB send failed");
  // Real Host does not wait for a second load-complete ACK. The next command
  // must remain queued until the receiver's loader really becomes READY.
  if(command.readReg(0)!=0x13579bdfU)throw std::runtime_error("queued read reply mismatch");
  std::cout<<"PASS original Host load_SSB_data + next command, bytes="<<data.size()<<"\n";return 0;
 }catch(const std::exception &e){std::cerr<<e.what()<<"\n";return 1;}
}
