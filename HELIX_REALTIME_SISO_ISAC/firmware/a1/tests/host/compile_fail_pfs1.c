/* H2 negative test: must NOT compile (0x204 is not a defined PFS1 offset). */
#include "a1_pfs1.h"
uint32_t f(void) { return A1_PFS1_READ(0x204u); }
