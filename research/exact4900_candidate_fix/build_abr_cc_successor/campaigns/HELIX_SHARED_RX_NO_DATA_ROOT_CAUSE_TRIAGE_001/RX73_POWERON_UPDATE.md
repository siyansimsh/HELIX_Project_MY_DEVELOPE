# RX7.3 重新上電後 PASS：共同 RX no-data triage 補充

2026-10-15，Asia/Taipei。僅分析既有 receipts 與封存來源；**TX=0、board commands=0、RF=0、XSim=0**。未修改程式、重跑 decoder、建立新 campaign 或啟用任何 live 額度。

**結論：保留 PASS_ONCE，記錄「重新上電後恢復收發的觀察」。尚未找到根因，也未能區分「開機後未完成正常初始化」與「運行中進入異常狀態、既有恢復流程不足」。不標記 ROOT_CAUSE_FIXED。**

## 1. 僅比較最後一筆 RX7.3 no-data 與本次 PASS

| 項目 | A：重新上電前最後一筆 RX7.3 | B：重新上電後 RX7.3 |
|---|---|---|
| Run | `A01_RX73_PRE_STATUS_SKIP_001` | `A01_RX73_REBOOT_RECHECK_001` |
| 執行時間（10/14） | 22:45:02～22:45:03 | 23:56:48～23:56:49 |
| Operator-attested session | 約 20:20；當時聲明延續 session | 約 23:40 的新 session；精確開機時間未知 |
| BOOT 聲明 | successor `94f36a…4f906` | 相同 artifact SHA；active BOOT 依操作者確認，非獨立硬體讀回 |
| 實際 runner SHA | `5009bb62…615cc` | **完全相同 binary**；沒有重編 |
| Profile | exact4.900GHz、BW_LOW/SCS30、QPSK/n145/r490、10392、TX7.2x→RX7.3、20dB | 全部相同 |
| Waveform／SSB／MAT／decoder | manifest 中的 expected 與 actual provenance | **整份 `control.provenance` 相同** |
| 前置觀測開關 | 21 config guard；15 status=`SKIPPED_BY_EXPERIMENT` | 相同；不是這次才略過 status |
| 已讀配置 | 前置／後置各 21 RFDC config；PL 28/28、LDPC 11/11 PASS | RFDC 兩份表各自 21 個 address/raw 與 A 完全相同；PL／LDPC 同樣 PASS |
| 流程 | RX disabled → priming → barrier 0→1 → enableRX → measured → triggerRX/collect → 後置 36 reads → cleanup | 相同 acquisition；timeout 與後置觀測未改 |
| Transport | 0 B／0 datagrams；all-UDP PCAP 無 RX data | **91,088 B／12 datagrams**，PCAP/raw 一致 |
| Decode | 無 raw；LLR／CRC／BER=N/A | 22,772 positions；21,867 valid lanes；43,734 LLR；pre-LDPC errors=31 `[9,9,13]`；CB 3/3、TB PASS、BER 0/21,504、payload SHA exact |
| 原始結果 | `TRANSPORT_FAIL — timeout_no_data` | 原始 classifier `PASS`；POSTRUN 限定 **PASS_ONCE** |
| 實際用量 | 1 process／2 TX reservations／2 triggerTX／1 triggerRX；無 retry | 相同 |
| Cleanup | 最後 `enableRX 0` 已送出；Host 程序退出、ownership lock 釋放 | 相同；兩筆皆無 cleanup 後 PL reset/gate 的獨立觀測 |

完整共同身分：

```text
BOOT    94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906
Runner  5009bb62d861808e81e8db0b6e52118b07fcebca5c5d69dda62838e3b7b615cc
TX text fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c
SSB     2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175
MAT     1c8d4efc12c51062ea94f7ceb9ba7ceee32eb0914c479ad931f41d43a1d65336
Decoder f7be931c8cf7ef44d92fc9a63cc000481925da58d06f6ae183acb25249a120e8
Payload abb6c05f86e9dc5c8817f54997396c9ee68895d5f41e35ba34a5877f501c1e1b
```

本輪重新核對 candidate binary／acquisition／launcher hashes 與封存 identity 相符。外層人工命令的 run ID、結果目錄及 UART 檔案有變更；原收發核心相同。A 的 Host control datagrams=249，B=250，不能將「相同 binary／流程」擴張成每個 polling 次數、控制間隔或完整 wire transcript 都逐 byte 相同。

**現場變更的已知範圍：**兩筆執行前都確認 20 dB conducted 接線正確、板卡獨占。操作者後來更正，兩筆之間確有開機或其他平台測試，B 前再次確認回到指定 HELIX successor，開機約 23:40。中間完整操作、電源 off/on 時點與接線操作沒有完整紀錄；不能稱為「只改電源、其餘物理條件全程不變」的受控對照，也不能把軟體 reboot 與完整掉電／PL 重配置視為已獨立辨識。

### 同筆交易的後置 runtime 差異

| 已有後置 snapshot | A no-data | B PASS | 僅能記錄的差異 |
|---|---|---|---|
| DAC tile0 `0xB00C4228` | `0x0040FC4F` | `0x00C0FC4F` | XOR=`0x00800000`，bit23 |
| ADC tile2 `0xB00DC228` | `0x0040FC6F` | `0x00C0DC6F` | XOR=`0x00802000`，bit13/23 |

其餘 13 個已觀測 unique addresses 的 raw 相同；tile current state 均 `0xF`，既有 decoder 的 power-up／PLL lock／FIFO enabled 均為 1。**bit13/23 語義及因果仍 UNKNOWN。**兩筆均略過前置 15 status，這是收包／timeout 後的值，無法判定差異在失敗前已存在，或是交易結果造成。

**13-read 計畫不能作失敗狀態快照：**實際只讀了 commit 與 M00，後者為 `0x80000000`；其餘 11 項（含 RX completion）未讀。事後 UART 與操作者更正證實期間已有開機／其他平台操作，當時讀值無法歸屬到 A 的配置。保留原 `READ_OR_STATE_ATTRIBUTION_INCOMPLETE` 判讀，不用 M00 值推導此次 no-data 根因。

## 2. 同一電路，不同操作重建的狀態範圍

以下是**封存 ELF／BD／RTL 的實作範圍**。命令送出、AXI register 值相符、reset 在各 clock domain 生效、內部資料真的通過，是不同的證據；本輪沒有取得後兩者的實板波形。

| 操作 | 已確認會建立／重設的狀態 | 範圍界線 |
|---|---|---|
| 完整 power-on＋PS/PL configuration＋boot driver | PL configuration 重新載入 bitstream 指定的初值；PS `pl_resetn0` 經各 domain reset block 接到 AXI、UDP、ADC、DAC 等 reset。Firmware `init_drivers` 依序進入 clockCFG、RFDC driver、`conv_init` 的 ADC/DAC tile reset/status，及 GPIO、DMA、UDP、TX/RX switch 初始化 | 這是完整流程的 source 範圍，不代表兩筆有完整 boot 完成證據。沒有證明每顆 RAM 清成 0、MTS 已校準或每個 domain 已就緒；途中失敗可能提早返回 |
| 每次 runner 的正常初始化 | constructor／`initPlatform` 將 LBM_START 拉低，TX/RX GPIO reset 拉高約 10 µs 再釋放；接著 digital configuration 包含 RX disable、stream／route／PL／LDPC 設定，RFDC programming／readback，載入 SSB | `initPlatform` 本身不重新執行 clockCFG 或 RFDC tile boot reset。正常 RFDC 設定**會**設定 NCO/mixer，並呼叫 ResetNCOPhase／UpdateEvent；不能說 NCO 完全未重設，也不能等同完整 converter startup |
| `enableRX(false)` | GPIO84/EMIO6 gate=0；GPIO79/EMIO1 RX reset pulse 約 10 µs。經 BD 的 UDP／ADC domain reset 路徑送到 RX datapath、RX buffer、Stream RX fragmenter/FIFO；具體範圍見下表 | 不重寫 RFDC、外部 clock，不等同全域 UDP reset、RX selector AXI bank reset 或 Stream AXI command latch 清零。`enableRX(true)` 只設 gate，沒有相同 reset pulse |
| trigger 清除／重新觸發 | Firmware `triggerRX/TX` 寫 Stream control=0、既有 1 µs 間隔、寫 transfer size，再寫 RX/TX trigger bit；RX ACK 在最後 trigger write 前送出 | 清 control 是更新 command latch。fragmenter 僅在 `WAIT_TRIGGER` 偵測 trigger edge；`SEND/IDLE` 沒有「trigger 降低即 abort」分支。因此清 trigger **不是**通用 FSM/FIFO reset，ACK 也不是資料流完成 |
| timeout cleanup | 本 A01 的 receive timeout 返回後仍做後置 36 reads；完整性判定失敗進 catch，呼叫 `disable_rx()`→`enableRX(false)`，保存失敗、關閉 Host 資源 | 使用同一 RX reset 範圍；不重新做 clock／tile startup／全域 UDP 初始化，也未驗證 reset 在每個 domain 的實際效果。可 reset 的 completion 會失去失敗當時的狀態；cleanup 後不能回推交易內部狀態 |

### RX reset 在共同路徑的具體涵蓋與缺口

| 邊界 | 封存來源可確認 | 仍不能證明 |
|---|---|---|
| 同步／OFDM 前端 | RX reset 接到 AGC、filter/CFO、SSB/packet_sync、OFDM 等 datapath reset ports。`packet_sync` reset 將 slotCounter=0、lock=1、輸出 valid/TLAST/sync=0 | 不等於接收已重新找到同步；packet buffer BRAM instance 沒有同一 reset 清內容的 port。未逐級證明所有 leaf/FSM 狀態被清乾淨 |
| RX switch、combiner、controlled buffer | RX reset 接到 RX switch AXIS ports、combiner、兩個 buffer FIFO；buffer 的 write FSM 回 SEND、wr_en=1、合計 occupancy register=0 | Switch 的 **AXI configuration bank** 與 buffer threshold register 走另一路全域 AXI reset；不能將 datapath reset 當成 selector／threshold 清零，也沒有 active mux/beat 流量讀回 |
| Stream RX FIFO／fragmenter | `rx_path_aresetn` 重設 fragmenter 的 state=`WAIT_TRIGGER`、counts／completion／trigger edge history=0；RF-domain FIFO reset 經專用 reset synchronizer，`rx_init_sync_ff` 回 0 | Stream AXI register bank 使用 `udp_aresetn`，不隨同一 GPIO RX pulse 清除。reset 釋放與資料 CDC 仍需目的 clock；沒有實板逐 domain clock/reset 波形 |
| Shared export → UDP | RX reset 涵蓋 export 的 RX input reset；全域 UDP reset 另涵蓋共用 interconnect、register slice、eth DMA 與 Stream AXI bank | 不能把 RX disable 解讀成整條 UDP/IP/MAC、目的端／ARP、仲裁與所有 AXI bank 都重新初始化；其失敗時內部狀態未觀測 |

因此不能直接說「原 cleanup 完全沒有 reset FIFO」，也不能說「原 cleanup 已保證回到完整上電後的狀態」。**同一 BOOT 與相同 register 值，不能代替 FSM／FIFO／CDC 及 clock/runtime 狀態的證據。**

另有一項具體的開機契約缺口：封存 application ELF 的 `main_thread` 在 `0x2498` 呼叫 `init_drivers` 後，於 `0x249c` 直接呼叫 `create_udp_task`，**未檢查初始化回傳值**。所以控制介面有回應不構成全部 driver 初始化成功的證明。這是可確認的程式行為；A 的不完整 UART 沒有證明該次初始化實際失敗，不能將它命名為根因或直接修改 firmware。

## 3. 目前判斷與一個最小後續檢查

**未能區分兩種情況，也沒有足夠證據選定具體修正。**

- 「開機後未完成正常初始化」仍相容：A 的資料沒有提供完整 boot 成功紀錄；控制 ACK 與配置 guard 不驗證完整 startup／資料流。
- 「運行中失常、恢復流程不足」也相容：完整上電能重建普通 RX cleanup 未涵蓋的狀態；但這兩筆證據沒有 A 所屬 session 先成功、後失敗的時間鏈，不能聲稱已證明發生過運行中退化。
- 本次 B 證明這套 successor＋相同 Host candidate 可以完成實板 bit-exact RX7.3；不能單憑這筆判定重上電、移除 status reads、某個 RFDC bit 或某段 reset 修好了根因。

**單一後續檢查建議：將下一筆原定、另行授權的 RX7.3 收發，綁在這個「已證實 PASS」且未被 reboot／其他平台或控制程式改動的同一 session，使用完全相同 runner 與原順序 A，只做一筆、無 retry。**沿用既有 UART／receipts 記錄 PASS 後至下一筆的操作連續性，不新增 readback、reset、sleep 或 harness。若該 session 已變更，就不能沿用這個比較前提，不為本檢查安排 reboot。

| 下一筆結果 | 對這個二選一問題的資訊 |
|---|---|
| 同一已 PASS session 再出現 `timeout_no_data` | 建立「曾可工作 → 同一 session 無資料」的實際時間鏈，支持運行／每次正常重初始化轉換存在問題的方向；仍不定位 RFDC、CDC、同步或 export，也不能回溯證明 A 的成因 |
| PASS | 只增加一筆成功，兩種歷史解釋仍未區分；停止，不因此要求連跑更多次或宣布修復 |
| session／配置連續性不明 | 不具本項判別力，先記錄缺口；不把它算成同條件對照 |

這是有指定觀察目標的單筆建議，不是新授權或立即重測。本輪不建立 run、claim、launcher 或 live 計畫。

## 證據定位與保存

- A：[REPORT](../HELIX_RX73_PRE_STATUS_READ_ISOLATION_LIVE_001/REPORT.md)／[現場確認](../HELIX_RX73_PRE_STATUS_READ_ISOLATION_LIVE_001/SESSION_AUTHORIZATION.json)；原 run 根目錄：`results/operator_campaigns/HELIX_BATCH_A_RX73_STANDALONE_HOST_BINDING_001/A01_RX73_PRE_STATUS_SKIP_001/`。
- B：[POSTRUN_REPORT](../HELIX_RX73_REBOOT_SINGLE_RECHECK_001/POSTRUN_REPORT.md)／[POSTRUN_REVIEW](../HELIX_RX73_REBOOT_SINGLE_RECHECK_001/postrun/POSTRUN_REVIEW.json)；同結果根下 `A01_RX73_REBOOT_RECHECK_001/`。使用兩筆 `engine/manifest.json`、`engine/budget.jsonl`、config TSV、status receipt、後置 snapshot 與既有 PCAP/decoder 核對結果，未重跑 decoder。
- [受限 readback 的原始結論](../HELIX_SHARED_RX_ROUTE_SM_READBACK_001/REPORT.md)只用於釐清中間狀態變更及排除錯誤歸屬，沒有把它當成第三筆 RX 比較。
- [本次 source/evidence 摘錄](POWERON_UPDATE_SOURCE_EVIDENCE.txt)：兩筆 manifest／receipts／PCAP hashes、共同 provenance、config equality、raw status 差異、candidate source/binary hashes，以及以下封存 source 的 reset nets／RTL lines／ELF disassembly。僅唯讀反組譯，未執行 ELF。
- [既有 route source pins](../HELIX_ZCU208_HARDWARE_CAMPAIGN_ELIGIBILITY_001/receipts/ROUTE_SOURCE_PINS.json)的 BD／recipe／RX firmware/header／application ELF 5 個 hashes 本次相符。BD=`8a5e222b…6018`；application ELF=`75bc63fc…721b`。Host 使用 [封存 candidate identity](../HELIX_RX73_PRE_PRIMING_STATUS_READ_ISOLATION_001/SOURCE_AND_RUNNER_IDENTITY.json)，不是目前 HEAD。
- Source 定位：candidate `a01_runner.cpp:80,154`、`sealed_runner_base.inc:162,252`；被 include 的封存 `experiment_runner_10392.cpp:5524,5599`。封存 generated RTL：`7511/hdl/stream_manager_top.v:108,174,293`、`packet_fragmentation.v:76,171`；`3a0c/hdl/rx_controlled_buffer_v1_0.v:82,128,192`；`9ecb/src/packet_sync.vhd:137,171`。BD 的 `rx_reset`、`rx_blocks/soft_reset`、各 domain reset nets 已存摘要。
- [更新前 REPORT 原文](REPORT_20261014_ORIGINAL.md) SHA=`9e8d03b63016a51f8dd4fcab0e15bce86430532ce7494d86a8813fa3126fd82b`。原始 RUN_RESULT、manifest、ledger、POSTRUN_REPORT、PCAP、raw、decode 與其 checksums 全部保持原樣。

**本輪分析完成並停止。沒有執行任何板端操作或新的實驗。**
