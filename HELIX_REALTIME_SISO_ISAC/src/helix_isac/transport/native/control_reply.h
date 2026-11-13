#ifndef HELIX_CONTROL_REPLY_H
#define HELIX_CONTROL_REPLY_H
#include "control_envelope.h"
/* Pure serialization only. Does not send, retry, acknowledge DMA or execute
 * a register command. A failed actual send still requires hrd_send_failed. */
int hrt_pack(const struct hrd_reply *reply, unsigned char *wire, size_t capacity);
#endif
