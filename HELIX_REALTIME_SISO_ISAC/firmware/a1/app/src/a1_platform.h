/* A1 platform layer (A53 + FreeRTOS): boot sequence hooks, owner task, PFS IRQ, fatal handling. */
#ifndef A1_PLATFORM_H
#define A1_PLATFORM_H

#include <stdint.h>

/* First call in main_thread, before any PL access: exception handlers, banner, FPD ATB (R10).
 * Returns 0 on success; on failure the boot stops without touching the PL. */
int a1_platform_early(void);
/* After init_drivers(), before the command task exists: watchdog outputs, PFS1 report, PFS IRQ, owner task. */
int a1_platform_boot(void);
/* Command context (process_cmd): ask the owner task to run the R1 arming sequence and wait for the result.
 * Returns 0 on success, otherwise the fatal reason or -1 for a refused request. */
int a1_platform_request_arm(void);
void a1_platform_print_stats(void);

#endif
