#ifndef HELIX_DMA_TX_OWNER_H
#define HELIX_DMA_TX_OWNER_H
#include "dma_rx_owner.h"
enum hdtx_state { HDTX_ZERO,HDTX_IDLE,HDTX_FILL,HDTX_DMA,HDTX_WIRE,HDTX_DONE,HDTX_FAULT };
struct hdtx_lease { unsigned char *data;size_t capacity;uint64_t lifetime,transfer; };
struct hdtx_owner {
 struct hdrx_ops ops;
 unsigned char *buffer;
 uint64_t dma_address,lifetime,transfer,sequence,next_sequence;
 size_t capacity,max_message,length;
 uint32_t state,fault,busy,wire_seen,raw_status;
};
/* Zero once; exclusive aligned allocation, single actor, no ISR access. The
 * callback contract is identical to RX except complete does no invalidation
 * for a DMA-read buffer. No CPU writes after submit until exact retirement.
 * MM2S IOC does not prove MAC TERM, peer delivery or RF_STOP. */
int hdtx_init(struct hdtx_owner *,unsigned char *,uint64_t,size_t,size_t,uint64_t,uint64_t,const struct hdrx_ops *);
int hdtx_begin(struct hdtx_owner *,struct hdtx_lease *);
int hdtx_submit(struct hdtx_owner *,const struct hdtx_lease *,size_t,uint64_t sequence);
/* 0 pending (including DMA done but no wire event), 1 both done, -1 fault. */
int hdtx_poll(struct hdtx_owner *);
/* Trusted same-frame, fault-free MAC completion, separately bound to this
 * lifetime/sequence. Can precede software polling IOC. Never call from ISR;
 * queue the observation for the single actor. No installed CSR is assumed. */
int hdtx_wire_event(struct hdtx_owner *,uint64_t,uint64_t,int);
int hdtx_retire(struct hdtx_owner *,uint64_t,uint64_t);
int hdtx_abort(struct hdtx_owner *);
#endif
