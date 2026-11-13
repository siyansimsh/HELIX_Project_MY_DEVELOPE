#ifndef HELIX_ASCII_HOST_XIL_IO_H
#define HELIX_ASCII_HOST_XIL_IO_H
#include <stdint.h>
typedef uint32_t u32;
typedef uint64_t u64;
void Xil_Out32(u64 address,u32 value);
u32 Xil_In32(u64 address);
int xil_printf(const char *format,...);
int sendUDPcmd(u32 value);
int usleep(unsigned int delay);
#endif
