# Sensing qualification 與 data-aided 可行性

## 現在能觀測什麼

`_004` 保存了同一 OFDM symbol 的 580 個 complex CFR，可以檢視頻率選擇性及相位，沒有 RF slow-time 序列。其 MATLAB decoder 的 MMSE／PTRS equalization／CPE correction 是通訊解碼處理；sensing 目前使用均衡前 `rxGrid` 除以實際 pilot reference，不將 equalized QPSK symbols 誤當 channel。

已知 TX grid 的 data RE 可提供額外 `Y/X`，但必要先決條件是同一 transaction 的 TX grid descriptor、TB/frame identity、量化 packing、symbol/RE indices、sync window、RX grid ordering 及 phase/time epoch 都可驗證。不能只憑 CRC PASS、最近時間或同一檔名配對。新 camera encoder 的各 waveform descriptor 是其中一個輸入，尚未提供對應 live RX 身分與時序。

可自主的 data-aided 下一步：在明確 synthetic TX/RX 配對測試中，重用 public PHY 的 PDSCH／DMRS／PTRS mapping，逐 symbol 比對 `Y/X` 與已知 channel；檢查 TX template 裡固定同步／非 data RE，排除零值與未實際發送的 RE。通過後再對 saved RF 使用有已封存 TX↔RX binding 的 case，保留 normalized MSE、phase residual、noise／干擾敏感性。尚未執行這項 mapping qualification，不能宣稱 data-aided sensing 已通過。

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
