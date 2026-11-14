#include "dma_quarantine_xaxidma.h"
#include "xparameters.h"
_Static_assert(sizeof(UINTPTR)==8,"historical A53 only");
_Static_assert(XPAR_AXIDMA_0_INCLUDE_SG==0 && XPAR_AXIDMA_0_MICRO_DMA==0,"simple non-Micro DMA");
_Static_assert(XAXIDMA_RX_OFFSET==0x30 && XAXIDMA_TX_OFFSET==0 && XAXIDMA_SR_OFFSET==4 && XAXIDMA_CR_OFFSET==0,"register contract");
_Static_assert(XAXIDMA_CR_RUNSTOP_MASK==1 && XAXIDMA_HALTED_MASK==1 && XAXIDMA_IRQ_ALL_MASK==0x7000,"stop contract");
static int read_reg(void *p,uint32_t offset,uint32_t *value){
 struct hdq_xaxidma *b=p;
 if(!b || !b->bound || !value || (offset!=0 && offset!=4 && offset!=0x30 && offset!=0x34))return -1;
 *value=XAxiDma_ReadReg(b->dma->RegBase,offset);return 0;
}
static int write_reg(void *p,uint32_t offset,uint32_t value){
 struct hdq_xaxidma *b=p;
 if(!b || !b->bound || (offset!=0 && offset!=0x30) ||
    (value&(XAXIDMA_CR_RUNSTOP_MASK|XAXIDMA_IRQ_ALL_MASK|XAXIDMA_CR_RESET_MASK|XAXIDMA_CR_KEYHOLE_MASK|XAXIDMA_CR_CYCLIC_MASK)))return -1;
 XAxiDma_WriteReg(b->dma->RegBase,offset,value);return 0;
}
int hdq_xaxidma_bind(struct hdq_xaxidma *b,struct hdrx_xaxidma *rx,struct hdtx_xaxidma *tx,struct hdq_io *io){
 XAxiDma *d;
 if(!b || b->bound || !rx || !tx || !io || !rx->bound || !tx->bound || rx->active || tx->active ||
    !(d=rx->dma) || tx->dma!=d || !d->Initialized || d->HasSg || d->MicroDmaMode ||
    !d->HasMm2S || !d->HasS2Mm || d->RegBase!=XPAR_AXIDMA_0_BASEADDR || d->AddrWidth!=32 ||
    d->TxNumChannels!=1 || d->RxNumChannels!=1)return -1;
 b->dma=d;b->bound=1;*io=(struct hdq_io){b,rx,tx,read_reg,write_reg};return 0;
}
