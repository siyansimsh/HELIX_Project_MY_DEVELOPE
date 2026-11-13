#include "axi_mailbox_backend.h"
#include "axi_completion.h"
#include <string.h>
#include <limits.h>
struct backend {
 uint64_t nonce,tag,view_sequence,last_time;
 uint32_t cycles,max_calls,calls,bound,busy,faulted,attempted,completed,words_read,bank[24];
 axm_now_fn now;axm_read_fn read;axm_write_fn write;void *context;
};
size_t axm_backend_size(void){return sizeof(struct backend);}
int axm_init(void *state,size_t size,uint64_t nonce,uint32_t cycles,uint32_t max_calls,
             axm_now_fn now,axm_read_fn read,axm_write_fn write,void *context){
 struct backend *s=state;
 if(!s || size<sizeof(*s) || !nonce || cycles<2 || cycles>4096 || max_calls<96 || max_calls>4096 || !now || !read || !write)return -1;
 memset(s,0,sizeof(*s));s->nonce=nonce;s->cycles=cycles;s->max_calls=max_calls;s->now=now;s->read=read;s->write=write;s->context=context;
 s->last_time=now(context);return 0;
}
uint64_t axm_clock(void *state){struct backend *s=state;return s && s->now?s->now(s->context):0;}
static int time_ok(struct backend *s,uint64_t deadline){
 uint64_t now=s->now(s->context);
 if(now<s->last_time || now>=deadline){s->faulted=1;return -1;}
 s->last_time=now;return 0;
}
static int step(struct backend *s,uint64_t deadline){
 if(s->faulted || s->calls>=s->max_calls || time_ok(s,deadline)){s->faulted=1;return -1;}
 ++s->calls;return 0;
}
static int rd(struct backend *s,uint32_t offset,uint64_t deadline,uint32_t *value){
 uint32_t data=0,response=UINT32_MAX;int code;
 if(step(s,deadline))return -1;
 code=s->read(s->context,offset,deadline,&data,&response);
 if(code || response || s->faulted || time_ok(s,deadline)){s->faulted=1;return -1;}
 *value=data;return 0;
}
static int wr(struct backend *s,uint32_t offset,uint32_t value,uint64_t deadline){
 uint32_t response=UINT32_MAX;int code;
 if(step(s,deadline))return -1;
 code=s->write(s->context,offset,value,deadline,&response);
 if(code || response || s->faulted || time_ok(s,deadline)){s->faulted=1;return -1;}
 return 0;
}
static int r64(struct backend *s,uint32_t offset,uint64_t deadline,uint64_t *value){
 uint32_t lo,hi;
 if(rd(s,offset,deadline,&lo) || rd(s,offset+4,deadline,&hi))return -1;
 *value=lo|((uint64_t)hi<<32);return 0;
}
static int eq(struct backend *s,uint32_t offset,uint32_t expected,uint64_t deadline){
 uint32_t value;if(rd(s,offset,deadline,&value) || value!=expected)return -1;return 0;
}
static int eql(struct backend *s,uint32_t offset,uint64_t expected,uint64_t deadline){
 uint64_t value;if(r64(s,offset,deadline,&value) || value!=expected)return -1;return 0;
}
static int begin(struct backend *s,uint64_t deadline){
 if(!s || !s->now || !s->read || !s->write)return -1;
 if(s->busy || s->faulted){s->faulted=1;return -1;}
 s->busy=1;s->calls=0;return time_ok(s,deadline);
}
static int end(struct backend *s,int code){if(code)s->faulted=1;s->busy=0;return code;}
int axm_bind(void *state,uint64_t deadline){
 struct backend *s=state;uint32_t status;
 if(begin(s,deadline))return -1;
 if(s->bound || eq(s,0,0x314d5841u,deadline) || eq(s,4,0x10000u,deadline) || eq(s,8,0,deadline) ||
    eq(s,12,0,deadline) || eq(s,16,0,deadline) || eq(s,20,0,deadline) || eql(s,24,0,deadline) ||
    eq(s,36,4096,deadline) || eql(s,40,0,deadline) || eql(s,48,0,deadline) || eql(s,104,0,deadline) ||
    wr(s,64,(uint32_t)s->nonce,deadline) || wr(s,68,(uint32_t)(s->nonce>>32),deadline) || wr(s,32,1,deadline))return end(s,-1);
 do{if(rd(s,8,deadline,&status))return end(s,-1);}while(!(status&1u));
 if(status!=3 || eql(s,40,s->nonce,deadline) || eq(s,12,0,deadline) || eq(s,16,0,deadline) || eq(s,20,0,deadline) || eql(s,24,0,deadline))return end(s,-1);
 s->bound=1;return end(s,0);
}
int axm_exchange(void *state,uint32_t op,uint32_t window,uint32_t offset,uint32_t value,uint32_t strobe,
                  uint64_t deadline,uint32_t *data,uint32_t *response){
 struct backend *s=state;uint32_t fields[10],status,live_faults,view_faults,actual_data,actual_response;uint64_t sequence;unsigned int i;
 if(!s || !data || !response)return -1;
 if(begin(s,deadline))return -1;
 s->attempted=0;s->completed=0;s->words_read=0;memset(s->bank,0,sizeof(s->bank));
 if(!s->bound || s->tag==UINT64_MAX || s->view_sequence==UINT64_MAX || (op!=1 && op!=2) || window<1 || window>3 ||
    offset>=4096 || (offset&3u) || (op==1 && (value || strobe)) || (op==2 && strobe!=15))return end(s,-1);
 if(eq(s,8,3,deadline) || eq(s,12,0,deadline) || eq(s,16,0,deadline) || eq(s,20,0,deadline) ||
    eql(s,24,s->tag,deadline) || eql(s,40,s->nonce,deadline) || eql(s,48,s->view_sequence,deadline) || eql(s,104,s->tag,deadline))return end(s,-1);
 ++s->tag;
 fields[0]=(uint32_t)s->nonce;fields[1]=(uint32_t)(s->nonce>>32);fields[2]=(uint32_t)s->tag;fields[3]=(uint32_t)(s->tag>>32);
 fields[4]=op;fields[5]=window;fields[6]=offset;fields[7]=value;fields[8]=strobe;fields[9]=s->cycles;
 for(i=0;i<10;++i)if(wr(s,64+4*i,fields[i],deadline))return end(s,-1);
 // Attempted before entering the hook: a lost submit response cannot be retried.
 s->attempted=1;if(wr(s,32,2,deadline))return end(s,-1);
 do{if(rd(s,8,deadline,&status))return end(s,-1);}while(!(status&4u));
 if(eq(s,12,0,deadline) || wr(s,32,3,deadline) || rd(s,8,deadline,&status) || (status&148u)!=148u ||
    r64(s,48,deadline,&sequence) || sequence!=s->view_sequence+1 || eq(s,60,0,deadline) || rd(s,56,deadline,&view_faults))return end(s,-1);
 for(i=0;i<24;++i){if(rd(s,256+4*i,deadline,&s->bank[i]))return end(s,-1);s->words_read=i+1;}
 if(eql(s,48,sequence,deadline) || rd(s,8,deadline,&status) || (status&148u)!=148u || eq(s,12,0,deadline) ||
    rd(s,16,deadline,&live_faults) || live_faults!=view_faults ||
    axp_decode(s->bank,s->nonce,s->tag,op,window,offset,value,strobe,s->cycles,live_faults,&actual_data,&actual_response))return end(s,-1);
 s->completed=1;
 if(wr(s,72,(uint32_t)s->tag,deadline) || wr(s,76,(uint32_t)(s->tag>>32),deadline) || wr(s,32,4,deadline))return end(s,-1);
 do{if(rd(s,8,deadline,&status))return end(s,-1);}while(status&148u);
 if(eq(s,12,0,deadline) || eq(s,16,live_faults,deadline) || eq(s,20,0,deadline) || eql(s,24,s->tag,deadline) ||
    eql(s,40,s->nonce,deadline) || eql(s,48,sequence,deadline) || eql(s,104,s->tag,deadline) || time_ok(s,deadline))return end(s,-1);
 s->view_sequence=sequence;*data=actual_data;*response=actual_response;
 if(actual_response)s->faulted=1;
 return end(s,0);
}
int axm_diagnostics(void *state,uint64_t *tag,uint64_t *sequence,uint32_t *faulted,uint32_t *attempted,
                     uint32_t *completed,uint32_t *words_read,uint32_t bank[24],uint32_t *calls){
 struct backend *s=state;
 if(!s || !tag || !sequence || !faulted || !attempted || !completed || !words_read || !bank || !calls)return -1;
 *tag=s->tag;*sequence=s->view_sequence;*faulted=s->faulted;*attempted=s->attempted;*completed=s->completed;
 *words_read=s->words_read;memcpy(bank,s->bank,sizeof(s->bank));*calls=s->calls;return 0;
}
