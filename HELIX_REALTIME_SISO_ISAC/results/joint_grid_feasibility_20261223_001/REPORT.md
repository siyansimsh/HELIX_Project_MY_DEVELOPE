# A2 OTA 同一張 grid 能否兼作通訊與感測

1. 在 V3 OTA demo 的正常接收流程中，dashboard 的「接收影像」只由 RX 解碼、驗證及重組後的 JPEG 更新，沒有找到手機原圖直送或失敗時以原圖替補的路徑。
2. 12/14 兩場固定 frame101 的 SENSE 實收窗經獨立離線解碼，14,898／15,343 通過 CRC（97.10%），同批完整 burst 重現全頻帶 WALK 相對 OFF 的 8.94 dB 對比，取 1/8 連續頻帶與交錯子載波時分別為 9.45 與 8.64 dB。
3. V1 每個 burst 換一張 grid、重播 64 次，依現有介面可只改 Host，而 V2 每窗換 grid 超出現有 PL 單框重播能力，兩者均未實作。

## 1　手機 JPEG 如何到達接收影像

以下路徑相對 `HELIX_REALTIME_SISO_ISAC/`，`../` 為外層 repo。表中 `R` 代表 `results`，`D` 代表 `R/demo_prep_003`，`N` 代表 `R/ota_demo_001/native_a2`，`H` 代表 `src/helix_isac`，`P` 代表 `H/capture/p3`。行號依本次唯讀查看的檔案。

|步驟|資料與判定|程式與行號|
|---|---|---|
|入口與版本|`demo-day` 指向 V3，OTA demo + A2 選用 `N`。V3 匯入 002d、002c、002b 的既有實作。|`scripts/demo-day:43,360–372`、`D/demo.py:232–248,275–291`、`D/base.py:6–14`、`R/demo_prep_002d/demo.py:11–18`、`D/capture.py:16–38`|
|手機 JPEG 編碼|手機相機串流接到本機 preview，canvas 取畫面，以 `toBlob('image/jpeg')` 壓縮。手機 POST JPEG，核對回傳的來源、編號與 SHA。|`web/phone/phone.js:47–59,83–85,97–110`|
|Host 收件|手機代理核對 header、格式、尺寸，再轉給 ingress 的 `/api/camera`。V3 把 camera 指向 gate，檢查 READY 與容量，採最新一張待編碼影像。|`H/backend/phone.py:126–142,201–228`、`H/backend/server.py:128–166`、`D/demo.py:35–89,278–291`、`H/communication/camera.py:93–156`|
|分段與封裝|取出 pending，保存 `camera.jpg`、`FRAME.json`、TB。JPEG 分片加內層標頭與 P0 封裝，每 TB 2,688 B，最多承載 2,544 B JPEG。|`H/communication/camera.py:13–26,53–65,147–158`、`../tools/helix_isac_demo/framing.py:95–119,135–148`、`H/communication/encoded.py:11–22`|
|Host 通道編碼|V3 交給常駐 MATLAB worker。每 TB 做 nrDLSCH 與 nrPDSCH，填入模板的 PDSCH 位置，保留導頻等其他 RE，量化成小端 int16 的 I₀ I₁ Q₀ Q₁，輸出 `Waveform_k.bin` 與 SHA。|`D/demo.py:301–312,348–355`、`R/demo_prep_002b/controller.py:149–170`、`D/encoder.py:57–82,120–130`、`H/communication/encoder_session.py:142–164`、`D/ring_worker.m:11–19`、`H/communication/matlab/helix_realtime_encode_worker.m:42–64`、`../matlab/helix_host_backend.m:70–88,338–355`|
|派送與上傳|每個 chunk 對應一個 COMM job。native 核對編碼收據、chunk、波形檔長與雜湊，設定 2 copies，先 triggerTX、drain、等 READY，才送一張 97,440 B grid。|`H/communication/encoded.py:26–41`、`D/demo.py:368–388,459–465`、`D/capture.py:42–51`、`N/tdm_session.hpp:21–35,62–93`、`N/p3_session_main.cpp:81–88`、`N/burst.hpp:27–31,45–57`、`N/drain.hpp:28–52`、`P/drain_streamer.inc:1–11`|
|進入 PL 與發送|資料進 `udp_stack_0/M00_AXIS` → stream manager S00_UDP → M01_RF → tx_blocks → TX FIFO。TX7.2x 選 MI2←SI0 送 OFDM，MI3←SI3 送 TxUpsampleIFS，再到 RFDC DAC。此路徑在 Host 已完成資料編碼。|`../fpga/HELIX.tcl:792,797,803–804,811–813,3040,3044–3045`、`N/p3_continuous_guard.hpp:87–90`、`src/rtl/p3plus/tx_buffer_top.v:43–62,87–121`、`src/rtl/p3pdu/TxUpsampleIFS_top.vhd:294–324`|
|PL 接收與回傳|RFDC m20/m21 → AGC、CFO 校正、降採樣、SSB 同步、OFDM demod → RX7.2x 選 M08/M09←S02/S03 → combiner、controlled buffer、stream manager → UDP 回 Host。韌體逐窗啟動 RX 傳輸。|`../fpga/HELIX.tcl:1166–1167,1177,1181–1184,1191–1203,1210–1211,1217–1218,3031–3039`、`docs/PLATFORM_INTEGRATION.md:19–23,36`、`firmware/p3pd/drain.c:50–82`|
|原始窗與解碼選窗|native 每窗核對 12 個 datagram、97,440 B，保存 `raw/iq.bin`、窗索引、時間戳與來源。COMM 須完整兩窗，實際僅選第二窗 `ordinal=1`。一般 SENSE 只產生 RD。|`N/drain.hpp:53–82`、`N/burst.hpp:61–114`、`D/capture.py:78–119`、`R/demo_prep_002d/comm_group.py:22–35`、`R/demo_prep_002b/controller.py:51–60,92–118`、`R/demo_prep_002b/packed.py:6`、`P/packed_grid.py:91–101,109–153`|
|Host 通道解碼|rolling worker 讀 RX grid，DM-RS 估通道、MMSE、PT-RS 相位校正、nrPDSCHDecode、LDPC、CB/TB CRC，輸出 decoded TB。|`R/demo_prep_002c/workers.py:44–48`、`H/communication/worker_overlay.py:60–76,146–151`、`../matlab/helix_isac_stream_worker.m:112–125,318–324,340–421,442–471`|
|重組與比對|檢查 CRC、decoded TB 與 P0，按分片順序組成 `assembled.jpeg`。預期的 TB 雜湊及手機 JPEG 用於解碼後比對，未通過則拒收。|`H/communication/rolling_decoder.py:281–289`、`H/communication/decoder_session.py:230–254`、`H/capture/replay.py:156–191`、`../tools/helix_isac_demo/tb_delivery.py:50–97`、`../scripts/helix_p0_protocol.py:294–326`、`H/communication/frames.py:19–43`、`../tools/helix_isac_demo/framing.py:203–220,244–290`|
|發佈與顯示|`latest_frame` 初值空。僅 `obs.jpeg` 非空才寫 `frames/*.jpg`、更新指標並核對原圖 SHA。一般與摘要兩條 API 都只讀 event 的 frame，轉為 data URL。前端以此更新 `img.src`，onload 僅回報載入。|`R/demo_prep_002/demo.py:122–126`、`R/demo_prep_002b/controller.py:87–92,121–144`、`R/demo_prep_002b/viewer.py:25–45`、`D/viewer.py:17–27,166–190`、`R/demo_prep_001/web/app.js:38–50,60–75`、`D/lease.js:19–32`|

**原圖與畫面邊界。** 手機本機 preview 會直接顯示相機畫面。另一個通用相機頁 `web/app.js:174–195` 也有本機預覽。兩者均未接到上述接收欄。CRC 失敗、部分收到、分片未齊或 SENSE 更新時可能仍顯示舊圖，尚無成功影像時可為空。檔案已退存且不存在時摘要不補圖（`D/capture.py:145–163`、`D/storage.py:116–135`、`D/viewer.py:24–27`）。此結論限正常產生的事件，viewer 信任收據所指的檔案，單張截圖無法證明新鮮度或 RF 來源。離線 shim 也是獨立模式（`D/capture.py:32–38`）。

**版本界線。** `N/BUILD_RECEIPT.json:12–18,30–78` 的 binary SHA 前綴 `0d2d9499`，下節兩場 `R/P3PDUA_A2_20261214_OTA01_a2_off_w64/TDM_CONFIG.json:39–44,58` 及 `R/P3PDUA_A2_20261214_OTA01_a2_walk_w64/TDM_CONFIG.json:39–44,58` 用 `R/a2_host_001/ota`（`decdd573`），兩份 binary 與各 9 個 effective sources 都重算相符，見 `BINDINGS.sha256`。兩場資料均標記 BOOT `9a90142c…`。PL 連線由 reference Tcl、Host selector 及封裝沿革查證，沒有重新匯出 A2 BD 或查板卡現況。

## 2　SENSE 實收窗的通訊解碼

`O` 代表 `R/P3PDUA_A2_20261214_OTA01`，後綴直接接在目錄名。只取 `O_a2_off_w64`、`O_a2_walk_w64`，run ID 分別為 `TDM3_1797255456361849533`、`TDM3_1797255757396457658`。兩場每場 120 次 SENSE × 64 窗。每筆先核對 `RF_RESERVATIONS.tsv`、`JOB_n.json`、`p3_run/Burst_n/{BURST.json,WINDOWS.json,Grid.index.json,raw/iq.bin}` 與 `R/delay_origin_offline_20261222_001/measured/windows.tsv` 的原始窗 SHA。121–128 只有預建空目錄，未列入。

|場次與分母|burst|CRC 通過／實收|失敗|通過率 % [95% CI]|
|---|---:|---:|---:|---:|
|OFF 全部實收|120|7,448／7,667|219|97.14 [96.08, 97.99]|
|WALK 全部實收|120|7,450／7,676|226|97.06 [96.27, 97.76]|
|OFF 同 RD 完整窗|113|7,037／7,232|195|97.30 [96.20, 98.16]|
|WALK 同 RD 完整窗|116|7,218／7,424|206|97.23 [96.46, 97.93]|

- 合計 15,360 個請求窗，17 個未開窗（OFF 13、WALK 4），已開窗缺 IQ 為 0。通訊分母含不完整 burst 中收到的窗。RD 限 64 窗全齊、seq 逐一遞增、相鄰 tick 差 123,776、無 lost，含 CRC 失敗窗。**同 RD 子集共 14,255／14,656 通過，97.26%。**
- RD 排除清單括號為缺窗數。OFF B6(3)、15(1)、48(3)、75(1)、96(2)、99(1)、116(2)；WALK B53、88、102、117 各缺 1。`crc.tsv` 為逐窗 CRC 餘數、迭代次數、TB SHA 及 RD 納入旗標，[逐窗序號通過率](by_window.tsv) 列出兩場 w0–w63，w 是接收順序，缺窗時未推定對應 TX 序號。另見 [逐 burst](bursts.tsv)、[分母與區間](crc_summary.tsv)。
- `../results/isac_p3_frame101_20261112_010/ONE_CHUNK_PACKAGE.json:32–44,57–60` 綁定固定波形 `1ad83112…`、2,688 B TB `2bcfa391…` 和 1,798 B 合成 JPEG。此處反覆接收同一個 TB，沒有傳送不同手機畫面，也沒有把多窗合併再判 CRC。

**獨立離線解碼的證據範圍。** MATLAB 啟動檢查回傳 1 且無輸出，未取得正式 worker 的逐窗判決。本次以 `analysis.py`、`decoder.cpp` 對實收 IQ 獨立解碼。使用固定 DM-RS 對估通道、頻域內插與延遲域截取、PT-RS 逐符號相位校正、匹配加權 QPSK 軟判決，解擾後作 RV0 速率還原及 BG1、Z=352、三個 CB 的分層 normalized min-sum（係數 0.75）。依 `../matlab/helix_isac_stream_worker.m:321,416–421` 設上限 10 次。每個 CB 的 CRC24B 全零且 TB 的 CRC24A 為零才算通過。此法與正式 MMSE、雙路 LDPC 檢查有差異，不能當作原 MATLAB 通過率。

核對方式為標準波形 43,734 個 coded bits 全符，兩個乾淨 grid 均解出正確 TB，隨機輸入未通過。實收解碼只用公用導頻做等化，沒有把已知資料 RE 或預期 TB 餵入判決。14,898 個通過窗全數事後符合預期 TB SHA，445 個失敗窗均不符。初算上限 12 次另多通過 OFF B57/w32、WALK B38/w13、B38/w26、B109/w45，保留 `crc_12.tsv` 供比較，未混入主表。

## 3　同批完整 burst 的 RE 子集比較

**既有 RD 基準。** `O_walk_rd2/ANALYSIS.json` 的兩組 `bursts_used`、每筆直達 tap 與本次完全相符。`O_walk_rd2/SUMMARY.tsv:40,51,62` 的 WALK／OFF 四格總功率對比分別為 original **8.939 [7.257, 10.418]**、new **3.284 [1.530, 5.120]**、amp_mean **20.566 [18.018, 22.880]** dB，原收據重抽 1,000 次。本次全頻三項點估計重現至 0.001 dB，下表統一以 10,000 次重抽估區間。

### 3.1　取樣和距離特性

每個已選子載波保留 14 個符號，所有窗使用同一遮罩。連續取中央頻帶，交錯從 k=0 開始等距取，未選子載波置零。比例按 grid 位置計，包含 SSB 區的原有零值；表列實際非零 RE，沒有強制兩種遮罩的有效能量相等。1/8 的 217.5 條取 218 條（12.53%）。取樣只作用於感測，通訊解碼仍用全部 PDSCH RE。

|取法|起點、步長、條數|非零 RE／24,182|名義解析度 m|距離重複週期 m|OFF 最大副峰 dBc [95% CI]|WALK 最大副峰 dBc [95% CI]|
|---|---|---:|---:|---:|---:|---:|
|全頻|0、1、1740|24182|2.87|4996.54|-14.34 [-14.38, -14.32]|-14.44 [-14.47, -14.42]|
|連續 1/2|435、1、870|12002|5.74|4996.54|-13.10 [-13.10, -13.09]|-13.08 [-13.09, -13.07]|
|交錯 1/2|0、2、870|12092|2.87|2498.27|0.00 [0.00, 0.00]|0.00 [0.00, 0.00]|
|連續 1/4|652、1、435|5912|11.49|4996.54|-13.19 [-13.20, -13.19]|-13.13 [-13.14, -13.12]|
|交錯 1/4|0、4、435|6046|2.87|1249.14|0.00 [0.00, 0.00]|0.00 [0.00, 0.00]|
|連續 1/8|761、1、218|2944|22.92|4996.54|-13.28 [-13.28, -13.27]|-13.16 [-13.16, -13.15]|
|交錯 1/8|0、8、218|3028|2.86|624.57|0.00 [0.00, 0.00]|0.00 [0.00, 0.00]|

令 M 為條數、s 為步長。相對直達路徑的等效單站距離為 cΔτ/2，矩形頻帶第一零點間隔 c/(2 M s × 30 kHz)，週期 c/(2 s × 30 kHz)，c = 299,792,458 m/s。兩者是取樣決定的理論量，沒有抽樣區間。交錯 1/8 的 M s = 1,744 來自取整，與全頻均約 2.87 m。原始 IFFT 格距維持 2.872 m。零點含天線間直達路徑，未做絕對測距。

副峰取每個 burst 的慢時間平均距離功率，以 8 倍補零定位主峰，排除主峰左右各一個第一零點寬度內的樣本，在原完整距離週期取最大其餘功率／主峰，再跨 burst 取中位。包含實際環境反射、窗函數旁瓣與週期複峰。交錯取樣的副峰等高是遮罩週期性所致，0 dBc 不代表第二個目標。補零僅細化取樣。

### 3.2　譜底和走動對比

|取法|OFF 遠距 RD 譜底 dBc|WALK 遠距 RD 譜底 dBc|OFF 直達格 Doppler 譜底 dBc|WALK 直達格 Doppler 譜底 dBc|
|---|---:|---:|---:|---:|
|全頻|-75.97 [-76.49, -75.28]|-75.47 [-76.06, -74.92]|-65.63 [-66.08, -65.16]|-64.05 [-64.79, -63.27]|
|連續 1/2|-74.40 [-74.55, -74.12]|-74.38 [-74.55, -73.85]|-65.42 [-65.72, -64.65]|-63.65 [-64.26, -62.91]|
|交錯 1/2|-72.97 [-73.43, -72.29]|-72.46 [-73.06, -71.89]|-64.82 [-65.28, -64.19]|-63.58 [-64.31, -63.01]|
|連續 1/4|-71.73 [-71.80, -71.59]|-71.74 [-71.94, -70.57]|-64.05 [-64.53, -63.37]|-62.75 [-63.09, -61.87]|
|交錯 1/4|-69.94 [-70.39, -69.23]|-69.35 [-70.03, -68.88]|-64.10 [-64.55, -63.29]|-62.89 [-63.33, -62.09]|
|連續 1/8|-68.87 [-68.93, -68.70]|-68.85 [-69.06, -68.45]|-63.75 [-64.05, -63.15]|-62.41 [-62.92, -61.69]|
|交錯 1/8|-66.88 [-67.30, -66.19]|-66.27 [-66.98, -65.79]|-62.67 [-63.00, -62.02]|-61.47 [-62.12, -60.89]|

|取法|original 對比 dB|original 相對全頻差 dB|amp_mean 對比 dB|new 對比 dB|
|---|---:|---:|---:|---:|
|全頻|8.94 [7.19, 10.49]|0.00 [0.00, 0.00]|20.57 [17.95, 22.90]|3.28 [1.37, 5.13]|
|連續 1/2|9.21 [7.61, 10.65]|0.27 [-0.23, 0.85]|19.81 [17.24, 22.07]|3.14 [1.17, 5.09]|
|交錯 1/2|8.90 [7.16, 10.45]|-0.04 [-0.13, 0.04]|19.65 [17.13, 21.91]|3.20 [1.35, 5.19]|
|連續 1/4|9.44 [7.86, 10.83]|0.50 [-0.21, 1.32]|18.41 [15.92, 20.62]|3.58 [1.65, 5.34]|
|交錯 1/4|8.80 [7.06, 10.35]|-0.14 [-0.27, -0.02]|18.76 [16.40, 20.79]|3.23 [1.43, 5.17]|
|連續 1/8|9.45 [7.88, 10.85]|0.51 [-0.25, 1.37]|18.57 [16.04, 20.76]|3.47 [1.82, 5.47]|
|交錯 1/8|8.64 [6.91, 10.20]|-0.30 [-0.51, -0.09]|17.12 [14.78, 19.10]|3.48 [1.80, 5.18]|

**怎麼讀這兩張表。** 每格為點估計 [burst bootstrap 95% CI]。隨機種子為 20261223。OFF、WALK 各自有放回抽取原數量 burst，遮罩間沿用同一組抽樣索引，取 2.5 與 97.5 百分位。CRC 同樣按 burst 重抽後重算通過窗／實收窗。區間僅反映這兩場內的 burst 差異，沒有跨場重複、時序區塊校正或多重比較校正。

- 沿用 `scripts/ota-fan-rd:94–100,112–118,150–177` 與 `scripts/ota-fan-rd2:19–26,102–110,142–174,190–201,253–263,385–388`。對每個 k 在 14 符號上算 H = Σ conj(X)Y / Σ |X|²，再取遮罩與距離 IFFT。每種遮罩各自從中央無歧義週期找 burst 靜態最強整數 tap，功率以此 tap 靜態功率為基準。64 窗慢時間 FFT 間隔 31.024 Hz。
- 譜底以 original 在 |f| ≥ 150 Hz、排除正頻 770–900 Hz 的每格功率取中位，再取 burst 中位。遠距取 IFFT 距離索引 100–1639，直達格只取該 tap。遠距區可能包含交錯複峰，數值是背景代理。`metrics.tsv` 另含靜態距離譜底、同頻帶最大 Doppler 功率和各場四格功率。
- 對比為直達 tap 上 ±31.024、±62.048 Hz 四格的聚合功率和，取 10 log₁₀(WALK／OFF)。original 去慢時間平均、矩形窗、跨 burst 線性平均。amp_mean 另移除逐窗共通振幅。new 移除共通相位、用週期 Hann，逐格跨 burst 取中位／ln 2。兩種修正都用直達 tap 及左右各一格估投影。詳見 [逐筆功率](per_burst.tsv)、[主要統計](metrics.tsv)、[其他處理與配對差](other_methods.tsv)。

**觀察與解讀。** 降到 1/8 時兩種取法的 original 對比仍為正，連續頻帶解析度變粗至 22.92 m，交錯的第一個等高複峰在 624.57 m。交錯 1/8 的 OFF 遠距譜底比全頻高約 9.10 dB，amp_mean 對比下降 3.44 dB [−4.51, −2.49]。連續 1/8 的 original 對比增加 0.51 dB，配對區間跨零。不能將單一處理的對比維持解讀為解析度、偵測率或新波形的表現等同。

## 4　V1，每個 burst 用一張新 grid，重播 64 窗

**評估可由 Host 完成。** 前提是沿用 A2 既有 TX7.2x 長度、QPSK profile、導頻和同步配置，每次只上傳一張。每 burst 最多一個不同 TB，64 次皆同一份。超過一個 TB 的手機 JPEG 需要跨 burst 才能傳完整。此判斷依介面與程式碼，未實作、未測量新波形的 CRC 或 RD。

|Host 變更範圍|現況與 V1 的差距|
|---|---|
|設定、排程與保存|`D/demo.py:140–157,232,348–355,368–386,400–407,435–463` 用歷史 TX 預建 SENSE，編碼結果只交 COMM。`R/demo_prep_002/demo.py:30–36` 設定 STATIC。每次 SENSE 需綁當次編碼 job、chunk 與波形，留存正確來源。`D/capture.py:42–51` 已可攜帶額外綁定。`D/role_budget.py:13–53` 與 `D/storage.py:116–135` 的角色計數與保存條件須對照，不能把 64 次重播計成 64 個新 TB。|
|native Host 兩層固定檢查|`P/p3_session_main.cpp:176–179` 和 `P/tdm_session.hpp:54–63`，對應 `N/p3_session_main.cpp:160–167,180–190` 與 `N/tdm_session.hpp:21–35,62–74`。啟動釘死 frame101 SHA，逐 job 又要求等於 static input。需改為檢查當次編碼來源。`D/native.patch:122`、`R/ota_demo_001/scripts/build_native.py:102–133` 涉及衍生版本，須更新對應建置及收據。只改 Python 或替換 bin 會被拒絕。|
|感測參考|`D/ota_live.py:52–60,84–94,141–145` 只接 frame101 且整場共用 matched，需依每次 burst 實際 TX 建立對應參考。若仍用現有離線腳本，`scripts/ota-fan-rd:112–118,164–175` 和 `scripts/ota-fan-rd2:92–97,121–125` 的 loader 也受限。一般面板 `R/demo_prep_001/polarity.py:71–83` 已從首列取波形並查同 burst 一致性。|
|若也要讓 SENSE 更新接收影像|`D/capture.py:78–119,145–163`、`R/demo_prep_002d/comm_group.py:22–47`、`R/demo_prep_002b/controller.py:92–131` 與 `P/packed_grid.py:109–153` 目前僅受理完整兩窗 COMM、解 w1。要擴充角色、選窗、來源綁定及單一 TB 的交付、CRC 計數和去重。既有 JPEG 編碼、PHY 核心與前端顯示格式可沿用。|

`N/tdm_session.hpp:83–93` 已傳 `&wave`，`N/burst.hpp:27–31,45–55,77–81` 會讀當次檔案並把同一個 TX 描述寫入各窗。`N/reservations.hpp:18–31` 已記錄 job 與波形 SHA。PL 只收固定長度串流並循環，韌體 drain 只計數與等待，因此在這些前提下未見 PL 或韌體必改處。既有 12/14 資料只支持固定波形同時有可解資料與感測訊號。

## 5　V2，64 窗各帶不同 grid

|限制|查到的數字、程式與含義|
|---|---|
|TX 緩衝容量|一格 1,740 × 14 × 4 = 97,440 B = 12,180 個 64-bit word。TX FIFO 16,384 × 8 = 131,072 B，扣掉一格剩 33,632 B，連兩格都放不下。64 格為 779,520 words = **6,236,160 B**，約現有 FIFO 的 47.58 倍。`src/rtl/p3plus/tx_buffer_top.v:7–11,29–30`、`src/rtl/p3plus/tx_ooc.tcl:8–10,16–18`、`../research/HELIX_P3_INTEGRATED_BUILD_20261110_001/generated/axis_data_fifo_0/axis_data_fifo_0.xml:90–91,1616–1617`。此為 TX FIFO，與 RX 暫存或整顆 FPGA 的 RAM 總量分開。|
|播放語意|`frame_committed` 期間不接受新框；`remaining > 1` 時把讀出內容寫回 FIFO，最後一次才排空。第 12,180 word 檢查 TLAST；少送、過長、直接串接 64 張均不合現行契約。一次 commit 增加 64 次播放目標。見 `src/rtl/p3plus/tx_buffer_top.v:43–62,79–121`、`src/rtl/p3plus/p3_event_bridge.sv:42–54`、`P/burst_guard.inc:1–17`。|
|Host 與上傳|`N/tdm_session.hpp:53–74,83–93`、`N/drain.hpp:3,28–56` 和 `P/drain_streamer.inc:1–15` 每 burst 僅一個 waveform、一次 triggerTX、一次上傳，後續收 RX。V2 原始 TX payload 為現有 64 倍，RX 完整時也有 6,236,160 B，合計 12,472,320 B。`N/burst.hpp:61–81` 每列共用一張 TX，`N/window_census.inc:28–35` 只有相對 slot 資訊，漏窗時亦缺逐窗 TX 身分。|
|時間與吞吐量|`R/rx_tracking_a2_impl_001/route_001/BOOT_MANIFEST.json:5–7` 每窗 123,776／245.76 MHz = 503.646 µs，64 個週期 32.233 ms。若連續供應不同 grid，光 TX payload 即需 1.548 Gb/s。假設全包須在 25 ms 內送完，純資料下限 1.996 Gb/s；若以名義 10 Gb/s 算，理想時間 4.989 ms（`docs/DCP_SURVEY_001.md:11`）。僅算位元量，未含協定、排程、背壓或處理時間，25 ms 並非規定整包期限。|
|本次兩場單格 upload_ms|`bursts.tsv` 由 `BURST.json` 取，每場 120 筆。OFF 中位／p95／最大 0.081／0.142／0.498 ms，WALK 0.079／0.110／0.621 ms。`R/a2_host_001/ota/drain.hpp:28–52` 計至 Host send 返回，含 READY 後開檔等操作，不能當成實體線速或確認板端已收完 64 格。|

### 分開看三種期限

|位置|起訖與限制|
|---|---|
|韌體每份 RX 25 ms|`firmware/p3pd/drain.c:16–34,50–82` 接受 2–256 份。每次 RX_TRIGGER 後取起點，等待 RX_DONE 清零與完成共用該起點，下一次再計。首份起點早於回覆 READY，Host 過晚上傳會吃掉首份時間。`docs/LAB_20261214_SUMMARY.md:95` 記錄另一場 OFF_r2 在 READY 後 25.36 ms 才上傳而 FAULT，僅作期限佐證，未納入樣本。|
|Host 個別 25 ms|`N/burst.hpp:15–21,45–47,82–84,107–116` 分別等重播設定讀回、每筆 stamp；`P/burst_guard.inc:8–16`、`N/p3_continuous_guard.hpp:46–63,116` 在收取後另計完成輪詢，核對一個 commit 與 DONE32 增量。沒有從第一窗開始把整段 64 窗限在 25 ms。|
|PL 收框約 4.267 ms|`src/rtl/p3plus/tx_buffer_top.v:7–11,52–53,79–103` 從首個接受的 word 開始，固定一框期限 2²⁰ 拍，非閒置逾時。即使忽略長度限制，若硬把 64 格當一框，10 Gb/s 理想 4.989 ms 也超過此期限。|

**評估。** V2 無法只換 Host 內容。PL 的單框接收、回寫及計數契約必須改變；Host 的上傳、逐窗 TX 對應與感測參考也不適用。現有韌體支援 64 次 RX drain，沒有在這個命令裡逐窗更換 TX 的功能。若要求同一命令管理 64 次不同上傳，韌體介面也需變更；單憑 RX 25 ms 推不出所有實現都必須改韌體。分開觸發 64 次也沒有證據可保有原來的窗間隔。

**版本追溯。** `src/rtl/p3pdu/build.tcl:1–2,22–24` 沿用 P3P TX buffer，`src/rtl/rx_tracking/a2_link.tcl:1`、`docs/HW_EVIDENCE_INVENTORY_20261216.md:38–43` 說明 A2 對父版的 AGC、SSB 替換。`src/rtl/p3pdu/package.py:94–100`、`src/rtl/p3pdua/package.py:62–69`、`src/rtl/rx_tracking/a2_package.py:108–117` 核對非 PL 分區；`firmware/p3pd/BOOT_MANIFEST.json:10` 的 drain.c SHA 經重算一致。

## 重現與核查

`CODE.sha256` 保存引用檔案的雜湊。本目錄的 `INPUTS.sha256`、`RD_INPUT.sha256`、`BINDINGS.sha256` 分別記錄分析輸入、舊 RD 基準及補充收據。`OFF.npz`、`WALK.npz` 保存完整 burst 的 DC 與四個 Doppler 頻格之通道資料，`sensitivity.py` 另讀原 IQ 重算全譜。重跑主表需相同目錄結構、Python 3、NumPy、g++ 以及本機 MATLAB 安裝內的 BG1S6 數表，不啟動 MATLAB。以下由本報告目錄執行，會重建本目錄的分析輸出，`crc_12.tsv` 是初算留存。

```bash
nice -n 19 env TMPDIR="$PWD/tmp" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 bash -ec '
  sha256sum --quiet -c INPUTS.sha256 RD_INPUT.sha256 BINDINGS.sha256
  g++ -std=c++17 -march=native -O3 -ffast-math -fPIC -shared decoder.cpp -o decoder.so
  python3 -u analysis.py > analysis.log
  python3 sensitivity.py
  python3 check.py
'
```

