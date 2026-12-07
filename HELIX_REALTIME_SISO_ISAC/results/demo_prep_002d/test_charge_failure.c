/* Localhost-only fault injection for the reservation fsync immediately before RF. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int fsync(int fd) {
    static int seen;
    static int (*original)(int);
    if (!original) original=dlsym(RTLD_NEXT,"fsync");
    char proc[48],target[4096];
    snprintf(proc,sizeof(proc),"/proc/self/fd/%d",fd);
    ssize_t n=readlink(proc,target,sizeof(target)-1);
    if (n>=0 && getenv("HELIX_P3_OFFLINE_SHIM_MAP")) {
        target[n]='\0';
        const char* wanted=getenv("HELIX_TEST_RESERVATION_PATH");
        if (wanted && strcmp(target,wanted)==0 && ++seen==2) {
            errno=EIO;
            return -1;
        }
    }
    return original(fd);
}
