# 延後寫入模式（--deferred-sync）使用說明

> **12/23 demo 不使用。** 12/23 一律照 [DEMO_DAY_A2_OTA.md](DEMO_DAY_A2_OTA.md) 執行 `scripts/demo-day`。
> 本模式只能在 loopback（`--mode ota-offline`）使用。實板使用要等報告之後，另行授權一場實板彩排並驗證。

- 建立日期：2026-12-17
- 依據：
  - [fsync_eval_20261216_001](../../results/fsync_eval_20261216_001/REPORT.md)：呼叫點盤點、A/B 量測。
  - [fsync_eval_20261217_001](../../results/fsync_eval_20261217_001/REPORT.md)：C、D 組量測；選定的是 C 版本，只改 Python。
- 實作驗證：[deferred_sync_impl_20261217_001](../../results/deferred_sync_impl_20261217_001/REPORT.md)

## 1. 和現行版本的關係

- **新增的兩個檔：**
  - [`scripts/demo-day-deferred`](../../scripts/demo-day-deferred)
  - [`results/demo_prep_004/demo.py`](../../results/demo_prep_004/demo.py)
- **現有的檔案一行都不改：**
  - `scripts/demo-day`
  - `results/demo_prep_003/demo.py`
  - `results/ota_demo_001/native_a2/`（17 個檔）

  這三者的 SHA 鎖在 [test_deferred.py](../../results/demo_prep_004/test_deferred.py) 裡；任何一個被改，測試就會失敗。
- **新檔只從外面包現有程式：**
  - `demo-day-deferred` 把 `scripts/demo-day` 當模組載入。
  - `demo_prep_004/demo.py` 直接使用 `demo_prep_003` 的 `parser()` 和 `run()`。
- **新模式的參數 `--deferred-sync` 預設關閉。**
  - 不加時，`demo-day-deferred` 等於 `demo-day` 再加上 P12：寫完 `SHA256SUMS.txt` 後會 fsync 這個檔和 boot 目錄。
  - `demo_prep_004/demo.py` 不加時，就等於 `demo_prep_003/demo.py`。

## 2. 開啟後有什麼不同

| 項目 | 現行（嚴格） | `--deferred-sync` |
|---|---|---|
| Python 端的 fsync | 每個寫入點都 fsync | 只保留續期、STOP、授權相關的 fsync，其餘直接返回 |
| 保留 fsync 的項目 | — | `demo_prep_003/lease.py` 發出的所有呼叫（LEASE、續期 yes／no、STOP）；`LEASE.json`、`STOP_REQUEST.json`、`END.json`；`authorizations/` 目錄與其中的 `initial`、`renew_N`、`declined_N`、`accepted_N`；`RF_AUTH*`、`AUTHORIZATION*`；緊接在保留檔之後的父目錄同步 |
| native（RF 帳本、授權消費、P3 收據） | 嚴格 | **不變**，同一支 native，同樣嚴格 |
| `p3-session authorize`（實板 RF 授權） | 嚴格 | **不變**，它是另一個程序 |
| 場次結束 | — | native 結束、收據寫完後，對 session 所在檔案系統做一次 `syncfs`，結果寫進 `DURABILITY.json`。demo-day-deferred 在算 SHA256SUMS 前再做一次 `syncfs`，並在終端顯示「場次結束 syncfs 完成」 |
| SHA256SUMS.txt | 寫出後沒有 fsync | 寫出後 fsync 這個檔和 boot 目錄（P12） |
| CRC、SHA、descriptor 核對 | — | 完全不動 |
| RF 授權額度 | 300 秒、300 SENSE、300 COMM、19,800 grids | **不變** |
| 磁碟上限 `--disk-mib` | `disk_budget`：5.0 MiB/s、0.4 COMM/s | `deferred_disk_budget`：COMM 取上傳週期上限（1/`--upload-period`），寫入速率依同比例放大（1.0 s 時是 12.5 MiB/s）。**這是 loopback 估的暫定上界，之後要用實板校正** |

磁碟上限的例子（`--seconds 300 --extend 300`）：

| | 現行 | `--deferred-sync` |
|---|---|---|
| `--keep 1000 --renewals 1`（DEMO_DAY_A2_OTA.md 的參數） | 4,354 MiB | 10,789 MiB |
| 預設（`--keep 8 --renewals 0`） | 2,048 MiB | 4,770 MiB |

開跑前 demo-day 會檢查 results/ 的可用空間：要大於磁碟上限再加 1,024 MiB。

## 3. 用法（只用 loopback）

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
scripts/demo-day-deferred --deferred-sync --mode ota-offline --image P3PDUA_A2 \
  --k1 tests/fixtures/a2_offline_K1.json \
  --ota-geometry "loopback" --seconds 300 --upload-period 1.0 --keep 1000 --renewals 1
```

- 互動流程和 `scripts/demo-day --mode ota-offline` 完全相同：S4 四題、A2 TRACK、換線題、dashboard。
- 開頭會多印一行：「延後寫入模式（--deferred-sync）：12/23 demo 不使用……」。
- 收尾會多印一行：「場次結束 syncfs 完成（… s），接著計算 SHA256SUMS」。
- SUMMARY.md 的第一行狀態後面會加上「· 延後寫入 SESSION_END」。
- **ota-offline 會在 `127.0.0.1:8443` 開一個本地 TLS proxy。** 這是 demo-day 原本就有的離線預演行為，不是 tailscale serve，也不會改動 tailscale 的設定。
- 開跑前和 demo-day 一樣要確認：UDP 10000–10002、TCP 8765、18765、8443 都沒被占用，也沒有 `p3_continuous_session` 在跑。

**核對方式：**
- `R/DURABILITY.json`：`syncfs.status` 應為 `PASS`，`kept_failed` 應為 0。`kept` 列出每一次保留的 fsync（路徑、規則、耗時）。
- `R/TDM_RECEIPT.json` 維持 demo_prep_003 的格式。只有 `syncfs` 失敗時，收據會被改寫成 `FAULT SESSION_END_SYNC_FAILED`。
- `L/SHA256SUMS.txt`：照常用 `sha256sum -c` 驗證。

## 4. 風險（實板使用前要處理）

1. **主機當機時遺失最近的資料。** 斷電或 kernel panic 時，最近約 30 秒的寫入可能遺失（`dirty_expire_centisecs`=3000）。LATEST、event 可能指向還沒落盤的檔，重開機後 SHA 會對不上。程序崩潰不受影響。
2. **寫入錯誤要到結尾才知道。** EIO 和延遲配置造成的 ENOSPC 要到收尾 `syncfs` 才看得到，這時 event 已經發布出去了。
3. **循環變快，消耗也變快。** RF 預算（每授權秒 1 個 SENSE 加 1 個 COMM）會更早用完，之後就閒置到期限。磁碟消耗也會加快，所以 `disk_budget` 才改成暫定上界。
4. **native 端的 fsync 仍是逐一阻塞。** loopback 中每張 JPEG 約 0.25–0.34 s，是新模式剩下的主要等待。要拿掉這段得重建 native（D 版本），本次不做。
5. **只有 loopback 驗證過。** 實板的絕對數字（12/16 實板嚴格模式是 2.474 s）和手機上傳週期 1.0 s 的下限，都要另行授權一場實板彩排才能知道。

## 5. 測試

```bash
/home/lab609/.venv/bin/python3 -B results/demo_prep_004/test_deferred.py
```

- 鎖住的依賴：新檔依賴的舊函式名稱、簽名、原始碼錨點，以及 demo-day、demo_prep_003 的 demo.py 和 lease.py、telemetry.py、storage.py、native 的 SHA。
- 保留規則與父目錄規則。
- `syncfs` 失敗時轉成 FAULT。
- `syncfs` 在 SHA256SUMS 之前執行，P12 在 SHA256SUMS 之後執行。
- 磁碟上限的數值。
- loopback 實際場次的續期 yes、續期 no、STOP 核對：[session_checks.py](../../results/deferred_sync_impl_20261217_001/scripts/session_checks.py)。

## 6. 實板結果（2026-12-21，追加）

> **12/23 demo 仍然使用現有的 `scripts/demo-day`**，照 [DEMO_DAY_A2_OTA.md](DEMO_DAY_A2_OTA.md) 執行，不使用 `--deferred-sync`。以上第 1–5 節保持原文不改；本節只追加 12/21 的實板結果。

- **報告：**[deferred_sync_board_20261221_001/REPORT.md](../../results/deferred_sync_board_20261221_001/REPORT.md)；開機紀錄見 [LAB_20261221_SUMMARY.md](../../docs/LAB_20261221_SUMMARY.md)。
- **場次：**
  - A2 卡，OTA，`--seconds 300 --upload-period 1.0 --keep 1000 --renewals 1`。
  - boot1 是嚴格（`demo-day`），boot3 是 `demo-day-deferred --mode ota … --deferred-sync`。
  - boot2 手機沒連上，`DASHBOARD_STOP`，不列入比較。
- **延後寫入在實板 ota 模式跑通：**
  - boot3 `DURABILITY.json` 的 `syncfs.status` 是 PASS，耗時 0.053 s。
  - 保留的 fsync 16 次，0 次失敗。
  - 三場的開機目錄 `sha256sum -c` 都 PASS。
- **boot1 → boot3（各 1 場）：**
  - 暖態發布間隔 2.612 → 1.609 s。
  - image age 4.110 → 2.536 s。
  - fsync 聯集每張 JPEG 1,681 → 476 ms（native 856 → 469 ms）。
  - 磁碟忙碌度 56.0 → 27.6%。
  - CRC 失敗 1／112 → 4／186，DEGRADED 21／234 → 42／376（分母是 SENSE＋COMM 事件）。
- **不能歸因：**各場只跑一次、OTA、通道不受控，以上差異不能歸因到延後寫入。
- **第 4 節第 5 點（只有 loopback 驗證過）的更新：**
  - 拒絕續期（`declined_1.json`，`decision: no`）已在實板驗證：嚴格、延後寫入各 1 次。
  - STOP 保留規則在 boot2 觸發過一次。
  - 磁碟實測 9.6 MiB/s，低於暫定上界 12.5 MiB/s；這是一個資料點，`deferred_disk_budget` 不改。
  - 主機當機的風險（第 4 節第 1 點）仍未測。
