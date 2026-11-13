#ifndef HELIX_LEGACY_ASCII_CANDIDATE_H
#define HELIX_LEGACY_ASCII_CANDIDATE_H
#include <stddef.h>
#include "cmd_parser.h"

/* Isolated replacement parser/dispatcher, not linked into deployed firmware.
 * Use the original convData_t ABI. The input is exactly one completed datagram;
 * actual_length must come from the receive owner, never buffer capacity or
 * strlen(). The original DMA recv() does not yet supply that contract.
 * No embedded NUL or non-ASCII bytes; at most BUF_MAX_LEN-1 received bytes.
 * Does not modify input or output on rejection. No strtok/global parser state.
 * Single actor, owned buffers, no IRQ/thread/reentrant dispatch guarantee. */
enum hcp_command_id {
 HCP_INIT_PLATFORM, HCP_SET_NCO_FREQ, HCP_SET_NYQUIST_ZONE, HCP_SET_QMC,
 HCP_WRITE_REG, HCP_READ_REG, HCP_FREEZE_CAL, HCP_TRIGGER_TX, HCP_TRIGGER_RX,
 HCP_LOAD_SSB, HCP_CHANGE_TX_SPLIT, HCP_CHANGE_RX_SPLIT, HCP_ENABLE_RX,
 HCP_CONFIG_UDP, HCP_COMMAND_COUNT
};
enum { HCP_INPUT_ERROR=4, HCP_VALUE_ERROR=5, HCP_EMPTY=6, HCP_MAX_ARGS=5 };
struct hcp_parsed {
 enum hcp_command_id command;
 size_t count;
 convData_t arguments[HCP_MAX_ARGS];
};
int hcp_parse(const unsigned char *input,size_t actual_length,struct hcp_parsed *output);
/* Links original command handlers with corrected prototypes. Parsing validates
 * all arguments before the first call. An int handler's failure is propagated
 * as ERROR_EXECUTE; a void handler can only attest that the call returned.
 * This does not add MMIO/AXI responses, TX completion, cancel, or RF_STOP. */
int hcp_run_legacy(const unsigned char *input,size_t actual_length);
#endif
