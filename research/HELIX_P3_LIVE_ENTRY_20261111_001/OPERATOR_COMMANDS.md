# P3 比較入口操作命令

本輪僅交付入口。以下部署、現場確認與 receive 命令**沒有執行**；每一版須另有當次部署／RF 授權。兩版不能沿用 E1 campaign 或先前開機 session。

## 1. 本機檔案檢查與準備：不連板、不讀狀態、不 RF

```bash
cd /home/lab609/HELIX_Project_My_Develope
entry=./research/HELIX_P3_LIVE_ENTRY_20261111_001/helix-p3-live
comparison=./results/p3_comparison_20261111_001

"$entry" check
"$entry" prepare --output "$comparison"
```

`comparison` 必須是不存在的新目錄。prepare 產生兩份未授權 campaign：`e81_campaign`、`p3_campaign`，各兩批 C0→C1→C2。check 只讀本機檔案，不會 ping、開 socket、讀 UART、碰 RFDC 或執行 Host live preflight。

## 2. 原 e81 部署邊界：另行授權後才操作 SD

先顯示要部署的封存檔案；這條只是本機資訊，不部署：

```bash
"$entry" deployment-info --version e81
```

若使用既有 SD／BOOT.bin 更換方式，必須由操作者確認真正的 BOOT 分割區掛載點。以下命令會**寫入 SD**，不屬於本輪執行範圍；不要以硬碟或猜測的 `/dev/sdX` 取代掛載點。

```bash
# 另有部署授權、板卡已停止、SD 已卸離板卡並正確掛載後，手動填入：
BOOT_MOUNT=/media/lab609/REPLACE_WITH_CONFIRMED_BOOT_PARTITION
boot=/home/lab609/HELIX_Project_My_Develope/research/HELIX_RX72_PSS_RESET_UNCACHED_BUILD_001/artifacts/BOOT_HELIX_RX72_PSS_RESET_UNCACHED_001.bin
expected=e81b2d74806917406c11ce3c1ce6aeafae9410b5c43582d000025cba89ecb902

(
  set -euo pipefail
  mountpoint -q -- "$BOOT_MOUNT"
  test "$(sha256sum "$boot" | cut -d ' ' -f 1)" = "$expected"
  backup="$comparison/SD_BOOT_before_e81.bin"
  test ! -e "$backup"
  cp -- "$BOOT_MOUNT/BOOT.bin" "$backup"
  cp -- "$boot" "$BOOT_MOUNT/BOOT.bin"
  sync
  test "$(sha256sum "$BOOT_MOUNT/BOOT.bin" | cut -d ' ' -f 1)" = "$expected"
)
```

依既有流程卸載 SD、裝回板卡並啟動 e81；本入口不自動 reboot、不操作 JTAG。`REPLACE_WITH_CONFIRMED_BOOT_PARTITION` 是未填寫的佔位值，不能直接使用。

## 3. 原 e81 現場確認：只保存操作者聲明

確認實際已啟動上述 e81、固定 TX 10 dB、RX 額外 0 dB、總 10 dB conducted、TX 已停、板卡獨占、專網與 UART 就緒。用本次**真正的新開機 session** 取代下方值：

```bash
e81_session=YOUR_CONFIRMED_NEW_E81_SESSION

"$entry" confirm-board --version e81 \
  --campaign "$comparison/e81_campaign" --session "$e81_session" \
  --boot-sha e81b2d74806917406c11ce3c1ce6aeafae9410b5c43582d000025cba89ecb902 \
  --conducted --tx-pad-db 10 --rx-added-pad-db 0 --total-attenuation-db 10 \
  --physical-confirmed --tx-stopped --exclusive-board --network-uart-ready
```

confirm-board **不讀板卡**，只將現場／部署聲明綁到此 campaign。`YOUR_`／`PENDING`／`EXAMPLE` session 會被拒絕；不可為過 gate 虛填接線、BOOT 或 session。

## 4. 原 e81 RF 收發：另一次明確 RF 授權後才執行

請在 Ubuntu 原生終端機執行。這條會讀 UART、啟動被動 PCAP、連板並真正收發；必要時 sudo 只在原生終端機提示：

```bash
"$entry" receive --version e81 \
  --campaign "$comparison/e81_campaign" --session "$e81_session" \
  --authorize-rf
```

固定 R1 C0→C1→C2、R2 C0→C1→C2；各批擷取完才統一解碼。每版上限 6 acquisition／12 TX／6 RX／0 retry／0 ILA acquisition。結束後不播放、不換 BOOT、不啟動 P3。

若出現 STOP、程序中斷或缺少收據，不重用此 campaign，不執行第二次 receive。未開始項目不計 CRC FAIL。P3 版本只有在原 e81 的六次完整執行結束後才能進入；若原版被停止，應先處理該停止與新授權，不能假造 COMPLETE。

## 5. P3 部署與確認邊界：停 TX，另行授權、更換 BOOT、新 session

```bash
"$entry" deployment-info --version p3
```

確認 TX 停止後，依步驟 2 的既有 SD 程序更換。此命令會寫 SD，**本輪不執行**：

```bash
# BOOT_MOUNT 必須重新確認為實際 SD 的 BOOT 掛載點。
boot=/home/lab609/HELIX_Project_My_Develope/research/HELIX_P3_INTEGRATED_BUILD_20261110_001/artifacts/BOOT_HELIX_P3_GRID_PRELOAD_E81_001.bin
expected=867e2b05b92118efc8bca96a351a74ff835b2c5ee69c0ad373a0cfb6fec29a28

(
  set -euo pipefail
  mountpoint -q -- "$BOOT_MOUNT"
  test "$(sha256sum "$boot" | cut -d ' ' -f 1)" = "$expected"
  backup="$comparison/SD_BOOT_before_p3.bin"
  test ! -e "$backup"
  cp -- "$BOOT_MOUNT/BOOT.bin" "$backup"
  cp -- "$boot" "$BOOT_MOUNT/BOOT.bin"
  sync
  test "$(sha256sum "$BOOT_MOUNT/BOOT.bin" | cut -d ' ' -f 1)" = "$expected"
)
```

重新啟動 P3 後，重新確認相同 10 dB conducted、專網／UART／獨占條件，以另一個新 session 綁定：

```bash
p3_session=YOUR_CONFIRMED_NEW_P3_SESSION

"$entry" confirm-board --version p3 \
  --campaign "$comparison/p3_campaign" --session "$p3_session" \
  --boot-sha 867e2b05b92118efc8bca96a351a74ff835b2c5ee69c0ad373a0cfb6fec29a28 \
  --conducted --tx-pad-db 10 --rx-added-pad-db 0 --total-attenuation-db 10 \
  --physical-confirmed --tx-stopped --exclusive-board --network-uart-ready
```

兩版 session 相同時會拒絕。P3 狀態暫存器的 `D3` signature 只識別控制介面，不能用來代替 BOOT SHA／部署聲明。

## 6. P3 RF 收發：另一次明確 RF 授權後才執行

```bash
"$entry" receive --version p3 \
  --campaign "$comparison/p3_campaign" --session "$p3_session" \
  --authorize-rf
```

完成後停在此版，不自動切回 e81。P3 fault／starvation／completion deadline／狀態保存失敗都是整份 campaign STOP；不新增 reset 或 retry。一般 timeout 只有 P3 完成與故障收據健康才可繼續。需要回退時，重新取得部署授權，使用原 e81 BOOT 與原版入口、新 session、新 campaign。
