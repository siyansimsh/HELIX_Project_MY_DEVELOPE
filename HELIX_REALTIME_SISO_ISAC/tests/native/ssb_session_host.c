/* TEST ONLY: derived 8192-byte RX allocation, new hbc names, same owner APIs.
 * Explicit Host fake DMA/cache/clock. Original ASCII handlers use separate
 * ps_rx_dispatch_host.c device stubs. No hardware or quiescence here. */
#include "mixed_wire_source.h"
struct fixture;
struct side {struct fixture *owner;uint32_t id,flags,length,fail_stage;size_t submitted;};
struct fixture {
 struct hdrx_owner rx;struct hdtx_owner tx;struct hms_supervisor supervisor;
 _Alignas(64) unsigned char rx_buffer[8192],tx_buffer[512];
 struct side side[2];uint64_t now,advance_us;uint32_t trace[512],used,advance_stage;
};
static int step(struct side *s,uint32_t stage){
 struct fixture *f=s->owner;
 if(f->used<512)f->trace[f->used++]=s->id*10+stage;
 if(f->advance_stage==s->id*10+stage)f->now+=f->advance_us;
 return s->fail_stage==stage?-1:0;
}
static int prepare(void *p,unsigned char *buffer,size_t length){(void)buffer;(void)length;return step(p,1);}
static int start(void *p,uint64_t address,size_t length){struct side *s=p;(void)address;s->submitted=length;s->flags=0;return step(s,2);}
static int snapshot(void *p,struct hdrx_completion *c){struct side *s=p;*c=(struct hdrx_completion){s->flags,0x1000U+s->flags,s->length};return step(s,3);}
static int complete(void *p,unsigned char *buffer,size_t length){(void)buffer;(void)length;return step(p,4);}
size_t hbc_size(void){return sizeof(struct fixture);}
size_t hbc_wire_size(void){return sizeof(struct hmw_source);}
int hbc_init(void *context,uint32_t alias){
 struct fixture *f=context;struct hdrx_ops ops;
 f->side[0].owner=f;f->side[0].id=1;f->side[1].owner=f;f->side[1].id=2;
 ops=(struct hdrx_ops){&f->side[0],0x100000,0x1fffff,8192,prepare,start,snapshot,complete};
 if(hdrx_init(&f->rx,f->rx_buffer,0x100000,8192,8192,777,&ops))return -1;
 ops.context=&f->side[1];return hdtx_init(&f->tx,(alias&1)?f->rx_buffer:f->tx_buffer,(alias&2)?0x100000:0x104000,512,96,(alias&4)?778:777,1,&ops);
}
void *hbc_object(void *context,uint32_t which){struct fixture *f=context;return which==0?(void *)&f->rx:which==1?(void *)&f->tx:(void *)&f->supervisor;}
void *hbc_buffer(void *context,uint32_t which){struct fixture *f=context;return which==0?f->rx_buffer:f->tx_buffer;}
void hbc_now(void *context,uint64_t now){struct fixture *f=context;f->now=now;}
uint64_t hbc_clock(void *context){struct fixture *f=context;return f->now;}
void hbc_completion(void *context,uint32_t which,uint32_t flags,uint32_t length){struct fixture *f=context;f->side[which].flags=flags;f->side[which].length=length;}
void hbc_fail(void *context,uint32_t which,uint32_t stage){struct fixture *f=context;f->side[which].fail_stage=stage;}
void hbc_advance(void *context,uint32_t stage,uint64_t value){struct fixture *f=context;f->advance_stage=stage;f->advance_us=value;}
uint64_t hbc_info(void *context,uint32_t field){
 struct fixture *f=context;struct hms_supervisor *s=&f->supervisor;
 switch(field){case 0:return f->rx.state;case 1:return f->tx.state;case 2:return s->phase;case 3:return s->fault;
 case 4:return s->completed;case 5:return s->no_reply;case 6:return s->retired_before_ack;case 7:return f->tx.next_sequence;
 case 8:return f->rx.transfer;case 9:return f->tx.transfer;case 10:return s->dispatch?s->dispatch->reply_completed:0;
 case 11:return s->dispatch?s->dispatch->failed_pending:0;case 12:return f->side[1].submitted;case 13:return s->deadline;case 14:return f->rx.capacity;case 15:return f->rx.max_packet;case 16:return f->rx.dma_address;case 17:return f->tx.dma_address;default:return 0;}
}
uint32_t hbc_trace(void *context,uint32_t index){struct fixture *f=context;return index<f->used?f->trace[index]:0;}
