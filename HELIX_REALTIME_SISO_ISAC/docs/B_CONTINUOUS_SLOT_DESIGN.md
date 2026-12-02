# P3 連續時槽播放方案 B

本文是設計提案。前提為 P3PDU 的 LOW-BW serializer 在 FIR 停收時能保持當前半字，且已通過 N=64 逐字驗證。實板採用 B 前，先以同一個修正版依序完成 N=16、N=64 conducted 驗證。本文的 B 指 P3 的連續時槽播放，歷史整板重建 B 維持凍結。

## 時槽契約與容量

Host 在 TX7.2x 產生 1,740 × 14 的已知 resource grid，每格 97,440 B。PL 依 RF 時鐘定時選格並通過既有 OFDM、UPS、DAC。123,776 ticks / 245.76 MHz = 503.646 µs，一秒約 1,985.52 個時槽。每槽傳新格時，TX 需要 193.47 MB/s 的 IQ payload；RX 每槽回收需要另外 193.47 MB/s。這是全雙工每方向約 1.55 Gb/s，另有封包標頭、DMA 及記憶體成本。舊 S2 的 81.87 grid/s 是含 TX/RX 交易的 Host 迴圈，17×16 測試的 6.77 張 RD/s 是 localhost 顯示率。兩者的計時邊界不同。[有限 replay 契約](P3P_FINITE_REPLAY.md) · [Host 測試](../results/p3pd_rd_loop_test_005/RECEIPT.json)

| 設計問題 | 建議契約 |
|---|---|
| TX 環形 buffer | 先評估 4 格片上雙埠記憶體，Host 可整格寫入回收的位置，RF 讀取當前格。每格 12,180 個 64-bit words，4 格需 389,760 B，包含正在播放的一格。使用完整 word 數與 TLAST 才發布 descriptor。以單調讀寫序號分辨回繞，RF 越過最後一拍且已選定下一格才歸還舊格。跨時鐘搬 descriptor／讀寫指標，資料在發布至歸還間固定。 |
| 啟動與空槽 | 建議先填滿再開始。之後若下一格尚未發布，就在下一個固定時槽重播最後完整格，記為 REPEAT；下一個新格只能在時槽邊界接上。啟動前仍無第一格時輸出維持 idle。重播消耗一個 RF 時槽，接收端依內容 ID 去除重複 JPEG fragment。這項選擇適合維持 sensing 波形，代價是新資料 goodput 隨欠料下降。 |
| 時槽身分 | 每次開始建立 session/epoch。每個實際發出的時槽記錄 slot_seq、首個 DAC-bound 有效 beat 的 RF tick、grid_id、NEW/REPEAT。grid_id 指到 Host 保存的 TX grid 與 SHA，重播沿用 grid_id 但取得新 slot_seq。備妥／入隊和實際發出各有自己的事件。 |
| RX 對應 | 每個成功開窗保留 window_seq、RF tick。demod 接受時，把同一標籤傳到整格 IQ 及各 UDP fragment（含 offset 或 fragment index）。單節點可用同 epoch 的 TX launch tick、量過的收發延遲及有界容許窗找唯一 slot_seq；資料內有可解碼 ID 時交叉核對。沒有唯一配對就保存為 UNKNOWN。相鄰到達時間不足以消除漏窗後的錯配。 |
| RX 持續 drain | 改為一次提交有界的接收工作，fragmenter 連續取完整格。Host 資料執行緒先按窗號及 fragment index 收齊 IQ，metadata 並行排空。RD、磁碟與畫面各自消費已完成的格。保留 fragment 缺失、整窗缺失、metadata overflow 三種結果。P3PD 現行 drain 在單一命令 task 內逐次觸發，最大 256 份；直接延長此呼叫會影響其他控制命令的服務。 |
| RF 上限與 STOP | 使用現有 session 授權概念，指定最大時槽數 S 和最長秒數。PL 開始時載入有限 S，NEW 與 REPEAT 均佔一次，發滿 S 後結束，欠料不能延長授權。STOP 停止接納後續時槽；已進入 OFDM/UPS 的尾端以實際 DAC 完成記錄界定。設計驗收需量出已排入 DSP 的最大尾長並寫入操作清單。 |

四格在滿載後最多提供約 1.51 ms 的三個待播槽緩衝，八格約 3.53 ms。應先量 Host 製格間隔的長尾與連續上傳吞吐，再選深度。平均製格率低於播放率時，加深 buffer 只能延後第一次 REPEAT。若要求每槽內容都新而片上資源不足，可評估 DDR ring 與 PL 預取，但需另算 AXI 仲裁和最壞 DDR 服務時間。四格方案本身也需先拿資源報表核實 BRAM 及路由餘裕。

## UPS 修正後的 RX 餘裕

S5 舊版完整 TX 模擬少了 1,664 個 DAC-bound beats。實板 64 個窗的間隔累計也提前 1,664 ticks；當次僅收到 45 個完整 grid。修正 UPS 可消除已定位的 TX 掉樣來源。RX 開窗、demod 接受、整格寫入和 UDP 送達仍是不同事件。[S5 對照](../results/p3pd_rd_tx64_review_001/RECEIPT.json) · [實板收據](../results/p3pd_s5_analysis_001/ANALYSIS.json)

部署來源的 RX demod 在 idle 且 triggerIn 與 validIn 同時有效才接受新窗。第 14 個符號的最後一個 valid 在 PROCESS_SYMBOLS 內把狀態設回 IDLE，該緣的 trigger 不會被取用；下一個時脈緣開始才有機會接受下一窗。若接納時內部 FIFO 尚有資料，這條路徑也會要求重置 FIFO。[OFDM_demod_TOP_v3.vhd，第 197–246 行](../results/p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/981b/src/OFDM_demod_TOP_v3.vhd)

以每 8 個 RF clocks 一個有效 word 計，14 個符號共需 15,472 words，標稱佔用剛好 123,776 ticks。這是吞吐模型；若最後一個 valid 與下一個 valid 在名義節奏下相隔 8 ticks，下一個 valid 可以接納新 trigger。實際 trigger 和 valid 的相位、是否在上一窗末拍重合，仍需逐緣驗證。TX 週期完全正確時仍有三個風險：

- PSS 偵測位置或 ADC/抽取後的 valid 相位改變，會讓下一個 trigger 抵達時 demod 仍 busy。不同內容的新格也可能改變偵測結果。
- 只把 trigger 排隊可能把舊標籤接到下一窗的取樣。若確定為邊界同拍問題，先評估在末拍同時接受下一個起點。若 trigger 實際提前多拍，就必須同時緩存帶時間標籤的輸入樣本，依量到的最大重疊量選擇深度。
- RX controlled buffer 的上游 ready 固定。Host 或 fragmenter 暫時停收時，開窗 seq 和 stamp 的 lost=0 仍可伴隨 IQ 整格缺失。P3PD 的 RX 路徑串接兩級各 32,768 × 64-bit FIFO；總容量 524,288 B，靜態可容 5 格另加 37,088 B。同步排空時收到第 6 格，不能據此推定有 6 個完整靜態槽。[P3PD 兩級 FIFO 與門檻](../firmware/p3pd/README.md) · [實板分析](../firmware/p3pd/S4_ANALYSIS.md)

驗收先用真實 RX demod 及相同的 valid 節奏，在名義週期、提前／延後 1 個 RF tick、1 個有效 word，以及舊 S5 的 32/64 ticks 偏移下，逐槽對照 trigger、accept、末拍、輸出 TLAST、資料 ID。加入 NEW→REPEAT→NEW、漏窗後恢復及 Host 暫停收包。精確對齊時要一槽一格；無法接納的窗要留下同一窗的缺失理由。若只有導線連續播放合格，OTA 的 PSS 抖動界限仍待量測。

## Host 預算與驗收

每格 11 × 8,192 + 7,328 B，共 12 個 data datagrams，滿載每方向約 23,826 datagrams/s。連續保存 RX raw 約 11.61 GB/min。UDP 收包、時戳 POP、逐檔 fsync、MATLAB 和 GUI 共用單一阻塞迴圈會吃掉槽間預算。先分別量預製 grid 的發送率、實際 encoder 的新格率、同時收發的 fragment 遺失、磁碟長尾與 RD 顯示率。顯示可降頻，原始窗的身分及缺失照實保存。若每份新 TB 可承載 2,544 B JPEG，應用上限為「實際每秒 NEW 且 CRC 通過的格數 × 2,544 B」；重播次數不計入新資料率。[Camera 預算](P3_CAMERA_GOODPUT.md)

RD 使用每槽對應的 TX grid 和實際 RX tick。規則連續窗可直接做 Doppler FFT；缺窗按 tick 對位，標註補零或截取連續段。重播期間仍可採樣通道。跨窗相位一致、靜態 conducted 的 zero-Doppler 峰與實體目標感測分別驗收。

## 改動與工程量

| 工作 | 主要位置與可交付結果 | 估計人日 |
|---|---|---:|
| TX ring、時槽選擇與有限停止 | tx_buffer_top、現有 event bridge／CSR、資料 RAM；測試同槽競爭、回繞、欠料重播及尾端 | 3–5 |
| RX 接納、標籤與連續 fragmenter | packet_sync、OFDM demod 邊界、controlled buffer、stream_manager／UDP；先做零餘裕試驗，再定是否需要樣本緩存 | 3–6 |
| A53、Host 與產物 | 有界啟停、非阻塞服務、批次上傳與收包、sidecar、RD/JPEG 消費與量測 | 3–5 |
| 整合與驗收 | 定向與端到端 XSim、OOC、單次整板時序、封裝核對與 conducted 紀錄 | 2–4 |

片上 ring、可沿用既有 DSP 且不需第二套 demod 的前提下，合計約 **11–20 人日**，不含等候實驗室或多輪 timing closure。若量測要求 DDR ring 或真正重疊的兩窗平行處理，需另行估工。第一個決策點是 P3PDU N=64 的實板 TX 完成數、64 份 RX 與逐窗 RF tick 能否同時成立；第二個是 RX 邊界餘裕與 Host 可持續新格率。這兩項會決定是否值得投入 ring 的深度與 RX 修改。
