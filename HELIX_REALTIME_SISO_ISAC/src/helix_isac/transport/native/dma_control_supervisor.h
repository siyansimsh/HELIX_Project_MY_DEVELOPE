#ifndef HELIX_DMA_CONTROL_SUPERVISOR_H
#define HELIX_DMA_CONTROL_SUPERVISOR_H
#include "dma_tx_owner.h"
enum hds_phase { HDS_ZERO,HDS_IDLE,HDS_RX,HDS_TX,HDS_FAULT };
enum hds_reason { HDS_API=1,HDS_CLOCK,HDS_RX_ERROR,HDS_TX_ERROR,HDS_TIMEOUT,HDS_CONTROL,HDS_WIRE_ERROR,HDS_CANCEL,HDS_ERROR_REPLY };
typedef uint64_t (*hds_now_fn)(void *);
struct hds_supervisor {
 struct hdrx_owner *rx;struct hdtx_owner *tx;void *transaction;
 hds_now_fn now;void *context;
 uint64_t lifetime,sequence,last_time,deadline,completed,failed_pending;
 uint32_t budget_us,phase,fault,busy,in_hct;
};
/* Single actor. Real IRQs must defer to this actor, never call these APIs in
 * parallel. All owners/storage/callbacks must outlive it. Budget<=25000us is
 * measured from observed RX completion, not Host send or physical RX arrival.
 * Stop/fault is sticky and does not reset or quiesce hardware. */
int hds_init(struct hds_supervisor *,struct hdrx_owner *,struct hdtx_owner *,void *,hds_now_fn,void *,uint32_t);
int hds_arm(struct hds_supervisor *);
int hds_step(struct hds_supervisor *);
int hds_wire_event(struct hds_supervisor *,uint64_t,uint64_t,int);
int hds_stop(struct hds_supervisor *);
#endif
