#include "control_transaction.h"
#include "control_envelope.h"
#include "control_reply.h"
#include "axi_mailbox_backend.h"
#include "register_rpc_service.h"
#include <string.h>
struct transaction { void *dispatch;uint64_t sequence;unsigned int faulted,pending,busy; };
size_t hct_size(void){return sizeof(struct transaction);}
int hct_init(void *state,size_t size,void *backend,void *service,size_t service_size,
              void *dispatch,size_t dispatch_size,uint64_t instance,uint64_t session,
              uint64_t first_sequence,uint32_t peer_ip,uint16_t peer_port,uint16_t local_port){
 struct transaction *s=state;
 uint64_t tag,view;uint32_t faulted,attempted,completed,words,calls,bank[24];
 if(!s || size<sizeof(*s) || !backend || !service || !dispatch)return -1;
 memset(s,0,sizeof(*s));s->faulted=1;s->dispatch=dispatch;
 // Never reset the HRC sequence over an AXM context that executed a request.
 if(axm_diagnostics(backend,&tag,&view,&faulted,&attempted,&completed,&words,bank,&calls) ||
    tag || view || faulted || attempted || completed || words || !calls)return -1;
 if(hrc_init(service,service_size,instance,session,axm_clock,axm_exchange,backend) ||
    hrd_init(dispatch,dispatch_size,service,first_sequence,peer_ip,peer_port,local_port))return -1;
 s->faulted=0;return 0;
}
static int fail(struct transaction *s){s->faulted=1;hrd_send_failed(s->dispatch);return -1;}
int hct_handle(void *state,const unsigned char *received,size_t received_length,
                unsigned char *output,size_t capacity,uint64_t *sequence){
 struct transaction *s=state;struct hrd_reply reply;unsigned char packed[96];unsigned int i;
 if(!s || !s->dispatch)return -1;
 if(!received || !output || !sequence || capacity<96 || s->faulted || s->pending || s->busy)return fail(s);
 s->busy=1;
 if(hrd_handle(s->dispatch,received,received_length,&reply)!=64 || hrt_pack(&reply,packed,sizeof(packed))!=96){s->busy=0;return fail(s);}
 // A reentrant rejection may have poisoned the actor while backend I/O ran.
 if(s->faulted){s->busy=0;return fail(s);}
 memcpy(output,packed,sizeof(packed));*sequence=reply.capture_sequence;s->sequence=reply.capture_sequence;s->pending=1;s->busy=0;
 for(i=44;i<52;++i)if(reply.payload[i])s->faulted=1; // Error reply still has exactly one permitted TX completion.
 return 96;
}
int hct_tx_complete(void *state,uint64_t sequence,int completed_without_fault){
 struct transaction *s=state;
 if(!s || !s->dispatch)return -1;
 if(s->busy || !s->pending || sequence!=s->sequence || completed_without_fault!=1){
  if(s->pending && sequence==s->sequence)s->pending=0;
  return fail(s);
 }
 s->pending=0;return 0; // Sticky error/fault state is deliberately retained.
}
int hct_diagnostics(void *state,uint32_t *faulted,uint32_t *pending,uint64_t *sequence){
 struct transaction *s=state;
 if(!s || !faulted || !pending || !sequence)return -1;
 *faulted=s->faulted;*pending=s->pending;*sequence=s->sequence;return 0;
}
