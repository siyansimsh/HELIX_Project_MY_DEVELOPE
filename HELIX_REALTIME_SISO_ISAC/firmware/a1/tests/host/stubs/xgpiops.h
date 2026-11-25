/* Host stub of the Xilinx GPIO PS driver interface used by gpio_driver.c. */
#ifndef XGPIOPS_H
#define XGPIOPS_H
#include <stdint.h>
typedef uint32_t u32;
typedef uint8_t u8;
typedef struct { u32 BaseAddr; } XGpioPs_Config;
typedef struct { XGpioPs_Config GpioConfig; } XGpioPs;
#define XST_SUCCESS 0
XGpioPs_Config *XGpioPs_LookupConfig(u32 id);
int XGpioPs_CfgInitialize(XGpioPs *g, XGpioPs_Config *c, u32 base);
void XGpioPs_SetDirectionPin(XGpioPs *g, u32 pin, u32 dir);
void XGpioPs_SetOutputEnablePin(XGpioPs *g, u32 pin, u32 en);
void XGpioPs_WritePin(XGpioPs *g, u32 pin, u32 v);
u32 XGpioPs_ReadPin(XGpioPs *g, u32 pin);
#endif
