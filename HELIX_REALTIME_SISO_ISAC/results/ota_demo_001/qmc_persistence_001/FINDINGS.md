# QMC 跨 session 保留性（靜態分析，2026-12-11）

**問題。** `agc_gain.py set` 寫入的 RFDC QMC gain（×1.9998）能不能留到下一個 P3 session，例如 OTA demo 場次？

**結論。** 會保留。session 開始時 Host 送出的指令都不會重新程式化 QMC，也不會 reset RFDC tile。
只有 app 重新開機（板子重新上電）時，`init_drivers` → `conv_init` → `XRFdc_Reset` 才會把 QMC 清回 ×1.0。
這是靜態證據的推論，還沒在板上讀回，因此板上狀態仍是 UNKNOWN。

本分析全程離線：不連板、不發射 RF、不改 BOOT、PL 或韌體。

## 證據

| # | 來源 | 收據 | 重點 |
|---|---|---|---|
| 1 | app ELF 75bc63fc 的呼叫圖（objdump） | `STATIC.json` | 每個 UDP 指令 handler 可以到達的函式中，只有 `setQMCsettings` 會碰到 `XRFdc_SetQMCSettings`，其餘都沒有碰到 QMC、Reset、StartUp、Shutdown、CfgInitialize、MultiConverter_Sync、SetDSA。`XRFdc_Reset` 與 `XRFdc_CfgInitialize` 只有開機時的 `init_drivers` 會呼叫。`initPlatform` 只呼叫 `set_gpio` ×5、`usleep` 與 `sendUDPcmd` |
| 2 | 12/10 BOOT02 `session.pcap`（13 次 session 開始，14 組） | `BOOT02_COMMANDS.json` | RFDC 相關指令只有 `setNyquistZone` 26 次與 `setNCOfreq` 26 次（每場各兩次，RX 4900 與 TX −4900）。`writeReg` 共 55,381 筆、53 個位址，沒有任何一筆落在 RFDC 空間 0xB00C0000–0xB00DFFFF。0xB0016000（AGC 控制字）每場都被改寫為 0x80000320 |
| 3 | block design（candidate_016） | `STATIC.json` 的 `bd_nets` | EMIO GPIO 只接 rx/tx_blocks 與 rx/tx_reset 的 Din。RFDC 的 `s_axi_aresetn` 來自 PS `pl_resetn0` 這條周邊 reset。`m2_axis_aresetn` 與 `s0_axis_aresetn` 是串流 reset |

## 保留事項

- `setNCOfreq` 會經由通用的 `XRFdc_ClrSetReg` 寫 mixer／NCO 暫存器。本分析沒有逐一解出它寫的位址；依 driver 結構推論它不會寫 QMC 區塊，但這一點沒有直接證據。
- emulator 的 `setQMCsettings` 不做任何動作，`readReg` 對未知位址回傳最後一次寫入的值或 0，所以 `ota-offline` 預演無法驗證保留性。

## 上板確認

`runbooks/p3_p0/OTA_FAN_FIRST.md` §5 的 QMC A/B 跑完 QMC2 那一場後，會執行 `agc_gain.py read --expect-qmc 1.9998`，產出 `after_qmc2_run.json`。

- 讀回 1.9998：保留性成立，採用 `OTA_DEMO.md` 的最小改法 A，只改 demo-day。
- 讀回 1.0：QMC 在 session 中被蓋掉，採用改法 B，改 native，寫入後讀回並 fail-closed。

兩種改法都還沒有實作。

## 重現（repo 根目錄 HELIX_REALTIME_SISO_ISAC）

```
PY=/home/lab609/.venv/bin/python3
$PY -I results/ota_demo_001/qmc_persistence_001/scripts/commands.py \
    results/p3_lab_P3PDUA_20261210_BOOT02/session.pcap --out <新路徑>/BOOT02_COMMANDS.json
$PY -I results/ota_demo_001/qmc_persistence_001/scripts/static.py   # 無參數；覆寫同目錄 STATIC.json，重跑前先備份
```

## 檔案 SHA-256

```
466593d63c776b286106aa7dfcd3f47f4a5b1f2674f8691ccacf7cac1d932c17  BOOT02_COMMANDS.json
0553ef6bd0d396967145a4ccf8516299a9aef68d7a0138959f4b54bc728f263e  STATIC.json
208208df92e0b3d2f363b3d2a9d199c877b718d9a13a003dcfc53fcbd291a36f  scripts/commands.py
f885978e2326716410a2ef7ace66b9fcee5da2a81564f40aeecea03ab73fd308  scripts/static.py
```
