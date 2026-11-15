/* Host fixture only. Keep the old SDK/DMA fixture and its baseline entrypoint.
 * hjt_attach selects real extracted handlers for one explicitly bound actor.
 * MMIO/delay/reply are callbacks; no physical address is dereferenced here. */
#ifdef HJT_EXTENDED_DMA0_FIXTURE
#include "HOST_DMA0_TRACE_FIXTURE.c"
#else
#include "dma0_binding_host.c"
#endif
#include "tx72_control_shim.h"
extern int readReg(convData_t *);
extern int writeReg(convData_t *);
extern void triggerTX(convData_t *);
typedef int (*hjt_read_fn)(void *,uint64_t,uint32_t *);
typedef int (*hjt_write_fn)(void *,uint64_t,uint32_t);
typedef int (*hjt_delay_fn)(void *,uint32_t);
static struct {
 hjt_read_fn read;hjt_write_fn write;hjt_delay_fn delay;void *context;
 uint32_t bound,busy,fault,commands,reads,writes,delays,replies,value,used,trace_exhausted;
 /* Test-only finite-run budget. The full control path needs >128 entries. */
 struct {uint64_t address;uint32_t kind,value;} events[4096];
} control;
#define HJT_EVENT_CAPACITY ((uint32_t)(sizeof(control.events)/sizeof(control.events[0])))
static void trace(uint32_t kind,uint64_t address,uint32_t value){
 if(control.used>=HJT_EVENT_CAPACITY){control.fault=1;control.trace_exhausted=1;return;}
 control.events[control.used].kind=kind;control.events[control.used].address=address;
 control.events[control.used++].value=value;
}
int hjt_configure(hjt_read_fn read,hjt_write_fn write,hjt_delay_fn delay,void *context){
 if(active || control.busy || !read || !write || !delay)return -1;
 memset(&control,0,sizeof(control));control.read=read;control.write=write;
 control.delay=delay;control.context=context;control.bound=1;return 0;
}
uint32_t hjt_control_read(uint64_t address){
 uint32_t value=0;
 if(!control.busy || control.fault)return 0;
 ++control.reads;
 if(control.read(control.context,address,&value)){control.fault=1;return 0;}
 trace(1,address,value);return value;
}
void hjt_control_write(uint64_t address,uint32_t value){
 if(!control.busy || control.fault)return;
 ++control.writes;trace(2,address,value);
 if(control.write(control.context,address,value))control.fault=1;
}
int hjt_capture_reply(uint32_t value){
 if(!control.busy || control.fault)return -1;
 ++control.replies;control.value=value;trace(3,0,value);
 if(control.replies>1)control.fault=1;
 return control.fault?-1:0;
}
int hjt_control_delay(unsigned int microseconds){
 if(!control.busy || control.fault)return -1;
 ++control.delays;trace(4,0,microseconds);
 if(control.delay(control.context,microseconds))control.fault=1;
 return control.fault?-1:0;
}
int hjt_ascii(void *p,const unsigned char *input,size_t length,uint32_t *value,uint32_t *reply){
 struct hcp_parsed parsed;int code=0;uint32_t needed;
 if(control.busy){control.fault=1;return -1;}
 if(active!=p || !control.bound || control.fault || !value || !reply || hcp_parse(input,length,&parsed))return -1;
 if(parsed.command!=HCP_READ_REG && parsed.command!=HCP_WRITE_REG && parsed.command!=HCP_TRIGGER_TX)return -1;
 if(parsed.command==HCP_TRIGGER_TX && (!parsed.arguments[0].u || parsed.arguments[0].u%8))return -1;
 if(parsed.command!=HCP_TRIGGER_TX && parsed.arguments[0].l%4)return -1;
 /* Refuse before callbacks if the complete command cannot be recorded. */
 needed=parsed.command==HCP_READ_REG?2U:parsed.command==HCP_WRITE_REG?1U:5U;
 if(control.used>HJT_EVENT_CAPACITY || needed>HJT_EVENT_CAPACITY-control.used){
  control.fault=1;control.trace_exhausted=1;return -1;
 }
 control.busy=1;control.replies=0;control.value=0;++control.commands;
 if(parsed.command==HCP_READ_REG)code=readReg(parsed.arguments);
 else if(parsed.command==HCP_WRITE_REG)code=writeReg(parsed.arguments);
 else triggerTX(parsed.arguments);
 control.busy=0;
 if(code || control.fault)return -1;
 if(control.replies!=(parsed.command==HCP_WRITE_REG?0U:1U)){control.fault=1;return -1;}
 *value=control.value;*reply=control.replies;return 0;
}
int hjt_attach(void *p,void *transaction){
 struct fixture *f=p;
 if(active!=f || !control.bound || control.fault || control.busy)return -1;
 if(hpr_init(&f->dispatch,f->view.rx,transaction,f->reply,sizeof(f->reply),hjt_ascii,f))return -1;
 return hms_init(&f->hms,&f->dispatch,f->view.tx,clock_now,f,25000);
}
uint64_t hjt_info(uint32_t field){
 switch(field){case 0:return control.bound;case 1:return control.busy;case 2:return control.fault;
 case 3:return control.commands;case 4:return control.reads;case 5:return control.writes;
 case 6:return control.delays;case 7:return control.replies;case 8:return control.used;
 case 9:return HJT_EVENT_CAPACITY;case 10:return control.trace_exhausted;default:return 0;}
}
uint64_t hjt_event(uint32_t index,uint32_t field){
 if(index>=control.used)return UINT64_MAX;
 return field==0?control.events[index].kind:field==1?control.events[index].address:control.events[index].value;
}
