# Demo 當天操作卡

**起點**　板子斷電，確認本次使用 P3PDUA、接線 DAC → 10 dB → ADC、板卡獨占，手機已登入可存取實驗主機的 tailnet。從 HELIX_REALTIME_SISO_ISAC 目錄、一般使用者的一個互動終端開始。

1. 執行下列一行。預設 K1 為 12/08 P3PDUA 的讀回收據；使用其他同卡讀回收據時加上 `--k1 路徑`。只在 Host 輸入 sudo 密碼。

   ```bash
   scripts/demo-day --mode conducted --seconds 300 --sense-every 2 --upload-period 1.0
   ```

   建議上傳週期為 **1.0 秒**。在 N=1 的零 RF 對照中，ingress → 發布平均 3.597 秒、p95 4.177 秒，平均發布間隔 1.955 秒。場次結束可在 SUMMARY.md 核對本場數值。[掃描結果](../../results/demo_day_freshness_001/REPORT.md)

   手機預設使用 160×90、每張最多 2,544 B。要用 224×126、最多 5,088 B，在同一行加 `--jpeg-tbs 2`。每張按實際位元組計費，2,544 B 以內用一個 COMM TB、兩個 grids，2,545–5,088 B 用兩個 COMM TB、四個 grids。兩片都通過 CRC 且重組 SHA 符合才更新畫面。

2. 看見「UART、tcpdump 已就緒，可以上電」才上電。終端會列 L、R、BOOTSESSION。確認冷開文字後，回答 S4 的四個 yes/no。S4 僅授權一次 16 grids。gate 品質 FAIL 就依現場手冊斷電冷卻；下次另開新場。
3. PASS 後開啟終端顯示的本機 dashboard 網址。監督程序核對新增 8443，接著在原終端回答 V3 四題，核對角色、grids 與時間。每次續期另外回答 yes/no。
4. 用手機掃 dashboard 的 QR。也可用手機開啟畫面上的 HTTPS 網址後輸入六位碼。允許相機並點「開始送圖」。看 dashboard 的 JPEG、RD 年齡及 SENSE 設定。手機的送入數包括之後被較新圖片取代的影像。
5. dashboard「停止本場」或終端 Ctrl-C 可終止整場。手機「停止送圖」只關相機。保留終端直到摘要印出，查看終因、RX、記錄器退出與 Serve RESTORED。出現 RESTORE_CONFLICT 時保留快照並按 SUMMARY 的指令與服務管理者核對。
6. 在 L 內執行 `sha256sum --quiet -c SHA256SUMS.txt` 可再查原始收據。配對資訊、pcap 與 Serve 配置留在本機。

**零 RF 回歸**　在同一子專案執行 `scripts/test-demo-day --sense-every 1 --frames 30` 或 `scripts/test-demo-day --sense-every 2 --frames 6`。測試以 PTY 模擬在場回答，僅使用 localhost HTTPS、桌面 Chrome 與 MATLAB。互動預演的入口為 `scripts/demo-day --mode offline`。[實作與收據說明](../../docs/DEMO_DAY_DESIGN.md)

已被 DEMO_DAY_A2_OTA.md 取代（A2、OTA），demo 當天不要用這份。
