# Sensing qualification 與 data-aided 可行性

## 現在能觀測什麼

`_004` 保存了同一 OFDM symbol 的 580 個 complex CFR，可以檢視頻率選擇性及相位，沒有 RF slow-time 序列。其 MATLAB decoder 的 MMSE／PTRS equalization／CPE correction 是通訊解碼處理；sensing 目前使用均衡前 `rxGrid` 除以實際 pilot reference，不將 equalized QPSK symbols 誤當 channel。

已知 TX grid 的 data RE 可提供額外 `Y/X`，但必要先決條件是同一 transaction 的 TX grid descriptor、TB/frame identity、量化 packing、symbol/RE indices、sync window、RX grid ordering 及 phase/time epoch 都可驗證。不能只憑 CRC PASS、最近時間或同一檔名配對。新 camera encoder 的各 waveform descriptor 是其中一個輸入，尚未提供對應 live RX 身分與時序。

已用 canonical public PHY 匯出 21,867 個 PDSCH data RE、580 個 DMRS 與 905 個 PTRS。兩個封存 TX 網格依各自 encoder waveform 逐字核對，排除固定訊號與空 RE 後，在合成通道逐 symbol 比對 `Y/X`。無加性雜訊時 data CFR 的 NRMSE 約 0.050%，刻意換錯 TX reference 時約 94%。同一 symbol 每 slot 取樣的兩個合成 RD 視窗均命中指定峰值。使用共同的 992 個 data RE 混合 symbols 時，CP 造成 2,192／2,448 tick 的兩種間距，現有均勻 Doppler FFT 拒絕該輸入。下一步須取得帶有 TX↔RX 身分、實測 RF ticks 與 phase epoch 的同批 RX 證據，再核對 NRMSE、相位殘差與干擾敏感性。[合成配對與固定 symbol 驗收](../results/data_aided_cfr_preparation_001/README.md)

## Phase／slow-time 的最低證據

同一 RF clock 的 pilot sample ticks、grid/slot sequence、drop/overflow 與 sync lock/relock 是必要觀測。CFO、CPE、NCO/reset phase epoch 必須有記錄，並以固定 channel 或經確認的 reference path 量測相位殘差、漂移、relock jump 與重置影響。只把兩筆 CFR 的 phase 對齊或扣掉平均相位，可能同時去除目標真實 Doppler；不自動補償未知誤差。

Qualification artifact 應保存 source／clock／epoch、所有 raw SHA、RF time evidence、處理方法版本、校準／靜態測試條件、phase residual 的分母與接受標準。算法 API 只檢查 artifact 的 scope／資料連續性，不代替實際量測審查。synthetic artifact 不能授權 LIVE_OTA 資料。

## Range／leakage／clutter

1740×30 kHz active span 對應約 2.872 m 的 nominal range-bin spacing。580 DMRS 的成對稀疏 mask 會有明顯 grating lobes，程式輸出實際 mask PSF；不得把 580 點壓成等間距 comb 或用零填補／插值宣稱更高物理解析度。Hann 會進一步展寬 main lobe。

`range = c·delay/2` 是名義 monostatic 距離；兩根實際 TX/RX 天線的幾何、線纜、RFDC/OFDM 固定延遲與 sync window 尚未校準。現有程式因此標 `range_m_uncalibrated`。風扇很可能與強 TX→RX leakage 在同一 range bin，不能預先承諾單靠距離分離。必須在靜態現場量測 leakage 及 dynamic range，再評估 time-mean subtraction 的損失、旁瓣、相位雜訊與低速目標抑制。

## Fan 驗收要量測的項目

依使用者要求，最終做停止→低速→高速→停止，保留同一 OTA session 的影像、acquisition/TB identity、CFR、RF timing/epoch、RD windows 與完整 dropped/missing grid 計數。實際 fan RPM／葉片半徑／姿態需記錄；未量測時不把峰值 Hz 換算 RPM。

Doppler unambiguous interval 由實際 RF pilot 間隔決定，不由 GUI fps 決定；`ΔfD=1/(Nslow·dt)`，window aperture 與更新 hop 另記。若 slow-time 不均勻或發生 gap／epoch 變更，現行 FFT gate 直接拒絕，未實作 nonuniform estimator 或補點。

## 已通過的算法證據

Synthetic 32 slow-time samples、dt=1 ms，已驗證已知 delay bin 7、Doppler 125 Hz、Doppler bin 31.25 Hz、aperture 31 ms、幅度 normalization，以及稀疏成對 mask 的旁瓣。另測試缺 ticks、RF counter rollover、sequence gap、epoch change、非均勻間隔、無 qualification 與 synthetic/live scope mismatch 的拒絕行為。這些不構成 OTA sensing 證據。

FFT 定義與 normalization 依 [NumPy DFT 文件](https://numpy.org/doc/2.2/reference/routines.fft.html)；平台的實際 mapping 以本機 canonical MATLAB、MAT product 與 raw 的數值核對為準。

## 保存資料的網頁與封包核對

獨立網頁候選以原重放 worker 播放 P3 封存的一張及 R0 模型的兩張接收影像。三張的 JPEG bytes、raw SHA 與瀏覽器 onload 均吻合，RD 維持關閉，兩種重放都拒絕合成相位審查文件。兩格 R0 raw 與 `_017` 正常聯測擷取的兩格 RXM1 相同。`_019` ATB 的一格也與其中首格相同。三格合計 36 個 RXM1 封包的時間與 phase validity bits 均為零。元件測試另有一格填滿五個 validity bits，其來源是 RTL 測試刺激。未取得實測 RF 慢時間或相位校準證據。[核對收據](../results/range_doppler_dashboard_preparation_001/SAVED_TIMING_QA.json)

## 主線 Dashboard

Range–Doppler 已掛入主線。離線 `start --sensing-review <檔案>` 使用與實際 acquisition ID、raw SHA、RF ticks、序號和 phase epoch 綁定的審查。沒有相符的時序或相位證據時維持 UNQUALIFIED。主線測試涵蓋兩個合成峰值、過期與錯誤 raw 身分，以及 P3／R0 三張封存影像的 bytes 和 onload。兩種保存來源均拒絕本次合成資格。真實 OTA 慢時間與距離校準仍待量測。 [主線收據](../results/rd_mainline_mount_002/REPORT.md)

現行 synth_027 的生成接線將 `adc_clock_qualified` 接到常數 0。已把同 SHA 的時間標記模組、_020 的 24 個 RXM1 header 與主線的兩張 R0 瀏覽器資料逐格對回，釐清目前保持 UNQUALIFIED 的實際來源。獨立已通過的帶 tag fixture 只驗證 ADC 時間格式與傳播，四個相位 epoch 欄位仍需各自的實際證據。 [來源核對](../results/rd_current_rxm1_metadata_001/REPORT.md)
