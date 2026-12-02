// One Split 7.2x RX demand at a time. IQ stays on PL AXI Stream.
#include "cmd_parser.h"
#include "udp_driver.h"
#include "xtime_l.h"
#include "sleep.h"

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

void drain(convData_t *args)
{
    const u32 count = args[0].u;
    u32 sent = 0;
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
        do {
            if (!wait_rx_done(RX_DONE, start))
                break;
            ++sent;
        } while (sent < count && start_rx(idle, &start));
    }
    Xil_Out32(SM, idle);
    send_udp_word(STATUS | (sent == count ? 0 : TIMEOUT) | sent);
}
