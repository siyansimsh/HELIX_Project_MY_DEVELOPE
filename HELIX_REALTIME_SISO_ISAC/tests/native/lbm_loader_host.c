/* TEST ONLY: separate DMA1 device image, bounded GPIO/clock/cache models.
 * Unique MMIO/cache hook names prevent interposition with DMA0's fixture. */
#include "lbm_loader.h"
#include "xparameters.h"
#include <string.h>
struct event {uint64_t address,length;uint32_t kind,value;};
struct fixture {
 XAxiDma driver;
 _Alignas(max_align_t) unsigned char loader[4096];
 _Alignas(64) unsigned char arena[262144],device[262144];
 const unsigned char *source;size_t capacity,total,device_bytes;
 uint64_t bus,now;uint32_t reg[32],used,violations,starts,gpio,fail_pin,reentry_pin,stop_hangs,gpio_advance;
 struct event events[4096];
};
static struct fixture *active;
static void event(uint32_t k,uint64_t a,uint64_t n,uint32_t v){
 if(!active)return;
 if(active->used==4096){++active->violations;return;}
 active->events[active->used++]=(struct event){a,n,k,v};
}
u32 hjl_mmio_read(UINTPTR address){
 struct fixture *f=active;uint64_t off=(uint64_t)address-XPAR_AXIDMA_1_BASEADDR;
 if(!f || off>=128 || off%4){if(f)++f->violations;return UINT32_MAX;}
 event(1,off,0,f->reg[off/4]);return f->reg[off/4];
}
void hjl_mmio_write(UINTPTR address,u32 value){
 struct fixture *f=active;uint64_t off=(uint64_t)address-XPAR_AXIDMA_1_BASEADDR;
 if(!f || off>=128 || off%4){if(f)++f->violations;return;}
 event(2,off,0,value);
 if(off==4){if(value!=XAXIDMA_IRQ_IOC_MASK)++f->violations;f->reg[1]&=~(value&XAXIDMA_IRQ_ALL_MASK);return;}
 if(off==0){
  if(value&(XAXIDMA_CR_RESET_MASK|XAXIDMA_IRQ_ALL_MASK|XAXIDMA_CR_CYCLIC_MASK|XAXIDMA_CR_KEYHOLE_MASK))++f->violations;
  f->reg[0]=value;
  if(!(value&1U) && !f->stop_hangs)f->reg[1]=(f->reg[1]&(XAXIDMA_ERR_ALL_MASK|XAXIDMA_IRQ_ALL_MASK))|1U;
  return;
 }
 if(off==0x18){f->reg[off/4]=value;return;}
 if(off==0x28){
  if(!(f->reg[0]&1U) || !value || value>8192 || f->reg[0x18/4]<f->bus || f->reg[0x18/4]-f->bus+value>f->total){++f->violations;return;}
  f->reg[off/4]=value;f->reg[1]=0;++f->starts;return;
 }
 ++f->violations;
}
void hjl_flush(INTPTR address,INTPTR bytes){
 struct fixture *f=active;event(4,(uintptr_t)address,(uint64_t)bytes,0);
 if(!f || (uintptr_t)address!=(uintptr_t)f->source || (size_t)bytes!=f->capacity){if(f)++f->violations;}
}
static uint64_t clock_now(void *p){return ((struct fixture *)p)->now;}
static int gpio(void *p,uint32_t pin,uint32_t value,uint64_t deadline){
 struct fixture *f=p;(void)deadline;event(6,pin,0,value);f->now+=f->gpio_advance;
 if(pin==f->reentry_pin){f->reentry_pin=UINT32_MAX;hll_abort(f->loader);}
 if(pin==f->fail_pin){f->fail_pin=UINT32_MAX;return -1;}
 if(pin<80 || pin>83 || value>1){++f->violations;return -1;}
 if(value)f->gpio|=1U<<(pin-80);else f->gpio&=~(1U<<(pin-80));return 0;
}
size_t hjl_size(void){return sizeof(struct fixture);}
int hjl_init(void *p,size_t total,uint32_t defect,const unsigned char *source,uint64_t bus,size_t capacity){
 struct fixture *f=p;struct hll_config c;
 if(!f || (uintptr_t)f%64 || f->driver.Initialized || !total || total>262144)return -1;
 active=f;f->source=source?source:f->arena;f->capacity=capacity?capacity:(total+63U)&~(size_t)63;f->total=total;f->bus=bus?bus:0x108000;
 f->fail_pin=f->reentry_pin=UINT32_MAX;f->reg[0]=0x10001;f->reg[1]=2;
 f->driver.Initialized=1;f->driver.RegBase=XPAR_AXIDMA_1_BASEADDR;f->driver.HasMm2S=1;f->driver.AddrWidth=32;f->driver.TxNumChannels=1;
 f->driver.TxBdRing.ChanBase=f->driver.RegBase;f->driver.TxBdRing.HasDRE=1;f->driver.TxBdRing.DataWidth=32;f->driver.TxBdRing.MaxTransferLen=16383;
 if(!source)for(size_t i=0;i<sizeof(f->arena);++i)f->arena[i]=(unsigned char)((i*71U+i/256U)&255U);
 c=(struct hll_config){&f->driver,f->source,f->bus,f->capacity,total,1000000,1000,{f,clock_now,gpio}};
 switch(defect){
  case 1:c.dma_address+=1;break;case 2:c.capacity-=1;break;case 3:c.total=17;break;
  case 4:c.source+=1;break;case 5:c.dma_address=0x100000000ULL;break;
  case 6:f->driver.RegBase=XPAR_AXIDMA_0_BASEADDR;break;case 7:f->driver.HasS2Mm=1;break;
  case 8:f->driver.TxBdRing.HasDRE=0;break;case 9:f->driver.TxBdRing.MaxTransferLen=0x3ffffffU;break;
  case 10:f->driver.TxBdRing.DataWidth=8;break;case 11:c.budget_us=0;break;case 12:c.max_polls=0;break;
  case 13:c.source=f->loader;break;case 14:f->driver.HasSg=1;break;case 15:f->driver.AddrWidth=64;break;
  case 16:f->driver.MicroDmaMode=1;break;case 17:c.ops.gpio=0;break;case 18:c.source=(void *)&f->driver;break;
  default:if(defect)return -1;
 }
 if(hll_size()>sizeof(f->loader))return -1;
 return hll_init(f->loader,sizeof(f->loader),&c);
}
void *hjl_object(void *p){return ((struct fixture *)p)->loader;}
int hjl_bad_diag(void *p){struct fixture *f=p;return hll_diagnostics(f->loader,(struct hll_diagnostic *)&f->driver);}
const void *hjl_source(void *p){return ((struct fixture *)p)->source;}
const void *hjl_device(void *p){return ((struct fixture *)p)->device;}
void hjl_now(void *p,uint64_t now){((struct fixture *)p)->now=now;}
void hjl_reg(void *p,uint32_t off,uint32_t value){struct fixture *f=p;if(off<128 && off%4==0)f->reg[off/4]=value;}
void hjl_behavior(void *p,uint32_t field,uint32_t value){
 struct fixture *f=p;switch(field){case 0:f->fail_pin=value;break;case 1:f->reentry_pin=value;break;case 2:f->stop_hangs=value;break;case 3:f->gpio_advance=value;break;case 4:f->driver.HasSg=(int)value;break;default:++f->violations;}
}
int hjl_done(void *p,uint32_t sr){
 struct fixture *f=p;size_t offset=f->reg[0x18/4]-f->bus,length=f->reg[0x28/4];
 if(active!=f || f->reg[1] || !length || length>8192 || offset+length>f->total)return -1;
 if(sr==0x1002){memcpy(f->device+offset,f->source+offset,length);f->device_bytes+=length;}
 f->reg[1]=sr;event(3,offset,length,sr);return 0;
}
uint64_t hjl_info(void *p,uint32_t field){struct fixture *f=p;switch(field){case 0:return f->used;case 1:return f->violations;case 2:return f->gpio;case 3:return f->device_bytes;case 4:return f->starts;case 5:return f->capacity;default:return 0;}}
uint64_t hjl_event(void *p,uint32_t n,uint32_t field){struct fixture *f=p;struct event *e;if(n>=f->used)return 0;e=&f->events[n];return field==0?e->kind:field==1?e->address:field==2?e->length:e->value;}
void hjl_release(void *p){if(active==p)active=0;}
