/*
 * B4 (operator-authorized, 2026-11-30): NET1 profile bind and LWE1 per-reply registration.
 *
 * Boot order (HW_SW_CONTRACT.md):
 *   UDP10G_init (live IP) -> wait B4_TARGET_WAIT_MS after LMK (a) -> NET1 identity read
 *   -> FPD ATB on HPM1 (c, v8 ps_fpd_atb) -> NET1 stage 0x40..0x58 + commit 0x030
 *   -> LWE identity read + bind (nonce = NET1 nonce) -> command task.
 * Every legacy reply (4 bytes, sendUDPcmd) is staged in LWE (ticket, tx sequence, value),
 * committed ACTIVE, sent through ETH DMA MM2S, waited to DONE and retired.
 *
 * Only known register offsets are read (an unknown LWE read is a sticky fatal fault).
 * NET1 is at 0xB0050000 (M28, below target_resetn); LWE is HPM1 page 2 (0xB0022000).
 */
#include <stdio.h>
#include "xil_types.h"
#include "xil_io.h"
#include "xpseudo_asm.h"
#include "xparameters.h"
#include "ps_fpd_atb.h"
#include "udp_dma_driver.h"
#include "net1_lwe.h"

#define CNT_HZ        ((u64)XPAR_CPU_CORTEXA53_0_TIMESTAMP_CLK_FREQ)
#define UDP_IP_REG    0xB0000000U
#define NET1_BASE     0xB0050000U
#define LWE_BASE      0xB0022000U
#define PFS1_CSR_BASE 0xB0030000U

#define NET1_MAGIC    0x3154454EU
#define LWE_MAGIC     0x3145574CU
#define V_10000       0x00010000U

/* LWE status (0x008) bits */
#define LWE_BOUND     0x01U
#define LWE_ACTIVE    0x02U
#define LWE_DONE      0x04U
#define LWE_FATAL     0x08U
#define LWE_IDLE_OK   0x20U

#define LWE_DEADLINE_US 5000U   /* RTL MAX_CYCLES = 2^20 udp_clk ~= 6.7 ms */

static u64 lmk_done_cnt;
static int net_state;           /* 0 = not ready, 1 = ready, -1 = failed */
static u64 nonce;
static u64 next_ticket = 1, next_tx = 1;
static u32 replies_ok, replies_failed;
static struct ps_fpd_atb atb_state;

static u64 now_cnt(void) { return mfcp(CNTPCT_EL0); }
static u64 now_us(void) { return now_cnt() * 1000000ULL / CNT_HZ; }

void b4_lmk_done(void) { lmk_done_cnt = now_cnt(); }
int b4_net_ready(void) { return net_state == 1; }

static u32 net1_rd(u32 off) { return Xil_In32(NET1_BASE + off); }
static void net1_wr(u32 off, u32 v) { Xil_Out32(NET1_BASE + off, v); }
static u32 lwe_rd(u32 off) { return Xil_In32(LWE_BASE + off); }
static void lwe_wr(u32 off, u32 v) { Xil_Out32(LWE_BASE + off, v); }

/* v8 ps_fpd_atb callbacks: FPD_SLCR is PS-local and independent of PL clocks. */
static int atb_idle(void *c, uint64_t d) { (void)c; (void)d; return 0; } /* no PL traffic in flight here */
static int atb_read(void *c, uint32_t a, uint64_t d, uint32_t *w) { (void)c; (void)d; *w = Xil_In32(a); return 0; }
static int atb_write(void *c, uint32_t a, uint32_t w, uint64_t d) { (void)c; (void)d; Xil_Out32(a, w); return 0; }
static int32_t atb_clock(void *c, uint64_t *t) { (void)c; *t = now_us(); return 0; }

static int fail(const char *what, u32 a, u32 b)
{
	net_state = -1;
	printf("B4NET FAIL %s %08lx %08lx\r\n", what, (unsigned long)a, (unsigned long)b);
	return -1;
}

int b4_net_bringup(void)
{
	u32 v0, v1, v2, v3;

	/* (a): first access below target_resetn only after the HW release window. */
	u64 until = lmk_done_cnt + (CNT_HZ / 1000ULL) * B4_TARGET_WAIT_MS;
	while (now_cnt() < until) { }
	printf("B4NET wait_done lmk+%lums\r\n", (unsigned long)((now_cnt() - lmk_done_cnt) * 1000ULL / CNT_HZ));

	/* PFS1 CSR (pl_clk0, never under target_resetn): a tripped fence or raw PHY/RF reset fault
	 * (e.g. SFP link loss after the tap armed) raises st bit1 / su bit4 and holds run_udp_resetn
	 * low forever; a NET1 access would then stall the A53. Fail visibly instead. */
	v0 = Xil_In32(PFS1_CSR_BASE + 0x008U); v1 = Xil_In32(PFS1_CSR_BASE + 0x00CU);
	v2 = Xil_In32(PFS1_CSR_BASE + 0x200U);
	printf("B4NET pfs1 st=%08lx flt=%08lx su=%08lx\r\n", (unsigned long)v0, (unsigned long)v1,
	       (unsigned long)v2);
	if ((v0 & 0x2U) || v1 != 0 || (v2 & 0x10U))
		return fail("pfs1_tripped", v0, v2);

	/* live IP written by UDP10G_init (udp_stack S00_AXI, 96M domain, never gated) */
	v0 = Xil_In32(UDP_IP_REG);
	if (v0 != B4_LOCAL_IP)
		return fail("udp_ip", v0, B4_LOCAL_IP);

	/* NET1 identity, known offsets only */
	v0 = net1_rd(0x000); v1 = net1_rd(0x004); v2 = net1_rd(0x008); v3 = net1_rd(0x00C);
	printf("B4NET net1 id=%08lx ver=%08lx st=%08lx flt=%08lx live=%08lx\r\n", (unsigned long)v0,
	       (unsigned long)v1, (unsigned long)v2, (unsigned long)v3, (unsigned long)net1_rd(0x02C));
	if (v0 != NET1_MAGIC || v1 != V_10000 || v2 != 0 || v3 != 0)
		return fail("net1_id", v0, v2 | (v3 << 8));

	/* (c): FPD ATB on HPM1 only after the first sane NET1 read (same config as A1). */
	static const struct ps_fpd_atb_config atb_cfg = {
		0, atb_idle, atb_read, atb_write, PS_FPD_ATB_HPM1, 99999001u, 2000u, 0u};
	enum ps_fpd_atb_result ar = ps_fpd_atb_start(&atb_state, &atb_cfg, atb_clock, 0, now_us() + 50000u);
	printf("B4NET atb result=%u isr=%08lx est_us=%lu\r\n", (unsigned)ar, (unsigned long)atb_state.boot_isr,
	       (unsigned long)atb_state.estimated_timer_us);
	if (ar != PS_FPD_ATB_OK)
		return fail("atb", ar, atb_state.boot_isr);

	/* NET1 tuple (each word once), then commit */
	nonce = now_cnt() | 1ULL;
	net1_wr(0x040, (u32)nonce);
	net1_wr(0x044, (u32)(nonce >> 32));
	net1_wr(0x048, B4_LOCAL_IP);
	net1_wr(0x04C, B4_PEER_IP);
	net1_wr(0x050, B4_PEER_MAC_LO);
	net1_wr(0x054, (B4_HRC_PEER_PORT << 16) | B4_PEER_MAC_HI);
	net1_wr(0x058, B4_LEGACY_PEER_PORT);
	net1_wr(0x030, 1U);
	v2 = net1_rd(0x008); v3 = net1_rd(0x00C);
	printf("B4NET net1 bound st=%08lx flt=%08lx written=%08lx\r\n", (unsigned long)v2, (unsigned long)v3,
	       (unsigned long)net1_rd(0x034));
	if (v2 != 3U || v3 != 0)
		return fail("net1_commit", v2, v3);

	/* LWE identity, then bind with the same nonce */
	v0 = lwe_rd(0x000); v1 = lwe_rd(0x004); v2 = lwe_rd(0x008); v3 = lwe_rd(0x00C);
	printf("B4NET lwe id=%08lx ver=%08lx st=%08lx fatal=%08lx\r\n", (unsigned long)v0, (unsigned long)v1,
	       (unsigned long)v2, (unsigned long)v3);
	if (v0 != LWE_MAGIC || v1 != V_10000 || v2 != 0 || v3 != 0)
		return fail("lwe_id", v0, v2 | (v3 << 8));
	lwe_wr(0x040, (u32)nonce);
	lwe_wr(0x044, (u32)(nonce >> 32));
	lwe_wr(0x020, 1U);
	v2 = lwe_rd(0x008); v3 = lwe_rd(0x00C);
	printf("B4NET lwe bound st=%08lx fatal=%08lx\r\n", (unsigned long)v2, (unsigned long)v3);
	if (v2 != (LWE_BOUND | LWE_IDLE_OK) || v3 != 0)
		return fail("lwe_bind", v2, v3);

	net_state = 1;
	printf("B4NET ready\r\n");
	return 0;
}

int b4_lwe_send_reply(u32 *tx_buf, u32 value)
{
	u32 st;
	u64 t0;

	if (net_state != 1) {
		printf("B4LWE skip (net not ready) v=%08lx\r\n", (unsigned long)value);
		return -1;
	}
	lwe_wr(0x048, (u32)next_ticket);
	lwe_wr(0x04C, (u32)(next_ticket >> 32));
	lwe_wr(0x050, (u32)next_tx);
	lwe_wr(0x054, (u32)(next_tx >> 32));
	lwe_wr(0x058, value);
	lwe_wr(0x020, 2U);
	st = lwe_rd(0x008);
	if (st != (LWE_BOUND | LWE_ACTIVE)) {
		++replies_failed;
		return fail("lwe_activate", st, lwe_rd(0x00C));
	}

	*tx_buf = value;
	if (send(tx_buf, 4) != XST_SUCCESS)
		printf("B4LWE send status fail\r\n");

	t0 = now_us();
	do {
		st = lwe_rd(0x008);
	} while (!(st & (LWE_DONE | LWE_FATAL)) && now_us() - t0 < LWE_DEADLINE_US);
	if (st != (LWE_BOUND | LWE_DONE)) {
		++replies_failed;
		return fail("lwe_done", st, lwe_rd(0x00C));
	}
	lwe_wr(0x020, 5U);
	st = lwe_rd(0x008);
	if (st != (LWE_BOUND | LWE_IDLE_OK)) {
		++replies_failed;
		return fail("lwe_retire", st, lwe_rd(0x00C));
	}
	++next_ticket;
	++next_tx;
	++replies_ok;
	printf("B4LWE ok n=%lu v=%08lx\r\n", (unsigned long)replies_ok, (unsigned long)value);
	return 0;
}
