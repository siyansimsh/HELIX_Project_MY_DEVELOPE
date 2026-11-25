#include "model.h"

#include <string.h>
#include "a1_hw.h"
#include "a1_config.h"
#include "ps_emergency_gpio.h"

struct model M;

void model_reset(void)
{
    memset(&M, 0, sizeof M);
    M.now_us = 1000;
    M.qual_done_us = 2100; /* ~2.1 ms monitor qualification (F2) */
}

static unsigned bank_of(unsigned e) { return A1_EMIO_BANK(e); }
static uint32_t bit_of(unsigned e) { return UINT32_C(1) << A1_EMIO_BIT(e); }

unsigned model_emio(unsigned e) { return (M.data[bank_of(e)] & bit_of(e)) ? 1u : 0u; }
int model_emio_driven(unsigned e)
{
    return (M.dirm[bank_of(e)] & bit_of(e)) && (M.oen[bank_of(e)] & bit_of(e));
}

static int outputs_enabled(void)
{
    return model_emio_driven(A1_EMIO_ARM) && model_emio_driven(A1_EMIO_HEARTBEAT) &&
           model_emio_driven(A1_EMIO_OWNER_FAULT) && model_emio_driven(A1_EMIO_PROVIDER);
}

/* Behavioural watchdog, evaluated on every access and clock step. */
static void watchdog_eval(void)
{
    unsigned arm = model_emio(A1_EMIO_ARM), hb = model_emio(A1_EMIO_HEARTBEAT);
    if (model_emio(A1_EMIO_PROVIDER)) {
        M.emio64_high = 1;
        M.fault = 1;
    }
    if (arm)
        M.arm_ever_high = 1;
    if (!M.arm_low_seen && !M.force_no_arm_low && M.now_us >= M.qual_done_us && outputs_enabled() && !arm)
        M.arm_low_seen = 1;
    if (!M.armed && arm) {
        if (!M.arm_low_seen) {
            M.watchdog_faults |= 0x08; /* F_STALE_ARM */
            M.fault = 1;
        } else {
            M.armed = 1;
            M.last_hb_us = M.now_us;
            M.hb_level = hb;
        }
    }
    if (M.armed) {
        if (!arm) {
            M.arm_dropped_after_armed = 1;
            M.watchdog_faults |= 0x10; /* F_ARM_DROP */
            M.fault = 1;
        }
        if (!outputs_enabled()) {
            M.fault = 1;
        }
        if (hb != M.hb_level) {
            M.hb_level = hb;
            M.hb_count++;
            M.last_hb_us = M.now_us;
            if (!M.fault)
                M.first_hb = 1;
        } else if (M.now_us - M.last_hb_us > A1_TEST_TIMEOUT_US) {
            M.watchdog_faults |= 0x20; /* F_TIMEOUT */
            M.fault = 1;
        }
    }
}

void model_advance_us(uint64_t us)
{
    /* step in 1 ms increments so the timeout is evaluated with ms resolution */
    while (us) {
        uint64_t s = us > 1000 ? 1000 : us;
        M.now_us += s;
        us -= s;
        watchdog_eval();
    }
}

uint64_t a1_now_us(void)
{
    M.now_us += 1; /* every observation of time costs 1 us, so polling loops terminate */
    watchdog_eval();
    return M.now_us;
}

static uint32_t pfs_read(uint32_t off)
{
    M.now_us += 1;
    watchdog_eval();
    switch (off) {
    case 0x000: return 0x31534650u;
    case 0x004: return 0x00010000u;
    case 0x008: return (M.fault ? 0x2u : 0u) | (M.local_faults ? 0x8u : 0u);
    case 0x00C: return M.local_faults;
    case 0x010: case 0x014: case 0x018: return 0;
    case 0x01C: return 14;
    case 0x200:
        M.startup_reads++;
        return 0x53470100u | 0x20u | (M.arm_low_seen ? 1u : 0u) | (M.armed ? 2u : 0u) |
               (M.first_hb && !M.fault ? 4u : 0u) | ((M.hb_count & 1u) ? 8u : 0u) | (M.fault ? 0x10u : 0u);
    default:
        M.pfs_bad_reads++; /* SLVERR + sticky local fault on hardware */
        M.local_faults |= 2;
        M.fault = 1;
        return 0;
    }
}

uint32_t a1_mmio_read32(uintptr_t a)
{
    if (a >= A1_PFS1_BASE && a < A1_PFS1_END)
        return pfs_read((uint32_t)(a - A1_PFS1_BASE));
    if (a >= A1_HPM1_BRIDGE_BASE && a < A1_HPM1_BRIDGE_END) {
        M.hpm1_accesses++;
        return 0;
    }
    for (unsigned b = 0; b < 6; ++b) {
        if (a == A1_GPIO_DATA(b) || a == A1_GPIO_DATA_RO(b)) return M.data[b];
        if (a == A1_GPIO_DIRM(b)) return M.dirm[b];
        if (a == A1_GPIO_OEN(b)) return M.oen[b];
    }
    M.other_accesses++;
    return 0;
}

void a1_mmio_write32(uintptr_t a, uint32_t w)
{
    if (a >= A1_PFS1_BASE && a < A1_PFS1_END) {
        M.pfs_writes++;
        return;
    }
    if (a >= A1_HPM1_BRIDGE_BASE && a < A1_HPM1_BRIDGE_END) {
        M.hpm1_accesses++;
        return;
    }
    for (unsigned b = 0; b < 6; ++b) {
        if (a == A1_GPIO_MASK_DATA_LSW(b) || a == A1_GPIO_MASK_DATA_MSW(b)) {
            unsigned shift = (a == A1_GPIO_MASK_DATA_MSW(b)) ? 16u : 0u;
            uint32_t keep = (w >> 16) & 0xFFFFu, val = w & 0xFFFFu;
            uint32_t cur = (M.data[b] >> shift) & 0xFFFFu;
            uint32_t nxt = (cur & keep) | (val & ~keep);
            M.data[b] = (M.data[b] & ~(UINT32_C(0xFFFF) << shift)) | (nxt << shift);
            watchdog_eval();
            return;
        }
        if (a == A1_GPIO_DATA(b)) { M.data[b] = w; watchdog_eval(); return; }
        if (a == A1_GPIO_DIRM(b)) { M.dirm[b] = w; watchdog_eval(); return; }
        if (a == A1_GPIO_OEN(b)) { M.oen[b] = w; watchdog_eval(); return; }
    }
    M.other_accesses++;
}

/* ps_emergency_gpio (main-line component, read-only) uses its own MMIO seam. */
uint32_t ps_emergency_gpio_read32(uint32_t address) { return a1_mmio_read32(address); }
void ps_emergency_gpio_write32(uint32_t address, uint32_t word) { a1_mmio_write32(address, word); }
