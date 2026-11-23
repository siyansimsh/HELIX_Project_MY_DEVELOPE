#ifndef HELIX_PS_EMERGENCY_GPIO_H
#define HELIX_PS_EMERGENCY_GPIO_H

#include <stdatomic.h>
#include <stdint.h>

/* PROVIDER_EMIO=64 in the pinned PFS1 mount. ZynqMP EMIO 64 is
 * GPIO 142, bit zero of bank 5. This is the independent fatal input. */
#define PS_EMERGENCY_GPIO_MASK_DATA UINT32_C(0xff0a0028)
#define PS_EMERGENCY_GPIO_DATA UINT32_C(0xff0a0054)
#define PS_EMERGENCY_GPIO_DIRM UINT32_C(0xff0a0344)
#define PS_EMERGENCY_GPIO_OUTEN UINT32_C(0xff0a0348)
#define PS_EMERGENCY_GPIO_LOW UINT32_C(0xfffe0000)
#define PS_EMERGENCY_GPIO_HIGH UINT32_C(0xfffe0001)

enum ps_emergency_gpio_phase {
    PS_EMERGENCY_GPIO_NEW, PS_EMERGENCY_GPIO_PREPARING, PS_EMERGENCY_GPIO_READY,
    PS_EMERGENCY_GPIO_ATTEMPTING, PS_EMERGENCY_GPIO_RETURNED, PS_EMERGENCY_GPIO_FAILED
};

enum ps_emergency_gpio_result {
    PS_EMERGENCY_GPIO_UNAVAILABLE = -1,
    PS_EMERGENCY_GPIO_ALREADY_REQUESTED = -2,
    PS_EMERGENCY_GPIO_STORE_RETURNED = 1
};

struct ps_emergency_gpio {
    atomic_uint phase;
};

struct ps_emergency_gpio_config {
    /* Reserve the provider bit for this BOOT lifetime and exclude all bank 5
     * DIRM/OUTEN writers while preparing it. The provider uses only PS-local
     * GPIO with an ordered Device mapping. */
    int (*boot_exclusive)(void *context, uint64_t deadline_us);
    void *context;
};

typedef int32_t (*ps_emergency_gpio_clock)(void *, uint64_t *);

int ps_emergency_gpio_prepare(struct ps_emergency_gpio *, const struct ps_emergency_gpio_config *,
                              ps_emergency_gpio_clock, void *clock_context, uint64_t deadline_us);
/* Fatal path issues one masked PS-local store. The return value records that
 * the store instruction returned. GPIO output, PL latching and stopping are
 * verified separately. The fatal path performs no reads or bus drain. */
int32_t ps_emergency_gpio_request(struct ps_emergency_gpio *);

/* Fixed MMIO backend implemented on A53 and replaced by a device model in
 * Host validation. The caller supplies the correct PS Device mapping. */
uint32_t ps_emergency_gpio_read32(uint32_t address);
void ps_emergency_gpio_write32(uint32_t address, uint32_t word);

#endif
