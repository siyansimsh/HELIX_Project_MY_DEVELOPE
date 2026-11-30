/* Link the original A1 parser, read whitelist and watchdog command bodies.
 * Expose the selected handler via its downstream calls. No hardware is linked. */
#include "cmd_parser.h"
#include "a1_wd_owner.h"
#include <stdio.h>
#include <stdarg.h>

unsigned char observed[256];
unsigned int reply, reply_count;
static struct a1_wd_stats stats = {.toggles=123};
static void seen(const char *s) { snprintf((char*)observed, sizeof observed, "%s", s); }
int a1_platform_request_arm(void) { seen("wdArm"); return 0; }
unsigned a1_wd_get_state(void) { return 1; }
const struct a1_wd_stats *a1_wd_get_stats(void) { seen("wdStat"); return &stats; }
int a1_wd_pause(uint32_t ms) { snprintf((char*)observed,256,"wdPauseTest %u",ms); return 0; }
void a1_platform_print_stats(void) {}
int sendUDPcmd(u32 v) {reply=v; reply_count++; return 0;}
int xil_printf(const char *fmt, ...) {(void)fmt; return 0;}
uint32_t a1_mmio_read32(uintptr_t addr) {return (uint32_t)addr;}
u32 Xil_In32(u64 addr) {snprintf((char*)observed,256,"readReg %llx",(unsigned long long)addr); return 0x12345678;}
void Xil_Out32(u64 addr,u32 value) {seen("unexpected write");}
int set_gpio(int pin,int value) {seen("unexpected GPIO");return 0;}
int usleep(unsigned int delay) {return 0;}
#define OBS_ONE(n) int n(convData_t *a) {snprintf((char*)observed,256,#n " %u", a[0].u);return 0;}
OBS_ONE(loadSSB) OBS_ONE(changeRXsplit) OBS_ONE(enableRX)
int triggerRX(convData_t *a) {
    snprintf((char*)observed,256,"triggerRX %u %u %u %u %u",a[0].u,a[1].u,a[2].u,a[3].u,a[4].u);
    return sendUDPcmd(16);
}
#define UNUSED(n) int n(convData_t *a) {seen("unexpected " #n);return 1;}
UNUSED(setNCOfreq) UNUSED(setNyquistZone) UNUSED(setQMCsettings) UNUSED(setFreezeCal)
UNUSED(triggerTX) UNUSED(changeTXsplit)
void configUDPServer(convData_t *args) {seen("unexpected UDP config");}

int observe(char *buffer) {
    observed[0]=0; reply=0; reply_count=0;
    return cmdParse(buffer);
}
