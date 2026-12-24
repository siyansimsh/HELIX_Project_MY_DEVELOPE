# 12/24 OTA 場次的 native capture 時間拆解（離線、只分析）

範圍：12/24 boot6–boot11 所有實際發射的 OTA joint 入口場次，共 12 場。
嚴格寫入 8 場（boot6–9），延後寫入 4 場（boot10、boot11）。
只讀既有收據，不改程式、不上板、不發 RF。

## 結論

1. capture 裡「等觸發、收資料、寫檔」三段在每一場都幾乎相同，合計約 33 ms：
   - triggerTX（arm＋upload）0.14 ms；
   - 觸發後到第一個 datagram 0.54 ms；
   - 收 64 窗 29.0 ms；
   - 每窗寫入 iq.bin（write＋flush，不含 fsync）加 SHA-256，合計 3.1–3.3 ms。

   capture 扣掉 native fsync 後的時間在所有場次都是 186–213 ms，其中 stamps_verify 132–158 ms 是最大的一塊。
2. 場次之間 capture 的差別幾乎都在 native 自己的 fsync：
   - BOOT10 joint 中位數 188 ms，BOOT11 joint 471 ms；
   - 非 fsync 部分分別是 206 ms 與 186 ms；
   - 同一場內，capture 與 native fsync 的相關係數 r 為 0.79–0.98。
3. 延後寫入只延後 Python 的 fsync（demo_prep_004 的設計），native 的 fsync 照舊。
   每個 64 窗 burst 的 native fsync：
   - capture 內 6 次：iq.bin、raw/、WINDOWS.json、burst 目錄、Grid.index.json、burst 目錄；
   - capture 前 1 次：RF_RESERVATIONS.tsv；
   - capture 後 2 次：BURST.tmp、burst 目錄。
4. native fsync 的長短和整顆硬碟的負載同步，這份硬碟其他使用者也在用：
   - BOOT10：整顆硬碟每秒 flush 6.6–7.2 次，約等於本場 native fsync 的速率（6.2–8.0 次/s）。寫入 await 6.9–8.8 ms，native fsync 也最短。
   - 嚴格寫入（boot6–9）：flush 14.3–16.6 次/s，其中包含本場 Python 的 fsync。
   - BOOT11 tdm 在 SYSTEM 時間約 240–270 s 之後，flush 由每秒 7–10 次升到 22–26 次，而且一直延續到下一場 BOOT11 joint 結束（joint 全場 24.8 次/s）。
     BOOT11 joint 開場前 30 s，本場寫入只有 2.7 MB/s，flush 卻已達 32.7 次/s。
     本場 native fsync 只有 4.8 次/s，Python 全場只真正 fsync 16 次，因此每秒約 18–20 次 flush 不是這一場的 fsync 造成的。
     來源無法判定：SYSTEM.jsonl 只有整顆硬碟的計數。
   - 「BOOT11 tdm 約 200 s 後變慢」與此同時發生。該場每 60 s 的 native fsync 中位數依序是 183、107、152、256、425 ms，非 fsync 部分維持 189–214 ms。
5. 結論：capture 變慢是 native 自己的 fsync 在等硬碟。
   - BOOT10 與 BOOT11 joint 的差異，對應到硬碟 flush 負載的差異；
   - 這份資料無法說明 joint 或 tdm 排程本身對 capture 有什麼影響；
   - 延後寫入降低了本場 Python 對硬碟的 flush，但 native fsync 仍受整顆硬碟其他負載影響。

## 每場摘要

capture＝BURST.json 的 capture_end_ns − start_ns，與 STAGES.jsonl 的 capture_ms 相同。
- 含 PARTIAL burst：中位數與 joint_board_20261224_001/stage_times.txt 一致，例如 BOOT11 joint 666 ms 對 665 ms；
- BOOT10 joint 只取 JOINT 時為 396 ms，與 stage_times.txt 相同；表中數字含 50 個備援 SENSE。

表中各欄說明：
- 「開始前 fsync」：job 驗證完成到 start 之間的 fsync（RF_RESERVATIONS.tsv），算在 STAGES 的 job_to_burst_start 裡，不在 capture 裡；
- 「capture 後 fsync」：BURST.tmp 與目錄；
- flush/s 與 await 是整顆 nvme0n1 全場的平均。

| 場次 | 寫入 | burst（PARTIAL） | capture 中位數 / p95 | 非 fsync | capture 內 native fsync | 開始前 fsync | capture 後 fsync | 整顆硬碟 flush/s | 寫入 await ms | 本場 native fsync/s |
|---|---|---|---|---|---|---|---|---|---|---|
| boot6_joint_r1 | 嚴格 | 356（102） | 534 / 833 | 187 | 265 | 142 | 107 | 16.6 | 13.3 | 5.5 |
| boot6_tdm_r2 | 嚴格 | 137（30） | 544 / 1006 | 211 | 314 | 142 | 53 | 15.5 | 18.1 | 5.3 |
| boot6_joint_r3 | 嚴格 | 175（38） | 514 / 862 | 190 | 252 | 145 | 126 | 15.4 | 15.5 | 5.1 |
| boot7_joint_r1 | 嚴格 | 182（62） | 512 / 841 | 190 | 223 | 143 | 109 | 15.9 | 11.6 | 5.2 |
| boot7_tdm_r2 | 嚴格 | 139（58） | 529 / 1025 | 209 | 232 | 142 | 53 | 15.8 | 20.9 | 5.4 |
| boot8_tdm_r1 | 嚴格 | 141（33） | 472 / 857 | 211 | 223 | 142 | 53 | 14.3 | 15.0 | 4.9 |
| boot9_tdm_r1 | 嚴格 | 143（16） | 472 / 860 | 211 | 237 | 141 | 53 | 15.9 | 16.7 | 5.4 |
| boot9_joint_r2 | 嚴格 | 173（34） | 461 / 816 | 187 | 237 | 149 | 131 | 15.6 | 14.9 | 5.2 |
| boot10_joint_r1 | 延後 | 218（12） | 385 / 646 | 206 | 188 | 18 | 52 | 6.6 | 6.9 | 6.2 |
| boot10_tdm_r2 | 延後 | 215（11） | 294 / 624 | 212 | 92 | 20 | 52 | 7.2 | 8.8 | 8.0 |
| boot11_tdm_r1 | 延後 | 168（16） | 425 / 944 | 213 | 212 | 21 | 54 | 11.8 | 11.3 | 6.2 |
| boot11_joint_r2 | 延後 | 159（18） | 666 / 884 | 186 | 471 | 137 | 192 | 24.8 | 12.2 | 4.8 |

## 階段拆解（中位數，ms）

各階段依 demo_prep_005/native_joint2 的 tdm_session.hpp、burst.hpp、drain.hpp 定義，時鐘全為 CLOCK_MONOTONIC。
各階段的總和等於 capture（逐 burst 檢查，誤差 0）。
- raw_sync 是 close iq.bin、fsync(iq.bin)、fsync(raw/) 三步合計；
- census_fsync 是 WINDOWS.json 與目錄的 fsync；
- index_persist 是寫 Grid.index.json、fsync 檔案與目錄。

| 階段（中位數 ms） | boot9_joint_r2 | boot10_joint_r1 | boot10_tdm_r2 | boot11_tdm_r1 | boot11_joint_r2 |
|---|---|---|---|---|---|
| pre_tx | 0.82 | 0.69 | 0.75 | 0.75 | 0.84 |
| trigger | 0.14 | 0.14 | 0.14 | 0.14 | 0.15 |
| first_data | 0.55 | 0.55 | 0.55 | 0.54 | 0.54 |
| receive | 29.03 | 28.98 | 28.93 | 28.98 | 28.98 |
| receive_timeout | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| write_gaps | 3.15 | 3.24 | 3.29 | 3.24 | 3.24 |
| terminal | 0.05 | 0.05 | 0.05 | 0.05 | 0.05 |
| raw_sync | 79.14 | 22.98 | 17.81 | 19.76 | 155.63 |
| post_unsplit | 4.93 | 4.96 | 4.91 | 4.92 | 4.98 |
| stamps_verify | 131.74 | 150.07 | 157.87 | 155.74 | 131.75 |
| census_fsync | 45.45 | 46.90 | 43.88 | 132.87 | 154.53 |
| index_persist | 83.13 | 31.83 | 31.70 | 33.36 | 166.97 |
| tail | 0.41 | 0.43 | 0.41 | 0.44 | 0.46 |
| native_fsync | 236.62 | 187.93 | 91.60 | 211.95 | 471.03 |
| fsync_iq | 49.08 | 19.39 | 17.26 | 17.88 | 120.83 |
| fsync_rawdir | 24.89 | 0.00 | 0.00 | 0.00 | 24.93 |
| fsync_windows | 18.23 | 19.31 | 18.11 | 109.51 | 129.20 |
| fsync_index | 22.37 | 16.27 | 16.18 | 16.89 | 129.33 |
| fsync_burstdir | 65.66 | 27.72 | 27.58 | 29.09 | 49.87 |
| nonfsync | 186.63 | 205.52 | 211.62 | 212.61 | 186.49 |
| capture | 461.15 | 385.18 | 294.29 | 425.46 | 665.66 |
boot11_tdm_r1 [(0, 38, 390, 183, 213), (60, 37, 316, 107, 213), (120, 38, 385, 152, 214), (180, 31, 472, 256, 210), (240, 24, 640, 425, 189)]

其他觀察：
- PARTIAL burst（少收窗）會多一次約 204 ms 的接收逾時（receive_timeout）。這是 OTA 掉窗，與 fsync 無關。只看 COMPLETE 時，BOOT11 joint 的 capture 中位數為 657 ms，結論不變。
- stamps_verify 有 132 與 152–158 ms 兩個群（讀回 iq.bin、SHA 與 CSR 讀取），原因未確認。這一段在慢的場次反而較短，不是 capture 變慢的原因。
- 在 1 s 解析度下，逐 burst 的 native fsync 與當秒硬碟寫入 await 的相關係數 r 只有 0.14–0.58。場次層級的對應比較清楚，見上表。

## 缺少的時間戳

1. 沒有 stamps 迴圈開始時間、64 個 transport 報告寫完的時間，也沒有 census 開始時間。這三段只能合併成 post_unsplit，中位數約 5 ms，影響很小。
2. 沒有 fsync 在 kernel 內的分解：資料回寫、jbd2 journal commit 等待、裝置 FLUSH 各佔多少。要拆需要 ftrace 或 bpftrace（需要 sudo），這次沒有做。
3. 沒有逐程序的 I/O 計數（/proc/PID/io）。SYSTEM.jsonl 的 diskstats 是整顆硬碟、所有使用者的合計，所以 BOOT11 多出來的 flush 無法歸屬到程序。
4. 沒有取樣 /proc/meminfo 的 Dirty、Writeback，也沒有 /proc/fs/jbd2 的 commit 統計，無法判斷延後寫入下 dirty page 的累積量。
5. triggerTX 沒有板端時間戳。first_data 是主機端「upload 回傳」到「第一個 datagram」的時間。

## 可能的後續（未實作，需另行決定）

- 在 SYSTEM 取樣器加入上面第 3、4 點的計數（只改 Host）。
- native fsync 的時機是 native 程式的行為，要改就要動 native。目前不在授權範圍。

## 檔案

- scripts/capture_split.py：`capture_split.py OUT_DIR LABEL=SESSION_ROOT ...`，輸出 split/bursts.tsv（逐 burst）與 split/SUMMARY.json（每場中位數、p95、相關係數、60 s 分箱）。
- scripts/disk_timeline.py：`disk_timeline.py OUT_JSON LABEL=SESSION_ROOT ...`，輸出 DISK_TIMELINE.json（整顆硬碟 30 s 分箱，以及本場 native／Python fsync 速率）。
- 輸入：各場的 p3_run/Burst_N/BURST.json、transport/Packet_K_transport.json、native_sync.tsv、SYSTEM.jsonl、HOST_TIMES.jsonl、DURABILITY.json，全部唯讀。
- 輸出以 mode 'x' 寫入；SHA256SUMS.txt 涵蓋本目錄全部檔案。
