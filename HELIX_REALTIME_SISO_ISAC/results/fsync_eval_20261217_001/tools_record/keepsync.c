/* Measurement-only LD_PRELOAD for fsync_eval_20261217_001 group D (loopback native only).
   fsync() stays real for the sites the draft keeps strict, and returns 0 at once for every other site:
     N1  RF_RESERVATIONS.tsv            (RF ledger row before triggerTX)
     N9  authorizations/accepted_N.json (renewal accepted)
     N10 *.consumed, AUTHORIZATION_CLAIM.json, P3_SESSION_RECEIPT.json (authorization, terminal receipt)
     and the directory sync that exclusive_text() issues right after a kept file (same thread, parent dir).
   Every kept call is appended to $HELIX_FSYNC_KEEP_LOG (pid, path, rc). The path comes from /proc/self/fd.
   The native imports only fsync from libc (nm -D), so no other symbol is wrapped. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static __thread char last_dir[4096];

static int keep_name(const char *path) {
    const char *base = strrchr(path, '/');
    base = base ? base + 1 : path;
    size_t n = strlen(base);
    if (!strcmp(base, "RF_RESERVATIONS.tsv")) return 1;
    if (!strncmp(base, "accepted_", 9)) return 1;
    if (n > 9 && !strcmp(base + n - 9, ".consumed")) return 1;
    if (!strcmp(base, "AUTHORIZATION_CLAIM.json") || !strcmp(base, "P3_SESSION_RECEIPT.json")) return 1;
    return 0;
}

static void note(const char *path, int rc) {
    const char *log = getenv("HELIX_FSYNC_KEEP_LOG");
    if (!log) return;
    int fd = open(log, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644);
    if (fd < 0) return;
    char line[4200];
    int len = snprintf(line, sizeof line, "native\t%d\t%d\t%s\n", (int)getpid(), rc, path);
    if (len > 0) { ssize_t w = write(fd, line, (size_t)len); (void)w; }
    close(fd);
}

int fsync(int fd) {
    static int (*real)(int);
    if (!real) real = (int (*)(int))dlsym(RTLD_NEXT, "fsync");
    char link[64], path[4096];
    snprintf(link, sizeof link, "/proc/self/fd/%d", fd);
    ssize_t n = readlink(link, path, sizeof path - 1);
    if (n < 0) return real(fd);          /* unknown: stay strict */
    path[n] = 0;
    int keep = keep_name(path);
    int dir_follow = !keep && last_dir[0] && !strcmp(path, last_dir);
    if (!keep && !dir_follow) { last_dir[0] = 0; return 0; }
    int rc = real(fd);
    note(path, rc);
    /* Only a kept regular file arms the parent-directory rule, and only for the very next call. */
    struct stat st;
    if (keep && fstat(fd, &st) == 0 && S_ISREG(st.st_mode)) {
        snprintf(last_dir, sizeof last_dir, "%s", path);
        char *slash = strrchr(last_dir, '/');
        if (slash) *slash = 0; else last_dir[0] = 0;
    } else {
        last_dir[0] = 0;
    }
    return rc;
}
