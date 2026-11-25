# Headless build of the A1 application.
#   make BSP=<bsp dir containing psu_cortexa53_0/> OUT=<build dir> [EXTRA_CFLAGS=...]
# Flags mirror the Direct-RF Vitis Debug configuration (-Wall -O0 -g3, -D __BAREMETAL__, same library groups),
# and the linker script is src/lscript.ld from the Direct-RF workspace.
# The v8 native components are referenced read-only from the main-line source tree.
CROSS ?= /home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-
CC := $(CROSS)gcc
SIZE := $(CROSS)size
BSP ?= $(error set BSP=<dir>)
OUT ?= $(error set OUT=<dir>)
V8 ?= $(abspath ../../../src/helix_isac/transport/native)

INC := -I$(BSP)/psu_cortexa53_0/include -Isrc -I$(V8)
CFLAGS := -Wall -O0 -g3 -fmessage-length=0 -D __BAREMETAL__ $(INC) $(EXTRA_CFLAGS)
LIBS := -Wl,--start-group,-lxil,-lfreertos,-lgcc,-lc,--end-group \
        -Wl,--start-group,-lxilffs,-lxil,-lgcc,-lc,--end-group \
        -Wl,--start-group,-lxil,-lgcc,-lc,-lmetal,--end-group

APP_SRCS := $(wildcard src/*.c)
V8_SRCS := $(addprefix $(V8)/,$(V8_FILES))
OBJS := $(patsubst src/%.c,$(OUT)/app/%.o,$(APP_SRCS)) $(patsubst $(V8)/%.c,$(OUT)/v8/%.o,$(V8_SRCS))

all: $(OUT)/a1_app.elf

$(OUT)/app/%.o: src/%.c
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -MMD -MP -c -o $@ $<

$(OUT)/v8/%.o: $(V8)/%.c
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -MMD -MP -c -o $@ $<

$(OUT)/a1_app.elf: $(OBJS) src/lscript.ld
	$(CC) -Wl,-T -Wl,src/lscript.ld -L$(BSP)/psu_cortexa53_0/lib -o $@ $(OBJS) $(LIBS)
	$(SIZE) $@

-include $(OBJS:.o=.d)
.PHONY: all
