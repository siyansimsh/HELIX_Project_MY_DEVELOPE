#include "mixed_wire_source.h"
#include <string.h>
static int overlap(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
static int fail(struct hmw_source *s){
 if(s && s->initialized){s->fault=1;(void)hwe_poison(s->control);(void)hle_poison(s->legacy);}return -1;
}
static uint64_t u64(const unsigned char *p){unsigned int i;uint64_t value=0;for(i=0;i<8;++i)value|=(uint64_t)p[i]<<(8*i);return value;}
static int attest(void *context,uint64_t life,uint64_t next,uint64_t deadline){
 struct hmw_source *s=context;
 if(!s || !s->initialized || s->fault || s->bound || life!=s->lifetime || next!=1 ||
    hwe_bind(s->control,deadline) || hle_bind(s->legacy,deadline) || hwe_ready(s->control,life,1,deadline))return fail(s);
 s->bound=1;return 0;
}
static int prepare(void *context,const struct hpr_reply *reply,uint64_t tx,uint64_t deadline){
 struct hmw_source *s=context;int code;
 if(!s || !s->initialized || s->fault || !s->bound || s->active || !reply || !reply->data || reply->lifetime!=s->lifetime ||
    reply->transfer<=s->last_rx || reply->transfer==UINT64_MAX || tx!=s->next_tx || tx==UINT64_MAX)return fail(s);
 if(reply->kind==HPR_CONTROL){
  if(reply->length!=96 || !reply->control_sequence || memcmp(reply->data,"HRT1\x01\x00\x01\x00",8) || u64(reply->data+8)!=reply->control_sequence)return fail(s);
  code=hwe_begin(s->control,reply->data,reply->length,deadline);
 }else if(reply->kind==HPR_ASCII && reply->length==4 && !reply->control_sequence)
  code=hle_begin(s->legacy,reply->transfer,tx,reply->data,reply->length,deadline);
 else return fail(s);
 if(code)return fail(s);
 s->reply=*reply;s->tx_sequence=tx;s->active=1;s->delivered=0;return 0;
}
static int poll(void *context,uint64_t deadline,uint64_t *life,uint64_t *ticket,uint64_t *tx){
 struct hmw_source *s=context;uint64_t observed_life=0,observed_ticket=0,observed_tx=0;int code;
 if(!s || !s->initialized || s->fault || !s->active || !life || !ticket || !tx)return fail(s);
 if(s->delivered)return 0;
 if(s->reply.kind==HPR_CONTROL){
  code=hwe_poll(s->control,deadline,&observed_life,&observed_tx);
  if(code==1){if(observed_tx!=s->reply.control_sequence)return fail(s);observed_ticket=s->reply.transfer;observed_tx=s->tx_sequence;}
 }else code=hle_poll(s->legacy,deadline,&observed_life,&observed_ticket,&observed_tx);
 if(code<0 || code>1 || (code==1 && (observed_life!=s->lifetime || observed_ticket!=s->reply.transfer || observed_tx!=s->tx_sequence)))return fail(s);
 if(!code)return 0;
 s->delivered=1;*life=observed_life;*ticket=observed_ticket;*tx=observed_tx;return 1;
}
static int ack(void *context,uint64_t ticket,uint64_t tx,uint64_t deadline){
 struct hmw_source *s=context;int code;
 if(!s || !s->initialized || s->fault || !s->active || !s->delivered || ticket!=s->reply.transfer || tx!=s->tx_sequence)return fail(s);
 code=s->reply.kind==HPR_CONTROL?hwe_ack(s->control,s->reply.control_sequence,deadline):hle_ack(s->legacy,ticket,tx,deadline);
 if(code)return fail(s);
 s->last_rx=ticket;++s->next_tx;s->active=0;s->delivered=0;return 0;
}
static void abort_source(void *context){(void)fail(context);}
int hmw_init(struct hmw_source *s,void *control,size_t control_size,void *legacy,size_t legacy_size,uint64_t life,uint32_t calls,
 hwe_now_fn cnow,hwe_read_fn cr,hwe_write_fn cw,void *cc,hle_now_fn lnow,hle_read_fn lr,hle_write_fn lw,void *lc){
 if(!s || s->initialized || !control || !legacy || control_size<hwe_size() || legacy_size<hle_size() ||
    control_size-1>UINTPTR_MAX-(uintptr_t)control || legacy_size-1>UINTPTR_MAX-(uintptr_t)legacy ||
    overlap((uintptr_t)control,control_size,(uintptr_t)legacy,legacy_size) ||
    overlap((uintptr_t)s,sizeof(*s),(uintptr_t)control,control_size) || overlap((uintptr_t)s,sizeof(*s),(uintptr_t)legacy,legacy_size))return -1;
 s->control=control;s->legacy=legacy;s->initialized=1;s->fault=0;s->bound=0;s->active=0;s->delivered=0;s->lifetime=life;s->next_tx=1;s->tx_sequence=0;s->last_rx=0;
 memset(&s->reply,0,sizeof(s->reply));
 if(hwe_init(control,control_size,life,calls,cnow,cr,cw,cc) || hle_init(legacy,legacy_size,life,calls,lnow,lr,lw,lc))return fail(s);
 return 0;
}
int hmw_ops(struct hmw_source *s,struct hms_wire_ops *ops){
 if(!s || !s->initialized || s->fault || !ops)return -1;
 *ops=(struct hms_wire_ops){s,attest,prepare,poll,ack,abort_source};return 0;
}
