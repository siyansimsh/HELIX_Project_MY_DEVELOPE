#ifndef HELIX_MIXED_WIRE_SOURCE_H
#define HELIX_MIXED_WIRE_SOURCE_H
#include "ps_mixed_supervisor.h"
#include "wire_event_source.h"
#include "legacy_wire_source.h"
struct hmw_source {
 void *control,*legacy;
 struct hpr_reply reply;
 uint64_t lifetime,next_tx,tx_sequence,last_rx;
 uint32_t initialized,bound,active,delivered,fault;
};
/* Fresh zeroed source storage only. This adapter initializes and binds both
 * existing consumers with one lifetime. Raw callbacks remain explicitly
 * supplied logical transports; no base, GIC, hardware reset or MMIO inferred.
 * HWE returns a control sequence, translated through this committed reply's
 * explicit tuple to global TX sequence. LWE returns RX and global TX itself.
 * Storage and buffers must outlive the single supervisor actor. */
int hmw_init(struct hmw_source *,void *control,size_t,void *legacy,size_t,uint64_t,uint32_t,
 hwe_now_fn,hwe_read_fn,hwe_write_fn,void *,hle_now_fn,hle_read_fn,hle_write_fn,void *);
int hmw_ops(struct hmw_source *,struct hms_wire_ops *);
#endif
