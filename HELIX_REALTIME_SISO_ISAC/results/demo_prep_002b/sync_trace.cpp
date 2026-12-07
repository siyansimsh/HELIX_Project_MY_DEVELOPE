// Link with --wrap=fsync. Trace the native executable's calls, including its static libraries.
#include <unistd.h>
#include <fcntl.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <cerrno>
#include <limits.h>
#include <stdexcept>
#include <string>
#include <vector>
extern "C" int __real_fsync(int);

static long long clock_ns() {
    timespec now{};
    clock_gettime(CLOCK_MONOTONIC,&now);
    return now.tv_sec*1000000000LL+now.tv_nsec;
}
static FILE* trace() {
    static FILE* fp=[] {
        const char* path=getenv("HELIX_TDM_SYNC_TRACE");
        return path ? fopen(path,"wx") : nullptr;
    }();
    return fp;
}
static int timed_sync(int fd, const char* path) {
    const auto start=clock_ns();
    int rc=__real_fsync(fd), error=errno;
    if(auto f=trace()) fprintf(f,"%lld\t%lld\t%d\t%s\n",start,clock_ns(),rc,path);
    errno=error;
    return rc;
}
#ifdef OFFLINE_SYNC_EXPERIMENT
// Only the benchmark executable has this code. Never defer auth, STOP or native receipts.
struct Deferred {
    std::vector<std::pair<int,std::string>> fds;
    int flush() {
        int error=0;
        for(const auto& item:fds) {
            if(timed_sync(item.first,item.second.c_str())) error=errno;
            close(item.first);
        }
        fds.clear(); if(error){errno=error;return -1;} return 0;
    }
    ~Deferred(){ if(flush()) _exit(76); }
};
#endif
extern "C" int __wrap_fsync(int fd) {
    char proc[64],name[PATH_MAX];
    snprintf(proc,sizeof(proc),"/proc/self/fd/%d",fd);
    const auto n=readlink(proc,name,sizeof(name)-1);
    if(n<0) return __real_fsync(fd);
    name[n]='\0';
#ifdef OFFLINE_SYNC_EXPERIMENT
    static Deferred pending;
    const char* policy=getenv("HELIX_OFFLINE_SYNC_POLICY");
    if(policy && strcmp(policy,"file")!=0 && strstr(name,"/bench/") && strstr(name,"/p3_run/Burst_")) {
        const char *base=strrchr(name,'/')+1;
        if(strncmp(base,"Packet_",7)==0 && strstr(base,".bin") || strncmp(base,"Grid_",5)==0 || strcmp(base,"raw")==0) {
            int copy=dup(fd);
            if(copy<0) return -1;
            pending.fds.emplace_back(copy,name);
            return 0;
        }
        if(strcmp(policy,"burst")==0 && strncmp(base,"BURST.tmp",9)==0 && pending.flush()) return -1;
    }
    if(policy && strcmp(policy,"session")==0 && strstr(name,"/p3_run/P3_SESSION_RECEIPT.json") && pending.flush()) return -1;
#endif
    return timed_sync(fd,name);
}
