/* A1 UDP commands. Each command answers with exactly one 32-bit word through sendUDPcmd(). */
#include "cmd_parser.h"
#include "udp_driver.h"
#include "xil_printf.h"

#include "a1_config.h"
#include "a1_platform.h"
#include "a1_wd_owner.h"

/* wdArm: run the R1 arming sequence in the owner task. Reply 0 = running, otherwise an a1_fatal_reason
 * (or 0xFFFFFFFF when refused in the current state without touching the hardware). */
int a1_cmd_wdArm(convData_t *args)
{
    (void)args;
    int r = a1_platform_request_arm();
    xil_printf("A1 wdArm -> %d (state %u)\r\n", r, a1_wd_get_state());
    sendUDPcmd(r < 0 ? 0xFFFFFFFFu : (u32)r);
    return SUCCESS;
}

/* wdStat <index>: one statistic per call; the full set is printed on the UART. */
int a1_cmd_wdStat(convData_t *args)
{
    const struct a1_wd_stats *s = a1_wd_get_stats();
    u32 idx = args[0].u, v;
    switch (idx) {
    case 0: v = a1_wd_get_state(); break;
    case 1: v = s->max_gap_us; break;
    case 2: v = (u32)s->toggles; break;
    case 3: v = s->last_startup; break;
    case 4: v = s->last_faults; break;
    case 5: v = s->fatal_reason; break;
    case 6: case 7: case 8: case 9: case 10: case 11: case 12: v = s->hist[idx - 6]; break;
    case 13: v = s->arm_low_wait_us; break;
    case 14: v = s->pause_count; break;
    case 15: v = s->last_status; break;
    case 16: v = (u32)s->fatal_detail; break;
    case 17: v = A1_WATCHDOG_TIMEOUT_CYCLES; break;
    case 18: v = s->outputs_startup; break;
    default: v = 0xFFFFFFFFu; break;
    }
    a1_platform_print_stats();
    sendUDPcmd(v);
    return SUCCESS;
}

#ifdef A1_TEST_COMMANDS
/* wdPauseTest <ms>: test build only (A1_PLAN.md 4.2 step 8). Pauses heartbeat toggles; >100 ms trips F_TIMEOUT. */
int a1_cmd_wdPauseTest(convData_t *args)
{
    int r = a1_wd_pause(args[0].u);
    xil_printf("A1 wdPauseTest %u ms -> %d\r\n", (unsigned)args[0].u, r);
    sendUDPcmd(r ? 0xFFFFFFFFu : 0u);
    return SUCCESS;
}
#endif
