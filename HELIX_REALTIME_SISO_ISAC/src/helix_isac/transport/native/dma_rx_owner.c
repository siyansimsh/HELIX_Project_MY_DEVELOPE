#include "dma_rx_owner.h"

static int overlaps(uintptr_t a,size_t n,uintptr_t b,size_t m){
 return a<=b ? b-a<n : a-b<m;
}
int hdrx_poison(struct hdrx_owner *s,enum hdrx_fault why){
 if(s && s->state!=HDRX_ZERO){
  if(!s->fault)s->fault=(uint32_t)why;
  s->state=HDRX_FAULT;
 }
 return -1;
}
int hdrx_init(struct hdrx_owner *s,unsigned char *buffer,uint64_t address,
              size_t capacity,size_t max_packet,uint64_t lifetime,const struct hdrx_ops *ops){
 if(!s || s->state!=HDRX_ZERO)return -1;
 if(!buffer || !ops || !ops->prepare || !ops->start || !ops->snapshot || !ops->complete ||
    !lifetime || !capacity || !max_packet || max_packet>capacity || capacity>ops->max_transfer ||
    ((uintptr_t)buffer%HDRX_CACHE_LINE) || (address%HDRX_CACHE_LINE) || (capacity%HDRX_CACHE_LINE) ||
    capacity-1>UINTPTR_MAX-(uintptr_t)buffer || address<ops->dma_first || address>ops->dma_last ||
    capacity-1>ops->dma_last-address || overlaps((uintptr_t)buffer,capacity,(uintptr_t)s,sizeof(*s)))return -1;
 s->ops=*ops;s->buffer=buffer;s->dma_address=address;s->capacity=capacity;s->max_packet=max_packet;
 s->lifetime=lifetime;s->transfer=0;s->actual_length=0;s->fault=0;s->raw_status=0;s->busy=0;s->state=HDRX_IDLE;
 return 0;
}
int hdrx_start(struct hdrx_owner *s){
 int code;
 if(!s || s->state!=HDRX_IDLE || s->busy || s->transfer==UINT64_MAX)return hdrx_poison(s,HDRX_API);
 s->state=HDRX_DMA;s->busy=1;s->actual_length=0;s->raw_status=0;++s->transfer;
 code=s->ops.prepare(s->ops.context,s->buffer,s->capacity);
 if(code || s->state!=HDRX_DMA){s->busy=0;return hdrx_poison(s,HDRX_PREPARE);}
 code=s->ops.start(s->ops.context,s->dma_address,s->capacity);s->busy=0;
 if(code || s->state!=HDRX_DMA)return hdrx_poison(s,HDRX_START);
 return 0;
}
int hdrx_poll(struct hdrx_owner *s){
 struct hdrx_completion c={0,0,0};int code;
 if(s && s->state==HDRX_READY && !s->busy)return 1;
 if(!s || s->state!=HDRX_DMA || s->busy)return hdrx_poison(s,HDRX_API);
 s->busy=1;code=s->ops.snapshot(s->ops.context,&c);s->busy=0;
 s->raw_status=c.raw_status;
 if(code || s->state!=HDRX_DMA)return hdrx_poison(s,HDRX_SNAPSHOT);
 if((c.flags&HDRX_ERROR) || (c.flags&~15U))return hdrx_poison(s,HDRX_STATUS);
 if(!(c.flags&HDRX_IOC))return 0; /* capacity register is not actual length yet */
 if(!(c.flags&HDRX_IDLE_HW) || (c.flags&HDRX_HALTED))return hdrx_poison(s,HDRX_STATUS);
 s->actual_length=c.actual_length;
 if(!c.actual_length || c.actual_length>s->max_packet)return hdrx_poison(s,HDRX_LENGTH);
 s->busy=1;code=s->ops.complete(s->ops.context,s->buffer,s->capacity);s->busy=0;
 if(code || s->state!=HDRX_DMA)return hdrx_poison(s,HDRX_CACHE);
 s->state=HDRX_READY;return 1;
}
int hdrx_take(struct hdrx_owner *s,struct hdrx_view *view){
 if(!s || s->state!=HDRX_READY || s->busy || !view ||
    overlaps((uintptr_t)view,sizeof(*view),(uintptr_t)s->buffer,s->capacity) ||
    overlaps((uintptr_t)view,sizeof(*view),(uintptr_t)s,sizeof(*s)))return hdrx_poison(s,HDRX_API);
 view->data=s->buffer;view->length=s->actual_length;view->lifetime=s->lifetime;view->transfer=s->transfer;
 s->state=HDRX_LEASED;return 0;
}
int hdrx_release(struct hdrx_owner *s,const struct hdrx_view *view){
 if(!s || s->state!=HDRX_LEASED || s->busy || !view || view->data!=s->buffer ||
    view->length!=s->actual_length || view->lifetime!=s->lifetime || view->transfer!=s->transfer)
  return hdrx_poison(s,HDRX_API);
 s->state=HDRX_IDLE;return 0;
}
int hdrx_abort(struct hdrx_owner *s){return hdrx_poison(s,HDRX_CANCEL);}
