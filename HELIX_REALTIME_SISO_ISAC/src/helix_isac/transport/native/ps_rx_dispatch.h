#ifndef HELIX_PS_RX_DISPATCH_H
#define HELIX_PS_RX_DISPATCH_H
#include "dma_rx_owner.h"

enum hpr_phase { HPR_ZERO,HPR_IDLE,HPR_RX,HPR_DISPATCH,HPR_REPLY,HPR_FAULT };
enum hpr_kind { HPR_NONE,HPR_ASCII,HPR_CONTROL };
enum hpr_fault { HPR_API=1,HPR_RX_ERROR,HPR_FORMAT,HPR_CONSUMER,HPR_CANCEL,HPR_COMPLETION };
/* Synchronous original-command adapter. It must capture at most one original
 * sendUDPcmd u32 into reply/value, without starting DMA or sending from the
 * handler. No IRQ/reentrancy or other actor may own the RX/TX allocations.
 * Parsing already succeeded; the adapter still receives only actual bytes.
 * Physical handler/cache/MMIO/clock bounds and TX routing remain external. */
typedef int (*hpr_ascii_fn)(void *,const unsigned char *,size_t,uint32_t *,uint32_t *);
struct hpr_reply {
 const unsigned char *data;
 size_t length;
 uint64_t lifetime,transfer,control_sequence;
 uint32_t kind;
};
struct hpr_dispatch {
 struct hdrx_owner *rx;void *transaction;unsigned char *output;size_t capacity;
 hpr_ascii_fn ascii;void *context;
 struct hpr_reply reply;
 uint64_t ascii_dispatched,ascii_no_reply,control_dispatched,reply_completed,failed_pending;
 uint32_t phase,fault,busy,in_hct;
};
/* Zero once; single actor. Existing RX max_packet must cover both HRE96 and
 * ASCII127, and upstream must never exceed it. Reserved aligned RX storage is
 * separately owned. Reply allocation stays owned through exact completion;
 * its CPU/DMA mapping, TX cache/owner and MAC completion attestation must be
 * supplied by the SoC supervisor. No hardware/MMIO is touched by init. */
int hpr_init(struct hpr_dispatch *,struct hdrx_owner *,void *transaction,
             unsigned char *reply,size_t capacity,hpr_ascii_fn,void *context);
int hpr_arm(struct hpr_dispatch *);
/* 0 waiting or consumed command with no reply, 1 reply lease, -1 sticky fault.
 * Never reads RX capacity/tail as packet bytes. Never falls back from bad HRE
 * to ASCII or vice versa. Poll itself has no deadline or hardware stop. */
int hpr_step(struct hpr_dispatch *);
int hpr_take(struct hpr_dispatch *,struct hpr_reply *);
/* Call only after exact same-frame DMA + fault-free MAC completion, not IOC
 * alone or peer ACK. All fields must match. RX release is not TX completion. */
int hpr_finish(struct hpr_dispatch *,const struct hpr_reply *,int success);
int hpr_stop(struct hpr_dispatch *);
#endif
