/* A1 configuration constants (results/a1_plan_001/A1_PLAN.md, R1-R12 in
 * results/stage0b_prep_001/A1_V8_PFS1_REQUIREMENTS.md).
 *
 * R4: the watchdog timeout is hard-coded. It must never be taken from the hwh, the XSA or xparameters:
 * rebuild A changed it by text replacement, and the exported hwh still shows 96 (recorded in
 * results/stage0b_bitstream_001/artifacts/HWH_WATCHDOG.json). The netlist value 12,500,000 was measured
 * on the funcsim netlist (results/pfs1_f2_netlist_rebuild_a_001).
 */
#ifndef A1_CONFIG_H
#define A1_CONFIG_H

#define A1_WATCHDOG_TIMEOUT_CYCLES 12500000u
#define A1_MONITOR_CLK_HZ 124998749u /* pl_clk1 */
#define A1_TIMEOUT_MS ((unsigned)((A1_WATCHDOG_TIMEOUT_CYCLES * 1000ull) / A1_MONITOR_CLK_HZ))

/* Heartbeat: one toggle per FreeRTOS tick (10 ms at configTICK_RATE_HZ 100) from a dedicated task. */
#define A1_HB_PERIOD_TICKS 1u
#define A1_HB_PERIOD_MS 10u
/* Design worst case (A1_PLAN.md section 2.3): period + ISR/printf blocking. */
#define A1_HB_WORST_MS 20u
/* R3: worst heartbeat gap below two thirds of the timeout (integer form). */
#define A1_HB_BUDGET_OK(worst_ms, timeout_ms) ((worst_ms) * 3u < (timeout_ms) * 2u)
_Static_assert(A1_HB_BUDGET_OK(A1_HB_WORST_MS, A1_TIMEOUT_MS), "heartbeat worst gap must stay below 2/3 of TIMEOUT");
_Static_assert(A1_HB_PERIOD_MS < A1_HB_WORST_MS, "period must be below the worst-case budget");

/* R1: deadline for 0x200 bit0 (arm_low_seen) before ARM; at least 10 ms. */
#define A1_ARM_LOW_DEADLINE_US 100000u
_Static_assert(A1_ARM_LOW_DEADLINE_US >= 10000u, "R1 deadline must be at least 10 ms");
/* After ARM / first heartbeat, the CSR shows bit1 / bit2 within a few monitor and PS cycles. */
#define A1_ARM_CONFIRM_DEADLINE_US 1000u

/* Owner task: above the legacy tasks (main_thread 2, process_cmd 1), below the timer service task (7). */
#define A1_OWNER_TASK_PRIORITY 6u
#define A1_OWNER_TASK_STACK 1024u

/* FPD ATB (D4, about 1 ms): LSBUS 99.999001 MHz, prescale 0 -> 0.66-1.31 ms (UG1085/UG1087 tick counts). */
#define A1_ATB_PRESCALE 0u
#define A1_ATB_MIN_LSB_HZ 99999001u
#define A1_ATB_BUDGET_US 2000u
#define A1_ATB_BOOT_DEADLINE_US 50000u

/* EMIO assignment in ps_pfs1_bd_mount_shared_s02 (R2, R11). */
#define A1_EMIO_ARM 31u
#define A1_EMIO_HEARTBEAT 32u
#define A1_EMIO_OWNER_FAULT 63u
#define A1_EMIO_PROVIDER 64u

#endif
