#include "a1_pfs1.h"

int a1_pfs1_read_checked(uint32_t offset, uint32_t *word)
{
    if (!word || !A1_PFS1_READABLE(offset))
        return -1;
    *word = a1_mmio_read32(A1_PFS1_BASE + offset);
    return 0;
}

static int in_range(uint64_t a, uint32_t lo, uint32_t hi)
{
    return a >= lo && a < hi;
}

int a1_reg_access_allowed(uint64_t address, int is_write)
{
    if (address & 3u)
        return 0;
    if (in_range(address, A1_HPM1_BRIDGE_BASE, A1_HPM1_BRIDGE_END))
        return 0;
    if (in_range(address, A1_PFS1_BASE, A1_PFS1_END))
        return !is_write && A1_PFS1_READABLE((uint32_t)(address - A1_PFS1_BASE));
    if (is_write && (in_range(address, A1_GPIO_BASE, A1_GPIO_END) || in_range(address, A1_ATB_BASE, A1_ATB_END)))
        return 0;
    return 1;
}
