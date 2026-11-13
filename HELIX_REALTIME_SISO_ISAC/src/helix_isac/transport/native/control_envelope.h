#ifndef HELIX_CONTROL_ENVELOPE_H
#define HELIX_CONTROL_ENVELOPE_H
#include <stddef.h>
#include <stdint.h>
/* A reply requires this explicit destination. The legacy last-peer sender is
 * not a valid implementation. No DMA, MMIO, RF, reset or platform API here. */
struct hrd_reply {
    unsigned char payload[64];
    uint64_t capture_sequence;
    uint32_t peer_ip;
    uint16_t peer_port, local_port;
};
size_t hrd_size(void);
int hrd_init(void *state, size_t size, void *hrc_service, uint64_t first_sequence,
             uint32_t peer_ip, uint16_t peer_port, uint16_t local_port);
/* Supply actual received bytes, never DMA capacity or guessed length.
 * Returns 64 with an explicit peer reply, negative on rejection; no retries. */
int hrd_handle(void *state, const unsigned char *wire, size_t length, struct hrd_reply *reply);
void hrd_send_failed(void *state);
#endif
