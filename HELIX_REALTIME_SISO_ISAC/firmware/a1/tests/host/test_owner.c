/* Host unit tests for the A1 watchdog owner (H1, H4, H5 in A1_PLAN.md 4.1). One case per process. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "model.h"
#include "a1_config.h"
#include "a1_hw.h"
#include "a1_pfs1.h"
#include "a1_wd_owner.h"

static int failures;
#define CHECK(c) do { if (!(c)) { printf("  FAIL %s:%d %s\n", __FILE__, __LINE__, #c); failures++; } } while (0)

static void common_invariants(void)
{
    CHECK(M.pfs_bad_reads == 0);     /* R8 */
    CHECK(M.pfs_writes == 0);        /* no bind flow in A1 */
    CHECK(M.hpm1_accesses == 0);     /* never touch the HPM1 bridge */
    CHECK(M.arm_dropped_after_armed == 0); /* R5 */
    CHECK(M.watchdog_faults == 0 || a1_wd_get_state() == A1_WD_FATAL);
}

static void boot(void)
{
    model_reset();
    CHECK(a1_wd_init_outputs() == 0);
}

static void run_ticks(unsigned n, unsigned period_us)
{
    for (unsigned i = 0; i < n; ++i) {
        model_advance_us(period_us);
        a1_wd_service();
    }
}

static void case_normal(void)
{
    boot();
    CHECK(a1_wd_get_state() == A1_WD_OUTPUTS_READY);
    CHECK(model_emio_driven(A1_EMIO_ARM) && model_emio_driven(A1_EMIO_HEARTBEAT) &&
          model_emio_driven(A1_EMIO_OWNER_FAULT) && model_emio_driven(A1_EMIO_PROVIDER));
    CHECK(!model_emio(A1_EMIO_ARM) && !model_emio(A1_EMIO_HEARTBEAT) && !model_emio(A1_EMIO_OWNER_FAULT) &&
          !model_emio(A1_EMIO_PROVIDER));
    CHECK(!a1_wd_tx_permitted());
    /* qualification still running: arming waits for bit0 inside the deadline */
    CHECK(a1_wd_arm() == 0);
    CHECK(a1_wd_get_state() == A1_WD_RUNNING);
    CHECK(M.armed && M.first_hb && !M.fault);
    CHECK(a1_wd_get_stats()->arm_low_wait_us > 0);
    CHECK(a1_wd_tx_permitted());
    run_ticks(1000, 10000); /* 10 s at the 10 ms heartbeat */
    CHECK(!M.fault && M.watchdog_faults == 0);
    CHECK(a1_wd_get_stats()->toggles == 1001);
    CHECK(a1_wd_get_stats()->max_gap_us <= 10010);
    CHECK(a1_wd_get_stats()->hist[0] == 1000);
    CHECK(a1_wd_tx_permitted());
    common_invariants();
}

static void case_jitter(void)
{
    boot();
    CHECK(a1_wd_arm() == 0);
    run_ticks(10, 10000);
    run_ticks(1, 19000); /* one late tick (ISR printf) */
    run_ticks(1, 45000); /* within 66.7 ms */
    run_ticks(10, 10000);
    const struct a1_wd_stats *s = a1_wd_get_stats();
    CHECK(!M.fault);
    CHECK(s->max_gap_us >= 45000 && s->max_gap_us < 45100);
    CHECK(s->hist[3] == 1 && s->hist[5] == 1);
    common_invariants();
}

static void case_arm_low_never(void)
{
    model_reset();
    M.force_no_arm_low = 1;
    CHECK(a1_wd_init_outputs() == 0);
    uint64_t t0 = M.now_us;
    CHECK(a1_wd_arm() != 0);
    CHECK(M.now_us - t0 >= A1_ARM_LOW_DEADLINE_US);    /* waited the full R1 deadline */
    CHECK(a1_wd_get_state() == A1_WD_FATAL);
    CHECK(a1_wd_get_stats()->fatal_reason == A1_F_ARM_LOW_TIMEOUT);
    CHECK(M.arm_ever_high == 0);                       /* R1: ARM never raised */
    CHECK(model_emio(A1_EMIO_PROVIDER) == 1);          /* emergency provider raised */
    CHECK(!a1_wd_tx_permitted());
    common_invariants();
}

static void case_fault_before_arm(void)
{
    boot();
    M.fault = 1; /* 0x200 bit4 */
    CHECK(a1_wd_arm() != 0);
    CHECK(a1_wd_get_stats()->fatal_reason == A1_F_ARM_PRECHECK);
    CHECK(M.arm_ever_high == 0);
    common_invariants();
}

static void case_local_faults_before_arm(void)
{
    boot();
    model_advance_us(5000);
    M.local_faults = 1;
    CHECK(a1_wd_arm() != 0);
    CHECK(a1_wd_get_stats()->fatal_reason == A1_F_ARM_PRECHECK);
    CHECK(M.arm_ever_high == 0);
    common_invariants();
}

static void case_fault_while_running(void)
{
    boot();
    CHECK(a1_wd_arm() == 0);
    run_ticks(20, 10000);
    uint64_t toggles = a1_wd_get_stats()->toggles;
    M.fault = 1;
    run_ticks(1, 10000);
    CHECK(a1_wd_get_state() == A1_WD_FATAL);
    CHECK(a1_wd_get_stats()->fatal_reason == A1_F_PFS_STATUS);
    CHECK(model_emio(A1_EMIO_PROVIDER) == 1);
    run_ticks(50, 10000);
    CHECK(a1_wd_get_stats()->toggles == toggles);      /* heartbeat stopped at the first fault */
    CHECK(model_emio(A1_EMIO_ARM) == 1);                /* R5: ARM never lowered */
    CHECK(model_emio_driven(A1_EMIO_ARM) && model_emio_driven(A1_EMIO_HEARTBEAT));
    CHECK(!a1_wd_tx_permitted());
    common_invariants();
}

static void case_external_fatal(void)
{
    boot();
    CHECK(a1_wd_arm() == 0);
    run_ticks(5, 10000);
    uint64_t toggles = a1_wd_get_stats()->toggles;
    a1_wd_fatal(A1_F_PFS_IRQ, 0); /* ISR / exception path */
    a1_wd_fatal(A1_F_ASSERT, 1);  /* first reason wins */
    run_ticks(20, 10000);
    CHECK(a1_wd_get_stats()->toggles == toggles);
    CHECK(a1_wd_get_stats()->fatal_reason == A1_F_PFS_IRQ);
    CHECK(model_emio(A1_EMIO_PROVIDER) == 1);
    common_invariants();
}

static void case_pause_60(void)
{
    boot();
    CHECK(a1_wd_arm() == 0);
    run_ticks(5, 10000);
    CHECK(a1_wd_pause(60) == 0);
    run_ticks(20, 10000);
    CHECK(!M.fault && a1_wd_get_state() == A1_WD_RUNNING);
    CHECK(a1_wd_get_stats()->max_gap_us >= 60000 && a1_wd_get_stats()->max_gap_us <= 70100);
    common_invariants();
}

static void case_pause_150(void)
{
    boot();
    CHECK(a1_wd_arm() == 0);
    run_ticks(5, 10000);
    CHECK(a1_wd_pause(150) == 0);
    run_ticks(20, 10000);
    CHECK(M.watchdog_faults & 0x20);                    /* model F_TIMEOUT after ~100 ms */
    CHECK(a1_wd_get_state() == A1_WD_FATAL);            /* owner saw the fault and stopped */
    CHECK(a1_wd_get_stats()->fatal_reason == A1_F_PFS_STATUS);
    common_invariants();
}

static void case_outputs_already_driven(void)
{
    model_reset();
    M.oen[A1_EMIO_BANK(A1_EMIO_ARM)] |= UINT32_C(1) << A1_EMIO_BIT(A1_EMIO_ARM); /* C1 regression */
    CHECK(a1_wd_init_outputs() != 0);
    CHECK(a1_wd_get_stats()->fatal_reason == A1_F_OUTPUTS);
    CHECK(a1_wd_arm() != 0);
    CHECK(M.arm_ever_high == 0);
    common_invariants();
}

static void case_wrong_state(void)
{
    model_reset();
    CHECK(a1_wd_arm() != 0);                 /* before outputs: refused */
    CHECK(a1_wd_get_state() == A1_WD_INIT);  /* nothing changed */
    CHECK(M.arm_ever_high == 0 && M.startup_reads == 0);
    CHECK(a1_wd_pause(50) != 0);
    CHECK(a1_wd_init_outputs() == 0);
    CHECK(a1_wd_arm() == 0);
    CHECK(a1_wd_arm() != 0);                 /* second arm refused, state unchanged */
    CHECK(a1_wd_get_state() == A1_WD_RUNNING);
    CHECK(a1_wd_pause(0) != 0 && a1_wd_pause(1001) != 0);
    common_invariants();
}

static void case_reg_guard(void)
{
    model_reset();
    CHECK(!a1_reg_access_allowed(0xB0020000u, 0) && !a1_reg_access_allowed(0xB0023FFCu, 1));
    CHECK(a1_reg_access_allowed(0xB0030000u, 0) && a1_reg_access_allowed(0xB0030200u, 0));
    CHECK(!a1_reg_access_allowed(0xB0030020u, 0) && !a1_reg_access_allowed(0xB0030100u, 0));
    CHECK(!a1_reg_access_allowed(0xB0030204u, 0) && !a1_reg_access_allowed(0xB0030000u, 1));
    CHECK(!a1_reg_access_allowed(0xFF0A004Cu, 1) && a1_reg_access_allowed(0xFF0A004Cu, 0));
    CHECK(!a1_reg_access_allowed(0xFD616010u, 1));
    CHECK(a1_reg_access_allowed(0xB000A000u, 1) && a1_reg_access_allowed(0xB00C0000u, 0));
    CHECK(!a1_reg_access_allowed(0xB0030002u, 0));
    uint32_t w = 0;
    CHECK(a1_pfs1_read_checked(0x204, &w) != 0 && M.pfs_bad_reads == 0);
    CHECK(a1_pfs1_read_checked(0x200, &w) == 0 && (w & 0xFFFFFF00u) == 0x53470100u);
    common_invariants();
}

static void case_budget(void)
{
    model_reset();
    CHECK(A1_TIMEOUT_MS == 100);
    CHECK(A1_HB_BUDGET_OK(A1_HB_WORST_MS, A1_TIMEOUT_MS));
    CHECK(A1_HB_BUDGET_OK(66, 100));
    CHECK(!A1_HB_BUDGET_OK(67, 100));   /* 2/3 boundary */
    CHECK(!A1_HB_BUDGET_OK(40, 50));    /* W-b with a 40 ms worst case fails */
    CHECK(A1_HB_BUDGET_OK(20, 50));
    CHECK(A1_WATCHDOG_TIMEOUT_CYCLES == 12500000u);
}

static const struct { const char *name; void (*fn)(void); } cases[] = {
    {"normal", case_normal}, {"jitter", case_jitter}, {"arm_low_never", case_arm_low_never},
    {"fault_before_arm", case_fault_before_arm}, {"local_faults_before_arm", case_local_faults_before_arm},
    {"fault_while_running", case_fault_while_running}, {"external_fatal", case_external_fatal},
    {"pause_60", case_pause_60}, {"pause_150", case_pause_150},
    {"outputs_already_driven", case_outputs_already_driven}, {"wrong_state", case_wrong_state},
    {"reg_guard", case_reg_guard}, {"budget", case_budget},
};

int main(int argc, char **argv)
{
    if (argc == 2 && !strcmp(argv[1], "--list")) {
        for (unsigned i = 0; i < sizeof cases / sizeof cases[0]; ++i)
            printf("%s\n", cases[i].name);
        return 0;
    }
    for (unsigned i = 0; argc == 2 && i < sizeof cases / sizeof cases[0]; ++i)
        if (!strcmp(argv[1], cases[i].name)) {
            cases[i].fn();
            printf("%s %s\n", failures ? "FAIL" : "PASS", cases[i].name);
            return failures ? 1 : 0;
        }
    fprintf(stderr, "usage: test_owner <case>|--list\n");
    return 2;
}
