#include "dma_control_supervisor.h"
#include "dma_rx_control.h"
#include "control_transaction_fault.h"
static int overlap(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
static int fail(struct hds_supervisor *s,enum hds_reason why){
 uint32_t fault,pending;uint64_t seq;
 if(!s || s->phase==HDS_ZERO)return -1;
 if(!s->fault)s->fault=(uint32_t)why;
 s->phase=HDS_FAULT;
 if(s->wire_bound && !s->wire_aborted){s->wire_aborted=1;s->wire.abort(s->wire.context);}
 (void)hdrx_abort(s->rx);(void)hdtx_abort(s->tx);(void)hct_external_fault(s->transaction);
 if(!s->in_hct && !hct_diagnostics(s->transaction,&fault,&pending,&seq) && pending){
  (void)hct_tx_complete(s->transaction,seq,0);++s->failed_pending;
 }
 return -1;
}
static int clock_ok(struct hds_supervisor *s,int timed){
 uint64_t now=s->now(s->context);
 if(now<s->last_time)return fail(s,HDS_CLOCK);
 s->last_time=now;
 if(timed && now>=s->deadline)return fail(s,HDS_TIMEOUT);
 return 0;
}
int hds_init(struct hds_supervisor *s,struct hdrx_owner *rx,struct hdtx_owner *tx,void *transaction,
               hds_now_fn now,void *context,uint32_t budget){
 uint32_t fault,pending;uint64_t sequence;
 if(!s || s->phase!=HDS_ZERO || !rx || !tx || !transaction || !now || !budget || budget>25000 ||
    rx->state!=HDRX_IDLE || tx->state!=HDTX_IDLE || rx->lifetime!=tx->lifetime ||
    overlap((uintptr_t)rx->buffer,rx->capacity,(uintptr_t)tx->buffer,tx->capacity) ||
    (rx->dma_address<=tx->dma_address ? tx->dma_address-rx->dma_address<rx->capacity : rx->dma_address-tx->dma_address<tx->capacity) ||
    overlap((uintptr_t)rx->buffer,rx->capacity,(uintptr_t)s,sizeof(*s)) ||
    overlap((uintptr_t)tx->buffer,tx->capacity,(uintptr_t)s,sizeof(*s)) ||
    overlap((uintptr_t)rx->buffer,rx->capacity,(uintptr_t)tx,sizeof(*tx)) ||
    overlap((uintptr_t)tx->buffer,tx->capacity,(uintptr_t)rx,sizeof(*rx)) ||
    overlap((uintptr_t)rx->buffer,rx->capacity,(uintptr_t)transaction,hct_size()) ||
    overlap((uintptr_t)tx->buffer,tx->capacity,(uintptr_t)transaction,hct_size()) ||
    hct_diagnostics(transaction,&fault,&pending,&sequence) || fault || pending || sequence)return -1;
 s->rx=rx;s->tx=tx;s->transaction=transaction;s->now=now;s->context=context;s->lifetime=rx->lifetime;
 s->budget_us=budget;s->last_time=now(context);s->deadline=0;s->sequence=0;s->completed=0;s->failed_pending=0;
 s->fault=0;s->busy=0;s->in_hct=0;s->wire_bound=0;s->wire_aborted=0;s->phase=HDS_IDLE;return 0;
}
int hds_attach_wire(struct hds_supervisor *s,const struct hds_wire_ops *ops,uint64_t deadline){
 if(!s || s->phase!=HDS_IDLE || s->busy || s->wire_bound || s->sequence || s->completed ||
    s->rx->state!=HDRX_IDLE || s->tx->state!=HDTX_IDLE || s->tx->next_sequence!=1 ||
    !ops || !ops->attest || !ops->prepare || !ops->poll || !ops->ack || !ops->abort)return fail(s,HDS_API);
 s->wire=*ops;s->wire_bound=1;s->busy=1;
 if(clock_ok(s,0) || s->last_time>=deadline || deadline-s->last_time>s->budget_us ||
    s->wire.attest(s->wire.context,s->lifetime,s->tx->next_sequence,deadline) ||
    s->phase!=HDS_IDLE || clock_ok(s,0) || s->last_time>=deadline){
  s->busy=0;return fail(s,HDS_WIRE_ERROR);
 }
 s->busy=0;return 0;
}
int hds_arm(struct hds_supervisor *s){
 uint32_t fault,pending;uint64_t sequence;
 if(!s || s->phase!=HDS_IDLE || s->busy)return fail(s,HDS_API);
 if(hct_diagnostics(s->transaction,&fault,&pending,&sequence) || fault || pending)return fail(s,HDS_CONTROL);
 s->busy=1;
 if(clock_ok(s,0) || hdrx_start(s->rx) || s->phase!=HDS_IDLE){s->busy=0;return fail(s,HDS_RX_ERROR);}
 s->phase=HDS_RX;s->busy=0;return 0;
}
int hds_step(struct hds_supervisor *s){
 struct hdtx_lease lease;int code;uint32_t fault,pending;uint64_t seq,life;
 if(!s || s->busy || (s->phase!=HDS_RX && s->phase!=HDS_TX))return fail(s,HDS_API);
 s->busy=1;
 if(clock_ok(s,s->phase==HDS_TX))goto bad;
 if(s->phase==HDS_RX){
  code=hdrx_poll(s->rx);
  if(code<0){(void)fail(s,HDS_RX_ERROR);goto bad;}
  if(!code){s->busy=0;return 0;}
  if(clock_ok(s,0) || s->last_time>UINT64_MAX-s->budget_us){(void)fail(s,HDS_CLOCK);goto bad;}
  s->deadline=s->last_time+s->budget_us;
  if(hdtx_begin(s->tx,&lease)){(void)fail(s,HDS_TX_ERROR);goto bad;}
  s->in_hct=1;code=hdrx_control(s->rx,s->transaction,lease.data,lease.capacity,&s->sequence);s->in_hct=0;
  if(code!=96 || s->phase==HDS_FAULT){(void)fail(s,HDS_CONTROL);goto bad;}
  if(clock_ok(s,1))goto bad;
  s->phase=HDS_TX;
  if(s->wire_bound){
   code=s->wire.prepare(s->wire.context,lease.data,96,s->lifetime,s->sequence,s->deadline);
   if(code || s->phase!=HDS_TX){(void)fail(s,HDS_WIRE_ERROR);goto bad;}
   if(clock_ok(s,1))goto bad;
  }
  if(hdtx_submit(s->tx,&lease,96,s->sequence) || s->phase!=HDS_TX){(void)fail(s,HDS_TX_ERROR);goto bad;}
  if(clock_ok(s,1))goto bad;
  s->busy=0;return 0;
 }
 if(s->wire_bound){
  life=0;seq=0;code=s->wire.poll(s->wire.context,s->deadline,&life,&seq);
  if(code<0 || code>1 || s->phase!=HDS_TX ||
     (code==1 && hdtx_wire_event(s->tx,life,seq,1))){(void)fail(s,HDS_WIRE_ERROR);goto bad;}
  if(clock_ok(s,1))goto bad;
 }
 code=hdtx_poll(s->tx);
 if(code<0){(void)fail(s,HDS_TX_ERROR);goto bad;}
 if(clock_ok(s,1))goto bad;
 if(!code){s->busy=0;return 0;}
 if(s->completed==UINT64_MAX || hct_tx_complete(s->transaction,s->sequence,1) ||
    hdtx_retire(s->tx,s->lifetime,s->sequence)){(void)fail(s,HDS_CONTROL);goto bad;}
 if(s->wire_bound){
  code=s->wire.ack(s->wire.context,s->sequence,s->deadline);
  if(code || s->phase!=HDS_TX){(void)fail(s,HDS_WIRE_ERROR);goto bad;}
  if(clock_ok(s,1))goto bad;
 }
 ++s->completed;s->phase=HDS_IDLE;s->busy=0;
 if(hct_diagnostics(s->transaction,&fault,&pending,&seq) || pending || seq!=s->sequence || fault)
  return fail(s,HDS_ERROR_REPLY);
 return 1;
bad:s->busy=0;return -1;
}
int hds_wire_event(struct hds_supervisor *s,uint64_t lifetime,uint64_t sequence,int success){
 if(!s || s->phase!=HDS_TX || s->busy || s->wire_bound)return fail(s,HDS_WIRE_ERROR);
 if(clock_ok(s,1) || hdtx_wire_event(s->tx,lifetime,sequence,success))return fail(s,HDS_WIRE_ERROR);
 return 0;
}
int hds_stop(struct hds_supervisor *s){return fail(s,HDS_CANCEL);}
