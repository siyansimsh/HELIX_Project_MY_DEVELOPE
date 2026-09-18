# 兩-slot 全時鐘 TX IQ → RX shadow：raw idle 對 zero idle

本輪是 exact 4.900 GHz／BW_LOW 主線的 **simulation-only 除錯分支**。
不修改 frozen production RTL，不上電、連板或發 RF，不執行 synthesis、
implementation、BOOT／bitstream 生成。所有新產物僅在本目錄。

## 固定比較與輸入語意

重播上一輪兩-slot trace，SHA-256：
`118bc7aa99701505245aac73c7a91e7bd63f40cdd9a35db9f995534f453fd8df`。
沿用 actual TX FIR 輸出，包括第二個 slot 原有的 retained-history transient，
不重新產生 TX、不補 SSB、不改幅度、不修 TX TLAST。

| 項目 | 兩臂共同設定 |
| --- | --- |
| 全部 source rows | 346,030，cycle 0–346029，不刪 prefix 或新增 tail |
| 模擬 clock | 4,069 ps，每 clock 2 complex samples，首 rising edge 2,034 ps |
| RX reset | 原 trace cycles 0–100；其後不 reset、不加 dirty prelude |
| RX raw valid | 每 clock 都是 1；TX valid 不 gate RX |
| IQ bridge | TX low→high `I0,Q0,I1,Q1` 重排成 RX `I0,I1,Q0,Q1`，原 bit pattern |
| RX path | actual HBF → LOW detector／repacker → PSS／threshold → CP/CFO → packet RAM／candidate |
| RX candidate | 既有 gap-hold SHA `f06fadff…94d6`，delay 10392、slotLength 15472 |
| 唯一變因 | raw：所有原始 IQ；zero：僅 TX valid 恰為 0 時把 IQ 歸零 |

本次為兩個 treatment 各一個獨立 XSim process，**不是同條件 repeatability 的
兩個 replicates**。前輪兩-slot TX trace 的獨立 process equality 保持既有證據地位。

[Bridge manifest](bridge/fixture_001/manifest.json) 全數核對：247,552 個 TX-valid
clock rows 的 payload 不變；98,477 個 known TX-invalid rows 中，84,640 個有
實際 bit 變更，僅落在 cycles **137614–171124** 與 **294901–346029**。
初始 cycle 0 的 TX valid／IQ 是 X，且 reset=1，兩臂都保留；post-reset input
全部 known。第一個可能由 intervention 引起的分歧是 cycle 137614。

### 不是 RFDC 或類比 loopback

這是 unity-gain 理想數位連接至 **post-AGC/post-CFO-correction、pre-HBF**。
未納入 RFDC interpolation／decimation transfer function、NCO、類比路徑、noise、
ADC clipping、AGC 或 CFO correction 回授。RX 的 CFO estimator 有執行，但它的
結果不會改變前端 replay samples。Exact 4.900 GHz 是專案主線，不是本模型中的 RF carrier。

### 固定 grid 的 PSS 已直接核對

原 97,440-byte grid `b16cfc06…e29b` 與 Campaign 4P9 TX text 的解析 bytes 完全相同。
第 9 個 OFDM symbol（zero-based 8），active bins 806–932，127 個 complex bins
全部等於 **16384 × nrPSS(0)**；掃過 14 個 symbols／全部 127-bin windows，只有
這個 exact PSS occurrence。沒有「因為 grid 少 PSS 所以才沒偵測」的預設。
[獨立 sequence check](source_audit/grid_pss.json)。

舊 synthetic full-slot fixture 曾 overlay separate SSB，且做 peak normalization；
那不代表本次 grid 沒有 PSS，也不能把舊 fixture 的 detection 結果移植成本次
gain=1／無 AGC 的 positive-control 結論。SSB 非 PSS 區域與 separate artifact
的 576 個 complex entries 至多差 1 LSB，PSS 本身則完全一致。

## 結果

**Idle payload 確實改變 HBF、correlation／threshold、CP 及部分 packet 資料；
但這份固定 trace 中，兩次 PSS／CFO 事件與 packet 控制完全相同。第一個完整
frame 的末 8 words 不同；第二個已觀察到的 11,453 words 全部 bit-exact 相同，
不能把尚未觀測的第二個 frame 尾部也宣稱相同。**

兩個 fresh XSim kernel **728387／728407** 都完成全部 346,030 rows，exit=0，
沒有 simulator retry。實際 Vivado PIDs 為 727542／727541，launcher PIDs 為
727469／727472；總 wall time 約 1710.014／1666.508 秒。
[Process receipts](simulation/runs/idle_001/process_summary.json)。

### 1. PSS／CFO 與成框事件：兩臂一致

| 指標 | Priming | Measured | Raw vs zero |
| --- | ---: | ---: | --- |
| Qualified comparator crossing cycle | 97071 | 254351 | 相同；各臂共 2 次 |
| Comparator ordinal（zero-based）／offset | 3024／1 | 7939／1 | 相同 |
| Accepted PSS cycle／cell | 97126／0 | 254406／0 | 相同；各臂共 2 次 |
| Accepted 時的 25-bit threshold | `0x00073F6` | `0x0007411` | 各事件的兩臂值相同 |
| CFO event cycle／19-bit 值 | 121181／`0x00166` | 278461／`0x00166` | 相同；signed Q15 integer = 358 |
| Packet valid+sync 起點 | 97130 | 254410 | 相同 |
| 已觀測 packet words | 15474 | 11453 | 相同 |
| Packet TLAST | cycle 220914，valid=1 | 觀測窗內沒有 | 相同 |

每臂 internal／visible packet 均 **26927 valid、2 sync、1 TLAST**；所有受測
stage 的 valid cadence 在兩臂間都相同。沒有額外 PSS、沒有遮 PSS pulse、沒有
因 idle 歸零而多取得或少取得事件。[主代理獨立核對](INDEPENDENT_CHECK.json)。

第一個 frame 確有 TLAST，但實作長度是 **15474 words＝30948 complex＝123792
bytes**，不是名義 15472 words／30944 complex／123776 bytes；原 counter 的
多 2 words 行為沒有修正，更不是 97,440-byte RX7.2x grid／UDP 匯出完成證據。

第二個 frame 最後已觀測 valid 在 cycle **346026**。若維持受測每 8 clocks 一拍、
沒有 retrigger／reset，其 nominal candidate TLAST 應在 **378194**，超過原記錄
終點 346029；尚差 **4021 words**。因此分類為 **right-censored／觀測截尾**，
不是已觀測的成框失敗，也不是完整第二 frame PASS。沒有偷偷補 input 或 tail。

### 2. 差異何時出現，第二個 slot 內何時恢復相等

以下全部為原 TX trace 的 zero-based RF cycle。收斂欄表示：第二段有效 TX
區間 171125–294900 內，最後一筆差異之後的**第一個共同有效、且此後該區間
內所有有效輸出皆相同**的 cycle，不以沒有 valid 的空窗宣稱收斂。

| RX stage | 首個 qualified 數值差異 | 第二段最後差異 | 第二段有效輸出收斂 cycle |
| --- | ---: | ---: | ---: |
| HBF scalar | 137715 | 171251 | 171255 |
| FILTER repacker | 137720 | 171256 | 171264 |
| LOW detector mux | 137835 | 173035 | 173067 |
| PSS prefilter | 138655 | 176671 | 176703 |
| PSS correlation | 139212 | 184236 | 184268 |
| Dynamic threshold | 138693 | 184357 | 184389 |
| CP correlation | 137874 | 208114 | 208146 |

上述收斂全部早於第二個 accepted PSS **254406**。CP 的較長歷史符合其
256-sample lag、18-sample moving window、跨 4 symbols 的延遲相加結構；不能
把較慢的收斂直接稱為隨機或無界 stale-state bug。

兩臂初始 **全部 46 欄、cycles 0–137613 完全相同**，通過 intervention 前的
控制核對。記錄尾端再次施加不同 idle payload，HBF／threshold／CP 等當然又
不同，所以沒有「整份 trace 最終全部收斂」的結論。
[分段、逐 stage 分析](bridge/analysis_001/analysis.json)。

### 3. Threshold 差異是實際狀態反應，不是錯拍比較

原 idle 重複樣本為 `1321+j3584`、`-385+j1503`，平均值 `468+j2543.5`，
不是零平均值。穩定 idle 時 actual HBF 的有效輸出為 `453+j2464`，zero 臂為 0；
raw threshold 為 **96089（0x0017759）**，zero 為 **16（0x0000010）**。
這些是此理想數位邊界的 integer code values，不是 RF power。

獨立逐 register 整數模型核對 actual `PSS_THRESHOLD` 與 `PSS_TH_COMPARE` 的
完整 pipeline、signed width、threshold latch／slice、window 與 offset；兩臂
各 **2,076,180 個欄位檢查全部相符**。它使用 actual prefilter／correlation 作
輸入，不是假稱完整 receiver 都有獨立 bit-exact golden。
[Raw oracle](ORACLE_RAW.json)、[zero oracle](ORACLE_ZERO.json)。

| 真正 comparator window-start cycle | 已鎖存 signed correlation | 已鎖存 signed threshold | Margin | A/B |
| --- | ---: | ---: | ---: | --- |
| 96941 | 2209 | 930 | 1279 | 相同 |
| 254221 | 1537 | 930 | 607 | 相同 |

這些是已對齊的 comparison operands，**不同於 accepted PSS 當下的 raw threshold
port**。Priming／measured 的 margin 不相同，但各事件在 raw／zero 間完全相同，
所以不能把兩 slot 自身的 margin 差異歸因於這次 idle intervention。

### 4. Packet 控制相同，但第一個 frame 的尾部並非 bit-exact

唯一 qualified packet payload 差異在第一個 frame **indices 15466–15473**，
共 **8 words＝16 complex samples**，cycles **220858–220914**。其中 6 words
仍位於名義 0–15471 範圍內，不能把全部差異都當作 counter 額外多出的 2 words。
本輪沒有實際 OFDM FFT/crop alignment，尚不能斷言它們會造成 grid／BER 錯誤，
也不能斷言會全部被 CP 處理排除。

既有未修改的 packet RAM write-history oracle，對每臂 **26927/26927 words**
全部相符、0 same-address collision。8 個不同 payload 來自**相同地址、相同
write cycles 137720–137776** 所儲存的不同 repacker 資料，不是地址跳錯或
sync marker 分歧。第一筆差異讀址 11199，packet cycle 220858 對應 repack
write cycle 137720；差距 **83138＝10392×8+2** clocks。
[RAM 來源核對](source_audit/packet_ram_summary.json)。

第二個 frame 首筆取自 repack write **171272**，已晚於 repacker 的有效收斂
171264，解釋其已觀測 **11453 words 全部相同**。這是已觀測 prefix，不是
第二個完整 frame 的證明，也不把 write-cycle 所在區間冒充 HBF 每筆原始 sample
的精確來源標籤。[獨立固定延遲 mapping](bridge/packet_mapping_001.json)。

### 5. 啟動 unknown 仍保留

兩臂共同的 correlation 在 cycles **332–4396** 有 128 筆 valid-qualified X，
comparator 在 **335–4399** 也有 128 筆（每 32 clocks 一筆）。Offset 在尚未
選到 peak 前亦為 X；這不是額外 accepted PSS。另有共同的 reset-release
valid／packet flag 未定義尾段，詳見 simulation report。有效 packet／CFO payload
沒有 X，input 的唯一 X 是 reset 內 cycle 0。**不能把整個 startup 稱為全 known
或 reset-clean PASS**，也不能把兩臂共同的 unknown 歸因於 idle 歸零。

## 判讀與保留邊界

- Raw comparator crossing 採 `compare_valid && compare_crossing`；不把跨 sparse
  clocks 保持為 1 的訊號每 clock 算一次。Accepted PSS 採真正送 packet_sync 的 pulse。
- Actual comparator 用 signed 16-bit correlation，對照 latch 後的 threshold
  bits20:5；不是同 cycle correlation 對完整 25-bit threshold 直接相比。
- 已沿用的 candidate 仍可產生 **15474 words** 的 terminal-count frame，比名義
  slot 15472 多 2 words。有 TLAST 不代表名義 frame length／RX grid／Host decode PASS。
- 固定 record 到 cycle 346029；若第二個 packet 讀出需要更晚 clocks，缺 TLAST
  必須區分為有限觀測截尾，不添加 input 來取得成功表象。
- 原 production sparse-valid relock、TX demux late-arm、current-source/deployed-image
  lineage、Host/UDP completeness 皆沒有被這個 candidate-only replay 自動解決。
  任何結果都不直接證明七月 BW_LOW no-data、BW_HIGH CRC/BER 或 STRICT_THIRD_ONLY 根因。

## 下一個最高資訊量的單一驗證

用這次**已完成的第一個 packet 的兩份 all-clock traces**接上既有 actual RX
OFDM FFT＋crop，維持 candidate／10392／CP／crop 設定不變，核對這 8 個尾端
words 的差異是否真的進入 useful FFT window 與 97,440-byte grid。這可區分
「packet 邊界資料差異」與「實際接收 grid 差異」，不用上板，也不需要先修改
RTL 或人造補齊第二個 frame。本輪尚未執行此下游驗證。

若之後要聲稱第二個 frame 完整通過，仍須另取得足夠長的 actual TX 觀測尾端
再重播；不能用本次 prefix equality 替代缺少的 4021 words。

## 證據與重現

- [事前固定計畫](PLAN.md)
- [IQ bridge 與生成方式](bridge/REPORT.md)
- [Simulation manifest](simulation/runs/idle_001/manifest.json)
- [Source／fixture 獨立審閱](source_audit/REPORT.md)
- [本輪起始 source／舊證據 snapshot](INITIAL_CONTEXT.json)：1,736 pins；5 個舊 seals
  共 5,237 files 已全部通過。既有四份 tracked 文件修改原樣保留。

工具：Vivado／XSim **2022.2**，7 個 actual vendor PSS FIR IP＋actual packet RAM，
XCI 的 original xczu28dr behavioral part 不變。僅 relocation paths 與 Vivado
自動清空的 BASE_BOARD_PART metadata 不同，沒有改 component／model parameters。
Metadata checker 一次過嚴的 expectation 已記錄於
[ATTEMPTS.md](simulation/ATTEMPTS.md)；不是 DUT failure，沒有改 simulation input 或重跑。

```sh
python3 -B research/helix_tx_idle_rx_shadow/bridge/build_bridge.py --output research/helix_tx_idle_rx_shadow/bridge/fixture_001
python3 -B research/helix_tx_idle_rx_shadow/simulation/run_rx.py research/helix_tx_idle_rx_shadow/simulation/runs/idle_001
python3 -B research/helix_tx_idle_rx_shadow/independent_check.py research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/raw_idle/rx.csv research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/zero_idle/rx.csv --output research/helix_tx_idle_rx_shadow/INDEPENDENT_CHECK.json
python3 -B research/helix_tx_idle_rx_shadow/threshold_oracle.py research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/raw_idle/rx.csv --output research/helix_tx_idle_rx_shadow/ORACLE_RAW.json
python3 -B research/helix_tx_idle_rx_shadow/threshold_oracle.py research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/zero_idle/rx.csv --output research/helix_tx_idle_rx_shadow/ORACLE_ZERO.json
```

已存在 outputs 不覆寫；重現時使用新名稱。前 20k／100k／200k 的 oracle 自我核對
保留為 `ORACLE_PREFIX_*.json`，明標 prefix-only，不拿來替代兩份 complete-trace
結果。獨立 input checker 的 5 個 negative guards 通過。

最終 source／舊 seals 核對：[INTEGRITY_FINAL.json](INTEGRITY_FINAL.json)。
本輪封存：[SHA256SUMS](SHA256SUMS)、[SEAL_SUMMARY.json](SEAL_SUMMARY.json)。

以上為 current source／隔離 simulation evidence，不是 deployed golden BOOT 身分證據。
