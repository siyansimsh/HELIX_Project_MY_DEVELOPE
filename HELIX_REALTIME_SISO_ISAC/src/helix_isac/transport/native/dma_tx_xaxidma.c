#include "dma_tx_xaxidma.h"
#include "xparameters.h"
#include "xil_cache.h"
#include "xstatus.h"
#include "xtime_l.h"
_Static_assert(sizeof(UINTPTR)==8,"A53 required");
_Static_assert(XPAR_AXIDMA_0_M_AXI_MM2S_DATA_WIDTH==64 && XPAR_AXIDMA_0_INCLUDE_MM2S_DRE==0,"historical TX geometry");
_Static_assert(COUNTS_PER_SECOND>=1000000U && COUNTS_PER_SECOND<=UINT64_MAX/1000000U,"counter conversion bound");
static u32 read_tx(struct hdtx_xaxidma *b,u32 offset){return XAxiDma_ReadReg(b->dma->RegBase+XAXIDMA_TX_OFFSET,offset);}
static int quiescent(struct hdtx_xaxidma *b){
 u32 cr=read_tx(b,XAXIDMA_CR_OFFSET),sr=read_tx(b,XAXIDMA_SR_OFFSET);b->last_status=sr;
 return !(cr&(XAXIDMA_IRQ_ALL_MASK|XAXIDMA_CR_RESET_MASK|XAXIDMA_CR_KEYHOLE_MASK|XAXIDMA_CR_CYCLIC_MASK)) &&
        !(sr&(XAXIDMA_ERR_ALL_MASK|XAXIDMA_IRQ_ALL_MASK)) && (sr&(XAXIDMA_IDLE_MASK|XAXIDMA_HALTED_MASK));
}
static int prepare(void *context,unsigned char *buffer,size_t capacity){
 struct hdtx_xaxidma *b=context;
 if(!b->bound || b->active || !quiescent(b))return -1;
 b->buffer=buffer;b->capacity=capacity;b->completed=0;Xil_DCacheFlushRange((INTPTR)buffer,(INTPTR)capacity);return 0;
}
static int start(void *context,uint64_t address,size_t length){
 struct hdtx_xaxidma *b=context;
 if(!b->bound || b->active || !b->buffer || !length || length>b->capacity || !quiescent(b))return -1;
 b->active=1;
 return XAxiDma_SimpleTransfer(b->dma,(UINTPTR)address,(u32)length,XAXIDMA_DMA_TO_DEVICE)==XST_SUCCESS?0:-1;
}
static int snapshot(void *context,struct hdrx_completion *c){
 struct hdtx_xaxidma *b=context;u32 cr,sr;
 if(!b->bound || !b->active || b->completed)return -1;
 cr=read_tx(b,XAXIDMA_CR_OFFSET);sr=read_tx(b,XAXIDMA_SR_OFFSET);b->last_status=sr;
 c->raw_status=sr;c->actual_length=0;c->flags=0;
 if((cr&(XAXIDMA_IRQ_ALL_MASK|XAXIDMA_CR_RESET_MASK|XAXIDMA_CR_KEYHOLE_MASK|XAXIDMA_CR_CYCLIC_MASK)) ||
    (sr&(XAXIDMA_ERR_ALL_MASK|XAXIDMA_IRQ_ERROR_MASK|XAXIDMA_IRQ_DELAY_MASK)))c->flags|=HDRX_ERROR;
 if(sr&XAXIDMA_IDLE_MASK)c->flags|=HDRX_IDLE_HW;
 if(sr&XAXIDMA_HALTED_MASK)c->flags|=HDRX_HALTED;
 if(sr&XAXIDMA_IRQ_IOC_MASK)c->flags|=HDRX_IOC;
 if(c->flags==(HDRX_IOC|HDRX_IDLE_HW)){
  XAxiDma_WriteReg(b->dma->RegBase+XAXIDMA_TX_OFFSET,XAXIDMA_SR_OFFSET,XAXIDMA_IRQ_IOC_MASK);b->completed=1;
 }
 return 0;
}
static int complete(void *context,unsigned char *buffer,size_t capacity){
 struct hdtx_xaxidma *b=context;
 if(!b->active || !b->completed || b->buffer!=buffer || b->capacity!=capacity)return -1;
 b->active=0;return 0; /* Memory-read done only. Owner still awaits wire event. */
}
int hdtx_xaxidma_bind(struct hdtx_xaxidma *b,XAxiDma *dma,uint64_t first,uint64_t last,struct hdrx_ops *ops){
 if(!b || b->bound || !dma || !ops || !dma->Initialized || dma->HasSg || !dma->HasMm2S || dma->MicroDmaMode ||
    dma->RegBase!=XPAR_AXIDMA_0_BASEADDR || dma->TxNumChannels!=1 || dma->AddrWidth!=32 || dma->TxBdRing.HasDRE ||
    dma->TxBdRing.DataWidth!=8 || dma->TxBdRing.MaxTransferLen!=0x3ffffffU || !first || first>last ||
    last>XPAR_PSU_DDR_0_S_AXI_HIGHADDR || first%HDRX_CACHE_LINE || last%HDRX_CACHE_LINE!=HDRX_CACHE_LINE-1)return -1;
 b->dma=dma;b->active=0;b->completed=0;b->buffer=0;b->capacity=0;
 if(!quiescent(b))return -1;
 b->bound=1;*ops=(struct hdrx_ops){b,first,last,dma->TxBdRing.MaxTransferLen,prepare,start,snapshot,complete};return 0;
}
uint64_t hdma_a53_clock_us(void *context){
 XTime ticks;(void)context;
 /* Read only: vendor XTime_GetTime at EL3 may enable the global timer.
  * Frequency and access/enable state still require platform attestation. */
 __asm__ __volatile__("isb\n\tmrs %0, cntpct_el0" : "=r"(ticks) : : "memory");
 return (ticks/COUNTS_PER_SECOND)*1000000U+((ticks%COUNTS_PER_SECOND)*1000000U)/COUNTS_PER_SECOND;
}
