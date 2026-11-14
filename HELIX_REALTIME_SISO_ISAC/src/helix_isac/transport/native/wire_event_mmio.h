#ifndef HELIX_WIRE_EVENT_MMIO_H
#define HELIX_WIRE_EVENT_MMIO_H
#include "wire_event_source.h"
struct hwe_mmio { uintptr_t base;size_t span;hwe_now_fn now;void *clock_context;uint32_t initialized; };
/* Explicit mapped base/attributes and current deployment must be attested
 * externally. No address discovery or BOOT identity gate. These callbacks
 * attest a returned CPU access plus readback/deadline, not AXI RRESP/BRESP.
 * Platform abort handling and stalled-MMIO preemption are not supplied. */
int hwe_mmio_init(struct hwe_mmio *,uintptr_t,size_t,hwe_now_fn,void *);
int hwe_mmio_read(void *,uint32_t,uint64_t,uint32_t *);
int hwe_mmio_write(void *,uint32_t,uint32_t,uint64_t);
#endif
