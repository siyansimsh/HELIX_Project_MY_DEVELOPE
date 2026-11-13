#ifndef HELIX_REGISTER_RPC_SERVICE_H
#define HELIX_REGISTER_RPC_SERVICE_H
#include <stddef.h>
#include <stdint.h>

/* Portable candidate, not linked into deployed firmware. No MMIO addresses.
 * Caller owns peer filtering, a single actor and an explicitly bound lifetime.
 * exchange returns 0 only after a real bus response; it MUST enforce deadline.
 * Raw Xil_Out32/send-success alone cannot supply an AXI response here. */
typedef uint64_t (*hrc_now)(void *context);
typedef int (*hrc_exchange)(void *context, uint32_t operation, uint32_t window,
                          uint32_t offset, uint32_t value, uint32_t strobe,
                          uint64_t deadline, uint32_t *data, uint32_t *response);
size_t hrc_service_size(void);
int hrc_init(void *state, size_t size, uint64_t instance, uint64_t session,
             hrc_now now, hrc_exchange exchange, void *context);
/* Returns 64 for a reply, 0 for an unparseable datagram, -1 for invalid API use.
 * A rejected/replayed/late command is never automatically retried or adopted. */
int hrc_handle(void *state, const unsigned char *request, size_t length,
               unsigned char *reply, size_t capacity);
int hrc_offset_allowed(uint32_t operation, uint32_t window, uint32_t offset);
#endif
