# SHIM_20261229_BOOT01

OFFLINE_SHIM · gate PASS · 開機門檻 weak-atten（SNR 中位數 ≥ 20 dB、每窗 EVM ≤ 14%、相位 ±20°；衰減器劣化時的臨時門檻，不併入 standard 開機統計） · 版本 tuned（demo_prep_007：重解、移動強度顯示、延後寫入含 native、單執行緒 BLAS、RD 與解碼並行）

連續場次 joint,tdm · 已執行 2 場、正常結束 2 場 · ALL_RUNS_ENDED · COMPLETE

寫入模式 延後寫入 SESSION_END（每場 DURABILITY.json，收尾先 syncfs 再算 SHA256SUMS）

磁碟上限 合計 13582 MiB（每場 6791 MiB × 2 場）

Serve NOT_USED_WEBCAM

## 第 1/2 場 · joint · tdm3_ota_demo_demo_day_shim_20261229_P3PDUA_A2_boot1_1798482703276501651

開機後 3.412 s 開始（RF 授權起點 8.258 s）、77.288 s 結束 · 場後檢查 RX_OFF_TRACK_ON

OFFLINE_SHIM · gate PASS · 第 1/2 場 joint · 開機門檻 weak-atten（SNR 中位數 ≥ 20 dB、每窗 EVM ≤ 14%、相位 ±20°；衰減器劣化時的臨時門檻，不併入 standard 開機統計） · 版本 tuned（demo_prep_007：重解、移動強度顯示、延後寫入含 native、單執行緒 BLAS、RD 與解碼並行） · 寫入 延後（SESSION_END，syncfs PASS 0.008 s，保留 fsync 12 次、略過 1871 次） · 影像來源 USB webcam（test-pattern）· 擷取到顯示 N/A · 擷取到發布 中位數 0.684 s／p95 1.726 s（23 張） · 中斷 0 次 · COMPLETE

OTA demo · 換線 yes · 幾何 loopback shim, no RF (demo-day-joint --webcam 12/29) · 64 窗 · 空 burst 0（連續上限 10）

COMM CRC · 失敗 0／23（0.0%）· 連續最大 0（連續 5 次停場）

A2 TRACK · 授權 yes · pre PASS（OFF K=2，DISABLED） · set PASS（ON K=2，SEARCH） · post PASS（ON K=2，SEARCH） · Δ misses 0、losses 0、early 0、late 0（set→post，只報告）

保留 COMM 1000 組 · 磁碟上限 6791 MiB（60 秒＋續期 1 次 × 300 秒；超過時 DISK_LIMIT 停場）

V3 tdm3_ota_demo_demo_day_shim_20261229_P3PDUA_A2_boot1_1798482703276501651 · 終因 SECONDS_LIMIT

JPEG 23／RD 60／DEGRADED 0／取代 36

JPEG ingress → 發布總年齡 平均 0.977 s，p95 1.659 s，最大 6.196 s (n=23)，未配對 0 張

全場 JPEG 發布間隔 N/A (n=0)

暖態 JPEG 發布間隔 平均 0.949 s，p95 1.046 s，最大 1.137 s (n=21)

RX enabled after False · Serve NOT_USED_WEBCAM

記錄器退出 {'uart': 0, 'pcap': 0}

## 第 2/2 場 · tdm · tdm3_ota_demo_demo_day_shim_20261229_P3PDUA_A2_boot1_1798482781332065404

開機後 77.853 s 開始（RF 授權起點 82.971 s）、152.232 s 結束

OFFLINE_SHIM · gate PASS · 第 2/2 場 tdm · 開機門檻 weak-atten（SNR 中位數 ≥ 20 dB、每窗 EVM ≤ 14%、相位 ±20°；衰減器劣化時的臨時門檻，不併入 standard 開機統計） · 版本 tuned（demo_prep_007：重解、移動強度顯示、延後寫入含 native、單執行緒 BLAS、RD 與解碼並行） · 寫入 延後（SESSION_END，syncfs PASS 0.018 s，保留 fsync 12 次、略過 4107 次） · 影像來源 USB webcam（test-pattern）· 擷取到顯示 N/A · 擷取到發布 中位數 0.529 s／p95 1.214 s（56 張） · 中斷 0 次 · COMPLETE

OTA demo · 換線 yes · 幾何 loopback shim, no RF (demo-day-joint --webcam 12/29) · 64 窗 · 空 burst 0（連續上限 10）

COMM CRC · 失敗 0／56（0.0%）· 連續最大 0（連續 5 次停場）

A2 TRACK · 授權 yes · pre PASS（OFF K=2，DISABLED） · set PASS（ON K=2，SEARCH） · post PASS（ON K=2，SEARCH） · Δ misses 0、losses 0、early 0、late 0（set→post，只報告）

保留 COMM 1000 組 · 磁碟上限 6791 MiB（60 秒＋續期 1 次 × 300 秒；超過時 DISK_LIMIT 停場）

V3 tdm3_ota_demo_demo_day_shim_20261229_P3PDUA_A2_boot1_1798482781332065404 · 終因 SECONDS_LIMIT

JPEG 56／RD 60／DEGRADED 0／取代 4

JPEG ingress → 發布總年齡 平均 0.604 s，p95 0.808 s，最大 6.011 s (n=56)，未配對 0 張

全場 JPEG 發布間隔 平均 0.972 s，p95 1.045 s，最大 1.096 s (n=55)

暖態 JPEG 發布間隔 平均 0.979 s，p95 1.045 s，最大 1.096 s (n=54)

RX enabled after False · Serve NOT_USED_WEBCAM

記錄器退出 {'uart': 0, 'pcap': 0}
