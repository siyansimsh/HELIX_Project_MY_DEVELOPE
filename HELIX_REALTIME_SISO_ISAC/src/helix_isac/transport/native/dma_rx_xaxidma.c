#include "dma_rx_xaxidma.h"
#include "xparameters.h"
#include "xil_cache.h"
#include "xstatus.h"

_Static_assert(sizeof(UINTPTR)==8,"A53 BSP required");
_Static_assert(XPAR_AXIDMA_0_INCLUDE_SG==0 && XPAR_AXIDMA_0_MICRO_DMA==0,"simple non-Micro DMA only");
_Static_assert(XPAR_AXIDMA_0_c_addr_width==32 && XPAR_AXIDMA_0_c_sg_length_width==26,"historical geometry");
_Static_assert(XPAR_AXIDMA_0_M_AXI_S2MM_DATA_WIDTH==64 && XPAR_AXIDMA_0_INCLUDE_S2MM_DRE==0,"aligned 64-bit stream");

static u32 read_rx(struct hdrx_xaxidma *b,u32 offset){
 return XAxiDma_ReadReg(b->dma->RegBase+XAXIDMA_RX_OFFSET,offset);
}
static int quiescent(struct hdrx_xaxidma *b){
 u32 cr=read_rx(b,XAXIDMA_CR_OFFSET),sr=read_rx(b,XAXIDMA_SR_OFFSET);
 b->last_status=sr;
 return !(cr&(XAXIDMA_IRQ_ALL_MASK|XAXIDMA_CR_RESET_MASK|XAXIDMA_CR_KEYHOLE_MASK|XAXIDMA_CR_CYCLIC_MASK)) &&
        !(sr&(XAXIDMA_ERR_ALL_MASK|XAXIDMA_IRQ_ALL_MASK)) &&
        (sr&(XAXIDMA_IDLE_MASK|XAXIDMA_HALTED_MASK));
}
static int prepare(void *context,unsigned char *buffer,size_t capacity){
 struct hdrx_xaxidma *b=context;
 if(!b->bound || b->active || !quiescent(b))return -1;
 b->buffer=buffer;b->capacity=capacity;b->completed=0;b->last_length=0;
 /* BSP8.0/A53 FlushRange aliases clean+invalidate, including a DSB. */
 Xil_DCacheFlushRange((INTPTR)buffer,(INTPTR)capacity);return 0;
}
static int start(void *context,uint64_t address,size_t capacity){
 struct hdrx_xaxidma *b=context;
 if(!b->bound || b->active || !b->buffer || capacity!=b->capacity || !quiescent(b))return -1;
 b->active=1; /* Preserve uncertainty even if the driver returns failure. */
 return XAxiDma_SimpleTransfer(b->dma,(UINTPTR)address,(u32)capacity,XAXIDMA_DEVICE_TO_DMA)==XST_SUCCESS ? 0 : -1;
}
static int snapshot(void *context,struct hdrx_completion *c){
 struct hdrx_xaxidma *b=context;u32 sr,cr;
 if(!b->bound || !b->active || b->completed)return -1;
 cr=read_rx(b,XAXIDMA_CR_OFFSET);sr=read_rx(b,XAXIDMA_SR_OFFSET);
 b->last_status=sr;c->raw_status=sr;c->flags=0;c->actual_length=0;
 if((cr&(XAXIDMA_IRQ_ALL_MASK|XAXIDMA_CR_RESET_MASK|XAXIDMA_CR_KEYHOLE_MASK|XAXIDMA_CR_CYCLIC_MASK)) ||
    (sr&(XAXIDMA_ERR_ALL_MASK|XAXIDMA_IRQ_ERROR_MASK|XAXIDMA_IRQ_DELAY_MASK)))c->flags|=HDRX_ERROR;
 if(sr&XAXIDMA_IDLE_MASK)c->flags|=HDRX_IDLE_HW;
 if(sr&XAXIDMA_HALTED_MASK)c->flags|=HDRX_HALTED;
 if(sr&XAXIDMA_IRQ_IOC_MASK)c->flags|=HDRX_IOC;
 if((c->flags&(HDRX_IOC|HDRX_IDLE_HW|HDRX_ERROR|HDRX_HALTED))==(HDRX_IOC|HDRX_IDLE_HW)){
  /* Read BEFORE W1C acknowledgment; before IOC this register is capacity. */
  b->last_length=read_rx(b,XAXIDMA_BUFFLEN_OFFSET);c->actual_length=b->last_length;
  XAxiDma_WriteReg(b->dma->RegBase+XAXIDMA_RX_OFFSET,XAXIDMA_SR_OFFSET,XAXIDMA_IRQ_IOC_MASK);
  b->completed=1;
 }
 return 0;
}
static int complete(void *context,unsigned char *buffer,size_t capacity){
 struct hdrx_xaxidma *b=context;
 if(!b->bound || !b->active || !b->completed || b->buffer!=buffer || b->capacity!=capacity)return -1;
 /* No CPU writes/speculative dirty aliases allowed during DMA ownership. */
 Xil_DCacheInvalidateRange((INTPTR)buffer,(INTPTR)capacity);
 b->active=0;return 0;
}
int hdrx_xaxidma_bind(struct hdrx_xaxidma *b,XAxiDma *dma,uint64_t first,uint64_t last,struct hdrx_ops *ops){
 if(!b || b->bound || !dma || !ops || !dma->Initialized || dma->HasSg || !dma->HasS2Mm ||
    dma->RegBase!=XPAR_AXIDMA_0_BASEADDR || dma->MicroDmaMode || dma->RxNumChannels!=1 || dma->AddrWidth!=32 ||
    dma->RxBdRing[0].HasDRE || dma->RxBdRing[0].DataWidth!=8 || dma->RxBdRing[0].MaxTransferLen!=0x3ffffffU ||
    !first || first>last || last>XPAR_PSU_DDR_0_S_AXI_HIGHADDR ||
    first%HDRX_CACHE_LINE || last%HDRX_CACHE_LINE!=HDRX_CACHE_LINE-1)return -1;
 b->dma=dma;b->active=0;b->completed=0;b->buffer=0;b->capacity=0;b->last_length=0;
 if(!quiescent(b))return -1;
 b->bound=1;
 *ops=(struct hdrx_ops){b,first,last,dma->RxBdRing[0].MaxTransferLen,prepare,start,snapshot,complete};
 return 0;
}
