/* QEMU smoke test for A1 (A1_PLAN.md Q1). Runs the real A1 platform layer (exceptions, ATB, owner task, PFS IRQ
 * install) on the real FreeRTOS port, GIC and TTC tick of the QEMU ZynqMP model, with the PL replaced by a model.
 *
 * Build variants:
 *   default             legacy DMA interrupt setup done the A1 way (shared FreeRTOS GIC instance)
 *   A1_SIM_LEGACY_GIC   negative control: a second XScuGic instance initialised like the original
 *                       udp_dma_driver.c, to check whether the FreeRTOS tick survives it
 *
 * The command task busy-polls at priority 1 like the legacy process_cmd task, so the owner task (priority 6)
 * has to preempt it. Results are printed as "A1_SIM ..." lines and a final "A1_SIM_RESULT PASS|FAIL".
 *
 * Verdicts are clock independent (QEMU does not calibrate the TTC tick against CNTPCT): the tick must advance,
 * and over the same window the heartbeat toggles must equal the ticks (+-1 at the window edges). Durations
 * measured with a1_now_us() are printed for reference only. */
#include "FreeRTOS.h"
#include "task.h"
#include "xil_printf.h"
#include "xscugic.h"
#include "xparameters.h"

#include "a1_config.h"
#include "a1_hw.h"
#include "a1_platform.h"
#include "a1_wd_owner.h"
#include "a1_sim.h"

extern XScuGic xInterruptController;
#ifndef A1_SIM_LEGACY_GIC
static int fails;
#endif
#define EXPECT(c) do { if (!(c)) { xil_printf("A1_SIM FAIL line %d: %s\r\n", __LINE__, #c); fails++; } } while (0)

static void stub_isr(void *ref) { (void)ref; }

static void busy_ms(uint32_t ms)
{
    uint64_t end = a1_now_us() + (uint64_t)ms * 1000u;
    while (a1_now_us() < end)
        ;
}

static uint32_t ticks_during_busy(uint32_t ms)
{
    TickType_t t0 = xTaskGetTickCount();
    busy_ms(ms);
    return (uint32_t)(xTaskGetTickCount() - t0);
}

/* The interrupt part of the legacy udp_dma_driver init: ETH DMA MM2S 121 (prio 0xA0) and S2MM 122 (prio 0x00). */
static void legacy_dma_interrupts(void)
{
#ifdef A1_SIM_LEGACY_GIC
    static XScuGic second;
    XScuGic_Config *cfg = XScuGic_LookupConfig(XPAR_SCUGIC_SINGLE_DEVICE_ID);
    XScuGic_CfgInitialize(&second, cfg, cfg->CpuBaseAddress);
    XScuGic *gic = &second;
    xil_printf("A1_SIM variant=LEGACY_GIC (second XScuGic_CfgInitialize)\r\n");
#else
    XScuGic *gic = &xInterruptController;
    xil_printf("A1_SIM variant=A1_SHARED_GIC\r\n");
#endif
    XScuGic_SetPriorityTriggerType(gic, 121, 0xA0, 0x3);
    XScuGic_SetPriorityTriggerType(gic, 122, 0x00, 0x3);
    XScuGic_Connect(gic, 121, stub_isr, 0);
    XScuGic_Connect(gic, 122, stub_isr, 0);
    XScuGic_Enable(gic, 121);
    XScuGic_Enable(gic, 122);
}

static void cmd_task(void *arg)
{
    (void)arg;
    uint32_t ticks = ticks_during_busy(500);
    xil_printf("A1_SIM ticks_in_500ms_after_dma_irq_setup=%u\r\n", (unsigned)ticks);
#ifdef A1_SIM_LEGACY_GIC
    xil_printf("A1_SIM_RESULT %s legacy_gic_tick_stopped=%u\r\n", ticks == 0 ? "PASS" : "FAIL", ticks == 0);
    for (;;)
        ;
#else
    EXPECT(ticks > 0);
    EXPECT(a1_wd_get_state() == A1_WD_OUTPUTS_READY);
    EXPECT(!a1_wd_tx_permitted());

    int r = a1_platform_request_arm();
    xil_printf("A1_SIM arm=%d state=%u arm_low_wait_us=%u\r\n", r, a1_wd_get_state(),
               (unsigned)a1_wd_get_stats()->arm_low_wait_us);
    EXPECT(r == 0 && a1_wd_get_state() == A1_WD_RUNNING && a1_wd_tx_permitted());

    const struct a1_wd_stats *s = a1_wd_get_stats();
    uint64_t toggles0 = s->toggles;
    TickType_t tick0 = xTaskGetTickCount();
    busy_ms(3000); /* busy like process_cmd: the owner task must preempt */
    uint64_t toggles = s->toggles - toggles0;
    uint32_t window_ticks = (uint32_t)(xTaskGetTickCount() - tick0);
    a1_platform_print_stats();
    xil_printf("A1_SIM window_ticks=%u toggles=%u (reference only: max_gap_us=%u by a1_now_us) model_hb=%u model_faults=0x%x\r\n",
               (unsigned)window_ticks, (unsigned)toggles, (unsigned)s->max_gap_us, A1S.hb_count, A1S.wd_faults);
    EXPECT(window_ticks > 0);
    EXPECT(toggles + 1 >= window_ticks && toggles <= (uint64_t)window_ticks + 1);
    EXPECT(!A1S.fault && A1S.wd_faults == 0);

    A1S.inject_fault = 1; /* PFS fault: heartbeat must stop, EMIO 64 must rise */
    busy_ms(200);
    uint64_t frozen = s->toggles;
    busy_ms(200);
    xil_printf("A1_SIM after_fault state=%u reason=%u emio64=%u toggles_delta=%u\r\n", a1_wd_get_state(),
               (unsigned)s->fatal_reason, A1S.emio64_high, (unsigned)(s->toggles - frozen));
    EXPECT(a1_wd_get_state() == A1_WD_FATAL && s->fatal_reason == A1_F_PFS_STATUS);
    EXPECT(A1S.emio64_high && s->toggles == frozen && !a1_wd_tx_permitted());
    EXPECT(A1S.bad_reads == 0 && A1S.pfs_writes == 0 && A1S.other_accesses == 0);
    xil_printf("A1_SIM_RESULT %s fails=%d\r\n", fails ? "FAIL" : "PASS", fails);
    for (;;)
        vTaskDelay(100);
#endif
}

static void sim_main_thread(void *arg)
{
    (void)arg;
    xil_printf("A1_SIM start\r\n");
    A1S.qual_done_us = a1_now_us() + 2100u;
    if (a1_platform_early()) {
        xil_printf("A1_SIM_RESULT FAIL early\r\n");
        vTaskSuspend(NULL);
    }
    legacy_dma_interrupts(); /* where init_drivers() would set up the ETH DMA interrupts */
    if (a1_platform_boot()) {
        xil_printf("A1_SIM_RESULT FAIL boot\r\n");
        vTaskSuspend(NULL);
    }
    xTaskCreate(cmd_task, "sim_cmd", 1024, 0, 1, 0);
    vTaskDelete(NULL);
}

int main(void)
{
    xTaskCreate(sim_main_thread, "main_thread", 1024, 0, 2, 0);
    vTaskStartScheduler();
    for (;;)
        ;
}
