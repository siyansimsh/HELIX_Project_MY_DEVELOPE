# 第二輪 Host 耗時稽核：11/11 conducted 47-chunk MP4

本檔只讀取已完成的 `P3_20261111_2130` conducted R1、R2；沒有重新擷取、解碼、發射或改動收據。每批 47 筆、合計 94 筆均為完整 97,440-byte RX7.2x grid。這些數字是 **Host 執行時間**，不代表 PL、DAC 或 RF airtime，也不代表攝影機到瀏覽器延遲。

## 來源與重算

從專案根目錄直接執行：

```bash
cd /home/lab609/HELIX_Project_My_Develope
python3 -m tools.helix_isac_demo.timing_audit
python3 -m tools.helix_isac_demo.timing_audit --json
python3 -m tools.helix_isac_demo.timing_audit --per-chunk-tsv > /tmp/helix_isac_94_chunks.tsv
```

重算程式為 [`timing_audit.py`](timing_audit.py)，只讀收據，且要求 94 份 `LOW_TIME_OBSERVER` 各自 `status=COMPLETE`、`overflow=0`、CSV 行數等於 metadata `records`、priming/measured 各 12 筆與 97,440 bytes。94/94 符合。若任一檔不符，程式報錯而不降低分母。

收據位置：

- 正式結果：`results/p3_mp4_30s_conducted_20261111_003/report_001/RESULT.md`。
- R1/R2 批次：`results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/P3MOV_bf67d7cb66a0_A10_R{1,2}/BATCH_RESULT.json`，取 `acquisition_wall_seconds`、`decode.host_decode_and_assemble_seconds`，及各 `CHUNK_{i}_RESULT.json` 的 `started_utc`、`ended_utc`、`elapsed_seconds`。
- 每次 acquisition：同一 campaign 下的 `P3MOV_bf67d7cb66a0_A10_R{1,2}_C{i}/LOW_TIME_OBSERVER.csv`，取 `kind`、`destination_port`、`phase`、`prefix_hex`、`enter_mono_ns`、`return_mono_ns`；同目錄 `LOW_TIME_OBSERVER.csv.meta.json` 的 `anchors` 建立 Host MONOTONIC 與 REALTIME 的括號關係。
- RX 完成：`..._C{i}/engine/transport/Packet_0_transport.json` 的 `control_timeline.tx_start_ns`、`receive_start_ns`、`first_datagram_ns`、`receive_complete_ns`；raw 保存上界另用 `..._C{i}/E1_RFDC_FIRST_READ.jsonl` 的首個 `post_receive_pre_disable`／`intent.monotonic_ns`。

程式邊界：[`fast_coordinator.py::attempt`](../../research/HELIX_P3_MP4_OUTPUT_POLL_BUFFER_20261111_001/p3/fast_coordinator.py) 每筆以 `subprocess.run` 等待 `run_chunk.py execute-live`；後者啟動 `live_capture.sh`、PCAP、native `mp4_runner`、PCAP 統計與分類。[`barrier_repro_core.hpp::acquire`](../../research/HELIX_E1_ATTENUATION_ENTRY_20261108_001/acquisition_001/source/barrier_repro_core.hpp) 依序執行 preflight、RX-disabled priming、completion barrier、enable RX、measured TX、接收與 post snapshot。[`sealed_runner_base.inc::receive_and_preserve`](../../research/HELIX_E1_ATTENUATION_ENTRY_20261108_001/acquisition_001/source/sealed_runner_base.inc) 在 `receive_complete_ns` 後才寫 transport report 和完整 raw；[`fast_coordinator.py::aggregate_decode`](../../research/HELIX_P3_MP4_OUTPUT_POLL_BUFFER_20261111_001/p3/fast_coordinator.py) 在 47 次嘗試結束後才一次啟動 MATLAB 批次解碼與 MP4 重組。

## 已量到的時間

每列 min／median／max 都從同一個分母計算；中位數不能逐列相加成總時間。所有時間單位為秒。

| 範圍或區段 | 分母 | min | median | max | 意義 |
|---|---:|---:|---:|---:|---|
| R1 每 chunk `elapsed_seconds` | 47 | 2.862 | 3.127 | 6.605 | coordinator 完整單筆；合計 165.359 s |
| R2 每 chunk `elapsed_seconds` | 47 | 2.972 | 3.289 | 6.850 | coordinator 完整單筆；合計 174.992 s |
| 兩批每 chunk | 94 | 2.862 | 3.217 | 6.850 | 不含批次解碼／重組 |
| 子程序首末 control socket | 94 | 0.868 | 0.913 | 4.653 | `LOW_TIME_OBSERVER` 內可觀察區段 |
| coordinator 單筆扣除上述 socket 區段 | 94 | 1.892 | 2.218 | 2.675 | 含子程序啟動前與結束後的驗證、PCAP、收據等；無逐項計時 |
| 首個 `initPlatform` socket → priming `triggerTX` | 94 | 0.658 | 0.702 | 4.203 | 每筆重做板卡／RFDC／PL 配置、readback、baseline 與檢查 |
| priming → measured `triggerTX` | 94 | 0.0117 | 0.0230 | 0.447 | 包含供料、0→1 fragmentation barrier、P3 output-complete、enable RX；不得任意省略 |
| measured `triggerTX` → 12 筆 datagram 接收完成 | 94 | 0.00120 | 0.00134 | 0.00269 | Host 控制與 UDP 界線，並非 RF 波形時間 |
| `receive()` 呼叫期間 | 94 | 0.000961 | 0.001014 | 0.002335 | blocking Host receive；12 筆共 97,440 bytes |
| 接收完成 → 首個 E1 post `intent` | 94 | 0.000149 | 0.000162 | 0.000378 | transport report、raw 寫入與函式返回的**上界**；無獨立 durable-save 計時 |
| 13 個 E1 post status 讀取收據跨度 | 94 | 0.0747 | 0.0903 | 2.536 | status 調查與持久收據，含排程離群值 |
| 接收完成 → 最後 control socket | 94 | 0.172 | 0.186 | 2.867 | 含 E1、P3 完成輪詢及後續觀測 |

以 `LOW_TIME_OBSERVER.csv.meta.json:anchors` 對應 parent UTC 與子程序 Host monotonic，coordinator 開始到首個 socket 的估計中位為 **1.358 s**，最後 socket 到 coordinator 結束的估計中位為 **0.842 s**。兩段合起來解釋上表約 2.218 s 的每筆外殼時間；其內部分別花在驗證、`tcpdump` 就緒、程序啟動、PCAP 統計或分類多少，現有紀錄**不能單獨分辨**。`LOCAL_PREPARATION_RECEIPT.json` 僅證明 waveform/package 在 RF 前已準備，沒有可歸屬每個 chunk 的 prepare 耗時。

R1 C0 是可直接查對的例子：`CHUNK_0_RESULT.json` 為 **3.001416 s**。以 `LOW_TIME_OBSERVER.csv` 首個 `initPlatform` socket 為 0 ms，priming `triggerTX` 在 **699.774 ms**、measured `triggerTX` 在 **721.625 ms**、`triggerRX` 在 **721.950 ms**；首個 RX datagram 在 **722.886 ms**、12 筆收齊在 **723.145 ms**；首個 E1 post intent 約在 **723.306 ms**、最後控制 socket 在 **908.919 ms**。每筆 P3 full-grid preload 是板上完整收齊並通過 TLAST 才 release 的設計（`research/HELIX_P3_INTEGRATED_BUILD_20261110_001/CONTROL_CONTRACT.md`）；Host `triggerTX` 和 UDP 時戳不能當作 PL 釋放或 DAC 出波時刻。

批次解碼＋整檔重組另計：R1 **28.049 s**、R2 **27.638 s**，各只啟動一個 MATLAB 程序、處理 47 筆。除以 47 的 0.597／0.588 s 是**批次均攤**，不是冷啟動或暖機後的單筆量測。解碼目前與擷取不重疊；完整 raw 保存之後，獨立 Host decoder 可以與後續 acquisition 並行。相反地，priming fragmentation 0→1、P3 output-complete、measured 接收、E1 post status 和下一筆的控制續行各有既定先後關卡，不能靠 Host 併行跳過。

## 唯一優先改善環節

優先改造**每 TB 都重新啟動的 acquisition／PCAP／分類外殼**，建立一個持續運作但逐 grid 保留原有完成關卡與獨立收據的 Host 流程。每筆可觀察的純接收約 1 ms；正常單筆的外殼餘量中位 2.218 s，另有每筆重做配置至 priming 的 0.702 s。這是比改 UDP 資料搬運或 MATLAB 批次運算更大的吞吐候選。不應直接宣稱這 2.920 s 全部可省：新流程須先以 Host-only 模擬與 source/receipt identity 驗證，再按新授權在板上確認配置重用、FIFO 供料與 0→1／P3 完成條件沒有被破壞。這是一個 Host 協調改法的優先順序，不是已驗證的新 RF 性能。

## JPEG 更新率：量測與預估分開

第一輪離線測例的實際 JPEG 分別為 `results/isac_jpeg_offline_20261112_003/inputs/frame_101_synthetic.jpg` **1,798 bytes／1 TB**，及 `.../loss_fixture/frame_100_synthetic.jpg` **8,059 bytes／4 TB**。現有 P0 每 TB 可交付 2,624 bytes；JPEG 內層 header 80 bytes，因此每 TB 最多 2,544 個 JPEG bytes。這些檔案是 **Host 合成測例**，不是攝影機現場壓縮率。

| JPEG | 實際 TB | 以 R1 平均 3.518 s／chunk 估計 | 以 R2 平均 3.723 s／chunk 估計 |
|---|---:|---:|---:|
| 1,798 bytes | 1 | 約 3.52 s／張，0.284 fps | 約 3.72 s／張，0.269 fps |
| 8,059 bytes | 4 | 約 14.07 s／張，0.071 fps | 約 14.89 s／張，0.067 fps |

表中只把實測 conducted acquisition **平均值**乘以 TB 數，假設相同 Host/RF 控制流程與各 TB 成功；未計相機擷取、JPEG 編碼、首次 MATLAB 啟動、網頁更新或缺片。這是下一次板上影像設定的保守規劃量級，**不是實測 RF JPEG fps，更不是 OTA fps**。歷史 OTA 的 `timeout_no_data` 序列不足以推出完整 JPEG 影格率。第一個可驗證設定宜從 **≤2,544-byte 單 TB JPEG、隔約 4 秒一張的排程**開始，現場以新收據量實際節奏及失敗後恢復；再決定解析度與更新率。

現有正式 `run_chunk.py execute-live` 入口封存 47 個 MP4 plan SHA 與總 chunk 數，不能直接換成一張 JPEG bytes 使用。上機前要另建、離線驗證並封存新的 one-chunk plan／runner／授權身分；沿用同一 97,440-byte grid、exact 4.900 GHz、BW_LOW、QPSK 490/1024 可避免先把 BOOT 變更當成前提，但仍須經現行部署與 session 收據確認，不能只由相同來源或檔名推定。

第一輪已留下可作該 one-chunk package **輸入候選**的 `results/isac_jpeg_offline_20261112_003/plan/plan.json`：`scope=OFFLINE_ONLY_NOT_RF_VALIDATED`、`execution_authorized=false`，`application.total_chunks=1`；其 `Chunk_0.tb` SHA-256 是 `2bcfa391537bee1b2f134e82f058b9224ed7e27ce92463dc543f570f9bd2c3a3`，`Waveform_0.bin` 是 97,440 bytes、SHA-256 `1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2`。這些是 Host 合成測例產物，不能直接當作 P3 live 授權或已上板波形身分。

第三輪更新（2026-11-12）：上述 one-chunk package 已封存在 `results/isac_p3_frame101_20261112_008/`，通過 native offline layout、單 child binding 與 inactive authorization 閘；現場 RF 仍未執行。Host 分項時戳由 `p3_capture_timing.py` 加入實際單 child 執行路徑，故本頁的歷史 2.218 s 外殼餘量尚不能細分成已量到的 PCAP／分類時間。現場操作入口見 `ROUND3_SINGLE_JPEG.md`。
