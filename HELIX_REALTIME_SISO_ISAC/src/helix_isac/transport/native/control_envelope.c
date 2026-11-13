#include "control_envelope.h"
#include "register_rpc_service.h"
#include <string.h>

struct dispatch {
    void *service;
    uint64_t next_sequence;
    uint32_t peer_ip;
    uint16_t peer_port, local_port;
    int poisoned, exhausted;
};
static uint32_t word(const unsigned char *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1]<<8) | ((uint32_t)p[2]<<16) | ((uint32_t)p[3]<<24);
}
size_t hrd_size(void) { return sizeof(struct dispatch); }
int hrd_init(void *state, size_t size, void *service, uint64_t sequence,
             uint32_t ip, uint16_t peer_port, uint16_t local_port) {
    struct dispatch *d = state;
    if (!d || size < sizeof(*d) || !service || !sequence || !ip || !peer_port || !local_port) return -1;
    memset(d, 0, sizeof(*d));
    d->service=service; d->next_sequence=sequence; d->peer_ip=ip;
    d->peer_port=peer_port; d->local_port=local_port;
    return 0;
}
void hrd_send_failed(void *state) {
    struct dispatch *d = state;
    if (d) d->poisoned=1;
}
int hrd_handle(void *state, const unsigned char *wire, size_t length, struct hrd_reply *reply) {
    struct dispatch *d = state;
    uint64_t sequence;
    uint32_t ports;
    int error=0, result;
    if (!d || !wire || !reply || !d->service) return -1;
    memset(reply, 0, sizeof(*reply));
    if (d->poisoned || d->exhausted) return -7;
    if (length!=96) error=-2;
    else if (memcmp(wire,"HRE1\x01\x00\x01\x00",8) || word(wire+24)!=64 || word(wire+28)) error=-3;
    if (error) { d->poisoned=1; return error; }
    sequence=word(wire+8) | ((uint64_t)word(wire+12)<<32);
    ports=word(wire+20);
    if (word(wire+16)!=d->peer_ip || (ports&65535u)!=d->peer_port || (ports>>16)!=d->local_port) error=-4;
    else if (!sequence || sequence!=d->next_sequence) error=-5;
    if (error) { d->poisoned=1; return error; }
    if (sequence==UINT64_MAX) d->exhausted=1;
    else ++d->next_sequence;
    /* Sequence is consumed before service invocation. A send failure cannot
     * cause this write to be run again under a new DMA transaction. */
    result=hrc_handle(d->service,wire+32,64,reply->payload,64);
    if (result!=64) { d->poisoned=1; return -6; }
    reply->capture_sequence=sequence; reply->peer_ip=d->peer_ip;
    reply->peer_port=d->peer_port; reply->local_port=d->local_port;
    if (word(reply->payload+48) || word(reply->payload+44)) d->poisoned=1;
    return 64;
}
