// One Split 7.2x RX demand at a time. IQ stays on PL AXI Stream.
#include "cmd_parser.h"
#include "udp_driver.h"
#include "xtime_l.h"
#include "sleep.h"
#include "xil_printf.h"

#define SM XPAR_STREAM_MANAGER_0_S00_AXI_BASEADDR
#define RX_TRIGGER (1U << 31)
#define RX_DONE (1U << 1)
#define GRID_WORDS (97440U / 8U)
#define READY 0xD4A00000U
#define STATUS 0xD4D00000U
#define TIMEOUT (1U << 16)

static int wait_rx_done(u32 level, XTime start)
{
    XTime now;
    do {
        if ((Xil_In32(SM) & RX_DONE) == level)
            return 1;
        XTime_GetTime(&now);
    } while (now - start < COUNTS_PER_SECOND / 40U); // 25 ms per transfer
    return 0;
}

static int start_rx(u32 idle, XTime *start)
{
    Xil_Out32(SM, idle);
    usleep(1);
    Xil_Out32(SM, idle | RX_TRIGGER);
    XTime_GetTime(start);
    return wait_rx_done(0, *start);
}

// drain runs on the single command task. Keep the formatted vector off its stack.
static u32 rearm_ticks[255];

static void print_rearm_trace(unsigned n)
{
    static char hex[255 * 8 + 1];
    static const char digits[] = "0123456789abcdef";
    for (unsigned i = 0; i < n; ++i)
        for (unsigned j = 0; j < 8; ++j)
            hex[i * 8 + j] = digits[(rearm_ticks[i] >> (28 - j * 4)) & 15U];
    hex[8 * n] = 0;
    xil_printf("DRARM hz=%u n=%u ticks_hex32=%s\r\n", (unsigned)COUNTS_PER_SECOND, n, hex);
}

void drain(convData_t *args)
{
    const u32 count = args[0].u;
    u32 sent = 0, samples = 0;
    if (count < 2 || count > 256) {
        send_udp_word(STATUS | TIMEOUT);
        return;
    }
    // Bits 15:0 are read-only status. Preserve TX bit 30 across every RX edge.
    const u32 idle = Xil_In32(SM) & 0x7FFF0000U;
    Xil_Out32(XPAR_RX_BLOCKS_PACKETIZER_RT_0_BASEADDR, 0);
    Xil_Out32(SM + 0xC, GRID_WORDS);
    XTime start;
    if (start_rx(idle, &start)) {
        send_udp_word(READY | count);
        for (;;) {
            if (!wait_rx_done(RX_DONE, start))
                break;
            XTime observed;
            XTime_GetTime(&observed);  // first successful bit1=1 read in this transfer
            if (++sent == count)
                break;
            const int accepted = start_rx(idle, &start);
            // start_rx sampled the counter immediately after the next bit31 write.
            const XTime elapsed = start - observed;
            rearm_ticks[samples++] = elapsed > 0xffffffffU ? 0xffffffffU : (u32)elapsed;
            if (!accepted)
                break;
        }
    }
    Xil_Out32(SM, idle);
    send_udp_word(STATUS | (sent == count ? 0 : TIMEOUT) | sent);
    print_rearm_trace(samples);
}
