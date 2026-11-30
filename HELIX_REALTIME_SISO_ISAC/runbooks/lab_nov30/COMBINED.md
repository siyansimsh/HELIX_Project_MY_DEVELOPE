# 2026/11/30 ZCU208 合併驗收清單 · Host 候選 001

執行者逐項決定，每個 code block 中的實體動作也逐項執行。先完成 [Quick Start](QUICK_START.md) 的環境與 kit SHA。整晚使用同一份記錄目錄與同一個冷啟目錄。只有本版所列命令屬於這份操作流程；S1.10 跳過。發現非預期 FAIL、來源錯、短包、部分擷取、控制失步或 UART 初始化錯誤，停止當前階段，存證後進 R。禁止另開 session 來重送 ARM。實驗期間勿拔網線、按 SRST 或修改 NCO/VOP。

## 0　資源與身分

與板卡共用者當面確認排他使用及可用時段，把答覆時間、預定結束時間記於 NOTES。檢視其相關工作，不代替對方停止程序。各階段前再查。要求板卡斷電、SD 模式、DAC 有 50 Ω 終端或適當衰減負載、無天線／放大器，拍照。目視正確 PS UART 與卡片；核對 Host `192.168.5.1/24`、enp2s0，開板後須 LOWER_UP／正確路由。記錄 MTU；資料路徑需容納 8192-byte UDP 或現場已確認可用的 IP 重組。

```bash
set -o pipefail
set -o noclobber
L=$(mktemp -d "$PWD/results/nov30_physical_XXXXXXXX")
mkdir "$L/A" "$L/B" "$L/A1"
printf '本次現場根目錄 %s\n' "$L"
ps -u m114064552 -o pid,etime,cmd | tee "$L/shared_processes.txt"
ps -eo user,pid,comm | tee "$L/board_tools.txt"
ss -uanp | tee "$L/udp_ports.txt"
ip -br addr show enp2s0 | tee "$L/addr.txt"
ip -d link show enp2s0 | tee "$L/interface.txt"
ls -l /dev/ttyUSB*
lsblk -o NAME,SIZE,FSTYPE,UUID,LABEL,MOUNTPOINT
for im in A B A1; do "$PY" -IB "$K/images.py" "$im" > "$L/image_$im.json"; done
cat "$L"/image_*.json
```

必須人工檢視三個 `match`。任一 A／B 不符就停止依賴該映像的動作；只有 A1 不符，Stage 1 禁入。若 rec.py、ssh 連板、run_rf_stream／sense、hw_server／XSCT／Vivado 連板，或 10000–10002 在用，停止等候。紀錄合格、共用者同意及操作者授權後才處理 SD。下列 Bash 函數只在被操作員個別呼叫時工作。

```bash
runp() {
  local im=$1 step=$2
  shift 2
  "$PY" -IB "$K/probe.py" --live --session "$L/$im" --image "$im" --step "$step" "$@"
}
bootfile() {
  case "$1" in
    A) echo results/stage0_bitstream_001/boot/BOOT.bin ;;
    B) echo results/stage0b_bitstream_001/boot/BOOT.bin ;;
    A1) echo results/lab_20261130_001/boot/BOOT_A1.bin ;;
    *) return 1 ;;
  esac
}
checkcard() {
  mountpoint -q "$M" && test "$M" != / && test -n "$SD_UUID" &&
    test "$(findmnt -no UUID --mountpoint "$M")" = "$SD_UUID" && test -f "$M/BOOT.bin"
}
putimage() {
  local prev=$1 next=$2 src
  checkcard && test ! -e "$L/$next/sd_readback.json" || return 1
  if [ "$prev" = original ]; then cmp "$M/BOOT.bin" "$L/sd_backup/BOOT.bin" || return 1
  else "$PY" -IB "$K/images.py" "$prev" --readback "$M/BOOT.bin" || return 1; fi
  src=$(bootfile "$next") && "$PY" -IB "$K/images.py" "$next" &&
    cp -- "$src" "$M/BOOT.bin" && sync &&
    "$PY" -IB "$K/images.py" "$next" --readback "$M/BOOT.bin" | tee "$L/$next/sd_readback.json"
}
```

## 1　原卡備份及 UART

板卡斷電後取卡，以 lsblk 的實際 FAT 掛載點與卡片 UUID 填入，人工確認不是系統分割區。TTY 取自現場 PS UART，不變更群組或權限。

```bash
read -r -p 'SD 掛載點 ' M
read -r -p '核對卡片 UUID ' SD_UUID
read -r -p 'PS UART 裝置完整路徑 ' TTY
checkcard && mkdir "$L/sd_backup" && cp -a "$M/." "$L/sd_backup/" &&
  (cd "$M" && find . -type f -exec sha256sum {} +) > "$L/SD_BEFORE.sha256" &&
  (cd "$L/sd_backup" && sha256sum -c ../SD_BEFORE.sha256) | tee "$L/sd_backup_verify.txt"
```

所有項目 OK 且 `BOOT.bin` 有紀錄才寫 SD。每次成功寫入、同步、讀回完整 SHA、卸載才放回板上。另開終端供 UART 專用，先設定與主終端相同的絕對 `L`、`K`、`PY`、`TTY`。下列 logger 為舊版唯讀串口 logger 的固定副本，使用全新檔名；取得設備權限後以實驗室核准的方法執行。看到 logging 才冷開機。Ctrl-C 後回主終端用新版 analyzer。時序摘要僅用作觀察。

## A　BOOT-A，修正前觀察

A SHA `14bfee9a3756a43de7907b22a36683b31d69c283c2bde7073ff435892272cba2`。本段只讀取。板卡未通電時逐步執行：

```bash
putimage original A && umount "$M"
# 專用 UART 終端，插回 SD 後、上電前執行
"$PY" -IB "$K/uart_timestamp.py" log --dev "$TTY" --out "$L/A/uart.tsv"
```

確認 FSBL 2022.2、bitstream 載入交棒、LMK Pass、ADC tile 2／DAC tile 0 active、GPIO initialized，初始 UART 安靜約 10 秒。初始化 ERROR、RFdc Init Failure、異常即停。記錄時間、PS UART 印過的 Address、板端燈號及 MAC。

```bash
ip -s link show enp2s0 > "$L/A/link_before.txt"
runp A A6 read pfs1_id
```

若正確 ID 有回覆，記 S0-1「未重現」，一次附加觀察 `runp A A7 read pfs1_id pfs1_faults pfs1_startup` 後結束 A。若 A6 timeout，依原 A.8 只允許再人工讀同一個 ID 一次：

```bash
runp A A8 read pfs1_id
```

連同 UART 正常、兩次 NO_REPLY、LOWER_UP、無 Address 及鄰居／計數紀錄，記「與 S0-1 假說一致」。若有 UART Address 但 Host 沒收到、回覆值錯誤或鏈路本身異常，記證據不足／異常，不能將 G1 寫成通過。不要在 A 做 RX／TX／ARM。結束 UART 並斷電。

```bash
ip -s link show enp2s0 > "$L/A/link_after.txt"
ip neigh show 192.168.5.128 > "$L/A/neighbours.txt"
"$PY" -IB "$K/uart_review.py" --image A "$L/A/uart.tsv" "$L/A/timing.json"
```

## B　BOOT-B、Stage 0b

B SHA `7a840debc28786ed6b396433c52d79bc6ad4b94ed0431283bf7fb0f10868d340`。斷電取同一張卡、重新掛回 `M`，先驗 A，再寫 B。若掛載點改變重新填寫並核對 UUID。插卡、開 UART、冷開機。

```bash
putimage A B && umount "$M"
# 專用 UART 終端
"$PY" -IB "$K/uart_timestamp.py" log --dev "$TTY" --out "$L/B/uart.tsv"
```

**B2 開機與時脈。** FSBL 2022.2／bitstream／交棒、LMK Pass，留存 LMX 相關輸出與可觀測範圍，ADC20／DAC00 status、ADC DataPathClockStatus=1、兩 tile active、GPIO initialized；初始化 ERROR／RFDC 失敗即停。未直接量到的 LMX lock／絕對 RF 頻率填 UNKNOWN。整晚不透過 XSCT 或探測任意 MMIO 補測。

```bash
ip -br addr show enp2s0
runp B B3 read pfs1_id
ip neigh show 192.168.5.128 | tee "$L/B/neighbours.txt"
runp B B4 read pfs1_id pfs1_version pfs1_status pfs1_faults pfs1_nonce_lo pfs1_nonce_hi pfs1_masks pfs1_words pfs1_startup
runp B B5 read udp_ip udp_gw udp_ifg udp_pkt rfdc_adc2_state rfdc_adc2_status rfdc_dac0_state rfdc_dac0_status
```

B3 ID=0x31534650，有 MAC，Host LOWER_UP；B4 version=0x10000，status／faults／nonce halves／masks=0、words=14，startup=0x53470101 或 0x53470121，記 bit5。B5 UDP 組態留原值；兩 state 低四位=15、兩 status bit3=1。若 B3 無回覆，拍 LED、UART Address 有無、記 ip link 計數與鄰居表，停止還原。A、B 差異包含其他 PL 變更，單組觀察不能獨立歸因 F2。

```bash
runp B B61 rx --split 5
runp B B63 rx --split 4
runp B B7 read pfs1_status pfs1_faults pfs1_startup rfdc_adc2_state rfdc_dac0_state
```

一次只執行一行。B6.1 Split 8 必須 ACK=16 且 65,536 bytes（8×8192）；B6.2 包含在同筆 post。B6.3 RX7.2x 預期 97,440 bytes（11×8192＋7328）；僅 ACK 正確、零 bytes、data timeout 且 post 控制乾淨可記 UNKNOWN 繼續。部分資料、ACK 錯或控制異常停。B6.4 為 B63 同筆 post；B7 與 B4/B5 比較。失聯只能記失聯；若直接讀得 fault/status 則記暫存器原值，再判斷 fence。保存每筆完整 ledger、raw、receipt。停止 UART 後：

```bash
"$PY" -IB "$K/uart_review.py" --image B "$L/B/uart.tsv" "$L/B/timing.json"
```

第 T 節 A/B 各自用可辨識的 app 起始標記到 GPIO init，扣 USB-UART 約 16 ms 與 4.3 ms F2 窗比較。LOW_MARGIN_REPORT／MISSING_MARKERS 保留原始 TSV；T 不列入 G 閘門。初始化錯誤另行判斷。

## G1–G9　逐項簽認

|閘門|必要證據|
|---|---|
|G1|A 已完整觀察，一致或未重現，使用 A 的 UART、兩次無回覆或一次有效回覆與 link 證據。|
|G2|B2 所有冷開機標記、無初始化錯誤。|
|G3|B3 Ethernet、MAC 與 PFS1 ID。|
|G4|B4 全表，faults=0、startup 合法無 fault。|
|G5|B5 兩 tile running／PLL locked。|
|G6|B61 完整，兩次 split 後控制健康。B63 依上列規則可 UNKNOWN。|
|G7|B7 收尾值一致。|
|G8|A、B、A1 檔案三個完整 SHA 都相符，A/B 各自 SD 讀回相符。|
|G9|現場另有 1–1.5 小時、共用者同意繼續。|

將九項、收據路徑、現場時間、操作者、Stage 1 當次授權寫入 `$L/NOTES.md`。任一未滿足，執行 R。Stage 0b 不做手動 writeReg ARM。

## S1　BOOT-A1

S1.0 使用本次空的 `$L/A1`。S1.1–3 板卡斷電、確認同卡現為 B、寫 A1、讀回、卸載、插板、開 UART。預期 A1 SHA `c51b5ad57ed574485648854ace60d9d824907614fc2f45a44a8d59a6d000a868`。

```bash
putimage B A1 && umount "$M"
# 專用 UART 終端
"$PY" -IB "$K/uart_timestamp.py" log --dev "$TTY" --out "$L/A1/uart.tsv"
```

**S1.4** 冷開機。比對 B2，並依序見 A1 firmware 12500000、ATB OK、LMK Pass、兩 tile、GPIO initialized、PFS1 ID／version 正確、status／faults=0、startup tag=0x534701xx、未 armed／fault、owner ready。早期 bit0 可尚未同步；留原值。A1 FATAL、初始化 ERROR、RFDC failure 即停。

**S1.5** 逐步核對 steady-state 與 DMA request/reply。下列成功往返支持 IRQ121／122 對應功能；記 UART DMA errors，無中斷計數時不填直接 IRQ 次數。

```bash
runp A1 S15csr read pfs1_id pfs1_version pfs1_status pfs1_faults pfs1_startup
runp A1 S15wd wd-stat 0 4 5 17 18
```

CSR 應同 B4，state=1、last_faults=fatal_reason=0、17=12500000，18 保留早期 snapshot。17 是韌體常數；timeout 實板量測另列。

**S1.6** 執行 `three-rx` 一次，內含三次獨立 enable／split／trigger、pre/post 及獨立 raw，預期 completed=3、failed=0、unexecuted=0。每筆 ACK=16、65536 bytes、無 UART DMA error。

```bash
runp A1 S16 three-rx
```

**S1.7** 操作者審查上述結果並另授權一次 ARM。pre 全部符合才發送。回覆 0、post armed＋first HB、faults/status=0、RUNNING、統計一致才 PASS。首次 timeout／回覆不明保存 OUTCOME_UNKNOWN，停止，保留 session 的 ARM_ATTEMPT；整個冷啟只許一次。

```bash
runp A1 S17 wd-arm --authorize-arm
```

**S1.8** 驗證 1 秒 toggles 增量 90–110、state=3、max_gap_us≤12000、hist_gt66p7ms／fatal_reason／last_faults=0。保存兩個實值、Host 時間差與統計。

```bash
runp A1 S18 heartbeat
```

**S1.9** 10 分鐘以 Host 單調時鐘排程，每 10 秒一個 RX8，計畫 60 筆。0、120、240、360、480 秒取統計。600 秒 RX 視窗截止，隨即取最後一次累積統計，總期限 604 秒；末次讀取失敗就停止。每次檢查 PFS，另保留每 10 秒的 firmware UART 統計；觀察尾端至停止。要求 60/60、state=3、max_gap_us≤20000、hist_gt66p7ms／fatal_reason／last_faults=0。Ctrl-C 或第一個失敗即停，依已完成／失敗／中斷／未執行計數存證，直接 S1.12 與 R。

```bash
runp A1 S19 stress
```

**S1.10 首次 conducted TX**　此候選填「TX 未做／Q3 BLOCKED」。Q1 暫定 HFB_DAC_02 → HFB_ADC_02，現場確認實際接頭；Q2 TX 10 dB、RX 加 0 dB；Q3 新短序列，已完成 Host fixture；Q4 期望頻點峰值／噪聲 ≥20 dB；Q5 原 DAC 設定，不寫 VOP/NCO，無天線或放大器。另需確認輸入功率、接頭、可靠的停止、頻點與當次 TX 授權。此 kit 沒有可連板的 TX 工具。本步跳過不否定既有 RX／心跳結果。

**S1.11** 最後才可另授權破壞性測試。保留完整 UART 至最後報告，先一筆 60 ms；檢查 reply=0、仍 armed/RUNNING、faults=0、pause_count 增一，記 max_gap_us、toggles、時間。60 ms 未通過就停；再由操作者決定是否執行 150 ms 一次。

```bash
runp A1 S111a pause 60 --authorize-pause
```

```bash
runp A1 S111b pause 150 --authorize-pause
```

150 ms 後只做工具內的一次控制觀察。NO_REPLY 保存為 UNKNOWN；UART reason=8 支持 IRQ136 handler，reason=7 支持 status detection。記錄每個 pause 請求／回覆／觀察各幾次，Host 經過時間、UART 原始時間、最後 heartbeat、是否見到 FATAL。A1 低優先級任務可每 10 秒才報 FATAL，保留至少一個報告週期及實際等待時間。無硬體 timestamp 的真正停跳長度與 100 ms 精確觸發時刻填 UNKNOWN。不要為取得數字重跑。意外 reason 或 150 ms 後仍能健康回應要明記 FAIL。

**S1.12／R** 停 UART、保全資料、斷電，若從 A 或 B 提前停止則用對應 UART 檔。先前故障點與理由保留於 NOTES。

```bash
"$PY" -IB "$K/uart_review.py" --image A1 "$L/A1/uart.tsv" "$L/A1/timing.json"
```

斷電取卡、插回 Host、確認原卡後，只換回原 BOOT.bin。已備份且完整，才可還原。任何核對失敗先停、保留卡與備份並通知持有人；不要重新格式化。

```bash
checkcard && (cd "$L/sd_backup" && sha256sum -c ../SD_BEFORE.sha256) &&
  cp -- "$L/sd_backup/BOOT.bin" "$M/BOOT.bin" && sync &&
  (cd "$M" && sha256sum -c "$L/SD_BEFORE.sha256") | tee "$L/SD_RESTORED.txt"
```

全部 OK 之後 `umount "$M"`，插回原板、不上電，記歸還時間並通知共用者。保存現場證據根目錄與所有失敗紀錄。
