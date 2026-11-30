# B4.1 copy of Makefile (adds -Wl,-Map). B2 headless build of HELIX_freertos_directrf (legacy app, ELF 75bc63fc lineage).
#   make SRC=<src dir> OUT=<build dir>
# Flags, include path, library path and LIBS copied from the archived Vitis Debug makefile
# (directrf_ws_orig/HELIX_vitis_directrf_ws_noboot/HELIX_freertos_directrf/Debug/{makefile,src/subdir.mk});
# the BSP is the archive's exported freertos_domain BSP (read-only), the same one that produced 75bc63fc.
CROSS ?= /home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-
CC := $(CROSS)gcc
SIZE := $(CROSS)size
DOM := /home/lab609/HELIX_fw/directrf_ws_orig/HELIX_vitis_directrf_ws_noboot/HELIX_directrf_platform/export/HELIX_directrf_platform/sw/HELIX_directrf_platform/freertos_domain
SRC ?= $(error set SRC=<dir>)
OUT ?= $(error set OUT=<dir>)
CFLAGS := -Wall -O0 -g3 -c -fmessage-length=0 -D __BAREMETAL__ -I$(DOM)/bspinclude/include
LIBS := -Wl,--start-group,-lxil,-lfreertos,-lgcc,-lc,--end-group -Wl,--start-group,-lxilffs,-lxil,-lgcc,-lc,--end-group -Wl,--start-group,-lxil,-lgcc,-lc,-lmetal,--end-group
SRCS := $(sort $(wildcard $(SRC)/*.c))
OBJS := $(patsubst $(SRC)/%.c,$(OUT)/obj/%.o,$(SRCS))
all: $(OUT)/HELIX_freertos_directrf.elf
$(OUT)/obj/%.o: $(SRC)/%.c
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -MMD -MP -MF"$(@:%.o=%.d)" -MT"$@" -o "$@" "$<"
$(OUT)/HELIX_freertos_directrf.elf: $(OBJS) $(SRC)/lscript.ld
	$(CC) -Wl,-T -Wl,$(SRC)/lscript.ld -Wl,-Map=$(OUT)/HELIX_freertos_directrf.map -L$(DOM)/bsplib/lib -o $@ $(OBJS) $(LIBS)
	$(SIZE) $@
-include $(OBJS:.o=.d)
.PHONY: all
