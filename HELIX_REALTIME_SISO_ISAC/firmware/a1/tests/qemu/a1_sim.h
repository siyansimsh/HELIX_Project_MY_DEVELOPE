#ifndef A1_SIM_H
#define A1_SIM_H
#include <stdint.h>
struct a1_sim {
    uint64_t qual_done_us, last_hb_us;
    volatile int inject_fault;
    int fault, arm_low_seen, armed, first_hb;
    unsigned hb_level, hb_count, wd_faults, emio64_high;
    unsigned bad_reads, pfs_writes, other_accesses;
};
extern struct a1_sim A1S;
#endif
