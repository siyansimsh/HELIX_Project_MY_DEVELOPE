/* A1 hardware access: register map and the MMIO/clock seam.
 * On the A53 the functions are implemented in a1_hw_a53.c; Host tests provide a device model. */
#ifndef A1_HW_H
#define A1_HW_H

#include <stdint.h>

uint32_t a1_mmio_read32(uintptr_t address);
void a1_mmio_write32(uintptr_t address, uint32_t word);
uint64_t a1_now_us(void);

/* ZynqMP PS GPIO (UG1087). EMIO n is GPIO 78+n: bank 3 holds EMIO 0-31, bank 4 EMIO 32-63, bank 5 EMIO 64-95. */
#define A1_GPIO_BASE UINT32_C(0xFF0A0000)
#define A1_GPIO_MASK_DATA_LSW(bank) (A1_GPIO_BASE + 8u * (bank))
#define A1_GPIO_MASK_DATA_MSW(bank) (A1_GPIO_BASE + 8u * (bank) + 4u)
#define A1_GPIO_DATA(bank) (A1_GPIO_BASE + 0x40u + 4u * (bank))
#define A1_GPIO_DATA_RO(bank) (A1_GPIO_BASE + 0x60u + 4u * (bank))
#define A1_GPIO_DIRM(bank) (A1_GPIO_BASE + 0x204u + 0x40u * (bank))
#define A1_GPIO_OEN(bank) (A1_GPIO_BASE + 0x208u + 0x40u * (bank))
#define A1_GPIO_END UINT32_C(0xFF0A1000)
#define A1_EMIO_BANK(emio) (3u + (emio) / 32u)
#define A1_EMIO_BIT(emio) ((emio) % 32u)

/* One masked store: changes only the selected pin (no read-modify-write of DATA). */
static inline void a1_emio_write(unsigned emio, unsigned level)
{
    unsigned bank = A1_EMIO_BANK(emio), bit = A1_EMIO_BIT(emio);
    unsigned half = bit / 16u, pos = bit % 16u;
    uint32_t word = ((~(UINT32_C(1) << pos) & 0xFFFFu) << 16) | ((uint32_t)(level ? 1u : 0u) << pos);
    a1_mmio_write32(half ? A1_GPIO_MASK_DATA_MSW(bank) : A1_GPIO_MASK_DATA_LSW(bank), word);
}

/* PFS1 CSR (ps_pfs1_bd_mount_shared_s02 at 0xB0030000). */
#define A1_PFS1_BASE UINT32_C(0xB0030000)
#define A1_PFS1_END UINT32_C(0xB0031000)
#define A1_PFS1_ID 0x000u
#define A1_PFS1_VERSION 0x004u
#define A1_PFS1_STATUS 0x008u
#define A1_PFS1_LOCAL_FAULTS 0x00Cu
#define A1_PFS1_NONCE_LO 0x010u
#define A1_PFS1_NONCE_HI 0x014u
#define A1_PFS1_MASKS 0x018u
#define A1_PFS1_WORDS 0x01Cu
#define A1_PFS1_STARTUP 0x200u
#define A1_PFS1_ID_VALUE UINT32_C(0x31534650)
#define A1_PFS1_STARTUP_TAG UINT32_C(0x53470100)
#define A1_PFS1_STARTUP_TAG_MASK UINT32_C(0xFFFFFF00)
/* 0x008 status */
#define A1_PFS1_STATUS_IRQ 0x2u
#define A1_PFS1_STATUS_LOCAL_FAULT 0x8u
/* 0x200 startup status */
#define A1_SU_ARM_LOW_SEEN 0x01u
#define A1_SU_ARMED 0x02u
#define A1_SU_FIRST_HB 0x04u
#define A1_SU_HB_PARITY 0x08u
#define A1_SU_FAULT 0x10u
#define A1_SU_PRE_QUAL_RESET 0x20u /* R9: information only */

/* HPM1 control bridge pages: A1 never touches them. */
#define A1_HPM1_BRIDGE_BASE UINT32_C(0xB0020000)
#define A1_HPM1_BRIDGE_END UINT32_C(0xB0024000)
/* FPD ATB registers (FPD_SLCR). */
#define A1_ATB_BASE UINT32_C(0xFD616000)
#define A1_ATB_END UINT32_C(0xFD616100)

#endif
