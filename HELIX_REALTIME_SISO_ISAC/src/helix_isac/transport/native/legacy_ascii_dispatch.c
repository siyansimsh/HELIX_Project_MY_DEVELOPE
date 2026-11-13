#include "legacy_ascii_candidate.h"
/* These prototypes follow the handler definitions, not the original parser's
 * incompatible extern int declarations for the two void trigger functions. */
extern void initPlatform(void);
extern int setNCOfreq(convData_t *);
extern int setNyquistZone(convData_t *);
extern int setQMCsettings(convData_t *);
extern int writeReg(convData_t *);
extern int readReg(convData_t *);
extern int setFreezeCal(convData_t *);
extern void triggerTX(convData_t *);
extern void triggerRX(convData_t *);
extern int loadSSB(convData_t *);
extern int changeTXsplit(convData_t *);
extern int changeRXsplit(convData_t *);
extern int enableRX(convData_t *);
extern void configUDPServer(convData_t *);

int hcp_run_legacy(const unsigned char *input,size_t length){
 struct hcp_parsed p;int status=hcp_parse(input,length,&p);
 if(status==HCP_EMPTY)return SUCCESS;
 if(status)return status;
 switch(p.command){
  case HCP_INIT_PLATFORM:initPlatform();break;
  case HCP_SET_NCO_FREQ:status=setNCOfreq(p.arguments);break;
  case HCP_SET_NYQUIST_ZONE:status=setNyquistZone(p.arguments);break;
  case HCP_SET_QMC:status=setQMCsettings(p.arguments);break;
  case HCP_WRITE_REG:status=writeReg(p.arguments);break;
  case HCP_READ_REG:status=readReg(p.arguments);break;
  case HCP_FREEZE_CAL:status=setFreezeCal(p.arguments);break;
  case HCP_TRIGGER_TX:triggerTX(p.arguments);break;
  case HCP_TRIGGER_RX:triggerRX(p.arguments);break;
  case HCP_LOAD_SSB:status=loadSSB(p.arguments);break;
  case HCP_CHANGE_TX_SPLIT:status=changeTXsplit(p.arguments);break;
  case HCP_CHANGE_RX_SPLIT:status=changeRXsplit(p.arguments);break;
  case HCP_ENABLE_RX:status=enableRX(p.arguments);break;
  case HCP_CONFIG_UDP:configUDPServer(p.arguments);break;
  default:return ERROR_CMD_UNDEF;
 }
 return status?ERROR_EXECUTE:SUCCESS;
}
