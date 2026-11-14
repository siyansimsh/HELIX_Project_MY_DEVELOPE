#ifndef HELIX_TX72_CONTROL_SHIM_H
#define HELIX_TX72_CONTROL_SHIM_H
#include <stdint.h>
uint32_t hjt_control_read(uint64_t);
void hjt_control_write(uint64_t,uint32_t);
int hjt_capture_reply(uint32_t);
int hjt_control_delay(unsigned int);
#endif
