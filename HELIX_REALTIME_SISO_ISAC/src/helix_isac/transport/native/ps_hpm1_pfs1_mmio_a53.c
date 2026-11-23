#include "ps_hpm1_pfs1.h"

uint32_t ps_hpm1_load32(uint32_t address)
{
    return *(volatile const uint32_t *)(uintptr_t)address;
}

void ps_hpm1_store32(uint32_t address, uint32_t word)
{
    *(volatile uint32_t *)(uintptr_t)address = word;
    /* Keep an outstanding write inside the recorded transaction. An
     * exception is terminal. Completion does not give software BRESP. */
    __asm__ volatile("dsb sy" ::: "memory");
}

int ps_fpd_atb_read_local(void *context, uint32_t address, uint64_t deadline, uint32_t *word)
{
    (void)context;
    if (!deadline || !word)
        return -1;
    switch (address) {
    case PS_FPD_ATB_ISR: case PS_FPD_ATB_IMR: case PS_FPD_ATB_CMD_STORE:
    case PS_FPD_ATB_RESP_EN: case PS_FPD_ATB_RESP_TYPE: case PS_FPD_ATB_PRESCALE:
        *word = *(volatile const uint32_t *)(uintptr_t)address;
        return 0;
    default:
        return -1;
    }
}

int ps_fpd_atb_write_local(void *context, uint32_t address, uint32_t word, uint64_t deadline)
{
    (void)context;
    if (!deadline)
        return -1;
    switch (address) {
    case PS_FPD_ATB_IER: case PS_FPD_ATB_CMD_STORE: case PS_FPD_ATB_RESP_EN:
    case PS_FPD_ATB_RESP_TYPE: case PS_FPD_ATB_PRESCALE:
        *(volatile uint32_t *)(uintptr_t)address = word;
        return 0;
    default:
        return -1;
    }
}
