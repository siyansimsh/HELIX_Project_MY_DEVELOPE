// Offline-only LD_PRELOAD endpoint shim for the P3 continuous session.
//
// The physical session links the unmodified 11/11 objects, whose UDP sockets
// bind INADDR_ANY:10000/10001/10002 and talk to 192.168.5.128 on the same
// ports. For offline tests this shim (a) binds those three local ports as
// ephemeral ports instead, (b) redirects datagrams addressed to the board to
// the emulator on 127.0.0.1, and (c) rewrites the emulator's source address
// back to the board address, so the binary's own source checks still run.
//
// It refuses to load unless HELIX_P3_OFFLINE_SHIM_MAP is set, and the session
// binary refuses physical mode whenever LD_PRELOAD is present.
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <fcntl.h>
#include <stdarg.h>
#include <sys/mman.h>
#include <dlfcn.h>
#include <errno.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

#define BOARD_IP "192.168.5.128"
#define EMULATOR_IP "127.0.0.1"
#define PORTS 3
static const int board_ports[PORTS] = {10000, 10001, 10002};
static int emulator_ports[PORTS];
static int loaded = 0;

int helix_p3_offline_shim_active(void) { return loaded; }

__attribute__((constructor)) static void shim_init(void) {
    const char* map = getenv("HELIX_P3_OFFLINE_SHIM_MAP");
    if (!map || sscanf(map, "%d,%d,%d", &emulator_ports[0], &emulator_ports[1], &emulator_ports[2]) != 3) {
        fprintf(stderr, "HELIX_P3_OFFLINE_SHIM: map missing; refusing to run\n");
        _exit(97);
    }
    for (int i = 0; i < PORTS; ++i)
        if (emulator_ports[i] <= 1024 || emulator_ports[i] > 65535) {
            fprintf(stderr, "HELIX_P3_OFFLINE_SHIM: emulator port out of range\n");
            _exit(97);
        }
    loaded = 1;
}

static int board_index(const struct sockaddr_in* a) {
    struct in_addr board;
    inet_pton(AF_INET, BOARD_IP, &board);
    if (a->sin_family != AF_INET || a->sin_addr.s_addr != board.s_addr) return -1;
    for (int i = 0; i < PORTS; ++i)
        if (ntohs(a->sin_port) == board_ports[i]) return i;
    return -2;  // board address on an unknown port: never forwarded
}

int bind(int fd, const struct sockaddr* addr, socklen_t len) {
    static int (*real)(int, const struct sockaddr*, socklen_t);
    if (!real) real = dlsym(RTLD_NEXT, "bind");
    if (addr && addr->sa_family == AF_INET && len >= sizeof(struct sockaddr_in)) {
        struct sockaddr_in local = *(const struct sockaddr_in*)addr;
        for (int i = 0; i < PORTS; ++i)
            if (ntohs(local.sin_port) == board_ports[i]) {
                local.sin_port = 0;
                inet_pton(AF_INET, EMULATOR_IP, &local.sin_addr);
                return real(fd, (struct sockaddr*)&local, sizeof(local));
            }
    }
    return real(fd, addr, len);
}

ssize_t sendto(int fd, const void* buf, size_t n, int flags, const struct sockaddr* addr, socklen_t len) {
    static ssize_t (*real)(int, const void*, size_t, int, const struct sockaddr*, socklen_t);
    if (!real) real = dlsym(RTLD_NEXT, "sendto");
    if (addr && addr->sa_family == AF_INET && len >= sizeof(struct sockaddr_in)) {
        const int i = board_index((const struct sockaddr_in*)addr);
        if (i == -2) { errno = EHOSTUNREACH; return -1; }
        if (i >= 0) {
            struct sockaddr_in emu;
            memset(&emu, 0, sizeof(emu));
            emu.sin_family = AF_INET;
            emu.sin_port = htons(emulator_ports[i]);
            inet_pton(AF_INET, EMULATOR_IP, &emu.sin_addr);
            return real(fd, buf, n, flags, (struct sockaddr*)&emu, sizeof(emu));
        }
        // Any other non-loopback destination is refused offline.
        const struct sockaddr_in* a = (const struct sockaddr_in*)addr;
        if ((ntohl(a->sin_addr.s_addr) >> 24) != 127) { errno = EHOSTUNREACH; return -1; }
    }
    return real(fd, buf, n, flags, addr, len);
}

// The 11/11 preflight resolves 192.168.5.128 through /proc/net/route and
// requires enp2s0 (the lab link is UP only during a lab session). Offline, the
// route table is replaced by a one-route table; NIC counters/MTU are still the
// real enp2s0 sysfs files.
static int is_route(const char* path) { return path && strcmp(path, "/proc/net/route") == 0; }
static int route_fd(void) {
    const char table[] =
        "Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT\n"
        "enp2s0\t0005A8C0\t00000000\t0001\t0\t0\t0\t00FFFFFF\t0\t0\t0\n";
    int fd = memfd_create("helix_p3_offline_route", MFD_CLOEXEC);
    if (fd < 0) return -1;
    if (write(fd, table, sizeof(table) - 1) != (ssize_t)(sizeof(table) - 1)) { close(fd); return -1; }
    lseek(fd, 0, SEEK_SET);
    return fd;
}
#define OPEN_WRAPPER(name)                                                     \
int name(const char* path, int flags, ...) {                                   \
    static int (*real)(const char*, int, ...);                                 \
    if (!real) real = dlsym(RTLD_NEXT, #name);                                 \
    mode_t mode = 0;                                                           \
    if (flags & O_CREAT) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); } \
    if (is_route(path)) return route_fd();                                     \
    return real(path, flags, mode);                                            \
}
OPEN_WRAPPER(open)
OPEN_WRAPPER(open64)
#define OPENAT_WRAPPER(name)                                                   \
int name(int dir, const char* path, int flags, ...) {                          \
    static int (*real)(int, const char*, int, ...);                            \
    if (!real) real = dlsym(RTLD_NEXT, #name);                                 \
    mode_t mode = 0;                                                           \
    if (flags & O_CREAT) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); } \
    if (is_route(path)) return route_fd();                                     \
    return real(dir, path, flags, mode);                                       \
}
OPENAT_WRAPPER(openat)
OPENAT_WRAPPER(openat64)
#define FOPEN_WRAPPER(name)                                                    \
FILE* name(const char* path, const char* mode) {                               \
    static FILE* (*real)(const char*, const char*);                            \
    if (!real) real = dlsym(RTLD_NEXT, #name);                                 \
    if (is_route(path)) { int fd = route_fd(); return fd < 0 ? NULL : fdopen(fd, "r"); } \
    return real(path, mode);                                                   \
}
FOPEN_WRAPPER(fopen)
FOPEN_WRAPPER(fopen64)

ssize_t recvmsg(int fd, struct msghdr* msg, int flags) {
    static ssize_t (*real)(int, struct msghdr*, int);
    if (!real) real = dlsym(RTLD_NEXT, "recvmsg");
    const ssize_t r = real(fd, msg, flags);
    if (r >= 0 && msg && msg->msg_name && msg->msg_namelen >= sizeof(struct sockaddr_in)) {
        struct sockaddr_in* src = (struct sockaddr_in*)msg->msg_name;
        struct in_addr emu;
        inet_pton(AF_INET, EMULATOR_IP, &emu);
        if (src->sin_family == AF_INET && src->sin_addr.s_addr == emu.s_addr)
            for (int i = 0; i < PORTS; ++i)
                if (ntohs(src->sin_port) == emulator_ports[i]) {
                    inet_pton(AF_INET, BOARD_IP, &src->sin_addr);
                    src->sin_port = htons(board_ports[i]);
                    break;
                }
    }
    return r;
}
