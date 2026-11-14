#ifndef HELIX_PS_FAULT_SCHEDULER_H
#define HELIX_PS_FAULT_SCHEDULER_H
#include "platform_fault_guard.h"
#include "dma_quarantine.h"
enum hfs_reason { HFS_PLATFORM=1,HFS_MONITOR,HFS_DMA,HFS_CANCEL,HFS_API,HFS_REENTRY };
enum hfs_error { HFS_MONITOR_ERROR=1U,HFS_DMA_ERROR=2U,HFS_API_ERROR=4U,HFS_REENTRY_ERROR=8U };
struct hfs_diagnostic { uint64_t lifetime;uint32_t bound,stopped,reason,errors,stop_requests; };
size_t hfs_size(void);
/* One actor exclusively calls this scheduler after initialization, including
 * PFS polling, arm/step/cancel and DMA-stop polling. No raw HPR/HMS/HPF/HDQ
 * caller or IRQ access. Zero once, aligned to max_align_t, before first arm.
 * Internal guard + quarantine storage is included in hfs_size(). Uses HMS's
 * clock for both components. No MMIO during init; device mapping/AXI abort,
 * callback boundedness, clock/reset identity and GIC remain external. */
int hfs_init(void *,size_t,struct hms_supervisor *,const struct hdq_io *,
             uint32_t stop_budget_us,uint32_t max_stop_polls,uint32_t max_pfs_calls,
             hpf_read_fn,hpf_write_fn,void *pfs_context);
int hfs_bind(void *,uint64_t deadline);
int hfs_arm(void *,uint64_t deadline);
int hfs_step(void *,uint64_t deadline);
/* IRQ/local fault closes RX/TX gates and requests both stops before the PFS
 * read callback returns to the guard, thus before any nonce/bank reads.
 * 0 healthy, 1 stopped but bank or dual Halted pending, 2 both observed,
 * -1 sticky monitor/DMA/API error. Even after one diagnostic path fails the
 * other may progress on later polls. No rearm, reclaim or completion credit.
 * Each poll uses the guard's call bound plus at most one DMA stop/sweep.
 * Physical RF_STOP, FIFO drain and memory reclamation are not qualified. */
int hfs_poll(void *,uint64_t deadline);
int hfs_stop(void *);
int hfs_diagnostics(void *,struct hfs_diagnostic *,struct hpf_diagnostic *,struct hdq_diagnostics *);
#endif
