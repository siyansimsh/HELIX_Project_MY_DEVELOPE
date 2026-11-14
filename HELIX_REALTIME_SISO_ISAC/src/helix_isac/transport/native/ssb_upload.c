#include "ssb_upload.h"
#include "legacy_ascii_candidate.h"
#include <string.h>
struct upload {
 struct hsu_diagnostic d;struct hsu_ops ops;const unsigned char *canonical;
 unsigned char *buffer;size_t capacity;uint64_t ack_deadline;uint32_t budget,busy;
};
static int overlap(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
size_t hsu_size(void){return sizeof(struct upload);}
static int fail(struct upload *s,uint32_t why){
 if(!s || s->d.phase==HSU_ZERO)return -1;
 if(!s->d.fault)s->d.fault=why;
 s->d.phase=HSU_FAULT;
 if(!s->d.abort_calls){s->d.abort_calls=1;s->ops.abort(s->ops.context);}
 return -1;
}
static int tick(struct upload *s,int initial){
 uint64_t t=s->ops.now(s->ops.context);
 if(s->d.phase==HSU_FAULT)return -1;
 if((!initial && t<s->d.last_time) || (initial && t>UINT64_MAX-s->budget))return fail(s,HSU_CLOCK);
 s->d.last_time=t;
 if(initial){s->d.deadline=t+s->budget;s->ack_deadline=t+(s->budget<25000?s->budget:25000U);}
 if(t>=s->d.deadline || (s->d.phase==HSU_ACK && t>=s->ack_deadline))return fail(s,HSU_TIMEOUT);
 return 0;
}
static int enter(struct upload *s){
 if(!s || s->d.phase==HSU_ZERO || s->d.phase==HSU_FAULT)return -1;
 if(s->busy)return fail(s,HSU_REENTRY);
 s->busy=1;return 0;
}
static int leave(struct upload *s,int code){s->busy=0;return code;}
int hsu_init(void *p,size_t n,const unsigned char *canonical,size_t total,unsigned char *buffer,size_t capacity,
 uint64_t lifetime,uint64_t id,uint32_t budget,const struct hsu_ops *ops){
 struct upload *s=p;uintptr_t a=(uintptr_t)p,b=(uintptr_t)buffer,c=(uintptr_t)canonical;
 if(!s || a%_Alignof(struct upload) || n<sizeof(*s) || s->d.phase!=HSU_ZERO || !canonical || !buffer ||
    !total || total>262144 || total%16 || capacity<total || capacity%64 || b%64 || !lifetime || !id ||
    !budget || budget>1000000 || !ops || !ops->now || !ops->enter_mode || !ops->load_begin || !ops->load_poll || !ops->leave_mode || !ops->abort ||
    sizeof(*s)-1>UINTPTR_MAX-a || total-1>UINTPTR_MAX-c || capacity-1>UINTPTR_MAX-b ||
    overlap(a,sizeof(*s),b,capacity) || overlap(a,sizeof(*s),c,total) || overlap(b,capacity,c,total) ||
    overlap(a,sizeof(*s),(uintptr_t)ops,sizeof(*ops)) || overlap(b,capacity,(uintptr_t)ops,sizeof(*ops)))return -1;
 memset(s,0,sizeof(*s));s->ops=*ops;s->canonical=canonical;s->buffer=buffer;s->capacity=capacity;s->budget=budget;
 s->d=(struct hsu_diagnostic){.lifetime=lifetime,.upload=id,.total=(uint32_t)total,.phase=HSU_IDLE};return 0;
}
int hsu_prepare(void *p,const unsigned char *input,size_t length,uint64_t rx,uint64_t tx){
 struct upload *s=p;struct hcp_parsed cmd;int code;uint64_t packets;
 if(enter(s))return -1;
 if(s->d.phase!=HSU_IDLE){code=fail(s,HSU_API);goto done;}
 if(!input || !length || overlap((uintptr_t)input,length,(uintptr_t)s,sizeof(*s)) ||
    overlap((uintptr_t)input,length,(uintptr_t)s->buffer,s->capacity) ||
    hcp_parse(input,length,&cmd) || cmd.command!=HCP_LOAD_SSB || cmd.arguments[0].u!=s->d.total){code=fail(s,HSU_FORMAT);goto done;}
 packets=(s->d.total+8191U)/8192U;
 if(!rx || rx>UINT64_MAX-packets || !tx || tx==UINT64_MAX){code=fail(s,HSU_IDENTITY);goto done;}
 s->d.request_ticket=rx;s->d.ack_tx=tx;s->d.next_rx=rx+1;s->d.phase=HSU_ACK;
 if(tick(s,1)){code=-1;goto done;}
 code=s->ops.enter_mode(s->ops.context,s->d.lifetime,s->d.upload,s->d.total,s->d.deadline);
 if(s->d.phase!=HSU_ACK || code || tick(s,0)){code=fail(s,HSU_IO);goto done;}
 s->d.mode_entered=1;code=0;
done:return leave(s,code);
}
int hsu_ack_complete(void *p,const struct hpr_reply *reply,uint64_t tx,int success){
 struct upload *s=p;int code=-1;
 if(enter(s))return -1;
 if(s->d.phase!=HSU_ACK || !s->d.mode_entered){(void)fail(s,HSU_API);goto done;}
 if(tick(s,0))goto done;
 if(!reply || !reply->data || reply->length!=4 || reply->lifetime!=s->d.lifetime || reply->transfer!=s->d.request_ticket ||
    reply->control_sequence || reply->kind!=HPR_ASCII || tx!=s->d.ack_tx || success!=1 ||
    memcmp(reply->data,"\x10\0\0\0",4)){(void)fail(s,HSU_IDENTITY);goto done;}
 s->d.phase=HSU_RECEIVE;code=0;
done:return leave(s,code);
}
int hsu_ingest(void *p,const struct hdrx_view *view){
 struct upload *s=p;size_t need;int code=-1;
 if(enter(s))return -1;
 if(s->d.phase!=HSU_RECEIVE || s->d.received>=s->d.total){(void)fail(s,HSU_API);goto done;}
 if(tick(s,0))goto done;
 need=s->d.total-s->d.received;if(need>8192)need=8192;
 if(!view || view->lifetime!=s->d.lifetime || view->transfer!=s->d.next_rx){(void)fail(s,HSU_IDENTITY);goto done;}
 if(!view->data || view->length!=need || view->length-1>UINTPTR_MAX-(uintptr_t)view->data ||
    overlap((uintptr_t)view->data,view->length,(uintptr_t)s,sizeof(*s)) ||
    overlap((uintptr_t)view->data,view->length,(uintptr_t)s->buffer,s->capacity) ||
    overlap((uintptr_t)view->data,view->length,(uintptr_t)s->canonical,s->d.total)){(void)fail(s,HSU_LENGTH);goto done;}
 if(memcmp(view->data,s->canonical+s->d.received,need)){(void)fail(s,HSU_CONTENT);goto done;}
 memcpy(s->buffer+s->d.received,view->data,need);s->d.received+=(uint32_t)need;++s->d.packets;
 if(s->d.received<s->d.total)++s->d.next_rx;
 code=0;
done:return leave(s,code);
}
int hsu_step(void *p){
 struct upload *s=p;int code=-1;
 if(enter(s))return -1;
 if(s->d.phase==HSU_READY)return leave(s,1);
 if(s->d.phase==HSU_IDLE)return leave(s,0);
 if(s->d.phase==HSU_ACK){code=tick(s,0);goto done;}
 if(s->d.phase!=HSU_RECEIVE && s->d.phase!=HSU_LOADING){(void)fail(s,HSU_API);goto done;}
 if(tick(s,0))goto done;
 if(s->d.phase==HSU_RECEIVE){
  if(s->d.received!=s->d.total){code=0;goto done;}
  s->d.phase=HSU_LOADING;s->d.load_started=1;
  code=s->ops.load_begin(s->ops.context,s->buffer,s->d.total,s->d.deadline);
  if(code || s->d.phase!=HSU_LOADING || tick(s,0)){code=fail(s,HSU_IO);goto done;}
  code=0;goto done;
 }
 code=s->ops.load_poll(s->ops.context,s->d.deadline);
 if(code<0 || code>1 || s->d.phase!=HSU_LOADING || tick(s,0)){code=fail(s,HSU_IO);goto done;}
 if(!code)goto done;
 s->d.load_completed=1;code=s->ops.leave_mode(s->ops.context,s->d.deadline);
 if(code || s->d.phase!=HSU_LOADING || tick(s,0)){code=fail(s,HSU_IO);goto done;}
 s->d.mode_left=1;s->d.phase=HSU_READY;code=1;
done:return leave(s,code);
}
int hsu_abort(void *p){return fail(p,HSU_CANCEL);}
int hsu_diagnostics(void *p,struct hsu_diagnostic *out){
 struct upload *s=p;if(!s || s->d.phase==HSU_ZERO || !out || overlap((uintptr_t)out,sizeof(*out),(uintptr_t)s,sizeof(*s)) ||
    overlap((uintptr_t)out,sizeof(*out),(uintptr_t)s->buffer,s->capacity) || overlap((uintptr_t)out,sizeof(*out),(uintptr_t)s->canonical,s->d.total))return -1;
 *out=s->d;return 0;
}
