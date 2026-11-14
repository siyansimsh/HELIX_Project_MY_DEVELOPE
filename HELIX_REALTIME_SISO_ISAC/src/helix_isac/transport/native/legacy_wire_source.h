#ifndef HELIX_LEGACY_WIRE_SOURCE_H
#define HELIX_LEGACY_WIRE_SOURCE_H
#include <stddef.h>
#include <stdint.h>
typedef uint64_t (*hle_now_fn)(void *);
typedef int (*hle_read_fn)(void *,uint32_t,uint64_t,uint32_t *);
typedef int (*hle_write_fn)(void *,uint32_t,uint32_t,uint64_t);
/* Poll-only single actor. Explicit logical CSR callbacks, no address, GIC,
 * DMA or hardware reset. Zero once; no rebind or adoption of old counters.
 * lifetime, RX transfer and global TX sequence are distinct identities. */
size_t hle_size(void);
int hle_init(void *,size_t,uint64_t,uint32_t,hle_now_fn,hle_read_fn,hle_write_fn,void *);
int hle_bind(void *,uint64_t deadline);
int hle_begin(void *,uint64_t rx_ticket,uint64_t tx_sequence,const unsigned char *,size_t,uint64_t deadline);
/* One exact event only; outputs untouched on pending/failure. */
int hle_poll(void *,uint64_t deadline,uint64_t *life,uint64_t *ticket,uint64_t *tx_sequence);
/* Only after HPR and TX owner retirement, never IOC alone or peer ACK. */
int hle_ack(void *,uint64_t ticket,uint64_t tx_sequence,uint64_t deadline);
int hle_poison(void *);
int hle_diagnostics(void *,uint32_t *,uint32_t *,uint32_t *,uint64_t *,uint32_t bank[32]);
#endif
