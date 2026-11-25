/* R8: PFS1 CSR read access restricted to the defined offsets. An undefined offset returns SLVERR and latches a
 * CSR local fault (cause 15 -> fence), so every read goes through this whitelist. A1 never writes the PFS1 CSR
 * (no bind flow), and never reads the 0x100-0x137 snapshot bank. */
#ifndef A1_PFS1_H
#define A1_PFS1_H

#include <stdint.h>
#include "a1_hw.h"

#define A1_PFS1_READABLE(off) \
    ((off) == A1_PFS1_ID || (off) == A1_PFS1_VERSION || (off) == A1_PFS1_STATUS || \
     (off) == A1_PFS1_LOCAL_FAULTS || (off) == A1_PFS1_NONCE_LO || (off) == A1_PFS1_NONCE_HI || \
     (off) == A1_PFS1_MASKS || (off) == A1_PFS1_WORDS || (off) == A1_PFS1_STARTUP)

/* Compile-time checked read for constant offsets. */
#define A1_PFS1_READ(off) \
    ((void)sizeof(char[A1_PFS1_READABLE(off) ? 1 : -1]), a1_mmio_read32(A1_PFS1_BASE + (off)))

/* Run-time checked read for operator-supplied offsets: returns -1 and performs no access when refused. */
int a1_pfs1_read_checked(uint32_t offset, uint32_t *word);

/* Generic register commands (readReg/writeReg) must not reach PFS1 outside the whitelist, PFS1 writes,
 * the HPM1 bridge pages, the GPIO controller (watchdog/emergency pins) or the ATB registers. */
int a1_reg_access_allowed(uint64_t address, int is_write);

#endif
