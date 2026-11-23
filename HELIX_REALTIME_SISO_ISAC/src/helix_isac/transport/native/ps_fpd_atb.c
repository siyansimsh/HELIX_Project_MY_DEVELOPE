#include "ps_fpd_atb.h"

struct atb_access {
    struct ps_fpd_atb *state;
    const struct ps_fpd_atb_config *config;
    ps_fpd_atb_clock clock;
    void *clock_context;
    uint64_t deadline;
};

static enum ps_fpd_atb_result check_time(const struct atb_access *access)
{
    uint64_t now;
    if (access->clock(access->clock_context, &now) || now < access->state->last_us)
        return PS_FPD_ATB_CLOCK;
    access->state->last_us = now;
    return now < access->deadline ? PS_FPD_ATB_OK : PS_FPD_ATB_BUDGET;
}

static enum ps_fpd_atb_result boot_access(const struct atb_access *access,
                                         uint32_t address, uint32_t *word, int write)
{
    const struct ps_fpd_atb_config *config = access->config;
    access->state->boot_address = address;
    enum ps_fpd_atb_result result = check_time(access);
    if (result)
        return result;
    if (config->boot_idle_held(config->context, access->deadline))
        return PS_FPD_ATB_LEASE;
    result = check_time(access);
    if (result)
        return result;

    int error = write ? config->write(config->context, address, *word, access->deadline) :
                        config->read(config->context, address, access->deadline, word);
    result = check_time(access);
    return error ? PS_FPD_ATB_IO : result;
}

static enum ps_fpd_atb_result verify(const struct atb_access *access,
                                     uint32_t address, uint32_t expected)
{
    uint32_t actual = 0;
    enum ps_fpd_atb_result result = boot_access(access, address, &actual, 0);
    if (result)
        return result;
    return actual == expected ? PS_FPD_ATB_OK : PS_FPD_ATB_READBACK;
}

static enum ps_fpd_atb_result configure(const struct atb_access *access)
{
    const struct ps_fpd_atb_config *config = access->config;
    struct ps_fpd_atb *state = access->state;
    uint32_t ports = config->active_ports;
    uint32_t old_prescale, old_irq_mask, old_responses, old_response_type;
    enum ps_fpd_atb_result result;

    result = boot_access(access, PS_FPD_ATB_ISR, &state->boot_isr, 0);
    if (result)
        return result;
    if (state->boot_isr)
        return PS_FPD_ATB_PENDING;
    if ((result = boot_access(access, PS_FPD_ATB_PRESCALE, &old_prescale, 0)) ||
        (result = boot_access(access, PS_FPD_ATB_IMR, &old_irq_mask, 0)) ||
        (result = boot_access(access, PS_FPD_ATB_RESP_EN, &old_responses, 0)) ||
        (result = boot_access(access, PS_FPD_ATB_RESP_TYPE, &old_response_type, 0)))
        return result;
    if (old_irq_mask != PS_FPD_ATB_PORTS || old_responses ||
        (old_prescale & ~PS_FPD_ATB_PRESCALE_MASK) ||
        (old_response_type & ~PS_FPD_ATB_PORTS))
        return PS_FPD_ATB_BASELINE;

    /* Select SLVERR while response generation is disabled. Changes to
     * CMD_STORE and the timer are global to the admitted FPD reservation. */
    const struct {
        uint32_t write_address, value, read_address, expected;
    } steps[] = {
        {PS_FPD_ATB_RESP_TYPE, old_response_type | ports,
         PS_FPD_ATB_RESP_TYPE, old_response_type | ports},
        {PS_FPD_ATB_CMD_STORE, ports, PS_FPD_ATB_CMD_STORE, ports},
        {PS_FPD_ATB_RESP_EN, ports, PS_FPD_ATB_RESP_EN, ports},
        {PS_FPD_ATB_PRESCALE, config->prescale, PS_FPD_ATB_PRESCALE, config->prescale},
        {PS_FPD_ATB_IER, ports, PS_FPD_ATB_IMR, PS_FPD_ATB_PORTS & ~ports},
        {PS_FPD_ATB_PRESCALE, config->prescale | PS_FPD_ATB_TIMER_ENABLE,
         PS_FPD_ATB_PRESCALE, config->prescale | PS_FPD_ATB_TIMER_ENABLE},
    };
    for (unsigned int i = 0; i < sizeof steps / sizeof steps[0]; ++i) {
        uint32_t value = steps[i].value;
        result = boot_access(access, steps[i].write_address, &value, 1);
        if (result)
            return result;
        result = verify(access, steps[i].read_address, steps[i].expected);
        if (result)
            return result;
    }
    result = boot_access(access, PS_FPD_ATB_ISR, &state->boot_isr, 0);
    if (result)
        return result;
    return state->boot_isr ? PS_FPD_ATB_PENDING : PS_FPD_ATB_OK;
}

enum ps_fpd_atb_result ps_fpd_atb_start(struct ps_fpd_atb *state,
    const struct ps_fpd_atb_config *config, ps_fpd_atb_clock clock, void *clock_context,
    uint64_t deadline)
{
    if (!state)
        return PS_FPD_ATB_ARGUMENT;
    if (state->attempted)
        return PS_FPD_ATB_REENTRY;
    state->attempted = 1;

    if (!config || !clock || !config->boot_idle_held || !config->read || !config->write ||
        !(config->active_ports & PS_FPD_ATB_HPM1) || (config->active_ports & ~PS_FPD_ATB_PORTS) ||
        !config->minimum_lsb_hz || !config->timer_budget_us || config->timer_budget_us >= 25000u)
        return state->boot_result = PS_FPD_ATB_ARGUMENT;

    /* UG1087 uses 131071 ticks. UG1085 gives 65536. Use the longer
     * estimate for admission, pending a real timeout measurement. */
    uint64_t scaled = UINT64_C(131071000000) * (config->prescale + 1u);
    uint64_t estimate = (scaled + config->minimum_lsb_hz - 1u) / config->minimum_lsb_hz;
    if (estimate > config->timer_budget_us)
        return state->boot_result = PS_FPD_ATB_BUDGET;
    state->estimated_timer_us = (uint32_t)estimate;

    const struct atb_access access = {state, config, clock, clock_context, deadline};
    state->boot_result = configure(&access);
    state->configured = state->boot_result == PS_FPD_ATB_OK;
    return state->boot_result;
}

enum ps_fpd_atb_result ps_fpd_atb_check(struct ps_fpd_atb *state,
    const struct ps_fpd_atb_config *config, ps_fpd_atb_clock clock, void *clock_context,
    uint64_t deadline)
{
    if (!state || !state->configured)
        return PS_FPD_ATB_NOT_READY;
    if (state->fault_result)
        return state->fault_result;
    if (!config || !config->read || !clock)
        return state->fault_result = PS_FPD_ATB_ARGUMENT;

    const struct atb_access access = {state, config, clock, clock_context, deadline};
    enum ps_fpd_atb_result result = check_time(&access);
    if (result)
        return state->fault_result = result;

    uint32_t isr;
    if (config->read(config->context, PS_FPD_ATB_ISR, deadline, &isr))
        return state->fault_result = PS_FPD_ATB_IO;
    /* Save any observed pending bits even if the read used the remaining
     * deadline. A clean sample never overwrites latched fault evidence. */
    result = check_time(&access);
    if (isr) {
        state->fault_isr = isr;
        state->fault_isr_valid = 1;
        return state->fault_result = PS_FPD_ATB_PENDING;
    }
    return state->fault_result = result;
}
