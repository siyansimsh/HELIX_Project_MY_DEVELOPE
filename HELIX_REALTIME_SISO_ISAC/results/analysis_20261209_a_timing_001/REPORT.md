# 12/09 A 場手機 JPEG 與 SENSE 時序

A 場為 PHYSICAL_CONDUCTED，1 TB/JPEG、手機週期 1.0 s、sense-every 2、授權 300 s。完成 108 JPEG、145 RD、0 degraded，終態 SECONDS_LIMIT。203 張 ingress 中，93 張在取件前被取代，109 張已取件，其中 108 張已發布，結束時另有 1 張 pending。逐筆計算涵蓋全部已發布 JPEG 與全部 SENSE。[場次收據](../tdm3_phone_day_p3_lab_20261209_P3PDUA_boot1_1796814906699787335/TDM_RECEIPT.json) · [逐張 JPEG](COMM.tsv) · [逐次 SENSE](SENSE.tsv) · [逐發布間隔](publication_intervals.tsv) · [統計與來源 SHA](statistics.json)

108 張 JPEG 有 107 個相鄰發布間隔，平均 **1.972 s**，p95 **3.086 s**，最大 **16.982 s**。Host ingress → Host 發布平均 **3.461 s**，p95 **4.724 s**。全數含第一張；場內 TIMING 的 warm 定義再略過第一個間隔，106 個間隔平均 1.979 s、p95 3.087 s。發布終點為 PUBLICATIONS 的 published_ns，手機至 Host 的網路傳輸與瀏覽器 onload 都在量測區間之外。

## 發布間隔的時間去了哪裡

以最早至最末 JPEG 的 211.048405 s 為分母，逐一切開 107 個間隔，再按牆鐘時間歸類。區段百分比加總為 100%（顯示值經四捨五入）。先分配 native、產品處理及發布；encoder 與這些工作並行的部分由當時前景工作取得，剩下的 encoder 執行時間才列為單獨占用。最大的兩段是 **COMM 產品處理 31.81%** 和 **COMM native 交接 21.76%**。

| 互斥階段 | 平均 ms | p95 ms | 間隔占比 |
|---|---:|---:|---:|
| COMM 解碼至產品就緒 | 627.347 | 743.086 | 31.81% |
| COMM native 交接 | 429.139 | 571.923 | 21.76% |
| SENSE RD 產品 | 361.511 | 1140.229 | 18.33% |
| SENSE native 交接 | 298.289 | 665.519 | 15.12% |
| JPEG 發布 | 106.644 | 224.540 | 5.41% |
| RD 發布 | 78.694 | 266.890 | 3.99% |
| COMM 交接後至產品開始 | 0.586 | 1.010 | 0.03% |
| SENSE 交接後至產品開始 | 0.332 | 0.429 | 0.02% |
| 單獨占用的 encoder 時段 | 5.447 | 0.000 | 0.28% |
| 其餘排程、等待、相機事件等 | 64.427 | 96.145 | 3.27% |

54 個間隔沒有插入 SENSE，平均 1.216 s、p95 1.542 s；52 個插入 1 次，平均 2.469 s、p95 3.161 s；frame 140 → 141 有 15 次，間隔 16.982 s，兩張相鄰 ingress 事件相距 17.969 s。僅靠收據無法判定手機端為何中斷上傳。首張發布前已有 77 次 SENSE，末張發布後還有 1 次，因此只有 67 次 SENSE 落在這 107 個間隔內。

## 每張 JPEG 與每次 SENSE 的分段

各列以單次 COMM 的 108 個樣本或單次 SENSE 的 145 個樣本求平均與線性內插 p95；最後一數是該列平均耗時 ÷ 1,972.415 ms。這是單件延遲對發布間隔的比值。不同 JPEG 會重疊，SENSE 也非逐張執行，這張表的跨角色百分比不能相加。SENSE 重用固定 frame101 波形。

| 階段 | COMM 平均 ms / p95 ms / 比例 | SENSE 平均 ms / p95 ms / 比例 |
|---|---:|---:|
| Host ingress → 手機 taken 收據 | 1,094.929 / 1,596.756 / 55.512% | — |
| taken → Host 驗畢 encoder 產物 | 273.060 / 273.429 / 13.844% | — |
| encoder 驗畢 → COMM 送件開始 | 920.185 / 2,092.004 / 46.653% | — |
| Host native 交接開始 → native 開始驗 JOB | 116.477 / 148.603 / 5.905% | 72.860 / 144.853 / 3.694% |
| native 開始驗 JOB → 預留、波形核驗完成 | 161.247 / 247.596 / 8.175% | 120.772 / 208.142 / 6.123% |
| 波形核驗完成 → 開始 arm | 1.358 / 3.591 / 0.069% | 1.188 / 2.792 / 0.060% |
| arm → READY | 0.412 / 1.064 / 0.021% | 0.342 / 0.569 / 0.017% |
| Host 送出波形 | 0.096 / 0.138 / 0.005% | 0.122 / 0.446 / 0.006% |
| Host RX drain，含等 RX、收存與終態 | 1.840 / 3.103 / 0.093% | 8.829 / 9.828 / 0.448% |
| drain 終態 → capture_end，含後處理 | 142.854 / 221.122 / 7.243% | 166.429 / 286.329 / 8.438% |
| capture_end → Host 交接返回 | 5.859 / 10.864 / 0.297% | 44.029 / 85.131 / 2.232% |
| 交接返回 → 產品處理開始 | 0.582 / 0.993 / 0.030% | 0.395 / 0.547 / 0.020% |
| COMM 解碼、驗證與落盤／SENSE RD 驗證、計算與落盤 | 635.453 / 747.597 / 32.217% | 492.838 / 910.696 / 24.987% |
| 產品完成 → Host 發布 | 106.326 / 223.994 / 5.391% | 103.316 / 238.988 / 5.238% |
| 小計，Host 送件開始 → 發布 | 1,172.504 / 1,400.745 / 59.445% | 1,011.120 / 1,752.855 / 51.263% |
| 總計，Host ingress → JPEG 發布 | 3,460.679 / 4,724.077 / 175.454% | — |

## 子階段、兩端時鐘與 RF

| 階段 | COMM 平均 ms / p95 ms / 比例 | SENSE 平均 ms / p95 ms / 比例 |
|---|---:|---:|
| ingress → encoder 執行緒進入取件函式 | 676.470 / 1,152.126 / 34.297% | — |
| 函式進入 → taken 收據 | 418.459 / 666.981 / 21.216% | — |
| MATLAB canonical waveform 生成 | 64.958 / 27.942 / 3.293% | — |
| encoder 驗畢 → encoder 批次同步、交接完成 | 149.203 / 231.484 / 7.564% | — |
| encoder 批次交接完成 → COMM 送件 | 770.983 / 1,966.522 / 39.088% | — |
| pcap triggerTX 指令 → 第一個 TX 資料包 | 0.451 / 1.113 / 0.023% | 0.387 / 0.629 / 0.020% |
| pcap 第一至最後一個 TX 資料包 | 0.096 / 0.245 / 0.005% | 0.102 / 0.319 / 0.005% |
| pcap 最後 TX 資料包 → 第一個 RX 資料包 | 0.598 / 0.729 / 0.030% | 0.600 / 0.738 / 0.030% |
| pcap 第一至最後一個 RX 資料包 | 0.891 / 0.968 / 0.045% | 7.942 / 8.034 / 0.403% |
| 依實機 copies 換算之 RF 播放時間 | 1.007 / 1.007 / 0.051% | 8.058 / 8.058 / 0.409% |
| native raw group sync | 0.002 / 0.004 / 0.000% | 39.632 / 138.837 / 2.009% |
| native stamp 與 raw 核對 | 0.800 / 1.915 / 0.041% | 28.338 / 30.995 / 1.437% |
| native index 寫入 | 0.635 / 1.307 / 0.032% | 42.119 / 142.784 / 2.135% |
| decoder slot 準備與送件 | 100.588 / 254.988 / 5.100% | — |
| decoder 等待、驗結果與 ACK | 223.451 / 274.825 / 11.329% | — |
| MATLAB DMRS begin → end | 10.825 / 21.714 / 0.549% | — |
| MATLAB job.begin → job.end，含 unpack 至輸出 | 149.279 / 193.665 / 7.568% | — |
| decoder 世代封存 | 11.278 / 34.259 / 0.572% | — |
| COMM 證據群組核對與持久化 | 215.073 / 297.873 / 10.904% | — |
| JPEG 寫入、驗證 | 0.304 / 0.915 / 0.015% | — |

taken 是 Host 記下手機取件回條的時間。原始 popleft 沒有獨立戳記，COMM.tsv 的 claim_earliest_ns 至 claim_latest_ns 對應取件函式進入至持久化後開始 encoder admission；taken 還包含 admission。第一張 canonical_encode 花 5,222.790 ms，其餘 107 張平均 16.754 ms，p95 23.087 ms，因此全樣本平均會高於 p95。COMM 產品處理包含準備、MATLAB 解碼、TB/JPEG 驗證、封存及同步，worker 內部另以其自身時鐘計算。SENSE 的 RD 產品欄包含驗證、計算、存圖，收據無獨立 FFT 起迄。

triggerTX 出現在 12 個 TX UDP 資料包之前。它是協定交握，無法充當發射類比訊號起點。native 的 arm、upload、drain 用 Host monotonic；pcap 四個階段只在 pcap 時鐘內相減，網卡封包擷取時間精度 1 µs。接收、傳回 IQ、後續副本播放可以重疊；RF nominal、pcap、native 的子段都不能重複加到牆鐘。原始控制流程見 [drain.hpp](../../src/helix_isac/capture/p3/drain.hpp)。

全場 253 個 trigger、無 priming；DONE32 每 burst 增量、2536 筆 IQ、計數與預留相符。burst 內 2283 個相鄰 stamp 的差值全為 123776 ticks。以 245.76 MHz 換算每個 grid 0.503646 ms，COMM 的 216 個 grid 共 0.108788 s，SENSE 的 2320 個共 1.168458 s。全場 replay 等效時間為 **1.277246 s / 300 s = 0.42575%**，用 native session_seconds 300.301779 s 則為 0.42532%。只看首末 JPEG 發布間的 107 COMM 與 67 SENSE，則是 **0.647689 s / 211.048405 s = 0.30689%**。這些是以完成播放記數和數位節拍算出的 airtime。沒有 RF 功率包絡或逐 burst DAC gate 的實測起迄，無法由 pcap 單獨給出類比發射占空比。[native 使用的 airtime 常數](../../src/helix_isac/capture/p3/p3_session_main.cpp)

## 串行、已重疊與可改的等待

同一張必須等 encoder 身分及持久化完成才可送 JOB，native 必須預留後才能 arm/upload，RX IQ 完整後才能憑該筆 IQ 解碼，CRC、JPEG SHA 與證據持久化完成後才發布。相鄰 burst 共用控制及 drain socket。現行前景等前一產品發布再交下一個 native JOB，前一張的 decode/RD 計算與下一個 burst 可以在獨立資源上重疊，但必須保留 slot 所有權、證據與發布順序。107 對相鄰 JPEG 中，106 對已觀察到下一張 encoder 和當張 COMM 產品處理重疊。[Host 排程](../demo_prep_003/demo.py) · [COMM 證據同步](../demo_prep_002d/comm_group.py)

## 三種改法的估算

下表逐項單獨估算。a、b 的 p95 使用各觀測間隔套用假設後再取分位數。使用觀測到的影像供應、角色順序與 encoder 可用時間，未模擬改排程後的磁碟競爭、相位漂移或手機送件改變。

| 假設 | 平均發布間隔 | p95 | 模型 |
|---|---:|---:|---|
| A 場原況 | 1.972 s | 3.086 s | 107 個實測間隔 |
| a．嚴格限定下一張 COMM 與當張 decoder 等待／驗證／ACK 重疊 | 1.968 s | 3.086 s | 54 個直接 COMM→COMM 中，僅 2 個下一張批次持久化在當張 decoder wait 結束前完成。每次省下的時間以可用重疊窗口與下一個 native 交接長度的較小值為限 |
| a．也允許固定波形的下一個 SENSE 與當張 decoder 重疊 | 1.864 s | 2.894 s | 保持原角色順序，SENSE 不等相機波形；保留 16.982 s 長間隔。若只把 1.007 ms RF 播放本身重疊，每張至多省約 1 ms |
| b．每個 burst 的兩段固定開銷縮短 25% | 1.857 s | 2.938 s | 只縮短「native 開始驗 JOB → 波形核驗完成」及「drain 終態 → capture_end」；維持 16.982 s 輸入長間隔 |
| b．同兩段縮短 50% | 1.742 s | 2.789 s | 全場每次 COMM 的兩段平均合計 304.100 ms，SENSE 為 287.201 ms；證據與安全檢查照常完成。百分比是敏感度假設，資料無法證明可達到對應的加速 |
| c．手機改每 0.5 s 上傳 | 約 1.97 s | 固定 Host 服務時間時約 3.09 s | 現場僅有 1.0 s 一組。假設盤、CPU 與長輸入中斷不變，既有大量取代，Host 節奏大致維持。若只將另一組 N=1 零 RF 對照的平均間隔倍率 2.005/1.955 套入，約 2.02 s；此數只作敏感度參照 |

c 主要改變取件時影像的新鮮度。理想等相位抽樣時，待件平均年齡可少約 (1.0−0.5)/2 = 0.25 s；實測對照只少 0.080 s 的 ingress → 發布平均年齡，且平均間隔增加 0.050 s。A 場無 0.5 s 的同條件實機對照，亦無法推定 17.969 s 上傳中斷會消失。[既有 OFFLINE_SHIM N=1、每組 30 張對照](../demo_day_freshness_001/REPORT.md)

## 證據與欄位

場次 tdm3_phone_day_p3_lab_20261209_P3PDUA_boot1_1796814906699787335。以 JOB、encoded、FRAME、taken、CRC/TB SHA、發布事件 JPEG SHA 勾稽。每個 burst 以整組有序 RX grid SHA 查找 pcap，並核對上行 97,440 bytes 波形 SHA、預留列的 JOB 與波形 SHA。全部 253 個 burst 唯一命中；原始配對條件仍是 ordered candidate，IQ UDP 本身沒有嵌入 stamp 序號。pcap 的 SHA-256 為 `1171938311741e7182cf85b848410c1ebf618c1db7aad839861b25873888d713`。[原始 pcap](../p3_lab_20261209_P3PDUA_boot1/control.pcap)

兩個角色的 TSV 保留事件編號、burst、copies、TX SHA、兩方向 pcap 包號與 Host 時間；COMM 另含 frame ID、JPEG SHA、taken、encoder 時間。欄位 _ns 是 Host monotonic 端點，_ms 是耗時；matlab_* 與 pcap_* 均只取同一時鐘內的差。statistics.json 的耗時陣列依序是平均、p95；estimates_ms.a_direct/a_any 對應 a 的兩個情境，b_25/b_50 固定長間隔；b_50_all 是連長間隔內的處理也加速的樂觀敏感度。publication_intervals.tsv 的 encoder_only 與 other 也以 ms 記錄。
