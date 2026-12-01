# P3.1 與 P3+ 上板換卡

P0 原卡採 [原 runbook](RUNBOOK.md)。這份清單供已獲當次寫卡授權的操作者使用。P31 更換 app；P3P 沿用 P31 app，加上有限 replay、32-bit 完成計數與 RX 開窗時間。每趟流程從原卡開始，完成後還原原卡；兩個映像各用一個全新的 Host 收據目錄。現行可用映像、路徑與完整 SHA 以 [images.json](images.json) 為準。工具遇到尚未登記的映像會停止。

## 1. 寫入、K1 與冷開機

先確認板卡斷電、無人使用及 FAT 分割區 UUID。只選 `P31` 或已登記的 `P3P`。下列 Bash 區塊於子專案目錄執行。先將 `L` 換成本次唯一的 lab 目錄，`M` 換成操作者核對過的掛載點。原卡 UUID 須為 `15FA-1B2F`。

```bash
set -euo pipefail
PY=/home/lab609/.venv/bin/python3
IMAGE=P31
M=/mnt/sd
L=results/p31_card_lab_001
mkdir -- "$L"
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M"
findmnt --mountpoint "$M" -o SOURCE,UUID,FSTYPE,OPTIONS
"$PY" -B runbooks/p3_p0/card.py put "$IMAGE" "$M" "$L"
"$PY" -B runbooks/p3_p0/card.py check-put "$IMAGE" "$M" "$L"
sudo umount "$M"
if findmnt --mountpoint "$M"; then exit 1; fi
```

`put` 沿用 b41_card 的完整 12 檔原卡核對、Host 備份與驗證、臨時檔 fsync、同一 FAT 上 rename，以及整卡清單比較。`check-put` 另以 `dd iflag=direct` 重讀 BOOT，產生 `put_K1.json`。任何 SHA 不符、direct I/O 不支援、卡片狀態改變或卸載失敗，立即停止並保留當時輸出與備份。確認 `sudo umount` 成功再將卡插入已斷電板卡。先啟動 UART 紀錄，再冷開機，保留映像 SHA、UART 與開機時間。

## 2. 基本回歸及 session 身分

依原 runbook 核對接線、10 dB conducted 衰減、乙太網與 UDP 埠。P31 先記錄冷開機與基本命令的連續回覆，再按 S1 做一框並保存完整 raw、CRC 和結束時的 RX 狀態。P3P 先用新開機的預設 replay=0 做同一單框回歸。多框 replay 依 P1 寄存器契約另排有界測試；舊 session 的 P3 Guard 按一筆 TX 對一個完成事件計數，正常 camera/session 流程使用單框語意。記錄 Host 收據、失敗當下的 UART、pcap 與已完成的 grid 數。

若本次另獲 conducted 授權，`authorize` 與 `run` 使用同一個 run ID、秒數與 grid 上限。傳入這次 K1 收據，不沿用 P0 原卡的確認選項。使用包含本次映像 SHA 的 Host build。任何中途換卡或重啟都須重新確認 session。

```bash
RID=P31_LAB_S1_001
B=results/p3_candidate_session_build_001
"$PY" scripts/p3-session authorize --output "$L/S1_AUTH.json" --run-id "$RID" \
  --session-id "$RID" --operator "$USER" --max-seconds 60 --max-grids 1 \
  --card-readback "$L/put_K1.json"
"$PY" scripts/p3-session run --run-dir "$L/S1" --build "$B" --authorization "$L/S1_AUTH.json" \
  --run-id "$RID" --grids 1 --max-seconds 60 --priming PER_GRID
```

若 P3P 後於上述 build 建置，請使用收錄 P3P SHA 的新版 Host build，見下方交付紀錄。S1 失敗時依原 runbook 停止並保存 `P3_SESSION_RECEIPT.json`；原卡還原與後續 RF 各自依操作者授權執行。

## 3. 還原與歸還

先停止 session、保存收據與 UART，板卡斷電後取卡。在同一個 shell 使用同一個 `L`、`M`、`IMAGE`，或先重新設定並指向該次原始備份。

```bash
set -euo pipefail
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M"
"$PY" -B runbooks/p3_p0/card.py restore "$IMAGE" "$M" "$L"
"$PY" -B runbooks/p3_p0/card.py check-restore "$IMAGE" "$M" "$L"
sudo umount "$M"
if findmnt --mountpoint "$M"; then exit 1; fi
```

`restore_K1.json` 應列出原卡 BOOT `867e2b05b92118efc8bca96a351a74ff835b2c5ee69c0ad373a0cfb6fec29a28`、12 個檔案及 O_DIRECT。將還原與成功卸載的現場紀錄和本次 UART／pcap 放在同一個 lab 目錄。

## 離線交付紀錄

P31 已登記。Host build 為 `results/p3_candidate_session_build_001`，沿用的 [P3 session 測試](../../results/p3_card_tests_001/native/P3_SESSION_TEST_RECEIPT.json) 共 14/14 PASS。以隔離的普通檔案系統副本實做 put、direct 讀回、restore 和再次 direct 讀回，完整 12 檔符合原清單。[P31 離線換卡收據](../../results/p3_card_tests_001/REGRESSION_P31.json) SHA-256 `52b41a6f77a5530b620c7196ed9751d918b0b64e00cb84d612093da2bed91d49`。實際 SD 卡、卸載與 BOOT 啟動須在 lab 留存紀錄。
