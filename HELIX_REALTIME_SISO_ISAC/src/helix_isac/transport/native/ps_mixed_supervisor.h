#ifndef HELIX_PS_MIXED_SUPERVISOR_H
#define HELIX_PS_MIXED_SUPERVISOR_H
#include "ps_rx_dispatch.h"
#include "dma_tx_owner.h"
enum hms_phase { HMS_ZERO,HMS_IDLE,HMS_RX,HMS_TX,HMS_FAULT };
enum hms_reason { HMS_API=1,HMS_CLOCK,HMS_RX_ERROR,HMS_TX_ERROR,HMS_TIMEOUT,HMS_DISPATCH,HMS_WIRE_ERROR,HMS_CANCEL,HMS_ERROR_REPLY };
typedef uint64_t (*hms_now_fn)(void *);
struct hms_wire_ops {
 void *context;
 int (*attest)(void *,uint64_t lifetime,uint64_t next_tx,uint64_t deadline);
 int (*prepare)(void *,const struct hpr_reply *,uint64_t tx_sequence,uint64_t deadline);
 int (*poll)(void *,uint64_t deadline,uint64_t *lifetime,uint64_t *rx_ticket,uint64_t *tx_sequence);
 int (*ack)(void *,uint64_t rx_ticket,uint64_t tx_sequence,uint64_t deadline);
 void (*abort)(void *);
};
struct hms_supervisor {
 struct hpr_dispatch *dispatch;struct hdtx_owner *tx;
 struct hms_wire_ops wire;struct hpr_reply reply;
 hms_now_fn now;void *context;
 uint64_t lifetime,last_time,deadline,tx_sequence,completed,no_reply,retired_before_ack;
 uint32_t budget_us,phase,fault,busy,wire_bound,wire_aborted;
};
/* Single actor, no ISR/reentry or independent HDS/HPR/DMA-owner caller.
 * RX, reply, TX allocations are distinct and exclusively owned. The deadline
 * (<=25000us) starts at observed hdrx READY, before HPR handler dispatch.
 * Empty/no-reply commands consume RX tickets but no global TX sequence.
 * Callbacks must return in bounded time; a software check cannot abort CPU
 * stalled-MMIO. stop/abort poisons software, it does not quiesce DMA/RF. */
int hms_init(struct hms_supervisor *,struct hpr_dispatch *,struct hdtx_owner *,hms_now_fn,void *,uint32_t budget_us);
int hms_attach_wire(struct hms_supervisor *,const struct hms_wire_ops *,uint64_t deadline);
int hms_arm(struct hms_supervisor *);
/* 0 waiting, 1 exact reply completed, 2 command completed without reply,
 * -1 sticky failure. DMA IOC alone never retires HPR or TX storage. */
int hms_step(struct hms_supervisor *);
int hms_stop(struct hms_supervisor *);
#endif
