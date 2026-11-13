#include "dma_rx_control.h"
#include "control_transaction.h"

static int overlaps(uintptr_t a,size_t n,uintptr_t b,size_t m){return a<=b ? b-a<n : a-b<m;}
int hdrx_control(struct hdrx_owner *s,void *transaction,unsigned char *output,
                  size_t capacity,uint64_t *sequence){
 struct hdrx_view view;uintptr_t a=(uintptr_t)output,b,q=(uintptr_t)sequence;int code;
 if(!s || !transaction || !output || !sequence || capacity<96)return hdrx_poison(s,HDRX_CONTROL);
 b=(uintptr_t)s->buffer;
 /* No output may alias RX storage, including unused capacity/tail bytes. */
 if(a>UINTPTR_MAX-95 || q>UINTPTR_MAX-(sizeof(*sequence)-1) ||
    overlaps(a,96,b,s->capacity) || overlaps(q,sizeof(*sequence),b,s->capacity) ||
    overlaps(a,96,(uintptr_t)s,sizeof(*s)) || overlaps(q,sizeof(*sequence),(uintptr_t)s,sizeof(*s)) ||
    overlaps(a,96,q,sizeof(*sequence)))return hdrx_poison(s,HDRX_CONTROL);
 if(hdrx_take(s,&view))return -1;
 code=hct_handle(transaction,view.data,view.length,output,capacity,sequence);
 if(code!=96)return hdrx_poison(s,HDRX_CONTROL);
 if(hdrx_release(s,&view))return -1;
 return code;
}
