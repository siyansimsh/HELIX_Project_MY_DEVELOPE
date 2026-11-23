#ifndef HELIX_PS_HPM1_PFS1_H
#define HELIX_PS_HPM1_PFS1_H

#include <stdbool.h>
#include <stdint.h>
#include "ps_fpd_atb.h"

#define PS_HPM1_PFS1_BASE UINT32_C(0xb0030000)
#define PS_HPM1_PFS1_HIGH UINT32_C(0xb0030fff)
/* Existing PFS1 callbacks also serve providers that can observe raw AXI
 * response bits. Keep CPU completion distinct from those bus responses. */
#define PS_HPM1_CPU_COMPLETED UINT8_C(0xfe)

enum ps_hpm1_phase {
    PS_HPM1_UNBOUND, PS_HPM1_IDLE, PS_HPM1_IN_FLIGHT,
    PS_HPM1_COMPLETED, PS_HPM1_CLOSED
};
enum ps_hpm1_error {
    PS_HPM1_OK, PS_HPM1_ARGUMENT, PS_HPM1_LEASE, PS_HPM1_CLOCK,
    PS_HPM1_DEADLINE, PS_HPM1_HEADROOM, PS_HPM1_ATB
};

struct ps_hpm1_config {
    void *context;
    ps_fpd_atb_clock clock_us;
    bool (*lease_live)(void *);
    int (*check_atb)(void *, uint64_t deadline_us);
    uint32_t fault_window_us;
};

/* Only the owner mutates these records. View while stopped, including after
 * the non-returning exception path. IN_FLIGHT means an access was admitted
 * and prepared for CPU execution. It does not assert an AXI handshake. */
struct ps_hpm1_view {
    uint64_t admitted, completed;
    uint64_t began_us, finished_us, deadline_us;
    uint32_t address, kind_write;
    enum ps_hpm1_phase phase;
    enum ps_hpm1_error first_error;
};

struct ps_hpm1 {
    struct ps_hpm1_config config;
    struct ps_hpm1_view view;
    uint64_t last_us;
};

int ps_hpm1_bind(struct ps_hpm1 *, const struct ps_hpm1_config *);
int ps_hpm1_read(void *, uint64_t address, uint64_t deadline_us, uint32_t *word, uint8_t *completion);
int ps_hpm1_write(void *, uint64_t address, uint32_t word, uint64_t deadline_us, uint8_t *completion);

/* A53 Device-memory operations. Faults use the installed terminal exception
 * vectors. An operation cannot implement a software timeout inside a load
 * or store. Hardware ATB and PS power/clock admission are prerequisites. */
uint32_t ps_hpm1_load32(uint32_t address);
void ps_hpm1_store32(uint32_t address, uint32_t word);

/* PS-local FPD_SLCR adapters for ps_fpd_atb. That caller performs the
 * before/after clock and BOOT reservation checks. */
int ps_fpd_atb_read_local(void *, uint32_t address, uint64_t deadline_us, uint32_t *word);
int ps_fpd_atb_write_local(void *, uint32_t address, uint32_t word, uint64_t deadline_us);

#endif
