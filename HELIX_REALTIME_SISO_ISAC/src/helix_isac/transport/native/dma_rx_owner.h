#ifndef HELIX_DMA_RX_OWNER_H
#define HELIX_DMA_RX_OWNER_H
#include <stddef.h>
#include <stdint.h>

#define HDRX_CACHE_LINE 64U
enum hdrx_state { HDRX_ZERO, HDRX_IDLE, HDRX_DMA, HDRX_READY, HDRX_LEASED, HDRX_FAULT };
enum hdrx_flags { HDRX_IOC=1U, HDRX_ERROR=2U, HDRX_IDLE_HW=4U, HDRX_HALTED=8U };
enum hdrx_fault { HDRX_API=1U, HDRX_PREPARE, HDRX_START, HDRX_SNAPSHOT,
                  HDRX_STATUS, HDRX_LENGTH, HDRX_CACHE, HDRX_CANCEL, HDRX_CONTROL };
struct hdrx_completion { uint32_t flags, raw_status, actual_length; };
struct hdrx_ops {
 void *context;
 uint64_t dma_first, dma_last;
 uint32_t max_transfer;
 int (*prepare)(void *, unsigned char *, size_t);
 int (*start)(void *, uint64_t, size_t);
 int (*snapshot)(void *, struct hdrx_completion *);
 int (*complete)(void *, unsigned char *, size_t);
};
struct hdrx_view {
 const unsigned char *data;
 size_t length;
 uint64_t lifetime, transfer;
};
/* Single CPU actor only. Zero-initialize once; never clear/reinitialize a live
 * or faulted owner. No ISR may call these APIs. Callbacks must not reenter.
 * Buffer and mapping must be exclusively owned for this whole lifetime, with
 * no metadata sharing its cache lines and no CPU access while HDRX_DMA.
 * max_packet must cover every possible upstream packet BEFORE arming DMA.
 * A software length check cannot repair a stream packet larger than capacity.
 * CPU->DMA address translation is supplied by the caller, never inferred. */
struct hdrx_owner {
 struct hdrx_ops ops;
 unsigned char *buffer;
 uint64_t dma_address, lifetime, transfer;
 size_t capacity, max_packet, actual_length;
 uint32_t state, fault, raw_status, busy;
};
int hdrx_init(struct hdrx_owner *, unsigned char *, uint64_t dma_address,
              size_t capacity, size_t max_packet, uint64_t lifetime,
              const struct hdrx_ops *);
int hdrx_start(struct hdrx_owner *);
/* 0 pending, 1 ready, -1 sticky fault. Polling has no wait loop/deadline.
 * The supervisor must call abort on stop/timeout; abort does not quiesce DMA. */
int hdrx_poll(struct hdrx_owner *);
int hdrx_take(struct hdrx_owner *, struct hdrx_view *);
int hdrx_release(struct hdrx_owner *, const struct hdrx_view *);
int hdrx_abort(struct hdrx_owner *);
/* Sticky fail-stop: no reset/rebind/reuse API. Recovery requires coordinated
 * TX/RX hardware quiescence and a distinct externally established lifetime. */
int hdrx_poison(struct hdrx_owner *, enum hdrx_fault);
#endif
