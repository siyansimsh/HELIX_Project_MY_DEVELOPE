# demo-day-joint --deferred-sync：單元測試與 loopback（2026-12-24，零 RF）

層級：單元測試與 loopback（ota-offline、shim）。沒有上板、沒有 RF、沒有 sudo。

## 改了什麼

- **新增 [results/demo_prep_006/demo.py](../demo_prep_006/demo.py)：**
  - 薄包裝：原樣載入 demo_prep_005/demo.py；
  - 從 demo_prep_004/demo.py 的原始碼取出 keep_path、from_lease、SessionEndSync、syncfs 及其常數並執行，不是另抄一份；
  - 004、005、003 lease.py 都以 SHA 釘選，不符就拒絕啟動；
  - 只有 finish() 是本檔自己的，因為 DURABILITY.json 要記入口 006、base 005、mechanism 004。
- **scripts/demo-day-joint 加 `--deferred-sync`：**
  - 可與 `--sequence`、`--schedule`、`--gate-profile`、任何 `--mode` 並用；
  - 啟用時 V3 改跑 006；
  - 每場各有 DURABILITY.json；
  - 收尾先 syncfs，再算 SHA256SUMS，之後再 fsync SHA256SUMS.txt 與所在目錄（P12）；
  - DURABILITY.json 列入 SHA256SUMS；
  - SUMMARY 每場標「寫入 延後（…）」或「寫入 嚴格（每次 fsync）」，連續場次另有一行寫入模式。
- **上電前 MATLAB 檢查（有無 `--deferred-sync` 都做）：**
  - 在建立開機目錄、啟動記錄器、sudo 之前執行一次；
  - 和編碼器相同：`matlab -batch`，使用全新的 MATLAB_PREFDIR；
  - 確認 5G Toolbox（matlab_5g_toolbox）checkout 成功，並實際執行一次 nrCRCEncode；
  - 失敗時 exit 3，提示先執行 `matlab -nodisplay` 登入；
  - 結果寫入開機目錄的 MATLAB_PRECHECK.json，並列入 SHA256SUMS。
- **不變的部分：**
  - CRC、SHA、RF 上限、授權問題、停場規則（連續 5 次 CRC、空 burst、DISK_LIMIT 都經 lease.request_stop，延後模式下仍是真 fsync）、磁碟上限。
  - scripts/demo-day、demo-day-deferred、p3-session、demo_prep_003／004／005、native_joint2、native_a2、runbooks 都沒有改。
  - PL 與韌體沒有改。

## 測試

- **[demo_prep_006/test_deferred.py](../demo_prep_006/test_deferred.py)：18／18 OK**，涵蓋：
  - 不可改動的檔案以 git 確認未改，native SHA 不變；
  - keep 規則；
  - STOP（含 CONSECUTIVE_CRC_FAILURES）保留真 fsync；
  - finish 的 PASS 與 FAULT；
  - syncfs 在 SHA256SUMS 之前、P12 在之後；
  - 嚴格模式的標示；
  - V3 指令加上 `--schedule` 與 `--deferred-sync`，入口不符時拒絕；
  - MATLAB 檢查失敗時 exit 3，且沒有進入 demo-day。
- demo_prep_004/test_deferred.py 回歸：24／24 OK。

## loopback

[scripts/day_seq_deferred.py](scripts/day_seq_deferred.py) 原樣使用 12/24 的 pty driver。指令是 `--sequence joint,tdm --gate-profile weak-atten --deferred-sync --seconds 60`，在第 2 場前答 yes。手機經 8443 配對，每秒上傳一張。

- **runs/DSEQ：失敗，保留作紀錄。**
  - 兩場都跑完，但合併 SHA256SUMS 時，對各場的 DURABILITY.json 用了 `Path.relative_to`。
  - 這些檔不在開機目錄底下，於是 ValueError，沒有產生 SHA256SUMS.txt。
  - 已改成 `os.path.relpath`。
- **runs/DSEQ_r：rc 0。**
  - 兩場 SECONDS_LIMIT，CRC 0／35、0／55。
  - SHA256SUMS 47 檔全部通過，含 MATLAB_PRECHECK.json 與兩份 DURABILITY.json。
  - MATLAB 檢查 5.28 s 通過。
  - 手機兩場都配對成功，前一場的 token 回 401。

| 寫入模式（loopback，60 s） | joint 暖態發布間隔 平均／p95 | tdm 暖態發布間隔 平均／p95 | 資料 |
|---|---|---|---|
| 延後（DSEQ_r） | 0.980／1.213 s（n=33） | 0.988／1.250 s（n=53） | 本目錄 |
| 嚴格（12/24 SEQ3_r） | 1.337／1.601 s、1.442／1.758 s | 1.655／1.883 s | gate_profile_weak_atten_20261224_001/runs/SEQ3_r |

- 延後模式下，兩場的 syncfs 各 0.022、0.035 s。保留的 fsync 各 12 次，略過 2,353、3,941 次。
- 手機每秒上傳一張，所以 1.0 s 左右是上限，延後模式下 joint 與 tdm 都到了這個上限。
- loopback 的間隔不代表實板：12/24 實板的嚴格模式 joint 是 1.66–1.81 s、tdm 是 2.11–2.25 s。

## 對上板的影響

- 不帶 `--deferred-sync` 時，V3 與以前相同（demo_prep_005），差別只有兩點：
  - SUMMARY 多一段「寫入 嚴格」；
  - 上電前多約 5–7 s 的 MATLAB 檢查。
- 帶 `--deferred-sync` 時：
  - 中途的事件、影像、IQ 不再逐檔 fsync；
  - 斷電或當機時，最後一段資料可能不完整；
  - 授權、續期、STOP、END 仍是真 fsync。
