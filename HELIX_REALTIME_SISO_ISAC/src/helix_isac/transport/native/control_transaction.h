#ifndef HELIX_CONTROL_TRANSACTION_H
#define HELIX_CONTROL_TRANSACTION_H
#include <stddef.h>
#include <stdint.h>
/* Reusable single-actor C glue: HRE -> HRC/AXM -> HRT. Buffers are caller-owned
 * and must outlive this state. AXM must already have an explicitly bound fresh
 * lifetime. No DMA, physical addresses, interrupt or network APIs are supplied. */
size_t hct_size(void);
int hct_init(void *state,size_t size,void *backend,void *service,size_t service_size,
              void *dispatch,size_t dispatch_size,uint64_t instance,uint64_t session,
              uint64_t first_sequence,uint32_t peer_ip,uint16_t peer_port,uint16_t local_port);
/* Actual received length is mandatory. On success returns96, one pending HRT;
 * failure leaves output and sequence untouched and poisons this service. */
int hct_handle(void *state,const unsigned char *received,size_t received_length,
                unsigned char *output,size_t capacity,uint64_t *sequence);
/* External owner attests this exact reply's fault-free TX completion. This is
 * not a peer ACK. Wrong/missing/failed completion never permits a replay. */
int hct_tx_complete(void *state,uint64_t sequence,int completed_without_fault);
int hct_diagnostics(void *state,uint32_t *faulted,uint32_t *pending,uint64_t *sequence);
#endif
