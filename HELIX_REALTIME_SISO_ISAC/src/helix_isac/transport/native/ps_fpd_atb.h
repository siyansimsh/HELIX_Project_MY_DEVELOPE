#ifndef HELIX_PS_FPD_ATB_H
#define HELIX_PS_FPD_ATB_H

#include <stdint.h>

#define PS_FPD_ATB_ISR UINT32_C(0xfd616000)
#define PS_FPD_ATB_IMR UINT32_C(0xfd616004)
#define PS_FPD_ATB_IER UINT32_C(0xfd616008)
#define PS_FPD_ATB_CMD_STORE UINT32_C(0xfd616010)
#define PS_FPD_ATB_RESP_EN UINT32_C(0xfd616014)
#define PS_FPD_ATB_RESP_TYPE UINT32_C(0xfd616018)
#define PS_FPD_ATB_PRESCALE UINT32_C(0xfd616020)
#define PS_FPD_ATB_TIMER_ENABLE UINT32_C(0x10000)
#define PS_FPD_ATB_PRESCALE_MASK UINT32_C(0xffff)
#define PS_FPD_ATB_FPDS UINT32_C(1)
#define PS_FPD_ATB_HPM0 UINT32_C(2)
#define PS_FPD_ATB_HPM1 UINT32_C(4)
#define PS_FPD_ATB_PORTS UINT32_C(7)

enum ps_fpd_atb_result {
    PS_FPD_ATB_OK, PS_FPD_ATB_ARGUMENT, PS_FPD_ATB_REENTRY,
    PS_FPD_ATB_BUDGET, PS_FPD_ATB_CLOCK, PS_FPD_ATB_LEASE, PS_FPD_ATB_IO,
    PS_FPD_ATB_BASELINE, PS_FPD_ATB_PENDING, PS_FPD_ATB_READBACK,
    PS_FPD_ATB_NOT_READY
};

struct ps_fpd_atb_config {
    void *context;
    /* BOOT reservation covers all three ports, idle masters and no outstanding
     * AXI traffic. It remains held throughout configuration and readback. */
    int (*boot_idle_held)(void *, uint64_t deadline_us);
    /* PS-local, ordered 32-bit I/O. Providers must return within the deadline
     * independently of PL clocks and never route through either HPM port. */
    int (*read)(void *, uint32_t address, uint64_t deadline_us, uint32_t *word);
    int (*write)(void *, uint32_t address, uint32_t word, uint64_t deadline_us);
    uint32_t active_ports;
    uint32_t minimum_lsb_hz;
    uint32_t timer_budget_us;
    uint16_t prescale;
};

typedef int32_t (*ps_fpd_atb_clock)(void *, uint64_t *);

struct ps_fpd_atb {
    uint64_t last_us;
    uint32_t estimated_timer_us;
    uint32_t boot_isr, boot_address;
    enum ps_fpd_atb_result boot_result;
    uint32_t fault_isr;
    enum ps_fpd_atb_result fault_result;
    uint8_t attempted, configured, fault_isr_valid;
};

/* Single BOOT owner with zeroed storage. A failed attempt is terminal for
 * this lifetime. No ISR clearing, rollback or retry. */
enum ps_fpd_atb_result ps_fpd_atb_start(struct ps_fpd_atb *,
    const struct ps_fpd_atb_config *, ps_fpd_atb_clock, void *clock_context,
    uint64_t deadline_us);

/* Owner-thread gate before optional HPM1 diagnostics. Preserve the first
 * pending FPD bit mask or local observation error and refuse further access. */
enum ps_fpd_atb_result ps_fpd_atb_check(struct ps_fpd_atb *,
    const struct ps_fpd_atb_config *, ps_fpd_atb_clock, void *clock_context,
    uint64_t deadline_us);

#endif
