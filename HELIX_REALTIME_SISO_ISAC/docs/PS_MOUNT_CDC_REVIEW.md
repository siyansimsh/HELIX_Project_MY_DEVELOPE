# Production mount：有效 model constraints 與 IP 輸出位置

本階段使用新 `ps_island_mount_synth_001/MOUNT.dcp`，沒有開原 pinned P3，也沒有重新合成或重跑已通過的 11,507-callback 控制模型。原 routed DCP 開檔額度仍為 0。

## 保存報告與修正方法

原 OOC 在 synth 後才建立 clocks，XPM 匯流排使用 3003 ns／1000 ns 的無 clock fallback。`ps_mount_cdc_inventory_002`先保存實際 driver／clock／原 XDC；001因 Tcl `help` 不支援的選項而失敗，原收據保留。

`ps_mount_cdc_review_001`在自己的 DCP 副本上 reset timing，先建立五個 model clocks，再載入保留的 vendor scalar/reset constraints；只移除已辨識的 fallback data rules、晚建 clocks 與重複 vendor waiver 宣告。依實際 mapped drivers 建立 14 個 XPM bundles＋2 個 FIFO bundles，全部有效預算 6.4 ns。沒有新增 user waiver、blanket clock group 或無界 data false path。

3,679 個 destination bits 中，2,932 個有實際 FF timing paths，747 個由常數驅動；合成合併造成的 source aliases 依真實 driver 核對。所有受檢資料路徑正裕量，最小 6.114 ns；16 個 bus-skew checks 皆 MET，最小裕量 6.216 ns。Primitive 名稱／類型／INIT 前後一致，只有 scoped constraints／33 個接收端 ASYNC_REG 屬性改變。

Vivado rc0，已寫出新的 `MOUNT_MODEL_REVIEWED.dcp`，但原 Python oracle 錯誤預期只剩 CDC-15×12；實際仍有 CDC-6×1，因此整輪 receipt 保持 FAILED。`ps_mount_cdc_analysis_002`使用新封存方法分析同批保存資料，沒有重跑 Vivado，取得 scoped model PASS；兩份結果不得混寫。

## 保留的 13 個警告

- CDC-6×1：FIFO 12-bit read Gray pointer →第一級接收 FF，報告辨識兩級同步器。保留的實際 compiled FIFO source 只在正常讀取時加一並暫存 Gray 編碼；全 4,096 個值的 hold／加一共 8,192 種正常轉移含回捲皆通過。24 個兩級接收 FF 的屬性與 12 條 data timing paths 已核對。
- CDC-15×12：另一方向的 frame write pointer 可以跨多個值，採 update／ACK 保持資料、接收端 CE 擷取；逐 bit 核對來源／目的與 6.4 ns 路徑，沒有將這個 held-data bank 標成 ASYNC_REG。

警告全部保留，沒有 waiver。AMD 說明 CDC-6 需要人工核對 Gray 編碼與適當約束：[UG906 Multi-Bit Synchronizer](https://docs.amd.com/r/2024.1-English/ug906-vivado-design-analysis/Multi-Bit-Synchronizer)。本地判讀限本份 compiled source／mapped hierarchy／model clocks。Reset 可同時改變多個 Gray bits，不在正常轉移 invariant 內；實體 reset sequencing、placement、metastability、整板 CDC 仍未驗收。

全域 model WNS +0.076 ns／WHS +0.046 ns；1197 input／380 output bits 沒有 I/O delay，HD.CLK_SRC 與 physical clocks/reset 尚未綁定，沒有 place/route。上述 PASS 不授予 physical timing 或正式 SoC 資格。

## Copied-IP 實際生成

只改 XCI `gen_directory`不足以限制輸出；原 FCG 的 runtime `OUTPUTDIR`仍指向舊相對路徑。新的 `ip_copy.py`同步重設兩欄，保留原 XCI／component parameters 與 preimage，並在工具後檢查兩個有效輸出位置。

`copied_converter_generation_001`實際產生 PS width converter、protocol converter、FCG clock converter 的 synthesis products：34 個生成產品都位於新 results root；三份 component parameters 不變，原 IP outputs、23 個既有 generated post hashes 與舊 escaped directory inventory 不變。沒有 synth_design、DCP、FFT／CRC／RF 或板卡操作。舊 9 個偏離輸出仍原位保留，preimages UNKNOWN 的歷史限制不變。

可用 `scripts/generate-copied-converters --root <新的 results root>`執行此有限生成流程。既有 `synth-ps-axi128`未來亦使用同一 copy／verify helper；本階段沒有重跑該 synthesis，不能把生成 probe 當作新 synthesis 資格。

## 接續

有效 model bundle／FIFO topology review 與本次三個 copied IP 的輸出 containment 已完成。下一個主線是讓 RXR1 payload／完整原 FFT 與 PS 控制入口使用同一個 MAC ownership，接著完成正式 SoC map/reset/IRQ、realBSP DMA/cache/MMIO/GIC、完整 firmware 與 physical PNR。長時／25 ms／continuous RF video、實際 camera-phone 與相干 fan RD 仍待驗收。

精簡狀態及完整收據索引分別見 [CURRENT_STATUS](CURRENT_STATUS.md) 與 [實驗索引](EXPERIMENT_INDEX.md)。
