"""Compile and exercise the actual drain firmware using a deterministic MMIO clock."""
import subprocess
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    (root / 'cmd_parser.h').write_text("""
#include <stdint.h>
typedef uint32_t u32;
typedef uint64_t XTime;
typedef union { u32 u; } convData_t;
#define COUNTS_PER_SECOND 1000000u
#define XPAR_STREAM_MANAGER_0_S00_AXI_BASEADDR 0xb000a000u
#define XPAR_RX_BLOCKS_PACKETIZER_RT_0_BASEADDR 0xb0015000u
u32 Xil_In32(u32);
void Xil_Out32(u32, u32);
void XTime_GetTime(XTime *);
void usleep(unsigned);
int send_udp_word(u32);
void xil_printf(const char *, ...);
""")
    for name in ('udp_driver.h', 'xtime_l.h', 'sleep.h', 'xil_printf.h'):
        (root / name).touch()
    subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-I', str(root),
                    here.parent/'drain.c', here/'test_mmio.c', '-o', root/'test'], check=True)
    subprocess.run([root/'test'], check=True)
