#include "ps_rx_dispatch.h"
#include "legacy_ascii_candidate.h"
#include "control_transaction.h"
#include "control_transaction_fault.h"
#include <string.h>

static int overlap(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
static int fail(struct hpr_dispatch *s,enum hpr_fault why){
 uint32_t fault,pending;uint64_t seq;
 if(!s || s->phase==HPR_ZERO)return -1;
 if(!s->fault)s->fault=(uint32_t)why;
 s->phase=HPR_FAULT;(void)hdrx_abort(s->rx);(void)hct_external_fault(s->transaction);
 if(!s->in_hct && !hct_diagnostics(s->transaction,&fault,&pending,&seq) && pending){
  (void)hct_tx_complete(s->transaction,seq,0);++s->failed_pending;
 }
 return -1;
}
int hpr_init(struct hpr_dispatch *s,struct hdrx_owner *rx,void *transaction,
             unsigned char *output,size_t capacity,hpr_ascii_fn ascii,void *context){
 uint32_t fault,pending;uint64_t seq;uintptr_t out=(uintptr_t)output;
 if(!s || s->phase!=HPR_ZERO || !rx || rx->state!=HDRX_IDLE || rx->max_packet<127 ||
    !transaction || !output || capacity<96 || out>UINTPTR_MAX-(capacity-1) || !ascii ||
    overlap(out,capacity,(uintptr_t)rx->buffer,rx->capacity) ||
    overlap(out,capacity,(uintptr_t)rx,sizeof(*rx)) ||
    overlap(out,capacity,(uintptr_t)s,sizeof(*s)) ||
    overlap(out,capacity,(uintptr_t)transaction,hct_size()) ||
    overlap((uintptr_t)rx->buffer,rx->capacity,(uintptr_t)transaction,hct_size()) ||
    overlap((uintptr_t)s,sizeof(*s),(uintptr_t)rx->buffer,rx->capacity) ||
    overlap((uintptr_t)s,sizeof(*s),(uintptr_t)rx,sizeof(*rx)) ||
    overlap((uintptr_t)s,sizeof(*s),(uintptr_t)transaction,hct_size()) ||
    hct_diagnostics(transaction,&fault,&pending,&seq) || fault || pending || seq)return -1;
 s->rx=rx;s->transaction=transaction;s->output=output;s->capacity=capacity;s->ascii=ascii;s->context=context;
 memset(&s->reply,0,sizeof(s->reply));s->ascii_dispatched=0;s->ascii_no_reply=0;s->control_dispatched=0;
 s->reply_completed=0;s->failed_pending=0;s->fault=0;s->busy=0;s->in_hct=0;s->phase=HPR_IDLE;return 0;
}
int hpr_arm(struct hpr_dispatch *s){
 uint32_t fault,pending;uint64_t seq;
 if(!s || s->phase!=HPR_IDLE || s->busy)return fail(s,HPR_API);
 if(hct_diagnostics(s->transaction,&fault,&pending,&seq) || fault || pending)return fail(s,HPR_CONSUMER);
 s->busy=1;
 if(hdrx_start(s->rx) || s->phase!=HPR_IDLE){s->busy=0;return fail(s,HPR_RX_ERROR);}
 s->phase=HPR_RX;s->busy=0;return 0;
}
int hpr_step(struct hpr_dispatch *s){
 struct hdrx_view view;struct hcp_parsed parsed;unsigned char packed[96];
 uint64_t seq=0;uint32_t value=0,has_reply=0,kind;size_t length=0;int code;
 if(!s || s->phase!=HPR_RX || s->busy)return fail(s,HPR_API);
 s->busy=1;code=hdrx_poll(s->rx);
 if(code<0 || s->phase!=HPR_RX)goto rx_bad;
 if(!code){s->busy=0;return 0;}
 if(hdrx_take(s->rx,&view))goto rx_bad;
 s->phase=HPR_DISPATCH;
 kind=view.length>=4 && !memcmp(view.data,"HRE1",4)?HPR_CONTROL:HPR_ASCII;
 if(kind==HPR_CONTROL){
  if(s->control_dispatched==UINT64_MAX)goto consumer_bad;
  s->in_hct=1;code=hct_handle(s->transaction,view.data,view.length,packed,sizeof(packed),&seq);s->in_hct=0;
  if(code!=96 || s->phase!=HPR_DISPATCH)goto consumer_bad;
  length=96;++s->control_dispatched;
 }else{
  code=hcp_parse(view.data,view.length,&parsed);
  if(code!=SUCCESS && code!=HCP_EMPTY){s->busy=0;return fail(s,HPR_FORMAT);}
  if(s->ascii_dispatched==UINT64_MAX || s->ascii_no_reply==UINT64_MAX)goto consumer_bad;
  if(code!=HCP_EMPTY && s->ascii(s->context,view.data,view.length,&value,&has_reply))goto consumer_bad;
  if(s->phase!=HPR_DISPATCH || has_reply>1)goto consumer_bad;
  if(has_reply){
   packed[0]=(unsigned char)value;packed[1]=(unsigned char)(value>>8);
   packed[2]=(unsigned char)(value>>16);packed[3]=(unsigned char)(value>>24);length=4;
  }
  ++s->ascii_dispatched;
 }
 if(hdrx_release(s->rx,&view))goto rx_bad;
 if(!length){++s->ascii_no_reply;s->phase=HPR_IDLE;s->busy=0;return 0;}
 memcpy(s->output,packed,length);
 s->reply=(struct hpr_reply){s->output,length,view.lifetime,view.transfer,seq,kind};
 s->phase=HPR_REPLY;s->busy=0;return 1;
rx_bad:s->busy=0;return fail(s,HPR_RX_ERROR);
consumer_bad:s->busy=0;return fail(s,HPR_CONSUMER);
}
int hpr_take(struct hpr_dispatch *s,struct hpr_reply *reply){
 if(!s || s->phase!=HPR_REPLY || s->busy || !reply ||
    overlap((uintptr_t)reply,sizeof(*reply),(uintptr_t)s->rx->buffer,s->rx->capacity) ||
    overlap((uintptr_t)reply,sizeof(*reply),(uintptr_t)s->output,s->capacity) ||
    overlap((uintptr_t)reply,sizeof(*reply),(uintptr_t)s,sizeof(*s)) ||
    overlap((uintptr_t)reply,sizeof(*reply),(uintptr_t)s->rx,sizeof(*s->rx)) ||
    overlap((uintptr_t)reply,sizeof(*reply),(uintptr_t)s->transaction,hct_size()))return fail(s,HPR_API);
 *reply=s->reply;return 0;
}
int hpr_finish(struct hpr_dispatch *s,const struct hpr_reply *reply,int success){
 uint32_t fault,pending;uint64_t seq;
 if(!s || s->phase!=HPR_REPLY || s->busy || !reply || success!=1 ||
    reply->data!=s->reply.data || reply->length!=s->reply.length || reply->lifetime!=s->reply.lifetime ||
    reply->transfer!=s->reply.transfer || reply->control_sequence!=s->reply.control_sequence ||
    reply->kind!=s->reply.kind || s->reply_completed==UINT64_MAX)return fail(s,HPR_COMPLETION);
 if(reply->kind==HPR_CONTROL && hct_tx_complete(s->transaction,reply->control_sequence,1))return fail(s,HPR_COMPLETION);
 ++s->reply_completed;s->phase=HPR_IDLE;
 if(hct_diagnostics(s->transaction,&fault,&pending,&seq) || fault || pending)return fail(s,HPR_CONSUMER);
 return 0;
}
int hpr_stop(struct hpr_dispatch *s){return fail(s,HPR_CANCEL);}
