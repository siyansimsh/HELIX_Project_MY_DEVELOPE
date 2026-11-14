#ifndef HELIX_DMA_WIRE_CONTROL_H
#define HELIX_DMA_WIRE_CONTROL_H
#include "dma_control_supervisor.h"
/* Source must have been initialized/bound with the supervisor lifetime, the
 * same monotonic microsecond clock, and non-overlapping persistent storage.
 * Installs the real HWE consumer; all subsequent arm/step/stop use HDS. */
int hds_attach_hwe(struct hds_supervisor *,void *,uint64_t deadline);
#endif
