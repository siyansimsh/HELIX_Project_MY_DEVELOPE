# HELIX V3 相機畫質方案評估

**16QAM 可以只改 Host，範圍包括 MATLAB、Python 和 Host 端 native C++。同一個 COMM burst 的 w0、w1 若要送不同 TB，則需要改 PL。**

我建議先做 **QPSK `--jpeg-tbs 2`**。每張 JPEG 上限從 **2,544 B 提高到 5,088 B**，可沿用既有分片、CRC、重組與 RF 波形，代價是 12/07 conducted 的暖態更新時間估計從 **1.82 s 增至 2.62 s**。如果展示比較重視接近兩秒更新，**16QAM 單 TB** 更值得優先驗證，可裝 **5,235 B**，估計 **1.86 s**。它在 12/07 實測通道的離線模擬通過 **128/128**，但額外衰減 6 dB 就有 **9/32** 個 TB 失敗。

原研究全程在 Host 的 `/tmp` 離線計算，未上板、未 push。[離線重現方法與腳本](METHOD.md) · [完整數值](SUMMARY.json) · [逐 TB 的 CRC 與 SHA](outcomes.tsv)

### 方案比較

時間是**相鄰兩張完整 JPEG 發布的暖態平均間隔**。兩欄分別以 12/07 V2.3 conducted 長場、12/08 V3 實體 iPhone `OFFLINE_SHIM` 校準。只有第一列是端到端實測，其餘是推估。解析度是 16:9 的試用尺寸，影像紋理與 JPEG 品質會改變所需 bytes。[12/07 長場報告](../../HELIX_REALTIME_SISO_ISAC/results/demo_onboard_20261207_v23/REPORT.md#L3) · [iPhone 場收據](../../HELIX_REALTIME_SISO_ISAC/results/tdm3_phone_role_20261208_150124/VERIFIED.json) · [時間分解](timing.json)

| 每張 JPEG 的送法 | JPEG 上限 | 試用解析度 | Conducted 基準 | localhost 基準 | 改動層與主要風險 |
|---|---:|---:|---:|---:|---|
| 現行 QPSK，1 TB | 2,544 B | 160×90 | **1.82 s** | **1.69 s** | 現行實測，高紋理畫面需要降低 JPEG 品質 |
| 16QAM，1 TB | 5,235 B | 224×126 | 1.86 s | 1.73 s | Host。同步與解碼餘裕需驗證 |
| QPSK，2 TB，各用一個 burst | 5,088 B | 224×126 | 2.62 s | 2.74 s | Host。兩個 TB 都通過才發布 |
| QPSK，4 TB，各用一個 burst | 10,176 B | 320×180 | 4.21 s | 4.85 s | Host。更新間隔與 COMM 額度消耗增加 |
| 16QAM，2 TB，各用一個 burst | 10,470 B | 320×180 | 2.70 s | 2.82 s | Host。兼有分片與 16QAM 的鏈路風險 |
| 16QAM，4 TB，各用一個 burst | 20,940 B | 448×252 | 4.37 s | 5.01 s | Host。需要提高相機來源尺寸 |
| QPSK，w0、w1 各送一個 TB | 5,088 B | 224×126 | 2.43 s | 2.32 s | Host＋PL。首窗也必須可靠解碼 |
| 16QAM，w0、w1 各送一個 TB | 10,470 B | 320×180 | 2.52 s | 2.40 s | Host＋PL。首窗、餘裕與逐窗綁定都要驗證 |
| QPSK，兩個 burst、四窗各送一個 TB | 10,176 B | 320×180 | 3.84 s | 3.99 s | Host＋PL。四窗都要有獨立收據 |
| 16QAM，兩個 burst、四窗各送一個 TB | 20,940 B | 448×252 | 4.00 s | 4.15 s | Host＋PL。四窗完整率與更新時間都待實測 |

實體手機場留存的 153 張 160×90 JPEG，中位數 **2,270 B**，P95 **2,514 B**，已接近現行上限。另用四張本機照片按手機頁面的品質階梯離線壓縮，**5,235 B 裝 224×126** 可用的最高品質為 36–80，硬升到 **320×180** 則降至 13–50。**10,470 B 裝 320×180** 可用 36–80。這些是 libjpeg 的實算值，Safari 的輸出仍會隨場景與編碼器而變。[照片尺寸與品質逐筆結果](jpeg_sizes.json) · [手機 canvas、品質階梯與相機來源尺寸](../../HELIX_REALTIME_SISO_ISAC/web/phone/phone.js#L46)

### 1. 16QAM 的程式證據與 BLER

**TX 的調變來自 `public_phy.mat` 裡的 `simParameters.PDSCH.Modulation`。** V3 encoder 收據指向 `results/camera_encode_001/plan/profile`。`helix_host_backend.m` 讀取 profile，以 `nrPDSCHIndices`、`nrTBS` 推導容量，再由 `nrDLSCH` 編碼、`nrPDSCH` 調變，把資料 RE 寫回 template grid。V3 的 encode worker 另外明文要求 `QPSK`、`2688 bytes`。Python capture contract 也固定 QPSK／3 CB，native 入口則檢查 QPSK profile 與 `cfg.mod_order==2`。因此需新增可選的 **COMM profile**，讓 encoder、decoder、framing、證據檔與 native 入口使用同一份設定，SENSE 繼續選 frame101。[實際 encoder 設定](../../HELIX_REALTIME_SISO_ISAC/results/tdm3_phone_role_20261208_150124/encoder/generation_00000000/WORKER_CONFIG.json#L6) · [MATLAB 產生 TX grid](../../matlab/helix_host_backend.m#L70) · [encode worker 的固定條件](../../HELIX_REALTIME_SISO_ISAC/src/helix_isac/communication/matlab/helix_realtime_encode_worker.m#L20) · [Python PHY contract](../../HELIX_REALTIME_SISO_ISAC/src/helix_isac/capture/contracts.py#L11) · [V3 native 入口](../../HELIX_REALTIME_SISO_ISAC/results/demo_prep_003/native_final/p3_session_main.cpp#L353)

**PL 做 OFDM，Host MATLAB 做 PDSCH 解調與解碼。** TX7.2x 把已調變的 Host grid 接到 OFDM／upsample。RX7.2x 把 OFDM FFT 後的複數頻域 IQ 接回 Host。FFT 的定點截位和 TX replay 搬的是 I/Q 數值，這條活動路徑沒有 QPSK 星座判決。PL 確實有標明 *for QPSK only* 的 demapper，但 7.2x 的 switch 繞過它。Host 收到 `1740×14`、**97,440 B**，以 `/1024` 還原 RX IQ，接著做 DMRS 通道估計、MMSE、PTRS 相位校正、`nrPDSCHDecode` 軟解調與解擾、LDPC rate recovery、LDPC 解碼及 CB/TB CRC。這次使用的既有 MATLAB backend 與 V3 保存的 rolling worker，其兩個數值函式去除註解和計時標記後逐行相同。[TX/RX switch 與硬體方塊對照](../../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/bwlow_contract/REPORT.md#L23) · [FFT 定點輸出](../../fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_demod_TOP_v3.vhd#L348) · [PL 的 QPSK demapper](../../fpga/IP_REPO/5G_TESTBED/DEMAPPER_5G_IP/src/demapper_top.vhd#L17) · [Host 解碼](../../matlab/helix_host_backend.m#L244) · [數值函式比對](decoder_equivalence.json)

| MATLAB 實算，145 PRB、單層、碼率 490/1024 | QPSK | 16QAM |
|---|---:|---:|
| PDSCH 資料 RE／coded bits `G` | 21,867／43,734 | 21,867／87,468 |
| `nrTBS`／TB bytes | 21,504 bits／2,688 B | 43,032 bits／5,379 B |
| LDPC code blocks | 3 | 6 |
| 扣 P0 64 B、JPEG fragment header 80 B 後 | **2,544 B** | **5,235 B** |

兩個 profile 的 `NREPerPRB=164`、`XOverhead=6`。**DMRS、PTRS 可沿用**。MATLAB 核對兩邊 580 個 DMRS、905 個 PTRS 的位置及參考符號全部相同，DMRS 為 type 2、additional position 0，PTRS 的 time/frequency density 為 1/2。16QAM 契約裡的 `5,315 B` 已扣 P0，仍包含 80 B JPEG 分片頭。[MATLAB 實算值](phy.json) · [版本化 16QAM profile](../../scripts/helix_host/qam16_profile.py#L30) · [MathWorks `nrTBS`](https://www.mathworks.com/help/5g/ref/nrtbs.html)

**量化的主要影響來自整格增益。** 寫 TX 時乘 `16,384`，讀回 TX 參考時才除 `16,384`。現有 16QAM golden profile 還會把**整張 grid** 乘 `√5/3`。因此資料 I、Q 的兩個絕對值量化成 **3,862、11,585**，保留內外星座層級。理想資料點的捨入 EVM 只有 **0.00285%**，128 張產生的 TX grid 都沒有 int16 飽和。代價是在固定 RF 增益下，平均資料功率下降 **2.55 dB**，DMRS、PTRS 和 grid 內的有效 SSB 也一起縮小。進入 OTA 前值得驗證的是同步與鏈路餘裕。[候選 encoder 的量化式](../../research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/qam16/candidate_001/qam16_candidate_backend.m#L355) · [量化實算](sensing.json) · [有效 SSB 路徑](../../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/bwlow_contract/REPORT.md#L17)

**離線 BLER 使用 12/07 BOOT04 兩場的原始 IQ。** 短場 2 個、長場 30 個 COMM burst，逐窗核對 RF reservation、JOB、TX SHA、RX offset、RX SHA 與連續 stamp。先直接重解原始 QPSK，w0、w1 都是 **32/32 CRC 及 TB SHA 相符**。再從每窗已知的 QPSK TX/RX 估頻率響應及每個 OFDM 符號的共同相位，以留出的符號估複數殘差 `E`，把新 16QAM grid 合成為 `Y = 10^(−L/20) H X + E`，重新量化後交給 MATLAB。w1 資料 RE 的訊號對殘差比中位數為 **23.45 dB**。原報告的 **6.80%** 是 COMM w1 全格 EVM，**23.862–28.704 dB** 是四次開機關卡的 pilot SNR。[原始窗清冊](../../HELIX_REALTIME_SISO_ISAC/results/fullgrid_rd_20261207_001/products/INPUTS.tsv) · [COMM EVM](../../HELIX_REALTIME_SISO_ISAC/results/fullgrid_rd_20261207_001/REPORT.md#L49) · [開機 SNR](../../HELIX_REALTIME_SISO_ISAC/results/demo_onboard_20261207_v23/REPORT.md#L18) · [重現方法](METHOD.md)

| w1 額外訊號衰減，保持實測殘差 | 0 dB | 3 dB | 4.5 dB | 6 dB | 9 dB | 12 dB | 15 dB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 16QAM 失敗 TB／測試 TB | **0/128** | 1/32 | 4/32 | **9/32** | 20/32 | 30/32 | 32/32 |
| QPSK 失敗 TB／測試 TB | **0/32** | 未測 | 未測 | **0/32** | 0/32 | 0/32 | 4/32 |

16QAM 的 w0 在 0 dB 也通過 **128/128**。每個通過的 TB 都逐一符合原始 SHA。128 個 payload 共用 32 個已量得的 burst 通道，因此 **0/128 只描述這批成功取得完整 grid 的靜態 conducted 條件**。衰減掃描顯示，16QAM 在額外 4.5 dB 已有 **12.5% BLER**，6 dB 達 **28.1%**。OTA 還有選頻衰落、移動、干擾和同步失敗，無法從這批 IQ 換算距離或端到端成功率。舊 16QAM MP4 實機資料也分別留有 10 dB conducted 的 CRC 通過、完整 grid 的 CRC 失敗，以及室內 OTA 的 `timeout_no_data`，應各自計數。[舊 conducted 通過](../operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK0_003/BATCH_RESULT.json) · [舊 conducted CRC 失敗](../operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK1_004/worker/jobs/JOB_000/analysis/split7_2x/backend_summary.json) · [舊 OTA 無完整 grid](../operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_PSS_INDOOR_OTA_002_C0/RUN_RESULT.json)

### 2. 多 TB 已經支援到哪裡

`CameraIngress` 已會把 JPEG 分片，encoder 每個 frame job 可收 **1–64 TB**。V3 對每個 `txn` 各送一次 COMM，接收端可以回報 `ASSEMBLING`，收齊後檢查整張 JPEG 長度與 SHA 才發布。既有 Host synthetic 瀏覽器回歸已交付 **3 張、9 TB，9/9 驗證並顯示**。這次也直接呼叫現有 framing 程式，驗到 **2,544→2,545 B** 和 **5,235→5,236 B** 都正確從一塊變兩塊，反序餵入後逐 byte 重組相符。[分片與重組](../../tools/helix_isac_demo/framing.py#L135) · [V3 encoder 上限](../../HELIX_REALTIME_SISO_ISAC/results/demo_prep_003/encoder.py#L49) · [V3 每片送 COMM](../../HELIX_REALTIME_SISO_ISAC/results/demo_prep_003/demo.py#L358) · [瀏覽器多 TB 收據](../../HELIX_REALTIME_SISO_ISAC/results/runtime_camera_multitb_001/RUNTIME_RECEIPT.json#L44) · [本次邊界測試](framing.json)

**`--jpeg-tbs N` 最適合作為每張的上限，實際按 JPEG 長度扣額度。** QPSK 版本需把 `N` 從 V3 CLI／session config 傳到手機頁面和 API，取代 JS 的固定 160×90、2,544 B，以及 Python 的固定尺寸與 body 上限。入列前用實際 `ceil(JPEG bytes / 2544)` 檢查整張所需的 COMM 額度及「實際 TB 數 × 2」個 grids。若也支援 16QAM，這個除數、packer、receiver assembler 和收據驗證都應取自角色 profile。現行 `FrameDelivery` 的組圖期限為 **20 s**，所以 64 是 encoder 容量上限，大 `N` 還要考慮能否在期限內收齊。[手機 API](../../HELIX_REALTIME_SISO_ISAC/src/helix_isac/backend/phone.py#L203) · [入列時計算 TB 數](../../HELIX_REALTIME_SISO_ISAC/results/demo_prep_003/demo.py#L51) · [角色與 grid 額度](../../HELIX_REALTIME_SISO_ISAC/results/demo_prep_003/role_budget.py#L43) · [組圖期限](../../HELIX_REALTIME_SISO_ISAC/src/helix_isac/communication/frames.py#L13)

**每增加一個 TB，先估 conducted 加 0.80 s、localhost 加 1.05 s。** 這是從該 COMM 開始 native handoff 到解碼、收據、發布及該輪結束的暖態平均，P95 分別為 **0.99 s、1.26 s**。同一張 JPEG 的後續片不必再做一次 SENSE。另以相同批數交錯計時，MATLAB 每 TB 解碼從 QPSK **0.121 s** 增至 16QAM **0.161 s**。比較表採每個 16QAM TB 加 **0.041 s**，假設相機供圖與 encoder 持續重疊。12/07 和該 iPhone 場的時序收據都是單 TB 影像，多 TB 整輪時間仍是推估。[分段時間與樣本數](timing.json) · [編解碼計時與試算式](SUMMARY.json)

### 3. w0、w1 與感測

**目前每個 COMM 是一次上傳、一次 trigger、同一份波形 replay 兩次。** PL FIFO 在 `remaining > 1` 時把讀出的資料接回 FIFO。native 也把同一個 TX descriptor 寫入兩筆 grid index。Host binder 驗兩窗都對同一個 TX SHA，再固定取 `cached_window(pack,1,...)` 解碼。若要同一個 burst 承載兩個不同 TB，需要 PL 能預載並依序送兩份波形，native 與 Host 逐窗綁定 `ordinal → TX SHA → chunk → RX SHA → CRC`，額度記兩個 TB、兩個實際 grids。只改 Host 可以連送兩個現有 burst，耗用四個 grids，對應表中的「各用一個 burst」。[PL FIFO replay](../../HELIX_REALTIME_SISO_ISAC/src/rtl/p3plus/tx_buffer_top.v#L43) · [native 逐窗寫同一 TX](../../HELIX_REALTIME_SISO_ISAC/results/demo_prep_003/native_final/burst.hpp#L77) · [固定取 w1](../../HELIX_REALTIME_SISO_ISAC/src/helix_isac/capture/p3/packed_grid.py#L140)

表中「兩窗異 TB」假設第二個 TB 仍要解碼、驗證和發布，只省去一份現行 native handoff，conducted 約 **0.185 s**、localhost 約 **0.428 s**。新 PL 的第二份波形上傳成本尚未量測。若兩窗各送一張獨立 JPEG，每張上限仍是 **2,544／5,235 B**，提升的是每個 burst 可交付的張數。[時間模型](SUMMARY.json)

**SENSE 維持 frame101 時，單次 SENSE 的波形與 RD 算法可以照舊。** 多 TB 會拉長相鄰 SENSE 更新的間隔。至於 COMM，現有資料的 32/32 對 w0、w1 有相同 range 峰，full-grid 峰值相位差最大 **0.066°**、幅度差最大 **0.044 dB**。因此 w0 有獨立的單窗 range／CFR 用途。兩窗以後若改送不同資料，仍可各自感測，但分析器目前每個 burst 只載入一個 `X`，必須改為每窗載入自己的 TX grid，並保留各自的 tick 才能比較相位。[frame101 場次設定](../../HELIX_REALTIME_SISO_ISAC/results/tdm23_20261207_230824/TDM_CONFIG.json#L15) · [w0/w1 實測](../../HELIX_REALTIME_SISO_ISAC/results/fullgrid_rd_20261207_001/REPORT.md#L49) · [每 burst 共用一份 X 的位置](../../HELIX_REALTIME_SISO_ISAC/results/fullgrid_rd_20261207_001/analyze.py#L108)

16QAM 的內圈符號會放大 `Y/X` 中的雜訊，單一 RE 的雜訊方差為 `σ²/|X|²`。按目前的有效 RE、Hann 權重及 128 張實際產生的 16QAM grid 重算，在相同加性白雜訊下，現行等權 `Y/X` 的 full-grid 輸出雜訊方差比 QPSK **高 4.99 dB**。若在通道近似不變的符號間改用 `Σ conj(X)Y / Σ|X|²`，差距降到 **2.64 dB**。這是估計器的方差試算。若第一階段只改善手機畫質，保留 frame101 做 SENSE、保留 w0 原始 IQ，便可先驗證 JPEG 畫質與更新率。[full-grid 權重實作](../../HELIX_REALTIME_SISO_ISAC/results/fullgrid_rd_20261207_001/analyze.py#L116) · [逐 grid 方差計算](sensing.json)
