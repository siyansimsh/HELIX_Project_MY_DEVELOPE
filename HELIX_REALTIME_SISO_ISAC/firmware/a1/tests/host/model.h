/* Host device model for A1 unit tests: ZynqMP PS GPIO (banks 0-5) and the PFS1 CSR with a behavioural
 * watchdog (arm_low_seen, armed, first heartbeat, timeout, ARM drop, output disable), plus a simulated clock. */
#ifndef A1_TEST_MODEL_H
#define A1_TEST_MODEL_H

#include <stdint.h>

struct model {
    uint64_t now_us;
    uint32_t data[6], dirm[6], oen[6];
    /* PFS1 */
    uint64_t qual_done_us;    /* monitor-domain qualification finishes at this time */
    int force_no_arm_low;     /* keep bit0 clear (e.g. qualification never completes) */
    int fault;                /* latched PFS fault (bit4 / status irq) */
    uint32_t local_faults;
    uint32_t watchdog_faults;
    int arm_low_seen, armed, first_hb;
    unsigned hb_level, hb_count;
    uint64_t last_hb_us;
    /* checks */
    unsigned pfs_bad_reads, pfs_writes, hpm1_accesses, other_accesses;
    unsigned arm_ever_high, arm_dropped_after_armed;
    unsigned emio64_high;
    unsigned startup_reads;
};

extern struct model M;
void model_reset(void);
void model_advance_us(uint64_t us);
unsigned model_emio(unsigned emio);   /* current output level */
int model_emio_driven(unsigned emio); /* DIRM and OEN set */

#define A1_TEST_TIMEOUT_US 100001u /* 12,500,000 cycles at 124.998749 MHz */

#endif
