/* Caller supplies an EXCLUSIVE, audited low-DDR reservation. This script does
 * not establish MMU attributes, CPU/DMA translation, board state or BOOT. */
MEMORY { ISAC_DMA (rw) : ORIGIN = HELIX_DMA_ORIGIN, LENGTH = HELIX_DMA_LENGTH }
SECTIONS {
 .helix_dma0_rx (NOLOAD) : ALIGN(64) {
  __helix_dma0_rx_start = .; KEEP(*(.helix_dma0_rx)) __helix_dma0_rx_end = .;
 } > ISAC_DMA
 .helix_dma0_tx (NOLOAD) : ALIGN(64) {
  __helix_dma0_tx_start = .; KEEP(*(.helix_dma0_tx)) __helix_dma0_tx_end = .;
 } > ISAC_DMA
 .helix_ssb_upload (NOLOAD) : ALIGN(64) {
  __helix_ssb_upload_start = .; KEEP(*(.helix_ssb_upload)) __helix_ssb_upload_end = .;
 } > ISAC_DMA
}
ASSERT(HELIX_DMA_ORIGIN > 0 && (HELIX_DMA_ORIGIN % 64) == 0, "explicit aligned DMA reservation required")
ASSERT(HELIX_DMA_ORIGIN < 0x80000000 && HELIX_DMA_LENGTH > 0 && HELIX_DMA_LENGTH <= 0x80000000 - HELIX_DMA_ORIGIN, "pinned low DDR limit")
ASSERT(SIZEOF(.helix_dma0_rx) == 8192, "RX allocation must be exactly8192")
ASSERT(SIZEOF(.helix_dma0_tx) == 512, "TX allocation must be exactly512")
ASSERT(SIZEOF(.helix_ssb_upload) == 262144, "upload allocation must be exactly262144")
ASSERT(__helix_dma0_rx_end <= __helix_dma0_tx_start && __helix_dma0_tx_end <= __helix_ssb_upload_start, "DMA allocations overlap")
