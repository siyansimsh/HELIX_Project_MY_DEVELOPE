#ifndef HELIX_DMA_RX_XAXIDMA_H
#define HELIX_DMA_RX_XAXIDMA_H
#include "dma_rx_owner.h"
#include "xaxidma.h"

/* Poll-only backend for the pinned historical ETH simple-DMA geometry. No
 * GIC/ISR registration. RX IRQ enables must remain off. One actor exclusively
 * owns S2MM; no other code may reset the shared engine (including from TX).
 * Driver is already initialized in a fresh, externally established lifetime.
 * dma_first/last identify the caller's actual reserved low-DDR allocation,
 * not all usable memory. Identity/MMU mapping/linker placement need separate
 * evidence before execution. A software lifetime cannot tag a hardware IOC. */
struct hdrx_xaxidma {
 XAxiDma *dma;
 unsigned char *buffer;
 size_t capacity;
 uint32_t bound,active,completed,last_status,last_length;
};
/* Zero-initialize backend once. This reads device registers when executed. */
int hdrx_xaxidma_bind(struct hdrx_xaxidma *,XAxiDma *,uint64_t dma_first,
                       uint64_t dma_last,struct hdrx_ops *);
#endif
