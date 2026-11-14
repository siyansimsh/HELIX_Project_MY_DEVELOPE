#include "dma_quarantine.h"
#include "control_transaction.h"
#include <string.h>
#define RS UINT32_C(1)
#define RESET UINT32_C(4)
#define MODES UINT32_C(0x18)
#define IRQ UINT32_C(0x7000)
#define ERRORS UINT32_C(0x4770)
struct hdq;
struct gate { struct hdq *owner;struct hdrx_ops raw; };
struct hdq {
 struct hdq_diagnostics d;struct hdq_io io;struct hms_supervisor *s;
 struct gate rx,tx;uint32_t budget,max_polls,busy,forwarding;
};
static int overlaps(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
static int fail(struct hdq *q,uint32_t why){
 q->d.fault|=why;q->d.isolated=1;q->d.phase=HDQ_FAILED;
 if(q->s)(void)hms_stop(q->s);
 return -1;
}
static int enter_gate(struct gate *g){
 struct hdq *q=g->owner;
 if(q->d.isolated || q->d.phase!=HDQ_READY)return -1;
 if(q->forwarding || q->busy)return fail(q,HDQ_REENTRY);
 q->forwarding=1;return 0;
}
static int leave_gate(struct gate *g,int code){
 struct hdq *q=g->owner;q->forwarding=0;
 return q->d.isolated || q->d.phase!=HDQ_READY?-1:code;
}
static int prepare(void *p,unsigned char *b,size_t n){
 struct gate *g=p;if(enter_gate(g))return -1;
 return leave_gate(g,g->raw.prepare(g->raw.context,b,n));
}
static int start(void *p,uint64_t a,size_t n){
 struct gate *g=p;if(enter_gate(g))return -1;
 return leave_gate(g,g->raw.start(g->raw.context,a,n));
}
static int snapshot(void *p,struct hdrx_completion *c){
 struct gate *g=p;if(enter_gate(g))return -1;
 return leave_gate(g,g->raw.snapshot(g->raw.context,c));
}
static int complete(void *p,unsigned char *b,size_t n){
 struct gate *g=p;if(enter_gate(g))return -1;
 return leave_gate(g,g->raw.complete(g->raw.context,b,n));
}
static int valid_ops(const struct hdrx_ops *o){return o->prepare && o->start && o->snapshot && o->complete;}
static void install(struct gate *g,struct hdq *q,struct hdrx_ops *o){
 g->owner=q;g->raw=*o;
 o->context=g;o->prepare=prepare;o->start=start;o->snapshot=snapshot;o->complete=complete;
}
size_t hdq_size(void){return sizeof(struct hdq);}
int hdq_bind(void *p,size_t n,struct hms_supervisor *s,const struct hdq_io *io,uint32_t budget,uint32_t polls){
 struct hdq *q=p;struct hpr_dispatch *d;struct hdrx_owner *rx;struct hdtx_owner *tx;
 uintptr_t a=(uintptr_t)p;uintptr_t starts[7];size_t sizes[7];unsigned int i;
 if(!q || n<sizeof(*q) || a%_Alignof(struct hdq) || q->d.phase!=HDQ_ZERO ||
    !s || !io || !io->read || !io->write || !budget || budget>25000 || !polls || polls>4096 ||
    s->phase!=HMS_IDLE || s->busy || !s->wire_bound || s->wire_aborted || !s->now ||
    !(d=s->dispatch) || !(rx=d->rx) || !(tx=s->tx) || !s->lifetime ||
    d->phase!=HPR_IDLE || d->busy || rx->state!=HDRX_IDLE || rx->busy || rx->transfer ||
    tx->state!=HDTX_IDLE || tx->busy || tx->transfer || tx->next_sequence!=1 ||
    rx->lifetime!=s->lifetime || tx->lifetime!=s->lifetime ||
    !valid_ops(&rx->ops) || !valid_ops(&tx->ops) ||
    rx->ops.context!=io->rx_context || tx->ops.context!=io->tx_context ||
    sizeof(*q)-1>UINTPTR_MAX-a)return -1;
 starts[0]=(uintptr_t)s;sizes[0]=sizeof(*s);starts[1]=(uintptr_t)d;sizes[1]=sizeof(*d);
 starts[2]=(uintptr_t)rx;sizes[2]=sizeof(*rx);starts[3]=(uintptr_t)tx;sizes[3]=sizeof(*tx);
 starts[4]=(uintptr_t)rx->buffer;sizes[4]=rx->capacity;starts[5]=(uintptr_t)tx->buffer;sizes[5]=tx->capacity;
 starts[6]=(uintptr_t)d->output;sizes[6]=d->capacity;
 for(i=0;i<7;++i)if(overlaps(a,sizeof(*q),starts[i],sizes[i]))return -1;
 if(overlaps(a,sizeof(*q),(uintptr_t)io,sizeof(*io)))return -1;
 if(overlaps(a,sizeof(*q),(uintptr_t)d->transaction,hct_size()))return -1;
 memset(q,0,sizeof(*q));q->io=*io;q->s=s;q->budget=budget;q->max_polls=polls;
 q->d.lifetime=s->lifetime;q->d.phase=HDQ_READY;
 install(&q->rx,q,&rx->ops);install(&q->tx,q,&tx->ops);return 0;
}
static int tick(struct hdq *q,int initial){
 uint64_t t=q->s->now(q->s->context);
 if(q->d.phase==HDQ_FAILED)return -1;
 if((!initial && t<q->d.last_time) || (initial && (t<q->s->last_time || t>UINT64_MAX-q->budget)))return fail(q,HDQ_CLOCK);
 q->d.last_time=t;
 if(initial)q->d.deadline=t+q->budget;
 if(t>=q->d.deadline)return fail(q,HDQ_TIMEOUT);
 return 0;
}
static int read_reg(struct hdq *q,uint32_t a,uint32_t *v){
 int code;++q->d.io_calls;code=q->io.read(q->io.context,a,v);
 if(q->d.phase==HDQ_FAILED)return -1;
 if(code)return fail(q,HDQ_IO);
 return tick(q,0);
}
static int stop_channel(struct hdq *q,uint32_t offset,uint32_t bit,uint32_t *last){
 uint32_t cr;int code;
 if(read_reg(q,offset,&cr))return -1;
 *last=cr;
 if(cr&(RESET|MODES))return fail(q,HDQ_CONFIG);
 /* Preserve all unrelated CR fields, clear only RS and IRQ enables. */
 ++q->d.io_calls;code=q->io.write(q->io.context,offset,cr&~(RS|IRQ));
 if(q->d.phase==HDQ_FAILED)return -1;
 if(code)return fail(q,HDQ_IO);
 q->d.stop_written|=bit;return tick(q,0);
}
int hdq_stop(void *p){
 struct hdq *q=p;
 if(!q || q->d.phase==HDQ_ZERO)return -1;
 if(q->busy || q->forwarding || q->s->busy)return fail(q,HDQ_REENTRY);
 if(q->d.phase==HDQ_HALTED)return 1;
 if(q->d.phase==HDQ_FAILED)return -1;
 if(q->d.phase==HDQ_STOPPING)return 0;
 q->busy=1;q->d.isolated=1;q->d.phase=HDQ_STOPPING;++q->d.stop_calls;
 (void)hms_stop(q->s);
 if(q->d.phase==HDQ_FAILED || tick(q,1) ||
    stop_channel(q,0,1,&q->d.tx_cr) || stop_channel(q,0x30,2,&q->d.rx_cr)){
  q->busy=0;return -1;
 }
 q->busy=0;return 0;
}
int hdq_poll(void *p){
 struct hdq *q=p;uint32_t crtx,srtx,crrx,srrx;
 if(!q || q->d.phase==HDQ_ZERO)return -1;
 if(q->busy || q->forwarding || q->s->busy)return fail(q,HDQ_REENTRY);
 if(q->d.phase==HDQ_HALTED)return 1;
 if(q->d.phase==HDQ_FAILED)return -1;
 if(q->d.phase==HDQ_READY)return q->s->phase==HMS_FAULT?hdq_stop(q):0;
 q->busy=1;
 if(tick(q,0))goto bad;
 if(q->d.polls>=q->max_polls){(void)fail(q,HDQ_EXHAUSTED);goto bad;}
 ++q->d.polls;
 if(read_reg(q,0,&crtx) || read_reg(q,4,&srtx) || read_reg(q,0x30,&crrx) || read_reg(q,0x34,&srrx))goto bad;
 q->d.tx_cr=crtx;q->d.tx_sr=srtx;q->d.rx_cr=crrx;q->d.rx_sr=srrx;
 q->d.errors_seen|=(srtx|srrx)&ERRORS;
 if((crtx|crrx)&(IRQ|RESET|MODES)){(void)fail(q,HDQ_CONFIG);goto bad;}
 if(!((crtx|crrx)&RS) && (srtx&1U) && (srrx&1U))++q->d.stable_halts;
 else q->d.stable_halts=0;
 if(q->d.stable_halts>=2)q->d.phase=HDQ_HALTED;
 q->busy=0;return q->d.phase==HDQ_HALTED?1:0;
bad:q->busy=0;return -1;
}
int hdq_diagnostics(void *p,struct hdq_diagnostics *d){
 struct hdq *q=p;if(!q || !d || q->d.phase==HDQ_ZERO)return -1;
 *d=q->d;return 0;
}
