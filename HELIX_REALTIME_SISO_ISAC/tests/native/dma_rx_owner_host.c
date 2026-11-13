/* Explicit Host fake hooks. No XAxiDma headers, MMIO, cache instructions,
 * hardware IRQs, or physical DMA are executed by this fixture. */
#include "dma_rx_owner.h"
#include <string.h>
struct fixture {
 struct hdrx_owner owner;
 _Alignas(64) unsigned char buffer[576];
 uint32_t flags,length,raw,fail_stage,cancel_stage,trace[256],used;
 size_t prepared,completed;
};
static int step(struct fixture *f,uint32_t stage){
 if(f->used<256)f->trace[f->used++]=stage;
 if(f->cancel_stage==stage)(void)hdrx_abort(&f->owner);
 return f->fail_stage==stage ? -1 : 0;
}
static int prepare(void *ctx,unsigned char *buffer,size_t n){
 struct fixture *f=ctx;(void)buffer;f->prepared=n;return step(f,1);
}
static int start(void *ctx,uint64_t address,size_t n){(void)address;(void)n;return step(ctx,2);}
static int snapshot(void *ctx,struct hdrx_completion *c){
 struct fixture *f=ctx;*c=(struct hdrx_completion){f->flags,f->raw,f->length};return step(f,3);
}
static int complete(void *ctx,unsigned char *buffer,size_t n){
 struct fixture *f=ctx;(void)buffer;f->completed=n;return step(f,4);
}
size_t hdma_fixture_size(void){return sizeof(struct fixture);}
int hdma_fixture_init(void *state,size_t bias,size_t capacity,size_t max_packet,uint64_t address){
 struct fixture *f=state;
 struct hdrx_ops ops={f,0x100000,0x1fffff,512,prepare,start,snapshot,complete};
 if(bias>63 || capacity>512)return -1;
 return hdrx_init(&f->owner,f->buffer+bias,address,capacity,max_packet,777,&ops);
}
void *hdma_owner(void *state){struct fixture *f=state;return &f->owner;}
void *hdma_buffer(void *state){struct fixture *f=state;return f->buffer;}
void hdma_completion(void *state,uint32_t flags,uint32_t length,uint32_t raw){
 struct fixture *f=state;f->flags=flags;f->length=length;f->raw=raw;
}
void hdma_fail(void *state,uint32_t stage,uint32_t cancel){struct fixture *f=state;f->fail_stage=stage;f->cancel_stage=cancel;}
uint32_t hdma_info(void *state,uint32_t field){
 struct fixture *f=state;
 switch(field){
 case 0:return f->owner.state;case 1:return f->owner.fault;case 2:return (uint32_t)f->owner.actual_length;
 case 3:return (uint32_t)f->owner.transfer;case 4:return f->owner.raw_status;
 case 5:return (uint32_t)f->prepared;case 6:return (uint32_t)f->completed;default:return 0;
 }
}
uint32_t hdma_trace(void *state,uint32_t i){struct fixture *f=state;return i<f->used?f->trace[i]:0;}
