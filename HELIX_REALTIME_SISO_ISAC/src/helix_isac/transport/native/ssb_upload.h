#ifndef HELIX_SSB_UPLOAD_H
#define HELIX_SSB_UPLOAD_H
#include "ps_rx_dispatch.h"
enum hsu_phase { HSU_ZERO,HSU_IDLE,HSU_ACK,HSU_RECEIVE,HSU_LOADING,HSU_READY,HSU_FAULT };
enum hsu_fault { HSU_API=1,HSU_FORMAT,HSU_IDENTITY,HSU_CONTENT,HSU_LENGTH,HSU_CLOCK,
                 HSU_TIMEOUT,HSU_IO,HSU_REENTRY,HSU_CANCEL };
struct hsu_ops {
 void *context;
 uint64_t (*now)(void *);
 int (*enter_mode)(void *,uint64_t lifetime,uint64_t upload,size_t total,uint64_t deadline);
 int (*load_begin)(void *,const unsigned char *,size_t,uint64_t deadline);
 int (*load_poll)(void *,uint64_t deadline);
 int (*leave_mode)(void *,uint64_t deadline);
 void (*abort)(void *);
};
struct hsu_diagnostic {
 uint64_t lifetime,upload,request_ticket,ack_tx,next_rx,deadline,last_time;
 uint32_t total,received,packets,phase,fault,mode_entered,load_started,load_completed,mode_left,abort_calls;
};
size_t hsu_size(void);
/* Single actor, one immutable canonical SSB profile and one upload per life.
 * Source and reserved destination must stay exclusive and immutable as owned;
 * destination is separate, 64-byte aligned/capacity, <=262144 canonical bytes,
 * nonzero multiple16. No heap, device I/O or callback during init.
 * enter_mode must attest drained queues/peer binding + bulk path MAX8192
 * readback BEFORE ACK publication. Current PS127 top cannot attest this.
 * Loader is a separate nonblocking DMA1/LBM contract; no original synchronous
 * recvUDP/loadSSB/SendPacketsDMA is called. All callbacks must be bounded. */
int hsu_init(void *,size_t,const unsigned char *canonical,size_t total,
              unsigned char *reserved,size_t capacity,uint64_t lifetime,uint64_t upload,
              uint32_t budget_us,const struct hsu_ops *);
/* Exact actual command datagram, parser ABI unchanged. Config/upload deadline
 * <=1s is separate from application P3; ACK must retire within min(25ms,budget).
 * Returns0 with prepared ACK16. Caller publishes through its ordinary owned
 * TX/MAC path only after success. No direct send/DMA or implicit FAILED reply. */
int hsu_prepare(void *,const unsigned char *,size_t,uint64_t request_rx_ticket,uint64_t ack_tx_sequence);
/* Caller must have observed exact DMA + fault-free MAC retirement, not IOC or
 * Host ACK. Validate same-life/ticket/sequence/ASCII4/value16; zero/mismatch
 * fails closed. No upload data is consumed before this completion barrier. */
int hsu_ack_complete(void *,const struct hpr_reply *,uint64_t tx_sequence,int success);
/* Whole completed datagrams, ordered owner tickets. Exact original Host8192
 * segmentation (last remainder), byte-for-byte canonical match BEFORE copy.
 * No strlen/tail parsing; bulk bytes are never interpreted as ASCII or HRE.
 * No per-packet nonce exists in the legacy wire format: content/ticket scope
 * is attested here, network peer/freshness and mode binding remain external. */
int hsu_ingest(void *,const struct hdrx_view *);
/* 0 pending,1 READY,-1 fault. Begin once only after full canonical contents;
 * later poll attests loader complete, then restores mode before READY.
 * No second success ACK (legacy Host does not wait for one). Next commands
 * must remain queued until READY. Fault never clears/reuses uncertain storage. */
int hsu_step(void *);
int hsu_abort(void *);
int hsu_diagnostics(void *,struct hsu_diagnostic *);
#endif
