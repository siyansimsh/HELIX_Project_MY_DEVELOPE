# HELIX 最終開發任務：Real-Time SISO ISAC System
## Continuous RF Streaming + Live Video + Real-Time Range–Doppler

請接續目前 `/home/lab609/HELIX_Project_My_Develope` 的最新工作樹與既有實驗成果。

這次是正式的端到端系統開發任務。我將使用 Codex 目標模式與完整本機操作權限，希望你能持續進行研究、程式修改、建置、測試、效能分析和系統整合，不要每完成一個小階段就停止要求新的提示詞。

**最重要的新增要求：本任務必須在 HELIX repository 內建立獨立子專案，並具有完整的 Checkpoint、Handoff、Pause 與 Resume 機制。**

當我要求暫停時，必須安全停止當前工作並保存進度。即使對話中斷或 Token 額度耗盡，後續新對話也應能依據已保存的專案狀態接續。

---

## 一、建立獨立子專案

請在 repository 根目錄建立：

`/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/`

此資料夾是本次開發的主要工作區域。

建議結構：

```text
HELIX_REALTIME_SISO_ISAC/
├── README.md
├── docs/
│   ├── HANDOFF_CURRENT.md
│   ├── PROGRESS.md
│   ├── ROADMAP.md
│   ├── ARCHITECTURE.md
│   ├── DECISIONS.md
│   └── EXPERIMENT_INDEX.md
├── state/
│   └── CHECKPOINT.json
├── src/
│   ├── capture/
│   ├── transport/
│   ├── communication/
│   ├── sensing/
│   └── backend/
├── web/
├── scripts/
├── tests/
├── runbooks/
└── results/
```

上述為建議結構，請依實際程式架構合理調整。

### 開發隔離規則

1. 所有新開發的應用程式、網頁、測試及操作入口，優先放在本子專案內。
2. 允許呼叫既有 `tools/helix_isac_demo`、MATLAB、C++ HELIX Library 及 P3 功能，但優先重用，不要複製出多套不同版本。
3. 若確實需要修改子專案以外的共用程式，請記錄修改原因、影響範圍、Git diff 和回歸測試。
4. 不覆寫 11/11、11/12 已成功的實驗、原始收據或 bitstream。
5. 建議使用獨立 Git feature branch，但先檢查目前 working tree，避免覆蓋其他尚未提交的修改。
6. 大型 raw capture、PCAP、編譯產物與影片不應無條件提交 Git；使用可追溯路徑、SHA、manifest 與適當 `.gitignore` 管理。

這個子專案應具有自己的 README、操作入口、測試與 Handoff 文件，讓未來不需要重新閱讀整個 HELIX 歷史才能開始操作。

---

## 二、最終系統目標

建立一套 **SISO RFSoC-based Real-Time Monostatic ISAC Prototype**。

使用單一 TX RF channel、單一 RX RF channel，並讓同一條 HELIX OFDM 鏈路同時支援：

**A. Live Video Communication**

手機／平板攝影機拍攝現場，經由 HELIX 4.900 GHz RF 鏈路傳送，RX Host 正確解碼後，在瀏覽器即時顯示。

**B. Real-Time Single-RX RF Visualization**

持續顯示真實 RX7.2x 接收資料產生的頻域觀測、Waterfall、CFR、訊號功率及接收狀態。

**C. Real-Time 2D Range–Doppler Map**

利用同一條鏈路的已知 TX 符號與接收 grid，建立相干通道觀測，持續計算並更新二維 Range–Doppler Map。

最終教授能在同一個 Dashboard 中，看見現場影像經 RF 傳回，以及電風扇轉動造成的實際感測變化。

不需要 SIMO／MIMO、多 RX 天線、AoA 或 Beamforming。

---

## 三、固定硬體與 PHY

硬體：

- ZCU208 RFSoC
- XM655 Direct-RF
- 單一 DAC RF TX
- 單一 ADC RF RX
- TX／RX 各一根天線
- Linux Host PC
- 10GbE UDP Fronthaul
- 手機／iPad 作為 Camera Source 與 Web Client

固定主線：

| Parameter | Value |
|---|---|
| Carrier frequency | exact 4.900 GHz |
| Bandwidth mode | BW_MODE_LOW |
| SCS | 30 kHz |
| n_re | 145 |
| Active subcarriers | 1740 |
| Modulation | QPSK，必要時評估 16QAM |
| LDPC rate | 490/1024 |
| TX split | 7.2x |
| RX split | 7.2x |
| Host | Communication + Sensing Processing |

16QAM 是可選的效能提升方向，不是預設已經通過 RF 驗證。

若 QPSK goodput 不足以支援理想視訊效果，請檢查現有 Host encoder／decoder、QAM mapper／demapper、LLR、rate matching 與實際 deployed PHY，再進行相應測試。不得單純更改 modulation-order 參數就宣稱完成。

除非我另行決定，驗收主線不更換 4.900 GHz 與 30 kHz SCS。

### 已完成的基準

2026/11/11：

- TX FIFO 供料時序問題已完成候選修補與整合測試。
- 正式 47-chunk conducted MP4 兩輪各 47/47 成功。
- 整檔 SHA 一致，影片可播放。

2026/11/12：

- Host 常駐 MATLAB decoder 與 JPEG 重播原型完成。
- 完成 CRC FAIL 後下一張影格的 Host 恢復測試。
- `_004` 完成真正 4.900 GHz、10 dB conducted、單張 1,798-byte JPEG 的 RF 傳輸。
- 收到完整 97,440-byte RX7.2x raw grid。
- CB／TB CRC PASS，RX JPEG SHA 與 TX 一致。
- 同份 raw 可取得 symbol 2 的 580 個複數 DMRS CFR。

上述是本研究的成功基準，不可修改歷史收據、重用已消耗的 claim，亦不可將離線結果冒充新的 RF 實驗。

---

## 四、Live Camera → HELIX RF → Live RX Video

### Camera Source

請以現有 Web Application 為基礎，讓手機／iPad 可以連線至 Linux Host 所提供的網頁。

手機／平板作為影像來源：

- 使用 `getUserMedia()` 取得鏡頭畫面。
- 支援前／後鏡頭切換。
- 可調整解析度、品質及影格率。
- 將影格傳送至 TX Host。
- 具有 Frame ID、timestamp 和可追溯的 payload identity。

優先重用既有 JPEG framing、TB segmentation 與 Host decoder。

如果有效 goodput 不足，請研究適當的低延遲編碼方式，但要保留實際 RF 傳輸與可驗證的接收來源。

### 網路連線

現有測試服務為：

`http://127.0.0.1:8767/`

請將其擴充為 Host 本機與手機／平板都可以連線的內網 Web Application。

注意：

- `127.0.0.1` 只代表目前裝置。
- 手機應使用 Host 真正可連通的 LAN IP 或主機名稱。
- 手機瀏覽器相機權限通常要求 Secure Context，請提供合適的 HTTPS／WSS 與可信任憑證方案。
- 不要求將網站公開部署到 Internet。
- 請限制網頁存取與控制權限，避免 LAN 中其他裝置任意控制 RF 發射。

### RF-Received Video

必須明確區分：

1. `Camera Preview`：手機本地鏡頭畫面。
2. `HELIX RF-Received Video`：真正經 TX7.2x、4.900 GHz RF、RX7.2x、Host 解碼後的影像。

不能將 Camera Preview 直接複製到 RX Video Panel。

請保留 frame identity、TB identity、raw SHA、CRC、RX 完整性及 Browser display event。

必須有 RF bypass negative test：當 RF 停止或 RX 沒有收到有效影格時，即使 Camera Preview 繼續更新，RF-Received Video 也應停止更新並顯示 STALE／WAITING 狀態。

---

## 五、Real-Time Single-RX RF Visualization

使用真實 RX7.2x complex grids 建立即時 RF 診斷畫面。

包含：

- Frequency-domain magnitude
- RX spectrum
- Waterfall／spectrogram
- DMRS CFR magnitude
- DMRS CFR phase
- RX signal power
- RX grid sequence
- Packet loss
- CRC status
- Actual update rate
- Session／source identity

RX7.2x 輸出是頻域 resource grid，不可誤標為原始 ADC IQ。

若需要 IFFT 或其他轉換，請記錄 normalization、mapping、座標軸和相關假設。

網頁可使用 WebSocket、SSE 或合適的即時資料通道，但 Browser rendering 不得阻塞 RF acquisition。

---

## 六、Real-Time Range–Doppler Map

使用已知 TX grid 與均衡前 RX grid：

\[
\hat H[k,m]=\frac{Y[k,m]}{X[k,m]}
\]

請建立真正可用的連續複數 CFR 序列。

感測處理至少包含：

1. DMRS channel estimation。
2. Data-aided channel estimation 可行性研究。
3. 連續 grid／symbol 的 RF 時間資訊。
4. Sync、CFO、CPE、NCO phase epoch 管理。
5. Phase coherence qualification。
6. Static clutter suppression。
7. TX–RX leakage 分析。
8. Range IFFT。
9. Doppler FFT。
10. Sliding observation window。
11. Dynamic 2D Range–Doppler Heatmap。
12. Range／Delay 與 Doppler Hz 座標驗證。
13. 缺少有效相干量測時的明確警告。

Range processing：

\[
h[r,m]=\operatorname{IFFT}_k\{\hat H[k,m]\}
\]

Doppler processing：

\[
RD[r,f_D]=\operatorname{FFT}_m\{h[r,m]\}
\]

目前 580 個 DMRS 位於同一 OFDM symbol，單次 grid 的 DMRS 不能直接構成跨時間 Doppler 序列。

請建立可追溯的 RF slow-time sampling，不能將 Host `triggerTX`、UDP arrival 或 Browser update timestamp 當作實際 pilot 間隔。

若使用不同 symbol 的已知 data RE 來擴展時間觀測，請先驗證映射、相位、時序與誤差。

最終目標：

風扇停止 → 低速 → 高速 → 停止。

Range–Doppler Map 必須根據實際 OTA 接收訊號持續變化，並提供實測更新率、觀測窗長度、距離解析度、Doppler 解析度與校準依據。

不能將 synthetic RD map 冒充實測結果。

---

## 七、Continuous Streaming：核心工程任務

目前 P3 是以 one-shot acquisition 為主的實驗架構。

我要你把它發展為：

`Persistent TX/RX Session → Continuous RX Grids → Processing Workers → Live Web Dashboard`

請自行研究並實作：

- Persistent Host control／data sockets
- Board initialization reuse
- Persistent acquisition coordinator
- TX/RX finite burst 或 continuous streaming
- Grid boundary／sequence tracking
- UDP packet completeness
- Bounded ring buffer
- Continuous Host decoder
- Independent RF visualization worker
- Independent sensing worker
- Web streaming transport
- Backpressure／queue scheduling
- Fault detection
- Session start／stop／recovery
- Resource cleanup

請檢查現有：

- `streamer::transmit(vector)`
- `streamer::receive(vector)`
- `fast_coordinator`
- `run_chunk`
- `capture_lease`
- Stream Manager
- P3 TX preload FIFO
- Fragmentation 0→1 barrier
- P3 output-complete
- RX7.2x packetization
- RFDC／NCO／reset handling

找出 single-grid completion contract 對 continuous streaming 的實際限制。

若需修改 RTL，請建立隔離的候選版本，完成 simulation、timing／CDC 檢查與既有回歸，不覆寫已驗證的 BOOT／bitstream。

11/11 Host timing audit 顯示每 chunk 約數秒，而完整 grid 的 UDP receive 約毫秒級；請正確區分 Host transaction、RF airtime 和有效 application throughput，逐項量測後再決定改善策略。

---

## 八、測試與最終驗收

測試分級：

1. Synthetic：演算法與網頁。
2. Saved RF Replay：驗證 Host 資料鏈。
3. Conducted RF：驗證連續收發。
4. OTA RF：驗證現場即時視訊與真實感測。

最終交付：

**Live Video**

手機／平板拍攝現場，經 4.900 GHz OTA 傳輸後，在 RX 網頁持續顯示，且能以 RF bypass test 證明沒有資料捷徑。

**Single-RX Visualization**

RF spectrum、waterfall、CFR 等持續更新。

**Range–Doppler**

真實相干觀測產生的 2D RD Map 能隨風扇運動改變。

**Continuous Streaming**

系統在單次啟動後可持續工作，不需要逐 grid 人工下指令。

**Professor Demo**

提供簡單的 `start`、`status`、`stop` 操作入口，優先放在本子專案的 `scripts/`。

須回報實際 fps、goodput、RX grid rate、RD update rate、延遲、丟幀、缺 grid、觀測窗、解析度與實驗證據。

對於攝影機、Host、RF 與 Browser 的不同時鐘，須保留各自時間來源；未同步的時鐘不可直接相減作為端到端延遲。

---

## 九、Codex 長時間自主開發規範

本次我會使用 Codex 目標模式，並可能提供完整本機操作權限。

請遵循以下工作方式。

### 1. 不要每個小階段就停下來

除非遇到實體設備操作、權限、RF 授權、不可逆操作或真正無法自行排除的阻礙，否則應持續：

研究 → 修改 → 測試 → 分析 → 修正 → 再測試。

可自行安排工程順序。

不要只提供下一輪研究計畫，而應直接執行能完成的工作。

### 2. 每完成一個工作單元都保存 Checkpoint

不可只依靠當前對話的上下文記住進度。

請持續更新：

`HELIX_REALTIME_SISO_ISAC/docs/HANDOFF_CURRENT.md`

`HELIX_REALTIME_SISO_ISAC/docs/PROGRESS.md`

`HELIX_REALTIME_SISO_ISAC/state/CHECKPOINT.json`

Checkpoint 至少記錄：

- 最後更新時間（Asia/Taipei）
- Git branch、HEAD SHA、dirty files
- 當前開發目標
- 已完成工作
- 已驗證測試及收據
- 已修改程式
- 失敗與未解決問題
- 目前是否有程序正在執行
- 板卡 session／RF 操作狀態
- 已消耗 claim 與不可重跑的 campaign
- 尚未完成工作
- 下一個可安全執行的具體動作

Checkpoint 必須反映實際執行結果，不能因為程式寫完就標示 RF 驗證完成。

寫入關鍵狀態時，請使用安全的檔案更新方式，避免中斷後留下截斷或不完整的 JSON。

### 3. 定期建立可恢復的 Git 節點

在不覆蓋既有工作且符合 repository 規範的前提下，於通過明確測試的工作單元建立適當 Git commit。

不要把大型 raw capture、PCAP、BOOT、BIT 或執行收據全部推到 GitHub。

應保存程式碼、必要設定、測試及文件，並在 Handoff 中記錄大型實驗產物的本機絕對路徑與 SHA。

不要因為建立 checkpoint，就自動對遠端執行 push、改寫歷史或部署。

---

## 十、明確的暫停／恢復機制

這是本次新增的強制要求。

### 當我說「暫停」、「停下來」、「STOP」、「我要休息」時

請立即停止展開新工作，並進入安全暫停程序。

1. 不再啟動新的測試、編譯、RF acquisition 或修改。
2. 如果目前有程序正在執行，先判斷能否安全停止；RF 與板卡操作必須走符合既有契約的停止與釋放流程。
3. 不可直接以暴力 kill 方式破壞收據或造成不明板卡狀態。
4. 保存已完成的程式修改、測試結果及當前錯誤。
5. 更新 `CHECKPOINT.json` 和 `HANDOFF_CURRENT.md`。
6. 記錄尚未完成的測試與可能需要清理的程序。
7. 標記為 `PAUSED`；若某項操作無法確認已安全結束，標記為 `INTERRUPTED_OR_UNKNOWN` 並保留待確認事項。
8. 回覆我當前進度、最後一個成功證據、剩餘問題與恢復入口。
9. 不再自行開始下一項工作。

### 若 Token 額度突然耗盡或對話意外中斷

由於中斷可能使你無法執行最後的 Handoff，**不能依賴停止時才保存**。

必須在開發過程中持續保存 Checkpoint。

每個重要修改、成功測試、失敗診斷與實驗收據完成後，應立即同步關鍵狀態。

### 當我下次要求「繼續」、「Resume」時

先讀：

1. `README.md`
2. `docs/HANDOFF_CURRENT.md`
3. `state/CHECKPOINT.json`
4. `docs/PROGRESS.md`
5. Git status 與最近 commits
6. 最後一次相關實驗收據

然後核對實際 working tree 是否與 Handoff 一致。

若發現上次中斷時存在不明程序、board lease、未完成 acquisition 或未核對的 session，先做唯讀檢查，不得直接重新發射。

確認後從最後未完成的工作接續。

**不要重新完成已驗證的全部工作，不要重新開始整套專案，也不要只因為切換新對話就遺失研究進度。**

---

## 十一、RF 操作與完整權限的界線

我使用完整本機操作權限，是為了讓你能自主讀取程式、建立檔案、修改程式、執行離線測試和進行必要的系統整合。

這不代表永久授權所有硬體操作。

新的 RF 發射、BOOT／bitstream 部署、實體接線切換，仍須取得我當次明確授權。

請保留：

- Board Lease
- BOOT identity
- Session identity
- Recovery evidence
- RF authorization
- P3 completion
- Fault gate
- Source identity
- 一次性 claim 與收據

若未來實作持續串流 RF session，請建立明確的有界授權，包括最長運作範圍、停止方式、fault 行為及可追溯的實際收發紀錄。

不能以「目標模式」或「完整存取權限」為理由，無限制發射 RF 或繞過既有安全機制。

---

## 十二、專案完成與交接標準

完成時請提供：

- `HELIX_REALTIME_SISO_ISAC/` 完整可執行專案
- 簡單啟動、狀態查詢與停止指令
- 手機／平板 HTTPS Camera Source
- HELIX RF-Received Live Video
- Real-Time Single-RX Visualization
- Real-Time 2D Range–Doppler Map
- 完整的 conducted／OTA 實驗證據
- 效能分析與限制
- 可重現的 Professor Demo Runbook
- 完整 Handoff 與 Git 版本紀錄

如果尚未完成全部目標而我要求暫停，請保存當時已完成的有效成果，清楚標示未完成與未驗證部分。

**任務最終目標：在 exact 4.900 GHz、30 kHz SCS 的 HELIX Direct-RF 平台上，完成 Live Camera → RF Communication → RX Video，以及共用同一條 SISO OFDM 鏈路的動態 Range–Doppler 感測。**

現在請先建立獨立子專案與持續保存機制，再接續實際系統開發。

在我要求暫停前，持續推進所有可自主完成的工作；當我要求停止時，安全暫停並保存當前進度，使下一次可以直接恢復。