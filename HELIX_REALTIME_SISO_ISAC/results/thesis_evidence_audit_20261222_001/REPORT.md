# 碩論實驗證據現況稽核

2026-12-22　｜　rev5　｜　實板資料至 12/21　｜　日期均為 2026 年、臺北時間

**結論先讀。** 12/7–15 的 19 次正式品質關卡全過，與 rev5 一致。延伸到 12/21 後為 23 PASS、1 FAIL，另 1 次拒絕授權。12/16 有 OTA 續期成功，12/21 有明確拒絕續期與 dashboard STOP。這些更新改變 §6.12 與 §7.2 的驗收現況。12/9 B 的每張 TB 數、12/14 A2 r2 的故障序號及部分敘述的適用範圍需要校正。12/21 嚴格與延後寫入各只有一個可比較長場。

|定位|本報告所指的實際路徑或口徑|
|---|---|
|T|/home/lab609/NTHU_HELIX_ISAC_Thesis/.claude/worktrees/thesis-rev5-planning-34bcc6，HEAD `774e49a51baa0d5e62258d68022c3cb9e918621e`。chapter、content 無工作樹差異。T/content/thesis.tex 載入中英文同構章節，以下 5:L、6:L 指 T/chapter/{zh,en}/05-sensing.tex、06-results.tex 的行號，表名指 T/table/同名.tex，巨集依 values.csv、values.tex 展開。|
|B、H、R、D|B = /home/lab609/HELIX_Project_My_Develope，HEAD `0320a1530c44562262b3dcb77d0a93fe532331a9`。H = B/HELIX_REALTIME_SISO_ISAC，R = H/results，D = H/docs。下文未加前綴的收據由 R 起算。路徑中的大括號逐項展開，並列檔名承接前一目錄。|
|版本界線|T/notes/EVIDENCE_MAP.md 的 rev5 截止點為 12/15 22:31、研究庫 ed390c4。D/CURRENT_STATUS.md 只更新到 12/08。依 D/EXPERIMENT_INDEX.md、D/DECISIONS.md L279–281、299–307、D/LAB_20261214_SUMMARY.md §11、D/LAB_20261215_SUMMARY.md §9 的校正口徑，再對照 12/16、12/21 同系列日誌。12/01 B41 日誌不併入 P3 場次。|
|證據等級|**甲** 有收據且一致。**乙** 有收據但數字不一致，含次序、全稱與實際分母不符。**丙** 只有文件沒有對應原始收據。**丁** 找不到支持該強度說法的證據。乙以相同範圍比對，後續新增場次另列。純定義、推導在表內標「推導」，分類依參數或模型的佐證，沒有把代數當成 RF 驗收。|
|追溯方式|G 編號見 §3，V 編號見 §4。Gxx/檔名、Vxx/檔名由該列目錄展開。V 的基本來源為 TDM_CONFIG.json、TDM_RECEIPT.json、PUBLICATIONS.json 與 events/*.json。案名日期是實驗日，離線處理另標，† 是依本機檔案時間或識別碼所作的日期定位。收據一致只代表封存範圍。|
|唯讀範圍|逐層盤點 R 中的 190 份 REPORT.md、117 份 SUMMARY.md、95 份 SHA256SUMS.txt、82 份 BOOT_GATE.json 及 316 份 TDM_RECEIPT.json（本報告產生前）。依主張追讀相關檔案，並追到 B/results 與 B/research 的歷史原件。核對保存數字、檔案雜湊與既有事件，沒有執行實驗、重解碼、重跑模擬或存取硬體。|

## 論文引用檔案身分

|比對範圍|本次 SHA-256 核對結果|
|---|---|
|T/notes/EVIDENCE_MAP.md L7–22 中可逐一解析的 34 組不重複路徑與雜湊|32 組與現檔相符。另 D/LAB_20261214_SUMMARY.md、D/LAB_20261215_SUMMARY.md 在 ed390c4 分別為 e69651c7…、d80d43fc…，符合原表。現檔為 289da000…、b7aebc58…，分別增 25、26 行。下文採更新後的勘誤。|
|T/figure 與 R 的 8 組 PNG|8/8 相符。board/agc_prefix_comparison.png 對 p3pd_boot_variation_001/COMPARISON.png，board/dashboard_c.png 對 demo_onboard_20261207/dashboard_c.png，ota/walk_doppler.png 對 ota_boot02_rd2_20261210_001/walk/nonzero_doppler_rd2.png，fullgrid/01 至 05 對 fullgrid_rd_20261207_001/products/ 同名檔。|

## 1　Ch5、Ch6 主張與收據

依正文、圖說及 15 張輸入表的同一組數字合併列示。中英重述與表格續列共用來源及日期。以有分類的對照列計，甲 112、乙 7、丙 11、丁 5，共 135 列。乙中 3 列為設定適用範圍，1 列為計時端點，其餘 3 列為實際數量、比例或故障次序。這些列含一列多值及同一場次不同問題，不能當作獨立樣本。

### 1.1　Ch5 感測與數值推導

|行號／日期|論文說法與核對結果|類|直接來源|
|---|---|---|---|
|5:3–6、11、13／11/18、12/07|非零 X 時 LS 為 Y/X，誤差 W/X，零均值等功率時變異數 σ²/∣X∣²，合併估計分母 Σ∣X∣²。錯參考給 HX/X′，權重噪聲項 Σ∣w/X∣²。推導及固定參考置換有據，獨立同分布是假設。|甲|T/config/estimation-equations.tex、data_aided_cfr_002/QA.json、fullgrid_rd_20261207_001/REPORT.md L43|
|5:9–11／11/12|單一符號 580/1,740＝1/3，等化前 DMRS 相除。接收內容與已知來源在解碼後比對，未用 JPEG 真值代替解碼。|甲|B/results/isac_single_conducted_ready_20261112_004/CONDUCTED_RESULT_001.json L31–80，下表 J；D/SENSING_QUALIFICATION.md L5|
|5:13／12/07|frame101 已知，1,740×14＝24,360，零 178，可用 24,182，逐載波 10–14 個非零符號，先平均再加窗。一格約 0.5 ms。實際權重理論 16.14 dB，計數比 16.20 dB。|甲|fullgrid_rd_20261207_001/{REPORT.md L13–21、43,REVIEW.json,products/INPUTS.tsv}，下稱 FG|
|5:16–21／11/18|保護界 L−1−Ncp ≤ ε ≤ 0，斜率 2πbₖε/Fs，提前為負。相同 ADC 改窗後可解碼，僅支持該輸入的敏感性。|甲|T/config/window-equation.tex；full007_active_frontend_taps_002/RECEIPT.json、full007_late_tap_payload_001/QA.json|
|5:24–31／11/18–19|580 點保留原頻率索引。混合間隔拒絕，均勻孔徑 (M−1)Δt、格距 1/(MΔt)，週期 1/Δf 或 1/(gΔf)，補零不改孔徑。52.2 MHz 得 c/(2B)＝2.8716 m。|甲|T/config/sensing-equations.tex、data_aided_cfr_002/QA.json、rd_mainline_mount_001/synthetic/WINDOW_1.json、p3pd_s4_rd_001/RD.json L224–226|
|5:33–35／11/12、12/07|每 6 取 0、1，Δf＝30 kHz，5.56 μs、約 833 m、1,740/6＝290 格。矩形遮罩在該處為零，導頻約 cos(π/6)＝0.866，−1.25 dB。FG 的 34 個梳狀副峰相符。|甲|J 的 MAT 座標、T/table/reference_dmrs.csv、FG REPORT L45 與 products/SENSE.tsv。圖 pilot_psf 是理論圖。|
|5:35／同上|「無法區分相差 290 格整數倍」若解作完全同一觀測，無此證據。290 格位移在兩個餘類的相位分別為 1 與 exp(−jπ/3)，並非共同倍數。可支持的是強副峰，full-grid 不呈同一強複本。|丁|同上兩餘類及論文本行 −1.25 dB 推導。未見不可辨識性驗收。|
|5:37／12/07|往返距離除以 2、接近為正、分置天線量距離和。公式需要 τ₀、固定參考與相位時段。|丙|T/config/sensing-equations.tex、D/SENSING_QUALIFICATION.md L13–25。FG 有跨 burst 偏移，無絕對零點驗收。|
|5:40–42／12/03–04|原版 Q8 商、signed 12 bit，0x7FF＝2047/256＝7.996，0x800 被解為 −8。上限 2047，下限與 16 bit 乘積路徑保留。此錯誤限修正前版。|甲|p3pduA_agc_fix_001/{REPORT.md L7–12,UNIT.json,REVIEW.json}、agc_gain_survey_20261211_001/REPORT.md|
|5:42／12/03|整格負號產生 π 跳變，格內切換 EVM 約或超過 100%。w5、6 整窗反相 EVM 4.80、4.85%，w2、3、4、7、15 高 EVM。|甲|p3pd_boot_variation_001/{RDGUI_WINDOWS.tsv,SYMBOLS.tsv,REPORT.md L23–50}|
|5:42／12/03|「仍能通過 CRC」可由同窗等化說明；未找到上述反號窗逐筆通過 TB CRC 的對照。|丙|同上 REPORT 為相位與 EVM，5:42 為條件式解釋。|
|5:44／12/10–14|OTA 比線纜低約 14 dB。×2 理論 +6.02、網格 +5.97 dB，未見 SNR、同步改善。最大增益限制為模型解讀。|甲|agc_gain_survey_20261211_001/REPORT.md、P3PDUA_20261214_QMC01_qmc_judge.json、V27–30，詳 §1.7|
|5:44／12/14–21|文末增益變更的效果屬未驗證假設。現有 ×2 為 QMC 測量，無該 PL 改版實測。|丙|D/LAB_20261214_SUMMARY.md §3、agc_gain_survey_20261211_001/REPORT.md|

### 1.2　Ch6 計數、配置、實驗日與開機（6:3–36）

|行號／表與日期|量化說法及核對|類|證據|
|---|---|---|---|
|3–9／全章|完整格／嘗試、CRC／實解 TB、整檔／必要塊、BER／比較 bits、EVM RMS／參考 RMS、MAC FCS 分列。stamps 少於要求為未開，raw 少於 stamps 為缺 IQ，等時且全收才完整。|甲|下表 J、E1、VOP、R0；lab_20261214_analysis_001/WINDOW_CENSUS_P3PDUA.json；D/LAB_20261214_SUMMARY.md §11|
|9、124、211／12/14–15|未開窗全都由 PSS 未偵測造成的強讀法缺逐窗直接觀測。DEGRADED 也可包含有圖的部分窗與 COMM，見 V41、49。|丁|A2_JUDGE_*.json、V49 的 SENSE_GAPS 與 TRACK 計數僅支持數量吻合，D/LAB_20261215_SUMMARY.md §9|
|12–15、29／setup-params，12/02–15|主線 ZCU208＋XM655 同板共時脈，4.900 GHz、BW_LOW、30 kHz、145 RB＝1,740、QPSK、97,440 B；DAC–10 dB–ADC 的 S4 設定。|甲|B/experiments/waveform_profiles/4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x_b1_v1.json、demo_onboard_20261207_v23/REPORT.md、G01–19 的 S4、H/runbooks/p3_p0/BOOT_GATE.md。|
|12–15／12/02–15|逐場實際 DAC01–HFB-4TO5–10 dB–ADC01、無天線或放大器。照片與規範可支持接線描述，未取得各場可獨立辨識所有元件的原始收據。|丙|T/figure/photos/setup_conducted.jpg、B/docs/HELIX_CARRIER_FREQUENCY_POLICY_20260831.md L111、H/runbooks/p3_p0/BOOT_GATE.md L3|
|12–15／setup-params「共同」|若套用至全章所有實板量測，7/24 是 2.4 GHz、MFB、20 dB，E1 有 20 dB，另有延長線與 QMC 例外。每次開機都通過也只適用放行後場次。|乙|JUL、E1、V14–15、V30 與 §3；正文 6:3 已區分高頻寬對照。|
|15、20／12/10、14、15|兩支 VERT2450，直連約 13 cm，外接 0 dB、無放大，預設 QMC ×1。12/14 展示 02 水平平行，以更正註覆蓋垂直字串。12/15 展示水平，AB01 是直→橫→直。|甲|G09、G12 的 GEOMETRY_NOTE.md；G11、G16–19 的 SUMMARY.md、SWAP.json，D/LAB_20261215_SUMMARY.md §2；T/figure/photos/setup_conducted.jpg、ota_vertical.jpg、ota_horizontal.jpg|
|22、27／12/10、14|一人走動，主要場 1.2–1.5 m；獨立支撐、側向桌扇約 15 cm，書、鍋，12/10 主場 4 檔，12/14 為 1、4 檔與另錄音。|甲|G09/GEOMETRY_NOTE.md、V19、21–26、31–35；T/figure/photos/ota_fan_{setup_a,book,metal_bowl}.jpg；D/LAB_20261214_SUMMARY.md|
|22／setup-params，12/10|若「12/10 開 4 檔、約 15 cm」涵蓋早場，BOOT01 有 2 檔、20–40 cm，另有 4 檔 10 cm。|乙|ota_fan_20261210_001/REPORT.md L18–22，V08–12，距離與檔位為操作者紀錄。|
|22、190、193／12/14|錄音裝置為手機、書擋氣流及鍋阻 RF 為器材或操作敘述，未有裝置身分、位置或遮蔽率的獨立量測。|丙|T/notes/EVIDENCE_MAP.md「12/14 錄音裝置」、G09/GEOMETRY_NOTE.md、D/LAB_20261214_SUMMARY.md|
|29／setup-params，12/07–15|245.76 MHz、123,776 ticks＝503.646 μs，64 窗 31.024 Hz、±992.8 Hz，λ≈6.12 cm、一格約 0.95 m/s、2.87 m。展示線纜 16、OTA 64，感測上限 120 burst 或 120 s，早期三場 16 窗。OTA 展示 300 s 是初始額度。|甲|G01/S5/p3_run/P3_SESSION_RECEIPT.json、FG、V01–49 的 TDM_CONFIG.json limits，參數換算。|
|30／experiments 全表|12/2 P3P、P3PD 至 64；12/3–4 01–08 P3PD/U；12/7 01–04 V2–2.3、FG；12/8–9 V3；12/10 A2 線纜 853 s、02 走動遮擋；12/14 QMC01、A2 OTA01、展示 01/02；12/15 01/04、A2 01/02。|甲|§1.4 實板表與 §3 歷史表、G01–19、V01–49。此表為選錄，未列 P0、12/10 OTA 01 與 12/15 AB01 等。|
|30、196／experiments 12/14 01–02|表中 300 s 為設定上限。若視為兩場都完成 300 s，01 在首個 COMM 停場。|乙|V36/events/0004.json、V41/TDM_RECEIPT.json|
|33–36、217／boot-gate 全表|12/3–4 P3PDU 七次中 3 過（24.13–27.47），4 敗（12.31、12.66 與兩次零窗）。另 P3PD 26.75。8 組開機文字相同，7 組 19 CSR、01 只 6。|甲|§3.2 逐列 S4，p3pdu_boot_sampling_001/{REPORT.md L3–27,REVIEW.json}。02 在 A1 後才有舊 Host S4。「連續七次」按映像篩選，整體時序中間另有 02。04/06、07/08 各有 19 項原值相同但判定相反，無 CLK104 溫度實測。|
|36／12/07–15|S4 16/16，15 間隔各 123,776；w1–15 SNR 中位 ≥23 dB、逐窗 EVM ≤10%、相對 w1 相位 ±20°，w0 仍須配對。19 PASS＝15＋4，23.86（正文 23.9）至 28.70，最低高 0.86 dB。另兩場未進入。|甲|G01–19、§3 未進入列；H/runbooks/p3_p0/BOOT_GATE.md L15–22。品質篩選能力的誤放、誤拒率無標記真值。|
|36／12/04 起|品質 FAIL 後斷電起 ≥5 分鐘，至多重試兩次為書面程序。每次實際等待達標未有完整斷電收據。|丙|H/runbooks/p3_p0/BOOT_GATE.md 第 5 步，D/LAB_20261216_SUMMARY.md §2|

### 1.3　線纜資料、檔案、失敗與主機（6:40–73）

|行號／表／日期|論文數字與核對|類|收據路徑|
|---|---|---|---|
|40／07/24 JUL|同 run 五包，2.4 GHz、BW_HIGH、QPSK、RX7.2x、MFB、串 20 dB，417.6 MHz，85b13b53 加本機變更。各 97,440 B，CRC 5/5、錯 0/107,520 bits（5×21,504）。五包 raw SHA 逐一符合。|甲|JUL＝B/results/rx7_2x_slot_tail_diagnostics_20260724/20260724_155331_rx7_2x_slot_tail_qpsk490_control_rf2400_rxSPLIT7_2x_txSPLIT7_2x 下 manifest.json、analysis/split7_2x/packets.csv、raw/Packet_{0..4}.bin|
|42–44／07/24|Packet 0 插值通道第 0 欄 1,740 點，讀 MAT 的 estChannelGrid 計 20 log₁₀ 振幅，最小 −4.76642 dB 在 1522、最大 −0.15234 在 1104，顯示相位 mod 2π。|甲|JUL/analysis/split7_2x/channel/Packet_0_channel.mat；T/table/channel_2400_packet0.csv|
|47、51／11/12 J|同一次 P3ISAC_0ff74e442ffe_A10_R1_C0，97,440 B，CB、TB CRC 過，frame 101 JPEG 1,798 B、SHA c440320f…，symbol 2 有 580 個 CFR。兩個後續解碼 job 共用一次擷取。|甲|J＝B/results/isac_single_conducted_ready_20261112_004/CONDUCTED_RESULT_001.json；persistent_decode_004/DECODE_RECEIPT.json（11/13†）、D/EXPERIMENT_INDEX.md L81、261|
|47／11/12|「本次分析未取得」是當時分析範圍。現機可讀 pilotCfr、pilotSubcarrierZeroBased、pilotSymbolZeroBased 各 580 筆，檔案 SHA 與 J 相符。單一符號仍無慢時間。|甲|B/results/isac_conducted_web_20261112_003/jobs/JOB_000/analysis/split7_2x/dmrs/Packet_0_dmrs.mat，SHA-256 `b87654304337b935bda18018c5922f16de3939f9a5cfedc4166f6023b94a3602`；J 的 dmrs_cfr|
|50–51／media-results，11/11|conducted R1 47/47、R2 47/47，均還原同一 121,772 B MP4，整檔 SHA 相符；影、音、播至尾有操作者確認。|甲|B/results/p3_mp4_30s_conducted_20261111_003/report_001/{REPORT.json,CHUNK_RESULTS.csv,PLAYBACK_RESULT.json}，另 received/{R1,R2}/PLAYBACK_CONFIRMATION.json|
|50–51／11/05|e81 OTA QPSK 短片 3 塊、7,708 B 整檔驗證。第一批原媒體檢查中止，保存資料補驗；第二批原流程過。|甲|B/research/HELIX_LOW_QPSK_FULL_FILE_ONCE_20261105_{001,002}/POSTRUN_SUMMARY.json、001/OPERATOR_TOPOLOGY_CORRECTION_20261105.json；B/results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/HELIXLOW_QPSK_ALL3_20261105_002/BATCH_RESULT.json|
|50／11/05|16QAM OTA C0、C1 都 timeout_no_data，各 0/12、0/97,440 B，解碼分母 0；同步與參考幅度也變動。|甲|B/results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIXLOW_16QAM_FULL_20261105_001/BATCH_RESULT.json、B/research/HELIX_CRC_TRANSPORT_REPAIR_20261105_001/REPORT.md L7–8|
|51、53／11/13 VOP|VOP470 OTA 約 0.13 m。R1 45/47，C9 逾時、C32 CRC 敗。R2 47/47、整檔 SHA 符合、影音及結尾有確認。僅一輪整檔通過，無完整吞吐起訖。|甲|B/results/p3_vop470_ota_final_20261113_001 下 FIELD_EVIDENCE.json、report_001/{REPORT.md,CHUNK_RESULTS.csv}、received/R2/{VERIFIED.json,PLAYBACK_CONFIRMATION.json}|
|56–58／11/09 E1|10→20→10 dB，18 接收、含 priming 36 TX 嘗試或預留。完整格 6/6、0/6、6/6，10 dB 有 10/12 PASS、2 CRC 敗，20 dB 六筆無資料。|甲|B/results/e1_attenuation_campaign_001/COMPLETE.json、B/research/HELIX_E1_P1_CRC_OFFLINE_20261109_001/{REPORT.md,E1_CLOSURE_VERIFY.json}|
|60–62／11/09|兩敗最大間隔 287、300 μs，十過 5–208 μs。圖用摘要；目前已找到逐列原表，僅 Host 時序。|甲|同 E1 研究目錄 timing/analysis_002/{TIMING_12_CAPTURES.csv,FAIL_MAX_GAP_EXACT_PAIRS.json,TX_FRAGMENT_288_ROWS.csv}、REPORT.md L106|
|60／11/07 E2|注入 400 μs，S3 實際 400.0128 μs、5/6、4,586 筆空讀請求、舊樣本重複。沒有板上同交易空讀證據。|甲|B/research/HELIX_E1_RX_ATTENUATION_E2_TX_GAP_20261107_001/e2/{RESULTS.csv,INDEPENDENT_EMPTY_READ.json,S3_FIRST_EMPTY_READ_CONTEXT.csv}|
|60／11/09–10|候選完整預載 S0–S3 各 6/6＝24/24；控制 7＋2＝9/9，離線。採完成版，早期中斷紀錄另存。|甲|B/research/HELIX_P3_TX_REPLAY_20261110_001/{FINAL_RESULT.json,REPORT.md}、B/research/HELIX_P3_TX_FRAME_RESERVATION_20261109_001/tests/UNIT_RESULTS.json|
|66–67／host-results，11/13†|localhost 單 TB 6/6 CRC、6 JPEG、5/6 onload，frame 16 無載入事件；三 TB 9/9、3 JPEG、3/3 載入。|甲|runtime_camera_001/RUNTIME_RECEIPT.json、RUNTIME_CAMERA_DISPLAY_TRACE_001.json、runtime_camera_multitb_001/RUNTIME_RECEIPT.json、RUNTIME_CAMERA_MULTITB_ALL_DISPLAY_TRACE_001.json|
|69／10/16|兩格分程序 18.301379064 s（18.3014），單程序 9.092840236 s（9.0928）、比 2.01，4/4 CRC 一致，第二包 0.199586133 s（0.1996）。僅 Host。|甲|B/research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/performance/{PERFORMANCE_SUMMARY.json,RESULT.json}，另 B/docs/HELIX_CURRENT_ROADMAP.md L80|
|72–73／model-results，11/18|full007 至 EOF，第一段 15,472 無 LAST，次段 15,474，原驗收 FAILED。|甲|rx_full_frontend_replay_007_007/RECEIPT.json、rx_full_frontend_replay_007_007_preemption_001/QA.json、rx_ssb_observed_replay_preparation_001/FULL007_RESULTS_001.md|
|72／11/18|雙 tap 同資料，較新 10391，不重擬相位，frame 1、11 JPEG 與原檔一致。|甲|full007_late_tap_replay_preparation_001/FULL007_LATE_TAP_RESULTS_001.md、full007_late_tap_payload_001/QA.json；D/EXPERIMENT_INDEX.md L2541–2550|
|72–73／11/18|R0 006，463,094 ADC edges，2×97,440 B，24/24 FCS、2/2 TB、6/6 CB，兩 JPEG 共 4 次桌面／窄螢幕載入，每格 580 DMRS。封存輸入的數位回放。|甲|full007_r0_continuous_006/RECEIPT.json、full007_r0_continuous_006_decode_001/RECEIPT.json、full007_r0_dashboard_001/browser_002/RECEIPT.json|

### 1.4　連續處理與 V2（6:75–99）

12/02 的 P0、P、D1、D2 分別為 R/p3_lab_20261202_ 後接 1953_P0、P3P_001、P3PD_001、P3PD_002。下列「Sx」讀該根目錄的 Sx/P3_SESSION_CONFIG.json、Sx/p3_run/P3_SESSION_RECEIPT.json，有解碼時另讀 Sx_decode/DECODE_RECEIPT.json。

|行號／表／日期|論文數字及核對|類|來源|
|---|---|---|---|
|75、82／board-results，12/02|4.900 GHz，每格 97,440 B。P0、P 的 S2 各 3 檔輪播 10 遍，30/30。P0 無 RF stamp，12/12 TB CRC。兩者 S1、S2 解碼過、無完整 JPEG。|甲|P0、P 的 S1、S2，input.waveforms、completed_jobs|
|75、82／12/02|P S3 3/3，2 個間隔皆 123,776 ticks，3/3 TB CRC。S4 為 6/16 後逾時。S3、S4 與 D2 S4 皆有同 SHA 的 1,798 B JPEG。|甲|P S3、S4、P/S3_window_check.json；D2 S4，對照 J 的 c440320f…|
|75、82／12/02|D1 S4 14/16，缺第 10、12 槽，排空逾時，未解碼。14 是 raw，失敗收據 completed_grids＝0。|甲|D1 S4、D1/S4_ts_fifo_pop.tsv、p3pd_s4_rd_001/RD.json|
|75、82／12/02|D2 S4 16/16，15 間隔各 123,776，lost 0、DONE32 0→16。15 次 rearm 238 或 239 個 100 MHz 計數＝2.38–2.39 μs，約 0.47%。12/12 解碼，4 未送，1 張完整、11 重複。|甲|D2 S4、S4_decode/WORKER_CONFIG.json、p3pd_s5_analysis_001/ANALYSIS.json 的 stages|
|77／12/02|readReg 封存往返中位，P 1,153 筆 2,266 μs、P0 556 筆 2,301 μs、D1 303 筆 30 μs、D2 926 筆 26 μs，後兩者最長 3,059／3,053 μs。|甲|四根目錄各自 session.pcap，唯讀解析已存時間，單筆未結 readReg 與反向 MAC 的 4 B 回覆配對，無重疊請求。未用時間相近配對 TX/RX 網格。|
|77／12/02|115200 baud、25–34 字元以 10 bit/字約 2.17–2.95 ms。printf 說明有文件，未量到各次列印所占 RTT。|丙|6:77、T/notes/EVIDENCE_MAP.md 的 RTT 列，封包只提供往返端點。|
|79、82／12/02|D2 S5 要求 64，協定錯誤、DONE32＝63、45 份 raw、64 stamps。前 25 間隔正常，第 27 份起短 32 或 64、共 1,664 ticks。|甲|D2 S5、D2/S5_ts_fifo_pop.tsv、p3pd_s5_analysis_001/ANALYSIS.json。45 非 completed_grids。|
|79／12/03|同波形 XSim，DAC ready 固定 1，frame 27 起異，7,921,664 對 7,920,000，少 1,664 拍，尾份 122,112/123,776，245.76 MHz。後版 P3PDU 64 份完整。|甲|p3pd_tx64_trace_002/{run.log,RECEIPT.json}、p3pd_rd_tx64_review_001/RECEIPT.json、p3pdu_tx64_001/RECEIPT.json；D/HW_EVIDENCE_INVENTORY_20261216.md 的 XSim 3|
|79／12/02|若將 UPS 模型根因當作已量到同次實板每份的實際遺失位置，缺板上 DAC 對照。|丁|D2 S5 只到狀態與接收時戳，分析的 first_latching_predicate＝UNKNOWN。|
|79、82／12/07|P3PDUA S5 64/64，63 間隔全 123,776、lost 0，DONE32 0→64、5.256 s。適用此波形。|甲|G01/S5/p3_run/P3_SESSION_RECEIPT.json、FG products/INPUTS.tsv|
|81／09 月|15,472×8＝123,776 clocks，固定同步周期下 frame terminal 晚 8 clocks。|甲|B/research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/{REPORT.md L113,frame_contract_ifs/REPORT.md L112}，RTL fixture|
|85–87／12/03|三個 RDGUI burst，burst 3 的 16 窗中 w3、5、6、7 對 w1 反號，乘 −1 使 +248.19→0 Hz；w2、3、4、7、15 格內反相，EVM 114.06–115.53%，整窗約 4.85%。另 A1、burst 1 亦有。|甲|p3pd_boot_variation_001/{REPORT.md,RDGUI_WINDOWS.tsv,SYMBOLS.tsv,COMPARISON.png}|
|89／12/03–04|Q8 2048、2049、2176 原為 −2048、−2047、−1920，修正均 +2047；弱訊號閉迴路 0/16→16/16。P3PDUA WNS/WHS +0.004/+0.009 ns。|甲|p3pduA_agc_fix_001/{UNIT.json,CLOSED_MODEL.json,REPORT.md L11–12、35}；除法器模擬與 Python 回授分列，時序屬父版。|
|89、95／12/07|四 boot 166 段，2,432 展示＋272 資格＝2,704 唯一 raw，兩類反相各 0/2,704。未配對的 16＋14 不在分母。|甲|demo_onboard_20261207_v23/{DAY_SUMMARY.json,REPORT.md L32}、demo_onboard_20261207_v22/products.json|
|92–93／demo-results，12/07|4.900 GHz，HTTP JPEG＋frame101。每長場目標 30。以下依 JPEG/RD、暖態平均/p95/最大 s、>2 s、fps 排列，暖態自第 2→3 張。|甲|同上 v23 REPORT L3–12，以下各場 TDM_RECEIPT.json、PUBLICATIONS.json|
|V2／12/07|24/24；4.717/5.175/5.665；22/22；0.212，到時。|甲|tdm2_30_20261207_180847|
|V2.1／12/07|30/30；3.397/3.709/3.968；28/28；0.294。|甲|tdm21_20261207_202542|
|V2.2／12/07|30/30；2.085/2.301/2.783；17/28；0.480。|甲|tdm22_20261207_214051|
|V2.3、99／12/07|30/30；1.823/2.053/2.197；4/28；0.549（約 0.55）。零 PARTIAL。loopback 另 84 間隔、1.718 s。|甲|tdm23_20261207_230824、demo_prep_002d/PERFORMANCE.json|
|95–97／12/07|11 啟動含 1 授權前逾時及 1 RF 故障。128 JPEG CRC 過、152 RD 原始峰皆 0 Hz。彙整逐 byte 96＋30＝126，另短場 2 張 SHA 相同。離線重繪 V2 事件 48/48。|甲|v23 DAY_SUMMARY.json all_day、v22/products.json（同上完整目錄）、tdm23_20261207_230634/events/、demo_onboard_20261207/{dashboard_capture.json,dashboard_c.png}|
|99、107、206／12/07–15|若主張每段處理期間類比射頻都已直接量到閒置，無逐段射頻包絡佐證。數位重播與主機交接時間可分列。|丁|analysis_20261209_a_timing_001/REPORT.md L78，V06 的使用量及 DONE32|

### 1.5　手機 V3 與 A2（6:101–124）

|行號／表／日期|論文數字及核對|類|來源|
|---|---|---|---|
|101、108／v3-results，12/08|同 P3PDUA、frame101、手機 HTTPS。180＋120＝300 s；160×90、1 TB、1:1，165 JPEG／160 RD／5 降級，暖態 n＝163，1.781/2.110 s。|甲|G05、V05/{TIMING.json,authorizations/}、D/CURRENT_STATUS.md、D/DECISIONS.md L106–116|
|103／12/08|165 張 ingress→發布平均/p95 3.946/4.588 s，各段 1.334、0.396、1.250、0.286、0.344、0.337 s，等待約 65.5%、預留至擷取約 7.2%。逐段取整相加差 1 ms。|甲|B/results/analysis_20261208_001/{LATENCY.json,REPORT.md §2}，不含曝光與繪出。|
|103／12/09|Host 週期 0.5、1.0、1.5 s。0.5 的 p95 2.558 s 高於 2.389；1.0、1.5 合格，1.0 年齡較低。|甲|demo_day_freshness_001/{MEASUREMENTS.json,REPORT.md L8–18}，掃描 N＝1，操作卡 N＝2。|
|105、108／12/09 A|約 300 s、160×90、1 TB，每兩張排一次 SENSE。108/145/0；全場間隔平均/p95/max＝1.972/3.086/16.982 s，年齡 3.461/4.724。|甲|G06/SUMMARY.md、V06/{TIMING.json,PUBLICATIONS.json}，全場 107 間隔。|
|105／12/09 A|首 COMM 前 77 SENSE 正確。文稱手機約 84 s 才送圖，若起點為 usage.started_ns，首 ingress 是 80.022 s，首 COMM 擷取結束 86.738 s、發布 88.321 s。若用 Host started_ns，首 ingress 為 112.730 s。|乙|V06/TDM_RECEIPT.json 的兩個 started_ns，ingress/RECEIPT.json 首事件 3540275883386029 ns，RF_RESERVATIONS.tsv 第 78 筆、PUBLICATIONS.json。未見手機送出時戳。|
|105、108／12/09 B|約 300 s，224×126，面積 1.96 倍，排程 1:2。103/57/2；全場間隔 2.821/3.724/10.162 s，年齡 5.420/6.651；比 A 多 0.849、1.959 s（約 0.85、1.96），跨 boot。|甲|G07/SUMMARY.md、V07/TIMING.json，102 間隔。|
|105、108／12/09 B|正文及表列每張 2 TB。設定 jpeg_tbs＝2，但 101 張各 2 TB，frame 209、211 各 1 TB。共 204 個 CRC 判定，非 206。|乙|V07/TDM_CONFIG.json camera_profile；events/{0203,0205}.json 的 chunks＝1，全部 COMM 中 101 ASSEMBLING＋103 FRAME_COMPLETE。|
|107／12/09 A|253 trigger、2,536 grids，重播等效 1.277246/300 s＝0.42575%（0.426%）。107 間隔的 COMM 產品/native、SENSE RD/native 31.8/21.8/18.3/15.1%，MATLAB 約 149 ms、證據約 215 ms。|甲|analysis_20261209_a_timing_001/{REPORT.md L10–24、69–78,statistics.json}、V06。等效數位時數。|
|107／12/09 A|54 段無 SENSE 平均 1.216 s、52 段一次 2.469 s、第 74 段 ID 140→141 夾 15 次，16.982 s，ingress 差 17.969 s，合計 107。|甲|同上 L24、V06/{PUBLICATIONS.json,events/,ingress/RECEIPT.json}|
|112／12/09–10|A2 預期時刻 ±32 ticks、K＝2、失鎖回搜尋，保守尾窗。130 RTL 例，121 不變、9 省尾，額外窗 0，1,039 窗匹配。上電 OFF，先 gate 後開追蹤讀回。|甲|rx_tracking_design_001/PLAN.md、rx_tracking_a2_impl_001/{CHECKPOINT1_REVISED.json,edges_130/RECEIPT.json,iq_130/RECEIPT.json}、G10、14、18、19 的 A2_TRACK_OFF_pre.json、A2_TRACK_ON_set.json|
|115／12/10|G10 24.19 dB、K＝2，852.7595 s 儀表板停止。318×16 全完整，4,770/4,770 間隔 123,776，斷序、降級、miss、loss 皆 0。313 JPEG、318 RD，間隔 2.139/2.675、年齡 3.721 s。|甲|V13、G10/{SUMMARY.md,A2_JUDGE.json,A2_TRACK_ON_post.json}|
|115／12/10|預定 ≥300 連續 SENSE、0 DEGRADED/PARTIAL/FAULT、≥4,500 同間隔均達到，A2_ON PASS。對照 12/08 6/226 僅 V01＋05。|甲|rx_tracking_design_001/PLAN.md L82–83、G10/A2_JUDGE.json sessions.on、B/results/analysis_20261208_001/DEGRADED.json|
|118–119／a2-ota，12/14|直立、每場 120×64。下列四格依序為完整 burst、未開窗數（比例）、缺 IQ 窗/受影響 burst。|甲|C14＝lab_20261214_analysis_001/，REPORT.md §4、WINDOW_CENSUS_P3PDUA.json、A2_JUDGE_{off,walk,r3}.json|
|G13 qmc1、qmc1_r2|98、6 (0.08%)、116/19；101、8 (0.10%)、105/13。|甲|C14，V27、29|
|G13 fan_off、fan_off_r2|88、15 (0.20%)、129/23；92、101 (1.32%)、93/17。|甲|C14，V31、34|
|G13 四場合計|379/480＝79.0%，130/30,720＝0.42%，443/72，72/480＝15%。各場 ±32 tick 與缺 IQ burst 數相等。去掉 101 窗那場為 29/23,040＝0.13%，大量未開集中 5 burst。|甲|C14 REPORT L59–74|
|G14 off、walk、off_r3|113、13 (0.17%)、0/0；116、4 (0.05%)、0/0；116、5 (0.07%)、0/0。合計 345/360＝95.8%，22/23,040＝0.10%，缺 IQ 0。|甲|C14，V37、38、40|
|118／12/14 r2|兩語均稱第一個 burst 就故障。收據為已完成 7 個 SENSE、448 格，trigger_tx_calls＝8、bursts_finished＝7，第 8 個才 DRAIN FAULT。保留排除及另場 r3。|乙|V39/p3_run/P3_SESSION_RECEIPT.json、PUBLICATIONS.json（7 SENSE＋7 CAMERA）。C14 L74 提醒最後 windows_seen 為殘值。|
|118／12/14 r2|READY 後 25.36 ms 對韌體 25 ms 是日誌說法。原生 stats.upload_ms＝25.351769，欄位未直接標成 READY 至上傳起點。|丙|D/LAB_20261214_SUMMARY.md L95、D/DECISIONS.md L240、V39 原生收據。未以相似數字推同一計時端點。|
|122／12/15|兩場各 300 s。G18 5,312/5,312；G19 7,546/7,552，未開 6，5 burst，miss 增 6、loss 0，缺口各 2 槽。已開 SENSE 與 COMM 均無缺 IQ。m1 7,232 全開，7 burst 缺 44。|甲|V47–49；lab_20261215_analysis_001/DEMO_SUMMARY.json、lab_20261215_a2_analysis_001/RADIO.json、lab_20261215_a2_boot2_analysis_001/{RADIO3.json,SENSE_GAPS.json}、G19/A2_TRACK_ON_post.json|
|124、211／12/14–15|3 boot、3 感測＋2 展示。已開 23,018＋5,312＋7,546＝35,876，缺 IQ 0；未開 22＋6＝28。比較的 P3PDUA 各場仍有缺 IQ。|甲|G14、18、19 與上列 C14、V47–49；僅所列五場，不納 r2、後續彩排或跨開機因果。|

### 1.6　合成座標與實測感測回放（6:127–162）

|行號／表／日期|主張及結果|類|收據|
|---|---|---|---|
|127／11/18†|兩份封存 TX，正確配對無加噪 NRMSE 0.04994%（約 0.050%），錯配 94.003%。兩個定符號窗命中。992 共同 RE、2,192/2,448 ticks 拒均勻 FFT。|甲|data_aided_cfr_002/{RECEIPT.json,QA.json}、data_aided_rd_001/QA.json L672–680。合成，新增 CRC 判定 0。|
|130–132／11/19†|32 點、1 ms、孔徑 31 ms、31.25 Hz/bin，125 Hz＝4 格，延遲 7 命中。|甲|rd_mainline_mount_001/synthetic/{QA.json,WINDOW_1.json}、H/tests/test_sensing.py L8–30。與上列不同 fixture。|
|130／11 月|缺 ticks、序號跳號、相位 epoch 改變應拒絕。有測試定義及驗證文字，未定位該 32 點案例逐項通過的原始 log。|丙|D/SENSING_QUALIFICATION.md L31、H/tests/test_sensing.py；streaming_doppler_window_001/RECEIPT.json 為另一滑窗驗收。|
|135／12/02|D2 S4 16 格、symbol 2 的 580 點，Hann 稀疏 1,740 IFFT＋慢時間 Hann，無去雜波或相位校正。123,776 ticks，PRF 1,985.52 Hz、124.095 Hz/bin。峰 0 Hz、bin 4，跨度 0.008572 rad（0.0086）。|甲|p3pd_s5_analysis_001/ANALYSIS.json 的 method、maps.S4，D2 S4|
|137–139／12/02|D1 14/16，跨度 0.03233 rad。缺格填零與連續前 9 槽 Doppler PSLR 12.4504、30.7671 dB（12.5、30.8），差 18.3；定相量遮罩差 19.1。D2 S4、D1 S4、D2 S5 前 26 的峰分別 4、7、3。未校原點。|甲|p3pd_s4_rd_001/RD.json L224–333、p3pd_s5_analysis_001/ANALYSIS.json maps。AGC 修正前，無逐窗極性驗收。|
|135、139／12/02|「第一張」可定位到所列序列；若主張跨全部歷史首次，未找到窮盡性排序證據。|丁|上述兩份離線分析只涵蓋指定 run。|
|142／12/07|656×97,440 B＝592 SENSE（34 burst）＋64 COMM（32 burst）。G01 S4/S5＝16/64，G04 短/長 2/30 組。無失、間隔全 123,776。兩路 Hann＋Hamming，單位峰 0 dB，不移峰。DMRS 32/32 逐 byte，1,748 個 DFT 檢查誤差 <1.6×10⁻¹⁴。|甲|FG REVIEW.json、products/{INPUTS.tsv,DMRS_BASELINE.tsv}、REPORT.md L5–21|
|144–151／fullgrid-results，12/07|34/34 同 range bin、0 Hz。下四列為 bin、range 底、PSLR、直達 Doppler 底、遠端背景，單位 dB，DMRS→full-grid。|甲|FG products/{SUMMARY.json,SENSE.tsv}、REPORT.md L29–45|
|G01 S4|7；−54.39→−71.08；1.25→29.88；−49.09→−53.92；−67.55→−83.67。|甲|FG S4|
|G01 S5|6；−54.95→−71.64；1.25→35.32；−59.81→−64.70；−74.71→−90.79。64 窗圖取第 6 格。|甲|FG S5、products/01_s5_aperture_inputs.tsv|
|G04 短|7；−53.97→−70.40；1.24→32.46；−58.27→−58.62；−66.95→−82.83。|甲|FG 短場|
|G04 長|1–8；−54.25→−70.75；1.24→32.21；−58.40→−58.70；−67.38→−83.16。|甲|FG 長場|
|逐對長場|逐 burst 差值中位 16.55、30.97、0.04、15.86 dB。直達 −2.06 至 +3.67，獨立噪聲推算 16.14 dB。梳峰 ±290、低約 1.25、兩路主峰最大差 0.023 dB。|甲|FG REPORT L41–45、products/02_sense_gain_inputs.tsv|
|154–162／12/07|32/32 COMM w0、w1 同峰；full-grid 相位差中位/最大 0.019°/0.066°，w0 EVM 6.77%。對前 SENSE w15 偏 −6 至 +5。長場首個同峰、最大偏移例為 burst 18、14。|甲|FG products/{COMM.tsv,03_comm_vs_sense_inputs.tsv,05_comm_profiles_inputs.tsv}、REPORT L49–86|
|156–160／12/07|長場 30 組 60 窗，29 間隔 1.656–2.675 s，中位 1.793，覆蓋約 0.0564%。2/16/64 槽格距 992.761/124.1/31.024 Hz，不能合併當連續孔徑。|甲|FG products/{COMM_TIMING.tsv,04_comm_clock_inputs.tsv}，首末 53.584 s，按 tick 換算。|

### 1.7　OTA 目標（6:165–193）

O10＝ota_boot02_rd2_20261210_001，Q14＝P3PDUA_20261214_QMC01_fan_gear_compare_60hz。兩側頻率一律先負後正。dB 差採來源表箭頭，後者減前者。

|行號／日期|數字及驗收範圍|類|來源|
|---|---|---|---|
|165／12/10、14|完整 64 窗、直達 tap 相對靜態功率 dBc，95% 區間。走動、遮擋及 A2 走動 1,000 次，風扇檔位 2,000 次，重抽單位是 burst。|甲|O10/{walk,fan_block}/ANALYSIS.json、P3PDUA_A2_20261214_OTA01_walk_rd2/ANALYSIS.json、Q14/analysis.json|
|168、213／12/10–11|2 m 延長線下 1.56、0.5 m 各首 burst 零窗，直連 13 cm 可收。20 log₁₀(50/13)＝11.70 dB 理論差。OTA 對線纜低 13.9–14.1 dB（前一分析），增益需求 39–45 倍，入口 126–144 對失效 90–100 codes，餘裕 2.0–4.1 dB 為估算。|甲|V14–16、G09/GEOMETRY_NOTE.md、ota_next_20261210_001/REPORT.md L12、186、198、agc_gain_survey_20261211_001/REPORT.md L68–70（該版範圍 13.8–14.2）|
|168／12/10|書使位準較 OFF 弱約 2.1 dB，未開窗率 5.2%，文件稱約 2.5 倍。需具名對照，V24 對 V21（4 檔未擋）是 396/132＝3.00 倍；文中另有相對風扇 ON 的 tap 差 1.7 dB。|甲|ota_next_20261210_001/REPORT.md L112–129、198，O10 REPORT L165；V21、24 的 p3_run/Burst_*/WINDOWS.json|
|168／12/10|若 2.5 倍是特定同條件配對，未見指名分母。現有報告寫相對其他場。|丙|ota_next_20261210_001/REPORT.md L129|
|168／12/10|正文稱 36–48% burst 缺 1–3 窗。V17、19、20、21、23、24 各 120 筆，逐場 stamp 少 1–3 為 38、39、35、39、26、31（21.67–32.50%），raw 少 1–3 為 34、39、34、37、27、25（20.83–32.50%）。全降級 51、59、50、60、43、57（35.83–50.00%）。|乙|六場各 p3_run/Burst_*/WINDOWS.json，以 64 減 stamp_count 或 raw_count；O10 REPORT L56 概括 PARTIAL，L193 則沿用正文說法。ota_next_20261210_001/REPORT.md L112–117 另列缺 1–3 窗數。|
|170／12/14|QMC ×1→×2→×1，+5.97 對理論 6.02 dB，兩 ×1 漂移 0.017；前兩 SNR 16.8/16.6 dB；×2、30 cm 加 2 m 線首 burst 零窗。|甲|V27–30、P3PDUA_20261214_QMC01_qmc_judge.json、D/LAB_20261214_SUMMARY.md §3|
|173–175／12/10|OFF、WALK、OFF_b 完整 69、61、70。直達 ±31 Hz 相對 OFF +10.7 [4.6,13.6]、+10.5 [4.8,13.5]，相對 OFF_b +9.6、+10.2。OFF→OFF_b +1.1/+0.4，前→後半 +0.4/+1.3，區間含零。全 range +2.9/+2.8。早場 26 完整後停，837.6 Hz 雜散。|甲|V17–20，O10/REPORT.md L40–46、66–86、160，walk/{ANALYSIS.json,nonzero_doppler_rd2.png}|
|177、179／12/10|矩形 ±62 Hz +4.6/+4.5；Hann −0.4/−0.3，±31 +7.3/+7.2。扣相位加中位數 −1.4/−0.9，單扣相位約少 7，扣幅取平均 +22.4/+22.3，抖動約 0.05 dB rms。|甲|O10/walk/ANALYSIS.json、O10/REPORT.md L86–118|
|177／12/10|13 cm 與 1.2–1.5 m，近中垂線估雙站角約 5–6°；0.95 m/s/bin 對應約 1 m/s 量級。|甲|G09/GEOMETRY_NOTE.md、6:29 的參數推導，無獨立速度真值。|
|181／12/14|一名走動者，±31/62 Hz 四格合計 +8.9 [7.3,10.4]，靜對照 +0.8 [−0.3,1.7]，12/10 同法 +8.4。|甲|V37、38、40，P3PDUA_A2_20261214_OTA01_walk_rd2/ANALYSIS.json、C14 REPORT §4、O10 REPORT L70|
|184–187／fan-block，12/10|4 檔 15 cm，±155/186 Hz 四格，逐槽扣幅、Hann、中位數。關前後 −0.6 [−2.6,2.6]；走動前後靜止 +0.5 [−0.9,2.0]；關→開 +8.6 [7.3,10.3]；關→書 +9.4 [8.1,11.0]。|甲|O10/fan_block/ANALYSIS.json、O10/REPORT.md L130–137，V21、23、24、26|
|同表續|關→鍋 +1.5 [−0.7,3.1]；開→書 +0.8 [−0.2,1.8]；開→鍋 −7.2 [−9.1,−6.1]；全 range 變幅 ≤0.1 dB。書使靜態 tap 低 1.7，原法譜線低 2–3 dB。|甲|同上及 O10/REPORT.md L160–165|
|187／12/10|鍋截前 71、完整 35，變點 72、p＝0.002，全場 48 完整時 +1.2。每遮擋一個有效主場，當天無 RPM。|甲|O10/fan_block_uncut/ANALYSIS.json、REPORT L138、179；G09/GEOMETRY_NOTE.md|
|190–191／fan-gear，12/14|直立 ×1，關 62.0 [57.9,316.9] Hz；1 檔 88.3 [85.0,90.9] 對錄音 89.4，差 −1.1 Hz。|甲|Q14/{comparison.tsv,analysis.json}，OFF、ON_G1|
|同表續|4 檔 164.8 [163.0,167.0] 對 164.8，未取整差 −0.02 Hz；重複 166.9 [162.7,170.0]，無錄音。|甲|Q14/comparison.tsv，ON_G4、ON_G4_b|
|193／12/14|1 檔由 100–400 改為 60–400 Hz 才相符，原 124.1 對 214.6；音頻高 8.6 dB 對門檻 8，倍頻不穩。關仍有峰。|甲|P3PDUA_20261214_QMC01_fan_gear_compare/comparison.tsv、Q14/analysis.json、D/LAB_20261214_SUMMARY.md §4。頻帶為事後選擇。|
|193／12/14|1 檔在 93 Hz、4 檔在 155 Hz 各約高 5 dB。此近似幅度取自日誌，comparison.tsv 未列此比值。|丙|D/LAB_20261214_SUMMARY.md L56、Q14/profiles.png|

### 1.8　OTA 展示、計時與已知限制（6:196–221）

下表發布間隔與年齡皆為平均/p95，單位秒。V41、47、48、49 依 PUBLICATIONS.json 中 COMM COMPLETE 的相鄰 published_ns 差與 TIMING.json 的 jpeg_ingress_to_publication_s 核對。p95 以排序後第 0.95(n−1) 處做線性內插。未開／缺 IQ 只列 SENSE。A15＝lab_20261215_a2_boot2_analysis_001。採 D/DECISIONS.md L281 所指勘誤。

|行號／日期|主張及核對|類|來源|
|---|---|---|---|
|196／12/14|64 窗、每 JPEG 1 TB。原政策第一個 COMM 即 CRC 敗停場，JPEG 0。新 OTA demo 單筆 DEGRADED、CRC_GAP_HOLD、連 5 停；線纜維持首敗停。|甲|V36/events/0004.json、ota_crc_policy_001/{REPORT.md,shim_001/consecutive/TDM_RECEIPT.json}。五連敗只有離線驗收。|
|198–199／ota-demo，12/14 02|300 s，JPEG/RD 101/103，CRC 0/101，降級 43，477 (6.60%)/64；2.87/4.90、4.06/4.89。暖 99 與全 100 間隔取兩位相同。|甲|V41、G12/SUMMARY.md、C14/WINDOW_CENSUS_P3PDUA.json|
|198／同場|未開 30（22 有圖、8 無圖）、僅缺 IQ 2、COMM 部分 8、空 3。缺 IQ 的 9 個中 7 也有未開，不能再加 9。網格低 5–6 dB。|甲|C14/REPORT.md §1、D/LAB_20261214_SUMMARY.md §11、V41/events/|
|198／12/15|BOOT01 前 9 個 RF 事件 7 空、後續 DRAIN FAULT，位準低 5–8 dB。02、03 未到 gate。04 gate 過、首次展示未授權，另開 m1，記錄器手動。|甲|V45、46、47；G17/SUMMARY.md、D/LAB_20261215_SUMMARY.md §3、D/DECISIONS.md L244–246|
|198–199／12/15 m1|300 s，110/106，CRC 0/110，降級 7，0/44；2.61/3.35、4.19/5.30。|甲|V47、lab_20261215_analysis_001/{DEMO_SUMMARY.json,REPORT.md}|
|199–201／12/15 A2 01|300 s，83/83，CRC 0/83，降級 0，0/0；3.51/4.15、5.45/6.25。年齡均值 5.454951649 直接取兩位為 5.45。|甲|V48/TIMING.json、lab_20261215_a2_analysis_001/{RADIO.json,TIMING.json}|
|199–201／12/15 A2 02|300 s，115/118，CRC 1/116，降級 6，6/0；2.52/3.11、4.04/4.82。原 p95 3.114952733，直接取兩位為 3.11。|甲|V49、A15/{RADIO3.json,TIMING3.json,DEGRADED.json}|
|201／12/15 A2 02|5 個 SENSE 仍產圖，共 6 未開；1 COMM 為 burst 209、事件 210，未發壞 TB，保留前張、後續正常至到時。干擾共現，未證因果。|甲|V49/events/0210.json、A15/{DEGRADED.json,SENSE_GAPS.json}、D/LAB_20261215_SUMMARY.md §9|
|203–204／12/15|A2 02 一般 113 間隔平均 2.49617，跨 CRC 5.72451，全 114 平均 2.524488。V48、49 相同 build 3d62e2d0…、keep 1000，m1 為 bd456585…、keep 8。錄影狀態依操作者。|甲|A15/TIMING3.json 的 ms.interval、gaps、all_intervals；V48、49 的 TDM_CONFIG.json；D/LAB_20261215_SUMMARY.md §8.6、§9|
|203／12/15|native 前 fsync 中位 m1/01/02＝23.4/136.5/24.8 ms，整機 NVMe busy 9.0/95.9/35.8%。01 多 0.898 s，其中約 0.879 s（約 98%）同步覆蓋。|甲|A15/TIMING3.json、D/LAB_20261215_SUMMARY.md §8.6、§9。無逐程序因果。|
|206／12/10、14、15|m1、A2 02 約 2.5–2.6 s，線纜 2.14。12/14 cycle 2,567.44 對 2,145.31 ms，差約 0.42 s。JPEG 間隔 2.87−2.14＝0.73 s，與 cycle 分開。|甲|C14/{CYCLE_WALL_TIME.json,REPORT.md L101–117}、V13、41、47、49|
|211／12/07|BOOT03 首 SENSE 16 stamps、sent 14。|甲|demo_onboard_20261207_v22/{drain.json,fault_slots.tsv}、ila_demod_busy_plan_001/PLAN.md L5|
|211／12/08|檔案場＋末場共 226 SENSE，6 降級，皆有 16 stamps；少 20/3,616 IQ。COMM 0/225。短 32 ticks＝130.21 ns，規則命中 20/20、誤報 0，完整 220。|甲|V01、05、B/results/analysis_20261208_001/{DEGRADED.json,REPORT.md L3–36}，缺位為封包對時推定，無 IQ 內嵌 seq。|
|211／12/08|正常 ILA marker 1,024→124,800，差 123,776；提早 32 拍仍 PROCESS，124,793 即前 7 拍回 IDLE。沒捕到丟窗瞬間。|甲|B/results/analysis_20261208_001/ILA.json、G05/P3PDUA_20261208_BOOT01_ILA_S4_05/{CALIBRATION.json,s4_normal/CAPTURE.csv}|
|213、215、221／12/07–15|感測零窗故障例，展示政策另計；不同 burst 原點不固定。未做絕對距離校正。|甲|V14、15、25、30；FG products/COMM.tsv、§1.6。|
|217、219／截止 12/15|19 次全過、2 次未入關。新政策單筆容錯 1，五連敗停場及寫入故障未見實板驗收；線纜 V3 有 1 次續期、1 次拒絕。OTA 續期當時尚未驗證。|甲|G01–19、V49、V05/authorizations/{renew_1,accepted_1,declined_2}.json。後續更新見 §2，未測不等於功能失敗。|

**表 ota-timing 逐格核對（12/15，ms）**　來源為 A15/TIMING3.json、D/LAB_20261215_SUMMARY.md §8.6、§9。每列皆為甲。前九列為互斥階段，最後兩列另拆總時間。

|互斥階段或總時間拆分|m1（109）|A2 01（82）|A2 02（一般 113）|
|---|---:|---:|---:|
|SENSE native|841.2|1,104.9|723.8|
|RD 驗證、計算、存檔準備|477.7|537.0|528.4|
|地圖同步|113.9|144.5|105.5|
|COMM native|373.9|493.4|363.9|
|解碼 slot|108.1|166.2|104.7|
|解碼等待、驗證、ACK|220.3|210.6|214.2|
|COMM 核對與持久化|240.5|225.2|227.1|
|兩筆事件與 LATEST|188.2|586.3|178.8|
|其他|49.7|43.6|49.8|
|總計|2,613.5|3,511.7|2,496.2|
|其中同步寫入聯集|1,600.8|2,479.5|1,429.1|
|其餘|1,012.8|1,032.3|1,067.1|

## 2　rev5 截止後新增的實板資料與可對應段落

六次開機皆標為 P3PDUA_A2，K1 對照 `p3_card_a2_ota_20261215_001/put_K1.json`，BOOT SHA-256 `9a90142c7508421fd3fbf2b5a42f2da285143cf96422ce1e0c4b382a0fdd9334`。OTA 為雙 VERT2450 約 13 cm 水平平行。共用來源為 D/LAB_20261216_SUMMARY.md §§1–4、D/LAB_20261221_SUMMARY.md §§1–6、D/EXPERIMENT_INDEX.md L4007–4015、4076–4091。表內品質欄依次為線纜 gate SNR dB／最大 EVM %／最大相位差 °，均取 w1–15。

|場次|品質|實際結果|適合章節與直接來源|
|---|---|---|---|
|12/16 G20 01|12.50／29.37／1.12|16/16 配對仍 FAIL，SNR、EVM 超標。停止，沒有 OTA 展示。至下次開機相隔 10 分 18 秒，只是冷卻上界。|§6.3、6.12 冷開機。G20/BOOT_GATE/BOOT_GATE.json、SUMMARY.md、日誌 §2|
|12/16 G21 02|無判決|S4 authorization declined，PROCEDURE_STOP，無 S4 RF。「tes」僅口述。與續期答 no 分開。|§6.3 分母。G21/BOOT_GATE/{AUTH_DECLINED.json,BOOT_GATE.json}，control.pcap 只 24 B|
|12/16 G22 03，V50|25.48／6.18／0.21|22:02:27–22:12:27，300＋300 s，首次 OTA yes 生效，SECONDS_LIMIT。239 JPEG、240 RD、CRC 0/239、降級 2/479。SENSE 16、110 各 63/64，已開缺 IQ 0。|§6.8.3、6.11、6.12、§7.2。G22/SUMMARY.md、V50/TDM_RECEIPT.json、events/、authorizations/|
|12/21 G23 01，V51 嚴格|26.52／5.76／0.37|19:06–19:11，明確 no，300 s 到時。111 JPEG、118 RD。CRC 1/112（burst 108），最大連 1。降級 21/234，16 SENSE 未開 164 窗，另 4 部分 COMM＋1 CRC。|§6.11、6.12 續期／單筆失敗，§7.2。G23/SUMMARY.md、V51/authorizations/declined_1.json、events/|
|12/21 G24 02，V52 延後|25.63／6.37／0.34|19:22:32–19:22:49，約 17.5 s，17 SENSE、1,088 grids、17 RD，16 CAMERA HOLD，accepted 0，無 COMM、JPEG，CRC 不適用。dashboard STOP，未入 A/B。手機沒連上為回報，原因不明。|§6.11 停止與 §6.12 邊界。V52/ingress/RECEIPT.json、STOP_REQUEST.json、TDM_RECEIPT.json、DURABILITY.json，G24/SUMMARY.md|
|12/21 G25 03，V53 延後|28.59／4.29／0.22|19:28–19:33，明確 no，300 s 到時。182 JPEG、189 RD。CRC 4/186（39、231、341、349），最大連 1。降級 42/376，37 SENSE 未開 65 窗，另 1 部分 COMM＋4 CRC。|§6.8.3、6.11、6.12、§7.2。G25/SUMMARY.md、V53/authorizations/declined_1.json、events/、DURABILITY.json|

|核對事項|數據及適用界線|直接來源|
|---|---|---|
|12/16 續期|renew_1 的 confirmed_ns 至 accepted_1 的 accepted_ns 差 53.110 ms，原期限加 300 s，最終 EXPIRED。日誌的 22:06:43.008→43.337 為約 329 ms，不能拿這對牆鐘事件代替 53 ms 確認時間。第二次提示後沒有 declined_2 或第二張 grant，期滿只證明未再次延長。|V50/authorizations/{renew_1,accepted_1}.json、LEASE.json、HOST_TIMES.jsonl，日誌 §4|
|12/21 拒絕|01、03 各只留 initial、declined_1，decision＝no、number＝1，previous_deadline_ns 等於原期限；無 renew 或 accepted。提示後約 4.2、37.5 s 答覆。終態 EXPIRED，中間 DECLINED 依寫入紀錄推得。僅證首次提示拒絕。|V51、53 的 authorizations/、LEASE.json、HOST_TIMES.jsonl、USAGE.json；日誌 §4|
|12/21 STOP|02 的 Host 終因 DASHBOARD_STOP、native 用量 OPERATOR_STOP，未到期，LEASE 最後為 ACTIVE。STOP_REQUEST.json 在保留同步項，syncfs PASS 0.063 s，保留 9 次、失敗 0、跳過 283。|V52/STOP_REQUEST.json、LEASE.json、TDM_RECEIPT.json、DURABILITY.json|
|A2 TRACK 及窗|V50–53 都有 OFF pre、ON set、ON post，K＝2。miss/loss 增量依序 2/0、63/23、0/0、64/9。逐 SENSE 已開窗缺 IQ 均 0。未開 SENSE 為 2、164、0、65，與 tracker 計數分列。|G22–25/A2_TRACK_{OFF_pre,ON_set,ON_post}.json；V50–53 的 events 中 window_census.path 對應 WINDOWS.json。|
|用量|V50 的 SENSE／COMM／grids 為 240／239／15,838，續期後上限 600／600／39,600。V51–53 分別 118／116／7,784、17／0／1,088、189／187／12,470，各上限 300／300／19,800。|各場 USAGE.json，D/LAB_20261216_SUMMARY.md §3、deferred_sync_board_20261221_001/REPORT.md §4.4|
|SENSE 缺窗分布|V51 未開 164/7,552（2.17%），其中 3 burst 占 137 窗。V53 未開 65/12,096（0.54%），37 burst 各缺 1–10 窗。|同報告 §4.5、V51、53 的 events/ 與 WINDOWS.json|
|收尾|四場 RX 關、Serve RESTORED。12/21 03 的 V3 syncfs PASS 0.053 s，保留 16 次含 declined_1，失敗 0、跳過 13,207。另一筆 0.029 s 是後續 wrapper 清理後、寫摘要前，僅終端轉錄（丙）。|G22–25/SUMMARY.md、V53/DURABILITY.json、deferred_sync_board_20261221_001/REPORT.md L179–194|

**§6.11 同步寫入表可增列的數據**　來源為 V50、51、53 的 TIMING.json、G22、23、25 的 SUMMARY.md、deferred_sync_board_20261221_001/{REPORT.md,ANALYSIS.json,runs/{boot1_strict,boot3_deferred}/METRICS.json}。全場間隔含跨 CRC 保留，暖態另去首段。年齡自 Host ingress 算起。

|日期／場次|全場間隔 n、均值/p95 s|暖態 n、均值/p95 s|年齡均值/p95 s|暖態 fsync 聯集 ms/JPEG|整機磁碟忙碌|峰值／上限 MiB|
|---|---|---|---|---:|---:|---|
|12/16 03 嚴格參考|238，2.474/3.120|237，2.477/3.120|3.948/4.734|1,608|56.6%|3,684.6/4,354|
|12/21 01 嚴格|110，2.612/3.418|109，2.612/3.426|4.110/4.939|1,681|56.0%|1,767.7/4,354|
|12/21 03 延後|181，1.608/2.403|180，1.609/2.406|2.536/3.323|476|27.6%|2,873.6/10,789|

12/21 兩長場暖態 fsync 聯集占比 64% 與 30%，取代相機影像 178 與 109 張，retired 各 0。短場 V52 儲存峰值 210.8/10,789 MiB。收尾成功不涵蓋當機或斷電的資料保存（同報告 §§4.2–4.3、6）。

12/21 兩長場上傳週期 1 s、keep 1000、同映像，各 n＝1 個 boot。暖態差 −1.003 s，年齡差 −1.574 s，同步聯集差 −1,205 ms/JPEG。不同開機、時段、gate SNR，OTA 通道未控制。上述為場間差，不能據此歸因延後寫入。12/17 loopback 另見 fsync_eval_20261217_001/REPORT.md，未當作實板重複。§7.2 的「尚待量測」和「續期尚未實板驗證」若延伸截止日，須區分已觀察的路徑與尚未驗收的路徑。

## 3　開機品質門檻統計

### 3.1　正式關卡

**FAIL 比例為 1/24＝4.17%。** 遞迴掃描 R（另查 B/results 無同名檔）。每個實體 session 一列，以日期、映像、完整 boot ID 區分，不能合併同日不同映像的 BOOT01。主分母只收實板 verdict＝PASS 或 FAIL。82 檔扣 57 個 OFFLINE_SHIM，再扣 1 個 PROCEDURE_STOP，得到 24 個品質判定。每筆有 S4 的 gate 所指原生 receipt SHA 皆已核對。結果為觀察比例，不估誤判率。

|範圍|PASS|FAIL|未判定（有檔）|FAIL／有效判定|
|---|---:|---:|---:|---:|
|12/07–15 兩映像|19|0|0|0/19＝0%|
|12/16 A2|1|1|1|1/2＝50%|
|12/21 A2|3|0|0|0/3＝0%|
|整段 P3PDUA|15|0|0|0/15＝0%|
|整段 P3PDUA_A2|8|1|1|1/9＝11.11%|
|整段合計|23|1|1|1/24＝4.17%|

| 日期 | 代號 | image／boot | 配對 | SNR dB | 判定 | 開機目錄（下接 BOOT_GATE/BOOT_GATE.json） | gate SHA 前 12 碼 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 12/07 | G01 | P3PDUA BOOT01 | 16/16 | 28.35 | PASS | `p3_lab_20261207_P3PDUA_boot1` | 41cd7280013f |
| 12/07 | G02 | P3PDUA BOOT02 | 16/16 | 28.70 | PASS | `p3_lab_20261207_P3PDUA_boot2` | f81c36956106 |
| 12/07 | G03 | P3PDUA BOOT03 | 16/16 | 27.13 | PASS | `p3_lab_20261207_P3PDUA_boot3` | 0952900bbf18 |
| 12/07 | G04 | P3PDUA BOOT04 | 16/16 | 23.86 | PASS | `p3_lab_20261207_P3PDUA_boot4` | 0e44e14a065c |
| 12/08 | G05 | P3PDUA BOOT01 | 16/16 | 25.60 | PASS | `p3_lab_20261208_P3PDUA_boot1` | 8a24335aea6b |
| 12/09 | G06 | P3PDUA BOOT01 | 16/16 | 27.69 | PASS | `p3_lab_20261209_P3PDUA_boot1` | 2d30c2a8d427 |
| 12/09 | G07 | P3PDUA BOOT02 | 16/16 | 28.07 | PASS | `p3_lab_20261209_P3PDUA_boot2` | 06d8be62a340 |
| 12/10 | G08 | P3PDUA BOOT01 | 16/16 | 28.63 | PASS | `p3_lab_P3PDUA_20261210_BOOT01` | c348e7b1ebf5 |
| 12/10 | G09 | P3PDUA BOOT02 | 16/16 | 27.31 | PASS | `p3_lab_P3PDUA_20261210_BOOT02` | c509136675a9 |
| 12/10 | G10 | P3PDUA_A2 BOOT01 | 16/16 | 24.19 | PASS | `p3_lab_20261210_P3PDUA_A2_boot1` | a58f3cd7bbf0 |
| 12/14 | G11 | P3PDUA BOOT01 | 16/16 | 26.24 | PASS | `p3_lab_20261214_P3PDUA_boot1` | 1ca7716dbb6b |
| 12/14 | G12 | P3PDUA BOOT02 | 16/16 | 25.12 | PASS | `p3_lab_20261214_P3PDUA_boot2` | 5dabdba2e2d7 |
| 12/14 | G13 | P3PDUA QMC01 | 16/16 | 25.25 | PASS | `p3_lab_P3PDUA_20261214_QMC01` | c6cf31640942 |
| 12/14 | G14 | P3PDUA_A2 OTA01 | 16/16 | 28.46 | PASS | `p3_lab_P3PDUA_A2_20261214_OTA01` | 637c76814e28 |
| 12/15 | G15 | P3PDUA AB01 | 16/16 | 24.59 | PASS | `p3_lab_P3PDUA_20261215_AB01` | 241f5b830b62 |
| 12/15 | G16 | P3PDUA BOOT01 | 16/16 | 26.26 | PASS | `p3_lab_20261215_P3PDUA_boot1` | 09019c7d5eaa |
| 12/15 | G17 | P3PDUA BOOT04 | 16/16 | 28.47 | PASS | `p3_lab_20261215_P3PDUA_boot4` | 72e177ab5f1c |
| 12/15 | G18 | P3PDUA_A2 BOOT01 | 16/16 | 25.16 | PASS | `p3_lab_20261215_P3PDUA_A2_boot1` | 9f23453125ef |
| 12/15 | G19 | P3PDUA_A2 BOOT02 | 16/16 | 24.80 | PASS | `p3_lab_20261215_P3PDUA_A2_boot2` | 4f62677a3bae |
| 12/16 | G20 | P3PDUA_A2 BOOT01 | 16/16 | 12.50 | FAIL | `p3_lab_20261216_P3PDUA_A2_boot1` | b734c6922c0e |
| 12/16 | G21 | P3PDUA_A2 BOOT02 | — | — | PROCEDURE_STOP | `p3_lab_20261216_P3PDUA_A2_boot2` | be6ed6150d8d |
| 12/16 | G22 | P3PDUA_A2 BOOT03 | 16/16 | 25.48 | PASS | `p3_lab_20261216_P3PDUA_A2_boot3` | 52e5d85be4b3 |
| 12/21 | G23 | P3PDUA_A2 BOOT01 | 16/16 | 26.52 | PASS | `p3_lab_20261221_P3PDUA_A2_boot1` | fe7fbcae77fb |
| 12/21 | G24 | P3PDUA_A2 BOOT02 | 16/16 | 25.63 | PASS | `p3_lab_20261221_P3PDUA_A2_boot2` | 9256359d1ba2 |
| 12/21 | G25 | P3PDUA_A2 BOOT03 | 16/16 | 28.59 | PASS | `p3_lab_20261221_P3PDUA_A2_boot3` | 5fa5f03cec61 |

SNR 欄為 steady_snr_median_db，取兩位。P3PDUA 映像 af817d3b…f4cb、A2 9a90142c…9334。G21 映像依 session、K1 與 image 欄，不填未量的 SNR。12/15 的 p3_lab_20261215_P3PDUA_boot{2,3}/SUMMARY.md 分別為 INIT SIGINT 與未取得冷啟動訊息，gate NOT_COMPLETED。12/07 p3_lab_20261207_P3PDUA_boot5/BOOT_NOTES.txt 有另一次準備紀錄，未見 gate。這些目錄均不推作品質 FAIL，也不由資料夾數估算所有實體開機次數。

### 3.2　另列 12/03–04 的歷史回算

| 日期† | BOOT | image | raw／配對 | SNR dB | 回算 | p3pdu_boot_sampling_001 下的檔案 |
| --- | --- | --- | --- | --- | --- | --- |
| 12/03 | 01 | P3PDU | 0／0 | — | FAIL | BOOT01.json |
| 12/03 | 02 | P3PD | 16／16 | 26.75 | PASS | BOOT02.json |
| 12/03 | 03 | P3PDU | 16／16 | 12.31 | FAIL | BOOT03.json |
| 12/03 | 04 | P3PDU | 16／16 | 27.47 | PASS | BOOT04.json |
| 12/03 | 05 | P3PDU | 16／16 | 24.13 | PASS | BOOT05.json |
| 12/04 | 06 | P3PDU | 0／0 | — | FAIL | BOOT06.json |
| 12/04 | 07 | P3PDU | 15／0 | 12.66 | FAIL | BOOT07.json |
| 12/04 | 08 | P3PDU | 16／16 | 25.85 | PASS | BOOT08.json |

† 歷史日期依 BOOTxx.json 引用的 S4 原收據 mtime，session 名整批沿用 20261203。T/table/boot-gate.tex 前八列與 p3pdu_boot_sampling_001/REPORT.md、REVIEW.json 相符。01、06 無窗；06 重試 BOOT06_repeat.json 不增開機。07 的 12.66 取第 2–15 份 raw，無配對。02 的 BOOT02_first_A1.json 與稍後指定 S4 不同。P3PDU 單映像 4/7＝57.14%，加 P3PD 對照為 4/8＝50%，兩者都未存為 BOOT_GATE.json，不合併進正式門檻。

### 3.3　排除的 57 個離線檔

以下 N 依各列清單展開。均為 OFFLINE_SHIM，無新實測 SNR。wrong_image 為測試資料，verdict 只抄檔內值。

| 排除路徑（同接 BOOT_GATE/BOOT_GATE.json） | 目錄尾碼或用途 | 件數 | verdict |
| --- | --- | --- | --- |
| `a2_host_001/ota_dryrun_001/boot_shim` | P3PDUA_A2 | 1 | PASS |
| `a2_host_001/ota_dryrun_001/boot_shim_wrong_image` | P3PDUA | 1 | PASS |
| `a2_host_001/ota_dryrun_002/boot_shim` | P3PDUA_A2 | 1 | PASS |
| `a2_host_001/ota_dryrun_002/boot_shim_wrong_image` | P3PDUA | 1 | PASS |
| `demo_day_shim_20261209_P3PDUA_bootN` | 1、2、5、6、7、8、9、10、11、12、13、14、17、18、19、20、21、22、23、26、28、29、30、31、32、33、34、35、36、37、38、39、40、41 | 34 | PASS |
| `demo_day_shim_20261210_P3PDUA_A2_bootN` | 1、2、3 | 3 | PASS |
| `demo_day_shim_20261210_P3PDUA_bootN` | 1 | 1 | PASS |
| `demo_day_shim_20261211_P3PDUA_bootN` | 1、2 | 2 | PASS |
| `demo_day_shim_20261214_P3PDUA_bootN` | 1、2、3 | 3 | PASS |
| `demo_day_shim_20261215_P3PDUA_A2_bootN` | 1、2、3 | 3 | PASS |
| `demo_day_shim_20261215_P3PDUA_bootN` | 1、2、3、6 | 4 | PASS |
| `demo_day_shim_20261217_P3PDUA_A2_bootN` | 2、3、4 | 3 | PASS |

### 3.4　開機清單身分

本次唯讀重算 R/p3_lab_*/SHA256SUMS.txt 內 17 份清單共 **384/384** 個項目相符。分母按清單列，未去重；未涵蓋所有逐窗原始資料或所有離線分析。無同名清單的開機依個別 gate 與原生收據追查。

|日期|目錄代號或例外|逐份相符項數|
|---|---|---|
|12/09、10|G06、07、10|24、24、24|
|12/14|G11、12|25、25|
|12/15|G16、未進入 02、未進入 03、G17、18、19|25、9、9、22、29、29|
|12/16|G20、21、22|12、12、29|
|12/21|G23、24、25|29、28、29|

## 4　全部實板 V3 場次的 DEGRADED 與 CRC

316 份 TDM_RECEIPT.json 依 mode 排除 OFFLINE_SHIM 252、12/07 實板 V2 系列 11，保留 **53 份 V3**（PHYSICAL_OTA 45、PHYSICAL_CONDUCTED 8）。包括純感測、短場、停止、無輸入及授權未完成。未產生 TDM 收據的開機僅列 §3。gate 或 SUMMARY 的 PHYSICAL_CONDUCTED 描述開機品質測試，場次類別依 TDM_RECEIPT.mode。每列以 TDM_CONFIG.json 的 version＝3、run_id、session_id、boot_gate.path 與 SHA 綁定 G，未依時間相近配對。

|欄位|算法及條件來源|
|---|---|
|日／時間†、gate|TDM3_run_id 數字為 Unix ns，轉臺北月日與時分，代表建立場次，含 RF 前等待。gate SNR 為同 boot 線纜值，非 OTA 即時 SNR。|
|連接／窗|距離單位 cm，窗數取 limits.sensing_copies。延長線約 2 m。「扇」指扇到 RX，其餘數字為天線間距約值。V08–12 依 ota_fan_20261210_001/REPORT.md，V14–26 依 G09/GEOMETRY_NOTE.md，V27–53 依各日 LAB、SWAP.json、SUMMARY.md，V41 依 G12/GEOMETRY_NOTE.md 更正。無 RF 列僅顯示設定。|
|S＋C、降級|依 events/*.json 與 PUBLICATIONS.json 同序 role、state，S＝SENSE、C＝COMM。降級分母為 S＋C，分子為其中 DEGRADED。另列含 CAMERA 的降級／TDM_RECEIPT.events 全數，差額為 CAMERA，未把未發布預留當作事件。無事件為 N/A。|
|CRC 敗／判定|僅 COMM 的 crc 明確為 false 或 true。逐筆核數，有 ota_demo.crc 時再核 failures、decoded。部分接收、空、無 COMM 不增加判定。V36 首敗是 FAULT，算 CRC 敗，未列入降級。|

| 場次 | 12 月日／時間† | gate／dB | 連接、條件／窗 | S＋C | 降級 S＋C | DEGRADED／S+C | DEGRADED／全部事件 | CRC 敗／判定 | JPEG／RD | 終因 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V01 | 08 19:57 | G05／25.60 | 線纜 檔案／16 | 61＋60 | 1＋0 | 1/121 (0.83%) | 1/121 (0.83%) | 0/60 (0.00%) | 60／60 | 到時 |
| V02 | 08 20:03 | G05／25.60 | 線纜 手機配置／16 | 180＋0 | 6＋0 | 6/180 (3.33%) | 6/360 (1.67%) | 0/0 (N/A) | 0／174 | 到時 |
| V03 | 08 20:10 | G05／25.60 | 線纜 手機配置／16 | 11＋7 | 0＋0 | 0/18 (0.00%) | 0/21 (0.00%) | 0/7 (0.00%) | 7／11 | RELEASE 缺檔 |
| V04 | 08 21:55 | G05／25.60 | 線纜 手機配置／16 | 0＋0 | 0＋0 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0／0 | 未授權 |
| V05 | 08 21:58 | G05／25.60 | 線纜 手機配置／16 | 165＋165 | 5＋0 | 5/330 (1.52%) | 5/330 (1.52%) | 0/165 (0.00%) | 165／160 | 到時 |
| V06 | 09 19:15 | G06／27.69 | 線纜 A／16 | 145＋108 | 0＋0 | 0/253 (0.00%) | 0/343 (0.00%) | 0/108 (0.00%) | 108／145 | 到時 |
| V07 | 09 19:26 | G07／28.07 | 線纜 B／16 | 59＋204 | 2＋0 | 2/263 (0.76%) | 2/270 (0.74%) | 0/204 (0.00%) | 103／57 | 到時 |
| V08 | 10 17:49 | G08／28.63 | OTA 扇20–40 關／16 | 120＋0 | 28＋0 | 28/120 (23.33%) | 28/240 (11.67%) | 0/0 (N/A) | 0／106 | 到時 |
| V09 | 10 17:54 | G08／28.63 | OTA 扇20–40 2檔／16 | 120＋0 | 32＋0 | 32/120 (26.67%) | 32/240 (13.33%) | 0/0 (N/A) | 0／97 | 到時 |
| V10 | 10 18:04 | G08／28.63 | OTA 扇20–40 關／16 | 120＋0 | 31＋0 | 31/120 (25.83%) | 31/240 (12.92%) | 0/0 (N/A) | 0／105 | 到時 |
| V11 | 10 18:39 | G08／28.63 | OTA 扇10 4檔／64 | 119＋0 | 45＋0 | 45/119 (37.82%) | 45/238 (18.91%) | 0/0 (N/A) | 0／101 | 到時 |
| V12 | 10 18:44 | G08／28.63 | OTA 扇10 關／64 | 120＋0 | 57＋0 | 57/120 (47.50%) | 57/240 (23.75%) | 0/0 (N/A) | 0／102 | 到時 |
| V13 | 10 18:59 | G10／24.19 | 線纜 A2／16 | 318＋313 | 0＋0 | 0/631 (0.00%) | 0/636 (0.00%) | 0/313 (0.00%) | 313／318 | 儀表板停止 |
| V14 | 10 20:24 | G09／27.31 | 延長156／64 | 0＋0 | 0＋0 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0／0 | 零窗或無 IQ |
| V15 | 10 20:38 | G09／27.31 | 延長50／64 | 0＋0 | 0＋0 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0／0 | 零窗或無 IQ |
| V16 | 10 20:41 | G09／27.31 | 直立13／64 | 18＋0 | 10＋0 | 10/18 (55.56%) | 10/36 (27.78%) | 0/0 (N/A) | 0／16 | 儀表板停止 |
| V17 | 10 20:45 | G09／27.31 | 直立13／64 | 120＋0 | 51＋0 | 51/120 (42.50%) | 51/240 (21.25%) | 0/0 (N/A) | 0／100 | 到時 |
| V18 | 10 20:49 | G09／27.31 | 直立13 走動／64 | 46＋0 | 20＋0 | 20/46 (43.48%) | 20/92 (21.74%) | 0/0 (N/A) | 0／40 | 零窗或無 IQ |
| V19 | 10 20:52 | G09／27.31 | 直立13 走動／64 | 120＋0 | 59＋0 | 59/120 (49.17%) | 59/240 (24.58%) | 0/0 (N/A) | 0／102 | 到時 |
| V20 | 10 20:56 | G09／27.31 | 直立13／64 | 120＋0 | 50＋0 | 50/120 (41.67%) | 50/240 (20.83%) | 0/0 (N/A) | 0／104 | 到時 |
| V21 | 10 21:10 | G09／27.31 | 直立13 扇15 4檔／64 | 120＋0 | 60＋0 | 60/120 (50.00%) | 60/240 (25.00%) | 0/0 (N/A) | 0／96 | 到時 |
| V22 | 10 21:13 | G09／27.31 | 直立13 扇15 關／64 | 0＋0 | 0＋0 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0／0 | CTRL_C |
| V23 | 10 21:15 | G09／27.31 | 直立13 扇15 關／64 | 120＋0 | 43＋0 | 43/120 (35.83%) | 43/240 (17.92%) | 0/0 (N/A) | 0／105 | 到時 |
| V24 | 10 21:28 | G09／27.31 | 直立13 扇15 4檔書／64 | 120＋0 | 57＋0 | 57/120 (47.50%) | 57/240 (23.75%) | 0/0 (N/A) | 0／103 | 到時 |
| V25 | 10 21:31 | G09／27.31 | 直立13 扇15 4檔鍋／64 | 0＋0 | 0＋0 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0／0 | 零窗或無 IQ |
| V26 | 10 21:35 | G09／27.31 | 直立13 扇15 4檔鍋／64 | 89＋0 | 41＋0 | 41/89 (46.07%) | 41/178 (23.03%) | 0/0 (N/A) | 0／79 | 零窗或無 IQ |
| V27 | 14 18:21 | G13／25.25 | 直立13／64 | 120＋0 | 22＋0 | 22/120 (18.33%) | 22/240 (9.17%) | 0/0 (N/A) | 0／101 | 到時 |
| V28 | 14 18:32 | G13／25.25 | 直立13 ×2／64 | 120＋0 | 16＋0 | 16/120 (13.33%) | 16/240 (6.67%) | 0/0 (N/A) | 0／112 | 到時 |
| V29 | 14 18:57 | G13／25.25 | 直立13／64 | 120＋0 | 19＋0 | 19/120 (15.83%) | 19/240 (7.92%) | 0/0 (N/A) | 0／107 | 到時 |
| V30 | 14 19:14 | G13／25.25 | 延長30 ×2／64 | 0＋0 | 0＋0 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0／0 | 零窗或無 IQ |
| V31 | 14 19:22 | G13／25.25 | 直立13 扇15 關／64 | 120＋0 | 32＋0 | 32/120 (26.67%) | 32/240 (13.33%) | 0/0 (N/A) | 0／97 | 到時 |
| V32 | 14 19:26 | G13／25.25 | 直立13 扇15 4檔／64 | 120＋0 | 23＋0 | 23/120 (19.17%) | 23/240 (9.58%) | 0/0 (N/A) | 0／101 | 到時 |
| V33 | 14 19:30 | G13／25.25 | 直立13 扇15 1檔／64 | 120＋0 | 22＋0 | 22/120 (18.33%) | 22/240 (9.17%) | 0/0 (N/A) | 0／103 | 到時 |
| V34 | 14 19:33 | G13／25.25 | 直立13 扇15 關／64 | 120＋0 | 28＋0 | 28/120 (23.33%) | 28/240 (11.67%) | 0/0 (N/A) | 0／103 | 到時 |
| V35 | 14 19:39 | G13／25.25 | 直立13 扇15 4檔／64 | 120＋0 | 25＋0 | 25/120 (20.83%) | 25/240 (10.42%) | 0/0 (N/A) | 0／101 | 到時 |
| V36 | 14 20:20 | G11／26.24 | 直立13 展示／64 | 2＋1 | 2＋0 | 2/3 (66.67%) | 2/4 (50.00%) | 1/1 (100.00%) | 0／1 | CRC FAULT |
| V37 | 14 21:37 | G14／28.46 | 直立13／64 | 120＋0 | 7＋0 | 7/120 (5.83%) | 7/240 (2.92%) | 0/0 (N/A) | 0／120 | 到時 |
| V38 | 14 21:42 | G14／28.46 | 直立13 走動／64 | 120＋0 | 4＋0 | 4/120 (3.33%) | 4/240 (1.67%) | 0/0 (N/A) | 0／120 | 到時 |
| V39 | 14 21:49 | G14／28.46 | 直立13／64 | 7＋0 | 0＋0 | 0/7 (0.00%) | 0/14 (0.00%) | 0/0 (N/A) | 0／7 | DRAIN FAULT |
| V40 | 14 22:19 | G14／28.46 | 直立13／64 | 120＋0 | 4＋0 | 4/120 (3.33%) | 4/240 (1.67%) | 0/0 (N/A) | 0／120 | 到時 |
| V41 | 14 22:40 | G12／25.12 | 水平13 展示／64 | 113＋112 | 32＋11 | 43/225 (19.11%) | 43/226 (19.03%) | 0/101 (0.00%) | 101／103 | 到時 |
| V42 | 15 16:11 | G15／24.59 | 直立13／64 | 120＋0 | 31＋0 | 31/120 (25.83%) | 31/240 (12.92%) | 0/0 (N/A) | 0／91 | 到時 |
| V43 | 15 16:15 | G15／24.59 | 水平13／64 | 120＋0 | 13＋0 | 13/120 (10.83%) | 13/240 (5.42%) | 0/0 (N/A) | 0／107 | 到時 |
| V44 | 15 16:19 | G15／24.59 | 直立13／64 | 119＋0 | 23＋0 | 23/119 (19.33%) | 23/238 (9.66%) | 0/0 (N/A) | 0／102 | 到時 |
| V45 | 15 16:30 | G16／26.26 | 水平13 展示／64 | 5＋4 | 5＋4 | 9/9 (100.00%) | 9/10 (90.00%) | 0/0 (N/A) | 0／2 | DRAIN FAULT |
| V46 | 15 16:56 | G17／28.47 | 水平13 展示／64 | 0＋0 | 0＋0 | 0/0 (N/A) | 0/0 (N/A) | 0/0 (N/A) | 0／0 | 未授權 |
| V47 | 15 17:06 | G17／28.47 | 水平13 m1／64 | 113＋110 | 7＋0 | 7/223 (3.14%) | 7/225 (3.11%) | 0/110 (0.00%) | 110／106 | 到時 |
| V48 | 15 19:58 | G18／25.16 | 水平13 展示／64 | 83＋83 | 0＋0 | 0/166 (0.00%) | 0/166 (0.00%) | 0/83 (0.00%) | 83／83 | 到時 |
| V49 | 15 22:05 | G19／24.80 | 水平13 展示／64 | 118＋116 | 5＋1 | 6/234 (2.56%) | 6/235 (2.55%) | 1/116 (0.86%) | 115／118 | 到時 |
| V50 | 16 22:01 | G22／25.48 | 水平13 展示 嚴格／64 | 240＋239 | 2＋0 | 2/479 (0.42%) | 2/480 (0.42%) | 0/239 (0.00%) | 239／240 | 到時 |
| V51 | 21 19:03 | G23／26.52 | 水平13 展示 嚴格／64 | 118＋116 | 16＋5 | 21/234 (8.97%) | 21/236 (8.90%) | 1/112 (0.89%) | 111／118 | 到時 |
| V52 | 21 19:18 | G24／25.63 | 水平13 延後／64 | 17＋0 | 0＋0 | 0/17 (0.00%) | 0/33 (0.00%) | 0/0 (N/A) | 0／17 | 儀表板停止 |
| V53 | 21 19:28 | G25／28.59 | 水平13 延後／64 | 189＋187 | 37＋5 | 42/376 (11.17%) | 42/377 (11.14%) | 4/186 (2.15%) | 182／189 | 到時 |

### 場次收據索引

各列為 R 下目錄，接 TDM_RECEIPT.json 即主收據，其他檔案同目錄相對展開。日期、時段見上表。

| 場次 | R 下的場次目錄 | TDM_RECEIPT SHA 前 12 碼 |
| --- | --- | --- |
| V01 | `tdm3_20261208_195713` | eb80613fee25 |
| V02 | `tdm3_phone_20261208_200356` | 7804dcc4aaab |
| V03 | `tdm3_phone_20261208_201003` | 621842dfc013 |
| V04 | `tdm3_phone_20261208_215546` | 58b900d2e8f1 |
| V05 | `tdm3_phone_20261208_215813` | 75788d6d48d2 |
| V06 | `tdm3_phone_day_p3_lab_20261209_P3PDUA_boot1_1796814906699787335` | fea02cebb429 |
| V07 | `tdm3_phone_day_p3_lab_20261209_P3PDUA_boot2_1796815572549795194` | 1dae4452707d |
| V08 | `P3PDUA_20261210_BOOT01_fan_off` | 2225fe3c988c |
| V09 | `P3PDUA_20261210_BOOT01_fan_on` | 6924412e724b |
| V10 | `P3PDUA_20261210_BOOT01_fan_off2` | 9875c2e4ddd1 |
| V11 | `P3PDUA_20261210_BOOT01_fan_on_g4_10cm_w64` | a0c5e2fcdfb0 |
| V12 | `P3PDUA_20261210_BOOT01_fan_off_10cm_w64` | ea095906a8d9 |
| V13 | `tdm3_phone_day_p3_lab_20261210_P3PDUA_A2_boot1_1796900310746324879` | b420ff5b20ec |
| V14 | `P3PDUA_20261210_BOOT02_off_w64` | 7d5817be5107 |
| V15 | `P3PDUA_20261210_BOOT02_off_w64_r2` | 01d81446823a |
| V16 | `P3PDUA_20261210_BOOT02_diag_direct_w64` | c4ea06cd609d |
| V17 | `P3PDUA_20261210_BOOT02_off_w64_direct` | 30a860370b8e |
| V18 | `P3PDUA_20261210_BOOT02_walk_w64_direct` | ad4bc50a2246 |
| V19 | `P3PDUA_20261210_BOOT02_walk_w64_direct_r2` | 963465477acb |
| V20 | `P3PDUA_20261210_BOOT02_off_w64_direct_b` | a3cf27bba7a9 |
| V21 | `P3PDUA_20261210_BOOT02_fan_g4_w64` | 73f42cb348d2 |
| V22 | `P3PDUA_20261210_BOOT02_fan_off_w64` | 5d8510f01473 |
| V23 | `P3PDUA_20261210_BOOT02_fan_off_w64_r2` | 289e5768db7c |
| V24 | `P3PDUA_20261210_BOOT02_fan_g4_book_w64` | c1a5013cfb6b |
| V25 | `P3PDUA_20261210_BOOT02_fan_g4_shield_w64` | 85c97c3d6924 |
| V26 | `P3PDUA_20261210_BOOT02_fan_g4_shield_w64_r2` | 5dd37bceaf1e |
| V27 | `P3PDUA_20261214_QMC01_qmc1_w64` | f74bf612553e |
| V28 | `P3PDUA_20261214_QMC01_qmc2_w64` | 64f33626371d |
| V29 | `P3PDUA_20261214_QMC01_qmc1_w64_r2` | 4a3ef9a30679 |
| V30 | `P3PDUA_20261214_QMC01_dist30_qmc2_w64` | d91845079207 |
| V31 | `P3PDUA_20261214_QMC01_fan_off_w64` | 759b1f70f020 |
| V32 | `P3PDUA_20261214_QMC01_fan_on_w64` | 17faa3f15b52 |
| V33 | `P3PDUA_20261214_QMC01_fan_on_g1_w64` | 603493396643 |
| V34 | `P3PDUA_20261214_QMC01_fan_off_w64_r2` | 6474501d0fd3 |
| V35 | `P3PDUA_20261214_QMC01_fan_on_w64_r2` | 3e6b697526e7 |
| V36 | `tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot1_1797250713199324403` | 031ce34f314c |
| V37 | `P3PDUA_A2_20261214_OTA01_a2_off_w64` | b6f51a43f675 |
| V38 | `P3PDUA_A2_20261214_OTA01_a2_walk_w64` | 764898a228aa |
| V39 | `P3PDUA_A2_20261214_OTA01_a2_off_w64_r2` | 3c66b0a83b09 |
| V40 | `P3PDUA_A2_20261214_OTA01_a2_off_w64_r3` | f188bf8ce802 |
| V41 | `tdm3_ota_demo_p3_lab_20261214_P3PDUA_boot2_1797259094404322939` | d680d7567b5f |
| V42 | `P3PDUA_20261215_AB01_ant_v_w64` | 743e124a26ac |
| V43 | `P3PDUA_20261215_AB01_ant_h_w64` | 7e0452d2b11a |
| V44 | `P3PDUA_20261215_AB01_ant_v_w64_r2` | 6133d1b28079 |
| V45 | `tdm3_ota_demo_p3_lab_20261215_P3PDUA_boot1_1797323298518576737` | 32fcaf72976b |
| V46 | `tdm3_ota_demo_p3_lab_20261215_P3PDUA_boot4_1797324927723050989` | 3fc30286e87f |
| V47 | `P3PDUA_20261215_BOOT04_ota_demo_m1` | 63baec73742a |
| V48 | `tdm3_ota_demo_p3_lab_20261215_P3PDUA_A2_boot1_1797335800934605094` | ffee1bb30880 |
| V49 | `tdm3_ota_demo_p3_lab_20261215_P3PDUA_A2_boot2_1797343449987533520` | 54b463a2b85d |
| V50 | `tdm3_ota_demo_p3_lab_20261216_P3PDUA_A2_boot3_1797429635156173760` | df700107da50 |
| V51 | `tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot1_1797850074145473252` | 84c4e38678bf |
| V52 | `tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot2_1797851847051438996` | 2eb740820dd1 |
| V53 | `tdm3_ota_demo_p3_lab_20261221_P3PDUA_A2_boot3_1797852289800172034` | 369bfbf084de |

## 5　八項未完成工作

工時是本次稽核的粗估，假定一人、設備與工具已就緒、已能取得所列檔案，含整理一份可查證的結果，不含排班、環境修復、重新做硬體或等待偶發故障。只整理現有限制一律不需上板。下表區分可估的工作時間與無法保證出現的觀測。未執行任何補測。

### 5.1　感測與展示

|項目|截至 12/21 的證據|rev5 的寫法|若要補足，需上板嗎／粗估|
|---|---|---|---|
|delay 原點校準|12/02 三組峰 4、7、3。12/07 COMM 相對前一 SENSE 為 −6 至 +5 格。見 §1.6 之 p3pd_s4_rd_001/RD.json、p3pd_s5_analysis_001/ANALYSIS.json、FG products/COMM.tsv。沒有同幾何的絕對 τ₀ 或定位誤差收據。|5:21、37，6:139、156、215、221，7:23 及 setup-params 明載原點未校、需要已知靜態參考。2.87 m 是格距。|要取得實體路徑校正值需上板，約 0.5–2 個實驗日。既有峰差不能回填原點。|
|風扇轉速|12/10 無獨立轉速。12/14 Q14/comparison.tsv 雷達／聲音 88.27/89.36、164.77/164.79 Hz。rpm_from_audio 約 1,072、1,978，來源仍是錄音。１檔頻帶事後更改，重複場無錄音。|6:187、190–193、7:23 說明無獨立轉速、單場及選頻限制。表 fan-gear 報頻率。|只量風扇不用板，有儀表約 0.5–1 h。新一批同場 RF 對照需上板，約 2–4 h。無法補回當時轉速。|
|連續 5 次 CRC 敗停場|12/14 ota_crc_policy_001/REPORT.md L25–34、shim_001/consecutive/TDM_RECEIPT.json 顯示 4 敗後通過歸零，7–11 連敗才停。dryrun_consecutive.log 為 5/6，終因正確，瀏覽器驅動以錯誤結束。V36 是舊規則。新規則 V49、51、53 各場最長連敗皆 1。|6:196、219、7:21 寫政策、單筆與未實板測過五連敗。分母為有明確判定的 COMM TB，未解碼不計。|離線覆核 0.5–1 h，不需板。實板觸發證據需上板，每場已見 300 s，加準備與整理約 1–2 h／場。連敗何時出現無法估。|
|寫入失敗|12/17 deferred_sync_impl_20261217_001/REPORT.md L42、95–100 記錄 Host 測收尾 syncfs 失敗轉 FAULT、SESSION_END_SYNC_FAILED。12/21 V52、53 的 DURABILITY.json 收尾都過，保留呼叫 9、16 次皆零失敗。demo_prep_003/RUNBOOK.md L37 為容量預留限制。V03 缺檔無對應寫入錯誤證明。|6:219 明列未實板發生。收尾同步失敗、運行中寫入失敗與 DISK_LIMIT 分屬不同條件。|核對 Host 驗證約 1–2 h，不需板。要稱實板經歷故障需板，單場準備及查核約 1–2 h，故障出現時間未知。|

### 5.2　A2 實作證據

A＝R/rx_tracking_a2_impl_001，U＝A/route_001，I＝D/HW_EVIDENCE_INVENTORY_20261216.md。下表皆屬 12/09–10 的產物與 12/16 盤點。I L40–47 的 U/a2_routed.dcp SHA-256 為 `042bd937b4a8827c840ef09e350263105d4151bb63af60515d95244a9343cbad`。原流程在已有 DCP 後查 CDC 出錯停止，另有 post_001、post_002 覆核。所列時序與 CDC 以保存報告為準。查核 T/chapter/{zh,en}、T/content 的範圍內，未見以下四項的完整驗收宣稱。

|項目|目前證據與路徑|論文對應|需上板嗎／粗估|
|---|---|---|---|
|Power report|I L58、103 及 U 下無對應 power report，BRAM 最佳化訊息不能給 W 數。|Ch3 架構、6:89、112–124 未列 A2 功耗或能效數字。|既有 routed DCP 的工具估算不需板，約 0.5–2 h，活動率假設影響估值。實測瓦數另需板與量測設備。|
|A2 BD export|I L42、80–81。A/link_002/a2_linked.dcp、U/ROUTE_INPUTS.tsv 證實增量輸入。A 下未見配套 .bd 或圖。B/research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/candidate/project/HELIX_exact4900_bwlow_rx6_atomic_candidate_016 下同名 .srcs/sources_1/bd/design_1/design_1.bd 僅為祖先。|Ch3 的架構與 6:112 追蹤行為未聲稱出自該次 A2 BD 匯出。|來源追查約 1–3 h，無需板。若缺對版 BD，無法保證能匯出或估重建工時。|
|CDC Critical|U/cdc.rpt L15–22 有 CDC-1 Critical 1、CDC-10 Critical 2。U/post_002/CDC_REVIEW.json、U/bus_skew.rpt、I L54–55 為無新增、既有嚴重度未升、bus skew 通過。TX-valid 第一級 XPM false path，後兩級有時序檢查。|6:112–124 是功能與接收驗收，沒有列 CDC 數，也未證成全設計零 Critical。|查明既有項目的覆核範圍不需板，約 0.5–1 工作日。清除警示的工時無依據。|
|未約束的 port|U/route_timing.rpt L51–56、93–99、134–143，no_output_delay 2（HIGH），埠名在該摘要未列，UNKNOWN。no_clock、no_input_delay、unconstrained_internal_endpoints 各 0。setup、hold 違例分別 0/491,908、0/490,679，WNS/WHS +0.045/+0.008 ns，TNS/THS 皆 0。|6:89 的 +0.004/+0.009 ns 屬 P3PDUA。A2 的已指定約束達標，不能推論全埠已指定延遲。|查證兩埠及約束範圍不需板，約 1–3 h。若要補外部時序規格，尚無工時依據。|

## 6　依據現有論文主張區分缺口

「必須處理」指數字需可核對，或解讀界線需明確。已寫清楚者標為保留限制即可。下列分類不指定執行哪一項補測。

### (a) 口試或論文必須處理

|範圍|最低限度需交代的事項|依據|
|---|---|---|
|明確數字與序號|12/09 B 的 2 TB 是設定值，實際 204 筆。A 的約 84 s 缺同一起算點。12/14 r2 已完成 7 個，第 8 次故障。12/10 缺 1–3 窗比例與全部降級率分開，書遮擋倍率須標對照。|§1.5、1.7，V06、07、17、19–21、23、24、39|
|實驗條件及分母|共同參數限定適用版本。標出早期高頻寬、衰減、天線與風扇例外，12/14 02 採更正幾何。300 s 額度與實際完成分列。開機通過數標日期與映像，區分歷史回算、未判定及未進關。|§1.2、§3；setup-params、experiments、boot-gate|
|截止點與展示驗收|12/15 截止的 19/19 及 OTA 續期未驗證可保留日期。報目前狀態時需納入 G20–25 與 V50–53，區分拒絕初始授權、拒絕續期、第二次未續及 STOP。五連敗、寫入故障仍限離線或未觀察。|§1.8、§2、§5.1，6:217–219、7:21|
|延遲與感測|290 格強副峰不支持完全不可區分。保留延遲原點、跨 burst 不連續、絕對速度與距離無真值、同場獨立 RPM 缺失、事後選頻、樣本少及變點裁切限制。置信區間重抽的是 burst。|§1.1、1.6–1.7、§5.1，5:35–37、7:23|
|推論強度及原件|未開與缺 IQ、部分發布與 FAULT 分列。PSS 漏檢、解調器忙碌、AGC、干擾、Host 間隔與板上行為僅限各自觀測。反號窗 CRC、列印耗時、READY 計時、合成拒絕測試逐例 log、接線與器材、冷卻時間、歷史首次等丙丁列若保留，須標模型、操作紀錄或未確認。|§1 各丙丁列及 §4。11/12 導頻與 E1 逐列資料現可定位，原分析未用的範圍須清楚。|
|效能與可重現性|Host 發布並未涵蓋曝光到繪出，數位重播占比無逐段 RF 包絡。12/21 僅兩次不同開機的單場差，短場無 JPEG。不可由此估一般效益、磁碟歸因或整體可靠度。|§1.4–1.5、§1.8、§2、§4|
|引用硬體結果時|保留父版與 A2 身分。若引用 A2 時序，限定已指定約束，並交代既有 3 個 Critical 與 2 個未指定 output delay。功能驗收不涵蓋完整 CDC、I/O 或功耗。|§5.2，I L40–58|

### (b) 工程改善，可以不做

|項目|依現有證據可維持的論文範圍|依據|
|---|---|---|
|補 power report、A2 對版 BD 圖及獨立 DRC 全報告|目前沒有 A2 瓦數、全設計圖同版或全項 DRC 驗收主張。可引用既有實作收據及 U/a2_bit.log 內建檢查摘要（0 Errors、161 Warnings、4 Advisories）。|§5.2、I L57–58、80–81|
|處理既有 CDC Critical 與兩個 output delay 項目|可報已指定約束與現存例外。消除例外屬後續工程範圍。|§5.2|
|取得絕對校正、獨立轉速、故障實板觸發或更多重複場|目前可報相對距離格、雷達與聲音頻率、實際單筆失敗處理與指定場次表現。只要維持 (a) 的界線，完成上述延伸驗收並非支持這些觀測的必要條件。|§1.6–1.8、§2、§5.1|
|進一步追查機制或改善展示效能|原收據可支持所列間隔、開機比例與事件數。各成因的直接證明、長期穩定度或更高效能屬新增主張。|§1.3–1.5、§2–4|
