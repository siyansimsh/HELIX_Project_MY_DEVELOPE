#include "register_rpc_service.h"
#include <limits.h>
#include <string.h>

enum { OK, BAD_REQUEST, INSTANCE, SESSION, SEQUENCE, OFFSET, BACKEND, DEADLINE, FAULTED, CLOCK };
struct service {
    uint64_t instance, session, transaction, last_time;
    unsigned int faulted, busy;
    hrc_now now;
    hrc_exchange exchange;
    void *context;
};
static uint32_t u32(const unsigned char *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
static uint64_t u64(const unsigned char *p) { return u32(p) | ((uint64_t)u32(p + 4) << 32); }
static void put32(unsigned char *p, uint32_t value) {
    unsigned int i;
    for (i = 0; i < 4; ++i) p[i] = (unsigned char)(value >> (8 * i));
}
size_t hrc_service_size(void) { return sizeof(struct service); }
int hrc_init(void *state, size_t size, uint64_t instance, uint64_t session,
             hrc_now now, hrc_exchange exchange, void *context) {
    struct service *s = state;
    if (!s || size < sizeof(*s) || !instance || !session || !now || !exchange) return -1;
    memset(s, 0, sizeof(*s));
    s->instance = instance; s->session = session; s->now = now;
    s->exchange = exchange; s->context = context; s->last_time = now(context);
    return 0;
}
int hrc_offset_allowed(uint32_t op, uint32_t window, uint32_t offset) {
    if (offset & 3u) return 0;
    if (window == 1) return op == 1 ? offset <= 24 : op == 2 && offset <= 8;
    if (window == 2) {
        if (op == 1) return offset <= 12 || offset == 44 ||
            (offset >= 64 && offset < 128) || (offset >= 256 && offset < 384);
        return op == 2 && ((offset >= 16 && offset <= 40) || offset == 48);
    }
    if (window == 3) {
        if (op == 1) return offset <= 12 || offset == 36 ||
            (offset >= 64 && offset < 128) || (offset >= 256 && offset < 384);
        return op == 2 && offset >= 16 && offset <= 32;
    }
    return 0;
}
int hrc_handle(void *state, const unsigned char *request, size_t length,
               unsigned char *reply, size_t capacity) {
    struct service *s = state;
    unsigned char q[64];
    uint32_t op, window, offset, value, strobe, budget, status = OK, flags = 0;
    uint32_t data = 0, response = 0;
    uint64_t transaction, start, finish, deadline;
    int result;
    if (!s || !request || !reply || capacity < 64 || !s->now || !s->exchange) return -1;
    if (length != 64 || memcmp(request, "HRC1\x01\x00", 6)) return 0;
    memcpy(q, request, sizeof(q));
    op = (uint32_t)q[6] | ((uint32_t)q[7] << 8);
    transaction = u64(q + 24); window = u32(q + 32); offset = u32(q + 36);
    value = u32(q + 40); strobe = u32(q + 44); budget = u32(q + 48);
    if (u64(q + 8) != s->instance) status = INSTANCE;
    else if (u64(q + 16) != s->session) status = SESSION;
    else if (s->busy) { status = FAULTED; s->faulted = 1; }
    else if (s->faulted) status = FAULTED;
    else if (!transaction || s->transaction == UINT64_MAX || transaction != s->transaction + 1) {
        status = SEQUENCE; s->faulted = 1;
    } else {
        /* Consume once before validation/backend: no replay of an uncertain write. */
        s->transaction = transaction;
        if ((op != 1 && op != 2) || u32(q + 52) || u32(q + 56) || u32(q + 60) ||
            !budget || budget > 25000 || (op == 1 && (value || strobe)) || (op == 2 && strobe != 15)) status = BAD_REQUEST;
        else if (!hrc_offset_allowed(op, window, offset)) status = OFFSET;
        else {
            start = s->now(s->context);
            if (start < s->last_time || start > UINT64_MAX - budget) status = CLOCK;
            else {
                s->last_time = start; deadline = start + budget; s->busy = 1; flags = 1;
                result = s->exchange(s->context, op, window, offset, value, strobe, deadline, &data, &response);
                finish = s->now(s->context); s->busy = 0;
                if (result || response > 3) status = BACKEND;
                else {
                    flags |= 2;
                    if (s->faulted) status = FAULTED;
                    else if (finish < start) status = CLOCK;
                    else if (finish >= deadline) status = DEADLINE;
                }
                s->last_time = finish;
                if (response) s->faulted = 1;
            }
        }
        if (status) s->faulted = 1;
    }
    memset(reply, 0, 64); memcpy(reply, q, 40); memcpy(reply, "HRA1", 4);
    put32(reply + 40, op == 1 ? data : 0); put32(reply + 44, response);
    put32(reply + 48, status); put32(reply + 52, flags);
    return 64;
}
