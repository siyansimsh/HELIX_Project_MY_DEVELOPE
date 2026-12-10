# OTA live demo 操作卡（2026-12-11）

同一條 OTA 鏈路同時顯示解碼影像與感測結果。這是 Host 端的入口；上板、RF 與換線都要當次授權。
依據與驗證：[results/ota_demo_001/REPORT.md](../../results/ota_demo_001/REPORT.md)。

**起點。**
- 板子斷電，卡為 P3PDUA（或 A2，加 `--image P3PDUA_A2 --k1 路徑`），先接 conducted（DAC → 10 dB → ADC）。
- 雙 VERT2450 備在旁邊。
- 上板前用 `ss -lunp` 確認 UDP 10000–10002 沒人用，也確認學弟沒有在用板卡；只看不動。
- 從 HELIX_REALTIME_SISO_ISAC 目錄、一般使用者的一個互動終端開始。

1. 執行下列指令。`--ota-geometry` 必填，寫實際量到的幾何，限一行、200 字以內：

   ```bash
   scripts/demo-day --mode ota --ota-geometry "雙 VERT2450 相距 13 cm、面對面、離地 1 m" --seconds 300 --upload-period 1.0
   ```

   預設 `--windows 64`：Doppler bin 為 31 Hz，才看得到人走動的 ±31 Hz。`--empty-burst-limit 10` 是連續空 burst 的停止門檻。

2. 看到「UART、tcpdump 已就緒，可以上電」才上電。之後與 conducted 相同：回答 S4 四題；gate 品質 FAIL 就斷電，另開新場。
3. gate PASS 後，終端出現換線題。依序：
   1. 移除 conducted 衰減路徑；
   2. 接上雙 VERT2450（外接衰減 0 dB、無放大器）；
   3. 照 `--ota-geometry` 擺放；
   4. 板子保持供電、不換卡；
   5. 換好後輸入 `yes`。

   其他輸入或 Ctrl-C 都會結束本場，答案記在 `L/SWAP.json`。
4. 接著回答 OTA RF 授權題。題目包含幾何描述與「外接衰減 0 dB、無放大器」，每題都要答 yes。續期時另外回答 yes/no。
5. 開啟終端顯示的本機 dashboard，用手機掃 QR（或輸入六位碼），允許相機後點「開始送圖」。主頁四格：
   - 接收影像；
   - Range–Doppler：預設 MTI＋amp_mean，並縮放到直達 tap ±8 bin、±300 Hz，可切換為原始或 MTI；
   - Doppler 瀑布圖：最新在上，保留 60 個 burst；
   - 等化星座。

   CFR 與其他診斷收在頁底「診斷」。
6. 空 burst（某個 burst 完全沒有 RX 窗與 IQ）會標 DEGRADED，場次繼續；瀑布圖畫紅列，收據的 `ota_demo.empty_bursts` 逐筆記錄。連續 10 個空 burst 時，場次以 `CONSECUTIVE_EMPTY_BURSTS` 正常結束，不算 FAULT。灰列表示 aperture 不完整，不畫入 RD。
7. 結束方式：dashboard「停止本場」或終端 Ctrl-C。保留終端直到摘要印出，再核對：終因、RX、Serve RESTORED，以及 OTA 那一行（換線、幾何、窗數、空 burst）。

**判讀。**
- 走動時，±31 Hz 應在 RD 與瀑布圖都看得到。
- 無人時，MTI＋amp_mean 底下應大致是暗的。
- 只用 MTI 時，無人也會在 ±31 Hz 出現約 +20 dB 的 slot 漂移洩漏，所以展示時保持預設模式。
- 色階為底噪 +12 至 +42 dB，這是依 12/10 BOOT02 兩場選定的；換場地後若整片偏亮或偏暗，先記錄，不要現場改程式。

**影像更新率。**
- 64 窗下每個 SENSE burst 約 0.46 s（16 窗約 0.15 s）。
- 影像間隔估計約 2.4 s，尚無實板量測。
- 若太慢，加 `--sense-every 2`，以感測更新率換取影像更新率。

**零 RF 預演。**
- 互動：`scripts/demo-day --mode ota-offline --ota-geometry "…"`，可加 `--inject-empty-burst K`。
- 自動：`results/ota_demo_001/scripts/dryrun_demo_day.py --out <新檔> --empty 5 --empty 9`。
