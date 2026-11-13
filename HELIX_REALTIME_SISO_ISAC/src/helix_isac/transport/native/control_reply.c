#include "control_reply.h"
#include <string.h>
static void put32(unsigned char *p, uint32_t value) {
    unsigned int i;
    for(i=0;i<4;++i) p[i]=(unsigned char)(value>>(8*i));
}
static int nonzero64(const unsigned char *p) {
    unsigned int i;
    for(i=0;i<8;++i) if(p[i]) return 1;
    return 0;
}
int hrt_pack(const struct hrd_reply *reply, unsigned char *wire, size_t capacity) {
    unsigned int i;
    if(!reply || !wire || capacity<96 || !reply->capture_sequence || !reply->peer_ip ||
       !reply->peer_port || !reply->local_port || memcmp(reply->payload,"HRA1\x01\x00",6) ||
       (reply->payload[6]!=1 && reply->payload[6]!=2) || reply->payload[7] ||
       !nonzero64(reply->payload+8) || !nonzero64(reply->payload+16) || !nonzero64(reply->payload+24)) return -1;
    memset(wire,0,96);memcpy(wire,"HRT1\x01\x00\x01\x00",8);
    for(i=0;i<8;++i)wire[8+i]=(unsigned char)(reply->capture_sequence>>(8*i));
    put32(wire+16,reply->peer_ip);
    put32(wire+20,(uint32_t)reply->peer_port|((uint32_t)reply->local_port<<16));
    put32(wire+24,64);memcpy(wire+32,reply->payload,64);
    return 96;
}
