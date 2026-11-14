#include "dma_wire_control.h"
#include "wire_event_source.h"
#include "control_transaction.h"
static int overlap(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b?b-a<n:a-b<m;}
static int attest(void *p,uint64_t life,uint64_t seq,uint64_t deadline){return hwe_ready(p,life,seq,deadline);}
static int prepare(void *p,const unsigned char *packet,size_t length,uint64_t life,uint64_t seq,uint64_t deadline){
 uint64_t observed=0;unsigned int i;(void)life;
 if(length!=96 || !packet)return -1;
 for(i=0;i<8;++i)observed|=(uint64_t)packet[8+i]<<(8*i);
 return observed!=seq?-1:hwe_begin(p,packet,length,deadline);
}
static int poll(void *p,uint64_t deadline,uint64_t *life,uint64_t *seq){return hwe_poll(p,deadline,life,seq);}
static int ack(void *p,uint64_t seq,uint64_t deadline){return hwe_ack(p,seq,deadline);}
static void abort_source(void *p){(void)hwe_poison(p);}
int hds_attach_hwe(struct hds_supervisor *s,void *source,uint64_t deadline){
 struct hds_wire_ops ops={source,attest,prepare,poll,ack,abort_source};size_t n=hwe_size();
 if(!s || !source || s->phase!=HDS_IDLE || !s->rx || !s->tx ||
    overlap((uintptr_t)source,n,(uintptr_t)s,sizeof(*s)) ||
    overlap((uintptr_t)source,n,(uintptr_t)s->rx,sizeof(*s->rx)) ||
    overlap((uintptr_t)source,n,(uintptr_t)s->tx,sizeof(*s->tx)) ||
    overlap((uintptr_t)source,n,(uintptr_t)s->transaction,hct_size()) ||
    overlap((uintptr_t)source,n,(uintptr_t)s->rx->buffer,s->rx->capacity) ||
    overlap((uintptr_t)source,n,(uintptr_t)s->tx->buffer,s->tx->capacity))return -1;
 return hds_attach_wire(s,&ops,deadline);
}
