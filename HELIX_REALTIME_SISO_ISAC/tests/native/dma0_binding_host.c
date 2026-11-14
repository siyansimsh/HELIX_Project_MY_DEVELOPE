/* TEST ONLY: actual vendor instance layout, one register/cache/memory model.
 * No device addresses are dereferenced. Binding/owners/backends/SDK submit
 * bodies execute unchanged, except the unused A53 clock has a Host overlay. */
#include "dma0_binding.h"
#include "mixed_wire_source.h"
#include "ps_mixed_supervisor.h"
#include "legacy_ascii_candidate.h"
#include "xparameters.h"
#include <string.h>
struct event {uint64_t address,length;uint32_t kind,value;};
struct fixture {
 XAxiDma driver;
 _Alignas(max_align_t) unsigned char resource[8192];
 struct hdb_view view;struct hpr_dispatch dispatch;struct hms_supervisor hms;
 unsigned char reply[128];
 _Alignas(64) unsigned char rx[8192],tx[512],upload[262144];
 uint32_t reg[32],used,violations,starts[2];uint64_t now;
 struct event events[4096];
};
static struct fixture *active;
static void log_event(uint32_t kind,uint64_t a,uint64_t n,uint32_t value){
 if(!active)return;
 if(active->used<4096)active->events[active->used++]=(struct event){a,n,kind,value};
 else ++active->violations;
}
u32 hjd_mmio_read(UINTPTR address){
 struct fixture *f=active;uint64_t off=(uint64_t)address-XPAR_AXIDMA_0_BASEADDR;
 if(!f || off>=128 || off%4){if(f)++f->violations;return UINT32_MAX;}
 log_event(1,off,0,f->reg[off/4]);return f->reg[off/4];
}
void hjd_mmio_write(UINTPTR address,u32 value){
 struct fixture *f=active;uint64_t off=(uint64_t)address-XPAR_AXIDMA_0_BASEADDR;uint32_t side,base;
 if(!f || off>=128 || off%4){if(f)++f->violations;return;}
 log_event(2,off,0,value);side=off>=0x30?0U:1U;base=side?0U:0x30U;
 if(off==4 || off==0x34){
  if(value!=XAXIDMA_IRQ_IOC_MASK)++f->violations;
  f->reg[off/4]&=~(value&XAXIDMA_IRQ_ALL_MASK);return;
 }
 if(off==0 || off==0x30){
  if(value&(XAXIDMA_CR_RESET_MASK|XAXIDMA_IRQ_ALL_MASK|XAXIDMA_CR_CYCLIC_MASK|XAXIDMA_CR_KEYHOLE_MASK))++f->violations;
  f->reg[off/4]=value;
  if(!(value&1U)){f->reg[(off+4)/4]=(f->reg[(off+4)/4]&(XAXIDMA_ERR_ALL_MASK|XAXIDMA_IRQ_ALL_MASK))|1U;}return;
 }
 if(off==0x18 || off==0x48){f->reg[off/4]=value;return;}
 if(off==0x28 || off==0x58){
  uint32_t expected=side?0x104000U:0x100000U,max=side?512U:8192U;
  if(!(f->reg[base/4]&1U) || !value || value>max || f->reg[(base+0x18)/4]!=expected){++f->violations;return;}
  f->reg[off/4]=value;f->reg[(base+4)/4]=0;++f->starts[side];return;
 }
 ++f->violations;
}
void Xil_DCacheFlushRange(INTPTR address,INTPTR length){log_event(4,(uintptr_t)address,(uint64_t)length,0);}
void Xil_DCacheInvalidateRange(INTPTR address,INTPTR length){log_event(5,(uintptr_t)address,(uint64_t)length,0);}
size_t hjd_wire_size(void){return sizeof(struct hmw_source);}
size_t hjd_size(void){return sizeof(struct fixture);}
int hjd_init(void *p,size_t bytes,uint32_t defect){
 struct fixture *f=p;struct hdb_config c;size_t cap=(bytes+63U)&~(size_t)63;
 if(!f || (uintptr_t)f%64 || !bytes || bytes>262144)return -1;
 if(f->driver.Initialized || f->used)return -1;
 active=f;f->driver.RegBase=XPAR_AXIDMA_0_BASEADDR;
 f->driver.Initialized=1;f->driver.HasMm2S=1;f->driver.HasS2Mm=1;f->driver.AddrWidth=32;
 f->driver.TxNumChannels=1;f->driver.RxNumChannels=1;
 f->driver.TxBdRing.ChanBase=f->driver.RegBase;f->driver.RxBdRing[0].ChanBase=f->driver.RegBase+0x30;
 f->driver.TxBdRing.DataWidth=8;f->driver.RxBdRing[0].DataWidth=8;
 f->driver.TxBdRing.MaxTransferLen=0x3ffffffU;f->driver.RxBdRing[0].MaxTransferLen=0x3ffffffU;
 f->reg[0]=0x10001;f->reg[1]=2;f->reg[12]=0x20001;f->reg[13]=2;
 memset(f->rx,0xa5,sizeof(f->rx));memset(f->tx,0xa5,sizeof(f->tx));memset(f->upload,0xa5,sizeof(f->upload));
 c=(struct hdb_config){&f->driver,{f->rx,0x100000,8192},{f->tx,0x104000,512},{f->upload,0x108000,cap},777,bytes};
 switch(defect){
  case 1:c.tx.cpu=c.rx.cpu;break;case 2:c.tx.dma=c.rx.dma;break;
  case 3:c.upload.cpu=c.rx.cpu;break;case 4:c.upload.dma=c.rx.dma;break;
  case 5:++c.rx.cpu;break;case 6:++c.rx.dma;break;case 7:--c.rx.capacity;break;case 8:--c.tx.capacity;break;
  case 9:c.upload_bytes=17;break;case 10:c.upload.capacity=cap-64;break;case 11:c.lifetime=0;break;
  case 12:c.upload.dma=UINT64_C(0x100000000);break;case 13:f->driver.AddrWidth=64;break;
  case 14:f->driver.RxBdRing[0].ChanBase+=4;break;case 15:f->driver.Initialized=0;break;
  case 16:f->driver.HasSg=1;break;case 17:f->driver.TxBdRing.HasDRE=1;break;case 18:f->driver.RxBdRing[0].DataWidth=4;break;
  default:if(defect)return -1;
 }
 if(hdb_size()>sizeof(f->resource))return -1;
 return hdb_init(f->resource,sizeof(f->resource),&c);
}
int hjd_bind(void *p){struct fixture *f=p;if(active!=f)return -1;return hdb_bind(f->resource) || hdb_view(f->resource,&f->view)?-1:0;}
static uint64_t clock_now(void *p){return ((struct fixture *)p)->now;}
static int ascii(void *p,const unsigned char *input,size_t n,uint32_t *value,uint32_t *reply){
 struct hcp_parsed parsed;(void)p;if(hcp_parse(input,n,&parsed))return -1;
 if(parsed.command==HCP_READ_REG){*value=UINT32_C(0xcafe0000)^parsed.arguments[0].u;*reply=1;return 0;}
 if(parsed.command==HCP_WRITE_REG){*reply=0;return 0;}
 return -1;
}
int hjd_attach(void *p,void *transaction){
 struct fixture *f=p;
 if(hpr_init(&f->dispatch,f->view.rx,transaction,f->reply,sizeof(f->reply),ascii,f))return -1;
 return hms_init(&f->hms,&f->dispatch,f->view.tx,clock_now,f,25000);
}
int hjd_stop_io(void *p,struct hdq_io *out){struct fixture *f=p;*out=f->view.stop_io;return 0;}
void *hjd_object(void *p,uint32_t which){struct fixture *f=p;return which==0?(void *)f->view.rx:which==1?(void *)f->view.tx:which==2?(void *)&f->hms:(void *)f->resource;}
void *hjd_buffer(void *p,uint32_t which){struct fixture *f=p;return which==0?f->rx:which==1?f->tx:f->upload;}
int hjd_receive(void *p,const unsigned char *data,size_t bytes,uint32_t sr){
 struct fixture *f=p;
 if(active!=f || !data || !bytes || bytes>f->reg[0x58/4] || f->reg[0x48/4]!=0x100000 || f->view.rx->state!=HDRX_DMA || f->reg[0x34/4])return -1;
 memcpy(f->rx,data,bytes);f->reg[0x58/4]=(uint32_t)bytes;f->reg[0x34/4]=sr;log_event(3,0x100000,bytes,sr);return 0;
}
int hjd_tx_done(void *p,uint32_t sr){struct fixture *f=p;if(active!=f || !f->reg[0x28/4] || f->reg[4/4])return -1;f->reg[4/4]=sr;log_event(3,0x104000,f->reg[0x28/4],sr);return 0;}
void hjd_reg(void *p,uint32_t off,uint32_t value){struct fixture *f=p;if(off<128 && off%4==0)f->reg[off/4]=value;}
uint32_t hjd_get_reg(void *p,uint32_t off){struct fixture *f=p;return off<128 && off%4==0?f->reg[off/4]:UINT32_MAX;}
void hjd_now(void *p,uint64_t now){((struct fixture *)p)->now=now;}
uint64_t hjd_clock(void *p){return ((struct fixture *)p)->now;}
uint64_t hjd_info(void *p,uint32_t field){
 struct fixture *f=p;struct hms_supervisor *s=&f->hms;
 switch(field){case 0:return f->view.rx->state;case 1:return f->view.tx->state;case 2:return s->phase;
 case 4:return s->completed;case 7:return f->view.tx->next_sequence;case 8:return f->view.rx->transfer;case 9:return f->view.tx->transfer;
 case 12:return f->reg[0x28/4];case 14:return f->view.rx->capacity;case 15:return f->view.rx->max_packet;
 case 16:return f->view.rx->dma_address;case 17:return f->view.tx->dma_address;case 18:return f->view.upload_capacity;
 case 19:return f->used;case 20:return f->violations;case 21:return f->starts[0];case 22:return f->starts[1];default:return 0;}
}
uint64_t hjd_event(void *p,uint32_t index,uint32_t field){
 struct fixture *f=p;struct event *e;if(index>=f->used)return 0;e=&f->events[index];
 return field==0?e->kind:field==1?e->address:field==2?e->length:e->value;
}

void hjd_release(void *p){if(active==p)active=0;}
