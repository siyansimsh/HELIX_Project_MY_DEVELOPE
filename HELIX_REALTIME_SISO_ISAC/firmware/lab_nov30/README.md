# 11/30 lab 的 ELF 與 FSBL 修改（B2、B2d2 v2、FSBL' F1＋F1d）

這些都是 2026-11-30 上板時，在操作者決定偏離 kit 後做的診斷用修改，**不是正式版本**。上板結果見 [docs/LAB_20261130_SUMMARY.md](../../docs/LAB_20261130_SUMMARY.md)，完整紀錄見 [docs/LAB_20261130_NOTES.txt](../../docs/LAB_20261130_NOTES.txt)。

二進位檔（ELF、BOOT.bin）與工作目錄都不在 git 裡，只在下表登記路徑與 SHA。

## 本目錄的檔案

| 檔案 | sha256 | 內容 |
|---|---|---|
| `b2.diff` | 98d0094f40e2769398224c703b70bda95dae0ca846423a9bfc077517e0d90764 | 原始 app → B2：`conv_init` 中 DAC tile reset 失敗時改成不致命（印出 `DAC deferred (owner gate)`、設 `dac_deferred`）；`dac_deferred` 時 `loadSSB`／`triggerTX` 回 `UDP_CMD_FAILED` |
| `b2d2v2.diff` | f1031d8a5e2a80625b716a12eb57d7ca39638532e639a5cd4be7150927b7063c | B2 → B2d2 v2：新增 `pfs1_cp.c/.h`，`main.c` 在 12 個 init 檢查點唯讀列印 PFS1 CSR（0x08、0x0C、0x200，captured 後 0x100–0x134 一次）、FPD_SLCR ERR_ATB_ISR、GPIO DATA_4/5_RO、DATA_4/5、OEN_4/5 |
| `fsbl_f1_all.diff` | 4268b90d88bad503c0d6a192dc17f9b7bc3792f8c7776d4041164778870e8ea9 | FSBL 7e4b7197 → FSBL'：F1（`psu_ps_pl_reset_config_data` 只放開 pl_resetn0，不打高-低脈衝）＋F1d（CNTPCT 計時與 GPIO DATA_5/OEN_5 讀取，放開後才印）。新檔 `fsbl_f1d.c/.h` 以 `+` 行附在檔尾 |

app 的 diff 以 `diff -uN --strip-trailing-cr` 產生，但原始碼是 **CRLF**，套用時要保留 CRLF（當晚是用 Python 精確替換並保留 `\r\n`）。

## 來源

- app：Vitis workspace 封存 `/home/lab609/HELIX_fw/archive/HELIX_vitis_directrf_ws_noboot-20260819T214942Z-1-001.zip`（sha256 9092f3f3310885dcf32b18b2d9fdb2879fc665abf289e1e7f3786e407d5a0d4d），解壓在 `/home/lab609/HELIX_fw/directrf_ws_orig/`（唯讀）。app 原始碼是 `HELIX_freertos_directrf/src`，扣掉 `*.before_*`，共 26 檔；封存內的 `Debug/HELIX_freertos_directrf.elf` 就是 75bc63fc…。
- FSBL：同一份封存的 `HELIX_directrf_platform/zynqmp_fsbl/`（含 `zynqmp_fsbl_bsp/` 預編函式庫）；`fsbl_a53.elf` 就是 7e4b7197…。

## 重建方式

### app（B2、B2d2 v2）

工作目錄 `/home/lab609/HELIX_fw/b2_ws/`。每個版本都用 `<variant>/src` 加 `<variant>/Debug` 的結構，在 `Debug/` 裡以 `SRC=../src` 編譯，讓 `__FILE__` 和原本的 Vitis 建置相同：

```bash
cd /home/lab609/HELIX_fw/b2_ws/<variant>/Debug
make -s -f ../../Makefile SRC=../src OUT=.
```

`Makefile`（sha256 e913792bca74b985bf3ac38607e24a929d1295290cd7d034c735a2f3eca17368）的旗標、include、lib 和 LIBS 都照搬封存的 Debug makefile，BSP 用封存的 freertos_domain export：

```make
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
	$(CC) -Wl,-T -Wl,$(SRC)/lscript.ld -L$(DOM)/bsplib/lib -o $@ $(OBJS) $(LIBS)
	$(SIZE) $@
-include $(OBJS:.o=.d)
.PHONY: all
```

基準驗證：用未修改的原始碼（`orig/`）重建，除了 `.note.gnu.build-id`，所有 loadable section 都和 75bc63fc 逐 byte 相同，`nm -S` 也完全相同。

### FSBL'

工作目錄 `/home/lab609/HELIX_fw/fsbl_ws/`（`base/` 是未修改的複本，`f1/` 是修改版），使用原本的 Makefile（`-Os -flto -ffat-lto-objects -DARMA53_64`）。**必須固定 `__DATE__`/`__TIME__`**：

```bash
cd /home/lab609/HELIX_fw/fsbl_ws/<base|f1>
export PATH=/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin:$PATH
export SOURCE_DATE_EPOCH=$(date -u -d '2026-07-04 17:39:53' +%s)   # 1783186793
rm -f *.o *.d fsbl_a53.elf && make -s
```

基準驗證：`base/` 重建後，`.text`、`.rodata`、`.data`、`.sys_cfg_data`、`.init`、`.fini`、`.mmu_tbl0-2` 和 7e4b7197 逐 byte 相同，只有 `.note.gnu.build-id` 不同。沒有固定 `SOURCE_DATE_EPOCH` 時，`.rodata` 的日期字串和連帶的字串表位移會不同。

### BOOT

```bash
/home/lab609/Xilinx/Vitis/2022.2/bin/bootgen -arch zynqmp -image boot.bif -o BOOT.bin
```

BIF 的格式和 BOOT-B（`results/stage0b_bitstream_001/boot/boot.bif`）相同：bootloader a53-0、pmufw_image、destination_device=pl、destination_cpu=a53-0。輸入檔都以 `名稱.<sha256>.elf|bit` 命名，放在各建置目錄的 `boot_inputs/`（唯讀）。

## 產物登記（不進 git）

| 產物 | 路徑 | sha256 |
|---|---|---|
| 基準 app 重建 | /home/lab609/HELIX_fw/b2_ws/orig/Debug/HELIX_freertos_directrf.elf | 85706cec84d628a62797c3b877e8d1840bad879e185d67ce9ad7dada9a159920 |
| B2 ELF | /home/lab609/HELIX_fw/b2_ws/b2/Debug/HELIX_freertos_directrf.elf | 5cb070f03bbd684095a93c8487cba0b06fa23614fbf3a1ea693a291d5f01560b |
| B2d ELF | /home/lab609/HELIX_fw/b2_ws/b2d/Debug/HELIX_freertos_directrf.elf | 6f9358f3b5deffd26382a56104282f9eb78d304c333f2dc9e0039210d2e7cc69 |
| B2d2 ELF（第一版，未部署） | /home/lab609/HELIX_fw/b2_ws/b2d2/Debug/HELIX_freertos_directrf.elf | 2e103e647950402919b5a2d9dc6d023e3b93a49bf8097dd834dec9036369802d |
| B2d2 v2 ELF | /home/lab609/HELIX_fw/b2_ws/b2d2v2/Debug/HELIX_freertos_directrf.elf | e93df6f663473d6b079b30b3e1ba9bafc673d0e6b5c90c8f3603941ab1462d97 |
| 基準 FSBL 重建 | /home/lab609/HELIX_fw/fsbl_ws/base/fsbl_a53.elf | 4079c732aace088c30d050b68391f0e2d7ec97eb4729d8d12c99a65d77ac9c89 |
| FSBL'（F1＋F1d） | /home/lab609/HELIX_fw/fsbl_ws/f1/fsbl_a53.elf | ad5fead14b6621050a52bb2aac457ceb92330472c0f8431b4134991fa3c81918 |
| BOOT_B2 | results/lab_20261130_001/boot/BOOT_B2.bin | 2b48a38481e888cc36a884abdcc4413a3b563a107a64b606d25ec08ffe6cc333 |
| BOOT_B2d | results/lab_20261130_001/boot/BOOT_B2d.bin | 344d92579065dab3d5df1ecc2f0f2128de333223acbc78b9ae233c57eb62c788 |
| BOOT_B2d2（第一版，未部署） | results/lab_20261130_001/boot/BOOT_B2d2.bin | 0804af02928a9fcb24c691474b1a7e50f99c127e413a384d502f184307b0a0c4 |
| BOOT_B2d2_v2 | results/lab_20261130_001/boot/BOOT_B2d2_v2.bin | 3cea8587e2d6e515c3ce310c8c3dbfeba50853e1f8fb29430221be64f4d51361 |
| BOOT_B3 | results/lab_20261130_001/boot/BOOT_B3.bin | df5321db6044d9e261309a5b2946133998ae9e68d2040be8d710ced16e126a3c |

（`results/` 路徑相對於 `HELIX_REALTIME_SISO_ISAC/`。）每個 BOOT 旁邊都有 `*_MANIFEST.json`，記錄各組成的 SHA、BIF 與 bootgen 指令。建置目錄在 `/home/lab609/HELIX_fw/boot/{b2,b2d,b2d2,b2d2v2,b3}_001/`。

共用輸入（都取自 BOOT-B 的 `boot_inputs/`）：FSBL 7e4b7197…（B3 除外）、PMUFW c12ef52a…、bitstream `stage0b_final_c213540a` 1e07dc07…。

其他沒有收進本目錄的 diff（在 HELIX_fw）：`b2_ws/b2d.diff`（46d6ef7b…，B2d 的每秒列印 task；因舊 udp_dma 重新初始化 GIC，tick 停止，所以沒有作用）、`b2_ws/b2d2.diff`（8e4e1dc0…，B2d2 第一版）、`fsbl_ws/f1_psu_init.diff`（fd2802ca…）與 `fsbl_ws/f1_partition_load.diff`（b001be16…），後兩份已併入 `fsbl_f1_all.diff`。

## 驗證摘要

- 每一版都用反組譯確認新增程式碼沒有任何 MMIO 寫入，`Xil_Out32` 呼叫數維持 29（與 B2 相同）。
- BOOT_B2／B2d／B2d2／B2d2_v2 與 BOOT-B（7a840deb…）比對：app 分區（0x2112f00）之前 0 byte 不同。
- BOOT_B3 與 BOOT_B2d2_v2 比對：PMUFW、bitstream、app 逐 byte 相同；只有 FSBL 區段，以及 boot header 0x918–0x967（FSBL 分區名稱字串與 checksum）不同。
