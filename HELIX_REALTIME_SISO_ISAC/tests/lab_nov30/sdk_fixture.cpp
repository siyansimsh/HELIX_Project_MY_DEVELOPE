// Actual cmd_manager.cpp writes into this in-memory UDP boundary.
#include "cmd_manager.h"
#include <cstdio>
using namespace helix;
udp_socket::udp_socket(const char*,int,int,int) {}
udp_socket::~udp_socket() {}
bool udp_socket::send(void *p, ssize_t n) {return fwrite(p,1,n,stdout)==size_t(n);}
ssize_t udp_socket::recv(void*,ssize_t) {return -1;}
int main(int argc,char **argv) {
    if(argc<2) return 2;
    udp_transport transport("mock",0,0,0); cmd_manager manager(&transport);
    cmd_struct cmd{argv[1],{}};
    if(argc>2) cmd.cmd+=" ";
    for(int i=2;i<argc;i++) cmd.cmdArgs.emplace_back(argv[i]);
    manager.sendCmd(cmd,false);
}
