/* Host-only fake DMA/cache/clock hooks, never real BSP code. */
#include "dma_control_supervisor.h"
#include "control_transaction.h"
struct fixture;
struct side { struct fixture *owner;uint32_t id,flags,length,fail_stage;size_t submitted; };
struct fixture {
 struct hdrx_owner rx;struct hdtx_owner tx;struct hds_supervisor supervisor;
 _Alignas(64) unsigned char rx_buffer[512];
 _Alignas(64) unsigned char tx_buffer[512];
 struct side sides[2];uint64_t now;uint32_t trace[256],used,advance_stage;uint64_t advance_us;
};
static int step(struct side *s,uint32_t stage){
 struct fixture *f=s->owner;
 if(f->used<256)f->trace[f->used++]=s->id*10+stage;
 if(f->advance_stage==s->id*10+stage)f->now+=f->advance_us;
 return s->fail_stage==stage?-1:0;
}
static int prepare(void *p,unsigned char *buffer,size_t length){(void)buffer;(void)length;return step(p,1);}
static int start(void *p,uint64_t address,size_t length){
 struct side *s=p;(void)address;s->submitted=length;s->flags=0;return step(s,2);
}
static int snapshot(void *p,struct hdrx_completion *c){
 struct side *s=p;*c=(struct hdrx_completion){s->flags,0x1000U+s->flags,s->length};return step(s,3);
}
static int complete(void *p,unsigned char *buffer,size_t length){(void)buffer;(void)length;return step(p,4);}
static uint64_t clock_us(void *p){struct fixture *f=p;return f->now;}
size_t hdd_size(void){return sizeof(struct fixture);}
int hdd_init(void *p,void *transaction,int alias,uint32_t budget){
 struct fixture *f=p;struct hdrx_ops ops;
 f->sides[0].owner=f;f->sides[0].id=1;f->sides[1].owner=f;f->sides[1].id=2;
 ops=(struct hdrx_ops){&f->sides[0],0x100000,0x1fffff,512,prepare,start,snapshot,complete};
 if(hdrx_init(&f->rx,f->rx_buffer,0x100000,512,96,777,&ops))return -1;
 ops.context=&f->sides[1];
 if(hdtx_init(&f->tx,(alias&1)?f->rx_buffer:f->tx_buffer,(alias&2)?0x100000:0x101000,512,96,777,1,&ops))return -1;
 if(alias&4)transaction=f->rx_buffer;
 if(transaction)return hds_init(&f->supervisor,&f->rx,&f->tx,transaction,clock_us,f,budget);
 return 0;
}
void *hdd_object(void *p,uint32_t which){struct fixture *f=p;return which==0?(void *)&f->rx:which==1?(void *)&f->tx:(void *)&f->supervisor;}
void *hdd_buffer(void *p,uint32_t which){struct fixture *f=p;return which==0?f->rx_buffer:f->tx_buffer;}
void hdd_now(void *p,uint64_t now){struct fixture *f=p;f->now=now;}
void hdd_completion(void *p,uint32_t which,uint32_t flags,uint32_t length){struct fixture *f=p;f->sides[which].flags=flags;f->sides[which].length=length;}
void hdd_fail(void *p,uint32_t which,uint32_t stage){struct fixture *f=p;f->sides[which].fail_stage=stage;}
void hdd_advance(void *p,uint32_t stage,uint64_t us){struct fixture *f=p;f->advance_stage=stage;f->advance_us=us;}
uint64_t hdd_info(void *p,uint32_t field){
 struct fixture *f=p;uint32_t fault=0,pending=0;uint64_t seq=0;
 if(field>=10)(void)hct_diagnostics(f->supervisor.transaction,&fault,&pending,&seq);
 switch(field){
 case 0:return f->rx.state;case 1:return f->tx.state;case 2:return f->supervisor.phase;case 3:return f->supervisor.fault;
 case 4:return f->supervisor.completed;case 5:return f->supervisor.failed_pending;case 6:return f->sides[1].submitted;
 case 7:return f->supervisor.sequence;case 10:return fault;case 11:return pending;case 12:return seq;default:return 0;
 }
}
uint32_t hdd_trace(void *p,uint32_t i){struct fixture *f=p;return i<f->used?f->trace[i]:0;}
