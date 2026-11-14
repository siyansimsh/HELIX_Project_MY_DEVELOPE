#include "legacy_wire_source.h"
#include <string.h>
struct source {
 uint32_t initialized,bound,pending,delivered,busy,fault,calls,max_calls,max_cycles,value,bank[32];
 uint64_t lifetime,ticket,tx,retired,last_ticket,last_tx,view,last_time;
 hle_now_fn now;hle_read_fn read;hle_write_fn write;void *context;
};
size_t hle_size(void){return sizeof(struct source);}
static int fail(struct source *s){if(s && s->initialized)s->fault=1;return -1;}
static int time_ok(struct source *s,uint64_t deadline){uint64_t now=s->now(s->context);if(now<s->last_time || now>=deadline)return fail(s);s->last_time=now;return 0;}
static int enter(struct source *s,uint64_t deadline){if(!s || !s->initialized)return -1;if(s->busy || s->fault)return fail(s);s->busy=1;s->calls=0;return time_ok(s,deadline);}
static int leave(struct source *s,int code){if(code<0)(void)fail(s);s->busy=0;return code;}
static int step(struct source *s,uint64_t deadline){if(s->fault || s->calls>=s->max_calls || time_ok(s,deadline))return fail(s);++s->calls;return 0;}
static int rd(struct source *s,uint32_t offset,uint64_t deadline,uint32_t *value){uint32_t data=0;if(step(s,deadline) || s->read(s->context,offset,deadline,&data) || s->fault || time_ok(s,deadline))return fail(s);*value=data;return 0;}
static int wr(struct source *s,uint32_t offset,uint32_t value,uint64_t deadline){if(step(s,deadline) || s->write(s->context,offset,value,deadline) || s->fault || time_ok(s,deadline))return fail(s);return 0;}
static int eq(struct source *s,uint32_t offset,uint32_t value,uint64_t deadline){uint32_t got;return rd(s,offset,deadline,&got) || got!=value?fail(s):0;}
static uint64_t u64(const uint32_t *p){return p[0]|((uint64_t)p[1]<<32);}
static int eq64(struct source *s,uint32_t offset,uint64_t value,uint64_t deadline){uint32_t words[2];return rd(s,offset,deadline,words) || rd(s,offset+4,deadline,words+1) || u64(words)!=value?fail(s):0;}
static int clean(struct source *s,uint64_t deadline){return eq(s,12,0,deadline) || eq(s,16,0,deadline) || eq64(s,40,s->lifetime,deadline)?fail(s):0;}
int hle_init(void *state,size_t size,uint64_t lifetime,uint32_t limit,hle_now_fn now,hle_read_fn read,hle_write_fn write,void *context){
 struct source *s=state;
 if(!s || size<sizeof(*s) || s->initialized || !lifetime || limit<64 || limit>4096 || !now || !read || !write)return -1;
 memset(s,0,sizeof(*s));s->initialized=1;s->lifetime=lifetime;s->max_calls=limit;s->now=now;s->read=read;s->write=write;s->context=context;s->last_time=now(context);return 0;
}
int hle_bind(void *state,uint64_t deadline){
 struct source *s=state;uint32_t limit;if(enter(s,deadline))return -1;
 if(s->bound || eq(s,0,0x3145574c,deadline) || eq(s,4,0x10000,deadline) || eq(s,8,0,deadline) || eq(s,12,0,deadline) || eq(s,16,0,deadline) ||
    eq(s,20,0,deadline) || eq64(s,24,0,deadline) || eq64(s,40,0,deadline) || eq64(s,56,0,deadline) || eq64(s,124,0,deadline) ||
    rd(s,36,deadline,&limit) || limit<32 || wr(s,64,(uint32_t)s->lifetime,deadline) || wr(s,68,(uint32_t)(s->lifetime>>32),deadline) ||
    wr(s,32,1,deadline) || eq(s,8,33,deadline) || clean(s,deadline))return leave(s,-1);
 s->max_cycles=limit;s->bound=1;return leave(s,0);
}
int hle_begin(void *state,uint64_t ticket,uint64_t tx,const unsigned char *packet,size_t length,uint64_t deadline){
 struct source *s=state;uint32_t value;if(enter(s,deadline))return -1;
 if(!s->bound || s->pending || !packet || length!=4 || ticket<=s->last_ticket || tx<=s->last_tx || ticket==UINT64_MAX || tx==UINT64_MAX || s->retired==UINT64_MAX)return leave(s,-1);
 value=(uint32_t)packet[0]|((uint32_t)packet[1]<<8)|((uint32_t)packet[2]<<16)|((uint32_t)packet[3]<<24);
 if(eq(s,8,33,deadline) || clean(s,deadline) || eq(s,20,0,deadline) || eq64(s,24,s->retired,deadline) ||
    wr(s,72,(uint32_t)ticket,deadline) || wr(s,76,(uint32_t)(ticket>>32),deadline) || wr(s,80,(uint32_t)tx,deadline) || wr(s,84,(uint32_t)(tx>>32),deadline) || wr(s,88,value,deadline) ||
    wr(s,32,2,deadline) || eq(s,8,3,deadline) || clean(s,deadline) || eq64(s,96,ticket,deadline) || eq64(s,104,tx,deadline) || eq(s,112,value,deadline))return leave(s,-1);
 s->ticket=ticket;s->tx=tx;s->value=value;s->pending=1;s->delivered=0;return leave(s,0);
}
int hle_poll(void *state,uint64_t deadline,uint64_t *life,uint64_t *ticket,uint64_t *tx){
 struct source *s=state;uint32_t status;uint64_t generation;unsigned int i;int done;
 if(enter(s,deadline))return -1;
 if(!s->bound || !s->pending || !life || !ticket || !tx)return leave(s,-1);
 if(s->delivered)return leave(s,0);
 if(clean(s,deadline) || rd(s,8,deadline,&status) || (status!=3 && status!=5) || wr(s,32,3,deadline))return leave(s,-1);
 for(i=0;i<32;++i)if(rd(s,256+4*i,deadline,s->bank+i))return leave(s,-1);
 generation=u64(s->bank+24);done=(s->bank[2]&4)!=0;
 if(s->bank[0]!=0x3145574c || s->bank[1]!=0x10000 || s->bank[2]!=(uint32_t)(done?21:19) || s->bank[3] ||
    u64(s->bank+4)!=s->lifetime || u64(s->bank+6)!=s->ticket || u64(s->bank+8)!=s->tx || s->bank[10]!=s->value || s->bank[11]>1 ||
    u64(s->bank+22)!=s->retired || !generation || generation<=s->view || s->bank[26]>s->max_cycles || s->bank[27] ||
    u64(s->bank+28)!=s->last_ticket || u64(s->bank+30)!=s->last_tx)return leave(s,-1);
 for(i=0;i<4;++i){uint64_t count=u64(s->bank+12+2*i);if(count<s->retired || count>s->retired+1 || (i && count>u64(s->bank+10+2*i)) || (done && count!=s->retired+1))return leave(s,-1);}
 if(done && (s->bank[11]!=1 || u64(s->bank+20)!=s->ticket))return leave(s,-1);
 if(wr(s,32,4,deadline) || clean(s,deadline))return leave(s,-1);
 s->view=generation;if(!done)return leave(s,0);
 s->delivered=1;*life=s->lifetime;*ticket=s->ticket;*tx=s->tx;return leave(s,1);
}
int hle_ack(void *state,uint64_t ticket,uint64_t tx,uint64_t deadline){
 struct source *s=state;if(enter(s,deadline))return -1;
 if(!s->pending || !s->delivered || ticket!=s->ticket || tx!=s->tx || eq(s,8,5,deadline) || clean(s,deadline) ||
    wr(s,32,5,deadline) || eq(s,8,33,deadline) || clean(s,deadline) || eq64(s,24,s->retired+1,deadline) || eq64(s,56,ticket,deadline) || eq64(s,124,tx,deadline))return leave(s,-1);
 ++s->retired;s->last_ticket=ticket;s->last_tx=tx;s->ticket=0;s->tx=0;s->value=0;s->pending=0;s->delivered=0;return leave(s,0);
}
int hle_poison(void *state){return fail(state);}
int hle_diagnostics(void *state,uint32_t *fault,uint32_t *pending,uint32_t *delivered,uint64_t *retired,uint32_t bank[32]){
 struct source *s=state;if(!s || !s->initialized || !fault || !pending || !delivered || !retired || !bank)return -1;
 *fault=s->fault;*pending=s->pending;*delivered=s->delivered;*retired=s->retired;memcpy(bank,s->bank,sizeof(s->bank));return 0;
}
