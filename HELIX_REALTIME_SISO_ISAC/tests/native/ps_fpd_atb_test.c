#include "ps_fpd_atb.h"
#include <assert.h>
#include <stdio.h>

struct model {
    uint64_t now;
    uint32_t isr, imr, commands, responses, type, prescale;
    unsigned int reads, writes, lease_checks, lose_lease_at, drop_write_at;
    int read_error, expire_after_read;
};

static int32_t clock_us(void *context, uint64_t *now)
{
    struct model *m = context;
    *now = m->now;
    return 0;
}

static int boot_idle(void *context, uint64_t deadline)
{
    struct model *m = context;
    assert(m->now < deadline);
    return ++m->lease_checks == m->lose_lease_at;
}

static int read_word(void *context, uint32_t address, uint64_t deadline, uint32_t *word)
{
    struct model *m = context;
    assert(m->now < deadline);
    ++m->reads;
    if (m->read_error)
        return -1;
    switch (address) {
    case PS_FPD_ATB_ISR: *word = m->isr; break;
    case PS_FPD_ATB_IMR: *word = m->imr; break;
    case PS_FPD_ATB_CMD_STORE: *word = m->commands; break;
    case PS_FPD_ATB_RESP_EN: *word = m->responses; break;
    case PS_FPD_ATB_RESP_TYPE: *word = m->type; break;
    case PS_FPD_ATB_PRESCALE: *word = m->prescale; break;
    default: assert(0);
    }
    if (m->expire_after_read)
        m->now = deadline;
    return 0;
}

static int write_word(void *context, uint32_t address, uint32_t word, uint64_t deadline)
{
    struct model *m = context;
    static const uint32_t sequence[] = {
        PS_FPD_ATB_RESP_TYPE, PS_FPD_ATB_CMD_STORE, PS_FPD_ATB_RESP_EN,
        PS_FPD_ATB_PRESCALE, PS_FPD_ATB_IER, PS_FPD_ATB_PRESCALE
    };
    assert(m->now < deadline && m->writes < sizeof sequence / sizeof sequence[0]);
    assert(address == sequence[m->writes]);
    if (++m->writes == m->drop_write_at)
        return 0;

    switch (address) {
    case PS_FPD_ATB_RESP_TYPE: assert(!m->responses); m->type = word; break;
    case PS_FPD_ATB_CMD_STORE: m->commands = word; break;
    case PS_FPD_ATB_RESP_EN: assert((m->type & word) == word); m->responses = word; break;
    case PS_FPD_ATB_PRESCALE:
        if (word & PS_FPD_ATB_TIMER_ENABLE) {
            assert(m->commands == m->responses);
            assert((PS_FPD_ATB_PORTS & ~m->imr) == m->responses);
        }
        m->prescale = word;
        break;
    case PS_FPD_ATB_IER: m->imr &= ~word; break;
    default: assert(0);
    }
    return 0;
}

int main(void)
{
    const struct model reset = {
        .now = 10, .imr = PS_FPD_ATB_PORTS, .commands = PS_FPD_ATB_PORTS,
        .type = PS_FPD_ATB_HPM0, .prescale = PS_FPD_ATB_PRESCALE_MASK
    };
    struct model m = reset;
    struct ps_fpd_atb_config config = {
        .context = &m, .boot_idle_held = boot_idle, .read = read_word, .write = write_word,
        .active_ports = PS_FPD_ATB_HPM1, .minimum_lsb_hz = 99999001, .timer_budget_us = 2000
    };
    struct ps_fpd_atb state = {0};
    assert(ps_fpd_atb_check(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_NOT_READY);
    assert(ps_fpd_atb_start(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_OK);
    assert(state.configured && state.estimated_timer_us == 1311 && m.writes == 6);
    assert(m.commands == PS_FPD_ATB_HPM1 && m.responses == m.commands);
    assert(m.type == (PS_FPD_ATB_HPM0 | PS_FPD_ATB_HPM1));
    assert(ps_fpd_atb_start(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_REENTRY);
    assert(ps_fpd_atb_check(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_OK);
    m.isr = PS_FPD_ATB_HPM1 | PS_FPD_ATB_FPDS;
    m.expire_after_read = 1;
    assert(ps_fpd_atb_check(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_PENDING);
    assert(state.fault_isr_valid && state.fault_isr == m.isr);
    unsigned int reads = m.reads;
    m.isr = PS_FPD_ATB_HPM0;
    assert(ps_fpd_atb_check(&state, &config, clock_us, &m, 200) == PS_FPD_ATB_PENDING);
    assert(m.reads == reads && state.fault_isr == (PS_FPD_ATB_HPM1 | PS_FPD_ATB_FPDS));
    puts("configured HPM1, budget 1311us, multi-port pending retained");

    m = reset;
    state = (struct ps_fpd_atb){0};
    config.active_ports = PS_FPD_ATB_HPM0 | PS_FPD_ATB_HPM1;
    assert(ps_fpd_atb_start(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_OK);
    assert(m.commands == config.active_ports && m.responses == config.active_ports);
    assert(m.imr == PS_FPD_ATB_FPDS);
    m.read_error = 1;
    assert(ps_fpd_atb_check(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_IO);
    reads = m.reads;
    assert(!state.fault_isr_valid);
    assert(ps_fpd_atb_check(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_IO);
    assert(m.reads == reads);
    puts("two configured ports, failed observation blocks diagnostics");

    m = reset;
    state = (struct ps_fpd_atb){0};
    config.prescale = 1;
    assert(ps_fpd_atb_start(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_BUDGET);
    assert(!m.reads && !m.writes);
    config.prescale = 0;
    state = (struct ps_fpd_atb){0};
    assert(ps_fpd_atb_start(&state, &config, clock_us, &m, 10) == PS_FPD_ATB_BUDGET);
    assert(!m.reads && !m.writes);

    state = (struct ps_fpd_atb){0};
    m.isr = PS_FPD_ATB_HPM0;
    assert(ps_fpd_atb_start(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_PENDING);
    assert(m.reads == 1 && !m.writes && state.boot_isr == m.isr);

    m = reset;
    state = (struct ps_fpd_atb){0};
    m.prescale |= PS_FPD_ATB_TIMER_ENABLE;
    assert(ps_fpd_atb_start(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_BASELINE);
    assert(!m.writes);

    m = reset;
    state = (struct ps_fpd_atb){0};
    m.lose_lease_at = 8;
    assert(ps_fpd_atb_start(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_LEASE);
    assert(m.writes == 1 && !state.configured && !(m.prescale & PS_FPD_ATB_TIMER_ENABLE));
    assert(ps_fpd_atb_start(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_REENTRY);

    m = reset;
    state = (struct ps_fpd_atb){0};
    m.drop_write_at = 5;
    assert(ps_fpd_atb_start(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_READBACK);
    assert(m.writes == 5 && state.boot_address == PS_FPD_ATB_IMR && !state.configured);

    m = reset;
    state = (struct ps_fpd_atb){0};
    m.expire_after_read = 1;
    assert(ps_fpd_atb_start(&state, &config, clock_us, &m, 100) == PS_FPD_ATB_BUDGET);
    assert(m.reads == 1 && !m.writes);
    puts("early reject: preset/absolute budget, pending, active, lost reservation, readback, late read");
    return 0;
}
