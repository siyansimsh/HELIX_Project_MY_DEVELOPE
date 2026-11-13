#ifndef HELIX_DMA_RX_CONTROL_H
#define HELIX_DMA_RX_CONTROL_H
#include "dma_rx_owner.h"
/* Synchronous HRE parser consumes only the completed DMA length. Output must
 * be a separate TX-owned allocation that survives hct_tx_complete. RX release
 * is not TX completion, peer ACK, RF_STOP, or permission to reset DMA. */
int hdrx_control(struct hdrx_owner *,void *transaction,unsigned char *output,
                  size_t capacity,uint64_t *sequence);
#endif
