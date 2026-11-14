#ifndef HELIX_PLATFORM_FAULT_GUARD_H
#define HELIX_PLATFORM_FAULT_GUARD_H
#include "ps_mixed_supervisor.h"
typedef uint64_t (*hpf_now_fn)(void *);
typedef int (*hpf_read_fn)(void *,uint32_t,uint64_t,uint32_t *);
typedef int (*hpf_write_fn)(void *,uint32_t,uint32_t,uint64_t);
struct hpf_diagnostic {
 uint32_t monitor_fault,stopped,bank_valid,last_status,local_faults,stop_io_calls,bank[14];
 uint64_t lifetime;
};
/* Single actor only, after HMS wire attachment and before its first arm.
 * Raw callbacks must attest logical AXI responses and their own boundedness.
 * A real ISR must defer to this actor; this API is not an ISR/GIC driver.
 * IRQ stops HMS BEFORE snapshot reads, including when UDP is stopped.
 * Later poll may collect a delayed immutable bank, without rearming HMS.
 * No reset/rebind/ACK, physical base, hardware quiescence or RF_STOP. */
size_t hpf_size(void);
int hpf_init(void *,size_t,struct hms_supervisor *,uint32_t,hpf_now_fn,hpf_read_fn,hpf_write_fn,void *);
int hpf_bind(void *,uint64_t deadline);
/* 0 clean, 1 stopped/bank pending, 2 stopped/bank validated, -1 monitor error.
 * Bank owner counters are observations, never application completion credit. */
int hpf_poll(void *,uint64_t deadline);
int hpf_arm(void *,uint64_t deadline);
int hpf_step(void *,uint64_t deadline);
int hpf_stop(void *);
int hpf_diagnostics(void *,struct hpf_diagnostic *);
#endif
