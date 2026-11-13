#ifndef HELIX_DMA_TX_XAXIDMA_H
#define HELIX_DMA_TX_XAXIDMA_H
#include "dma_tx_owner.h"
#include "xaxidma.h"
struct hdtx_xaxidma { XAxiDma *dma;unsigned char *buffer;size_t capacity;uint32_t bound,active,completed,last_status; };
/* Poll-only, historical ETH MM2S. Never reset this shared TX/RX engine.
 * No physical MAC wire event or IRQ handler is supplied here. */
int hdtx_xaxidma_bind(struct hdtx_xaxidma *,XAxiDma *,uint64_t,uint64_t,struct hdrx_ops *);
uint64_t hdma_a53_clock_us(void *);
#endif
