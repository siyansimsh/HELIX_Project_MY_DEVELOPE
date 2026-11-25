/* H4 negative test: must NOT compile (40 ms worst case against a 50 ms timeout). */
#include "a1_config.h"
_Static_assert(A1_HB_BUDGET_OK(40u, 50u), "expected to fail");
