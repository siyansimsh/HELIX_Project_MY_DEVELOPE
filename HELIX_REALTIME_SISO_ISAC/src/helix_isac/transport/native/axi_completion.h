#ifndef HELIX_AXI_COMPLETION_H
#define HELIX_AXI_COMPLETION_H
#include <stdint.h>
/* Validate a frozen AXT1 bank, not send success or a software-generated ACK.
 * This pure decoder performs no MMIO/release/retry and leaves outputs alone on
 * failure. Caller must obtain coherent bank/live_faults and enforce deadline. */
int axp_decode(const uint32_t bank[24], uint64_t nonce, uint64_t tag,
               uint32_t operation, uint32_t window, uint32_t offset,
               uint32_t value, uint32_t strobe, uint32_t budget,
               uint32_t live_faults, uint32_t *data, uint32_t *response);
#endif
