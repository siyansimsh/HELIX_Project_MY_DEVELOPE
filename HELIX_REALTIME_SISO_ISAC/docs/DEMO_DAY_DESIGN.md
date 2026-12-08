# V3 demo day 單一終端流程

操作者在板子斷電時執行 `scripts/demo-day --mode conducted`。獨立預演入口為 `--mode offline`。流程在子專案的 results 建立唯一開機目錄 L、BOOTSESSION 與 V3 場次 R，並將這三項印在終端。現場按鍵順序見[一頁操作卡](../runbooks/p3_p0/DEMO_DAY_ONE_PAGE.md)。

## 1　開機至收尾

| 階段 | 動作與收據 |
|---|---|
| 建場 | 取得 Host 單場鎖，實機模式呼叫一次 `sudo -v`。同一終端 session 的背景程序每 60 秒執行 `sudo -n -v`。複製指定 K1，核對副本 SHA、登錄的 P3PDUA BOOT SHA、UUID、put、O_DIRECT、PASS 與 12 個檔案。來源及副本記在 L/K1_COPY.json。 |
| 記錄 | 啟動 Host 的 UART logger 與 enp2s0 的 tcpdump。L/RECORDERS.json 記啟動者、PID、開始 ticks、命令、輸出路徑及退出狀態。記錄器就緒才提示上電，120 秒內須讀到本次 SD 初始化成功的 UART 文字。 |
| S4 | L/BOOT_GATE/PRECHECK.json 通過後，獨立回答四題，沿用 boot_gate 的實機 cold CSR、S4 與評分。只讓本次 boot、K1、native 收尾一致且 PASS 的場次進入 V3。 |
| V3 | 保存原 Serve 配置，確認 8443 vacant。V3 啟動本機 dashboard 及 127.0.0.1:18765 相機入口，外層核對服務屬於本場、配置未變，再加 8443。核對唯一新增項目，留存 added 與 SERVE_READY 後才能取得 V3 授權。續期逐次在終端另答 yes 並等 native 確認。 |
| 結束 | STOP、Ctrl-C、期限、授權中止及 FAULT 都走同一個 finally。手機端在 STOP、期限或結束後拒絕舊 token，關閉服務時清除記憶體中的憑證。等待當前 stage 最多 55 秒，對已啟動的 native 再等終態檔最多 8 秒，核對 RX 關閉及 cleanup_error。然後核對並移除本場 Serve 增量、停止記錄器及 sudo 續約。 |
| 交付 | 終端及 L/SUMMARY.md 列出終因、JPEG、RD、DEGRADED、取代量、ingress → 發布的全場總年齡（平均／p95）、全場及暖態發布間隔、RX 與 Serve 結果。L/SHA256SUMS.txt 封存主要收據、UART 與 pcap，可在 L 重算。清理失敗回傳非零並印出針對本場的人工檢查與清理命令。 |

Serve 撤回前，完整配置須仍然等於 before 加上本場唯一代理。已還原時僅驗證。遇到其他變更則保留現況並報 RESTORE_CONFLICT。Serve 的讀取與修改是分開的 CLI 呼叫，現場應協調同時段的管理者。斷電後需由操作者依快照核對現況。18765 由 V3 相機服務在其生命週期內持有。[監督程序](../scripts/demo-day) · [Serve 配置比對](../results/v3_phone_https_001/serve_check.py)

## 2　每階段授權

| 既有人答項目 | demo-day 的 S4 與 V3 |
|---|---|
| 板卡獨占／卡片 K1 | 第 1 題確認獨占、HW Manager 已離線、本卡讀回卸載、冷開後未換卡。 |
| 接線與 RF 環境 | 第 2 題確認 DAC → 10 dB → ADC、無天線或放大器。 |
| 操作者在場 | 第 3 題確認可以 STOP 或立即斷電。 |
| 每場有限 RF 額度 | 第 4 題列當前用途、grids 與秒數。S4 一次 16 grids／60 秒。V3 印出各角色額度及續期條件。 |
| UART logger | 程序必須是本場啟動者下的原 PID 與 start ticks。原 inode 的輸出須已增長，UART 行的 monotonic 時間須在本場開始後。 |
| tcpdump | 檢查本場程序、介面參數 enp2s0、原 inode 增長、24-byte pcap header、版本、snaplen 與 Ethernet linktype。安靜的介面可以只有 header。 |
| UDP 10000–10002 | 在同一次檢查中同時 bind 三個 IPv4 wildcard UDP 埠，完成後釋放給 native。 |

人答前與最後一個 yes 後各檢查一次，結果寫進該階段 PRECHECK.json。答 no、EOF 或檢查失敗即停止，成功時實機授權綁定最後一份檢查的 SHA。一般獨立 S4/V3 啟動仍走原授權入口。[檢查與四題](../src/helix_isac/capture/p3/day_precheck.py) · [授權入口](../scripts/p3-session)

## 3　配對、手機與 dashboard

本機 loopback dashboard 顯示 QR 與六位備用碼。Host 使用 libqrencode.so.4 與 Pillow 在記憶體產生 QR 圖。QR 含 HTTPS 根網址與一次性 fragment。手機先以 history.replaceState 清除 fragment，再以同源 POST body 交換 Bearer。任一方法成功即消耗兩碼。數字入口錯五次即鎖住，QR 仍可領取。伺服器停用相機 HTTP 的 access log，配對值不寫入場次檔案。每場須重新配對。[相機入口](../src/helix_isac/backend/phone.py) · [手機頁面](../web/phone/phone.js)

手機在 READY 且有額度時依 `--upload-period` 拍攝並上傳，預設 1.0 秒。每次只允許一個進行中的 HTTP 請求。Host 在記憶體保留最新一張待取 JPEG。覆蓋時在 REPLACED.jsonl 記錄來源、兩種 frame ID、SHA、到達與取代的 Host 時間。encoder 取走後才封存完整 JPEG、TB 與 FRAME.json，身分核對完成後供後續編碼。收尾時同步取代清單，另在 pending_at_stop 記錄最後尚未取走的影像。TDM_RECEIPT 的 replaced_before_taken 計入被取代的舊圖，手機的「送入」與「已取走」會有不同分母。

`--sense-every N` 預設 1。有持續輸入時，一個 SENSE 後最多配 N 個相機影像工作（多 TB 仍算一張）。沒有待取或正在編碼的影像時，依剩餘 SENSE 額度連續感測。dashboard 顯示 N 與最近 RD 的 age。live JPEG 的 onload 回報 frame ID／SHA，Host 核對發布事件後，以 monotonic ns 在 R/display_loads 留下該張第一次收到回報的時間。輪詢跳過或沒有載入的圖不會產生時間戳。[V3 排程](../results/demo_prep_003/demo.py) · [dashboard](../results/demo_prep_003/viewer.py)

## 4　驗收範圍

OFFLINE_SHIM 以本地記錄器及 HTTPS 代理模擬周邊，S4 重新評分封存的實機場次，V3 使用本機 native shim 與 MATLAB。Chrome 從 dashboard 渲染像素掃 QR，以假相機送圖；測試包含人答拒絕、自動檢查失敗、服務衝突、還原、SENSE 次序、被取代與 onload 收據。實驗結果與 30 張比較見[驗收報告](../results/demo_day_001/REPORT.md)。
