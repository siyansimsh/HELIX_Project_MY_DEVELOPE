/* QEMU smoke backend (A1_PLAN.md Q1): replaces a1_hw_a53.c and ps_emergency_gpio_mmio_a53.c.
 * The PL does not exist in QEMU, so PFS1, the PS GPIO pins used by A1 and the FPD ATB registers are served by a
 * RAM model with the same behaviour as tests/host/model.c; time comes from the real CNTPCT_EL0. */
#include <stdint.h>
#include "xtime_l.h"
#include "a1_hw.h"
#include "a1_config.h"
#include "ps_emergency_gpio.h"
#include "ps_fpd_atb.h"
#include "a1_sim.h"

struct a1_sim A1S;
static uint32_t data[6], dirm[6], oen[6];
static uint32_t atb[64];
static int atb_init_done;

uint64_t a1_now_us(void)
{
    XTime t;
    XTime_GetTime(&t);
    return (uint64_t)t / (COUNTS_PER_SECOND / 1000000u);
}

static unsigned pin(unsigned e) { return (data[A1_EMIO_BANK(e)] >> A1_EMIO_BIT(e)) & 1u; }
static int driven(unsigned e)
{
    uint32_t b = UINT32_C(1) << A1_EMIO_BIT(e);
    return (dirm[A1_EMIO_BANK(e)] & b) && (oen[A1_EMIO_BANK(e)] & b);
}

static void eval(void)
{
    uint64_t now = a1_now_us();
    unsigned arm = pin(A1_EMIO_ARM), hb = pin(A1_EMIO_HEARTBEAT);
    int outputs = driven(A1_EMIO_ARM) && driven(A1_EMIO_HEARTBEAT) && driven(A1_EMIO_OWNER_FAULT) &&
                  driven(A1_EMIO_PROVIDER);
    if (pin(A1_EMIO_PROVIDER)) { A1S.emio64_high = 1; A1S.fault = 1; }
    if (A1S.inject_fault) A1S.fault = 1;
    if (!A1S.arm_low_seen && outputs && !arm && now >= A1S.qual_done_us) A1S.arm_low_seen = 1;
    if (!A1S.armed && arm) {
        if (!A1S.arm_low_seen) { A1S.fault = 1; A1S.wd_faults |= 0x08; }
        else { A1S.armed = 1; A1S.last_hb_us = now; A1S.hb_level = hb; }
    }
    if (A1S.armed) {
        if (!arm) { A1S.fault = 1; A1S.wd_faults |= 0x10; }
        if (hb != A1S.hb_level) {
            A1S.hb_level = hb; A1S.hb_count++; A1S.last_hb_us = now;
            if (!A1S.fault) A1S.first_hb = 1;
        } else if (now - A1S.last_hb_us > 100001u) { A1S.fault = 1; A1S.wd_faults |= 0x20; }
    }
}

static uint32_t pfs(uint32_t off)
{
    eval();
    switch (off) {
    case 0x000: return 0x31534650u;
    case 0x004: return 0x00010000u;
    case 0x008: return A1S.fault ? 2u : 0u;
    case 0x00C: return 0;
    case 0x01C: return 14;
    case 0x200:
        return 0x53470120u | (A1S.arm_low_seen ? 1u : 0u) | (A1S.armed ? 2u : 0u) |
               (A1S.first_hb && !A1S.fault ? 4u : 0u) | ((A1S.hb_count & 1u) ? 8u : 0u) | (A1S.fault ? 0x10u : 0u);
    case 0x010: case 0x014: case 0x018: return 0;
    default: A1S.bad_reads++; A1S.fault = 1; return 0;
    }
}

static void atb_reset(void)
{
    if (atb_init_done) return;
    atb_init_done = 1;
    atb[(PS_FPD_ATB_IMR - A1_ATB_BASE) / 4] = PS_FPD_ATB_PORTS; /* reset: all masked */
}

uint32_t a1_mmio_read32(uintptr_t a)
{
    if (a >= A1_PFS1_BASE && a < A1_PFS1_END) return pfs((uint32_t)(a - A1_PFS1_BASE));
    if (a >= A1_ATB_BASE && a < A1_ATB_END) { atb_reset(); return atb[(a - A1_ATB_BASE) / 4]; }
    for (unsigned b = 0; b < 6; ++b) {
        if (a == A1_GPIO_DATA(b) || a == A1_GPIO_DATA_RO(b)) return data[b];
        if (a == A1_GPIO_DIRM(b)) return dirm[b];
        if (a == A1_GPIO_OEN(b)) return oen[b];
    }
    A1S.other_accesses++;
    return 0;
}

void a1_mmio_write32(uintptr_t a, uint32_t w)
{
    if (a >= A1_PFS1_BASE && a < A1_PFS1_END) { A1S.pfs_writes++; return; }
    if (a >= A1_ATB_BASE && a < A1_ATB_END) {
        atb_reset();
        uint32_t off = (uint32_t)(a - A1_ATB_BASE);
        if (a == PS_FPD_ATB_IER) atb[(PS_FPD_ATB_IMR - A1_ATB_BASE) / 4] &= ~w; /* IER clears mask bits */
        else atb[off / 4] = w;
        return;
    }
    for (unsigned b = 0; b < 6; ++b) {
        if (a == A1_GPIO_MASK_DATA_LSW(b) || a == A1_GPIO_MASK_DATA_MSW(b)) {
            unsigned sh = (a == A1_GPIO_MASK_DATA_MSW(b)) ? 16u : 0u;
            uint32_t keep = w >> 16, val = w & 0xFFFFu, cur = (data[b] >> sh) & 0xFFFFu;
            data[b] = (data[b] & ~(UINT32_C(0xFFFF) << sh)) | (((cur & keep) | (val & ~keep)) << sh);
            eval();
            return;
        }
        if (a == A1_GPIO_DATA(b)) { data[b] = w; eval(); return; }
        if (a == A1_GPIO_DIRM(b)) { dirm[b] = w; eval(); return; }
        if (a == A1_GPIO_OEN(b)) { oen[b] = w; eval(); return; }
    }
    A1S.other_accesses++;
}

uint32_t ps_emergency_gpio_read32(uint32_t address) { return a1_mmio_read32(address); }
void ps_emergency_gpio_write32(uint32_t address, uint32_t word) { a1_mmio_write32(address, word); }
