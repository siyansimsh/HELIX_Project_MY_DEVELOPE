// Host-side register model for the unmodified firmware/p3pd/drain.c.
#include "cmd_parser.h"
#include <assert.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>

extern void drain(convData_t *args);

enum { GOOD, NO_RX_DATA, STALE_DONE };
static unsigned mode, fail_after, tx_done, tick, edges, sent, calls, polls;
static unsigned traces, sample_count;
static u32 control, done, replies[2], words, side_info;
#define SM XPAR_STREAM_MANAGER_0_S00_AXI_BASEADDR
#define RX (1u << 31)
#define TX (1u << 30)

u32 Xil_In32(u32 addr) {
    assert(addr == SM);
    if (control & RX) {
        ++polls;
        // The registered trigger edge is accepted after the CSR write.
        if (polls == 2 && !(mode == STALE_DONE && sent == fail_after))
            done = 0;
        if (polls == 4 && !(mode != GOOD && sent == fail_after)) {
            done = 2;
            ++sent;
        }
    }
    return control | done | tx_done;
}

void Xil_Out32(u32 addr, u32 value) {
    if (addr == SM + 12) { words = value; return; }
    if (addr == XPAR_RX_BLOCKS_PACKETIZER_RT_0_BASEADDR) { side_info = value; return; }
    assert(addr == SM && (value & ~RX) == TX);
    if ((value & RX) && !(control & RX)) {
        assert(words == 12180 && side_info == 0);
        ++edges;
        polls = 0;
    }
    control = value;
}

void usleep(unsigned usec) { tick += usec; }
void XTime_GetTime(XTime *val) { *val = tick++; }
int send_udp_word(u32 word) {
    assert(calls < 2);
    if ((word & 0xffff0000u) == 0xd4a00000u)
        assert(edges == 1 && sent == 0 && done == 0);
    else
        assert(!(control & RX));
    replies[calls++] = word;
    return 0;
}

void xil_printf(const char *fmt, ...) {
    assert(calls && (replies[calls-1] & 0xfffe0000U) == 0xd4d00000U && !(control & RX));
    assert(strcmp(fmt, "DRARM hz=%u n=%u ticks_hex32=%s\r\n") == 0);
    va_list ap;
    va_start(ap, fmt);
    assert(va_arg(ap, unsigned) == COUNTS_PER_SECOND);
    sample_count = va_arg(ap, unsigned);
    const char *hex = va_arg(ap, const char *);
    assert(strlen(hex) == sample_count * 8);
    // Mock: one counter increment then the required low interval of one tick.
    for (unsigned i = 0; i < sample_count; ++i)
        assert(!strncmp(hex + 8*i, "00000002", 8));
    va_end(ap);
    ++traces;
}

static void check(unsigned count, unsigned fault, unsigned limit, unsigned bit0) {
    traces = 0;
    mode = fault; fail_after = limit; tx_done = bit0;
    tick = edges = sent = calls = polls = words = 0;
    side_info = 1; control = TX; done = 2; // a previous completion is visible
    convData_t arg = {.u = count};
    drain(&arg);
    unsigned expected = mode == GOOD ? count : fail_after;
    assert(calls == 2 && replies[0] == (0xd4a00000u | count));
    assert(replies[1] == (0xd4d00000u | (mode == GOOD ? 0u : 0x10000u) | expected));
    assert(traces == 1 && sample_count == edges-1);
    assert(sent == expected && edges == sent + (mode != GOOD) && control == TX);
}
int main(void) {
    check(16, GOOD, 0, 0);
    check(16, GOOD, 0, 1);
    check(256, GOOD, 0, 1);
    check(16, NO_RX_DATA, 0, 1);
    check(16, NO_RX_DATA, 6, 1);
    check(16, STALE_DONE, 6, 1);
    check(16, NO_RX_DATA, 14, 1);
    calls = sent = edges = 0; mode = STALE_DONE; fail_after = 0; control = TX; done = 2;
    convData_t arg = {.u = 16};
    drain(&arg);
    assert(calls == 1 && replies[0] == 0xd4d10000u && !sent && edges == 1);
    puts("PASS 8 firmware MMIO cases including 14/16 and post-terminal latency trace");
}
