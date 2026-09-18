#include "../include/ldpc_configuration.h"

#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>

int main() {
    // 2.4 GHz BW_HIGH/QPSK/n145/490-over-1024 RX6 discriminator profile.
    const ldpc_info config = get_LDPC_config(21504, 490.0F / 1024.0F,
                                             43734, 2);

    assert(config.C == 3);
    assert(config.K == 7744);
    assert(config.F == 544);

    // The RTL always exposes six code-block fields. C=3 must explicitly leave
    // the unused fields at zero rather than relying on out-of-bounds reads.
    for (std::size_t i = config.C; i < config.regs.Em1.size(); ++i) {
        assert(config.regs.Em1[i] == 0);
        assert(config.regs.nZeros[i] == 0);
    }

    const std::array<uint32_t, 11> expected = {
        0x71CE3994U, 0x0000038EU, 0x01ADE000U, 0xE00031E0U,
        0x430001ADU, 0x54008001U, 0x8FD7821FU, 0x0003F47EU,
        0xBBA00000U, 0x582D4001U, 0x012E0029U,
    };
    const auto actual = pack_LDPC_register_words(config.regs);
    assert(actual == expected);

    std::cout << "LDPC C=3 six-slot packing and canonical 11-word image: PASS\n";
    return 0;
}
