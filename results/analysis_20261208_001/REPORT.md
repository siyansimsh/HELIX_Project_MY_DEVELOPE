# 12/08 實機資料的SENSE 缺窗、手機影像延遲與 ILA 正常窗

兩場 conducted 實驗共 226 個 SENSE burst。6 個降級 burst 的 16 筆 stamp 都在，合計少了 20 份 IQ。20 個疑似缺窗各自對應一個短 32 ticks 的 stamp 間隔。220 個完整 SENSE 都沒有這種短間隔。手機場的 165 張解碼 JPEG，從 Host ingress 到 dashboard 發布紀錄完成平均 **3.946 s**，p95 **4.588 s**，最大 **7.752 s**。每張發布時，已有兩張更新的影像抵達 Host。ILA 的另一筆正常 capture 則直接記下最後一個符號、demod 回到 IDLE，以及下一個 marker 被接受的先後順序。

## 1　逐 burst 缺窗與發生率

表中的 w0 是 burst 的第一個 stamp。「−32 到達窗」指該窗與前一窗的 stamp 差為 **123,744** ticks。「+32 到達窗」為 **123,808**，其餘均為 **123,776**。基準頻率 245.76 MHz，32 ticks 相當於 0.1302 µs，或正常 ILA 的 4 個有效輸入節拍。stamp 的 seq 和 tick 是直接觀測值。IQ payload 沒有 seq，表列缺 IQ 的 seq 是下述封包對時所得的估計。[stamp 記錄格式](../../HELIX_REALTIME_SISO_ISAC/src/helix_isac/capture/p3/burst.hpp#L79) · [16 筆原始 stamp、逐 IQ SHA、封包序號與擬合值](DEGRADED.json)

| 場次／SENSE | 16 筆 stamp 的 seq | 收到／缺 IQ | 推定缺 IQ 的 seq | −32 到達窗，亦為推定缺窗 | +32 到達窗 |
|---|---|---:|---|---|---|
| 檔案 0013 | 125–140 | 12／4 | 127、132、135、140 | w2、7、10、15 | w1、6、9、13 |
| 手機 0093 | 5027–5042 | 14／2 | 5030、5035 | w3、8 | w2、7 |
| 手機 0199 | 5981–5996 | 12／4 | 5983、5987、5992、5994 | w2、6、11、13 | w1、5、7、12、15 |
| 手機 0241 | 6359–6374 | 11／5 | 6360、6362、6364、6368、6371 | w1、3、5、9、12 | w2、4、7、11 |
| 手機 0249 | 6431–6446 | 15／1 | 6432 | w1 | 無 |
| 手機 0303 | 6917–6932 | 12／4 | 6919、6921、6925、6932 | w2、4、8、15 | w1、3、5、12 |

五個有多份缺 IQ 的 burst 都呈分散單窗，沒有相鄰缺口。0249 只少一份。0013 和 0303 各自在最後一窗 w15 也少一份 IQ（推定）。整批出現 20 個短間隔與 19 個長間隔。0249 只有短間隔，不能要求每個 burst 內一定出現對稱補償。

| 實機場次 | DEGRADED／SENSE burst | DEGRADED／COMM burst | DEGRADED／全部 RF burst | 缺 IQ／預期 SENSE IQ |
|---|---:|---:|---:|---:|
| tdm3_20261208_195713（檔案） | 1/61（1.64%） | 0/60 | 1/121（0.83%） | 4/976（0.410%） |
| tdm3_phone_20261208_215813（手機） | 5/165（3.03%） | 0/165 | 5/330（1.52%） | 16/2,640（0.606%） |
| **兩場合計** | **6/226（2.65%）** | **0/225** | **6/451（1.33%）** | **20/3,616（0.553%）** |

分母含降級 burst。兩場實際產出 60、160 張 RD，若用產出張數當分母就漏掉了要分析的失敗事件。此發生率只涵蓋表列兩場。[檔案場總收據](../../HELIX_REALTIME_SISO_ISAC/results/tdm3_20261208_195713/TDM_RECEIPT.json) · [手機場總收據](../../HELIX_REALTIME_SISO_ISAC/results/tdm3_phone_20261208_215813/TDM_RECEIPT.json)

![兩場六個降級 SENSE burst，各窗 stamp 間隔與推定缺 IQ 位置](degraded_windows.png)

**如何定位缺窗。** 先沿每一筆 event 的 SHA 核對 BURST、WINDOWS 和 Grid.index。六筆的 stamp 都連號，lost 計數前後均為 0，drain timeout 均為 true。板端回報的 sent、Host 的 received 和保存的 IQ grid 數三者相等。再從當晚的 control.pcap 依 UDP datagram 邊界重組，每份 IQ 有 11 × 8,192 B 加 7,328 B，共 97,440 B。兩場每一份 SENSE IQ 的 SHA 都在封包檔中唯一匹配 index 的一列，傳輸順序也相符。每個 burst 前的 TX upload 也以 SHA 核對 frame101 波形，同一 burst 的 grids 具有同一次 upload 的封包錨點。[BOOT 檔案 SHA 清單](../../HELIX_REALTIME_SISO_ISAC/results/p3_lab_20261208_P3PDUA_boot1/SHA256SUMS_final2.txt) · [第一筆降級 burst](../../HELIX_REALTIME_SISO_ISAC/results/tdm3_20261208_195713/p3_run/Burst_13/BURST.json)

每一場以完整 SENSE 的「TX 末封包至第一份 RX IQ 首封包」校準時間偏移。檔案場中位數 540 µs（60 筆，508–767），手機場 544 µs（160 筆，515–736）。對每個降級 burst，枚舉保序選取 16 個 stamp 的所有可能組合，以首封包相對末 TX 封包的到達時間，對照校準偏移加上各 stamp 相對 w0 的時間，取 RMS 最小者。六筆最佳 RMS 為 18.6–32.8 µs，次佳 108.5–141.5 µs。此配對沒有拿「短 32 ticks」當選窗條件。

絕對時間錨點對兩筆尤其重要。若讓每個 burst 自由平移，只看各份 IQ 的首封包間距，0013 的另一組缺窗 w0、3、8、11 與表列組合 RMS 只差 0.005 µs。0303 的另一組 w0、3、5、9 也只差 0.007 µs。末封包擬合的兩組候選與 RMS 一併留在 JSON。板上的 IQ 收據仍標示 `AMBIGUOUS_UNTAGGED_IQ`。表列 seq 可用於回查候選窗，不能當成硬體逐窗標籤。[封包配對與次佳候選](DEGRADED.json)

**和 demod busy 假設對照。** 從 w0 可接受開始，若某 stamp 距「最近一次被接受」不足 123,776 ticks，模型略過該 marker，並保持原結束時間。這條只使用 stamp 的規則，預測了校準封包對時的全部 20 個缺位，且對另外 220 個完整 burst 預測零缺口。RTL 在 IDLE 分支檢查 trigger，在 PROCESS 分支按 valid 推進符號計數。第 3 節的正常 capture 顯示，距下一個正常 marker 尚有 32 拍時 p6 確實仍在 PROCESS。這支持「過早 marker 抵達處理中的 demod」這個機制。stamp 遺失或板端已送出後才發生的純 Host／網路掉包，均無法單獨解釋六筆的計數。六次異常都沒有同一事件的 marker、p6 與輸出握手波形，仍無法區分 demod 忽略 marker 與同時序相關的其他板內丟棄或流控。若要建立因果，需要在同一個缺窗事件看到過早 marker、當拍 p6、後續輸出與該窗的身分。[demod 狀態機](../../HELIX_REALTIME_SISO_ISAC/board/ip_repo/OFDM_DEMOD_V3_HELIX_OBSERVER_IP/src/OFDM_demod_TOP_v3.vhd#L208) · [正常窗校準](ILA.json)

## 2　手機拍攝、傳送與 dashboard 發布

**實機場 tdm3_phone_20261208_215813。** 同一手機來源共有 167 張 ingress、166 張 taken 且完成編碼、165 張 COMM 成功解碼並發布。下表涵蓋 frame 1–165。frame 166 已編碼但未執行 COMM，167 只有 ingress。兩張均無發布終點。每張以 source、frame ID、encoder generation、JOB SHA、reservation 的 waveform SHA、RX TB SHA、CRC 與 JPEG SHA 串接到對應 COMM event 和 publication。165/165 的輸入與輸出 JPEG SHA 一致。最後 8 對另以現存檔案重算，先前 157 對以 retired 收據交叉核對。[逐張時間、身分與 SHA](LATENCY.json) · [原始 publication 順序](../../HELIX_REALTIME_SISO_ISAC/results/tdm3_phone_20261208_215813/PUBLICATIONS.json)

| 起點 → 終點 | 張數 | 平均（s） | p95（s） | 最大（s） |
|---|---:|---:|---:|---:|
| Host ingress → Host 發布，同一單調時鐘 | 165 | **3.946** | **4.588** | **7.752** |
| 手機送出 header → Host 發布，表觀跨鐘值 | 165 | **4.239** | **4.821** | **8.286** |
| Host ingress → Host 發布，暖態 frame 3–165 | 163 | 3.904 | 4.529 | 4.829 |
| 手機送出 header → Host 發布，暖態表觀值 | 163 | 4.195 | 4.775 | 5.117 |
| 真正感光曝光 → dashboard 螢幕畫出 | 無逐張收據 | 無法量測 | 無法量測 | 無法量測 |

手機先將 preview 畫到 canvas、壓 JPEG、算 SHA，**送 HTTP 前**才產生毫秒解析度的 `X-Camera-Unix-Ns`。Host 的 ingress 點在收到 body、檢查 JPEG 並寫入 payload 之後、寫 FRAME.json 之前。Host 終點是事件及 LATEST 可讀且完成同步的 `published_ns`。dashboard 的瀏覽器按 SHA 設定圖片 URL，前景 live 模式以 900 ms 輪詢。遇到前次請求仍在處理或頁面暫停，就會略過該輪。這場沒有曝光、影像下載完成或實際呈現的逐張回執。[手機取圖與送出](../../HELIX_REALTIME_SISO_ISAC/web/phone/phone.js#L89) · [Host ingress 打點](../../HELIX_REALTIME_SISO_ISAC/src/helix_isac/communication/camera.py#L59) · [V3 dashboard](../../HELIX_REALTIME_SISO_ISAC/results/demo_prep_003/viewer.py#L55) · [瀏覽器輪詢](../../HELIX_REALTIME_SISO_ISAC/results/demo_prep_001/web/app.js#L59)

**時間基準與顯示估算。** 以 native observer 開頭、結尾兩組 bracket 的中點，對 Host monotonic 與 Unix ns 線性換算。另以兩筆續期／拒絕收據的成對時間交叉檢查，差 0.10、0.24 ms。手機自己的 Date.now 與 performance.now 相對開場的時間差在 −4 至 +2 ms。兩者都無法量出手機相對 Host 的絕對鐘差。令 Δ 為「Host wall − 手機 wall」，則 header 到發布的實際時間等於表觀值減 Δ。若全場 Δ 固定，根據「收到前張 taken 才能發下一張」與「本張送出必早於本張 ingress」，167 張的因果順序估出 −90.9 ≤ Δ ≤ +80.2 ms（受時鐘取樣解析度影響）。在此前提下，header 到發布的平均落在 **4.158–4.329 s**、p95 **4.741–4.912 s**、最大 **8.206–8.377 s**。[Host 時鐘錨點](../../HELIX_REALTIME_SISO_ISAC/results/tdm3_phone_20261208_215813/p3_run/LOW_TIME_OBSERVER.csv.meta.json) · [手機握手順序](../../HELIX_REALTIME_SISO_ISAC/web/phone/phone.js#L77)

若只想估「送出 header → 第一個可取得這張圖的輪詢」，可把 165 筆發布時間放回理想的 900 ms 輪詢格線。以第一筆發布為基準，每 1 ms 掃一個起始相位，共 900 組，假設 Δ=0、無漏輪、網頁即時回應。相位不同使平均落在 **4.645–4.735 s**、p95 **5.242–5.440 s**、最大 **8.286–9.185 s**。逐 JPEG 的最短發布間隔為 1.341 s，期間所有 SENSE event 都保留前張 JPEG。真實畫面另有曝光到送出、請求、圖片解碼與繪製時間。這組理想輪詢值不能當作實測顯示延遲。[輪詢模型與條件](LATENCY.json)

![165 張手機影像到發布的延遲與平均階段占比](phone_latency.png)

### 哪些階段占時間

各列單位為 ms，包含冷啟動。Host 從 ingress 起的十段互不重疊，平均合計 3,946.48 ms。p95 以逐張樣本線性插值，不能直接把各段的 p95 或最大值相加。

| 起點 → 終點 | 平均 | p95 | 最大 |
|---|---:|---:|---:|
| 手機 header → Host ingress（表觀，含接收及 ingress 前處理） | 292.09 | 433.17 | 578.61 |
| ingress → encoder taken | 1,334.14 | 1,805.93 | 4,812.59 |
| taken → encoder 交接完成，含驗證及同步 | 395.84 | 460.58 | 5,408.10 |
| encoder 交接完成 → 本張 COMM reservation 開始同步 | 1,249.88 | 1,641.21 | 1,956.50 |
| reservation 開始同步 → 預留紀錄持久化 | 146.98 | 236.98 | 338.82 |
| 預留持久化 → native COMM capture_end | 138.68 | 201.25 | 396.75 |
| capture_end → Host 收到 native 完成收據 | 42.53 | 285.91 | 503.62 |
| Host 收到完成收據 → decoder job 發布 | 110.36 | 294.08 | 396.54 |
| decoder job 發布 → Host 驗證結果、完成 ACK | 190.32 | 217.79 | 843.56 |
| decoder ACK → JPEG 寫入驗證 | 0.31 | 0.55 | 5.92 |
| JPEG 驗證 → event／LATEST 發布 | 337.44 | 509.83 | 745.86 |

reservation ledger 本身只有 burst、身分、額度與期限。以 header 同步後的第 n 次 ledger fsync 對應 burst n，逐筆檢查 job SHA、config SHA 及 `job_verify_end ≤ fsync 起 ≤ fsync 迄 ≤ burst.start`。capture_end 包含 drain 和 index 持久化。這 138.68 ms 不能解讀成電波傳播時間。decoder worker 自身 job 耗時平均 132.79 ms、p95 152.53 ms，已包含在 Host 的解碼相關路徑中。MATLAB canonical encode 暖態平均 12.71 ms、p95 15.61 ms。第一張卻用了 4.954 s，taken 到交接共 5.408 s，第二張因此在 ingress 等了 4.813 s，成為端到端最大值。[Host phase 記錄](../../HELIX_REALTIME_SISO_ISAC/results/tdm3_phone_20261208_215813/HOST_TIMES.jsonl) · [native 同步時段](../../HELIX_REALTIME_SISO_ISAC/results/tdm3_phone_20261208_215813/native_sync.tsv) · [COMM 預留帳本](../../HELIX_REALTIME_SISO_ISAC/results/tdm3_phone_20261208_215813/RF_RESERVATIONS.tsv)

**為什麼畫面落後。** 手機看到 taken 就可送下一張，而該張仍須等待 SENSE、COMM 預留、擷取、解碼與發布。Host 也可在目前的 COMM 期間啟動下一張 encoder。逐張在發布瞬間比較 ingress frame ID，**165/165 都已有兩張更新的影像抵達**。在下一張發布前一刻，前一張仍是伺服器的最新 JPEG，此時 **164/164 都已有三張更新影像抵達**。這可解釋現場看到的落後感，也區分了「和手機最近送入的張數差」與人眼看見的畫面差。warm 相鄰發布平均 **1.781 s**、p95 **2.110 s**，重算與場次 TIMING 的 163 個間隔逐筆相符。[實機時序](../../HELIX_REALTIME_SISO_ISAC/results/tdm3_phone_20261208_215813/TIMING.json) · [編碼與角色排程](../../HELIX_REALTIME_SISO_ISAC/results/demo_prep_003/demo.py#L311)

### 可以改善多少

以 frame 3–165 的 163 個暖態發布間隔作逐輪反事實估算。表中秒數是**新 JPEG 之間的時間**。改善畫面新鮮度與提高每秒張數是兩個不同目標。除現況外均為估算，未執行候選方案。

| 方案 | 平均／p95（s） | JPEG/s | 修改層與代價 |
|---|---:|---:|---|
| 現況，每張配一個 SENSE | 1.781／2.110 | 0.562 | 實測 |
| 每 2 張配 1 個 SENSE | **1.445／2.022** | **0.692** | Host 角色排程。預估 SENSE 發起率 0.346/s，降級仍可能沒有 RD |
| 每 4 張配 1 個 SENSE | 1.286／1.927 | 0.778 | 同上。SENSE 約 0.194/s，動態感測的更新空檔更長 |
| RD 驗證、計算及存檔與 COMM 重疊 | 1.733／2.078 | 0.577 | Host RD worker。保留原 SENSE 次數，平均移出 48 ms |
| 連同 SENSE event 持久化與發布一起重疊 | 1.590／1.946 | 0.629 | Host 工作執行緒與發布順序。理想可移出 191 ms。應保留 burst ID 及單調發布次序，避免較舊 RD 覆蓋較新狀態 |
| 相機只送最新一張 | 現行握手下單改佇列約 1.781／2.110 | 約 0.562 | 手機頁面＋Host API。單一來源等待 taken 時不會上傳第二張待取影像。若改成 encoder 即將空閒才取景，暖態最多可移除平均 1.320 s、p95 1.783 s 的排隊年齡。JPEG 準備及上傳過晚會讓 encoder 閒置 |
| QPSK 每張實際用 2 TB，5,088 B | 2.867／3.366 | 0.349 | 手機尺寸限制、Host API、額度及組圖。每張多一次 COMM。畫質優先時才有收益 |
| QPSK 每張實際用 4 TB，10,176 B | 5.038／5.821 | 0.198 | 同上，待最後一片 CRC／SHA 完成才可顯示，任一片失敗都影響整張 |

每 N 張保留一個 SENSE 的模型取 `(frame_id−1) mod N = 0` 為保留輪，只扣掉被省略 SENSE 中、當張 encoder 已 ready 的時間。RD 重疊模型只扣 encoder ready 之後的 RD phase，五個缺窗且未計算 RD 的輪次扣零。最樂觀情況再扣同一 SENSE 到發布為止的尾段。工作執行緒間的磁碟競爭、排程和鎖可能降低實際收益。多 TB 模型對同一張的後續片沿用本場每輪 COMM 開始至發布的暖態成本，每片平均加 **1.086 s**、p95 **1.288 s**。未另外量到多片 encoder、重組或檔案大小效應。先前 12/07 conducted／localhost 各估 +0.80／+1.05 s。若用 `--jpeg-tbs N` 作上限，只需一片的 JPEG 仍應按一片計費。這些方案均可在 Host／網頁層評估，沿用 native 額度與期限檢查及現有 PL。[逐輪模型與數值](LATENCY.json) · [既有多 TB 容量與組圖研究](../v3_camera_quality_001/REPORT.md)

若展示優先關心即時畫面，可先比較「每 2 張配一個 SENSE」與現況，預估 JPEG 更新率提高約 **23%**。若必須維持 RD 密度，優先驗證非同步 RD 持久化及發布。若優先關心實際顯示年齡，量測時應同時記錄手機取景影格的時間、手機／Host 對時誤差，以及 dashboard 同一 frame ID、SHA 的圖片載入與 render callback，另外報告跳過的 frame ID。曝光到螢幕發光若需物理量測，還需要同時可見的外部時間參考。

## 3　ILA S4_05 正常窗對照

`P3PDUA_20261208_BOOT01_ILA_S4_05/s4_normal` 的 upload 狀態為 FULL，131,072 個 sample 連號，trigger 在 1,024。以 CSV 的 marker bit 0、輸入 tvalid 與 ARESETN 核對，兩個有效 marker 在 **1,024** 和 **124,800**，相距 **123,776 拍（503.646 µs）**。兩個 marker 當拍都是 p6=IDLE、p7=0、p8=0。下一拍都是 p6=PROCESS、p7=1、p8=0。p7 按十六進位解碼，p8 由低六位與高一位合成。圖中波形保留 CSV 的絕對 sample 編號。[原始 CAPTURE.csv](../../HELIX_REALTIME_SISO_ISAC/results/p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_05/s4_normal/CAPTURE.csv) · [校準收據](../../HELIX_REALTIME_SISO_ISAC/results/p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_05/CALIBRATION.json) · [摘錄的樣本與來源 SHA](ILA.json)

![ILA 正常時序，含兩個 marker、tvalid、p6、p7 和 p8](ila_normal_timing.png)

| 前一窗末符號的有效拍 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ILA sample | 124736 | 124744 | 124752 | 124760 | **124768** | 124776 | 124784 | **124792** |
| p7 countSym | 1088 | 1089 | 1090 | 1091 | **1092** | 1093 | 1094 | **1095** |
| p8 countOFDMsyms | 13 | 13 | 13 | 13 | 13 | 13 | 13 | 13 |

這八拍皆為 tvalid=1、p6=PROCESS。最後有效拍之後，124,793 回到 IDLE，124,800 的正常 marker 到來，124,801 進入下一窗 PROCESS。圖上 124,768 的虛線標出「若早 32 拍」會落在哪一個真實樣本。此正常 capture 在該拍 marker=0。這提供論文的正常對照，六個降級 burst 的 p6 仍屬未觀測。

## 數值與來源核對

[DEGRADED.json](DEGRADED.json) 保存兩場分母、逐窗 ticks、封包檔 SHA、候選配對及殘差。[LATENCY.json](LATENCY.json) 保存逐張的 Host monotonic ns、手機 Unix ns、generation、SHA、各段統計、鐘差條件及估算方式。[ILA.json](ILA.json) 保存探針欄名、捕獲範圍、校準來源與標示樣本。每張圖下方印有場次、窗或 frame 範圍及完整來源 SHA-256。多來源圖的 bundle SHA 由 repo 相對路徑排序，將「檔案 SHA-256、兩個空格、相對路徑、LF」的 UTF-8 行串起後計算。DEGRADED 的 1,807 筆來源範圍及 LATENCY 的逐檔清單記於各自 JSON。分析使用既有實機收據與擷取檔，全程離線。
