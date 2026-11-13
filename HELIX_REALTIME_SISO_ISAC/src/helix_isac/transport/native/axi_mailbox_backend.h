#ifndef HELIX_AXI_MAILBOX_BACKEND_H
#define HELIX_AXI_MAILBOX_BACKEND_H
#include <stddef.h>
#include <stdint.h>
/* One actor; symbolic offsets only. Hooks must bound their own I/O by deadline
 * and report actual PS-side responses. These APIs cannot preempt blocked hooks.
 * A PS write response acknowledges the mailbox only, never the target command. */
typedef uint64_t (*axm_now_fn)(void *context);
typedef int (*axm_read_fn)(void *context,uint32_t offset,uint64_t deadline,uint32_t *data,uint32_t *response);
typedef int (*axm_write_fn)(void *context,uint32_t offset,uint32_t value,uint64_t deadline,uint32_t *response);
size_t axm_backend_size(void);
int axm_init(void *state,size_t size,uint64_t nonce,uint32_t cycles,uint32_t max_calls,
             axm_now_fn now,axm_read_fn read,axm_write_fn write,void *context);
int axm_bind(void *state,uint64_t deadline);
uint64_t axm_clock(void *state);
int axm_exchange(void *state,uint32_t op,uint32_t window,uint32_t offset,uint32_t value,uint32_t strobe,
                  uint64_t deadline,uint32_t *data,uint32_t *response);
/* No I/O. bank retains a successfully read raw word prefix even on failure;
 * caller must use words_read/completion_seen, not interpret a partial bank. */
int axm_diagnostics(void *state,uint64_t *tag,uint64_t *view_sequence,uint32_t *faulted,
                     uint32_t *submit_attempted,uint32_t *completion_seen,uint32_t *words_read,
                     uint32_t bank[24],uint32_t *io_calls);
#endif
