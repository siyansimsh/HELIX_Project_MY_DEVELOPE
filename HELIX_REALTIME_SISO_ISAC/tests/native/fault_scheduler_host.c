/* Test-only descriptor and redirected Xil_IO fixture. Normal HMS DMA ops are
 * retained Host fakes; the stop backend uses the real candidate C + BSP ABI. */
#include "dma_quarantine_xaxidma.h"
#include "xparameters.h"
#include <string.h>
typedef uint32_t (*read_fn)(void *,uint64_t);
typedef void (*write_fn)(void *,uint64_t,uint32_t);
struct fixture {
 XAxiDma dma,other;struct hdrx_xaxidma rx;struct hdtx_xaxidma tx;
 struct hdq_xaxidma backend;struct hdq_io io;
 read_fn read;write_fn write;void *context;
};
static struct fixture *active;
u32 helix_test_dma_read32(UINTPTR a){return active->read(active->context,(uint64_t)a);}
void helix_test_dma_write32(UINTPTR a,u32 v){active->write(active->context,(uint64_t)a,v);}
size_t hqb_size(void){return sizeof(struct fixture);}
uint64_t hqb_base(void){return XPAR_AXIDMA_0_BASEADDR;}
int hqb_init(void *p,uint32_t mode,read_fn read,write_fn write,void *context){
 struct fixture *f=p;memset(f,0,sizeof(*f));f->read=read;f->write=write;f->context=context;
 f->dma.Initialized=1;f->dma.RegBase=XPAR_AXIDMA_0_BASEADDR;
 f->dma.HasMm2S=1;f->dma.HasS2Mm=1;f->dma.AddrWidth=32;f->dma.TxNumChannels=1;f->dma.RxNumChannels=1;
 f->rx.dma=f->tx.dma=&f->dma;f->rx.bound=f->tx.bound=1;
 switch(mode){
 case 1:f->rx.bound=0;break;case 2:f->tx.bound=0;break;
 case 3:f->tx.dma=&f->other;break;case 4:f->rx.active=1;break;case 5:f->tx.active=1;break;
 case 6:f->dma.HasSg=1;break;case 7:f->dma.MicroDmaMode=1;break;
 case 8:f->dma.HasMm2S=0;break;case 9:f->dma.HasS2Mm=0;break;
 case 10:f->dma.AddrWidth=64;break;case 11:f->dma.RegBase+=4;break;
 case 12:f->dma.TxNumChannels=2;break;case 13:f->dma.RxNumChannels=2;break;
 case 14:f->dma.Initialized=0;break;default:break;
 }
 active=f;return hdq_xaxidma_bind(&f->backend,&f->rx,&f->tx,&f->io);
}
int hqb_rebind(void *p){struct fixture *f=p;return hdq_xaxidma_bind(&f->backend,&f->rx,&f->tx,&f->io);}
int hqb_read(void *p,uint32_t offset,uint32_t *value){struct fixture *f=p;active=f;return f->io.read(f->io.context,offset,value);}
int hqb_write(void *p,uint32_t offset,uint32_t value){struct fixture *f=p;active=f;return f->io.write(f->io.context,offset,value);}
void hqb_io_for_hms(void *p,struct hms_supervisor *s,struct hdq_io *out){
 struct fixture *f=p;active=f;*out=f->io;
 /* Explicit Host bridge only: normal transfer ops use the historical hmp
  * fixture, while this real stop C accesses the constructed register model.
  * This does not establish physical shared-engine identity. */
 out->rx_context=s->dispatch->rx->ops.context;out->tx_context=s->tx->ops.context;
}
