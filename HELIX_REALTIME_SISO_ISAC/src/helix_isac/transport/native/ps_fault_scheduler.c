#include "ps_fault_scheduler.h"
#include "control_transaction.h"
#include <string.h>
struct scheduler {
 struct hms_supervisor *hms;void *guard,*dma;struct hfs_diagnostic d;
 hpf_read_fn read;hpf_write_fn write;void *context;
 uint32_t initialized,busy,guard_ready,dma_ready;
};
static size_t aligned(size_t n){size_t a=_Alignof(max_align_t);return ((n+a-1)/a)*a;}
size_t hfs_size(void){return aligned(sizeof(struct scheduler))+aligned(hpf_size())+aligned(hdq_size());}
static int overlap(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
static void trip(struct scheduler *s,uint32_t reason,uint32_t errors){
 if(!s || !s->initialized)return;
 s->d.errors|=errors;
 if(!s->d.stopped){s->d.stopped=1;s->d.reason=reason;++s->d.stop_requests;}
 if(s->dma_ready && hdq_stop(s->dma)<0)s->d.errors|=HFS_DMA_ERROR;
 if(s->guard_ready)(void)hpf_stop(s->guard);
 else (void)hms_stop(s->hms);
}
static uint64_t now(void *p){struct scheduler *s=p;return s->hms->now(s->hms->context);}
static int read_pfs(void *p,uint32_t offset,uint64_t deadline,uint32_t *out){
 struct scheduler *s=p;uint32_t v=0;int code=s->read(s->context,offset,deadline,&v);
 if(code){trip(s,HFS_MONITOR,HFS_MONITOR_ERROR);return -1;}
 if((offset==8 && (v&2U)) || (offset==12 && v))trip(s,HFS_PLATFORM,0);
 *out=v;return 0;
}
static int write_pfs(void *p,uint32_t offset,uint32_t value,uint64_t deadline){
 struct scheduler *s=p;int code=s->write(s->context,offset,value,deadline);
 if(code)trip(s,HFS_MONITOR,HFS_MONITOR_ERROR);
 return code;
}
int hfs_init(void *p,size_t n,struct hms_supervisor *hms,const struct hdq_io *io,
 uint32_t budget,uint32_t polls,uint32_t calls,hpf_read_fn read,hpf_write_fn write,void *context){
 struct scheduler *s=p;uintptr_t a=(uintptr_t)p,starts[8];size_t sizes[8],total=hfs_size();unsigned int i;
 if(!s || a%_Alignof(max_align_t) || n<total || total-1>UINTPTR_MAX-a || s->initialized ||
    !hms || !hms->dispatch || !hms->dispatch->rx || !hms->tx || !io || !read || !write ||
    calls<64 || calls>4096 || overlap(a,total,(uintptr_t)io,sizeof(*io)))return -1;
 starts[0]=(uintptr_t)hms;sizes[0]=sizeof(*hms);starts[1]=(uintptr_t)hms->dispatch;sizes[1]=sizeof(*hms->dispatch);
 starts[2]=(uintptr_t)hms->dispatch->rx;sizes[2]=sizeof(*hms->dispatch->rx);starts[3]=(uintptr_t)hms->tx;sizes[3]=sizeof(*hms->tx);
 starts[4]=(uintptr_t)hms->dispatch->rx->buffer;sizes[4]=hms->dispatch->rx->capacity;starts[5]=(uintptr_t)hms->tx->buffer;sizes[5]=hms->tx->capacity;
 starts[6]=(uintptr_t)hms->dispatch->output;sizes[6]=hms->dispatch->capacity;starts[7]=(uintptr_t)hms->dispatch->transaction;sizes[7]=hct_size();
 for(i=0;i<8;++i)if(overlap(a,total,starts[i],sizes[i]))return -1;
 /* Validate through HDQ before mutating scheduler or installing guard. */
 s->dma=(unsigned char *)p+aligned(sizeof(*s))+aligned(hpf_size());
 if(hdq_bind(s->dma,hdq_size(),hms,io,budget,polls))return -1;
 s->hms=hms;s->guard=(unsigned char *)p+aligned(sizeof(*s));s->dma_ready=1;
 s->read=read;s->write=write;s->context=context;s->initialized=1;s->busy=1;s->d.lifetime=hms->lifetime;
 if(hpf_init(s->guard,hpf_size(),hms,calls,now,read_pfs,write_pfs,s)){
  trip(s,HFS_API,HFS_API_ERROR);s->busy=0;return -1;
 }
 s->guard_ready=1;s->busy=0;
 if(s->d.stopped){trip(s,HFS_API,HFS_API_ERROR);return -1;}
 return 0;
}
static int enter(struct scheduler *s){
 if(!s || !s->initialized)return -1;
 if(s->busy){trip(s,HFS_REENTRY,HFS_REENTRY_ERROR);return -1;}
 s->busy=1;return 0;
}
static void sync_failure(struct scheduler *s,int code){
 struct hpf_diagnostic d;
 if(hpf_diagnostics(s->guard,&d)){trip(s,HFS_API,HFS_API_ERROR);return;}
 if(d.monitor_fault)trip(s,HFS_MONITOR,HFS_MONITOR_ERROR);
 else if(d.stopped || code<0 || s->hms->phase==HMS_FAULT)trip(s,HFS_PLATFORM,0);
}
int hfs_bind(void *p,uint64_t deadline){
 struct scheduler *s=p;int code;
 if(enter(s))return -1;
 if(s->d.bound || s->d.stopped){trip(s,HFS_API,HFS_API_ERROR);s->busy=0;return -1;}
 code=hpf_bind(s->guard,deadline);sync_failure(s,code);
 if(!code && !s->d.stopped)s->d.bound=1;
 s->busy=0;return code || s->d.errors || s->d.stopped?-1:0;
}
static int operate(struct scheduler *s,uint64_t deadline,int arm){
 int code;
 if(!s || !s->initialized)return -1;
 if(s->d.stopped || s->d.errors)return -1;
 if(enter(s))return -1;
 if(!s->d.bound){trip(s,HFS_API,HFS_API_ERROR);s->busy=0;return -1;}
 code=arm?hpf_arm(s->guard,deadline):hpf_step(s->guard,deadline);
 sync_failure(s,code);s->busy=0;
 return s->d.stopped || s->d.errors?-1:code;
}
int hfs_arm(void *p,uint64_t deadline){return operate(p,deadline,1);}
int hfs_step(void *p,uint64_t deadline){return operate(p,deadline,0);}
int hfs_poll(void *p,uint64_t deadline){
 struct scheduler *s=p;int code=0,dma=0;struct hpf_diagnostic guard;
 if(enter(s))return -1;
 if(!s->d.bound){trip(s,HFS_API,HFS_API_ERROR);s->busy=0;return -1;}
 if(!(s->d.errors&HFS_MONITOR_ERROR)){code=hpf_poll(s->guard,deadline);sync_failure(s,code);}
 if(s->d.stopped){dma=hdq_poll(s->dma);if(dma<0)s->d.errors|=HFS_DMA_ERROR;}
 if(hpf_diagnostics(s->guard,&guard)){trip(s,HFS_API,HFS_API_ERROR);}
 s->busy=0;
 if(s->d.errors)return -1;
 if(!s->d.stopped)return 0;
 return guard.bank_valid && dma==1?2:1;
}
int hfs_stop(void *p){
 struct scheduler *s=p;if(!s || !s->initialized)return -1;
 if(s->busy)trip(s,HFS_REENTRY,HFS_REENTRY_ERROR);else trip(s,HFS_CANCEL,0);
 return -1;
}
int hfs_diagnostics(void *p,struct hfs_diagnostic *d,struct hpf_diagnostic *g,struct hdq_diagnostics *q){
 struct scheduler *s=p;size_t n=hfs_size();
 if(!s || !s->initialized || !d || !g || !q || overlap((uintptr_t)p,n,(uintptr_t)d,sizeof(*d)) ||
    overlap((uintptr_t)p,n,(uintptr_t)g,sizeof(*g)) || overlap((uintptr_t)p,n,(uintptr_t)q,sizeof(*q)))return -1;
 *d=s->d;return hpf_diagnostics(s->guard,g) || hdq_diagnostics(s->dma,q)?-1:0;
}
