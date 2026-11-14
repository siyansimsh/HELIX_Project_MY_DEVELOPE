/* Linker contract fixture only: no startup, executable code or board access. */
_Alignas(64) unsigned char rx[8192] __attribute__((section(".helix_dma0_rx")));
_Alignas(64) unsigned char tx[512] __attribute__((section(".helix_dma0_tx")));
_Alignas(64) unsigned char upload[262144] __attribute__((section(".helix_ssb_upload")));
