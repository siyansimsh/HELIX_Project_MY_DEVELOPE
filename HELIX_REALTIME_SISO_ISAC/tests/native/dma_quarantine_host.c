/* Test-only visibility into real owner gates, never a hardware backend. */
#include "dma_quarantine.h"
int hdq_host_gate(struct hms_supervisor *s,uint32_t side,uint32_t stage){
 struct hdrx_ops *o=side?&s->tx->ops:&s->dispatch->rx->ops;
 unsigned char *buffer=side?s->tx->buffer:s->dispatch->rx->buffer;
 size_t capacity=side?s->tx->capacity:s->dispatch->rx->capacity;
 uint64_t address=side?s->tx->dma_address:s->dispatch->rx->dma_address;
 struct hdrx_completion c={0};
 switch(stage){
 case 0:return o->prepare(o->context,buffer,capacity);
 case 1:return o->start(o->context,address,4);
 case 2:return o->snapshot(o->context,&c);
 case 3:return o->complete(o->context,buffer,capacity);
 default:return -1;
 }
}
void *hdq_host_context(struct hms_supervisor *s,uint32_t side){return side?s->tx->ops.context:s->dispatch->rx->ops.context;}
void hdq_host_abort(struct hms_supervisor *s,void (*abort_fn)(void *)){s->wire.abort=abort_fn;}
