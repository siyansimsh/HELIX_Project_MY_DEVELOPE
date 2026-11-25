/* H2 positive control: whitelisted constant offsets compile. */
#include "a1_pfs1.h"
uint32_t f(void) { return A1_PFS1_READ(A1_PFS1_STARTUP) ^ A1_PFS1_READ(0x01Cu); }
