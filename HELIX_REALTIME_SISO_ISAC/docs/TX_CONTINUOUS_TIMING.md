# TCC1 RF-domain 控制路徑的 timing 優化

2026-11-15：保留 4.069 ns 模型 clock、FPGA part、Vivado 2022.2 與授權環境，OOC synthesis WNS 從 **−3.478 ns 改善為 +0.307 ns**，setup failing endpoints 從 739 降為 0。這一項通過的是 RF core 的 synthesis timing，尚未執行 place/route 或取得整板 timing／CDC／I/O 資格。

| 同條件量測 | 原 OOC001 | 新 OOC002 |
| --- | ---: | ---: |
| WNS，ns | −3.478 | +0.307 |
| 最差 data path，ns | 7.430 | 3.645 |
| 最差邏輯層數 | 45 | 13 |
| setup failing endpoints | 739 | 0 |
| LUTs | 3094 | 1139 |
| registers | 1063 | 1074 |
| blackboxes | 0 | 0 |

[同條件比較收據](../results/tx_continuous_timing_001/TIMING_COMPARISON_001.json) 綁定兩份實際 tool／source／reports；原負 slack 與原始收據保持。沒有放慢 clock、加入 false paths 或改變 port 介面。1074 個 mapped FF 的 INIT 都是 0；initializer／OOC clock-source 等工具警告保留，未據此宣告實板 startup/reset。

## 改了什麼

原核心在同一 cycle 串接多組完整 64-bit 序號的加減、比較及下一階段判斷，最差路徑由 `completed_reg[4]` 到 `fault_sequence_reg[0]`。新版以小容量 stage ledger 處理每 cycle 的 credit／合法次序，完整 64-bit nonce／epoch／各階段 sequence 仍保留。

| ledger | 與完整序號的關係 |
| --- | --- |
| `in_flight` | begun − completed，0..2 |
| `commit_wait` | committed − released，0..2 |
| `cp_wait` | released − cp_completed，0..2 |
| `dac_wait` | released − completed，0..2 |
| `cp_ready_frames` | cp_completed − completed，0..2 |
| `dac_active` | started − completed，0..1 |

Production 仍檢查小容量 bounds／conservation 與實際 stage event 資格，保留 first-word reservation、qualified commit／CP／DAC、timeout、END、fatal priority、MAX64／epoch、cancel/reset 及故障身分。另在 simulation 中獨立檢查 ledger 與完整未截斷序號之差；代數關係與執行身分見 [INVARIANT_MAP](../results/tx_continuous_timing_001/INVARIANT_MAP_001.json)。

## 行為驗證

- [units004](../results/tx_continuous_units_004/RECEIPT.json)：原 35 個情境通過，包含短尺寸單 burst 20 框。
- [saved005](../results/tx_continuous_saved_005/RECEIPT.json)：七個完整長度保存 DSP **模型**情境通過；正向含 24360 grid／30944 CP／247552 DAC words。
- [unit lockstep002](../results/tx_continuous_lockstep_units_002/RECEIPT.json)：644 個 rising edges 的新舊 31 個輸出完全一致，MAX64／epoch 的 constructed forces 同時施於兩個 DUT，沒有跳過情境。
- [saved lockstep001](../results/tx_continuous_lockstep_saved_001/RECEIPT.json)：724899 個 rising edges、31 個輸出一致，涵蓋正常及六種故障變異。

比較使用封存的優化前 owner，只改 module 名稱以同時編譯；兩個 DUT 共用相同時鐘與輸入，逐 clock 比較資料、ready／credit、全部序號、first fault／aborted context 與事件 pulses。這是上述刺激的 lockstep 證據，不宣稱 universal formal equivalence。第一個比較 fixture 曾因 golden instance 早於 stimulus 宣告而 compile FAILED、沒有執行 simulation；失敗保留，修正只改 fixture 插入位置，未重跑已通過的獨立 units004。

保存模型不屬 Saved RF，也未重跑原 IFFT／CP／FIR、MATLAB、encoder／decoder 或 CRC。原 `tx_chain_019` 仍為 FAILED。完整同 SDK／MAC／DSP 的有限兩框基準與本新版 owner 尚未合流。

Host150 **1068／1068** 通過，924 個來源在執行前後一致；[最終稽核](../results/TX_CONTINUOUS_TIMING_FINAL_AUDIT_001.json)核對 6791 個 pins 與所有程序終止。

下一步補 coherent command/status CDC、frozen status 與 stale snapshot／epoch 處理、固定 profile 的新版 ARM/backend，再接同 SDK／MAC／原 DSP 的 continuous 多框與數值驗證。實體 SoC／BSP／firmware、DMA/cache、PNR／整板 timing、RF 影片及相干 RD 仍待完成。
