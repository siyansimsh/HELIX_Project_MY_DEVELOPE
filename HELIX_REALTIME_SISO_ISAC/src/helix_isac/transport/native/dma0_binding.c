#include "dma0_binding.h"
#include "xparameters.h"
#include <string.h>
struct binding {
 struct hdb_config c;
 struct hdrx_xaxidma rx_backend;struct hdtx_xaxidma tx_backend;
 struct hdq_xaxidma stop_backend;struct hdq_io io;
 struct hdrx_owner rx;struct hdtx_owner tx;
 uint32_t phase,fault;
};
size_t hdb_size(void){return sizeof(struct binding);}
static int overlap(uint64_t a,size_t n,uint64_t b,size_t m){return a<=b?b-a<n:a-b<m;}
static int cpu_range(uintptr_t a,size_t n){return a && n && n-1<=UINTPTR_MAX-a;}
static int driver_ok(const XAxiDma *d){
 return d && d->Initialized && !d->HasSg && !d->MicroDmaMode && d->HasMm2S && d->HasS2Mm &&
  d->RegBase==XPAR_AXIDMA_0_BASEADDR && d->AddrWidth==32 && d->TxNumChannels==1 && d->RxNumChannels==1 &&
  d->TxBdRing.ChanBase==d->RegBase && d->RxBdRing[0].ChanBase==d->RegBase+XAXIDMA_RX_OFFSET &&
  !d->TxBdRing.HasDRE && !d->RxBdRing[0].HasDRE && d->TxBdRing.DataWidth==8 && d->RxBdRing[0].DataWidth==8 &&
  d->TxBdRing.MaxTransferLen==0x3ffffffU && d->RxBdRing[0].MaxTransferLen==0x3ffffffU;
}
static int region_ok(const struct hdb_region *r){
 return cpu_range((uintptr_t)r->cpu,r->capacity) && !((uintptr_t)r->cpu%64) && !(r->capacity%64) &&
  r->dma && !(r->dma%64) && r->dma<=XPAR_PSU_DDR_0_S_AXI_HIGHADDR &&
  r->capacity-1<=XPAR_PSU_DDR_0_S_AXI_HIGHADDR-r->dma;
}
static int fail(struct binding *s,uint32_t why){if(!s->fault)s->fault=why;s->phase=HDB_FAULT;return -1;}
int hdb_init(void *p,size_t n,const struct hdb_config *c){
 struct binding *s=p;const struct hdb_region *r[3];uintptr_t starts[6];size_t sizes[6];unsigned int i,j;
 if(!p || (uintptr_t)p%_Alignof(max_align_t) || n<sizeof(*s) || !cpu_range((uintptr_t)p,sizeof(*s)) ||
    s->phase!=HDB_ZERO || !c || !cpu_range((uintptr_t)c,sizeof(*c)) || !driver_ok(c->driver) ||
    !c->lifetime || !c->upload_bytes || c->upload_bytes>262144 || c->upload_bytes%16 ||
    c->rx.capacity!=8192 || c->tx.capacity!=512 || c->upload.capacity<c->upload_bytes || c->upload.capacity>262144)return -1;
 r[0]=&c->rx;r[1]=&c->tx;r[2]=&c->upload;
 for(i=0;i<3;++i){
  if(!region_ok(r[i]))return -1;
  for(j=0;j<i;++j)if(overlap((uintptr_t)r[i]->cpu,r[i]->capacity,(uintptr_t)r[j]->cpu,r[j]->capacity) ||
                          overlap(r[i]->dma,r[i]->capacity,r[j]->dma,r[j]->capacity))return -1;
 }
 starts[0]=(uintptr_t)p;sizes[0]=sizeof(*s);starts[1]=(uintptr_t)c;sizes[1]=sizeof(*c);
 starts[2]=(uintptr_t)c->driver;sizes[2]=sizeof(*c->driver);
 for(i=0;i<3;++i){starts[3+i]=(uintptr_t)r[i]->cpu;sizes[3+i]=r[i]->capacity;}
 for(i=0;i<6;++i){
  if(!cpu_range(starts[i],sizes[i]))return -1;
  for(j=0;j<i;++j)if(overlap(starts[i],sizes[i],starts[j],sizes[j]))return -1;
 }
 memset(s,0,sizeof(*s));s->c=*c;s->phase=HDB_CONFIGURED;return 0;
}
int hdb_bind(void *p){
 struct binding *s=p;struct hdrx_ops rx,tx;
 if(!s || s->phase!=HDB_CONFIGURED)return -1;
 s->phase=HDB_BINDING;
 if(!driver_ok(s->c.driver))return fail(s,1);
 if(hdrx_xaxidma_bind(&s->rx_backend,s->c.driver,s->c.rx.dma,s->c.rx.dma+s->c.rx.capacity-1,&rx))return fail(s,2);
 if(hdtx_xaxidma_bind(&s->tx_backend,s->c.driver,s->c.tx.dma,s->c.tx.dma+s->c.tx.capacity-1,&tx))return fail(s,3);
 if(hdrx_init(&s->rx,s->c.rx.cpu,s->c.rx.dma,8192,8192,s->c.lifetime,&rx))return fail(s,4);
 if(hdtx_init(&s->tx,s->c.tx.cpu,s->c.tx.dma,512,96,s->c.lifetime,1,&tx))return fail(s,5);
 if(hdq_xaxidma_bind(&s->stop_backend,&s->rx_backend,&s->tx_backend,&s->io))return fail(s,6);
 s->phase=HDB_BOUND;return 0;
}
static int output_ok(struct binding *s,uintptr_t out,size_t n){
 const struct hdb_region *r[3]={&s->c.rx,&s->c.tx,&s->c.upload};unsigned int i;
 if(!cpu_range(out,n) || overlap((uintptr_t)s,sizeof(*s),out,n) || overlap((uintptr_t)s->c.driver,sizeof(*s->c.driver),out,n))return 0;
 for(i=0;i<3;++i)if(overlap((uintptr_t)r[i]->cpu,r[i]->capacity,out,n))return 0;
 return 1;
}
int hdb_view(void *p,struct hdb_view *out){
 struct binding *s=p;
 if(!s || s->phase!=HDB_BOUND || !output_ok(s,(uintptr_t)out,sizeof(*out)))return -1;
 *out=(struct hdb_view){&s->rx,&s->tx,s->io,s->c.upload.cpu,s->c.upload.capacity,s->c.upload_bytes,s->c.lifetime};return 0;
}
int hdb_diagnostics(void *p,struct hdb_diagnostic *out){
 struct binding *s=p;
 if(!s || s->phase==HDB_ZERO || !output_ok(s,(uintptr_t)out,sizeof(*out)))return -1;
 *out=(struct hdb_diagnostic){s->c.lifetime,s->c.driver->RegBase,s->c.rx.dma,s->c.tx.dma,s->c.upload.dma,
  s->c.rx.capacity,s->c.tx.capacity,s->c.upload.capacity,s->c.upload_bytes,s->phase,s->fault,
  (uint32_t)(s->phase==HDB_BOUND && s->rx_backend.dma==s->tx_backend.dma && s->rx_backend.dma==s->stop_backend.dma)};return 0;
}
