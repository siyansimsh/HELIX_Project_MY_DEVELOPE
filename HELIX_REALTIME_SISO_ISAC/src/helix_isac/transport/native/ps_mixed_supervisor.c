#include "ps_mixed_supervisor.h"
#include "control_transaction.h"
#include <string.h>
static int overlap(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
static int fail(struct hms_supervisor *s,enum hms_reason why){
 if(!s || s->phase==HMS_ZERO)return -1;
 if(!s->fault)s->fault=(uint32_t)why;
 s->phase=HMS_FAULT;
 if(s->wire_bound && !s->wire_aborted){s->wire_aborted=1;s->wire.abort(s->wire.context);}
 (void)hpr_stop(s->dispatch);(void)hdtx_abort(s->tx);return -1;
}
static int clock_ok(struct hms_supervisor *s,int timed){
 uint64_t value=s->now(s->context);
 if(value<s->last_time)return fail(s,HMS_CLOCK);
 s->last_time=value;
 if(timed && value>=s->deadline)return fail(s,HMS_TIMEOUT);
 return 0;
}
int hms_init(struct hms_supervisor *s,struct hpr_dispatch *d,struct hdtx_owner *tx,hms_now_fn now,void *context,uint32_t budget){
 uint32_t fault,pending;uint64_t seq;uintptr_t starts[7];size_t sizes[7];unsigned int i,j;
 if(!s || s->phase!=HMS_ZERO || !d || !d->rx || !tx || !now || !budget || budget>25000 || d->phase!=HPR_IDLE || d->busy ||
    d->rx->state!=HDRX_IDLE || d->rx->transfer || tx->state!=HDTX_IDLE || tx->busy || tx->transfer || tx->next_sequence!=1 ||
    tx->max_message<96 || d->rx->lifetime!=tx->lifetime || d->reply_completed || d->ascii_dispatched || d->control_dispatched ||
    hct_diagnostics(d->transaction,&fault,&pending,&seq) || fault || pending || seq)return -1;
 starts[0]=(uintptr_t)s;sizes[0]=sizeof(*s);starts[1]=(uintptr_t)d;sizes[1]=sizeof(*d);
 starts[2]=(uintptr_t)d->rx;sizes[2]=sizeof(*d->rx);starts[3]=(uintptr_t)tx;sizes[3]=sizeof(*tx);
 starts[4]=(uintptr_t)d->rx->buffer;sizes[4]=d->rx->capacity;starts[5]=(uintptr_t)d->output;sizes[5]=d->capacity;
 starts[6]=(uintptr_t)tx->buffer;sizes[6]=tx->capacity;
 for(i=0;i<7;++i){
  if(!sizes[i] || sizes[i]-1>UINTPTR_MAX-starts[i] || overlap(starts[i],sizes[i],(uintptr_t)d->transaction,hct_size()))return -1;
  for(j=0;j<i;++j)if(overlap(starts[i],sizes[i],starts[j],sizes[j]))return -1;
 }
 if(d->rx->dma_address<=tx->dma_address?tx->dma_address-d->rx->dma_address<d->rx->capacity:d->rx->dma_address-tx->dma_address<tx->capacity)return -1;
 s->dispatch=d;s->tx=tx;s->now=now;s->context=context;s->lifetime=tx->lifetime;s->last_time=now(context);s->budget_us=budget;
 s->deadline=0;s->tx_sequence=0;s->completed=0;s->no_reply=0;s->retired_before_ack=0;
 memset(&s->reply,0,sizeof(s->reply));memset(&s->wire,0,sizeof(s->wire));s->fault=0;s->busy=0;s->wire_bound=0;s->wire_aborted=0;s->phase=HMS_IDLE;return 0;
}
int hms_attach_wire(struct hms_supervisor *s,const struct hms_wire_ops *wire,uint64_t deadline){
 if(!s || s->phase!=HMS_IDLE || s->busy || s->wire_bound || s->dispatch->rx->transfer ||
    !wire || !wire->attest || !wire->prepare || !wire->poll || !wire->ack || !wire->abort)return fail(s,HMS_API);
 s->wire=*wire;s->wire_bound=1;s->busy=1;
 if(clock_ok(s,0) || s->last_time>=deadline || deadline-s->last_time>s->budget_us ||
    s->wire.attest(s->wire.context,s->lifetime,s->tx->next_sequence,deadline) ||
    s->phase!=HMS_IDLE || clock_ok(s,0) || s->last_time>=deadline){s->busy=0;return fail(s,HMS_WIRE_ERROR);}
 s->busy=0;return 0;
}
int hms_arm(struct hms_supervisor *s){
 if(!s || s->phase!=HMS_IDLE || s->busy || !s->wire_bound || s->wire_aborted)return fail(s,HMS_API);
 s->busy=1;
 if(clock_ok(s,0) || hpr_arm(s->dispatch) || s->phase!=HMS_IDLE || clock_ok(s,0)){s->busy=0;return fail(s,HMS_RX_ERROR);}
 s->phase=HMS_RX;s->busy=0;return 0;
}
int hms_step(struct hms_supervisor *s){
 struct hdtx_lease lease;struct hpr_reply prepared;int code,reply_error=0;uint32_t fault,pending;uint64_t life,ticket,tx,before,seq;
 if(!s || s->busy || (s->phase!=HMS_RX && s->phase!=HMS_TX))return fail(s,HMS_API);
 s->busy=1;
 if(clock_ok(s,s->phase==HMS_TX))goto bad;
 if(s->phase==HMS_RX){
  code=hdrx_poll(s->dispatch->rx);
  if(code<0 || s->phase!=HMS_RX){(void)fail(s,HMS_RX_ERROR);goto bad;}
  if(clock_ok(s,0))goto bad;
  if(!code){s->busy=0;return 0;}
  if(s->last_time>UINT64_MAX-s->budget_us){(void)fail(s,HMS_CLOCK);goto bad;}
  s->deadline=s->last_time+s->budget_us;
  /* hdrx_poll(READY) is idempotent, so HPR performs no second DMA snapshot. */
  code=hpr_step(s->dispatch);
  if(code<0 || s->phase!=HMS_RX){(void)fail(s,HMS_DISPATCH);goto bad;}
  if(clock_ok(s,1))goto bad;
  if(!code){
   if(s->dispatch->phase!=HPR_IDLE || s->no_reply==UINT64_MAX){(void)fail(s,HMS_DISPATCH);goto bad;}
   ++s->no_reply;s->phase=HMS_IDLE;s->busy=0;return 2;
  }
  if(hpr_take(s->dispatch,&s->reply) || s->reply.lifetime!=s->lifetime ||
     (s->reply.kind==HPR_CONTROL?s->reply.length!=96 || !s->reply.control_sequence:s->reply.kind!=HPR_ASCII || s->reply.length!=4 || s->reply.control_sequence) ||
     hdtx_begin(s->tx,&lease)){(void)fail(s,HMS_TX_ERROR);goto bad;}
  memcpy(lease.data,s->reply.data,s->reply.length);s->tx_sequence=s->tx->next_sequence;
  prepared=s->reply;prepared.data=lease.data;s->phase=HMS_TX;
  code=s->wire.prepare(s->wire.context,&prepared,s->tx_sequence,s->deadline);
  if(code || s->phase!=HMS_TX){(void)fail(s,HMS_WIRE_ERROR);goto bad;}
  if(clock_ok(s,1))goto bad;
  if(hdtx_submit(s->tx,&lease,s->reply.length,s->tx_sequence) || s->phase!=HMS_TX){(void)fail(s,HMS_TX_ERROR);goto bad;}
  if(clock_ok(s,1))goto bad;
  s->busy=0;return 0;
 }
 life=ticket=tx=0;code=s->wire.poll(s->wire.context,s->deadline,&life,&ticket,&tx);
 if(code<0 || code>1 || s->phase!=HMS_TX ||
    (code==1 && (life!=s->lifetime || ticket!=s->reply.transfer || tx!=s->tx_sequence || hdtx_wire_event(s->tx,life,tx,1)))){(void)fail(s,HMS_WIRE_ERROR);goto bad;}
 if(clock_ok(s,1))goto bad;
 code=hdtx_poll(s->tx);
 if(code<0 || s->phase!=HMS_TX){(void)fail(s,HMS_TX_ERROR);goto bad;}
 if(clock_ok(s,1))goto bad;
 if(!code){s->busy=0;return 0;}
 if(s->completed==UINT64_MAX || s->retired_before_ack==UINT64_MAX || hdtx_retire(s->tx,s->lifetime,s->tx_sequence)){(void)fail(s,HMS_TX_ERROR);goto bad;}
 before=s->dispatch->reply_completed;code=hpr_finish(s->dispatch,&s->reply,1);
 /* HPR records a completed error reply, then enters its sticky fault. That
  * exact completed frame still needs its source ACK before shutting down. */
 if(code){
  if(s->reply.kind!=HPR_CONTROL || before==UINT64_MAX || s->dispatch->reply_completed!=before+1 ||
     hct_diagnostics(s->dispatch->transaction,&fault,&pending,&seq) || !fault || pending || seq!=s->reply.control_sequence){(void)fail(s,HMS_DISPATCH);goto bad;}
  reply_error=1;
 }
 ++s->retired_before_ack;
 code=s->wire.ack(s->wire.context,s->reply.transfer,s->tx_sequence,s->deadline);
 if(code || s->phase!=HMS_TX){(void)fail(s,HMS_WIRE_ERROR);goto bad;}
 if(clock_ok(s,1))goto bad;
 ++s->completed;s->phase=HMS_IDLE;s->busy=0;
 if(reply_error)return fail(s,HMS_ERROR_REPLY);
 return 1;
bad:s->busy=0;return -1;
}
int hms_stop(struct hms_supervisor *s){return fail(s,HMS_CANCEL);}
