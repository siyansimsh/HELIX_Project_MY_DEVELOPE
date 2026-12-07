# HELIX 12/07 實機審查｜P3PDUA 短收原因、V2.2 長尾與全天展示結果

**V2.2 在 BOOT03 完成 30/30 張 JPEG CRC、30 張原始 Range–Doppler 圖。暖態平均 2.085 s／輪、p95 2.301 s、0.480 fps。** 相較 V2.1 的平均時間縮短 38.6%。17/28 輪超過 2 s，最長 2.783 s。第一次短場的故障仍成立，和後來兩場成功分開計。整天在三次通過 boot_gate 的開機中，共有 2,176 個正式配對的感測窗可重查，兩種極性翻轉均為 0。[機器審查收據](REVIEW.json) · [逐場產品與極性判定](products.json)

## 一、BOOT03 第一次短場為何少兩份 IQ

**FIFO 尾端留下 seq 31、32。最可能少掉 IQ 的是 seq 18、24。** 我以本場 LOW_TIME_OBSERVER 時鐘錨限定封包範圍，再核對唯一的 triggerTX、frame101 上傳 SHA、READY、終態、POP 命令與回字。網路上收到的 168 個 IQ datagram，每 11×8,192 + 7,328 bytes 組成一格，14 格全部和失敗場的 packed raw 逐 byte 相同。此場沒有發布 Grid index 或 RD。[完整封包核對](drain.json) · [每槽 tick、UDP 和相位](fault_slots.tsv) · [原 native 收據][fault]

| Host pcap 或收據的觀測 | 結果 |
|---|---|
| 以 triggerTX 為 0 | +30 µs 送 drain 16，+59 µs 收 READY。沒有逐窗 Host trigger。 |
| 板端資料 | 第一格首包 +0.733 ms，末格尾包 +8.738 ms。兩個首包大間隔為 1.008、0.989 ms。 |
| 終態與 Host | +33.711 ms 收到板端 `0xD4D1000E`，距末包 24.973 ms。板端 sent=14、Host 收到並保存 14 份。Host 等第 15 格的 socket 等候約 200.8 ms，稍後才 POP。 |
| TX 與開窗 | DONE32 0→16，最後 P3_STATUS `0xD3011000`。上次 boot_gate 結束為 seq 16。這一輪開 seq 17–32 共 16 窗，lost=0。Host 自動 POP 17–30，尾端讀 head=1，觸發 `BURST_EXTRA_WINDOW_OR_LOSS` 並關閉 RX。 |
| 事後核對 | 獨立手動 POP 的兩筆與 pcap 命令回字一致，seq 31、32 相距 123,776 ticks。主機全域 RcvbufErrors 前後同為 2082 來自操作者紀錄。磁碟上可查到 retry 前快照 2082。15 次收包記錄的 socket overflow 增量與本場 NIC rx_dropped、rx_missed_errors、rx_errors 增量皆為 0。 |

**如何找出缺的時槽。** 依 16 個實際 RF tick，窮舉從其中略去兩窗的 120 種保序配對，每種只擬合一個共同 RF→UDP 時間偏移，以 14 個首包的 RMS 殘差排序。缺 slot 1、7（slot 從 0 起）的殘差是 **18.78 µs**，次佳 **125.17 µs**。假設缺最後 slot 14、15 則是 **321.30 µs**。同 boot 兩個成功場的 32 個完整 SENSE 用同一演算法，殘差為 18.30–20.46 µs。另取每格 580 個 DMRS，對第一格做相位斜率比對，補償量依 raw 順序為 **0、8、8、8、8、0、8、8、8、8、8、8、8、8** 個 61.44 MHz 樣點。扣除自比，最佳相關係數 0.9981–0.9986。這和保留槽的 0／−32 tick 一致。兩項證據都指向最後兩格 IQ 已送出。首窗到末窗的 RF 歷時為 7.555 ms，第一格已在 triggerTX 後 0.733 ms 上線，末窗開啟時間因此至遲約為 +8.288 ms，早於 +33.711 ms 的終態。IQ 沒有 in-band seq，這個配對保留為離線推定，原 FAULT 與未發布狀態保留。[全部 120 種配對與控制組](drain.json) · [事後兩筆 FIFO](../tdm22_20261207_213053/leftover_ts_fifo_pop.tsv)

![RF 開窗與 UDP 首包](fig3_drain.png)

### 開了窗，為何沒有完整 grid

- **開窗與接納是兩個事件。** SSB 的 `syncOut` 在 RF 域記錄 tick 並遞增 seq。非同步 FIFO 的 lost 只統計 timestamp 寫側滿或忙。OFDM wrapper 的輸入 ready 固定為 1，開窗標記編在 I 資料 bit 0。demod 只在 `IDLE && triggerIn && validIn` 接納新框，在 `PROCESS_SYMBOLS` 靠 valid 推進，最後一個符號的最後一拍才回 IDLE。這條路沒有下一個 trigger 的排隊位置。[SSB wrapper][ssb] · [時間戳與 FIFO][stamp] · [demod 介面][wrap] · [接納狀態機][demod]
- **實際設定可直接算出忙碌時間。** 本場兩次讀回 `0xB0007000 = 0x00392190`，對應 CP1=400、CP2=144、14 symbols。每框樣點為 `14×2048 + 400 + 13×144 = 30,944`，SSR=2，需要 **15,472 個 valid beat**。LOW 正常節奏每 8 RF ticks 一個雙樣點 beat，最早下一個正常接納點在 **123,776 ticks／503.646 µs**。seq 18、24 前的間隔恰是全場唯二的 **123,744**，早了 32 ticks、130.2 ns、4 個 valid beat。另一次 seq 22→23 是 123,808。以首窗 IDLE、正常連續 valid 節奏和原 RTL 的接納規則推算，恰好忽略 18、24，後續恢復。可直接量到的是 tick 和資料包。當拍實際的 processing、valid 仍待探針確認。[暫存器配置來源][cfg] · [UART 第 96 行][uartcfg] · [模型與實際 readback](drain.json)
- **drain 等的是 fragmenter 完成。** 韌體設長度 12,180 個 64-bit words，保持既有 TX 位，先寫 bit31=0，等 1 µs 再置 1，等 bit1 清零後才等 bit1 置 1。RX fragmenter 在 WAIT_TRIGGER 收上升緣後清 done，最後一個 word 完成 AXIS 握手才置 done。FW 此時才加 sent，若還需要 IQ 再發一次脈衝。每筆自該次置位後共用 25 ms deadline。第 14 份完成後確有再嘗試觸發第 15 份，記錄到 DRARM 的第 14 個樣本。無第 15 次完成。終態格式無法區分最後卡在「未見 bit1 清零」或「清零後未再置一」。RX 致動影響 RF→UDP 排空，沒有把 SSB stamp 綁成 IQ 交付承諾。[drain.c 第 16–82 行][fw] · [CSR 映射][csr] · [RX fragmenter][frag] · [stream manager][sm] · [實際 Host 尾端檢查][pair]
- **0x174 只出現於第一次重觸發。** UART 為 `hz=99999001 n=14`。372 ticks 是 **3.720 µs**。其餘 13 筆為 0xED–0xEF，最後一筆是 0xEE。相較 0xEF 的 2.390 µs 多 1.330 µs。同 boot 全部 541 筆重觸發，只有這一筆為 0x174，其餘 540 筆為 0xEC–0xF1。DRARM n 計的是重觸發取樣數，開窗分母要從 RF stamp 取得。量測從 A53 **讀見** 前次 bit1=1 後取時，到下一次 bit31 高寫入返回後取時，含 1 µs 低脈衝。兩端沒有量 PL 何時真正改位，亦沒有量輪詢讀見之前、寫後清零或 RF 窗的時刻。第一個缺口附近有此離群值，第二個缺口沒有對應離群。現有資料無法把 1.330 µs 歸因於 IRQ 或把它當成 demod 的負餘裕。[UART 第 144 行][uart] · [韌體取時位置][fw]

| 案例 | 開窗／送出 | 能比較到的機制 |
|---|---:|---|
| 12/07 BOOT03，P3PDUA | 16／14 | 兩個縮短 32 ticks 的窗均符合「到達時 demod 尚忙」。UDP 殘差、DMRS 與 RTL 節奏三者一致。 |
| BOOT07，P3PDU | 16／15 | 由原 LOW_TIME_OBSERVER 命令與對應回字重建 seq 1–15，加尾筆 16。唯一短間隔進入 **seq 6**。其餘格 DMRS 相對首格補償量全為 −8，符合略去 seq 6 後的相位排列。DRARM 全為 0xEE–0xF0。此目錄沒有線上 pcap，應用層取包時間受緩衝影響，不能同精度定位。 |
| BOOT01，P3PD LIVE_RD 第三輪 | 8／7，TX 16 | 8 筆 stamp 中最可能缺 **seq 50** 的 IQ，首包擬合 RMS 2.12 µs。該窗同樣早 32 ticks。餘在 FIFO 的是 seq 56。另有 8 個 TX 槽連 stamp 都沒有，屬於更早的開窗缺失。DRARM 7 筆皆約 2.4 µs。 |

三案都是「記錄的開窗多於完成的 IQ」。相同 demod 接納條件能解釋三案。BOOT03 有最完整的交叉證據。**Host 接收溢位無法解釋這次板端只送 14。** 當時 Host 已交付正確 TX grid、收到 READY，後續沒有每框 Host 往返。Host 的落盤與逾時處理可以延後 POP、發布或收尾，沒有觀察到它造成兩個提早的 RF 窗。硬體 FIFO／下游回壓或一筆 ARM 觸發未被接受，現有片上訊號仍不足以完全排除。三種映像的既有 manifest 均記載相同的 app 分區 SHA `2dfb3d34…`。P3PD 建置時釘選的 drain.c 和目前檔案均為 `594f0ada…`。[BOOT07 收據][b7] · [LIVE_RD 第三輪的獨立分析][live3] · [三案原始計數](drain.json)

### 不改 PL 的診斷順序

1. 下次若在已授權的 N=16 再遇到此錯誤，保留 FAULT 和現有停止行為。先保存 UART、完整 pcap、LOW_TIME_OBSERVER、packed raw、每份 transport、原生 receipt、SNMP 前後快照。記錄 DONE32、P3_STATUS、FIFO head/seq/tick/lost、stream_manager 狀態。先記錄 FIFO 頭，POP 會消耗證據，依原手冊另行授權逐筆記下再 POP。勿把尾筆直接補配到缺 raw 的位置。用本報告的 120 組檢驗比對是否重現「前一窗已接納、下一窗早 32 ticks」。
2. 若要直接區分 demod 與排空，使用**這版 bitstream 已有的兩顆 ILA**，以對應的 `p3pdua.ltx` 為準，另行授權才連線。第一顆的 probe0 I[0] 是嵌入式 trigger，probe2 為 valid，probe6 為 processing，probe7/8 為計數，probe9 為 FIFO error，probe13–15 為 grid marker／valid／last。用「valid 且 I[0]=1 且 processing=1」觸發，保留前後計數，與正常 slot 在 IDLE 的接納比較。若失敗邊緣仍在末符號且沒起新框，支持 busy 假設。若已回 IDLE、見到新 grid，轉查第二顆 `u_ila_rx72_s02s03` 的 valid/ready/TLAST 和封包。單次硬體 trace 深度有限，先鎖定邊界。既有 port 不直接顯示 A53 兩個 wait 的結果。[探針索引][probes] · [P3PDUA 對應 LTX][ltx]
3. 只有在上述讀值仍不足時才考慮改動。**韌體候選**為每份在記憶體記 bit31 高寫入、首次 bit1=0、首次 bit1=1、最後狀態與逾時分支，終態後一次輸出。**PL 候選**須先區分原因。若證實 valid/trigger 早到，評估用有界輸入緩衝連同起點、樣點及身分一起交接，或調整 LOW 串流的框邊界接納。單獨記住一個 trigger、稍後才開始收樣會有 CP 錯位風險。任何實作均另待核准。

## 二、V2.2 哪些輪次超過 2 秒

從第二張已發布 JPEG 到第 30 張，使用同一 Host 單調時鐘相鄰相減。每一間隔正好含一個 SENSE N=16 和一個 COMM N=2。下表前七列互斥，合計等於整輪。另以 HOST_TIMES 拆 native、以 IPC_WAITS／MATLAB_WAITS 拆 worker、以 native_sync 及 SYSTEM 對照 I/O。跨程序只用各自量得的歷時。CPU 與磁碟計數每秒一筆，按與各輪相交時間線性分攤。[28 輪完整明細](cycles.tsv) · [原時鐘與數值](timing.json)

| 互斥階段（ms／輪） | ≤2 s，11 輪 | >2 s，17 輪 | 慢輪多出 |
|---|---:|---:|---:|
| 上張 JPEG 發布至 SENSE 產品開始 | 831.7 | 922.9 | 91.2 |
| RD 驗證、計算及儲存 | 108.6 | 124.1 | 15.4 |
| SENSE 事件發布 | 82.4 | 98.2 | 15.8 |
| SENSE 發布後仍外露的 encoder 時間 | 0.0 | 0.0 | 0.0 |
| COMM 交接至產品開始 | 410.4 | 468.6 | 58.2 |
| COMM 解碼、驗證、影像與封存 | 416.5 | 483.2 | 66.7 |
| COMM 事件發布 | 76.8 | 91.1 | 14.3 |
| **整輪** | **1,926.4** | **2,188.1** | **261.7** |

若以「相對 11 個快輪均值，多出最多時間的階段」分類，**SENSE 交接**主導第 4、5、9、16、18、21 輪。**COMM 產品**主導第 3、6、7、11、13、26、30 輪。**COMM 交接**主導第 12、14、29 輪。**RD 產品**主導第 28 輪。一輪可以同時有數段變慢。最慢第 12 輪為 **2.783 s**，SENSE.native_handoff 1.126 s、COMM.native_handoff 0.805 s、COMM 產品 0.512 s，另有 RD 與發布。SENSE 的 native 目錄同步合計 535 ms，COMM 的 raw 同步 220 ms、Grid index 檔同步 133 ms。該輪 MATLAB 解碼工作 131 ms。[逐輪分類與同步細目](cycles.tsv)

![逐輪堆疊與慢輪增量](fig2_tail.png)

**SENSE 的時間花在上傳前後的檔案交接。** 暖態 SENSE.native_handoff 平均 **887 ms**。native fsync 時間聯集 623 ms，Python 發 JOB 的同步聯集 431 ms，兩者有重疊，合併後覆蓋 839 ms。快／慢兩組的 SENSE native 目錄同步為 **278／352 ms**，增量 75 ms。傳輸方面，SENSE 上傳平均 0.09 ms、收 16 格並等終態 8.67 ms、時戳與 raw 驗證 27.82 ms，在快慢組幾乎相同。程式於發射前先驗 JOB、持久化 USAGE 預留，再建 burst 目錄，接收後同步 IQ、Grid index 與完成收據。[native 預留與目錄建立][usage] · [原始 fsync 時間線][sync]

**同盤競爭有直接的時間重疊，但無單變量對照。** 28 輪 encoder 批次同步均落在 SENSE 交接內，平均 518 ms。encoder 真正進行 fsync 的時間與 native fsync 相交平均 **336 ms**，與 Python 發布 SENSE JOB 的 fsync 相交平均 391 ms，這兩個數不能相加。encoder join 平均僅 0.0065 ms。慢／快組 encoder 批次同步是 **514／523 ms**，因此慢輪不能全歸因於 encoder。相機 ingress 同步與 SENSE 相交達 **570／531 ms**。這些時間量到共同佔用與等待，無法單憑相關性算出移走某一來源能省多少。V2.1→V2.2 隱藏了外露的 807 ms encoder，但相同發布邊界中的 SENSE 交接也從 462 增至 887 ms。不同開機及時段仍是混因。[逐輪相交區間與統計](timing.json)

**worker 與主機狀態。** 在 28 輪內，Python 以 inotify 等 encoder／decoder DONE 平均 28／168 ms，MATLAB 編／解碼實際工作約 18／137 ms。MATLAB 等本筆 JOB、encoder ACK、decoder ACK 分別約 0.14、10.96、30.37 ms。等下一份 ADMIT／REQUEST 約 2.04／1.88 s，包含 worker 等其他階段完成的閒置，不另加進關鍵路徑。慢輪解碼比快輪多 9 ms。COMM 的 JPEG 落盤、等待驗證 ACK、封存分別多 19、17、15 ms。全機暖態 CPU busy 約 17.7%、iowait 3.66%、load1 4.75、NVMe 平均寫等待 11.4 ms、寫入 4.43 MB/s。開場與收尾 swap 使用約 2,041 MiB，pswpin、pswpout、pgmajfault 增量均 0，CPU 親和性 0–19、OPENBLAS=1。兩張 top 快照在場次前、後，load1 分別為 2.56、2.76。上表採場內 SYSTEM。全機數據不能把 I/O 命中歸給特定 GUI、tcpdump 或 worker。[IPC 等待][ipc] · [系統時間線][sys] · [開場及收尾快照](timing.json)

### Host 改善方案，尚未實作

1. **優先縮短 native 預留與目錄同步。** 將每次新建 burst、raw、transport 等目錄所需的父目錄同步移到批次準備階段。維持目錄新鮮性，預建目錄不代表使用授權。評估用預建的單一預留紀錄檔，每 burst 寫入有 job 身分與次序的記帳資料並同步，然後才可 triggerTX。比較目前每次 USAGE.tmp 的檔案同步及 rename 前後的目錄同步。任何部分故障時維持已消費額度、STOP、deadline 及不得重送的行為。IQ／index／DONE 數與 CRC 驗證完成並持久化後才可發布。
2. **拆開能重疊的計算及會搶同一顆盤的寫入。** 先以相同 30 張資料比較現狀與「SENSE 準備 JOB／USAGE 時給 native 優先，encoder 只計算，錯開 encoder 與相機 ingress 的大批同步」。也可將可重建的 MATLAB 暫存放在 RAM，或在有兩顆實體儲存裝置時分盤。正式來源、JPEG／RD、proof 與授權記帳仍要有持久化邊界。量 encoder.join 是否重新外露，使用相同完整 pcap、自然 affinity 和 producer，交錯 A/B，才能把競爭成本量出來。
3. **另處理 COMM 的 storage 長尾。** 每格收據仍保留 raw 長度、SHA、時戳和 TB／JPEG CRC。評估同一個 COMM generation 先寫完 immutable raw/index/proof，再於發布點合併重複的目錄同步。單純延後所有 fsync 到場末會改變證據耐久性。先以儲存重播測第 12 輪的 raw／index／目錄尖峰。分別計算單項收益，維持損壞輸入、PARTIAL 和額外 stamp 的原終態。
4. **驗收要同時看最慢輪。** 平均只差 85 ms，p95 還差 301 ms，第 12 輪則要省 **783 ms**。以這 28 輪做敏感度估算，若每輪兩個角色的 USAGE 檔與 native 目錄耗時均減 40%，且全額反映在關鍵路徑，平均／p95／最大為 **1.755／1.951／2.339 s**，仍有一輪超標。只折抵未與前端 JOB 同步重疊的部分，同一假設變為 **1.890／2.082／2.473 s**，有五輪超標。這是按現有時間線重算的情境，尚無實作量測。後續先做同條件離線 A/B，再經授權做同 boot 成對完整場。報告 28 個暖態間隔的 mean／p95／max 和超標數，以多場 0 輪 ≥2 s 驗收。p95 單項通過仍可能漏掉第 12 輪這類尖峰。[逐輪估算與重疊規則](timing.json)

## 三、可用於論文和簡報的實機摘要

**可引用的結果。** 在 4.900 GHz、30 kHz SCS、1740 子載波、QPSK、LDPC 490/1024、SISO TX/RX 7.2x 的靜態 conducted 迴路（DAC → 10 dB → ADC），系統以 TDM 輪替 HTTP 測試 JPEG 與已知 frame101 的感測 burst。12/07 共發布 **96 張 CRC 通過、與輸入逐 byte 相同的 JPEG，以及 120 張未校正的 RD，原始峰值全在 0 Hz**。V2.2 的 30 張場完整發布 30 對產品、零 PARTIAL、零輸入丟棄。測試證明的是靜態通道下的發布吞吐與相干性，動態目標及 OTA 尚需各自的實驗。[逐場產品收據](products.json)

| 同日實機 Host 長場 | 發布 JPEG／RD | 暖態 n | 平均／p95（秒） | 暖態 JPEG fps | 暖態 RD Hz¹ | 整場 JPEG fps² |
|---|---:|---:|---:|---:|---:|---:|
| V2，BOOT01 | 24／24 | 22 | 4.717／5.175 | 0.212 | 0.211 | 0.160 |
| V2.1，BOOT02 | 30／30 | 28 | 3.397／3.709 | 0.294 | 0.296 | 0.219 |
| V2.2，BOOT03 | 30／30 | 28 | 2.085／2.301 | **0.480** | **0.482** | **0.314** |

¹ 取各角色自身第 2 次發布到最後一次發布的間隔，p95 用線性插值。² 分母為完整 TDM wall，包含暖機、操作者授權及收尾。V2.2 wall 95.414 s、原生 session 68.313 s。相對 V2，V2.2 每輪平均縮短 55.8%，相同邊界的 JPEG 速率提高 2.26 倍。V2 採持續送圖，V2.1／V2.2 使用同一順序的 30 張圖及 wait-taken。三場各自冷開機，跨版差值是整體實測。兩個晚間版本使用同一顆 native binary `550d2de7…`，V2 使用 `c2ed4d66…`，三個 BOOT 均為 `af817d3b…`。[各版原始發布與計時](timing.json)

![各版本互斥時間與 p95](fig1_versions.png)

**極性修正。** P3PDUA 將完整的 unsigned Q8 商先截頂至 `0x7ff`（+7.996），再寫入 signed 12-bit gain。12/03 修正前 P3PD BOOT02 的 A1 場，6/16 窗相對 w1 的靜態 tap 反相、6/16 有窗內符號反相。當晚 RDGUI 三個 burst 合計 **6/48** 窗相對 w1 反相、**7/48** 有窗內反相，兩類可重疊，第三張原始 RD 峰值 +248.19 Hz。12/07 三個 P3PDUA boot_gate 皆 PASS，w1–15 pilot SNR 中位數依序為 **28.35、28.70、27.13 dB**。使用相同程式重算當日 **133 段、2,176 個不同 raw SHA** 的正式感測窗，全窗／窗內兩項各 0。BOOT01／02／03 分別為 1,120／528／528 窗。靜態 tap 的反相判準是相對 w1 相差超過 160°、相對振幅 0.5–2。逐符號判準是已知 grid 等化後相差超過 160° 且 coherence >0.95。全段共同的固定相位符號不在這個判準內。修正前樣本為有記錄的對照案例，不能將比例外推成開機失效率。[AGC 修改][agc] · [判讀演算法][checker] · [各段與各窗 SHA](products.json)

分母包括 120 個已發布的 demo 感測 burst（1,920 窗），以及三次 gate S4、BOOT01 的 S5 64/64、三次 RDGUI 共九個 16/16（合計 256 窗）。九張 RDGUI 原始峰值也全在 0 Hz。下午 V2 到達秒數上限時另有 16 份 raw 未 POP 配對。晚間 V2.2 故障短場另有 14 份無正式配對 raw。兩者都未計入 2,176 或已發布 RD 數。[下午末筆核對][afternoon] · [本次故障收據][fault]

| 開機與 TDM 場次 | JPEG CRC／RD | 終止或保留事項 |
|---|---:|---|
| BOOT01 V2，17:56／18:03／18:08 | 2／2、6／30、24／24 | GRID_LIMIT、INPUT_END、SECONDS_LIMIT |
| BOOT02 V2.1，20:11／20:16／20:25 | 0／0、2／2、30／30 | 第一場授權前預覽逾時，其餘 GRID_LIMIT |
| BOOT03 V2.2，21:30／21:36／21:40 | 0／0、2／2、30／30 | 第一次 FAULT。其餘 GRID_LIMIT，短場 proof 0000.zip 已核對 COMMIT、ACK、CRC 與 JPEG SHA。 |

![極性對照與各版發布數](fig4_evidence.png)

**簡報圖檔。** [各版瓶頸與速度 PDF](fig1_versions.pdf) · [V2.2 每輪成本 PDF](fig2_tail.pdf) · [開窗與 IQ 缺口 PDF](fig3_drain.pdf) · [極性與展示產品 PDF](fig4_evidence.pdf)。既有的[正式 dashboard 截圖](../demo_onboard_20261207/dashboard_c.png)取自 BOOT01 的實機產品離線顯示。以上僅在新結果目錄分析既有資料，未啟動實驗、修改執行程式、韌體、PL 或寫卡。重算入口為 [drain_analysis.py](drain_analysis.py)、[timing.py](timing.py)、[products.py](products.py) 與 [figures.py](figures.py)。

[fault]: ../tdm22_20261207_213053/p3_run/P3_SESSION_RECEIPT.json
[ssb]: ../../src/rtl/p3plus/SSB_TOP_v2_wrp.vhd#L443
[stamp]: ../../src/rtl/p3plus/telemetry.sv#L18
[fw]: ../../firmware/p3pd/drain.c#L61
[pair]: ../demo_prep_002b/native/burst.hpp#L112
[usage]: ../demo_prep_002b/native/tdm_session.hpp#L67
[cfg]: ../../../lib/radio_control.cpp#L171
[uartcfg]: ../p3_lab_20261207_P3PDUA_boot3/uart.tsv#L96
[uart]: ../p3_lab_20261207_P3PDUA_boot3/uart.tsv#L144
[probes]: ../p3pduA_agc_fix_001/INPUT_PROBES.tsv
[ltx]: ../p3pduA_agc_fix_001/p3pdua.ltx
[b7]: ../p3_lab_20261203_P3PDU_boot7/S4/p3_run/P3_SESSION_RECEIPT.json
[live3]: ../p3pdu_onboard_fail_analysis_001/REPORT.md
[sync]: ../tdm22_20261207_214051/native_sync.tsv
[ipc]: ../tdm22_20261207_214051/IPC_WAITS.json
[sys]: ../tdm22_20261207_214051/SYSTEM.jsonl
[agc]: ../p3pduA_agc_fix_001/AGC.diff
[checker]: ../../runbooks/p3_p0/check_agc_polarity.py#L25
[afternoon]: ../demo_onboard_20261207/REPORT.md
[demod]: ../../../research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/ooc_functional_repair_001/candidate/project/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/981b/src/OFDM_demod_TOP_v3.vhd#L197
[wrap]: ../../../research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/ooc_functional_repair_001/candidate/project/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/981b/src/OFDM_demod_TOP_v3_wrp.vhd#L284
[csr]: ../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/7511/hdl/stream_manager_v1_0_S00_AXI.v#L410
[frag]: ../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/7511/hdl/packet_fragmentation.v#L92
[sm]: ../p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/7511/hdl/stream_manager_top.v#L174
