#include "a1_wd_owner.h"

#include <stdatomic.h>
#include "a1_config.h"
#include "a1_hw.h"
#include "a1_pfs1.h"
#include "ps_emergency_gpio.h"

static atomic_uint g_state = A1_WD_INIT;
static struct ps_emergency_gpio g_emergency;
static struct a1_wd_stats g_stats;
static unsigned g_hb_level;
static uint64_t g_pause_until_us;
static const uint32_t g_bounds[] = A1_HIST_BOUNDS_US;

unsigned a1_wd_get_state(void) { return atomic_load(&g_state); }
const struct a1_wd_stats *a1_wd_get_stats(void) { return &g_stats; }

/* Any context, including exceptions and ISRs: no locks, no reads, one masked store to EMIO 64 (R11). */
void a1_wd_fatal(unsigned reason, uint64_t detail)
{
    unsigned prev = atomic_exchange(&g_state, A1_WD_FATAL);
    if (prev == A1_WD_FATAL)
        return;
    g_stats.fatal_reason = reason;
    g_stats.fatal_detail = detail;
    (void)ps_emergency_gpio_request(&g_emergency);
}

static int32_t clock_us(void *context, uint64_t *now)
{
    (void)context;
    *now = a1_now_us();
    return 0;
}

/* Bank 5 has no other DIRM/OEN writer: config_gpio() leaves EMIO 64 alone (C1). */
static int bank5_exclusive(void *context, uint64_t deadline_us)
{
    (void)context;
    (void)deadline_us;
    return 0;
}

static const unsigned g_owned_pins[] = {A1_EMIO_ARM, A1_EMIO_HEARTBEAT, A1_EMIO_OWNER_FAULT};

/* Boot, single-threaded (before the command task exists). R2, R11. */
int a1_wd_init_outputs(void)
{
    if (atomic_load(&g_state) != A1_WD_INIT) {
        a1_wd_fatal(A1_F_STATE, 0);
        return -1;
    }
    for (unsigned i = 0; i < sizeof g_owned_pins / sizeof g_owned_pins[0]; ++i) {
        unsigned pin = g_owned_pins[i], bank = A1_EMIO_BANK(pin);
        uint32_t bit = UINT32_C(1) << A1_EMIO_BIT(pin);
        if (a1_mmio_read32(A1_GPIO_OEN(bank)) & bit) { /* C1 regression: someone already drives it */
            a1_wd_fatal(A1_F_OUTPUTS, pin);
            return -1;
        }
        a1_emio_write(pin, 0);                    /* low level in the latch before driving */
        a1_mmio_write32(A1_GPIO_DIRM(bank), a1_mmio_read32(A1_GPIO_DIRM(bank)) | bit);
        a1_mmio_write32(A1_GPIO_OEN(bank), a1_mmio_read32(A1_GPIO_OEN(bank)) | bit);
        if (!(a1_mmio_read32(A1_GPIO_DIRM(bank)) & bit) || !(a1_mmio_read32(A1_GPIO_OEN(bank)) & bit) ||
            (a1_mmio_read32(A1_GPIO_DATA(bank)) & bit)) {
            a1_wd_fatal(A1_F_OUTPUTS, 0x100u | pin);
            return -1;
        }
    }
    static const struct ps_emergency_gpio_config cfg = {bank5_exclusive, 0};
    if (ps_emergency_gpio_prepare(&g_emergency, &cfg, clock_us, 0, a1_now_us() + A1_ARM_LOW_DEADLINE_US)) {
        a1_wd_fatal(A1_F_EMERGENCY_PREP, 0);
        return -1;
    }
    g_hb_level = 0;
    g_stats.outputs_startup = A1_PFS1_READ(A1_PFS1_STARTUP);
    atomic_store(&g_state, A1_WD_OUTPUTS_READY);
    return 0;
}

static int startup_tag_ok(uint32_t su)
{
    return (su & A1_PFS1_STARTUP_TAG_MASK) == A1_PFS1_STARTUP_TAG;
}

static int wait_startup_bits(uint32_t bits, uint32_t deadline_us, uint32_t *su_out, uint32_t *waited_us)
{
    uint64_t start = a1_now_us(), now = start;
    uint32_t su;
    do {
        su = A1_PFS1_READ(A1_PFS1_STARTUP);
        *su_out = su;
        if (!startup_tag_ok(su) || (su & A1_SU_FAULT))
            return -1;
        if ((su & bits) == bits) {
            if (waited_us)
                *waited_us = (uint32_t)(now - start);
            return 0;
        }
        now = a1_now_us();
    } while (now - start < deadline_us);
    return 1;
}

/* R1, R2, R3, R5: runs in the owner task. Once ARM is high it is never lowered again. */
int a1_wd_arm(void)
{
    unsigned expected = A1_WD_OUTPUTS_READY;
    if (!atomic_compare_exchange_strong(&g_state, &expected, A1_WD_ARMING))
        return -1; /* wrong state: nothing touched */

    uint32_t id = A1_PFS1_READ(A1_PFS1_ID);
    uint32_t faults = A1_PFS1_READ(A1_PFS1_LOCAL_FAULTS);
    uint32_t status = A1_PFS1_READ(A1_PFS1_STATUS);
    if (id != A1_PFS1_ID_VALUE || faults || (status & (A1_PFS1_STATUS_IRQ | A1_PFS1_STATUS_LOCAL_FAULT))) {
        a1_wd_fatal(A1_F_ARM_PRECHECK, ((uint64_t)faults << 32) | status);
        return -1;
    }
    uint32_t su = 0;
    int r = wait_startup_bits(A1_SU_ARM_LOW_SEEN, A1_ARM_LOW_DEADLINE_US, &su, &g_stats.arm_low_wait_us);
    g_stats.last_startup = su;
    if (r) { /* R1: never raise ARM without arm_low_seen and with bit4 clear */
        a1_wd_fatal(r < 0 ? A1_F_ARM_PRECHECK : A1_F_ARM_LOW_TIMEOUT, su);
        return -1;
    }

    a1_emio_write(A1_EMIO_ARM, 1);
    if (wait_startup_bits(A1_SU_ARM_LOW_SEEN | A1_SU_ARMED, A1_ARM_CONFIRM_DEADLINE_US, &su, 0)) {
        g_stats.last_startup = su;
        a1_wd_fatal(A1_F_ARM_CONFIRM, su);
        return -1;
    }
    g_hb_level = 1;
    a1_emio_write(A1_EMIO_HEARTBEAT, g_hb_level); /* first heartbeat: owner_permit needs it (R3) */
    uint64_t t = a1_now_us();
    if (wait_startup_bits(A1_SU_ARM_LOW_SEEN | A1_SU_ARMED | A1_SU_FIRST_HB, A1_ARM_CONFIRM_DEADLINE_US, &su, 0)) {
        g_stats.last_startup = su;
        a1_wd_fatal(A1_F_HB_CONFIRM, su);
        return -1;
    }
    g_stats.last_startup = su;
    g_stats.last_toggle_us = t;
    g_stats.toggles = 1;
    expected = A1_WD_ARMING;
    if (!atomic_compare_exchange_strong(&g_state, &expected, A1_WD_RUNNING))
        return -1; /* a fatal arrived meanwhile */
    return 0;
}

static void record_gap(uint64_t now)
{
    uint32_t gap = (uint32_t)(now - g_stats.last_toggle_us);
    unsigned b = 0;
    while (b < A1_HIST_BUCKETS - 1 && gap > g_bounds[b])
        ++b;
    g_stats.hist[b]++;
    if (gap > g_stats.max_gap_us)
        g_stats.max_gap_us = gap;
}

/* Once per tick from the owner task. Toggles only while every check passes; the first failure is terminal. */
void a1_wd_service(void)
{
    g_stats.service_calls++;
    if (atomic_load(&g_state) != A1_WD_RUNNING)
        return;
    uint32_t status = A1_PFS1_READ(A1_PFS1_STATUS);
    uint32_t faults = A1_PFS1_READ(A1_PFS1_LOCAL_FAULTS);
    uint32_t su = A1_PFS1_READ(A1_PFS1_STARTUP);
    g_stats.last_status = status;
    g_stats.last_faults = faults;
    g_stats.last_startup = su;
    if (faults || (status & (A1_PFS1_STATUS_IRQ | A1_PFS1_STATUS_LOCAL_FAULT)) || !startup_tag_ok(su) ||
        (su & A1_SU_FAULT) || (su & (A1_SU_ARM_LOW_SEEN | A1_SU_ARMED | A1_SU_FIRST_HB)) !=
                                  (A1_SU_ARM_LOW_SEEN | A1_SU_ARMED | A1_SU_FIRST_HB)) {
        a1_wd_fatal(A1_F_PFS_STATUS, ((uint64_t)su << 32) | ((faults ? 1u : 0u) << 16) | status);
        return;
    }
    uint64_t now = a1_now_us();
    if (now < g_pause_until_us)
        return;
    if (atomic_load(&g_state) != A1_WD_RUNNING) /* re-check right before the store */
        return;
    g_hb_level ^= 1u;
    a1_emio_write(A1_EMIO_HEARTBEAT, g_hb_level);
    record_gap(now);
    g_stats.last_toggle_us = now;
    g_stats.toggles++;
}

/* R12: TX only while running, armed, first heartbeat seen and no fault. One fresh read of 0x200. */
int a1_wd_tx_permitted(void)
{
    if (atomic_load(&g_state) != A1_WD_RUNNING)
        return 0;
    uint32_t su = A1_PFS1_READ(A1_PFS1_STARTUP);
    return startup_tag_ok(su) && !(su & A1_SU_FAULT) &&
           (su & (A1_SU_ARM_LOW_SEEN | A1_SU_ARMED | A1_SU_FIRST_HB)) ==
               (A1_SU_ARM_LOW_SEEN | A1_SU_ARMED | A1_SU_FIRST_HB);
}

int a1_wd_pause(uint32_t ms)
{
    if (atomic_load(&g_state) != A1_WD_RUNNING || ms == 0 || ms > 1000u)
        return -1;
    g_stats.pause_count++;
    g_pause_until_us = a1_now_us() + (uint64_t)ms * 1000u;
    return 0;
}
