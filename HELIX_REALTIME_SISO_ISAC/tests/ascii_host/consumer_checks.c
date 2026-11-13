/* Original readReg/writeReg/initPlatform bodies are linked from the pinned
 * parser TU. Every device/GPIO/send/delay and all other command handlers below
 * are instrumented Host functions. No hardware library or socket is linked. */
#include "legacy_ascii_candidate.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned int calls,reads,writes,replies,gpios,delays,checks;
static unsigned int handler;
static u64 address;
static u32 value;
static int fail_handler;
static convData_t captured[HCP_MAX_ARGS];
static void reset(void){calls=reads=writes=replies=gpios=delays=0;handler=99;address=0;value=0;memset(captured,0,sizeof(captured));}
void Xil_Out32(u64 a,u32 v){++calls;++writes;handler=HCP_WRITE_REG;address=a;value=v;}
u32 Xil_In32(u64 a){++calls;++reads;handler=HCP_READ_REG;address=a;return UINT32_C(0xcafe0000)^(u32)a;}
int xil_printf(const char *format,...){(void)format;return 0;}
int sendUDPcmd(u32 v){++calls;++replies;value=v;return SUCCESS;}
int set_gpio(int pin,int v){(void)pin;(void)v;++calls;++gpios;handler=HCP_INIT_PLATFORM;return 0;}
int usleep(unsigned int delay){assert(delay==10);++calls;++delays;return 0;}
static int capture(unsigned int h,convData_t *a){++calls;handler=h;memcpy(captured,a,sizeof(captured));return fail_handler;}
int setNCOfreq(convData_t *a){return capture(HCP_SET_NCO_FREQ,a);}
int setNyquistZone(convData_t *a){return capture(HCP_SET_NYQUIST_ZONE,a);}
int setQMCsettings(convData_t *a){return capture(HCP_SET_QMC,a);}
int setFreezeCal(convData_t *a){return capture(HCP_FREEZE_CAL,a);}
void triggerTX(convData_t *a){(void)capture(HCP_TRIGGER_TX,a);}
void triggerRX(convData_t *a){(void)capture(HCP_TRIGGER_RX,a);}
int loadSSB(convData_t *a){return capture(HCP_LOAD_SSB,a);}
int changeTXsplit(convData_t *a){return capture(HCP_CHANGE_TX_SPLIT,a);}
int changeRXsplit(convData_t *a){return capture(HCP_CHANGE_RX_SPLIT,a);}
int enableRX(convData_t *a){return capture(HCP_ENABLE_RX,a);}
void configUDPServer(convData_t *a){(void)capture(HCP_CONFIG_UDP,a);}

static int run(const char *s){return hcp_run_legacy((const unsigned char *)s,strlen(s));}
static void reject(const unsigned char *data,size_t length,int expected){
 struct hcp_parsed p,before;unsigned char *copy=malloc(length?length:1);
 assert(copy);if(length)memcpy(copy,data,length);memset(&p,0xa5,sizeof(p));before=p;reset();
 assert(hcp_parse(data,length,&p)==expected && !memcmp(&p,&before,sizeof(p)));
 assert(hcp_run_legacy(data,length)==(expected==HCP_EMPTY?SUCCESS:expected));
 assert(!calls && (!length || !memcmp(data,copy,length)));free(copy);++checks;
}
static void selftest(void){
 const char *valid[]={"initPlatform \n","setNCOfreq 0 1 2 -4900.125 -1 \n",
  "setNyquistZone 0 1 2 3","setQMCsettings 1 2 3 1 0.75","writeReg 0xFFFFFFFFFFFFFFFF 4294967295",
  "readReg 0x100000000","setFreezeCal -2147483648","triggerTX 4294967295","triggerRX 8 1 1 3 42",
  "loadSSB 16","changeTXsplit 4","changeRXsplit 4","enableRX 0","configUDPServer 4096 8192"};
 const struct {const char *s;int code;} bad[]={
  {"unknown 1",ERROR_CMD_UNDEF},{"readReg",ERROR_NUM_ARGS},{"readReg 0 1",ERROR_NUM_ARGS},
  {"readReg -1",HCP_VALUE_ERROR},{"readReg 18446744073709551616",HCP_VALUE_ERROR},
  {"triggerRX 8 0 0 0",ERROR_NUM_ARGS},{"triggerRX 8 0 0 0 1 2",ERROR_NUM_ARGS},
  {"triggerTX -1",HCP_VALUE_ERROR},{"triggerTX 4294967296",HCP_VALUE_ERROR},
  {"triggerTX +",HCP_VALUE_ERROR},{"triggerTX 08",HCP_VALUE_ERROR},{"readReg 0x",HCP_VALUE_ERROR},
  {"triggerTX 1junk",HCP_VALUE_ERROR},{"setFreezeCal 2147483648",HCP_VALUE_ERROR},
  {"setFreezeCal -2147483649",HCP_VALUE_ERROR},{"writeReg 0 -2147483649",HCP_VALUE_ERROR},
  {"writeReg 0 4294967296",HCP_VALUE_ERROR},{"setNCOfreq 0 1 2 NaN 1",HCP_VALUE_ERROR},
  {"setNCOfreq 0 1 2 inf 1",HCP_VALUE_ERROR},{"setQMCsettings 0 1 2 1 1e999",HCP_VALUE_ERROR},
  {"setQMCsettings 0 1 2 1 1e-999",HCP_VALUE_ERROR},{" \t,\r\n",HCP_EMPTY}
 };
 struct hcp_parsed parsed;size_t i;unsigned char padded[132],embedded[]={'r','e','a','d','R','e','g',0,' ','0'};
 for(i=0;i<sizeof(valid)/sizeof(valid[0]);++i){
  reset();assert(hcp_parse((const unsigned char *)valid[i],strlen(valid[i]),&parsed)==SUCCESS);
  assert((size_t)parsed.command==i && run(valid[i])==SUCCESS && handler==i);++checks;
  if(i==HCP_INIT_PLATFORM)assert(gpios==5 && delays==1 && replies==1);
  if(i==HCP_WRITE_REG)assert(address==UINT64_MAX && value==UINT32_MAX && writes==1 && replies==0);
  if(i==HCP_READ_REG)assert(address==UINT64_C(0x100000000) && reads==1 && replies==1);
  if(i==HCP_TRIGGER_RX)assert(captured[0].u==8 && captured[3].u==3 && captured[4].l==42);
  if(i==HCP_SET_NCO_FREQ)assert(captured[3].d==-4900.125 && captured[4].i==-1);
 }
 assert(run("WRITEreg, 0x12345678, -1\r\n")==SUCCESS && value==UINT32_MAX);++checks;
 for(i=0;i<sizeof(bad)/sizeof(bad[0]);++i)reject((const unsigned char *)bad[i].s,strlen(bad[i].s),bad[i].code);
 memset(padded,' ',sizeof(padded));memcpy(padded,"readReg 0",9);reset();
 assert(hcp_run_legacy(padded,127)==SUCCESS && reads==1);++checks;
 reject(padded,128,HCP_INPUT_ERROR);reject(padded,0,HCP_INPUT_ERROR);reject(embedded,sizeof(embedded),HCP_INPUT_ERROR);
 padded[0]=127;reject(padded,1,HCP_INPUT_ERROR);padded[0]=0xff;reject(padded,1,HCP_INPUT_ERROR);
 reset();assert(hcp_parse(NULL,1,&parsed)==HCP_INPUT_ERROR && hcp_parse(padded,1,NULL)==HCP_INPUT_ERROR && !calls);++checks;
 /* Capacity has a valid residual trigger but actual received bytes end first. */
 memcpy(padded,"readReg 4 triggerTX 8192",23);reset();assert(hcp_run_legacy(padded,9)==SUCCESS && reads==1 && address==4);++checks;
 fail_handler=7;reset();assert(run("loadSSB 8")==ERROR_EXECUTE && calls==1);fail_handler=0;++checks;
 /* Seeded arbitrary byte strings in exact allocations exercise length/NUL
  * boundaries under ASan. No command handler is called by this parser loop. */
 for(i=0;i<10000;++i){
  static uint32_t seed=UINT32_C(0xb57f9013);size_t j,n=i%133;int status;
  unsigned char *data=malloc(n?n:1);assert(data);reset();
  for(j=0;j<n;++j){seed=seed*UINT32_C(1664525)+UINT32_C(1013904223);data[j]=(unsigned char)(seed>>24);}
  status=hcp_parse(data,n,&parsed);assert(status>=0 && status<=HCP_EMPTY && !calls);free(data);
 }
 printf("{\"mode\":\"candidate_selftest\",\"checks\":%u,\"fuzz_inputs\":10000,\"commands\":14,\"hardware_accessed\":false}\n",checks);
}
static void consume(int count,char **paths){
 int i;for(i=0;i<count;++i){
  FILE *f=fopen(paths[i],"rb");long n;unsigned char *data;struct hcp_parsed parsed;
  assert(f && !fseek(f,0,SEEK_END));n=ftell(f);assert(n>0 && n<128 && !fseek(f,0,SEEK_SET));
  data=malloc((size_t)n);assert(data && fread(data,1,(size_t)n,f)==(size_t)n);fclose(f);reset();
  assert(hcp_parse(data,(size_t)n,&parsed)==SUCCESS && parsed.command==HCP_READ_REG);
  assert(hcp_run_legacy(data,(size_t)n)==SUCCESS && reads==1 && replies==1 && !writes && !gpios);
  printf("{\"index\":%d,\"length\":%ld,\"handler\":%u,\"address\":%llu,\"read_count\":%u,\"reply_count\":%u,\"reply_value\":%u}\n",
    i,n,handler,(unsigned long long)address,reads,replies,value);free(data);
 }
}
int main(int argc,char **argv){
 if(argc==2 && !strcmp(argv[1],"selftest")){selftest();return 0;}
 if(argc>2 && !strcmp(argv[1],"consume")){consume(argc-2,argv+2);return 0;}
 if(argc==3 && !strcmp(argv[1],"original")){
  char *data;
  if(!strcmp(argv[2],"overflow")){data=malloc(201);assert(data);memset(data,'x',200);data[200]=0;}
  else if(!strcmp(argv[2],"unterminated")){data=malloc(64);assert(data);memset(data,'x',64);}
  else {const char *s=!strcmp(argv[2],"known")?"readReg 0x0\n":"unknown 1\n";data=malloc(strlen(s)+1);assert(data);strcpy(data,s);}
  (void)cmdParse(data);free(data);return 0;
 }
 return 2;
}
