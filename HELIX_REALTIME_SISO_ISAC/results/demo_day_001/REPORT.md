# Demo day 零 RF 驗收

單一 PTY 完成 S4 四題、V3 四題、HTTPS 配對、相機送圖與 dashboard STOP。V3 使用本機 native shim 與 MATLAB。S4 對 12/08 封存的 S4 重新評分。記錄器使用 fixture，8443 是本機 TLS 代理，sudo、板卡、實體 UART、實體網卡抓包與真實 Tailscale 均留待現場驗證。[案例與原始收據 SHA](VERIFIED.json)

## 新鮮度與更新率

兩組主要比較均以桌面 Chrome（390×844 視窗、假相機）、本機 dashboard、相同 MATLAB、N=1、保留 8 組、240 秒額度執行。兩組都在 QR 配對後開始。舊組實際載入 Git `f6383b8c5` 的手機發送程式，等待前張同 ID、同 SHA 的 taken 後才拍下一張。新組每 0.5 秒嘗試拍攝並送入深度 1 的佇列。每組取最早 30 張 CRC 通過、解碼 SHA 符合的 JPEG；發布間隔有 29 筆。表內單位為秒。

| 條件 | ingress→taken 平均 | p95 | 最大 | 發布間隔平均 | p95 | 最大 |
|---|---:|---:|---:|---:|---:|---:|
| 舊頁面等 taken，同場設定 | 1.596 | 1.944 | 5.168 | 1.922 | 2.275 | 2.589 |
| 新版固定 0.5 秒，同場設定 | 0.425 | 0.621 | 0.748 | 2.797 | 3.226 | 3.276 |
| 修改前完整舊版，另一次預演 | 1.384 | 1.724 | 5.079 | 1.655 | 1.936 | 2.926 |

同等 dashboard 與保留設定下，新圖被 encoder 取走時，平均少等 **1.171 秒**。平均發布間隔增加 **0.876 秒**。兩組接收、雜湊、寫入、淘汰的數量不同，這次量測無法分攤各步驟對更新率的影響。另列的舊版完整預演在程式修改前執行，保留 34 組且沒有 dashboard 即時輪詢。三場各跑一次，均為 Host 資料。

新版共收 133 張，已取走 31 張，取走前被新圖取代 101 張，停止時剩 1 張待取。成功發布 30 張，Chrome onload 收據 30 張。對照組共收 32 張、取走 31 張、取代 0 張，發布 30 張。每筆用 wire frame ID 找 ingress，以來源與手機 frame ID 找 taken，再核對 CRC、JPEG SHA 與 Host monotonic 時序。被取代的影像逐張核對沒有 taken。發布間隔以 PUBLICATIONS 的 published_ns 計算。onload_host_ns 代表 Host 收到瀏覽器載入回報的時間，手機曝光與螢幕繪製的時間在本次量測範圍外。[30 張逐筆時間、SHA 與暖態統計](LATENCY.json)

## 驗收案例

| 案例 | 觀察結果 |
|---|---|
| 一終端與 STOP | N=1 場 S4、V3 各答四題，兩份 PRECHECK 通過。完成 30 JPEG、33 RD、DEGRADED 0，終因 DASHBOARD_STOP，RX 關閉、兩記錄器正常退出，before 與 restored 相同。 |
| 人答拒絕 | S4 第一題 no 後未啟動 V3。V3 第一題 no 後沒有 native claim，8443 還原。 |
| 自動檢查 | 分別在初次檢查後更換 UART 輸出的 inode、破壞 pcap header、佔住 UDP 10001。三場均在 S4 的最後核對失敗，各自有 PRECHECK 原因，V3 未啟動。 |
| 8443 | 原 Serve 設定已使用 8443 時直接停止。另一場由獨立 localhost listener 持有 8443，新增失敗後 listener 保留、配置還原。第三方於新增後修改 8123 的場次，Ctrl-C 後回報 RESTORE_CONFLICT，兩個項目都保留。 |
| QR、數字與權限 | 實際擷取 Chrome 渲染的 QR 像素，以 MATLAB readBarcode 解碼，另一個 Chrome 分頁導覽後清除 fragment。連錯五次依序得到 401、401、401、401、429，再輸入正確數字仍為 429，此時 QR 配對成功並能開相機。獨立 HTTP 測試驗證數字成功後 QR 重用 401、未 READY 409、到期 410、上一場 token 401。 |
| N 與空相機 | N=1 的連續 JPEG 之間各有一個 SENSE。N=2 場已發布 8 JPEG、10 RD。持續送圖時可見 SENSE、COMM、COMM 的次序；停止相機並處理完已送入的影像後，連續兩個 SENSE。dashboard API 傳回可核對的 N 與 RD 年齡。 |
| 期限 | 4 秒預演於 SECONDS_LIMIT 正常結束，RF 操作 0、RX 關閉、Serve 已還原。 |
| 逐張顯示 | 回報含發布事件、frame ID 與 SHA。Host 核對後以 frame ID 去重。N=2 場有 7/8 張收到 onload；以實際收到的回報為分母。 |

另以既有手機 HTTPS 測試執行慢速四張回歸，4/4 JPEG 通過 CRC 與 SHA 核對，Ctrl-C 後手機 token 失效。

單終端案例均核對 L/SHA256SUMS.txt。故意觸發失敗的案例要求 supervisor 回傳非零；測試程式驗證拒絕或保留第三方狀態後回傳成功。逐場本機 L、R 路徑與收據 SHA 收在 VERIFIED.json，提交檔案只含彙整與重算程式。

## 重現

在子專案下依序執行，8443 同時只供一場使用。測試需要桌面 Chrome、Node 的 ws、MATLAB readBarcode、既有 V3 worker 與封存 S4。

```bash
scripts/test-demo-day --case old-camera --sense-every 1 --frames 30
scripts/test-demo-day --sense-every 1 --frames 30
scripts/test-demo-day --sense-every 2 --frames 6
for c in decline v3-decline precheck bad-header udp-busy serve-occupied occupied conflict expiry; do
    scripts/test-demo-day --case "$c" || break
done
```

原始場次可用下列指令重算本報告數值。

```bash
python3 results/demo_day_001/compare.py \
  results/tdm3_phone_day_demo_day_shim_20261209_P3PDUA_boot23_1796746706101415704 \
  results/tdm3_phone_day_demo_day_shim_20261209_P3PDUA_boot28_1796746845107120252 \
  --historical results/v3_phone_https_001/baseline_30_demo_day_a/session
```
