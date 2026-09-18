# 固定 fixture：priming → measured 兩-slot 離線重播

本輪僅改隔離 harness 的傳送 lifecycle；不修改 production RTL，不上板、
不發 RF，不執行 synthesis／implementation，不產生新 BOOT／bitstream。
exact 4.900 GHz／BW_LOW 主線不變，但本 DUT 停在 RFDC 之前，並不驗證 RF carrier。

**結論：第二個 slot 完整送出，FIR 前內容全部一致；FIR history 確實影響前端
172 個 complex samples，且全部可由連續歷史的整數 FIR 模型精確解釋。從
output index 183 起至結尾均相同。兩次傳送間的非零 idle 資料仍存在，不能宣稱
RF 已靜默或歷史 live timeout 已解決。**

兩個獨立 XSim process 的五份完整 traces 均逐 byte 相同。本輪未重現第二個
slot 缺失，但測的是相同隔離 candidate 和固定間隔，不是 deployed golden。

## 固定條件與比較範圍

- 同一原始 97,440-byte TX grid，SHA-256：
  `b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b`。
  兩個 slot 重播相同 bytes，沒有 SSB overlay、正規化或人工補零。
- 同一 selected-port-ready demux candidate、actual fragmenter／CDC FIFO／TX buffer、
  actual OFDM IFFT／CP、actual upIFS／vendor FIR。保留先前已記錄的 unused-input
  binding adapter、IP 路徑／target metadata 調整及唯讀 observer。
- OFDM 設定 `0x003890C8`／`0x00026B66`；BW_LOW=1、IFS=0。
  UDP clock 6,400 ps；RF clock 4,069 ps。只有最初 64 UDP cycles 的 reset。
- 兩條 selected TX switch route 仍是固定零延遲接線，不是完整 vendor crossbar。
  RFDC 端 ready 固定為 1；沒有 MAC／UDP receiver、實際 firmware、RFDC 或 RX model。

| Harness 事件 | UDP cycle |
| --- | ---: |
| Priming input start | 500 |
| Priming arm | 564 |
| Measured 前清除 trigger | 100484 |
| Measured input start | 100500 |
| Measured arm | 100564 |
| 固定模擬停止點（不含） | 220000 |

輸入起點間隔固定 **640 µs**；這不是 DAC 輸出空窗長度，也不是從歷史 live log
重建的間隔。第二次同樣保留 64-cycle late-arm。trigger 低態是重新 arm 的控制
交易，不是 TX reset；中間不重寫 OFDM／FIR 設定、不清 FIR history、不加 idle mask。

Fragmenter 的 `transfer_completed` 是 sticky level，不能把它仍為 1 當成第二次
完成。必須以第二次實際接受的 bytes、TLAST、`slot_processed` 及 FSM lifecycle 核對。

## 判讀規則（模擬結果前固定）

1. 分開比較 **內容** 與 **cycle／valid cadence**。同樣的樣本順序，不代表相同
   的啟動 latency；相同完整 trace，也不代表所有功能條件通過。
2. 每個 slot 預期 97,440-byte grid、14 個 OFDM symbols、30,944 個 CP 後 complex
   samples、247,552 個 x8 FIR valid outputs。TLAST 與最後有效樣本分開記錄。
3. FIR reference 以 actual accepted scalar inputs 做連續歷史卷積。idle clocks
   不是新輸入，因此不能在 reference 偷加零來清掉 history。
4. 同時比較第二個 slot 與獨立 zero-state FIR reference，量出歷史貢獻、最早
   divergence 與最後差異後的永久相等 suffix。不能只說「最後已一致」。
5. ready=1 的全時鐘資料線獨立分析。idle 非零資料在線路下游，不會倒灌改變 TX
   FIR 的歷史；它對 RF／receiver 狀態的影響不在本模擬範圍。
6. 不因 `timeout`、sticky completed、busyOut 或單一 TLAST 推論未觀測的事件。

事前 source review 另指出 OFDM preFFT 的動態啟動門檻可能跨 slot 保留；需以實際
trace 判斷是否影響第二個 slot 的啟動時間，而非預先認定為資料錯誤。
Q13 係數最後非零 tap 為 190，前一 slot 最後 scalar input 位於第二個起點前 8 個
插值樣本位置；若第二個 FIR input 內容一致，歷史項最多延伸到第二個 output
index 182，index 183 起應相同。實際結果仍須獨立核對，不能用此推導替代 trace。

## 結果

兩個 run 都正常抵達固定停止點；各記錄 346,030 RF cycles。
Vivado PID 為 714584／714586，獨立 XSim kernel PID 為 715440／715457。
來源：[process receipts](simulation/runs/priming_measured_001/process_summary.json)、
[kernel 對應](simulation/kernel_process_snapshot.json)。

### 1. 完整性與重現性

| 檢查 | Priming | Measured |
| --- | --- | --- |
| Grid／demux／fragmenter／CDC／TX buffer | 97,440 bytes，原 fixture SHA exact | 97,440 bytes，原 fixture SHA exact |
| UDP datagrams／fragmenter slot TLAST | 12／1 | 12／1 |
| OFDM output | 30,944 complex samples，1 TLAST | 30,944 complex samples，1 TLAST |
| FIR accepted scalar inputs | 30,944 complex samples | 30,944 complex samples |
| FIR valid output | 247,552 complex samples | 247,552 complex samples |
| 與 cold 的 grid、IFFT input／raw／scaled、CP、serializer 內容 | 全部 bit-exact | 全部 bit-exact |
| CP／symbol body | 14 個 symbol 全部 exact | 14 個 symbol 全部 exact |
| FIR 與連續 history 整數 reference | 全部 bit-exact | 全部 bit-exact |

合計 495,104 個 FIR complex outputs 皆符合 history-aware Q13 convolution；
兩個 run 各自的 10 項數值／內容 acceptance checks 全數通過。
**這些 checks 不包含 idle 歸零或 TLAST 位於最後有效樣本，不能解讀成整個 TX 功能 PASS。**

[INDEPENDENT_AUDIT.json](INDEPENDENT_AUDIT.json) 由主代理另行讀取完整檔案核對：
`udp.csv`、`rf.csv`、`ofdm.csv`、`upsample.csv`、`lifecycle.csv` 五份 traces
在 A／B 間完全相同，沒有 within-lifecycle divergence。第三方 source reviewer
亦確認新 run 的前 137,615 RF cycles 與舊 cold trace 的全部共用欄位一致，
不是只比對最後輸出長度。

Fragmenter 在 UDP cycles 12,933／112,933 各接受一個 slot TLAST，並在
12,934／112,934 各出現新的 `slot_processed`。第二次開始時 completed 已為 1，
證明它不能獨立代表第二次完成。沒有中途 reset。新加的五個 FIFO 檢查皆未見
write-while-full／read-while-empty；有正常 backpressure，不是把所有 ready 強迫拉高。

### 2. 最早內容 divergence 與 convergence

以下 sample index **從 0 起算**，皆指第二個 FIR valid output slot：

| 事件 | Sample index | RF cycle | 意義 |
| --- | ---: | ---: | --- |
| 最早數值不同 | 0 | 171125 | warm 為 `(-3956,-4919)`，cold 為 `(0,0)` |
| 最後一筆數值不同 | 182 | 171216，lane 0 | 差異僅落在 index 0–182；共 172 筆不同 |
| 從此至結尾 scalar 全相等 | 183 | 171216，lane 1 | 後續 247,369 個 complex samples 全部相等 |
| 第一個整筆 64-bit word 相等且之後皆相等 | 184／185 | 171217 | 前一 cycle 的 lane 0 仍不同，不可混為整個 cycle 已收斂 |

第一個數值差異在 **FIR output**，不是 grid、IFFT、CP 或 serializer。
實際結果精確符合模擬前建立的 [prediction](reference/prediction_001/prediction.json)，
以及另一個 reviewer 獨立實作的 Q13 polyphase 前端計算。

所有差異都在第一個 CP 名義上的 3,200 個插值輸出位置內；14 個 symbol 的名義
useful-body 區域差異皆為 0。這是 sample-index 分區，沒有反向調整 FIR 的
96-sample group delay，也沒有因此證明 RX 的實際同步點、AGC 或 threshold 不受影響。
本 fixture 的 IFFT／FIR 輸出縮位均未發生 signed16 wrap。

因此這是**有界、可預測的 FIR 記憶效應**，不是此次看見的隨機資料錯誤；
在「每個 slot 必須與 zero-state 波形從第一筆就完全相同」的要求下則仍不相同。
單純等待 640 µs 起點間隔，不會清除 FIR history。

### 3. Streaming latency：不能與數值差異混淆

第一筆 accepted grid 出現在 RF 904／158192；第一筆 IFFT input 為
10551／167838；CP output 為 13733／171020；FIR output 為 13838／171125。

若各自以第一筆 accepted grid 為基準：第二個 grid 的第一個 cadence 差異在
sample index 2、RF cycle 158193；grid timing delta 範圍是 −2 到 0 RF cycles。
IFFT→FIR 各 stage 的相對時間則一致提前 1 RF cycle，但 ordered content 仍相同。

固定起點間隔 `640000000 ps = 157286 × 4069 ps + 3266 ps`，不是整數個 RF
period，故兩次 UDP／RF clock phase 不相同。這些小幅 timing 差異**不能直接
歸因 FIR history，也尚未以單變因試驗證明全部只來自 clock phase**。

先前 source review 提出的門檻假說本次未被觸發：全部 345,929 個解除 top reset
後的 RF samples，`pre_prog_empty_negate` 都是 3000，沒有變成 371。
因此本輪不支持「殘留的較低 OFDM 門檻造成差異」；保留 source 風險記載，不把
它寫成已觀測根因。

### 4. 空拍資料與 TLAST 風險仍在

| 全時鐘觀察區域 | RF cycles（含頭尾） | clocks | 非零／unknown |
| --- | --- | ---: | --- |
| Priming 前 | 101–13837 | 13,737 | 0／0 |
| Priming → measured 空拍 | 137614–171124 | 33,511，約 136.356 µs | 全部非零／0 |
| Measured 結束後 | 294901–346029 | 51,129，約 208.044 µs | 全部非零／0 |

兩段 idle 皆全程 valid=0、ready=1，word 固定為 `05dffe7f0e000529`，
解碼為 `I0=1321,Q0=3584,I1=-385,Q1=1503`；complex RMS 約 2915.247
（整數 IQ code units，不是 RF power 或 dBm）。這不是最後 valid word
`ed2fedfbef1cebd5` 的複製。

Priming 的 TLAST／最後 valid 為 137576／137613；measured 為
294863／294900；**兩次都早 37 RF clocks（150.553 ns）**，仍不是 FIR
最後輸出的完成確認。兩個 wrapper 的未連接 busyOut 末端仍為 1，因此也不能
宣稱所有內部狀態都回到 reset 初態。

idle 資料線在 FIR 下游，**沒有倒灌 FIR 的內部路徑**。所以它不是上述 172 筆
差異的額外輸入；兩個完整 FIR slots 都已由 actual accepted-input history
精確解釋。但 RF-DAC 不利用 TVALID 閘控資料，這段下游非零輸入仍需要查證。
本輪沒有 RFDC／RF／RX 模型，**尚不能判斷它對 RX PSS、threshold、CRC 或 timeout
的影響**。[AMD PG269，RF-DAC interface data formats](https://docs.amd.com/r/en-US/pg269-rf-data-converter/Interface-Data-Formats?contentId=623ocxmNoqMi3_QyGQtfWg)

## 對目前主線的意義與下一個單一驗證

本輪沒有重現兩-slot 資料遺失；不能據此排除 production 的原 demux late-arm
問題，也沒有修掉 RX BW_LOW packet_sync sparse-valid 問題。current source 與
deployed golden FPGA 的對應、實際 RFDC ready、類比訊號及 live 因果關係都沒有
取得新證據。不把此 candidate replay 當作已建立的 BW_LOW live baseline。

下一個最高資訊量的驗證是：**把本次同一份完整兩-slot、全時鐘 IQ trace 送入
既有 RX shadow，與僅將 TX valid=0 區間歸零的離線對照比較**。固定所有 valid
樣本、RX 設定及 candidate，只改 idle payload 這一個變因；比較 PSS correlation／
threshold／crossing 與其後的同步、成框。介面 packing／取樣率對應需先證實，
並明示採理想數位連接而非 RFDC／RF 實測。這可直接檢查非零空拍是否影響接收端，
不先改 production 或上板；本輪尚未執行這個對照。

## 可重現命令與產物

以下命令均由 repository root 執行；已存在的 run／output 目錄不覆寫，重跑需
使用新名稱。新產物在 `simulation/runs/priming_measured_001/{a,b}`；完整工具命令、
IP metadata／coefficients、DUT／observer diff、logs、PIDs 及 CSV 都保留。

```sh
python3 research/helix_tx_priming_measured_replay/simulation/run_waveform.py research/helix_tx_priming_measured_replay/simulation/runs/priming_measured_001 --arms a b
python3 research/helix_tx_priming_measured_replay/reference/validate_two_slot.py --run-dir research/helix_tx_priming_measured_replay/simulation/runs/priming_measured_001/a --output research/helix_tx_priming_measured_replay/reference/validation_a_001
python3 research/helix_tx_priming_measured_replay/reference/validate_two_slot.py --run-dir research/helix_tx_priming_measured_replay/simulation/runs/priming_measured_001/b --output research/helix_tx_priming_measured_replay/reference/validation_b_001
python3 research/helix_tx_priming_measured_replay/audit_two_slot.py research/helix_tx_priming_measured_replay/simulation/runs/priming_measured_001/a research/helix_tx_priming_measured_replay/simulation/runs/priming_measured_001/b
python3 -B research/helix_tx_priming_measured_replay/simulation/test_analyzer.py
```

本機工具為 Vivado／XSim 2022.2。兩次 XSim 都首次完成，沒有改資料或參數後
重跑挑選成功案例；數值 prediction 的 Python API 相容性錯誤另保留在
[ATTEMPTS.md](reference/ATTEMPTS.md)，不是 DUT failure。Analyzer 的六項 guard
tests 均通過，包括 unknown、不完整 frame、stall violation 及 early TLAST。

詳細證據：[simulation report](simulation/REPORT.md)、
[數值 A](reference/validation_a_001/validation.json)、
[數值 B](reference/validation_b_001/validation.json)、
[獨立 source／trace review](source_audit/REPORT.md)、
[independent lifecycle A](source_audit/lifecycle_a.json)、
[independent lifecycle B](source_audit/lifecycle_b.json)。

## 證據保存

[INITIAL_CONTEXT.json](INITIAL_CONTEXT.json) 固定本輪 schedule、source 與既有修改。
[COLD_COMPATIBILITY.json](COLD_COMPATIBILITY.json) 已核對 110 個 source／fixture／IP
pins 與封存 cold baseline 一致。四份既有 evidence seals（1746／319／584／1720
files）全部通過，先前結果不覆寫、不補改。

既有 cold baseline：[完整報告](../helix_actual_tx_waveform_replay/REPORT.md)。
本輪全部新產物只放在本目錄。

最終來源與舊 evidence 驗證：[INTEGRITY_FINAL.json](INTEGRITY_FINAL.json)。
本輪封存：[SHA256SUMS](SHA256SUMS)、[SEAL_SUMMARY.json](SEAL_SUMMARY.json)。
