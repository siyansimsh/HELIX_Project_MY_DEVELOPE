/* One actual RX owner, retained HCT and original readReg/writeReg bodies.
 * Every DMA/cache/device/handler hook here is explicitly a Host fake. */
#include "ps_rx_dispatch.h"
#include "legacy_ascii_candidate.h"
#include <stdint.h>
struct adapter {
 struct hpr_dispatch dispatch;
 unsigned char output[128];
 uint64_t address;
 uint32_t value,reads,writes,replies,unexpected,calls,mode,observed_state;
 size_t actual_length;
};
static struct adapter *executing;
void Xil_Out32(u64 a,u32 v){if(executing){executing->address=a;executing->value=v;++executing->writes;}}
u32 Xil_In32(u64 a){if(executing){executing->address=a;++executing->reads;}return UINT32_C(0xcafe0000)^(u32)a;}
int xil_printf(const char *format,...){(void)format;return 0;}
int sendUDPcmd(u32 value){if(!executing)return -1;executing->value=value;++executing->replies;return SUCCESS;}
int set_gpio(int pin,int value){(void)pin;(void)value;if(executing)++executing->unexpected;return -1;}
int usleep(unsigned int delay){(void)delay;if(executing)++executing->unexpected;return 0;}
#define STUB_INT(name) int name(convData_t *p){(void)p;if(executing)++executing->unexpected;return -1;}
#define STUB_VOID(name) void name(convData_t *p){(void)p;if(executing)++executing->unexpected;}
STUB_INT(setNCOfreq) STUB_INT(setNyquistZone) STUB_INT(setQMCsettings) STUB_INT(setFreezeCal)
STUB_INT(loadSSB) STUB_INT(changeTXsplit) STUB_INT(changeRXsplit) STUB_INT(enableRX)
STUB_VOID(triggerTX) STUB_VOID(triggerRX) STUB_VOID(configUDPServer)
static int consume(void *context,const unsigned char *input,size_t length,uint32_t *value,uint32_t *present){
 struct adapter *a=context;int status;
 ++a->calls;a->observed_state=a->dispatch.rx->state;a->actual_length=length;
 a->replies=0;executing=a;
 if(a->mode==1){(void)hpr_stop(&a->dispatch);executing=0;return -1;}
 if(a->mode==2){(void)hpr_arm(&a->dispatch);executing=0;return -1;}
 status=hcp_run_legacy(input,length);executing=0;
 *value=a->value;*present=a->mode==3?2U:a->replies;
 return a->mode==4?-1:status || a->unexpected;
}
size_t hpr_host_size(void){return sizeof(struct adapter);}
void *hpr_host_dispatch(void *context){struct adapter *a=context;return &a->dispatch;}
void *hpr_host_output(void *context){struct adapter *a=context;return a->output;}
int hpr_host_init(void *context,struct hdrx_owner *rx,void *transaction,int alias){
 struct adapter *a=context;
 return hpr_init(&a->dispatch,rx,transaction,alias?rx->buffer:a->output,sizeof(a->output),consume,a);
}
void hpr_host_mode(void *context,uint32_t mode){struct adapter *a=context;a->mode=mode;}
uint64_t hpr_host_info(void *context,uint32_t field){
 struct adapter *a=context;struct hpr_dispatch *s=&a->dispatch;
 switch(field){
 case 0:return s->phase;case 1:return s->fault;case 2:return a->calls;
 case 3:return a->reads;case 4:return a->writes;case 5:return a->actual_length;
 case 6:return a->observed_state;case 7:return s->ascii_dispatched;
 case 8:return s->ascii_no_reply;case 9:return s->control_dispatched;
 case 10:return s->reply_completed;case 11:return s->failed_pending;
 case 12:return a->address;case 13:return a->value;default:return 0;
 }
}
