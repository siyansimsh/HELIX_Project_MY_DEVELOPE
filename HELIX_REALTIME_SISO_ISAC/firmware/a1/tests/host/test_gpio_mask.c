/* H3: config_gpio() must not configure EMIO 31/32/63/64 and must configure the other 91 EMIO pins as before. */
#include <stdio.h>
#include "xgpiops.h"
#include "a1_config.h"

int config_gpio(void);
static unsigned dir_calls[200], oen_calls[200];
static XGpioPs_Config cfg = {0xFF0A0000u};
XGpioPs_Config *XGpioPs_LookupConfig(u32 id) { (void)id; return &cfg; }
int XGpioPs_CfgInitialize(XGpioPs *g, XGpioPs_Config *c, u32 b) { (void)b; g->GpioConfig = *c; return 0; }
void XGpioPs_SetDirectionPin(XGpioPs *g, u32 p, u32 d) { (void)g; if (d) dir_calls[p]++; }
void XGpioPs_SetOutputEnablePin(XGpioPs *g, u32 p, u32 e) { (void)g; if (e) oen_calls[p]++; }
void XGpioPs_WritePin(XGpioPs *g, u32 p, u32 v) { (void)g; (void)p; (void)v; }
u32 XGpioPs_ReadPin(XGpioPs *g, u32 p) { (void)g; (void)p; return 0; }

int main(void)
{
    int fail = 0;
    if (config_gpio() != XST_SUCCESS) fail++;
    unsigned configured = 0;
    for (unsigned e = 0; e < 95; ++e) {
        unsigned pin = 78 + e;
        int owned = e == A1_EMIO_ARM || e == A1_EMIO_HEARTBEAT || e == A1_EMIO_OWNER_FAULT || e == A1_EMIO_PROVIDER;
        if (owned && (dir_calls[pin] || oen_calls[pin])) { printf("  FAIL EMIO %u touched\n", e); fail++; }
        if (!owned && (dir_calls[pin] != 1 || oen_calls[pin] != 1)) { printf("  FAIL EMIO %u not configured\n", e); fail++; }
        configured += !owned && dir_calls[pin] == 1;
    }
    for (unsigned p = 0; p < 78; ++p) if (dir_calls[p] || oen_calls[p]) { printf("  FAIL MIO %u touched\n", p); fail++; }
    if (configured != 91) { printf("  FAIL configured=%u\n", configured); fail++; }
    printf("%s gpio_mask configured=%u\n", fail ? "FAIL" : "PASS", configured);
    return fail != 0;
}
