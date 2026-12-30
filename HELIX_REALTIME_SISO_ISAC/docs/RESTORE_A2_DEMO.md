# 在另一台機器還原 A2 demo

原始碼在 git；執行檔、映像與部分輸入資料在兩個備份包。
**限制：** 兩包都已解壓並逐檔核對 SHA-256，但還沒有在另一台機器上實際還原或上板。檔案清單來自編譯相依與 2026-12-24 的 session 紀錄，可能還有遺漏。

## 1. 備份包內容

| 備份包 | 內容 | 解壓後 |
|---|---|---|
| `helix_demo_backup_20261230.tar.gz`<br>SHA-256 `cf0f6ece6323fc8ea3dfa8389d1b7732e0c90481e200a5eba8f991063f78064c` | `native_joint2`、`native_tuned`、`native_a2`（原始碼、執行檔、.o）；`p3pd_build_003/src`；A2 的 `BOOT_P3PDUA_A2.bin` 與 `a2.bit`；`libHELIX.a`；離線 shim；寫卡收據 `put.json`、`put_K1.json` | 約 84 MB |
| `helix_demo_backup2_20261230.tar.gz`<br>SHA-256 `f52799265193e58278116b140273a6fd54c1359b92994f3d46e244a6747485b8` | 連結 Host 用的 5 個 .o；camera encoder 與 decoder 的 profile（.mat 等）；`frame101_Waveform_0.bin`；FSBL、PMUFW、app ELF；`a2_routed.dcp`；原卡備份 `sd_backup/`；韌體 BSP（`HELIX_fw/`） | 約 513 MB |

## 2. 解到哪裡

程式、收據與執行檔內都寫死了絕對路徑，請使用相同位置：

- repo：`/home/lab609/HELIX_Project_My_Develope`（branch `feature/realtime-siso-isac`）
- BSP：`/home/lab609/HELIX_fw`

兩包各有一份 `SHA256SUMS`，所以先分別解到暫存目錄核對，再複製。`cp -n` 不會覆蓋既有檔案。

```bash
REPO=/home/lab609/HELIX_Project_My_Develope
for n in helix_demo_backup_20261230 helix_demo_backup2_20261230; do
  mkdir "$n" && tar -xzf "$n.tar.gz" -C "$n" && (cd "$n" && sha256sum --quiet -c SHA256SUMS) || break
  for d in HELIX_REALTIME_SISO_ISAC research results; do
    if [ -d "$n/$d" ]; then cp -an "$n/$d" "$REPO/"; fi
  done
  if [ -d "$n/HELIX_fw" ]; then cp -an "$n/HELIX_fw" /home/lab609/; fi
done
```

## 3. 需要自行安裝的軟體

括號內是原主機的版本。

| 用途 | 軟體 |
|---|---|
| 作業系統 | Ubuntu 22.04 |
| Host 程式 | Python 3.10，venv 放在 `/home/lab609/.venv`，安裝 numpy（2.2.6）、pillow（12.2.0）、matplotlib（3.10.9） |
| 編碼與解碼 | MATLAB R2025b，裝在 `/usr/local/MATLAB/R2025b`，加上 5G Toolbox 與其相依 toolbox；授權自備 |
| 重建 Host | g++ 11、`libboost-dev`（1.74）、`libssl-dev`（3.0） |
| 上板記錄 | tcpdump |
| Dashboard | Google Chrome |
| 手機當相機時 | Tailscale，需自行登入並設定 |
| USB webcam 當相機時 | GStreamer 1.0（`gst-launch-1.0`） |
| 重建韌體或 BOOT | Vitis 2022.2，裝在 `/home/lab609/Xilinx/Vitis/2022.2` |
| 由 `a2_routed.dcp` 重新產生 bitstream | Vivado 2022.2 與可用於 ZCU208 元件的授權 |

只使用現成的執行檔與 BOOT 時，不需要最後兩項。

## 4. 還原後

1. 核對 A2 BOOT：`results/rx_tracking_a2_impl_001/route_001/BOOT_P3PDUA_A2.bin`（在 `HELIX_REALTIME_SISO_ISAC/` 下）的 SHA-256 應為 `9a90142c7508421fd3fbf2b5a42f2da285143cf96422ce1e0c4b382a0fdd9334`。
2. 寫卡與還原原卡：見 [A2_ONBOARD.md](../runbooks/p3_p0/A2_ONBOARD.md)。原卡的 `BOOT.bin` 是 `867e2b05…`，在 `results/p3_card_a2_ota_20261215_001/sd_backup/`。
3. 備份中的 `put_K1.json` 只對應原本那張卡。換卡或重新寫卡後，要改用新的收據。
4. demo 流程：見 [DEMO_DAY_CHEATSHEET.md](../runbooks/p3_p0/DEMO_DAY_CHEATSHEET.md)。每次寫卡、上電與發射 RF 都要當場授權。
