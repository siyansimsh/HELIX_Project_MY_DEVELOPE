#include "wire_event_source.h"
#include <string.h>
struct source {
 uint32_t initialized,bound,pending,delivered,busy,fault,calls,max_calls,max_cycles,bank[32];
 uint64_t lifetime,expected,next_sequence,retired,view_sequence,last_time;
 unsigned char packet[96];
 hwe_now_fn now;hwe_read_fn read;hwe_write_fn write;void *context;
};
size_t hwe_size(void){return sizeof(struct source);}
static int fail(struct source *s){if(s && s->initialized)s->fault=1;return -1;}
int hwe_init(void *state,size_t size,uint64_t lifetime,uint32_t max_calls,hwe_now_fn now,hwe_read_fn read,hwe_write_fn write,void *context){
 struct source *s=state;
 if(!s || size<sizeof(*s) || s->initialized || !lifetime || max_calls<64 || max_calls>4096 || !now || !read || !write)return -1;
 memset(s,0,sizeof(*s));s->initialized=1;s->lifetime=lifetime;s->next_sequence=1;s->max_calls=max_calls;
 s->now=now;s->read=read;s->write=write;s->context=context;s->last_time=now(context);return 0;
}
static int time_ok(struct source *s,uint64_t deadline){
 uint64_t now=s->now(s->context);
 if(now<s->last_time || now>=deadline)return fail(s);
 s->last_time=now;return 0;
}
static int enter(struct source *s,uint64_t deadline){
 if(!s || !s->initialized)return -1;
 if(s->busy || s->fault)return fail(s);
 s->busy=1;s->calls=0;return time_ok(s,deadline);
}
static int leave(struct source *s,int result){if(result<0)(void)fail(s);s->busy=0;return result;}
static int step(struct source *s,uint64_t deadline){
 if(s->fault || s->calls>=s->max_calls || time_ok(s,deadline))return fail(s);
 ++s->calls;return 0;
}
static int rd(struct source *s,uint32_t offset,uint64_t deadline,uint32_t *value){
 uint32_t data=0;
 if(step(s,deadline) || s->read(s->context,offset,deadline,&data) || s->fault || time_ok(s,deadline))return fail(s);
 *value=data;return 0;
}
static int wr(struct source *s,uint32_t offset,uint32_t value,uint64_t deadline){
 if(step(s,deadline) || s->write(s->context,offset,value,deadline) || s->fault || time_ok(s,deadline))return fail(s);
 return 0;
}
static int eq(struct source *s,uint32_t offset,uint32_t expected,uint64_t deadline){uint32_t value;return rd(s,offset,deadline,&value) || value!=expected ? fail(s):0;}
static uint64_t u64(const uint32_t *words){return words[0]|((uint64_t)words[1]<<32);}
static int eq64(struct source *s,uint32_t offset,uint64_t expected,uint64_t deadline){
 uint32_t values[2];return rd(s,offset,deadline,values) || rd(s,offset+4,deadline,values+1) || u64(values)!=expected?fail(s):0;
}
static int clean(struct source *s,uint64_t deadline){return eq(s,12,0,deadline) || eq(s,16,0,deadline) || eq64(s,40,s->lifetime,deadline)?fail(s):0;}
static int stage_sequence(struct source *s,uint64_t seq,uint64_t deadline){
 return wr(s,72,(uint32_t)seq,deadline) || wr(s,76,(uint32_t)(seq>>32),deadline)?fail(s):0;
}
int hwe_bind(void *state,uint64_t deadline){
 struct source *s=state;uint32_t limit;
 if(enter(s,deadline))return -1;
 if(s->bound || eq(s,0,0x31455748U,deadline) || eq(s,4,0x20000U,deadline) || eq(s,8,0,deadline) ||
    eq(s,12,0,deadline) || eq(s,16,0,deadline) || eq(s,20,0,deadline) || eq64(s,24,0,deadline) ||
    eq64(s,40,0,deadline) || eq64(s,48,0,deadline) || eq64(s,56,1,deadline) ||
    rd(s,36,deadline,&limit) || limit<32 || wr(s,64,(uint32_t)s->lifetime,deadline) ||
    wr(s,68,(uint32_t)(s->lifetime>>32),deadline) || wr(s,32,1,deadline) || eq(s,8,33,deadline) || clean(s,deadline))return leave(s,-1);
 s->bound=1;s->max_cycles=limit;return leave(s,0);
}
static uint32_t packet_word(const unsigned char *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
int hwe_ready(void *state,uint64_t lifetime,uint64_t next_sequence,uint64_t deadline){
 struct source *s=state;
 if(enter(s,deadline))return -1;
 if(!s->bound || s->pending || s->lifetime!=lifetime || s->next_sequence!=next_sequence ||
    eq(s,8,33,deadline) || clean(s,deadline) || eq64(s,24,s->retired,deadline) ||
    eq64(s,56,next_sequence,deadline))return leave(s,-1);
 return leave(s,0);
}
int hwe_begin(void *state,const unsigned char *packet,size_t length,uint64_t deadline){
 struct source *s=state;uint64_t sequence;unsigned int i;
 if(enter(s,deadline))return -1;
 if(!packet || length!=96 || memcmp(packet,"HRT1\x01\x00\x01\x00",8))return leave(s,-1);
 sequence=packet_word(packet+8)|((uint64_t)packet_word(packet+12)<<32);
 if(!s->bound || s->pending || sequence!=s->next_sequence || sequence==UINT64_MAX ||
    eq(s,8,33,deadline) || clean(s,deadline) || eq(s,20,0,deadline) || eq(s,100,0,deadline) || eq64(s,24,s->retired,deadline))return leave(s,-1);
 memcpy(s->packet,packet,96);
 for(i=0;i<24;++i)if(wr(s,128+4*i,packet_word(s->packet+4*i),deadline))return leave(s,-1);
 if(wr(s,32,2,deadline) || eq(s,8,3,deadline) || eq64(s,80,sequence,deadline) || clean(s,deadline))return leave(s,-1);
 for(i=0;i<24;++i)if(eq(s,512+4*i,packet_word(s->packet+4*i),deadline))return leave(s,-1);
 s->expected=sequence;s->pending=1;s->delivered=0;return leave(s,0);
}
int hwe_poll(void *state,uint64_t deadline,uint64_t *lifetime,uint64_t *sequence){
 struct source *s=state;uint32_t live,words,status;uint64_t generation,count[5];unsigned int i;int done;
 if(enter(s,deadline))return -1;
 if(!lifetime || !sequence || !s->bound || !s->pending || clean(s,deadline) || rd(s,8,deadline,&live) ||
    (live!=3 && live!=5))return leave(s,-1);
 if(s->delivered)return leave(s,live==5?0:-1);
 if(s->view_sequence==UINT64_MAX || wr(s,32,3,deadline))return leave(s,-1);
 for(i=0;i<32;++i)if(rd(s,256+4*i,deadline,s->bank+i))return leave(s,-1);
 generation=u64(s->bank+12);status=s->bank[2];words=s->bank[5];done=status==21;
 if(s->bank[0]!=0x31455748U || s->bank[1]!=0x20000U || (status!=19 && status!=21) || s->bank[3] || s->bank[4] ||
    words>12 || u64(s->bank+6)!=s->lifetime || u64(s->bank+8)!=s->expected ||
    u64(s->bank+10)!=(words>=2?s->expected:0) || generation!=s->view_sequence+1 ||
    u64(s->bank+14)!=s->retired || s->bank[26]!=96 || s->bank[27]>1 || s->bank[28]>s->max_cycles ||
    s->bank[29]!=(uint32_t)(words==12) || s->bank[30] || s->bank[31] ||
    eq64(s,48,generation,deadline) || clean(s,deadline))return leave(s,-1);
 for(i=0;i<5;++i){
  count[i]=u64(s->bank+16+2*i);
  if(count[i]<s->retired || count[i]>s->retired+1 || (i && count[i]>count[i-1]))return leave(s,-1);
  if(done && count[i]!=s->retired+1)return leave(s,-1);
 }
 if(done && (words!=12 || !s->bank[27] || !s->bank[29]))return leave(s,-1);
 if(wr(s,32,4,deadline) || clean(s,deadline))return leave(s,-1);
 s->view_sequence=generation;
 if(!done)return leave(s,0);
 s->delivered=1;*lifetime=s->lifetime;*sequence=s->expected;return leave(s,1);
}
int hwe_ack(void *state,uint64_t sequence,uint64_t deadline){
 struct source *s=state;
 if(enter(s,deadline))return -1;
 if(!s->pending || !s->delivered || sequence!=s->expected || eq(s,8,5,deadline) || clean(s,deadline) ||
    stage_sequence(s,sequence,deadline) || wr(s,32,5,deadline) || eq(s,8,33,deadline) || clean(s,deadline) ||
    eq64(s,24,s->retired+1,deadline) || eq64(s,56,sequence+1,deadline) || eq64(s,80,0,deadline))return leave(s,-1);
 ++s->retired;++s->next_sequence;s->expected=0;s->pending=0;s->delivered=0;return leave(s,0);
}
int hwe_poison(void *state){return fail(state);}
int hwe_diagnostics(void *state,uint32_t *fault,uint32_t *pending,uint32_t *delivered,uint64_t *retired,uint32_t bank[32]){
 struct source *s=state;
 if(!s || !s->initialized || !fault || !pending || !delivered || !retired || !bank)return -1;
 *fault=s->fault;*pending=s->pending;*delivered=s->delivered;*retired=s->retired;memcpy(bank,s->bank,sizeof(s->bank));return 0;
}
