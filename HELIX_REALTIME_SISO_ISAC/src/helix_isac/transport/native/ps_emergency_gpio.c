#include "ps_emergency_gpio.h"

_Static_assert(ATOMIC_INT_LOCK_FREE == 2, "fatal GPIO state must be lock free");

struct boot_gpio_access {
    const struct ps_emergency_gpio_config *config;
    ps_emergency_gpio_clock clock;
    void *clock_context;
    uint64_t deadline, last_us;
};

static int admitted(struct boot_gpio_access *access)
{
    uint64_t now;
    if (access->clock(access->clock_context, &now) || now < access->last_us ||
        now >= access->deadline)
        return 0;
    access->last_us = now;
    if (access->config->boot_exclusive(access->config->context, access->deadline) ||
        access->clock(access->clock_context, &now) || now < access->last_us ||
        now >= access->deadline)
        return 0;
    access->last_us = now;
    return 1;
}

static int boot_read(struct boot_gpio_access *access, uint32_t address, uint32_t *word)
{
    if (!admitted(access))
        return -1;
    *word = ps_emergency_gpio_read32(address);
    return 0;
}

static int boot_write(struct boot_gpio_access *access, uint32_t address, uint32_t word)
{
    if (!admitted(access))
        return -1;
    ps_emergency_gpio_write32(address, word);
    return 0;
}

static int configure(struct boot_gpio_access *access)
{
    uint32_t old_enable, direction, value;
    if (boot_read(access, PS_EMERGENCY_GPIO_OUTEN, &old_enable) || (old_enable & 1u))
        return -1;

    /* Put a low level in the output latch before driving the provider pin. */
    if (boot_write(access, PS_EMERGENCY_GPIO_MASK_DATA, PS_EMERGENCY_GPIO_LOW) ||
        boot_read(access, PS_EMERGENCY_GPIO_DATA, &value) || (value & 1u) ||
        boot_read(access, PS_EMERGENCY_GPIO_DIRM, &direction))
        return -1;

    direction |= 1u;
    if (boot_write(access, PS_EMERGENCY_GPIO_DIRM, direction) ||
        boot_read(access, PS_EMERGENCY_GPIO_DIRM, &value) || value != direction)
        return -1;

    uint32_t enable = old_enable | 1u;
    if (boot_write(access, PS_EMERGENCY_GPIO_OUTEN, enable) ||
        boot_read(access, PS_EMERGENCY_GPIO_OUTEN, &value) || value != enable ||
        !admitted(access))
        return -1;
    return 0;
}

int ps_emergency_gpio_prepare(struct ps_emergency_gpio *fence,
                              const struct ps_emergency_gpio_config *config,
                              ps_emergency_gpio_clock clock, void *context, uint64_t deadline)
{
    unsigned int phase = PS_EMERGENCY_GPIO_NEW;
    if (!fence || !atomic_compare_exchange_strong_explicit(&fence->phase, &phase,
            PS_EMERGENCY_GPIO_PREPARING, memory_order_acq_rel, memory_order_acquire))
        return -1;
    struct boot_gpio_access access = {config, clock, context, deadline, 0};
    int error = (!config || !config->boot_exclusive || !clock) ? -1 : configure(&access);
    atomic_store_explicit(&fence->phase,
        error ? PS_EMERGENCY_GPIO_FAILED : PS_EMERGENCY_GPIO_READY, memory_order_release);
    return error;
}

int32_t ps_emergency_gpio_request(struct ps_emergency_gpio *fence)
{
    if (!fence)
        return PS_EMERGENCY_GPIO_UNAVAILABLE;
    unsigned int phase = PS_EMERGENCY_GPIO_READY;
    if (!atomic_compare_exchange_strong_explicit(&fence->phase, &phase,
            PS_EMERGENCY_GPIO_ATTEMPTING, memory_order_acq_rel, memory_order_acquire))
        return phase == PS_EMERGENCY_GPIO_ATTEMPTING || phase == PS_EMERGENCY_GPIO_RETURNED ?
               PS_EMERGENCY_GPIO_ALREADY_REQUESTED : PS_EMERGENCY_GPIO_UNAVAILABLE;

    ps_emergency_gpio_write32(PS_EMERGENCY_GPIO_MASK_DATA, PS_EMERGENCY_GPIO_HIGH);
    atomic_store_explicit(&fence->phase, PS_EMERGENCY_GPIO_RETURNED, memory_order_release);
    return PS_EMERGENCY_GPIO_STORE_RETURNED;
}
