#include "bulk_mode_backend.h"
#include <string.h>
struct backend {
 struct hbm_diagnostic d;hbm_now_fn now;hbm_read_fn read;hbm_write_fn write;
 void *context;uint32_t max_calls,busy,clock_seen;
};
static int overlap(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
size_t hbm_size(void){return sizeof(struct backend);}
static int fail(struct backend *s,uint32_t reason){
 if(s && s->d.phase!=HBM_ZERO){if(!s->d.fault)s->d.fault=reason;s->d.phase=HBM_FAULT;}
 return -1;
}
int hbm_init(void *p,size_t n,uint64_t life,uint32_t calls,hbm_now_fn now,hbm_read_fn read,hbm_write_fn write,void *context){
 struct backend *s=p;uintptr_t a=(uintptr_t)p;
 if(!s || a%_Alignof(struct backend) || n<sizeof(*s) || s->d.phase!=HBM_ZERO ||
    sizeof(*s)-1>UINTPTR_MAX-a || !life || calls<64 || calls>4096 || !now || !read || !write)return -1;
 memset(s,0,sizeof(*s));s->d.lifetime=life;s->d.phase=HBM_UNBOUND;s->max_calls=calls;
 s->now=now;s->read=read;s->write=write;s->context=context;return 0;
}
static int tick(struct backend *s,uint64_t deadline){
 uint64_t t=s->now(s->context);
 if(s->d.phase==HBM_FAULT)return -1;
 if(s->clock_seen && t<s->d.last_time)return fail(s,HBM_CLOCK);
 s->clock_seen=1;s->d.last_time=t;
 return t>=deadline?fail(s,HBM_TIMEOUT):0;
}
static int begin(struct backend *s,uint64_t deadline){
 if(!s || s->d.phase==HBM_ZERO || s->d.phase==HBM_FAULT)return -1;
 if(s->busy)return fail(s,HBM_REENTRY);
 s->busy=1;s->d.calls=0;return tick(s,deadline);
}
static int end(struct backend *s,int code){s->busy=0;return code;}
static int step(struct backend *s,uint64_t deadline){
 if(s->d.calls>=s->max_calls)return fail(s,HBM_IO);
 if(tick(s,deadline))return -1;
 ++s->d.calls;return 0;
}
static int rd(struct backend *s,uint32_t off,uint64_t deadline,uint32_t *out){
 uint32_t v=0;
 if(step(s,deadline) || s->read(s->context,off,deadline,&v) || s->d.phase==HBM_FAULT || tick(s,deadline))return fail(s,HBM_IO);
 *out=v;return 0;
}
static int wr(struct backend *s,uint32_t off,uint32_t value,uint64_t deadline){
 if(step(s,deadline) || s->write(s->context,off,value,deadline) || s->d.phase==HBM_FAULT || tick(s,deadline))return fail(s,HBM_IO);
 return 0;
}
static int eq(struct backend *s,uint32_t off,uint32_t value,uint64_t deadline){
 uint32_t v;return rd(s,off,deadline,&v) || v!=value?fail(s,HBM_IDENTITY):0;
}
static int eq64(struct backend *s,uint32_t off,uint64_t value,uint64_t deadline){
 return eq(s,off,(uint32_t)value,deadline) || eq(s,off+4,(uint32_t)(value>>32),deadline)?-1:0;
}
static int clean(struct backend *s,uint64_t deadline){
 return eq(s,12,0,deadline) || eq(s,0x3c,0,deadline) || eq(s,0x2c,0,deadline)?fail(s,HBM_STATUS):0;
}
static int identity(struct backend *s,uint64_t deadline){
 return eq64(s,0x10,s->d.lifetime,deadline) || eq64(s,0x18,s->d.upload,deadline) || eq(s,0x20,s->d.total,deadline)?-1:0;
}
static int status(struct backend *s,uint32_t required,uint32_t forbidden,uint64_t deadline){
 uint32_t v;
 if(rd(s,8,deadline,&v) || v&~63U || (v&required)!=required || v&forbidden)return fail(s,HBM_STATUS);
 return 0;
}
int hbm_bind(void *p,uint64_t deadline){
 struct backend *s=p;
 if(begin(s,deadline))return -1;
 if(s->d.phase!=HBM_UNBOUND || eq(s,0,0x314d4250U,deadline) || eq(s,4,0x10000U,deadline) ||
    eq(s,0x30,8192,deadline) || eq(s,0x34,32768,deadline) || status(s,4,59,deadline) ||
    eq64(s,0x10,0,deadline) || eq64(s,0x18,0,deadline) || eq(s,0x20,0,deadline) ||
    eq(s,0x24,0,deadline) || eq(s,0x28,0,deadline) || clean(s,deadline))return end(s,fail(s,HBM_STATUS));
 s->d.phase=HBM_IDLE;return end(s,0);
}
int hbm_enter(void *p,uint64_t life,uint64_t upload,size_t total,uint64_t deadline){
 struct backend *s=p;uint32_t was_bound;
 if(begin(s,deadline))return -1;
 if(s->d.phase!=HBM_IDLE || life!=s->d.lifetime || !upload || upload<=s->d.upload || !total || total>262144 || total%16)
  return end(s,fail(s,HBM_API));
 was_bound=s->d.upload?1U:0U;
 if(status(s,4U|was_bound,59U&~was_bound,deadline) || clean(s,deadline) ||
    eq64(s,0x10,was_bound?life:0,deadline) || eq64(s,0x18,s->d.upload,deadline) || eq(s,0x20,s->d.total,deadline) ||
    eq(s,0x24,0,deadline) || eq(s,0x28,0,deadline))return end(s,-1);
 if(wr(s,0x40,(uint32_t)life,deadline) || wr(s,0x44,(uint32_t)(life>>32),deadline) ||
    wr(s,0x48,(uint32_t)upload,deadline) || wr(s,0x4c,(uint32_t)(upload>>32),deadline) ||
    wr(s,0x50,(uint32_t)total,deadline) || eq(s,0x2c,31,deadline))return end(s,-1);
 s->d.enter_attempted=1;
 if(wr(s,0x38,1,deadline))return end(s,-1);
 s->d.upload=upload;s->d.total=(uint32_t)total;
 if(status(s,3,60,deadline) || identity(s,deadline) || eq(s,0x24,(uint32_t)total,deadline) ||
    eq(s,0x28,(uint32_t)total,deadline) || clean(s,deadline))return end(s,-1);
 s->d.phase=HBM_BULK;return end(s,0);
}
int hbm_poll(void *p,uint64_t deadline){
 struct backend *s=p;uint32_t a,b;
 if(begin(s,deadline))return -1;
 if(s->d.phase!=HBM_BULK || status(s,3,36,deadline) || identity(s,deadline) || clean(s,deadline) ||
    rd(s,0x24,deadline,&a) || rd(s,0x28,deadline,&b) || a>s->d.total || b>s->d.total)return end(s,fail(s,HBM_STATUS));
 return end(s,0);
}
int hbm_leave(void *p,uint64_t deadline){
 struct backend *s=p;
 if(begin(s,deadline))return -1;
 if(s->d.phase!=HBM_BULK || status(s,11,36,deadline) || identity(s,deadline) || clean(s,deadline) ||
    eq(s,0x24,0,deadline) || eq(s,0x28,0,deadline))return end(s,fail(s,HBM_STATUS));
 s->d.leave_attempted=1;
 if(wr(s,0x38,2,deadline) || status(s,1,34,deadline) || identity(s,deadline) || clean(s,deadline) ||
    eq(s,0x24,0,deadline) || eq(s,0x28,0,deadline))return end(s,-1);
 s->d.phase=HBM_IDLE;return end(s,0);
}
int hbm_abort(void *p){return fail(p,HBM_CANCEL);}
int hbm_diagnostics(void *p,struct hbm_diagnostic *out){
 struct backend *s=p;
 if(!s || s->d.phase==HBM_ZERO || !out || overlap((uintptr_t)p,sizeof(*s),(uintptr_t)out,sizeof(*out)))return -1;
 *out=s->d;return 0;
}
