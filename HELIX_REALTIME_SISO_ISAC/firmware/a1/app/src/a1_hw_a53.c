/* A53 implementation of the A1 MMIO/clock seam. The BSP translation table maps PS peripherals and the PL
 * window as Device memory. */
#include "a1_hw.h"
#include "xtime_l.h"

uint32_t a1_mmio_read32(uintptr_t address)
{
    return *(volatile const uint32_t *)address;
}

void a1_mmio_write32(uintptr_t address, uint32_t word)
{
    *(volatile uint32_t *)address = word;
}

/* CNTPCT_EL0 at COUNTS_PER_SECOND (timestamp clock), independent of the FreeRTOS tick. */
uint64_t a1_now_us(void)
{
    XTime t;
    XTime_GetTime(&t);
    return (uint64_t)t / (COUNTS_PER_SECOND / 1000000u);
}
