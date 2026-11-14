#ifndef HELIX_TEST_DMA_XIL_IO_H
#define HELIX_TEST_DMA_XIL_IO_H
/* Host-only seam. Genuine copied XAxiDma headers remain byte-identical.
 * Neither function dereferences the supplied physical-looking address. */
#include "xil_types.h"
u32 helix_test_dma_read32(UINTPTR);
void helix_test_dma_write32(UINTPTR,u32);
#define Xil_In32 helix_test_dma_read32
#define Xil_Out32 helix_test_dma_write32
#endif
