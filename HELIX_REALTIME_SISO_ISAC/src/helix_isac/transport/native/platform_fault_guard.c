#include "platform_fault_guard.h"
#include "control_transaction.h"
#include <string.h>
struct guard {
 struct hms_supervisor *hms;hpf_now_fn now;hpf_read_fn read;hpf_write_fn write;void *context;
 uint64_t lifetime,last_time;uint32_t initialized,bound,busy,calls,max_calls;
 struct hpf_diagnostic d;
};
size_t hpf_size(void){return sizeof(struct guard);}
static int overlaps(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
static void stop(struct guard *s){if(!s->d.stopped){s->d.stopped=1;s->d.stop_io_calls=s->calls;(void)hms_stop(s->hms);}}
static int fail(struct guard *s,uint32_t why){if(s && s->initialized){if(!s->d.monitor_fault)s->d.monitor_fault=why;stop(s);}return -1;}
static int clock_ok(struct guard *s,uint64_t deadline){
 uint64_t now=s->now(s->context);if(now<s->last_time || now>=deadline)return fail(s,2);s->last_time=now;return 0;
}
static int enter(struct guard *s,uint64_t deadline){
 if(!s || !s->initialized)return -1;
 if(s->busy || s->d.monitor_fault)return fail(s,1);
 s->busy=1;s->calls=0;return clock_ok(s,deadline);
}
static int leave(struct guard *s,int code){s->busy=0;return code;}
static int step(struct guard *s,uint64_t deadline){if(s->d.monitor_fault || s->calls>=s->max_calls || clock_ok(s,deadline))return fail(s,3);++s->calls;return 0;}
static int rd(struct guard *s,uint32_t offset,uint64_t deadline,uint32_t *out){
 uint32_t data=0;if(step(s,deadline) || s->read(s->context,offset,deadline,&data) || s->d.monitor_fault || clock_ok(s,deadline))return fail(s,3);*out=data;return 0;
}
static int wr(struct guard *s,uint32_t offset,uint32_t value,uint64_t deadline){
 if(step(s,deadline) || s->write(s->context,offset,value,deadline) || s->d.monitor_fault || clock_ok(s,deadline))return fail(s,3);
 return 0;
}
static int eq(struct guard *s,uint32_t offset,uint32_t expected,uint64_t deadline){uint32_t value;return rd(s,offset,deadline,&value) || value!=expected?fail(s,4):0;}
static uint64_t u64(const uint32_t *p){return p[0]|((uint64_t)p[1]<<32);}
static int nonce(struct guard *s,uint64_t deadline){uint32_t v[2];return rd(s,16,deadline,v) || rd(s,20,deadline,v+1) || u64(v)!=s->lifetime?fail(s,4):0;}
int hpf_init(void *state,size_t size,struct hms_supervisor *hms,uint32_t calls,hpf_now_fn now,hpf_read_fn read,hpf_write_fn write,void *context){
 struct guard *s=state;uintptr_t starts[8];size_t sizes[8];unsigned int i;
 if(!s || size<sizeof(*s) || s->initialized || !hms || hms->phase!=HMS_IDLE || !hms->wire_bound || hms->dispatch->rx->transfer ||
    !now || !read || !write || calls<64 || calls>4096)return -1;
 starts[0]=(uintptr_t)hms;sizes[0]=sizeof(*hms);starts[1]=(uintptr_t)hms->dispatch;sizes[1]=sizeof(*hms->dispatch);
 starts[2]=(uintptr_t)hms->tx;sizes[2]=sizeof(*hms->tx);starts[3]=(uintptr_t)hms->dispatch->rx->buffer;sizes[3]=hms->dispatch->rx->capacity;
 starts[4]=(uintptr_t)hms->dispatch->output;sizes[4]=hms->dispatch->capacity;starts[5]=(uintptr_t)hms->tx->buffer;sizes[5]=hms->tx->capacity;
 starts[6]=(uintptr_t)hms->dispatch->rx;sizes[6]=sizeof(*hms->dispatch->rx);starts[7]=(uintptr_t)hms->dispatch->transaction;sizes[7]=hct_size();
 for(i=0;i<8;++i)if(overlaps((uintptr_t)s,sizeof(*s),starts[i],sizes[i]))return -1;
 memset(s,0,sizeof(*s));s->hms=hms;s->now=now;s->read=read;s->write=write;s->context=context;s->max_calls=calls;
 s->lifetime=hms->lifetime;s->d.lifetime=hms->lifetime;s->initialized=1;s->last_time=now(context);return 0;
}
int hpf_bind(void *state,uint64_t deadline){
 struct guard *s=state;if(enter(s,deadline))return -1;
 if(s->bound || s->d.stopped || s->hms->phase!=HMS_IDLE || s->hms->dispatch->rx->transfer ||
    eq(s,0,0x31534650,deadline) || eq(s,4,0x10000,deadline) || eq(s,8,0,deadline) || eq(s,12,0,deadline) ||
    eq(s,16,0,deadline) || eq(s,20,0,deadline) || eq(s,24,0,deadline) || eq(s,28,14,deadline) ||
    wr(s,40,(uint32_t)s->lifetime,deadline) || wr(s,44,(uint32_t)(s->lifetime>>32),deadline) || wr(s,32,1,deadline) ||
    eq(s,8,1,deadline) || nonce(s,deadline))return leave(s,fail(s,4));
 s->bound=1;return leave(s,0);
}
static int poll(struct guard *s,uint64_t deadline){
 uint32_t status,bank[14],value;unsigned int i;
 if(!s->bound)return fail(s,1);
 if(rd(s,8,deadline,&status))return -1;
 s->d.last_status=status;
 if(!(status&1) || (status&~15U) || (status&12U && !(status&2)))return fail(s,4);
 if(status&2)stop(s); /* No callback or bank read before stopping the actor. */
 if(nonce(s,deadline) || rd(s,12,deadline,&s->d.local_faults))return -1;
 if(s->d.local_faults)stop(s);
 if(!(status&4))return s->d.stopped?1:0;
 if(!s->d.stopped)return fail(s,4);
 if(s->d.bank_valid)return 2;
 for(i=0;i<14;++i)if(rd(s,256+4*i,deadline,bank+i))return -1;
 if(rd(s,8,deadline,&status) || (status&7)!=7 || status&~15U || nonce(s,deadline))return fail(s,4);
 for(i=0;i<14;++i)if(rd(s,256+4*i,deadline,&value) || value!=bank[i])return fail(s,4);
 if(!bank[13] || bank[12]>7)return fail(s,4);
 for(i=0;i<3;++i)if(u64(bank+2*i)>u64(bank+6+2*i))return fail(s,4);
 memcpy(s->d.bank,bank,sizeof(bank));s->d.bank_valid=1;s->d.last_status=status;return 2;
}
int hpf_poll(void *state,uint64_t deadline){struct guard *s=state;int code;if(enter(s,deadline))return -1;code=poll(s,deadline);return leave(s,code);}
static int operate(struct guard *s,uint64_t deadline,int arm){
 int code;uint64_t after=deadline;
 if(!s || !s->initialized)return -1;
 if(s->d.stopped || s->d.monitor_fault)return -1;
 if(enter(s,deadline))return -1;
 code=poll(s,deadline);if(code)return leave(s,-1);
 code=arm?hms_arm(s->hms):hms_step(s->hms);
 if(code<0){stop(s);return leave(s,-1);}
 if(s->hms->phase==HMS_TX && s->hms->deadline<after)after=s->hms->deadline;
 if(poll(s,after))return leave(s,-1);
 return leave(s,code);
}
int hpf_arm(void *state,uint64_t deadline){return operate(state,deadline,1);}
int hpf_step(void *state,uint64_t deadline){return operate(state,deadline,0);}
int hpf_stop(void *state){struct guard *s=state;if(!s || !s->initialized)return -1;stop(s);return -1;}
int hpf_diagnostics(void *state,struct hpf_diagnostic *out){struct guard *s=state;if(!s || !s->initialized || !out || overlaps((uintptr_t)out,sizeof(*out),(uintptr_t)s,sizeof(*s)))return -1;*out=s->d;return 0;}
