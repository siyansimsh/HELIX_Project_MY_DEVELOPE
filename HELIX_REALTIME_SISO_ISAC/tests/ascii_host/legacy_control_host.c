/* Same-run fixture only. Original readReg body calls these instrumented Host
 * functions. No physical MMIO, GPIO, network, RF or blocking delay is linked. */
#include "legacy_ascii_candidate.h"
#include <stdint.h>
static u64 address;
static u32 value,reads,replies,unexpected;
void hc_host_reset(void){address=0;value=reads=replies=unexpected=0;}
void Xil_Out32(u64 a,u32 v){(void)a;(void)v;++unexpected;}
u32 Xil_In32(u64 a){address=a;++reads;return UINT32_C(0xcafe0000)^(u32)a;}
int xil_printf(const char *format,...){(void)format;return 0;}
int sendUDPcmd(u32 v){value=v;++replies;return SUCCESS;}
int set_gpio(int pin,int v){(void)pin;(void)v;++unexpected;return -1;}
int usleep(unsigned int delay){(void)delay;++unexpected;return 0;}
int hc_host_result(u64 *a,u32 *v,u32 *r,u32 *s){
 if(!a || !v || !r || !s)return -1;
 *a=address;*v=value;*r=reads;*s=replies;return unexpected?-1:0;
}
int setNCOfreq(convData_t *a){(void)a;++unexpected;return -1;}
int setNyquistZone(convData_t *a){(void)a;++unexpected;return -1;}
int setQMCsettings(convData_t *a){(void)a;++unexpected;return -1;}
int setFreezeCal(convData_t *a){(void)a;++unexpected;return -1;}
void triggerTX(convData_t *a){(void)a;++unexpected;}
void triggerRX(convData_t *a){(void)a;++unexpected;}
int loadSSB(convData_t *a){(void)a;++unexpected;return -1;}
int changeTXsplit(convData_t *a){(void)a;++unexpected;return -1;}
int changeRXsplit(convData_t *a){(void)a;++unexpected;return -1;}
int enableRX(convData_t *a){(void)a;++unexpected;return -1;}
void configUDPServer(convData_t *a){(void)a;++unexpected;}
