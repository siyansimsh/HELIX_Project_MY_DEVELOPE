#ifndef __NET1_LWE_H_
#define __NET1_LWE_H_

#include "xil_types.h"

/* B4 (2026-11-30): NET1 profile bind + LWE1 per-reply registration for bitstream B.
 * Contract: HELIX_REALTIME_SISO_ISAC/docs/HW_SW_CONTRACT.md C8, C9, C10, C11, C16. */

/* (a) wait after the LMK setup before the first access below target_resetn. */
#define B4_TARGET_WAIT_MS 20U

/* Lab Host (enp2s0) as the only legacy peer. The kit probe sends from this tuple. */
#define B4_PEER_IP       0xC0A80501U          /* 192.168.5.1 */
#define B4_PEER_MAC_HI   0x90E2U              /* 90:e2:ba:ed:09:e8 */
#define B4_PEER_MAC_LO   0xBAED09E8U
#define B4_LEGACY_PEER_PORT 10000U
#define B4_HRC_PEER_PORT    10002U            /* native HRC is unused; must be non-zero */
#define B4_LOCAL_IP      0xC0A80580U          /* 192.168.5.128, as written by UDP10G_init */

void b4_lmk_done(void);        /* call right after clockCFG_init() */
int  b4_net_bringup(void);     /* after init_drivers(), before the command task; 0 = ready */
int  b4_net_ready(void);
/* Wraps one 4-byte legacy reply: register in LWE, send, wait DONE, retire. 0 = delivered. */
int  b4_lwe_send_reply(u32 *tx_buf, u32 value);

#endif
