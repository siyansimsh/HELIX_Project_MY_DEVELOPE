#include "ssb_session_controller.h"
#include "legacy_ascii_candidate.h"
#include "control_transaction.h"
#include <string.h>
struct controller {
 struct hsc_diagnostic d;struct hms_supervisor *hms;void *scheduler,*upload,*mode;
 struct hsc_ops ops;hpr_ascii_fn original_ascii;void *original_context;
 const unsigned char *canonical;unsigned char *reserved;size_t total,capacity;
 uint32_t busy,in_scheduler,upload_abort;
};
static size_t aligned(size_t n){size_t a=_Alignof(max_align_t);return ((n+a-1)/a)*a;}
size_t hsc_size(void){return aligned(sizeof(struct controller))+aligned(hsu_size())+aligned(hbm_size());}
static int overlap(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
static uint64_t now(void *p){struct controller *s=p;return s->hms->now(s->hms->context);}
static void upload_abort(void *p){
 struct controller *s=p;s->upload_abort=1;
}
static int fail(struct controller *s,uint32_t reason){
 if(!s || s->d.phase==HSC_ZERO)return -1;
 if(!s->d.fault)s->d.fault=reason;
 s->d.phase=HSC_FAULT;
 /* Gates close before any loader abort callback, never release storage. */
 (void)hfs_stop(s->scheduler);(void)hbm_abort(s->mode);(void)hsu_abort(s->upload);
 if(!s->d.loader_abort_calls){s->d.loader_abort_calls=1;s->ops.load_abort(s->ops.context);}
 return -1;
}
static int read_mode(void *p,uint32_t off,uint64_t deadline,uint32_t *out){struct controller *s=p;return s->ops.mode_read(s->ops.context,off,deadline,out);}
static int write_mode(void *p,uint32_t off,uint32_t value,uint64_t deadline){struct controller *s=p;return s->ops.mode_write(s->ops.context,off,value,deadline);}
static int enter_mode(void *p,uint64_t life,uint64_t upload,size_t total,uint64_t deadline){struct controller *s=p;return hbm_enter(s->mode,life,upload,total,deadline);}
static int leave_mode(void *p,uint64_t deadline){struct controller *s=p;return hbm_leave(s->mode,deadline);}
static int load_begin(void *p,const unsigned char *data,size_t length,uint64_t deadline){struct controller *s=p;return s->ops.load_begin(s->ops.context,data,length,deadline);}
static int load_poll(void *p,uint64_t deadline){struct controller *s=p;return s->ops.load_poll(s->ops.context,deadline);}
static int ascii(void *p,const unsigned char *data,size_t length,uint32_t *value,uint32_t *reply){
 struct controller *s=p;struct hcp_parsed parsed;struct hdrx_owner *rx=s->hms->dispatch->rx;
 if(!s->busy || !s->in_scheduler || s->d.phase!=HSC_NORMAL || s->upload_abort || hcp_parse(data,length,&parsed))return -1;
 if(parsed.command!=HCP_LOAD_SSB)return s->original_ascii(s->original_context,data,length,value,reply);
 if(s->d.ready || rx->state!=HDRX_LEASED || s->hms->phase!=HMS_RX || rx->lifetime!=s->d.lifetime ||
    !rx->transfer || !s->hms->tx->next_sequence || s->hms->tx->next_sequence==UINT64_MAX)return -1;
 s->d.command_ticket=rx->transfer;s->d.ack_tx=s->hms->tx->next_sequence;s->d.phase=HSC_ACK;
 if(hsu_prepare(s->upload,data,length,rx->transfer,s->d.ack_tx) || s->upload_abort)return -1;
 *value=16;*reply=1;return 0;
}
static int enter(struct controller *s){
 if(!s || s->d.phase==HSC_ZERO || s->d.phase==HSC_FAULT)return -1;
 if(s->busy)return fail(s,HSC_REENTRY);
 s->busy=1;return 0;
}
static int end(struct controller *s,int code){s->busy=0;return code;}
static int healthy(struct controller *s,uint64_t deadline){
 if(hfs_poll(s->scheduler,deadline)!=0 || s->d.phase==HSC_FAULT || s->upload_abort)return fail(s,HSC_PLATFORM);
 return 0;
}
int hsc_init(void *p,size_t n,struct hms_supervisor *hms,void *scheduler,const unsigned char *canonical,size_t total,
 unsigned char *reserved,size_t capacity,uint64_t upload,uint32_t budget,const struct hsc_ops *ops){
 struct controller *s=p;struct hfs_diagnostic fd;struct hpf_diagnostic gd;struct hdq_diagnostics qd;
 struct hsu_ops uops;uintptr_t a=(uintptr_t)p,starts[12];size_t sizes[12],size=hsc_size();unsigned int i,j;
 if(!s || a%_Alignof(max_align_t) || n<size || size-1>UINTPTR_MAX-a || s->d.phase!=HSC_ZERO ||
    !hms || !hms->dispatch || !hms->dispatch->rx || !hms->tx || !scheduler || !ops ||
    !ops->mode_read || !ops->mode_write || !ops->load_begin || !ops->load_poll || !ops->load_abort ||
    !canonical || !reserved || !total || total>262144 || total%16 || capacity<total || capacity%64 || (uintptr_t)reserved%64 ||
    !budget || budget>1000000 || !upload || !hms->dispatch->ascii ||
    hms->phase!=HMS_IDLE || hms->busy || !hms->wire_bound || hms->wire_aborted || hms->fault ||
    hms->dispatch->phase!=HPR_IDLE || hms->dispatch->busy || hms->dispatch->rx->state!=HDRX_IDLE ||
    hms->dispatch->rx->max_packet!=8192 || hms->dispatch->rx->capacity<8192 || hms->dispatch->rx->transfer ||
    hms->tx->state!=HDTX_IDLE || hms->tx->transfer || hms->tx->next_sequence!=1 ||
    hfs_diagnostics(scheduler,&fd,&gd,&qd) || !fd.bound || fd.stopped || fd.errors || fd.lifetime!=hms->lifetime ||
    gd.monitor_fault || gd.stopped || qd.phase!=HDQ_READY || qd.fault || qd.isolated)return -1;
 starts[0]=(uintptr_t)hms;sizes[0]=sizeof(*hms);starts[1]=(uintptr_t)hms->dispatch;sizes[1]=sizeof(*hms->dispatch);
 starts[2]=(uintptr_t)hms->dispatch->rx;sizes[2]=sizeof(*hms->dispatch->rx);starts[3]=(uintptr_t)hms->tx;sizes[3]=sizeof(*hms->tx);
 starts[4]=(uintptr_t)hms->dispatch->rx->buffer;sizes[4]=hms->dispatch->rx->capacity;starts[5]=(uintptr_t)hms->dispatch->output;sizes[5]=hms->dispatch->capacity;
 starts[6]=(uintptr_t)hms->tx->buffer;sizes[6]=hms->tx->capacity;starts[7]=(uintptr_t)hms->dispatch->transaction;sizes[7]=hct_size();
 starts[8]=(uintptr_t)scheduler;sizes[8]=hfs_size();starts[9]=(uintptr_t)ops;sizes[9]=sizeof(*ops);
 starts[10]=(uintptr_t)canonical;sizes[10]=total;starts[11]=(uintptr_t)reserved;sizes[11]=capacity;
 for(i=0;i<12;++i){
  if(!sizes[i] || sizes[i]-1>UINTPTR_MAX-starts[i] || overlap(a,size,starts[i],sizes[i]))return -1;
  if(i>=10)for(j=0;j<i;++j)if(overlap(starts[i],sizes[i],starts[j],sizes[j]))return -1;
 }
 memset(s,0,sizeof(*s));s->hms=hms;s->scheduler=scheduler;s->ops=*ops;
 s->canonical=canonical;s->reserved=reserved;s->total=total;s->capacity=capacity;
 s->upload=(unsigned char *)p+aligned(sizeof(*s));s->mode=(unsigned char *)s->upload+aligned(hsu_size());
 uops=(struct hsu_ops){s,now,enter_mode,load_begin,load_poll,leave_mode,upload_abort};
 if(hbm_init(s->mode,hbm_size(),hms->lifetime,128,now,read_mode,write_mode,s) ||
    hsu_init(s->upload,hsu_size(),canonical,total,reserved,capacity,hms->lifetime,upload,budget,&uops))return -1;
 s->d.lifetime=hms->lifetime;s->d.upload=upload;s->d.phase=HSC_UNBOUND;
 s->original_ascii=hms->dispatch->ascii;s->original_context=hms->dispatch->context;
 hms->dispatch->ascii=ascii;hms->dispatch->context=s;return 0;
}
int hsc_bind(void *p,uint64_t deadline){
 struct controller *s=p;
 if(enter(s))return -1;
 if(s->d.phase!=HSC_UNBOUND || healthy(s,deadline) || hbm_bind(s->mode,deadline))return end(s,fail(s,HSC_MODE));
 s->d.bound=1;s->d.phase=HSC_NORMAL;return end(s,0);
}
int hsc_arm(void *p,uint64_t deadline){
 struct controller *s=p;int code;
 if(enter(s))return -1;
 if(!s->d.bound || (s->d.phase!=HSC_NORMAL && s->d.phase!=HSC_READY) || healthy(s,deadline))return end(s,fail(s,HSC_API));
 s->d.phase=HSC_NORMAL;s->in_scheduler=1;code=hfs_arm(s->scheduler,deadline);s->in_scheduler=0;
 if(code || s->upload_abort || s->d.phase==HSC_FAULT)return end(s,fail(s,HSC_PLATFORM));
 return end(s,0);
}
int hsc_step(void *p,uint64_t deadline){
 struct controller *s=p;struct hsu_diagnostic u;struct hdrx_view view;int code;
 if(enter(s))return -1;
 if(!s->d.bound || healthy(s,deadline))return end(s,fail(s,HSC_PLATFORM));
 if(s->d.phase==HSC_READY)return end(s,3);
 if(s->d.phase==HSC_NORMAL || s->d.phase==HSC_ACK){
  s->in_scheduler=1;code=hfs_step(s->scheduler,deadline);s->in_scheduler=0;
  if(code<0 || s->upload_abort || s->d.phase==HSC_FAULT)return end(s,fail(s,HSC_PLATFORM));
  if(s->d.phase==HSC_ACK && code==1){
   if(s->hms->phase!=HMS_IDLE || s->hms->dispatch->phase!=HPR_IDLE || s->hms->tx->state!=HDTX_IDLE ||
      s->hms->reply.transfer!=s->d.command_ticket || s->hms->tx_sequence!=s->d.ack_tx ||
      hsu_ack_complete(s->upload,&s->hms->reply,s->hms->tx_sequence,1))return end(s,fail(s,HSC_IDENTITY));
   s->d.phase=HSC_BULK;
  }
  return end(s,code);
 }
 if(s->d.phase!=HSC_BULK && s->d.phase!=HSC_LOADING)return end(s,fail(s,HSC_API));
 if(hbm_poll(s->mode,deadline) || hsu_diagnostics(s->upload,&u))return end(s,fail(s,HSC_MODE));
 if(s->d.phase==HSC_BULK && u.received<u.total){
  struct hdrx_owner *rx=s->hms->dispatch->rx;
  if(rx->state==HDRX_IDLE && hdrx_start(rx))return end(s,fail(s,HSC_RX));
  if(healthy(s,deadline))return end(s,-1);
  code=hdrx_poll(rx);
  if(code<0 || healthy(s,deadline))return end(s,fail(s,HSC_RX));
  if(code){
   if(hdrx_take(rx,&view) || hsu_ingest(s->upload,&view) || hdrx_release(rx,&view))return end(s,fail(s,HSC_UPLOAD));
   ++s->d.bulk_packets;
  }
 }
 code=hsu_step(s->upload);
 if(code<0 || s->upload_abort || healthy(s,deadline))return end(s,fail(s,HSC_UPLOAD));
 if(hsu_diagnostics(s->upload,&u))return end(s,fail(s,HSC_UPLOAD));
 if(code==1){s->d.ready=1;s->d.phase=HSC_READY;return end(s,3);}
 if(u.phase==HSU_LOADING)s->d.phase=HSC_LOADING;
 return end(s,0);
}
int hsc_stop(void *p){return fail(p,HSC_CANCEL);}
int hsc_poll_stop(void *p,uint64_t deadline){
 struct controller *s=p;int code;
 if(!s || s->d.phase!=HSC_FAULT || s->busy)return -1;
 s->busy=1;code=hfs_poll(s->scheduler,deadline);return end(s,code);
}
int hsc_diagnostics(void *p,struct hsc_diagnostic *d,struct hsu_diagnostic *u,struct hbm_diagnostic *b){
 struct controller *s=p;uintptr_t addresses[3];size_t sizes[3];unsigned int i,j;
 if(!s || s->d.phase==HSC_ZERO || !d || !u || !b)return -1;
 addresses[0]=(uintptr_t)d;sizes[0]=sizeof(*d);addresses[1]=(uintptr_t)u;sizes[1]=sizeof(*u);addresses[2]=(uintptr_t)b;sizes[2]=sizeof(*b);
 for(i=0;i<3;++i){
  if(overlap((uintptr_t)p,hsc_size(),addresses[i],sizes[i]) || overlap((uintptr_t)s->canonical,s->total,addresses[i],sizes[i]) ||
     overlap((uintptr_t)s->reserved,s->capacity,addresses[i],sizes[i]) || overlap((uintptr_t)s->hms->dispatch->rx->buffer,s->hms->dispatch->rx->capacity,addresses[i],sizes[i]))return -1;
  for(j=0;j<i;++j)if(overlap(addresses[i],sizes[i],addresses[j],sizes[j]))return -1;
 }
 *d=s->d;return hsu_diagnostics(s->upload,u) || hbm_diagnostics(s->mode,b)?-1:0;
}
