#include "wire_event_mmio.h"
#include "xil_io.h"
_Static_assert(sizeof(UINTPTR)==8,"real A53 BSP required");
int hwe_mmio_init(struct hwe_mmio *s,uintptr_t base,size_t span,hwe_now_fn now,void *context){
 if(!s || s->initialized || !base || base%4096 || span!=4096 || span-1>UINTPTR_MAX-base || !now)return -1;
 s->base=base;s->span=span;s->now=now;s->clock_context=context;s->initialized=1;return 0;
}
static int valid(struct hwe_mmio *s,uint32_t offset,uint64_t deadline){
 return s && s->initialized && !(offset&3U) && offset<=s->span-4 && s->now(s->clock_context)<deadline;
}
int hwe_mmio_read(void *state,uint32_t offset,uint64_t deadline,uint32_t *value){
 struct hwe_mmio *s=state;uint32_t data;
 if(!value || !valid(s,offset,deadline))return -1;
 dsb();data=Xil_In32(s->base+offset);dsb();
 if(s->now(s->clock_context)>=deadline)return -1;
 *value=data;return 0;
}
int hwe_mmio_write(void *state,uint32_t offset,uint32_t value,uint64_t deadline){
 struct hwe_mmio *s=state;
 if(!valid(s,offset,deadline))return -1;
 Xil_Out32(s->base+offset,value);dsb();
 return s->now(s->clock_context)<deadline?0:-1;
}
