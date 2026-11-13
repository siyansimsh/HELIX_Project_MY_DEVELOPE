#include "control_transaction_fault.h"
/* Include the existing implementation so its private actor has one definition.
 * Existing qualified glue remains byte-for-byte unchanged. This candidate is
 * an alternative translation unit, never linked alongside the original. */
#include "control_transaction.c"

int hct_external_fault(void *state){
 struct transaction *s=state;
 if(!s || !s->dispatch)return -1;
 (void)fail(s);
 return 0;
}
