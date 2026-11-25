#include "a1_platform.h"

#include <stdatomic.h>
#include "FreeRTOS.h"
#include "task.h"
#include "xil_exception.h"
#include "xil_printf.h"
#include "xpseudo_asm.h"
#include "xscugic.h"
#include "xparameters.h"
#include "bspconfig.h"

#include "a1_config.h"
#include "a1_hw.h"
#include "a1_pfs1.h"
#include "a1_wd_owner.h"
#include "ps_fpd_atb.h"

#define A1_PFS_IRQ_ID XPAR_FABRIC_HELIX_PFS1_0_PFS_IRQ_INTR
#define A1_PFS_IRQ_PRIORITY 0xA0u /* same level as the legacy ETH DMA MM2S interrupt */
#define A1_IRQ_LEVEL_HIGH 0x1u

extern XScuGic xInterruptController; /* the single GIC instance, owned by the FreeRTOS port */

static struct ps_fpd_atb g_atb;
static atomic_int g_arm_request;
static atomic_int g_arm_result;

static void halt(void)
{
    for (;;)
        ;
}

static void report_fatal(const char *what)
{
    const struct a1_wd_stats *s = a1_wd_get_stats();
    xil_printf("\r\nA1 FATAL %s reason=%u detail=0x%08x%08x state=%u\r\n", what, (unsigned)s->fatal_reason,
               (unsigned)(s->fatal_detail >> 32), (unsigned)s->fatal_detail, a1_wd_get_state());
}

/* ---- exceptions and FreeRTOS hooks: stop the heartbeat, raise EMIO 64, report, halt ---- */

static uint64_t read_esr(void)
{
#if EL3
    return mfcp(ESR_EL3);
#else
    return mfcp(ESR_EL1);
#endif
}

static uint64_t read_far(void)
{
#if EL3
    return mfcp(FAR_EL3);
#else
    return mfcp(FAR_EL1);
#endif
}

static void sync_abort(void *data)
{
    (void)data;
    uint64_t esr = read_esr(), far = read_far();
    a1_wd_fatal(A1_F_SYNC_ABORT, esr);
    report_fatal("synchronous exception");
    xil_printf("ESR=0x%08x FAR=0x%08x%08x\r\n", (unsigned)esr, (unsigned)(far >> 32), (unsigned)far);
    halt();
}

static void serror_abort(void *data)
{
    (void)data;
    uint64_t esr = read_esr();
    a1_wd_fatal(A1_F_SERROR, esr);
    report_fatal("SError");
    xil_printf("ESR=0x%08x\r\n", (unsigned)esr);
    halt();
}

void vApplicationAssert(const char *file, uint32_t line)
{
    a1_wd_fatal(A1_F_ASSERT, line);
    report_fatal("assert");
    xil_printf("%s:%u\r\n", file, (unsigned)line);
    portDISABLE_INTERRUPTS();
    halt();
}

void vApplicationStackOverflowHook(TaskHandle_t task, char *name)
{
    (void)task;
    a1_wd_fatal(A1_F_STACK, 0);
    report_fatal("stack overflow");
    xil_printf("task %s\r\n", name);
    portDISABLE_INTERRUPTS();
    halt();
}

void vApplicationMallocFailedHook(void)
{
    a1_wd_fatal(A1_F_MALLOC, 0);
    report_fatal("malloc failed");
    portDISABLE_INTERRUPTS();
    halt();
}

/* ---- FPD ATB (R10) ---- */

static int atb_idle(void *context, uint64_t deadline_us)
{
    (void)context;
    (void)deadline_us;
    return 0; /* first thing in main_thread: the application has not issued any HPM access yet */
}

static int atb_read(void *context, uint32_t address, uint64_t deadline_us, uint32_t *word)
{
    (void)context;
    (void)deadline_us;
    *word = a1_mmio_read32(address); /* FPD_SLCR: PS-local, independent of PL clocks */
    return 0;
}

static int atb_write(void *context, uint32_t address, uint32_t word, uint64_t deadline_us)
{
    (void)context;
    (void)deadline_us;
    a1_mmio_write32(address, word);
    return 0;
}

static int32_t clock_us(void *context, uint64_t *now)
{
    (void)context;
    *now = a1_now_us();
    return 0;
}

int a1_platform_early(void)
{
    Xil_ExceptionRegisterHandler(XIL_EXCEPTION_ID_SYNC_INT, (Xil_ExceptionHandler)sync_abort, 0);
    Xil_ExceptionRegisterHandler(XIL_EXCEPTION_ID_SERROR_ABORT_INT, (Xil_ExceptionHandler)serror_abort, 0);
    xil_printf("\r\nA1 firmware: WATCHDOG_TIMEOUT_CYCLES=%u (hard-coded, %u ms), heartbeat every %u ms\r\n",
               A1_WATCHDOG_TIMEOUT_CYCLES, A1_TIMEOUT_MS, A1_HB_PERIOD_MS);

    static const struct ps_fpd_atb_config cfg = {
        0, atb_idle, atb_read, atb_write, PS_FPD_ATB_HPM1, A1_ATB_MIN_LSB_HZ, A1_ATB_BUDGET_US, A1_ATB_PRESCALE};
    enum ps_fpd_atb_result r = ps_fpd_atb_start(&g_atb, &cfg, clock_us, 0, a1_now_us() + A1_ATB_BOOT_DEADLINE_US);
    if (r != PS_FPD_ATB_OK) {
        a1_wd_fatal(A1_F_ATB, r);
        report_fatal("ATB");
        xil_printf("ATB result=%u isr=0x%x address=0x%x; no PL access\r\n", (unsigned)r, (unsigned)g_atb.boot_isr,
                   (unsigned)g_atb.boot_address);
        return -1;
    }
    xil_printf("A1 ATB OK: HPM1 timeout estimate %u us\r\n", (unsigned)g_atb.estimated_timer_us);
    return 0;
}

/* ---- PFS IRQ (SPI 136, level high): a PFS fault is terminal ---- */

static void pfs_irq(void *ref)
{
    (void)ref;
    vPortDisableInterrupt(A1_PFS_IRQ_ID); /* level interrupt stays high: no storm */
    a1_wd_fatal(A1_F_PFS_IRQ, 0);        /* no PL reads on the fatal path */
}

/* ---- owner task ---- */

static void owner_task(void *arg)
{
    (void)arg;
    TickType_t last = xTaskGetTickCount();
    for (;;) {
        vTaskDelayUntil(&last, A1_HB_PERIOD_TICKS);
        if (atomic_load(&g_arm_request)) {
            int r = a1_wd_arm();
            atomic_store(&g_arm_result, r ? (int)(a1_wd_get_stats()->fatal_reason ? a1_wd_get_stats()->fatal_reason : 255) : 0);
            atomic_store(&g_arm_request, 0);
        }
        a1_wd_service();
    }
}

/* Low priority: report every 10 s while armed or after a fatal; never prints from the owner task. */
static void stats_task(void *arg)
{
    (void)arg;
    unsigned reported_fatal = 0;
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(10000));
        unsigned st = a1_wd_get_state();
        if (st == A1_WD_RUNNING)
            a1_platform_print_stats();
        else if (st == A1_WD_FATAL && !reported_fatal) {
            report_fatal("observed");
            a1_platform_print_stats();
            reported_fatal = 1;
        }
    }
}

void a1_platform_print_stats(void)
{
    const struct a1_wd_stats *s = a1_wd_get_stats();
    xil_printf("A1 wd state=%u toggles=%u max_gap_us=%u hist=%u/%u/%u/%u/%u/%u/%u su=0x%08x st=0x%x lf=0x%x pauses=%u\r\n",
               a1_wd_get_state(), (unsigned)s->toggles, (unsigned)s->max_gap_us, (unsigned)s->hist[0],
               (unsigned)s->hist[1], (unsigned)s->hist[2], (unsigned)s->hist[3], (unsigned)s->hist[4],
               (unsigned)s->hist[5], (unsigned)s->hist[6], (unsigned)s->last_startup, (unsigned)s->last_status,
               (unsigned)s->last_faults, (unsigned)s->pause_count);
}

int a1_platform_boot(void)
{
    if (a1_wd_init_outputs()) {
        report_fatal("watchdog outputs");
        return -1;
    }
    xil_printf("A1 PFS1 id=0x%08x version=0x%08x status=0x%x faults=0x%x startup=0x%08x\r\n",
               (unsigned)A1_PFS1_READ(A1_PFS1_ID), (unsigned)A1_PFS1_READ(A1_PFS1_VERSION),
               (unsigned)A1_PFS1_READ(A1_PFS1_STATUS), (unsigned)A1_PFS1_READ(A1_PFS1_LOCAL_FAULTS),
               (unsigned)A1_PFS1_READ(A1_PFS1_STARTUP));

    if (xPortInstallInterruptHandler(A1_PFS_IRQ_ID, pfs_irq, 0) != pdPASS) {
        a1_wd_fatal(A1_F_STATE, A1_PFS_IRQ_ID);
        report_fatal("PFS IRQ install");
        return -1;
    }
    XScuGic_SetPriorityTriggerType(&xInterruptController, A1_PFS_IRQ_ID, A1_PFS_IRQ_PRIORITY, A1_IRQ_LEVEL_HIGH);
    vPortEnableInterrupt(A1_PFS_IRQ_ID);

    if (xTaskCreate(owner_task, "a1_owner", A1_OWNER_TASK_STACK, 0, A1_OWNER_TASK_PRIORITY, 0) != pdPASS ||
        xTaskCreate(stats_task, "a1_stats", 1024, 0, 1, 0) != pdPASS) {
        a1_wd_fatal(A1_F_MALLOC, 1);
        report_fatal("task create");
        return -1;
    }
    xil_printf("A1 watchdog owner ready (not armed; use wdArm)\r\n");
    return 0;
}

int a1_platform_request_arm(void)
{
    if (a1_wd_get_state() != A1_WD_OUTPUTS_READY)
        return -1;
    int expected = 0;
    if (!atomic_compare_exchange_strong(&g_arm_request, &expected, 1))
        return -1;
    /* The owner task picks the request up at its next tick; arming takes at most ~102 ms. */
    for (unsigned i = 0; i < 50 && atomic_load(&g_arm_request); ++i)
        vTaskDelay(1);
    if (atomic_load(&g_arm_request))
        return -1;
    return atomic_load(&g_arm_result);
}
