# Lifetime 外層的限定 model timing 與歷史 BSP

新 candidate 的 [原 OOC](../results/legacy_lifetime_cdc_synth_002/LEGACY_RX_SYNTH_QA.json)有 44 個 failing endpoints／WNS −0.541 ns。本階段只讀這份新 DCP 的副本，逐接點核對後產生另一份含約束的 derived DCP；原 DCP、原 P3、RTL／C 與共享 bitstream 不改，沒有重新 synthesis 或 simulation。

## 限定時序結果

`legacy_lifetime_timing_review_005` 的 Vivado／worker／runner return 0。Model WNS **+2.633 ns**、failing endpoints **0**，CDC Critical **0**、Warning **29**。這是 UDP/RX 6.4 ns、RF 4.069 ns model clocks 的結果，沒有整板 IO／physical clock/reset／PNR 或 production deadline 資格。

| 原負 slack 接點 | 數量 | 審查與處理 |
|---|---:|---|
| 兩個 SM FIFO 的 Gray pointer bits | 36 | 八組精確 Q→D bus；max-delay 取 source period，bus-skew 取兩 clock period 較小值，所有 bits 保持有限且非負 slack |
| 既有 XPM reset／registered RX-init 同步入口 | 5 | 核每級 FDRE／INIT0／ASYNC_REG、clock 與直接接線，只切第一接收級入口 |
| 新增 SM reset 同步入口 | 1 | Source 為 UDP local-release FDCE／INIT0；接收兩級 FDRE／INIT1／ASYNC_REG，符合原 VHDL，級間保持計時 |
| RF release synchronizer CLR | 2 | Launch 為實際反相的 FDCE／INIT0，核唯一 launch、polarity inverter 與兩級接線，僅對這些目的 CLR 加 async exception |

RX release 的兩個 CLR 雖不在原 44 個負 slack 接點中，仍屬另一個 clock domain，也逐 pin 核對後加入限定 exception。合計四個跨 domain CLR pins；同 UDP clock 的兩個 CLR 路徑保留有限計時且通過。105 條 receiving stage arcs 全部保持計時、requirement 正值、slack 非負。16 組約束＝8 Gray bus＋6 scalar first-stage＋2 async-reset groups，沒有 clock-group、CDC waiver 或修改 ASYNC_REG／INIT。

Vivado 的時序 startpoint 使用 launch `C` pin；物理 fan-in 另核 launch `Q` 經唯一 LUT1 inverter 到目的 CLR，不能把兩種 pin 語意混用。前後完整 cell/INIT/ASYNC_REG inventory 逐 bytes 相同，EDIF 僅 creation timestamp 可不同。原 11179 LUT／13379 FF／26 BRAM／0 DSP／0 黑盒的邏輯未改。KEEP 屬性 critical warning 與 29 個 CDC warnings 仍保留。

實際 `reset_launch_reg_inv` INIT0 解決了 source INIT1 經綜合反相後的表示疑問。另觀察到 `core/sm/vt_single_sync_rx_rst/dff_reg[0:1]` INIT1，與 reference `STARTUP_VALUE='1'` 一致。這不是本階段修改的行為，也不是已證明有錯；**UDP 已啟動而 RF clock 停住的 cold-start 契約仍未覆蓋**，不能由本份 timing PASS 推論已合格。下一步需要新有界 cold-clock fixture，核 FIFO reset／admission 與 local-release 的關係。

- [目前 review 收據](../results/legacy_lifetime_timing_review_005/LEGACY_LIFETIME_TIMING_RECEIPT.json)
- [44 接點／INIT／36 Gray／105 級間／4 CLR QA](../results/legacy_lifetime_timing_review_005/LEGACY_LIFETIME_TIMING_QA.json)
- [舊 SM policy 到新 hierarchy 的完整 diff／vendor policy pins](../results/legacy_lifetime_timing_review_005/METHOD_BINDING.json)

先前四個失敗 roots 保留：001 停在 Python policy 轉換前置檢查、未執行 Vivado；002 的 44 接點實際相同，但 Tcl 比較了不同大括號表示；003 觀察到 reference reset chain INIT1，與原先 INIT0 guard 不同；004 的 Q pin 不是 `set_false_path` 合法 timing startpoint。005 使用已觀察的型態／INIT 與 C timing startpoint，未修改 DUT。002 的接點集合等價證據另存 [QUERY_CORRECTION](../results/legacy_lifetime_timing_validation_001/QUERY_CORRECTION_001.json)，沒有將舊 FAIL 升級為 PASS。

## 歷史平台 BSP 與 A53 物件

從 pinned 歷史 XSA 隔離產生 A53 BSP。001 受 bundled CMake 3.3.2 缺少 `libidn.so.11` 阻擋；002 的 parent Tcl exec hook 沒有套到 HSI driver 的執行環境，仍 FAIL。003 採私有 SDK installation overlay，除了 CMake launcher，其他 entries 都指向原 SDK；CMake wrapper 只在本次 child 以系統 CMake 3.22.1 執行 configure，沒有修改 SDK、系統套件或假造 ABI symlink。

`historical_a53_bsp_003` 完成 1109 個 BSP sources/configure products、0 個 library archives。Standalone 8.0、AXIDMA 9.15、SCUGIC 5.0；這些是歷史平台輸入，不是目前 BOOT 或新 candidate 的實際 peripheral map。

| 歷史 generated BSP 定義 | 結果 |
|---|---|
| Ethernet DMA | device ID 0，base `0xB0001000`，simple mode，MM2S/S2MM 64-bit，DRE0，length width26 |
| Waveform TX DMA | device ID 1，base `0xB0010000`，無 S2MM |
| Ethernet IRQ | MM2S GIC vector121；S2MM vector122，與 HWH 的 PS IRQ bits0/1 分開表示 |

Generated header 的 canonical length alias 實際拼為 `XPAR_AXIDMA_0_c_sg_length_width`，不能猜成大寫。編譯 witness 使用 config table 所用的精確 peripheral macro。Compiler launcher 名稱為 `aarch64-none-elf-gcc`，實際 target 為 `aarch64-xilinx-elf`／GCC11.2.0，命名差異已保存。

先由 generated makefiles 的 `include` targets 將 standalone／AXIDMA／SCUGIC 的正式 headers 安裝到新 root。來源 BSP 逐檔不變，沒有 Host stub。`historical_a53_control_objects_004` 綁定 11 個 ELF64 AArch64 relocatable objects：8 個控制 C translation units＋2 個 generated config tables＋1 個 BSP ABI witness。前6個完成物件從 FAILED003 SHA 保留，另5個使用正式 headers 新編譯；003 整體仍是 FAIL，因 ASCII 需要的 headers 當時尚未安裝。Compiler／actual dependency headers 與每次 matching wait 均保留。

- [完整 BSP source generation](../results/historical_a53_bsp_003/RECEIPT.json)
- [1109-file BSP seal](../results/legacy_lifetime_timing_validation_001/BSP_SOURCE_MANIFEST.json)
- [正式 headers 的 vendor make targets](../results/historical_a53_headers_001/RECEIPT.json)
- [11 個 A53 物件與6/5分母](../results/historical_a53_control_objects_004/RECEIPT.json)

**這不是已連結韌體或實際 DMA 整合。** Handlers/main 未連結，物件沒有在 target 執行，actual receive length／cache／IRQ／buffer ownership／新 CSR 與 peer 尚未接入。HSI 的 libmetal CMake configure 可能執行 compiler probes，receipt 明列未完整 instrument，沒有聲稱整個 generation 過程零 compiler invocation。

Host103 為 657/657 PASS、627 source pre/post 一致；四次 own-DCP queries，0 synthesis／simulation／FFT／NR CRC／原 P3 開檔／板卡／RF／部署。完整目標保持 ACTIVE；恢復先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)。
