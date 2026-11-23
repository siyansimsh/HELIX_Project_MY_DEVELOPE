#include "ps_hpm1_pfs1.h"

int ps_hpm1_bind(struct ps_hpm1 *bus, const struct ps_hpm1_config *config)
{
    if (!bus || bus->view.phase != PS_HPM1_UNBOUND || !config ||
        !config->clock_us || !config->lease_live || !config->check_atb ||
        !config->fault_window_us || config->fault_window_us >= 25000u)
        return -1;
    bus->config = *config;
    bus->view.phase = PS_HPM1_IDLE;
    return 0;
}

static int reject(struct ps_hpm1 *bus, enum ps_hpm1_error error)
{
    bus->view.phase = PS_HPM1_CLOSED;
    if (bus->view.first_error == PS_HPM1_OK)
        bus->view.first_error = error;
    return -1;
}

static int admitted(struct ps_hpm1 *bus, uint64_t deadline)
{
    uint64_t now;
    if (!bus->config.lease_live(bus->config.context))
        return reject(bus, PS_HPM1_LEASE);
    if (bus->config.clock_us(bus->config.context, &now) || now < bus->last_us)
        return reject(bus, PS_HPM1_CLOCK);
    bus->last_us = now;
    return now < deadline ? 0 : reject(bus, PS_HPM1_DEADLINE);
}

static int verify_atb(struct ps_hpm1 *bus, uint64_t deadline)
{
    if (bus->config.check_atb(bus->config.context, deadline))
        return reject(bus, PS_HPM1_ATB);
    return admitted(bus, deadline);
}

static bool register_allowed(uint64_t address, bool write, uint32_t value)
{
    if (address < PS_HPM1_PFS1_BASE || address > PS_HPM1_PFS1_HIGH || (address & 3u))
        return false;
    uint64_t offset = address - PS_HPM1_PFS1_BASE;
    if (write)
        return (offset == 32u && value == 1u) || offset == 40u || offset == 44u;
    return offset <= 28u || (offset >= 0x100u && offset < 0x138u) || offset == 0x200u;
}

static int transfer(struct ps_hpm1 *bus, uint64_t address, bool write, uint32_t *word,
                    uint64_t deadline, uint8_t *completion)
{
    if (completion)
        *completion = UINT8_MAX;
    if (!bus || (bus->view.phase != PS_HPM1_IDLE && bus->view.phase != PS_HPM1_COMPLETED))
        return -1;
    if (!word || !completion || !register_allowed(address, write, write ? *word : 0u))
        return reject(bus, PS_HPM1_ARGUMENT);
    if (admitted(bus, deadline) || verify_atb(bus, deadline))
        return -1;
    if (deadline - bus->last_us <= bus->config.fault_window_us)
        return reject(bus, PS_HPM1_HEADROOM);

    bus->view.address = (uint32_t)address;
    bus->view.kind_write = write;
    bus->view.began_us = bus->last_us;
    bus->view.finished_us = 0;
    bus->view.deadline_us = deadline;
    ++bus->view.admitted;
    bus->view.phase = PS_HPM1_IN_FLIGHT;

    uint32_t actual = 0;
    if (write)
        ps_hpm1_store32((uint32_t)address, *word);
    else
        actual = ps_hpm1_load32((uint32_t)address);

    if (admitted(bus, deadline) || verify_atb(bus, deadline))
        return -1;
    if (!write)
        *word = actual;
    bus->view.finished_us = bus->last_us;
    ++bus->view.completed;
    bus->view.phase = PS_HPM1_COMPLETED;
    *completion = PS_HPM1_CPU_COMPLETED;
    return 0;
}

int ps_hpm1_read(void *context, uint64_t address, uint64_t deadline, uint32_t *word, uint8_t *completion)
{
    return transfer(context, address, false, word, deadline, completion);
}

int ps_hpm1_write(void *context, uint64_t address, uint32_t word, uint64_t deadline, uint8_t *completion)
{
    return transfer(context, address, true, &word, deadline, completion);
}
