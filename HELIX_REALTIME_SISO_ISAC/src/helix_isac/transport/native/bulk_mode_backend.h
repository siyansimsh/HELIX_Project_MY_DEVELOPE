#ifndef HELIX_BULK_MODE_BACKEND_H
#define HELIX_BULK_MODE_BACKEND_H
#include <stddef.h>
#include <stdint.h>
typedef uint64_t (*hbm_now_fn)(void *);
typedef int (*hbm_read_fn)(void *,uint32_t,uint64_t,uint32_t *);
typedef int (*hbm_write_fn)(void *,uint32_t,uint32_t,uint64_t);
enum hbm_phase { HBM_ZERO,HBM_UNBOUND,HBM_IDLE,HBM_BULK,HBM_FAULT };
enum hbm_fault { HBM_API=1,HBM_CLOCK,HBM_TIMEOUT,HBM_IO,HBM_IDENTITY,HBM_STATUS,HBM_REENTRY,HBM_CANCEL };
struct hbm_diagnostic {
 uint64_t lifetime,upload,last_time;
 uint32_t phase,fault,total,calls,enter_attempted,leave_attempted;
};
size_t hbm_size(void);
/* Zero once, one actor, no heap/device I/O in init. The caller supplies a
 * deadline-bounded transport to the logical PBM1 UDP-domain target. No PS
 * address, CPU AXI abort, clock converter, GIC or BOOT identity is inferred.
 * bind requires pristine hardware, never adopts a previously bound mode. */
int hbm_init(void *,size_t,uint64_t lifetime,uint32_t max_calls,
             hbm_now_fn,hbm_read_fn,hbm_write_fn,void *context);
int hbm_bind(void *,uint64_t deadline);
int hbm_enter(void *,uint64_t lifetime,uint64_t upload,size_t total,uint64_t deadline);
int hbm_poll(void *,uint64_t deadline);
/* Caller must already attest S2MM ownership/IOC/cache and DMA1 loader done.
 * PBM1 remaining==0 only attests stream drain. No retry of uncertain writes,
 * reset, abort-write, rearm, mode adoption or automatic LEAVE on failure. */
int hbm_leave(void *,uint64_t deadline);
int hbm_abort(void *);
int hbm_diagnostics(void *,struct hbm_diagnostic *);
#endif
