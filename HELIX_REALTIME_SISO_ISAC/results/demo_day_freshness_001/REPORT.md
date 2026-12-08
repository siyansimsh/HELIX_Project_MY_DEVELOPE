# V3 手機 JPEG 新鮮度與發布間隔

建議 demo 使用 **`--upload-period 1.0`**。OFFLINE_SHIM、N=1 時，30 張成功 JPEG 的 ingress → 發布平均 **3.597 s**、p95 **4.177 s**。29 個相鄰發布間隔平均 **1.955 s**。核對依據為 Host monotonic clock、wire frame ID、來源、手機 frame ID、CRC 與 JPEG SHA。[逐張數值與原始收據 SHA](MEASUREMENTS.json)

## 四組掃描

| 同一版 Host 的發送方式 | 總年齡平均 s | 總年齡 p95 s | 發布間隔平均 s | 間隔 p95 s | ingress → taken 平均 s | 全場取代張數 |
|---|---:|---:|---:|---:|---:|---:|
| 舊手機頁面，等 taken | 5.435 | 8.508 | 2.309 | 3.813 | 2.374 | 0 |
| 0.5 s，固定週期 | 3.517 | 4.350 | 2.005 | 2.558 | 0.830 | 100 |
| 1.0 s，固定週期 | 3.597 | 4.177 | 1.955 | 2.250 | 0.936 | 34 |
| 1.5 s，固定週期 | 3.800 | 4.890 | 1.884 | 2.222 | 1.211 | 10 |

四組均使用 Chrome 假相機、160×90、1 TB、實際 MATLAB encoder／decoder、相同 dashboard、N=1 與保留 8 組。舊頁面從 Git `f6383b8c5` 讀入，配對之後使用原 sender。每組納入最早 30 個 FRAME_COMPLETE，包括第一張。各場所有成功影像均核對 CRC 與解碼 SHA，並確認 native 的 rf_operations=0、hardware_accessed=false、RX 已關閉。樣本 p95 使用線性內插。每組一場。

主指標從 Host 的 Camera.submit 入口量到該圖的 PUBLICATIONS.published_ns，涵蓋 admission、排隊、編碼、COMM、解碼與發布。HTTP 傳輸至 Host 前的時間及瀏覽器 onload 不在這個區間內。修正前後的測試 probe 都用同一入口。TIMING.json 與操作摘要採用新 FRAME.json 的 host_received_monotonic_ns，於同一入口內取樣。每張由 frame ID 對應入場收據與已發布事件，taken 另以來源及手機 frame ID 核對。[重算工具](analyze.py)

選擇預設值時，要求總年齡的平均與 p95 均低於同版等 taken 對照；發布間隔的平均與 p95 則各自與同版對照及原 BOOT23 對照比較，使用較嚴格的 105% 上限。平均上限為 2.018 s，p95 上限為 2.389 s。0.5 秒的平均總年齡最低，但其發布間隔 p95 為 2.558 s，超過上限。1.0 與 1.5 秒均達標，其中 1.0 秒的總年齡平均與 p95 都較低。操作卡採用 N=2；為了對應原始問題，掃描表固定 N=1。

## 修正前的兩場與重測

原始 `44c6adda4` 的 BOOT23／28 重新以原 FRAME.json 時間計算。等 taken 的總年齡平均／p95 為 4.670／6.114 s，0.5 秒組為 4.433／5.025 s，發布間隔平均分別為 1.922 與 2.797 s。舊 FRAME 的時間戳寫在 payload 持久化之後，因此以下另行在修正前 Host 入口加入計時，包含之前漏算的 admission 時間。

| 修正前 Host 逐段重測 | 總年齡平均 s | 總年齡 p95 s | 發布間隔平均 s | 間隔 p95 s | ingress → taken 平均 s | 全場取代張數 |
|---|---:|---:|---:|---:|---:|---:|
| 等 taken | 5.367 | 6.721 | 2.086 | 2.631 | 2.059 | 0 |
| 0.5 s | 4.831 | 5.816 | 2.897 | 3.512 | 0.736 | 107 |

### 每場 ingress 工作量

以下是整場呼叫的累計秒數，各欄含 30 張發布與停止前已進入流程的尾端工作。寫檔時間包含其內部 fsync，SHA 欄區分記憶體 hash 建構與檔案讀回雜湊。fsync 執行緒時間可重疊，不將這些列相加估算牆鐘時間。

| 階段，整場秒 | 修正前等 taken | 修正前 0.5 s | 修正後 1.0 s |
|---|---:|---:|---:|
| 入場處理總時間 | 12.744 | 63.126 | 0.059 |
| 入場時磁碟容量檢查 | 0.177 | 0.989 | 0.001 |
| 入場時 SHA 建構 | 0.001 | 0.004 | 0.002 |
| 入場時檔案讀回及 SHA | 0.016 | 0.158 | 0.000 |
| 入場時寫 JPEG 與 TB，含 fsync | 9.675 | 28.929 | 0.000 |
| 入場時寫 FRAME 收據，含 fsync | 2.855 | 19.313 | 0.000 |
| 入場時淘汰已持久化 payload | 0.000 | 13.207 | 0.000 |
| 入場時追加取代清單 | 0.000 | 0.000 | 0.002 |
| 取走時寫 JPEG 與 TB，含 fsync | 0.000 | 0.000 | 7.066 |
| 取走時寫 FRAME 收據，含 fsync | 0.000 | 0.000 | 5.396 |
| spool fsync 累計執行緒秒 | 17.551 | 62.512 | 16.855 |

三場相機 spool 的 fsync 次數依欄位順序為 194/836/188。修正前以 0.5 秒送入 139 張，107 張之後被取代，仍全數先寫 JPEG、TB 與 FRAME，再讀回 SHA、寫淘汰收據並 unlink。這些操作與 COMM／SENSE 的 Host 工作共用 Host 的儲存鎖及磁碟。其額外工作以磁碟持久化與淘汰為主。修正後，取代一張只 append 一行；取走者仍完整寫入並核對 JPEG/TB 收據，傳輸沿用原本的 encoder、native 及 decoder。已發布 30 張、已取走 31 張、取代 34 張；逐張確認被取代的 ID 沒有 spool 目錄或 taken。每個成功 COMM 另核對來源 TB SHA 與 RX TB SHA，還原 JPEG 的 SHA 亦須與 ingress 相同。

### 成功影像的時間分段

| 相鄰邊界，平均秒／張 | 修正前等 taken | 修正前 0.5 s | 修正後 1.0 s |
|---|---:|---:|---:|
| 進入 ingress → taken | 2.059 | 0.736 | 0.936 |
| taken → Host 驗證 encoder 結果 | 0.380 | 0.374 | 0.404 |
| encoder 完成 → native 開始核對本 COMM JOB | 1.662 | 2.472 | 1.171 |
| COMM 驗證 JOB → capture_end | 0.441 | 0.326 | 0.338 |
| capture_end → product 開始 | 0.165 | 0.198 | 0.006 |
| 解碼、JPEG 核對與產品處理 | 0.562 | 0.530 | 0.639 |
| product 完成 → 發布 | 0.096 | 0.195 | 0.104 |
| 總年齡 | 5.367 | 4.831 | 3.597 |

這張表的各段依同一張 JPEG 的因果順序切分。encoder 完成到 COMM 開始的時間包含等候當前 SENSE、前一筆 COMM 和 Host 交接；各階段的工作可以跨張重疊。修正前的實驗中，增加的是此段等候與發布尾段。encoder 驗證後段及 COMM capture 沒有對應的變慢。Host 等待及核對 MATLAB 解碼結果、來源驗證、JPEG 寫入及發布的個別計時間隔 另存於數值檔。

## 操作卡與證據相容性回歸

兩場直接使用新的 1.0 秒預設值，dashboard STOP 收尾、零 RF。依序核對每個已發布 COMM 的 RX TB SHA 與相同 chunk 的輸入 SHA，再核對重組 JPEG SHA。N=2 場另驗證停止送圖後持續 SENSE。

| N | JPEG TB 上限 | 完成 JPEG | 其中兩個 TB 的 JPEG | CRC、TB SHA 通過的 COMM | 本機場次 | TDM_RECEIPT SHA256 |
|---:|---:|---:|---:|---:|---|---|
| 2 | 1 | 8 | 0 | 8 | tdm3_phone_day_demo_day_shim_20261209_P3PDUA_boot40_1796755256051977016 | `6ee188f55546fc5071b215cb084f81d74ab9bbdd4c16e29af5e23328882ccc25` |
| 1 | 2 | 4 | 4 | 8 | tdm3_phone_day_demo_day_shim_20261209_P3PDUA_boot41_1796755311527716327 | `eb2823216db2b806d1d4aff35a1e1ed2792393290ed8abade003fa93746d40f8` |

另通過 38 個既有 pipeline／runtime 測試、角色額度回歸，以及新加的取走與取代交錯、雙來源 frame ID、兩個 TB、清單寫入失敗與 payload fsync 失敗測試。[取代與故障測試](../../tests/camera_latest_checks.py)

## 重現

在 HELIX_REALTIME_SISO_ISAC 下執行。probe 只對 OFFLINE_SHIM 的 V3 Python 入口計時，每場退出後才寫 INGRESS_PROFILE.json。每組使用新的 session，原始 IQ 與 Serve 資料留在本機。

```bash
export PYTHONPATH="$PWD/results/demo_day_freshness_001/probe${PYTHONPATH:+:$PYTHONPATH}"
scripts/test-demo-day --case old-camera --sense-every 1 --upload-period 0.5 --frames 30
for period in 0.5 1.0 1.5; do
    scripts/test-demo-day --sense-every 1 --upload-period "$period" --frames 30 || break
done
```

用 `python3 results/demo_day_freshness_001/analyze.py --run 標籤 場次路徑` 重算一組，可重複提供 --run。數值檔保留每組的 session 路徑及原始收據雜湊。修正前的兩場在 eager 版本執行相同 probe。若需重新採集修正前的資料，可在 `68da79915` 的檢出中使用本目錄的 probe，執行原版 scripts/test-demo-day 的 old-camera 與 normal 兩個案例，週期均為當時預設 0.5 秒。

重算以上六場與預設值判定的完整指令如下。

```bash
python3 results/demo_day_freshness_001/analyze.py --sweep --run eager_wait results/tdm3_phone_day_demo_day_shim_20261209_P3PDUA_boot34_1796754597488855522 \
  --run eager_0.5 results/tdm3_phone_day_demo_day_shim_20261209_P3PDUA_boot35_1796754698072253474 \
  --run fixed_wait results/tdm3_phone_day_demo_day_shim_20261209_P3PDUA_boot36_1796754818309502609 \
  --run fixed_1.0 results/tdm3_phone_day_demo_day_shim_20261209_P3PDUA_boot37_1796754926096410167 \
  --run fixed_0.5 results/tdm3_phone_day_demo_day_shim_20261209_P3PDUA_boot38_1796755025123285736 \
  --run fixed_1.5 results/tdm3_phone_day_demo_day_shim_20261209_P3PDUA_boot39_1796755124170305201
```
