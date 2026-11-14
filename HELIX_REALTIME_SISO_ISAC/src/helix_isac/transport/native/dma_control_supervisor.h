#ifndef HELIX_DMA_CONTROL_SUPERVISOR_H
#define HELIX_DMA_CONTROL_SUPERVISOR_H
#include "dma_tx_owner.h"
enum hds_phase { HDS_ZERO,HDS_IDLE,HDS_RX,HDS_TX,HDS_FAULT };
enum hds_reason { HDS_API=1,HDS_CLOCK,HDS_RX_ERROR,HDS_TX_ERROR,HDS_TIMEOUT,HDS_CONTROL,HDS_WIRE_ERROR,HDS_CANCEL,HDS_ERROR_REPLY };
typedef uint64_t (*hds_now_fn)(void *);
struct hds_wire_ops {
 void *context;
 int (*attest)(void *,uint64_t,uint64_t,uint64_t);
 int (*prepare)(void *,const unsigned char *,size_t,uint64_t,uint64_t,uint64_t);
 int (*poll)(void *,uint64_t,uint64_t *,uint64_t *);
 int (*ack)(void *,uint64_t,uint64_t);
 void (*abort)(void *);
};
struct hds_supervisor {
 struct hdrx_owner *rx;struct hdtx_owner *tx;void *transaction;
 hds_now_fn now;void *context;
 uint64_t lifetime,sequence,last_time,deadline,completed,failed_pending;
 uint32_t budget_us,phase,fault,busy,in_hct;
 struct hds_wire_ops wire;
 uint32_t wire_bound,wire_aborted;
};
/* Single actor. Real IRQs must defer to this actor, never call these APIs in
 * parallel. All owners/storage/callbacks must outlive it. Budget<=25000us is
 * measured from observed RX completion, not Host send or physical RX arrival.
 * Stop/fault is sticky and does not reset or quiesce hardware. */
int hds_init(struct hds_supervisor *,struct hdrx_owner *,struct hdtx_owner *,void *,hds_now_fn,void *,uint32_t);
/* Attach once before the first arm. Attestation and every wire callback are
 * bounded by the same clock/deadline contract. prepare must finish immutable
 * packet commit/readback before TX cache prepare and the MM2S start callback.
 * poll->owner retirement->ack runs in this actor. abort does no hardware I/O.
 * With an attached source, the manual hds_wire_event entry is forbidden. */
int hds_attach_wire(struct hds_supervisor *,const struct hds_wire_ops *,uint64_t);
int hds_arm(struct hds_supervisor *);
int hds_step(struct hds_supervisor *);
int hds_wire_event(struct hds_supervisor *,uint64_t,uint64_t,int);
int hds_stop(struct hds_supervisor *);
#endif
