#ifndef HELIX_SSB_SESSION_CONTROLLER_H
#define HELIX_SSB_SESSION_CONTROLLER_H
#include "bulk_mode_backend.h"
#include "ssb_upload.h"
#include "ps_fault_scheduler.h"
enum hsc_phase { HSC_ZERO,HSC_UNBOUND,HSC_NORMAL,HSC_ACK,HSC_BULK,HSC_LOADING,HSC_FAULT,HSC_READY };
enum hsc_fault { HSC_API=1,HSC_PLATFORM,HSC_MODE,HSC_UPLOAD,HSC_RX,HSC_IDENTITY,HSC_REENTRY,HSC_CANCEL };
struct hsc_ops {
 void *context;hbm_read_fn mode_read;hbm_write_fn mode_write;
 int (*load_begin)(void *,const unsigned char *,size_t,uint64_t);
 int (*load_poll)(void *,uint64_t);
 void (*load_abort)(void *);
};
struct hsc_diagnostic {
 uint64_t lifetime,upload,command_ticket,ack_tx,bulk_packets;
 uint32_t phase,fault,bound,ready,loader_abort_calls;
};
size_t hsc_size(void);
/* After pristine HPR/HMS + wire + bound HFS initialization, install once
 * before first arm. Uses the SAME RX owner in normal and bulk phases:
 * max_packet8192, exclusive aligned RX capacity>=8192, no shadow RX or ISR.
 * Owns internal HSU/PBM1 backend state, installs an ASCII routing wrapper,
 * and delegates other commands to the original adapter. No device I/O here.
 * canonical, reserved upload storage, RX/reply/TX/control metadata and their
 * physical mappings must be exclusive for the lifetime. Init checks CPU
 * ranges only; reserved DDR/MMU/cache/CPU abort remain platform obligations. */
int hsc_init(void *,size_t,struct hms_supervisor *,void *bound_scheduler,
             const unsigned char *canonical,size_t total,unsigned char *reserved,size_t capacity,
             uint64_t upload,uint32_t upload_budget_us,const struct hsc_ops *);
int hsc_bind(void *,uint64_t deadline);
/* These become the ONLY run-time actor APIs; no independent HFS/HMS/HPR/
 * hdrx caller. arm is ordinary command reception. step returns HMS 0/1/2,
 * or3 when HSU becomes READY. BULK/LOADING step handles raw RX itself,
 * preserving owner tickets and never interpreting bytes as ASCII/HRE.
 * ACK16 must actually retire through HMS + LWE before bulk RX is armed.
 * Loader callbacks must be bounded; no synchronous recvUDP/SendPacketsDMA. */
int hsc_arm(void *,uint64_t deadline);
int hsc_step(void *,uint64_t deadline);
int hsc_stop(void *);
/* Diagnostic progress only after fault: no rearm or memory reclamation. */
int hsc_poll_stop(void *,uint64_t deadline);
int hsc_diagnostics(void *,struct hsc_diagnostic *,struct hsu_diagnostic *,struct hbm_diagnostic *);
#endif
