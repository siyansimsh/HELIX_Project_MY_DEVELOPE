#ifndef HELIX_LBM_LOADER_H
#define HELIX_LBM_LOADER_H
#include <stddef.h>
#include <stdint.h>
#include "xaxidma.h"
enum hll_phase {HLL_ZERO,HLL_UNBOUND,HLL_READY,HLL_RESET_WAIT,HLL_DMA,HLL_SETTLE,HLL_COMPLETE,HLL_FAULT,HLL_STOPPING,HLL_HALTED};
enum hll_fault {HLL_OK,HLL_API,HLL_TIME,HLL_GPIO,HLL_DEVICE,HLL_SUBMIT,HLL_CANCEL,HLL_REENTRY};
typedef uint64_t (*hll_now_fn)(void *);
typedef int (*hll_gpio_fn)(void *,uint32_t,uint32_t,uint64_t);
struct hll_ops {void *context;hll_now_fn now;hll_gpio_fn gpio;};
struct hll_config {
 XAxiDma *dma;const unsigned char *source;uint64_t dma_address;
 size_t capacity,total;uint32_t budget_us,max_polls;struct hll_ops ops;
};
struct hll_diagnostic {
 uint64_t dma_address,last_time,deadline,wait_until,stop_deadline;
 size_t capacity,total,submitted,completed;
 uint32_t phase,fault,last_status,starts,acknowledged,stop_calls,stable_halt,isolated,cleanup_errors,polls,stop_polls;
};
/* Caller owns an initialized, exclusive historical TX DMA1 (not DMA0), a
 * separate cache-line-exclusive immutable upload arena and a bounded GPIO
 * callback. CPU-to-DMA mapping is explicit; init performs no I/O. Bind reads
 * only, refuses stale IRQ/error/config, never resets or adopts a running DMA.
 * GPIO pins are PS EMIO80 START,81 LOAD,82 LOOPBACK,83 RESET. No GPIO backend,
 * clock attestation, DMA initialization, IRQ setup or hardware authority is
 * supplied by this component. A fresh lifetime accepts exactly one upload.
 * begin/poll are signature-compatible with HSC loader callbacks. Each poll
 * has bounded work and at most one SDK submit; no sleeps or Busy loops.
 * DMA chunks <=8192 satisfy the pinned 14-bit BTT limit. Full exclusive arena
 * is flushed once. IOC+IDLE is required per chunk; errors never ACK success.
 * RESET hold10us and post-IOC settle1000us retain the reference timing minima,
 * but do not prove LBM FIFO occupancy or physical clock-domain settling.
 * Abort closes GPIO gates and clears only DMA1 TX RS once. Never reset/clear
 * error state/release storage. Coordinator must continue poll_stop until
 * isolated=1; HSC's DMA0 stop does not poll this second hardware engine. */
size_t hll_size(void);
int hll_init(void *,size_t,const struct hll_config *);
int hll_bind(void *);
int hll_begin(void *,const unsigned char *,size_t,uint64_t);
int hll_poll(void *,uint64_t);
void hll_abort(void *);
int hll_poll_stop(void *,uint64_t);
int hll_diagnostics(void *,struct hll_diagnostic *);
#endif
