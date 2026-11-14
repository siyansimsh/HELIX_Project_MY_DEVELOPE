#ifndef HELIX_DMA_QUARANTINE_XAXIDMA_H
#define HELIX_DMA_QUARANTINE_XAXIDMA_H
#include "dma_quarantine.h"
#include "dma_rx_xaxidma.h"
#include "dma_tx_xaxidma.h"
struct hdq_xaxidma { XAxiDma *dma;uint32_t bound; };
/* Already-bound RX/TX must reference the SAME historical simple DMA. Only
 * install before either starts; no ISR/reset/other driver may share it.
 * Returns CR/SR-only callbacks, no register access during this bind. Device
 * attributes, clock, reset, AXI abort handling and reserved DDR remain external.
 * Never execute on a board without that session's explicit authorization. */
int hdq_xaxidma_bind(struct hdq_xaxidma *,struct hdrx_xaxidma *,
                      struct hdtx_xaxidma *,struct hdq_io *);
#endif
