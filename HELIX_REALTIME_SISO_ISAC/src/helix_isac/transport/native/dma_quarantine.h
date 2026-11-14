#ifndef HELIX_DMA_QUARANTINE_H
#define HELIX_DMA_QUARANTINE_H
#include "ps_mixed_supervisor.h"

enum hdq_phase { HDQ_ZERO,HDQ_READY,HDQ_STOPPING,HDQ_HALTED,HDQ_FAILED };
enum hdq_fault { HDQ_API=1U,HDQ_IO=2U,HDQ_CLOCK=4U,HDQ_TIMEOUT=8U,
                 HDQ_EXHAUSTED=16U,HDQ_CONFIG=32U,HDQ_REENTRY=64U };
struct hdq_io {
 void *context,*rx_context,*tx_context;
 int (*read)(void *,uint32_t offset,uint32_t *);
 int (*write)(void *,uint32_t offset,uint32_t value);
};
struct hdq_diagnostics {
 uint64_t lifetime,deadline,last_time;
 uint32_t phase,fault,isolated,polls,io_calls,stop_calls,stable_halts;
 uint32_t tx_cr,tx_sr,rx_cr,rx_sr,errors_seen,stop_written;
};
size_t hdq_size(void);
/* Zero storage once; same actor as a pristine, wire-attached HMS. Installs
 * gates around BOTH existing DMA ops before the first arm. No device access.
 * Raw backends and allocations remain exclusive for the entire lifetime;
 * retain no independent raw-ops caller. No IRQ/reentry or CPU-reset recovery.
 * read/write must complete in bounded time; polling cannot abort stalled AXI.
 * The stop budget (1..25000us) is separate from application reply timing. */
int hdq_bind(void *,size_t,struct hms_supervisor *,const struct hdq_io *,
             uint32_t budget_us,uint32_t max_polls);
/* Closes both gates and poisons HMS BEFORE device access; clears RS and IRQ
 * enables on both channels without reset, SR W1C, LENGTH or cache/buffer I/O.
 * Idempotent request; never retries an uncertain write. Returns 0 stopping,
 * 1 already HALTED, -1 sticky failure. Calls on an unbound object do no I/O. */
int hdq_stop(void *);
/* 0 pending, 1 two consecutive sweeps observed both RS=0 and Halted=1,
 * -1 failed. READY + HMS_FAULT starts isolation automatically. Each poll has
 * at most four register reads. Idle/IOC/software ring state are insufficient.
 * HALTED never releases buffers, credits a reply, drains PL, or proves RF_STOP.
 * There is intentionally no resume/reset/rebind/reclaim API. */
int hdq_poll(void *);
int hdq_diagnostics(void *,struct hdq_diagnostics *);
#endif
