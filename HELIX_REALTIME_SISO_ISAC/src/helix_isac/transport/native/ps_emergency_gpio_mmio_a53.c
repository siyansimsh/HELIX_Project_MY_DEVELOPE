#include "ps_emergency_gpio.h"

/* The BOOT translation must map GPIO as ordered Device memory. Keep the
 * emergency store independent of any barrier that waits for an HPM access. */
uint32_t ps_emergency_gpio_read32(uint32_t address)
{
    return *(volatile const uint32_t *)(uintptr_t)address;
}

void ps_emergency_gpio_write32(uint32_t address, uint32_t word)
{
    *(volatile uint32_t *)(uintptr_t)address = word;
}
