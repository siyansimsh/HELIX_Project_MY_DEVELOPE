#include "legacy_ascii_candidate.h"
#include <errno.h>
#include <limits.h>
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

struct command { const char *name,*types; };
/* Order/grammar checked against the pinned original table before compilation. */
static const struct command commands[] = {
 {"initPlatform",""}, {"setNCOfreq","uuudi"}, {"setNyquistZone","uuuu"},
 {"setQMCsettings","uuuud"}, {"writeReg","li"}, {"readReg","l"},
 {"setFreezeCal","i"}, {"triggerTX","u"}, {"triggerRX","uuuuu"},
 {"loadSSB","u"}, {"changeTXsplit","u"}, {"changeRXsplit","u"},
 {"enableRX","u"}, {"configUDPServer","uu"}
};
_Static_assert(sizeof(commands)/sizeof(commands[0])==HCP_COMMAND_COUNT,"command count");
_Static_assert(sizeof(int)==4 && sizeof(u32)==4 && sizeof(u64)==8,"legacy ABI widths");
_Static_assert(INT_MIN==(-2147483647-1),"legacy signed register value representation");

static int delimiter(unsigned char c){return c==' ' || c==',' || c=='\t' || c=='\r' || c=='\n';}
static unsigned char lower(unsigned char c){return c>='A' && c<='Z'?(unsigned char)(c+('a'-'A')):c;}
static int equal_name(const char *a,const char *b){
 while(*a && *b){if(lower((unsigned char)*a)!=lower((unsigned char)*b))return 0;++a;++b;}
 return *a==*b;
}
static int convert(const char *token,char type,int register_bits,convData_t *out){
 char *end;unsigned long long u;long long i;double d;
 errno=0;
 if(type=='d'){
  d=strtod(token,&end);
  if(end==token || *end || errno || !isfinite(d))return HCP_VALUE_ERROR;
  out->d=d;return SUCCESS;
 }
 if(type=='i' && !register_bits){
  i=strtoll(token,&end,0);
  if(end==token || *end || errno || i<INT32_MIN || i>INT32_MAX)return HCP_VALUE_ERROR;
  out->i=(int)i;return SUCCESS;
 }
 if(register_bits && token[0]=='-'){
  i=strtoll(token,&end,0);
  if(end==token || *end || errno || i<INT32_MIN || i>0)return HCP_VALUE_ERROR;
  out->i=(int)i;return SUCCESS;
 }
 if(token[0]=='-')return HCP_VALUE_ERROR;
 u=strtoull(token,&end,0);
 if(end==token || *end || errno || (type!='l' && u>UINT32_MAX))return HCP_VALUE_ERROR;
 if(type=='l')out->l=(u64)u;
 else if(register_bits){
  uint32_t bits=(uint32_t)u;
  /* Host cmd_manager::writeReg formats uint32 as unsigned decimal although the
   * legacy table says i. Preserve all 32 bits without an out-of-range cast. */
  memcpy(&out->i,&bits,sizeof(bits));
 }else out->u=(u32)u;
 return SUCCESS;
}
int hcp_parse(const unsigned char *input,size_t length,struct hcp_parsed *output){
 char local[BUF_MAX_LEN],*tokens[HCP_MAX_ARGS+1];size_t n=0,j,k,required;
 struct hcp_parsed parsed;
 if(!input || !output || !length || length>=sizeof(local))return HCP_INPUT_ERROR;
 for(j=0;j<length;++j){
  if(!input[j] || input[j]>126 || (input[j]<32 && !delimiter(input[j])))return HCP_INPUT_ERROR;
  local[j]=(char)input[j];
 }
 local[length]=0;
 j=0;
 while(j<length){
  while(j<length && delimiter((unsigned char)local[j]))local[j++]=0;
  if(j==length)break;
  if(n==sizeof(tokens)/sizeof(tokens[0]))return ERROR_NUM_ARGS;
  tokens[n++]=local+j;
  while(j<length && !delimiter((unsigned char)local[j]))++j;
 }
 if(!n)return HCP_EMPTY;
 for(k=0;k<sizeof(commands)/sizeof(commands[0]);++k)if(equal_name(tokens[0],commands[k].name))break;
 if(k==sizeof(commands)/sizeof(commands[0]))return ERROR_CMD_UNDEF;
 required=strlen(commands[k].types);
 if(n!=required+1)return ERROR_NUM_ARGS;
 memset(&parsed,0,sizeof(parsed));parsed.command=(enum hcp_command_id)k;parsed.count=required;
 for(j=0;j<required;++j){
  int status=convert(tokens[j+1],commands[k].types[j],k==HCP_WRITE_REG && j==1,&parsed.arguments[j]);
  if(status)return status;
 }
 memcpy(output,&parsed,sizeof(parsed));return SUCCESS;
}
