# P3.1 與 P3+ 上板換卡

現場順序、逐段授權與驗收請見[分層上板清單](LAB_STAGED.md)。這份清單供已獲當次寫卡授權的操作者使用。P31 更換 app；P3P 沿用 P31 app，加上有限 replay、32-bit 完成計數與 RX 開窗時間。每趟流程從原卡開始，完成後還原原卡；兩個映像各用一個全新的 Host 收據目錄。現行可用映像、路徑與完整 SHA 以 [images.json](images.json) 為準。工具遇到尚未登記的映像會停止。

## 1. 寫入、K1 與冷開機

先確認板卡斷電、無人使用及 FAT 分割區 UUID。`images.json` 已登錄 P31、P3P、P3PD、P3PDU。下方以 P31 示範；使用其他映像時，在執行區塊前一併替換 **區塊內的** `IMAGE=P31` 與 `L=results/p31_card_lab_001`，使其對應當次授權的映像及新目錄。P3PDU 的映像與本次 K1 預期值見 [P3PDU 驗證清單](P3PDU.md)。下列 Bash 區塊於子專案目錄執行。先將 `L` 換成本次唯一的 lab 目錄，`M` 換成操作者核對過的掛載點。原卡 UUID 須為 `15FA-1B2F`。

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

依原 runbook 核對接線、10 dB conducted 衰減、乙太網與 UDP 埠。P31 先記錄冷開機與基本命令的連續回覆，再按 S1 做一框並保存完整 raw、CRC 和結束時的 RX 狀態。P31 及 P3P 預設 N=0 都須完成 S1 和 S2。另行授權的 N=3 使用 replay 模式，將三次播放計入 RF 上限。記錄 Host 收據、失敗當下的 UART、pcap 與已完成的 grid 數。

若本次另獲 conducted 授權，`authorize` 與 `run` 使用同一個 run ID、秒數與 grid 上限。傳入這次 K1 收據，不沿用 P0 原卡的確認選項。使用包含本次映像 SHA 的 Host build。任何中途換卡或重啟都須重新確認 session。

```bash
RID=P31_LAB_S1_001
B=results/p3p_burst_build_002
"$PY" scripts/p3-session authorize --output "$L/S1_AUTH.json" --run-id "$RID" \
  --session-id "$RID" --operator "$USER" --max-seconds 60 --max-grids 1 \
  --card-readback "$L/put_K1.json"
"$PY" scripts/p3-session run --run-dir "$L/S1" --build "$B" --authorization "$L/S1_AUTH.json" \
  --run-id "$RID" --grids 1 --max-seconds 60 --priming PER_GRID
"$PY" scripts/p3-session decode --run-dir "$L/S1" --output "$L/S1_decode"
"$PY" scripts/p3-session metrics --run-dir "$L/S1" --output "$L/S1_METRICS.json" --decode "$L/S1_decode"
```

測 P3P 時改用新的 `RID` 與 `L`。上述 Host build 含 P31 和 P3P 兩個 SHA。S1 失敗時依原 runbook 停止並保存 `P3_SESSION_RECEIPT.json`；原卡還原與後續 RF 各自依操作者授權執行。

### P3P 的新寄存器讀回

只在 K1 確認為 P3P 的冷開機上做以下讀回。每次由同一個 Host 控制端操作；使用獨立讀回工具時，等 native session 釋放命令埠再接手。P31 的兩個 slave 僅解碼低四位，在 P31 存取新位移會落到舊暫存器。

| 觀察時點 | 應記錄的值 |
|---|---|
| S1 啟動前、尚未上傳 | UPS 的 `0xB000C010`（要求播放次數）與 `0xB000C018`（RF 域採用值的回讀）預設皆為 0，代表每次上傳播放一框。 |
| 同一 TX reset epoch 內 | `0xB000C014` 為 DONE32，差值按 32-bit 取模。與 native 紀錄的每次實際 TX 核對，包含 priming。若 session 的 reset 跨越讀回區間，另記起始點。 |
| RX 收到開窗事件時 | `0xB0009010` bit 0 為 1 時，依序讀 `0xB0009014/18/1C` 得到 head 的 seq、tick low、tick high。先保存完整記錄，再向 `0xB0009020` 寫 1 取走此筆。`0xB0009024` 為此 ADC epoch 的遺失筆數。POP 回覆遺失時先讀 seq 確認，避免跳過兩筆。 |

S1 與 S2 的相容性回歸均使用 N=0。兩者通過後才可另取 N=3 授權。`--replay-copies 3` 會等待 applied N=3、上傳一次並檢查同 epoch 的 DONE32 差值為 3，測試後恢復 N=0 並讀回。完整命令與逐窗收據見[分層上板清單](LAB_STAGED.md)。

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

對應接手指令第 4 項。P31、P3P 已登記在 [images.json](images.json)。[Host build 002](../../results/p3_candidate_session_build_002/BUILD_RECEIPT.json) 接受這兩個候選的 SHA，[P3 session 離線基本回歸](../../results/p3_card_tests_001/native_final/P3_SESSION_TEST_RECEIPT.json) 共 14/14 PASS。在隔離的 Host 檔案系統副本，各執行 put、O_DIRECT 讀回、restore 與再次 O_DIRECT 讀回。兩者皆回到原卡的 12/12 個檔案。[兩個映像的離線換卡收據](../../results/p3_card_tests_001/REGRESSION_P31_P3P.json) SHA-256 `7b98df44dfc61f994b49240475ca8bc02dfb70621e92743bc3216702db9524a7`。實際 SD 卡、卸載、BOOT 冷開機及 RF 結果由 lab 另存。
