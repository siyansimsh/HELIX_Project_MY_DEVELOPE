#include "dma_tx_owner.h"
static int overlap(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
static int fail(struct hdtx_owner *s,uint32_t why){
 if(s && s->state!=HDTX_ZERO){if(!s->fault)s->fault=why;s->state=HDTX_FAULT;}return -1;
}
int hdtx_init(struct hdtx_owner *s,unsigned char *buffer,uint64_t address,size_t capacity,size_t max_message,
               uint64_t lifetime,uint64_t first_sequence,const struct hdrx_ops *ops){
 if(!s || s->state!=HDTX_ZERO || !buffer || !ops || !ops->prepare || !ops->start || !ops->snapshot || !ops->complete ||
    !capacity || !max_message || max_message>capacity || capacity>ops->max_transfer || !lifetime ||
    !first_sequence || first_sequence==UINT64_MAX || (uintptr_t)buffer%HDRX_CACHE_LINE || address%HDRX_CACHE_LINE ||
    capacity%HDRX_CACHE_LINE || capacity-1>UINTPTR_MAX-(uintptr_t)buffer || address<ops->dma_first ||
    address>ops->dma_last || capacity-1>ops->dma_last-address || overlap((uintptr_t)buffer,capacity,(uintptr_t)s,sizeof(*s)))return -1;
 s->ops=*ops;s->buffer=buffer;s->dma_address=address;s->capacity=capacity;s->max_message=max_message;
 s->lifetime=lifetime;s->next_sequence=first_sequence;s->transfer=0;s->sequence=0;s->length=0;
 s->fault=0;s->busy=0;s->wire_seen=0;s->raw_status=0;s->state=HDTX_IDLE;return 0;
}
int hdtx_begin(struct hdtx_owner *s,struct hdtx_lease *lease){
 if(!s || s->state!=HDTX_IDLE || s->busy || !lease || s->transfer==UINT64_MAX ||
    overlap((uintptr_t)lease,sizeof(*lease),(uintptr_t)s,sizeof(*s)) ||
    overlap((uintptr_t)lease,sizeof(*lease),(uintptr_t)s->buffer,s->capacity))return fail(s,1);
 ++s->transfer;*lease=(struct hdtx_lease){s->buffer,s->capacity,s->lifetime,s->transfer};s->state=HDTX_FILL;return 0;
}
int hdtx_submit(struct hdtx_owner *s,const struct hdtx_lease *lease,size_t length,uint64_t sequence){
 int code;
 if(!s || s->state!=HDTX_FILL || s->busy || !lease || lease->data!=s->buffer || lease->capacity!=s->capacity ||
    lease->lifetime!=s->lifetime || lease->transfer!=s->transfer || !length || length>s->max_message ||
    sequence!=s->next_sequence || sequence==UINT64_MAX)return fail(s,1);
 s->length=length;s->sequence=sequence;s->wire_seen=0;s->raw_status=0;s->state=HDTX_DMA;s->busy=1;
 code=s->ops.prepare(s->ops.context,s->buffer,s->capacity);
 if(code || s->state!=HDTX_DMA){s->busy=0;return fail(s,2);}
 code=s->ops.start(s->ops.context,s->dma_address,length);s->busy=0;
 if(code || s->state!=HDTX_DMA)return fail(s,3);
 return 0;
}
int hdtx_poll(struct hdtx_owner *s){
 struct hdrx_completion c={0,0,0};int code;
 if(s && !s->busy && s->state==HDTX_DONE)return 1;
 if(s && !s->busy && s->state==HDTX_WIRE)return 0;
 if(!s || s->state!=HDTX_DMA || s->busy)return fail(s,1);
 s->busy=1;code=s->ops.snapshot(s->ops.context,&c);s->busy=0;s->raw_status=c.raw_status;
 if(code || s->state!=HDTX_DMA)return fail(s,4);
 if((c.flags&HDRX_ERROR) || (c.flags&~15U))return fail(s,5);
 if(!(c.flags&HDRX_IOC))return 0;
 if(!(c.flags&HDRX_IDLE_HW) || (c.flags&HDRX_HALTED))return fail(s,5);
 s->busy=1;code=s->ops.complete(s->ops.context,s->buffer,s->capacity);s->busy=0;
 if(code || s->state!=HDTX_DMA)return fail(s,6);
 s->state=s->wire_seen?HDTX_DONE:HDTX_WIRE;return s->wire_seen?1:0;
}
int hdtx_wire_event(struct hdtx_owner *s,uint64_t lifetime,uint64_t sequence,int success){
 if(!s || s->busy || (s->state!=HDTX_DMA && s->state!=HDTX_WIRE) || s->wire_seen ||
    lifetime!=s->lifetime || sequence!=s->sequence || success!=1)return fail(s,7);
 s->wire_seen=1;if(s->state==HDTX_WIRE)s->state=HDTX_DONE;return 0;
}
int hdtx_retire(struct hdtx_owner *s,uint64_t lifetime,uint64_t sequence){
 if(!s || s->state!=HDTX_DONE || s->busy || lifetime!=s->lifetime || sequence!=s->sequence)return fail(s,1);
 s->next_sequence=sequence+1;s->state=HDTX_IDLE;return 0;
}
int hdtx_abort(struct hdtx_owner *s){return fail(s,8);}
