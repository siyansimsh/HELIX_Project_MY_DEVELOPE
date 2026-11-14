#ifndef HELIX_DMA0_BINDING_H
#define HELIX_DMA0_BINDING_H
#include "dma_quarantine_xaxidma.h"

enum hdb_phase { HDB_ZERO,HDB_CONFIGURED,HDB_BINDING,HDB_BOUND,HDB_FAULT };
struct hdb_region { unsigned char *cpu;uint64_t dma;size_t capacity; };
struct hdb_config {
 XAxiDma *driver;
 struct hdb_region rx,tx,upload;
 uint64_t lifetime;
 size_t upload_bytes;
};
struct hdb_view {
 struct hdrx_owner *rx;struct hdtx_owner *tx;
 struct hdq_io stop_io;
 unsigned char *upload;size_t upload_capacity,upload_bytes;
 uint64_t lifetime;
};
struct hdb_diagnostic {
 uint64_t lifetime,base,rx_dma,tx_dma,upload_dma;
 size_t rx_capacity,tx_capacity,upload_capacity,upload_bytes;
 uint32_t phase,fault,same_driver;
};
size_t hdb_size(void);
/* Zero storage once. Pure memory validation: exactly RX8192/TX512, aligned
 * exclusive CPU/cache-line intervals and separate low-DDR DMA intervals,
 * upload capacity aligned64 and total aligned16. Mapping/linker/MMU and fresh
 * hardware lifetime are caller evidence, never inferred from CPU pointers.
 * Driver must already be initialized; no ISR/reset/other actor may share it. */
int hdb_init(void *,size_t,const struct hdb_config *);
/* One attempt only. These original backend binds READ device registers when
 * executed. No reset/IRQ enable/start/ack/cache access. Any partial failure is
 * sticky; no rebind/adoption. Execute only in an authorized hardware session
 * or with an explicit register model. Stalled-MMIO bounds remain external. */
int hdb_bind(void *);
/* Borrow once to initialize HPR/HMS and HFS before HSC takes sole ownership.
 * stop_io is from the SAME RX/TX XAxiDma object, not a second base/driver.
 * HDB_BOUND attests construction; HSC/owners determine run-time health. */
int hdb_view(void *,struct hdb_view *);
int hdb_diagnostics(void *,struct hdb_diagnostic *);
#endif
