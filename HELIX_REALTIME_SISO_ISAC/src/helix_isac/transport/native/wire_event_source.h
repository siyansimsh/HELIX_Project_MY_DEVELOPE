#ifndef HELIX_WIRE_EVENT_SOURCE_H
#define HELIX_WIRE_EVENT_SOURCE_H
#include <stddef.h>
#include <stdint.h>
typedef uint64_t (*hwe_now_fn)(void *);
typedef int (*hwe_read_fn)(void *,uint32_t,uint64_t,uint32_t *);
typedef int (*hwe_write_fn)(void *,uint32_t,uint32_t,uint64_t);
/* Single actor, zero storage once; no rebind/reset/adoption or ISR API.
 * Callbacks must attest their own transport result. A CPU MMIO completion
 * does not by itself expose AXI RRESP/BRESP. No physical address is inferred. */
size_t hwe_size(void);
int hwe_init(void *,size_t,uint64_t,uint32_t,hwe_now_fn,hwe_read_fn,hwe_write_fn,void *);
int hwe_bind(void *,uint64_t deadline);
/* Attest an already-bound idle source before attaching a supervisor. */
int hwe_ready(void *,uint64_t lifetime,uint64_t next_sequence,uint64_t deadline);
/* Commit all96 bytes and verify immutable readback before admitting DMA.
 * This binds even identical capture sequences to this exact reply payload. */
int hwe_begin(void *,const unsigned char *packet,size_t,uint64_t deadline);
/* 0 pending/no new event, 1 one exact event, -1 sticky failure. Success
 * requires a frozen bank tying accepted HRT header to owner digital TERM.
 * Outputs remain untouched unless a new event is validated. */
int hwe_poll(void *,uint64_t deadline,uint64_t *lifetime,uint64_t *sequence);
/* ACK only after DMA and HCT retirement. Failed ACK forbids replay/rebind. */
int hwe_ack(void *,uint64_t sequence,uint64_t deadline);
int hwe_poison(void *);
int hwe_diagnostics(void *,uint32_t *,uint32_t *,uint32_t *,uint64_t *,uint32_t bank[32]);
#endif
