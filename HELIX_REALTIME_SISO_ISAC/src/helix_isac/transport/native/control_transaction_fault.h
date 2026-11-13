#ifndef HELIX_CONTROL_TRANSACTION_FAULT_H
#define HELIX_CONTROL_TRANSACTION_FAULT_H
#include "control_transaction.h"
/* Build control_transaction_fault.c INSTEAD OF control_transaction.c.
 * Notify an initialized HCT actor of an externally observed sticky fault.
 * Returns 0 when latched (including repeated notifications), -1 for NULL or
 * a zero-initialized actor. The caller owns storage and its valid lifetime.
 * Does no I/O and preserves pending reply identity. Further HREs are rejected;
 * an exact pending TX completion can still be accounted for once.
 * Single actor only: invoke between calls or reentrantly from its I/O hook.
 * This is not an atomic ISR/thread API, hook preemption, RF_STOP, DMA cancel,
 * TX withdrawal, recovery, or permission to reinitialize a used backend. */
int hct_external_fault(void *state);
#endif
