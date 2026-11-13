#include "axi_completion.h"
#include <stddef.h>
static uint64_t u64(const uint32_t *p) { return p[0]|((uint64_t)p[1]<<32); }
int axp_decode(const uint32_t b[24], uint64_t nonce, uint64_t tag,
               uint32_t op, uint32_t window, uint32_t offset,
               uint32_t value, uint32_t strobe, uint32_t budget,
               uint32_t faults, uint32_t *data, uint32_t *response) {
    uint32_t mask,flags;unsigned int i;
    if(!b || !data || !response || !nonce || !tag || (op!=1 && op!=2) || window<1 || window>3 ||
       offset>=4096 || (offset&3u) || budget<2 || (op==1 && (value || strobe)) || (op==2 && strobe!=15)) return -1;
    if(b[0]!=0x31545841u || b[1]!=0x00010018u || u64(b+4)!=nonce || u64(b+6)!=tag ||
       b[8]!=window || b[9]!=op || b[10]!=offset || b[11]!=value || b[12]!=strobe || b[13]!=budget) return -2;
    for(i=18;i<24;++i)if(b[i])return -2;
    if(b[2]!=0 || !b[14] || b[14]>budget || b[15]>3 || b[15]==1 || (faults&~64u)) return -3;
    if((b[15]==0 && faults) || (b[15]!=0 && faults!=64)) return -3;
    mask=op==2?11u:20u;
    flags=1u|(mask<<1)|128u|(op==2?64u:0u)|((op==1 && b[15]==0)?256u:0u);
    if(b[17]!=mask || b[3]!=flags || (op==2 && b[16])) return -4;
    *data=b[16];*response=b[15];
    return 0;
}
