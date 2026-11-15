# 同 SDK／MAC 完整 TX7.2x DSP 模型

2026-11-15：`tx72_dsp_005` 通過同次 SDK／HSC／MAC → P3 admission／buffer → 原 IFFT／CP → 原 P3 FIR／DAC 的有限兩框模型。數值分析及 Host148 亦通過；無間隙 continuous、完整 firmware 與實板資格仍待完成。

## 已驗證的範圍

- [完整模型收據](../results/tx72_dsp_005/RECEIPT.json)、[同次 QA](../results/tx72_dsp_005/QA.json)：兩份不同 canonical grids，24 個 UDP 分包，共 24360 grid words、30944 OFDM words、247552 DAC words；drop 0、兩個 LAST 正確。
- 使用原 handler bodies 與既有 `tx72_native_004/tx72_binding.so`，當次 PID／start identity／inode／library mappings 已核對。20 個 handler commands、12 reads、10 writes、1 delay、36 筆 journal；原 handler 讀回 P3 狀態 `0xd3011111`、`0xd3012222`。
- [同批 traces 數值分析](../results/tx72_dsp_numeric_001/analysis/QA.json)：57344 個 IFFT 樣本的相對 RMS 誤差 `4.7237052251129965e-05`，門檻 `0.001`；頻域輸入、縮放、CP、FIFO、FIR 輸入／整數卷積及 DAC cast 的各自比較皆 exact。IFFT core 含固定小數點誤差，並非逐 bit 相等；未做 gain／phase／alignment fit。
- [Host148](../results/HOST_NETWORK_TESTS_148.json)：1060／1060；918 個 source pins 在執行前後相同。[目前狀態稽核](../results/tx72_dsp_validation_001/CURRENT_STATUS_AUDIT_001.json) 已確認程序全部終止、194 份預先封存檔與受保護歷史／外部 dirty files 保持。

## 現在的限制與原因

目前每框都等待原 P3 qualified completion，再傳下一個完整 grid。原 admission 等待 DAC idle，原 monitor 只允許一個 committed 且尚未完成的 grid，並要求框後 idle。這些既有語義限制 continuous，不能只把第二框提早送出就稱為完成。

[同次 cadence 分析](../results/tx72_dsp_validation_001/SAVED_CADENCE_005.json) 顯示每框各 123776 個 DAC words 內部逐 cycle 連續；第一框末樣本至第二框首樣本相隔 77700 個模型 RF cycles，中間 77699 cycles 沒有 DAC valid。模型 RF period 為 4069 ps。這是有限、依序發框的模型結果，不是無間隙或實測 RF throughput。

原 RF-domain commit／release／start／qualified complete 透過獨立命名的 export adapter 接到平台 metadata；反向移除 export 後原邏輯一致。原 coherent AXI status 路徑保留。原始 DAC LAST／trigger 只記錄為獨立遙測，不充作 qualified completion。RF-domain clock 在 DSP 運行期間持續前進，不隨 RPC 空檔停鐘。

SM／OFDM／UPS 的 `0xb000a000`／`0xb000b000`／`0xb000c000` callbacks 依歷史 header 與 Tcl 核對，仍是模型地址，未證明目前 BOOT 的實體 MMIO。靜態 primary TX7.2x 組合不涵蓋 vendor crossbar 的當前部署路由；RX FFT 輸入為 0。

SDK1 的 SSB／sample prefix 是輔助路徑，未冒充 primary grid 的 SSB 數值證據。原 legacy RFUSER 未賦值且未用於此 P3 路徑，未將其宣稱為已驗證的錯誤訊號。

## 遇到並已處理的問題

`tx72_dsp_001` 的新 wrapper architecture 名稱未跟著 entity 改名、`002` 的生成 RTL 缺少字元分隔，都已修正。`003` 在 SDK1 模型操作完成前超過原 180 秒 RPC 等待額度；成功的 `005` 同一操作約需 224.829 秒檔案牆鐘時間，full-model 專用等待額度已調整，非 production deadline 資格。`004` 的 DSP 設定插在原 prefix barrier 前，改變回覆計數；已把設定移到原 barrier 後，沒有放寬計數門檻。四個 FAILED roots 皆保留。

完整模型 PASS 後，saved-analysis 新模式曾被 CLI 的兩個舊 guard 擋住，修正只涉及模式接納；其餘入口 AST、已執行 DUT／actor 及數值方法一致。寫檔時失去的 executable mode 已恢復 0755。兩次入口失敗未建立 numeric root，成功分析使用新 root；沒有重跑完整 DSP 模型。

SD-FEC checkout 與額外授權的 P3 唯讀 query003 已成功，原始失敗 context 的唯一根因仍 UNKNOWN。兩個 MAC aliases 尚未直接對應；原 P3 DCP 開檔額度剩 0。

本階段已以本機 commit `f0a67da6d` 保存。後續 [TCC1 continuous owner](TX_CONTINUOUS_OWNER.md) 已實作 RF-domain credit／nonce／epoch／序號及逐框 CP／DAC 完成與 fault／cancel／reset，通過元件及保存模型刺激；尚未與本文件的同 SDK 完整鏈合流。新 core 的 4.069 ns OOC synthesis timing 尚未通過（WNS −3.478 ns），須先優化，再補 CDC／SoC／BSP／完整 firmware、實板與 RF 驗證。
