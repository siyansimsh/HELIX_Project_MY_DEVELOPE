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
   COMM TB 的 CRC 失敗（12/14 追加）：標 DEGRADED（`CRC_GAP_HOLD`），該 TB 不發布，影像停在上一張，場次繼續。連續 5 筆失敗時，以 `CONSECUTIVE_CRC_FAILURES` 正常結束，不算 FAULT。筆數、比例、連續最大值寫在 SUMMARY、COMM 事件的 `crc_policy` 與收據的 `ota_demo.crc`。conducted 與 ota_run 仍是一次失敗就 FAULT。依據：[ota_crc_policy_001](../../results/ota_crc_policy_001/REPORT.md)。
7. 結束方式：dashboard「停止本場」或終端 Ctrl-C。保留終端直到摘要印出，再核對：終因、RX、Serve RESTORED，以及 OTA 那一行（換線、幾何、窗數、空 burst）與「COMM CRC」那一行。

**判讀。**
- 走動時，±31 Hz 應在 RD 與瀑布圖都看得到。
- 無人時，MTI＋amp_mean 底下應大致是暗的。
- 只用 MTI 時，無人也會在 ±31 Hz 出現約 +20 dB 的 slot 漂移洩漏，所以展示時保持預設模式。
- 色階為底噪 +12 至 +42 dB，這是依 12/10 BOOT02 兩場選定的；換場地後若整片偏亮或偏暗，先記錄，不要現場改程式。

**影像更新率。**
- 64 窗下每個 SENSE burst 約 0.46 s（16 窗約 0.15 s）。
- 12/15 實板 JPEG 發布間隔平均／p95 為 P3PDUA m1 的 2.61／3.35 s、A2 demo-day 的 3.51／4.15 s。兩場主機負載不同，見 [實驗總結 §8](../../docs/LAB_20261215_SUMMARY.md#8-a2-demo-day-首次實板)。
- 若太慢，加 `--sense-every 2`，以感測更新率換取影像更新率。

**零 RF 預演。**
- 互動：`scripts/demo-day --mode ota-offline --ota-geometry "…"`，可加 `--inject-empty-burst K`。
- 自動：`results/ota_demo_001/scripts/dryrun_demo_day.py --out <新檔> --empty 5 --empty 9`。

## QMC ×2 與 demo 場次（12/11 追加）

**問題。** `agc_gain.py set --qmc-gain 1.9998` 寫入的 RFDC QMC，能不能留到 OTA demo 場次？場次開始時會不會重新程式化 RFDC，把 QMC 蓋掉？

**結論：會保留，不會被蓋掉。** 這是靜態證據的推論，還沒在板上讀回。只有板子重新上電，QMC 才會回到 ×1.0：app 開機時 `init_drivers` → `conv_init` 會呼叫 `XRFdc_Reset`。

依據（[qmc_persistence_001](../../results/ota_demo_001/qmc_persistence_001/FINDINGS.md)）：
1. **板上 app（75bc63fc）的呼叫圖。**
   - 每個 session 會用到的指令：`initPlatform`、`setNyquistZone`、`setNCOfreq`、`configUDPServer`、`changeRX/TXsplit`、`loadSSB`、`enableRX`、`triggerTX`、`writeReg`、`readReg`。
   - 這些指令都碰不到 QMC 寫入、tile reset／startup／shutdown，也碰不到 RFDC 驅動初始化。
   - `XRFdc_Reset` 與 `XRFdc_CfgInitialize` 只會從開機時的 `init_drivers` 被呼叫。
   - `initPlatform` 只對 EMIO GPIO 送出 hard reset 脈衝。
2. **12/10 BOOT02 的 session.pcap（13 次 session 開始）。**
   - 每次送往板卡的 RFDC 相關指令只有 `setNyquistZone` ×2 與 `setNCOfreq` ×2。
   - `writeReg` 沒有任何一筆落在 RFDC 位址空間（0xB00C0000–0xB00DFFFF）。
   - AGC 控制字 0xB0016000 每次都被改寫為 0x80000320。這就是 Vref 不會保留、QMC 會保留的原因。
3. **block design。**
   - EMIO GPIO 只接到 rx/tx 區塊與 reset slice。
   - RFDC 的 AXI-lite reset 來自 PS `pl_resetn0`。
   - `m2/s0_axis_aresetn` 只是串流 reset，不會清除 tile 的設定暫存器。

**仍待上板確認。** `setNCOfreq` 內部會用通用的 `XRFdc_ClrSetReg` 寫 mixer 暫存器，沒有逐一列出它寫到的位址。

上板確認的方法：[OTA_FAN_FIRST §5](OTA_FAN_FIRST.md) 的 QMC A/B 跑完 QMC2 那一場後，會執行 `agc_gain.py read --expect-qmc 1.9998`，產出 `after_qmc2_run.json`。這一步就是讀回驗證，不需要另外安排。

**demo-day OTA 的順序限制。** conducted gate 本身也是一個 session，而且 QMC 會一路保留下去。因此 QMC ×2 必須在 gate 之後、換線之後才設定；在 gate 之前設，會帶進 conducted gate。場次結束後一定要 restore；不 restore，同一次開機的下一場會繼續帶著 ×2。

### 最小改法（先不實作，等 QMC A/B 上板結果再決定）

**A. 只改 demo-day（QMC 確實會保留時採用）。**
1. 新增 `--qmc-gain G`，只允許 `--mode ota`，映像限 P3PDUA／P3PDUA_A2，G 介於 1.0 與 1.9998 之間。conducted 與 offline 模式拒絕這個選項。
2. 換線題答 yes 之後、OTA 授權之前執行 `agc_gain.py set --environment ota --image IMG --qmc-gain G`，產出 `L/QMC_SET.json`。這時 RF 已停，port 10000 沒有人占用。
   - 若 A/B 時 app 指令被拒，改成 `--method reg --blocks <A/B 收據記錄的 block>`。
   - 收據不是 PASS（寫入後讀回不符）就結束本場，不進入 OTA 場次。
3. `demo.py` 只多記一個被動欄位：TDM_CONFIG 的 `qmc` 記下 `QMC_SET.json` 的描述，dashboard 標示「QMC ×G」。native 與授權邏輯都不改。
4. 收尾在 native 終端收據 RX off 之後進行：
   1. `agc_gain.py read --expect-qmc G`，產出 `L/QMC_AFTER.json`，證明整場都保持 ×G；
   2. `agc_gain.py restore --from QMC_SET.json`，產出 `L/QMC_RESTORE.json`，讀回為 ×1.0。
   失敗時，把手動指令列進 SUMMARY。
5. SUMMARY 加一行 QMC 狀態；`SHA256SUMS` 納入上述三份收據；`SWAP.json` 記錄 G。
6. `ota-offline` 預演的限制：emulator 對 `setQMCsettings` 不做任何動作，`writeReg`／`readReg` 只是一般的暫存器儲存。所以預演只能走 reg 法的寫入與讀回流程，app 法無法預演。

**B. 改 native（只有在板上讀回顯示 session 開始後 QMC 被蓋掉時才用）。**
1. native 設定的 `ota_demo` 加上 `qmc{gain, blocks}`。
2. preflight 的 `setNCOfreq` 之後，以 `writeReg` 依 reg 法寫入：CFG 開 gain、關 phase，PHASE 0，GAIN，UPDT=tile，再觸發 tile event。接著逐一 `readReg` 讀回，不符就 fail-closed（`QMC_READBACK_MISMATCH`），RF 不啟動。
3. 終端清理時寫回 ×1.0 並讀回，兩次讀回都記入 P3_SESSION_RECEIPT。
4. 用 `ota_demo_001/scripts/build_native.py` 加一處修改，另建新的 native 目錄；原 native 不改。

**判斷。**
- `after_qmc2_run.json` 讀回 1.9998：用 A。
- 讀回 1.0：用 B。
- QMC2 沒有改善位準或 PSS 餘裕：兩者都不做。

## A2 映像：demo-day 自動設定 TRACK ON（12/15 追加）

**A2 demo-day 於 12/15 實板首次通過**（300 s，CRC 失敗 0/83，DEGRADED 0，TRACK pre/set/post PASS）。[實板收據](../../results/p3_lab_20261215_P3PDUA_A2_boot1/SUMMARY.md)記錄終因為 `SECONDS_LIMIT`。

`--mode ota`（或 `ota-offline`）加上 `--image P3PDUA_A2` 時，conducted gate PASS、RF 已停之後，換線題之前，會多一題：

```
conducted gate PASS，RF 已停。A2 TRACK 將設為 ON（寫 PL 暫存器、不發 RF）？(yes/no)
```

- 只接受小寫 `yes`，不能重答。答其他內容，本場在換線前結束，不寫暫存器、不進 V3。
- 答 `yes` 後，依序：確認 UDP 10000–10002 空閒、沒有 native（`p3_continuous_session`）在跑 → `a2_track.py read --expect off --k 2` → `set --mode on --k 2` → 確認讀回的 requested 與 applied 都是 `{enable: true, k: 2}`。任一步失敗，本場以 `A2_TRACK: …` 結束，不重試、不進 V3。
- 收據存在開機目錄 L：`A2_TRACK_AUTH.json`（作答與前置檢查）、`A2_TRACK_OFF_pre.json`、`A2_TRACK_ON_set.json`。
- V3 結束後（成功、FAULT、Ctrl-C 都一樣），在 Serve 移除與摘要之前執行 `read --expect on`，存成 `A2_TRACK_ON_post.json`。native 的 RX／清理沒有確認，或 10000–10002 仍被占用時，跳過這一步並在 SUMMARY 標 `SKIPPED`。讀回失敗只記錄在 SUMMARY，不改變 V3 的結果。
- SUMMARY 多一行：
  `A2 TRACK · 授權 yes · pre PASS（OFF K=2，DISABLED） · set PASS（ON K=2，SEARCH） · post PASS（ON K=2，…） · Δ misses …、losses …、early …、late …`。
  差值是 set 與 post 讀回之間的 16 位元計數差，算法同 `a2_session_judge.py --track-pre/--track-post`，只報告、不作閘門。
- 四份檔案都列入 `SHA256SUMS.txt`。
- P3PDUA 映像與 conducted／offline 模式沒有這一題，行為不變。
- TRACK 只能在剛開機的 OFF 狀態下設定。這一題答錯，或任一步失敗，都要斷電、重新冷開機。
- 離線驗證：[a2_track_demo_day_001](../../results/a2_track_demo_day_001/REPORT.md)。`ota-offline` 連到 `test_a2_track.py` 的迴路模型，不碰板卡。

## 保留全部 JPEG：`--keep` 與 `--renewals`（12/15 追加）

- `--keep N`：原樣傳給 demo.py，預設 8，與 demo.py 相同。這個數字是保留幾組 COMM，每組包含 JPEG、TB、IQ 與 decode proof。要保留整場的 JPEG，用 `--keep 1000`。
- `--renewals R`（預設 0）：磁碟上限要涵蓋幾次續期。demo-day 依 `--seconds`、`--extend`、R 和 `--keep` 算出 demo.py 的 `--disk-mib`，最小 2048 MiB。續期次數超過 R 時，會在用完上限時以 `DISK_LIMIT` 正常停場。
- 估算依據：12/14 BOOT02（keep 8，300 秒）的用量峰值是 1,515,073,943 B（含計入的 control.pcap），約 4.8 MiB/s；12/15 m1 每組 COMM 1.75 MiB、每秒 0.37 個 COMM。公式：上限 = 1.25 ×（總秒數 × 5.0 + 保留組數 × 1.8）＋ 64 MiB。
  | 參數 | 上限 |
  |---|---|
  | 預設（keep 8，續期 0） | 2048 MiB，與以前相同 |
  | keep 8，續期 1 | 3832 MiB |
  | keep 1000，續期 0 | 2209 MiB |
  | keep 1000，續期 1 | 4354 MiB |
- **注意**：以前的預設 2048 MiB 估計只夠約 400 秒。所以在預設設定下，第一次續期會在中途以 `DISK_LIMIT` 停場。要續期，就要加 `--renewals 1`。
- 啟動前檢查 `results/` 的可用空間，至少要有上限再加 1024 MiB，不夠就拒絕啟動。
- 只有 keep 或上限不是預設值時，demo-day 才會把 `--keep`／`--disk-mib` 傳給 demo.py，SUMMARY 也才會多一行「保留 COMM … 組 · 磁碟上限 … MiB」。
