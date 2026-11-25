/* A1 watchdog owner: R1-R7, R11, R12 (results/stage0b_prep_001/A1_V8_PFS1_REQUIREMENTS.md).
 * Portable core: no FreeRTOS calls. The platform layer (a1_platform.c) runs a1_wd_service() once per tick from
 * the owner task and forwards wdArm requests to a1_wd_arm() in the same task. */
#ifndef A1_WD_OWNER_H
#define A1_WD_OWNER_H

#include <stdint.h>

enum a1_wd_state {
    A1_WD_INIT = 0,          /* outputs not configured */
    A1_WD_OUTPUTS_READY = 1, /* EMIO 31/32/63 outputs low, EMIO 64 prepared; not armed */
    A1_WD_ARMING = 2,
    A1_WD_RUNNING = 3,       /* armed, heartbeat service active */
    A1_WD_FATAL = 4          /* terminal for this boot (R6) */
};

enum a1_fatal_reason {
    A1_F_NONE = 0,
    A1_F_OUTPUTS = 1,         /* watchdog pins already driven by someone else / readback mismatch */
    A1_F_EMERGENCY_PREP = 2,  /* EMIO 64 provider could not be prepared */
    A1_F_ARM_PRECHECK = 3,    /* PFS1 identity/faults/status not clean before ARM */
    A1_F_ARM_LOW_TIMEOUT = 4, /* R1: 0x200 bit0 not seen within the deadline */
    A1_F_ARM_CONFIRM = 5,     /* 0x200 bit1 (armed) not seen after ARM */
    A1_F_HB_CONFIRM = 6,      /* 0x200 bit2 (first heartbeat) not seen */
    A1_F_PFS_STATUS = 7,      /* fault seen by the heartbeat service */
    A1_F_PFS_IRQ = 8,
    A1_F_SYNC_ABORT = 9,
    A1_F_SERROR = 10,
    A1_F_ASSERT = 11,
    A1_F_STACK = 12,
    A1_F_MALLOC = 13,
    A1_F_ATB = 14,
    A1_F_STATE = 15           /* request in the wrong state */
};

#define A1_HIST_BUCKETS 7
/* Upper bounds in microseconds for buckets 0..5; bucket 6 is everything above 66.7 ms. */
#define A1_HIST_BOUNDS_US {11000u, 12000u, 15000u, 20000u, 33000u, 66700u}

struct a1_wd_stats {
    uint64_t toggles;
    uint64_t last_toggle_us;
    uint32_t max_gap_us;
    uint32_t hist[A1_HIST_BUCKETS];
    uint32_t last_startup, last_status, last_faults;
    uint32_t arm_low_wait_us;
    uint32_t outputs_startup;       /* 0x200 right after the outputs were configured */
    uint32_t pause_count;           /* test pauses (gaps that include a pause are still counted) */
    uint32_t fatal_reason;
    uint64_t fatal_detail;
    uint64_t service_calls;
};

int a1_wd_init_outputs(void);
int a1_wd_arm(void);
void a1_wd_service(void);
void a1_wd_fatal(unsigned reason, uint64_t detail);
int a1_wd_tx_permitted(void);
unsigned a1_wd_get_state(void);
const struct a1_wd_stats *a1_wd_get_stats(void);
/* Test-only: suspend heartbeat toggles for ms milliseconds while checks continue (wdPauseTest). */
int a1_wd_pause(uint32_t ms);

#endif
