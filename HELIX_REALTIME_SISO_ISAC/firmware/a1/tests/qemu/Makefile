# QEMU smoke build: the A1 platform layer and owner on the real BSP, PL replaced by a1_sim_hw.c.
#   make BSP=<bsp dir> OUT=<dir> [VARIANT=legacy_gic]
CROSS ?= /home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-
CC := $(CROSS)gcc
BSP ?= $(error set BSP=<dir>)
OUT ?= $(error set OUT=<dir>)
APP := ../../app
V8 := $(abspath ../../../../src/helix_isac/transport/native)
DEFS := $(if $(filter legacy_gic,$(VARIANT)),-DA1_SIM_LEGACY_GIC,)
CFLAGS := -Wall -Wextra -O0 -g3 -D __BAREMETAL__ $(DEFS) -I$(BSP)/psu_cortexa53_0/include -I. -I$(APP)/src -I$(V8)
LIBS := -Wl,--start-group,-lxil,-lfreertos,-lgcc,-lc,--end-group
SRCS := a1_sim_main.c a1_sim_hw.c $(APP)/src/a1_wd_owner.c $(APP)/src/a1_pfs1.c $(APP)/src/a1_platform.c \
        $(V8)/ps_fpd_atb.c $(V8)/ps_emergency_gpio.c
all: $(OUT)/a1_sim.elf
$(OUT)/a1_sim.elf: $(SRCS) $(wildcard *.h) $(wildcard $(APP)/src/a1_*.h)
	@mkdir -p $(OUT)
	$(CC) $(CFLAGS) -Wl,-T -Wl,$(APP)/src/lscript.ld -L$(BSP)/psu_cortexa53_0/lib -o $@ $(SRCS) $(LIBS)
.PHONY: all
