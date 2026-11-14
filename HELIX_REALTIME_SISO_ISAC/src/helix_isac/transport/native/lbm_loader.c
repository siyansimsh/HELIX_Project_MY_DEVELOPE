#include "lbm_loader.h"
#include "xparameters.h"
#include "xil_cache.h"
#include "xstatus.h"
#include <string.h>
_Static_assert(XPAR_AXIDMA_1_BASEADDR==0xB0010000 && XPAR_AXIDMA_1_M_AXI_MM2S_DATA_WIDTH==256 && XPAR_AXIDMA_1_INCLUDE_MM2S_DRE==1 && XPAR_AXIDMA_1_c_sg_length_width==14,"pinned DMA1 geometry");
enum {START=80,LOAD=81,LOOP=82,RESET=83};
struct loader {struct hll_config c;struct hll_diagnostic d;uint32_t busy;};
static int overlap(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
size_t hll_size(void){return sizeof(struct loader);}
static uint32_t read_reg(struct loader *s,uint32_t off){return XAxiDma_ReadReg(s->c.dma->RegBase,off);}
static void write_reg(struct loader *s,uint32_t off,uint32_t value){XAxiDma_WriteReg(s->c.dma->RegBase,off,value);}
static uint32_t forbidden_cr(void){return XAXIDMA_IRQ_ALL_MASK|XAXIDMA_CR_RESET_MASK|XAXIDMA_CR_KEYHOLE_MASK|XAXIDMA_CR_CYCLIC_MASK;}
static int quiescent(struct loader *s){
 uint32_t cr=read_reg(s,XAXIDMA_CR_OFFSET),sr=read_reg(s,XAXIDMA_SR_OFFSET);s->d.last_status=sr;
 return !(cr&forbidden_cr()) && !(sr&(XAXIDMA_ERR_ALL_MASK|XAXIDMA_IRQ_ALL_MASK)) && (sr&(XAXIDMA_IDLE_MASK|XAXIDMA_HALTED_MASK));
}
static int fail(struct loader *s,uint32_t why){
 uint32_t cr;uint64_t t;
 if(!s->d.fault)s->d.fault=why;
 if(s->d.stop_calls)return -1;
 s->d.phase=HLL_STOPPING;s->d.stop_calls=1;s->d.stable_halt=0;
 t=s->c.ops.now(s->c.ops.context);
 s->d.stop_deadline=t>UINT64_MAX-25000?UINT64_MAX:t+25000;
 /* Cleanup always tries all three gates; a callback failure stays visible. */
 if(s->c.ops.gpio(s->c.ops.context,START,0,s->d.stop_deadline))s->d.cleanup_errors|=1;
 if(s->c.ops.gpio(s->c.ops.context,LOAD,0,s->d.stop_deadline))s->d.cleanup_errors|=2;
 if(s->c.ops.gpio(s->c.ops.context,LOOP,0,s->d.stop_deadline))s->d.cleanup_errors|=4;
 cr=read_reg(s,XAXIDMA_CR_OFFSET);
 /* Writing back an observed RESET bit could issue a new reset. An unsafe
  * control image cannot be adopted even for cleanup; GPIO gates are closed
  * but hardware isolation stays unqualified and storage remains retained. */
 if(cr&forbidden_cr())s->d.cleanup_errors|=8;
 else write_reg(s,XAXIDMA_CR_OFFSET,cr&~(uint32_t)XAXIDMA_CR_RUNSTOP_MASK);
 s->d.phase=HLL_STOPPING;
 return -1;
}
static int enter(struct loader *s){
 if(!s || s->d.phase==HLL_ZERO)return -1;
 if(s->busy){if(!s->d.fault)s->d.fault=HLL_REENTRY;s->d.phase=HLL_FAULT;return -1;}
 s->busy=1;return 0;
}
static int leave(struct loader *s,int code){s->busy=0;return code;}
static int tick(struct loader *s){
 uint64_t t=s->c.ops.now(s->c.ops.context);
 if(s->d.phase==HLL_FAULT || t<s->d.last_time || t>=s->d.deadline)return -1;
 s->d.last_time=t;return 0;
}
static int gpio(struct loader *s,uint32_t pin,uint32_t value){
 uint32_t phase=s->d.phase;
 if(tick(s) || s->c.ops.gpio(s->c.ops.context,pin,value,s->d.deadline) || s->d.phase!=phase || tick(s))return -1;
 return 0;
}
int hll_init(void *p,size_t n,const struct hll_config *c){
 struct loader *s=p;XAxiDma *d;uintptr_t a=(uintptr_t)p,b;
 if(!s || a%_Alignof(struct loader) || n<sizeof(*s) || s->d.phase!=HLL_ZERO || !c || !(d=c->dma) || !c->source ||
    !c->total || c->total>262144 || c->total%16 || c->capacity<c->total || c->capacity%64 || c->capacity>262144 ||
    !c->dma_address || c->dma_address%64 || c->dma_address>XPAR_PSU_DDR_0_S_AXI_HIGHADDR || c->capacity-1>XPAR_PSU_DDR_0_S_AXI_HIGHADDR-c->dma_address ||
    !c->budget_us || c->budget_us>1000000 || !c->max_polls || c->max_polls>1000000 || !c->ops.now || !c->ops.gpio ||
    !d->Initialized || d->HasSg || !d->HasMm2S || d->HasS2Mm || d->MicroDmaMode || d->AddrWidth!=32 || d->TxNumChannels!=1 ||
    d->RegBase!=XPAR_AXIDMA_1_BASEADDR || d->TxBdRing.ChanBase!=d->RegBase || d->TxBdRing.DataWidth!=32 || d->TxBdRing.HasDRE!=1 || d->TxBdRing.MaxTransferLen!=16383U)return -1;
 b=(uintptr_t)c->source;
 if(b%64 || sizeof(*s)-1>UINTPTR_MAX-a || c->capacity-1>UINTPTR_MAX-b ||
    overlap(a,sizeof(*s),b,c->capacity) || overlap(a,sizeof(*s),(uintptr_t)c,sizeof(*c)) || overlap(a,sizeof(*s),(uintptr_t)d,sizeof(*d)) ||
    overlap(b,c->capacity,(uintptr_t)c,sizeof(*c)) || overlap(b,c->capacity,(uintptr_t)d,sizeof(*d)))return -1;
 memset(s,0,sizeof(*s));s->c=*c;s->d.phase=HLL_UNBOUND;s->d.dma_address=c->dma_address;s->d.capacity=c->capacity;s->d.total=c->total;return 0;
}
int hll_bind(void *p){
 struct loader *s=p;
 if(!s || s->d.phase!=HLL_UNBOUND || s->busy)return -1;
 if(!quiescent(s)){s->d.phase=HLL_FAULT;s->d.fault=HLL_DEVICE;return -1;}
 s->d.phase=HLL_READY;return 0;
}
int hll_begin(void *p,const unsigned char *data,size_t length,uint64_t deadline){
 struct loader *s=p;uint64_t t;
 if(enter(s))return -1;
 if(s->d.phase!=HLL_READY || data!=s->c.source || length!=s->c.total)return leave(s,fail(s,HLL_API));
 t=s->c.ops.now(s->c.ops.context);
 if(s->d.phase!=HLL_READY || s->d.fault)return leave(s,fail(s,HLL_REENTRY));
 if(t>UINT64_MAX-s->c.budget_us || deadline<=t || deadline-t<=10)return leave(s,fail(s,HLL_TIME));
 s->d.last_time=t;s->d.deadline=t+s->c.budget_us;if(deadline<s->d.deadline)s->d.deadline=deadline;
 if(!quiescent(s))return leave(s,fail(s,HLL_DEVICE));
 s->d.phase=HLL_RESET_WAIT;
 if(gpio(s,START,0) || gpio(s,LOOP,0) || gpio(s,RESET,1))return leave(s,fail(s,HLL_GPIO));
 if(s->d.last_time>UINT64_MAX-10)return leave(s,fail(s,HLL_TIME));
 s->d.wait_until=s->d.last_time+10;return leave(s,0);
}
static int submit(struct loader *s){
 size_t length=s->c.total-s->d.completed;if(length>8192)length=8192;
 if(tick(s) || !quiescent(s))return fail(s,HLL_DEVICE);
 if(XAxiDma_SimpleTransfer(s->c.dma,(UINTPTR)(s->c.dma_address+s->d.completed),(u32)length,XAXIDMA_DMA_TO_DEVICE)!=XST_SUCCESS)return fail(s,HLL_SUBMIT);
 s->d.submitted=s->d.completed+length;++s->d.starts;return tick(s)?fail(s,HLL_TIME):0;
}
int hll_poll(void *p,uint64_t deadline){
 struct loader *s=p;uint32_t cr,sr;
 if(enter(s))return -1;
 if(s->d.phase==HLL_COMPLETE)return leave(s,1);
 if(s->d.phase==HLL_STOPPING || s->d.phase==HLL_HALTED)return leave(s,-1);
 if(s->d.phase!=HLL_RESET_WAIT && s->d.phase!=HLL_DMA && s->d.phase!=HLL_SETTLE)return leave(s,fail(s,HLL_API));
 if(deadline<s->d.deadline)s->d.deadline=deadline;
 if(++s->d.polls>s->c.max_polls || tick(s))return leave(s,fail(s,HLL_TIME));
 if(s->d.phase==HLL_RESET_WAIT){
  if(s->d.last_time<s->d.wait_until)return leave(s,0);
  if(gpio(s,RESET,0) || gpio(s,LOAD,1))return leave(s,fail(s,HLL_GPIO));
  Xil_DCacheFlushRange((INTPTR)s->c.source,(INTPTR)s->c.capacity);
  s->d.phase=HLL_DMA;return leave(s,submit(s));
 }
 if(s->d.phase==HLL_DMA){
  cr=read_reg(s,XAXIDMA_CR_OFFSET);sr=read_reg(s,XAXIDMA_SR_OFFSET);s->d.last_status=sr;
  if((cr&forbidden_cr()) || !(cr&XAXIDMA_CR_RUNSTOP_MASK) || (sr&(XAXIDMA_ERR_ALL_MASK|XAXIDMA_IRQ_ERROR_MASK|XAXIDMA_IRQ_DELAY_MASK|XAXIDMA_HALTED_MASK)))return leave(s,fail(s,HLL_DEVICE));
  if(!(sr&XAXIDMA_IRQ_IOC_MASK))return leave(s,0);
  if(!(sr&XAXIDMA_IDLE_MASK))return leave(s,fail(s,HLL_DEVICE));
  write_reg(s,XAXIDMA_SR_OFFSET,XAXIDMA_IRQ_IOC_MASK);++s->d.acknowledged;s->d.completed=s->d.submitted;
  if(s->d.completed<s->c.total)return leave(s,submit(s));
  if(tick(s) || s->d.last_time>UINT64_MAX-1000 || s->d.deadline-s->d.last_time<=1000)return leave(s,fail(s,HLL_TIME));
  s->d.phase=HLL_SETTLE;s->d.wait_until=s->d.last_time+1000;return leave(s,0);
 }
 if(s->d.last_time<s->d.wait_until)return leave(s,0);
 if(gpio(s,LOAD,0) || gpio(s,LOOP,1) || gpio(s,START,1))return leave(s,fail(s,HLL_GPIO));
 s->d.phase=HLL_COMPLETE;return leave(s,1);
}
void hll_abort(void *p){
 struct loader *s=p;if(!s || s->d.phase==HLL_ZERO)return;
 if(s->busy){if(!s->d.fault)s->d.fault=HLL_REENTRY;s->d.phase=HLL_FAULT;return;}
 s->busy=1;(void)fail(s,HLL_CANCEL);s->busy=0;
}
int hll_poll_stop(void *p,uint64_t deadline){
 struct loader *s=p;uint64_t t;uint32_t cr,sr;
 if(enter(s))return -1;
 if(s->d.phase==HLL_HALTED)return leave(s,s->d.isolated?1:-1);
 if(s->d.phase!=HLL_STOPPING || !s->d.stop_calls)return leave(s,-1);
 t=s->c.ops.now(s->c.ops.context);
 if(s->d.phase!=HLL_STOPPING)return leave(s,fail(s,HLL_REENTRY));
 if(t<s->d.last_time || t>=s->d.stop_deadline || t>=deadline || ++s->d.stop_polls>s->c.max_polls)return leave(s,-1);
 s->d.last_time=t;cr=read_reg(s,XAXIDMA_CR_OFFSET);sr=read_reg(s,XAXIDMA_SR_OFFSET);s->d.last_status=sr;
 if(!(cr&XAXIDMA_CR_RUNSTOP_MASK) && (sr&XAXIDMA_HALTED_MASK))++s->d.stable_halt;else s->d.stable_halt=0;
 if(s->d.stable_halt>=2){s->d.phase=HLL_HALTED;s->d.isolated=s->d.cleanup_errors?0U:1U;return leave(s,s->d.isolated?1:-1);}
 return leave(s,0);
}
int hll_diagnostics(void *p,struct hll_diagnostic *d){
 struct loader *s=p;if(!s || s->d.phase==HLL_ZERO || !d || overlap((uintptr_t)s,sizeof(*s),(uintptr_t)d,sizeof(*d)) || overlap((uintptr_t)s->c.source,s->c.capacity,(uintptr_t)d,sizeof(*d)) || overlap((uintptr_t)s->c.dma,sizeof(*s->c.dma),(uintptr_t)d,sizeof(*d)))return -1;
 *d=s->d;return 0;
}
