# A2（RX tracking）上板驗收

本文件寫給當班操作者，說明 A2 BOOT 上板驗收的流程。本文件的準備工作都在離線完成：沒有連板、沒有寫卡、沒有發射 RF。寫卡、冷開機與每一段 RF 都要另取當次授權。驗收有三種做法：

- **單次開機（第 2A 節）**：只冷開機一次。開機關卡在上電預設的 OFF 下執行，這就是實板的 OFF 檢查。接著在 V3 作答前把 A2 切到 ON 並讀回，然後跑 900 秒、累積至少 300 個 SENSE burst。
- **A2 OTA（第 2B 節，12/10 晚新增）**：只冷開機一次。在 conducted 下過開機關卡，接著設 ON、換天線，跑 OFF、WALK、OFF 三場 64 窗 OTA。
- **完整版（第 3、4 節）**：冷開機兩次。
  - 開機 A（OFF）：照 12/09 P3PDUA 的方式跑一整場 session，比對兩者行為一致。
  - 開機 B（ON）：與單次開機相同。

第 0 節的 Host 改動已於 2026-12-10 套用，並通過離線測試（第 0 節末）。只有映像名稱為 `P3PDUA_A2` 時才會選用新的 native；`P3PDUA` 仍用原有的 binary。

| 項目 | 值 |
|---|---|
| BOOT | `results/rx_tracking_a2_impl_001/route_001/BOOT_P3PDUA_A2.bin`，SHA-256 `9a90142c7508421fd3fbf2b5a42f2da285143cf96422ce1e0c4b382a0fdd9334` |
| 與 P3PDUA 的差異 | FSBL／PMUFW／APP 與 P3PDUA `af817d3b…` 逐 byte 相同，只有 PL 不同（[BOOT_MANIFEST.json](../../results/rx_tracking_a2_impl_001/route_001/BOOT_MANIFEST.json)） |
| ILA 探針檔 | `results/rx_tracking_a2_impl_001/route_001/a2.ltx`，SHA-256 `53ba730143924d49da0b16567194c5e865c3b3ab428af89990db48f0c6ba53f2` |
| 映像名稱（預定） | `P3PDUA_A2` |
| 卡片 | 沿用 UUID `15FA-1B2F` 那張卡，流程與 P3PDUA 相同 |

## 0. 接上 A2 的最小改動（#1–8 已套用，#9 不做）

A2 沒有改動任何 Host 會用到的既有暫存器位址或意義：開機關卡讀的 19 個 CSR、R0／R1、stamp FIFO（0xB0009010–0x24）和 DONE32 都不變。上電後 TRACK_CFG＝2，也就是 OFF、K=2，此時 PL 的行為與 P3PDUA 相同（[OFF 等價證據](../../results/rx_tracking_a2_impl_001/wrapper_sense_parent/RECEIPT.json)）。

阻礙在於「映像身分」：好幾處用映像名稱或 SHA 做白名單，native 主程式還在**編譯時**把映像登錄寫死。下表是讓 A2 BOOT 能通過寫卡、開機關卡與 V3 session 所需的最小改動。

| # | 位置 | 目前寫死的內容 | 最小改動 |
|---|---|---|---|
| 1 | [images.json](images.json) | 只登錄 P31～P3PDUA | 新增 `"P3PDUA_A2": {"sha256": "9a90142c…9334", "image": "results/rx_tracking_a2_impl_001/route_001/BOOT_P3PDUA_A2.bin"}`。card.py 的 `put`／`check-put` 直接讀這份登錄，卡片 UUID 不變，card.py 本身不用改。 |
| 2 | `src/helix_isac/capture/p3/build.py:83` | 映像名稱白名單 `('P31','P3P','P3PD','P3PDU','P3PDUA')` | 加入 `'P3PDUA_A2'`。只做 #1 不做 #2，之後任何 Host build 都會因 `invalid P3 image registry` 停止。 |
| 3 | `src/helix_isac/capture/p3/p3_session_main.cpp:67`、`:213`；TDM 副本 `results/demo_prep_003/native_final/p3_session_main.cpp:67`、`:201` | drain 映像只認 P3PD／P3PDU／P3PDUA，TDM 只認 P3PDU／P3PDUA | 這兩處各加 `qualified_image("P3PDUA_A2", sha)`。`:195` 的 ILA 診斷不在驗收路徑上，不需要改。 |
| 4 | native 二進位檔 | `p3_boot_profiles.hpp` 由 build.py 在**編譯時**從 images.json 產生；現有 build 只認得 `af817d3b…` | 用新登錄重建兩份：開機關卡用的 S4 Host（新目錄，比照 `p3pduA_agc_fix_001/host`，連同 `host_tests/HOST.json`），以及 V3 TDM 用的 native（比照 `demo_prep_003/native_final` 的建置鏈）。要經過原本的 localhost／shim 測試，並放在新目錄。 |
| 5 | [boot_gate.py:22](boot_gate.py) | `PROFILES` 只有 P3PDU、P3PDUA | 加入 `'P3PDUA_A2': <#4 的 S4 Host 目錄>`。`host_tests/HOST.json` 的路徑規則（:245）沿用。 |
| 6 | `scripts/p3-session:24`、`:88` | `DRAIN_IMAGES` 與 TDM 檢查只到 P3PDUA | 兩處都加入 `'P3PDUA_A2'`。 |
| 7 | `scripts/demo-day:38`、`:45`、`:72`、`:76` | `check_k1` 只接受 image＝P3PDUA；開機目錄與 session 名稱寫死 `P3PDUA` | 新增 `--image {P3PDUA,P3PDUA_A2}`（預設 P3PDUA），用在 `check_k1` 和命名上，讓 A2 開機的目錄叫 `p3_lab_<日期>_P3PDUA_A2_boot<i>`。`--k1` 的預設值（`:31`、`:444`）不變，A2 由操作者明確傳入。 |
| 8 | `results/demo_prep_003/demo.py:227`、`:231` | build 固定為 `native_final`；`proof['image']` 只接受 P3PDU／P3PDUA | `:231` 加入 `'P3PDUA_A2'`；`:227` 指向 #4 的 TDM native。 |
| 9 | ILA（不在本驗收路徑上） | `ila/ila_discover.tcl:6`、`:53` 寫死 `p3pdua.ltx` 與其 SHA `0648ec42…`；`ila/ila_arm.tcl:22–39` 用的探針名稱是 `u_ila_ofdm_input_s00_axis_tvalid` 這種短名稱；`ila_evidence.py:59` 只接受 P3PDUA | 要做 ILA 時：改指 a2.ltx 與 `53ba7301…`；兩個核心的 UUID 不變（DD8886AE…、B4C0FE66…），但 a2.ltx 的探針名稱全部是完整階層名稱（例如 `design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0/U0/b1/s00_axis_tvalid`），觸發條件需要對照改名。a2.ltx **沒有** `s00_axis_tdata[0]` 這條探針（:32 那組觸發無法使用）。u_ila_ofdm_input 探針數 21 → 20，u_ila_rx72_s02s03 探針數 18 → 16。 |

### 套用結果（2026-12-10）

| 項目 | 結果 |
|---|---|
| #1、#2、#3、#5、#6、#7、#8 | 已套用。`src` 的 `p3_session_main.cpp` 與 `scripts/p3-session` 各加入 `P3PDUA_A2`。`demo-day` 新增 `--image`，預設值 P3PDUA。`demo.py` 新增 `--image`，只有 `P3PDUA_A2` 會改用 A2 的 TDM native。 |
| #3 的 TDM 副本、#4 | 不改 `native_final` 與 `p3pduA_agc_fix_001`。新 native 由 [a2_native.py](../../src/helix_isac/capture/p3/a2_native.py) 建在新目錄：以原有 build 的來源與建置命令為基礎，只套用 #3 的修改與新的映像登錄。 |
| S4 Host（開機關卡用） | `results/a2_host_001/host/p3_continuous_session`，SHA-256 `8a8ddce0a1e11b4d9ce501e8b181b098c1609597a3575efcc5262c98ddeeda8c` |
| TDM native（V3 用） | `results/a2_host_001/tdm/p3_continuous_session`，SHA-256 `74912e4d4154e61c6f749b6fe6b85ffcff3895d6d20dadee0f53a10ed1f6f1d8` |
| 建置鏈對照 | 用同一支腳本加 `--control` 重建時，產出與原 binary 逐 byte 相同（S4 `36e03ef1…`、TDM `103d0ded…`），可見新 binary 與原 binary 的差異只來自 A2 的改動。 |
| P3PDUA 路徑 | `native_final` 與 `p3pduA_agc_fix_001/host` 都沒有改。原 S4 Host 的 localhost 測試在新程式碼下 PASS，而且仍然拒絕 A2 的 SHA（[收據](../../results/a2_host_001/regression/p3pdua_host_tests/HOST.json)）。 |
| A2 S4 Host 測試 | PASS：登錄 6 個映像，drain 名單含 A2，s4 16、s5 64、rdgui 48（[收據](../../results/a2_host_001/host_tests/HOST.json)） |
| P3PDUA shim 回歸 | `test-demo-day --case expiry` PASS；V3 `test_leases` PASS；`test_native_wait` 在主機負載 8.9 時第一次以 SECONDS_LIMIT 失敗（45 秒內只跑完 19 個 burst），負載下降後重跑 PASS（[v3_native_wait_002](../../results/a2_host_001/regression/v3_native_wait_002/TDM_RECEIPT.json)，使用 `native_final`）。 |
| 全套 Host 單元測試 | 1131 項。1 項 FAIL、8 項 ERROR，全部是既有問題：2 項 test_runner 的 cli.py SHA 釘選問題（已列在 unresolved）；6 項是 python3.10 身分不符（12/08 apt 自動升級，3.10.12-1~22.04.19）；1 項是 x86_64-linux-gnu-as 身分不符。這些都與本次改動無關（[收據](../../results/a2_host_001/regression/HOST_TESTS.json)）。 |
| A2 shim 乾跑 | PASS（[收據](../../results/a2_host_001/A2_SHIM_DRYRUN.json)），共 15 項檢查。這一場是 `demo-day --image P3PDUA_A2` 的 OFFLINE_SHIM，配上 TRACK_CFG 的迴路模型，驗證以下順序：開機關卡結束、SERVE_READY 之後，V3 作答前沒有 native、沒有 P3_SESSION_CONFIG、UDP 10000 沒有人 listen → `a2_track.py read --expect off` → `set --mode on` → 作答 → session 使用 A2 TDM native → 結束後 `read --expect on` → judge。shim 的 SENSE 30 個，間隔 450／450 全部精確。 |
| A2 OTA native（12/10 晚補） | `results/a2_host_001/ota/p3_continuous_session`，SHA-256 `decdd573d98c4e7c92e438899d930148e934c526fd3fcf1115c46abee24adb17`。由 `a2_native.py tdm --ota` 建置：以 `native_ota` 為基礎，只加上 #3 的修改與新的登錄。`--control` 重建、以及 `build.py --ota` 照原設定重建，產出都與 `native_ota` 逐 byte 相同（`0cc781f7…`）。`demo.py --ota --image P3PDUA_A2` 會選用這份 native；`--image P3PDUA` 的 OTA 路徑不變。 |
| A2 OTA shim 乾跑 | PASS（[收據](../../results/a2_host_001/ota_dryrun_002/A2_OTA_SHIM_DRYRUN.json)），流程見第 2B 節。001 那次在 `--boot-dir` 探測時 FAIL，原因是 shim 開機關卡缺 `receipt` 欄位，屬於乾跑腳本本身的錯誤，收據保留。 |
| 實板 conducted | **未驗證**。本節所有結果都只來自 localhost／shim。 |

不需要改的部分：
- `card.py`：映像從 images.json 讀取，UUID 與 12 檔清單不變。
- `boot_gate.py` 的 19 個 CSR 判準與 S4 品質判準：A2 沒有動到這些位址；OFF 是上電預設值，開機關卡就在 OFF 下執行。
- R0=10392、R1=30945：由 session 開頭寫入，A2 ON 時在 PL 內部改用 10396 個 RAM word，Host 不用跟著改。
- stamp 配對與 RD 程式：ON 模式發布的 stamp 是 M+32，Host 只用相對 tick，不受影響。

## 1. A2 追蹤設定（Host 端）

Host 端原本沒有任何程式會寫 0xB0009028–0x34，所以新增了一個最小工具 [a2_track.py](a2_track.py)。它跟 native session 用同一組文字命令（`readReg`／`writeReg`，UDP 10000），只寫 TRACK_CFG 這一個暫存器，結果以新檔收據保存。

| 位址 | 名稱 | 內容 |
|---|---|---|
| 0xB0009028 | TRACK_CFG | bit 0＝enable，bit [2:1]＝K−1。上電＝2（OFF、K=2）。讀回值是 AXI 端的 shadow。 |
| 0xB000902C | TRACK_STATE | [2:0] RF 端已套用的設定；[4:3] 追蹤器狀態（DISABLED／SEARCH／TRACKING／PACKET_BUSY）；[7:5] 連續 miss；[8] cadence fault。上電＝0x002。 |
| 0xB0009030 | TRACK_COUNT | [31:16] losses，[15:0] misses |
| 0xB0009034 | TRACK_OFFSET | [31:16] late，[15:0] early |

| 模式 | 寫入值 |
|---|---|
| OFF | 2（K=2） |
| ON | 3（K=2）。XSim N=1／2／16／64 用的就是這個值。 |

RF 端只在 TX 閒置、封包路徑閒置時才套用新設定。另外，若 R1≠30945 或 R0>16379，enable 會被清掉。所以冷開機剛上電（R0=R1=0）時寫 ON 不會生效，要等開機關卡的 S4 寫入 R0／R1 之後再設定。

這個工具必須在**沒有 session 占用 UDP 10000** 時執行；port 被占用時 bind 會直接失敗。PASS 的條件是：TRACK_CFG 讀回等於寫入值，而且 TRACK_STATE[2:0] 等於預期值。

離線測試：[test_a2_track.py](test_a2_track.py) 用迴路模型照 [csr_002](../../results/rx_tracking_a2_impl_001/csr_002/RECEIPT.json) 的測試台順序跑 18 項，全部 PASS（[收據](../../results/a2_onboard_prep_001/TRACK_CLI_TEST.json)）。涵蓋：

- 上電值；
- R0／R1 寫入前設 ON 不生效；
- TX 作用中暫不套用，TX 閒置後才套用；
- R0=16380 清除 enable；
- K=1–4 的編碼；
- AXI reset 之後，session 結束後的讀回能抓出設定已被重設；
- 非 A2 映像會 FAIL；
- 命令位元組與 native 完全相同。

## 2. 寫卡與 SHA 核對

**卡片現況**：12/07 在 `results/p3_lab_20261207_P3PDUA_boot1` 把 P3PDUA（`af817d3b…`）寫上卡；那個目錄有 `put.json` 和原卡 867e2b05 的 12 檔備份 `sd_backup`，但沒有 restore 收據。12/08、12/09 都沿用這張卡沒換。`card.py put` 只接受原卡狀態（867e2b05），所以要先從 12/07 的目錄還原原卡，才能放 A2。直接在 P3PDUA 卡上 put A2 會停在 `image/card baseline mismatch`，卡片不會被改動。

本節的整條換卡鏈已在 Host 檔案系統副本上離線演練過，全部 PASS（[收據](../../results/a2_onboard_prep_001/CARD_CHAIN_OFFLINE.json)，腳本 [card_offline.py](../../results/a2_onboard_prep_001/card_offline.py)）。演練用的是真的 `card.py`，只模擬 findmnt 和裝置號；結束時卡片回到與 12/07–12/09 完全相同的 12 檔狀態。

變數說明：`C` 是本次 A2 寫卡的目錄，第 5 節還原時要用；`C7` 是 12/07 的寫卡目錄。restore／check-restore 會在 `C7` 新增 `restore.json` 與 `restore_K1.json`，不會改動既有檔案。這是[候選卡流程](CANDIDATE_CARDS.md)第 3 節的設計：還原時使用同一個目錄。

嚴格版（任何一步失敗即結束 shell）：

```bash
set -euo pipefail
PY=/home/lab609/.venv/bin/python3
M=/mnt/sd
C7=results/p3_lab_20261207_P3PDUA_boot1
C=results/p3_card_a2_20261210_001
sha256sum results/rx_tracking_a2_impl_001/route_001/BOOT_P3PDUA_A2.bin   # 必須是 9a90142c…9334
if ls "$C7"/restore*.json 2>/dev/null; then exit 1; fi
mkdir -- "$C"
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M"
findmnt --mountpoint "$M" -o SOURCE,UUID,FSTYPE,OPTIONS
"$PY" -B runbooks/p3_p0/card.py restore P3PDUA "$M" "$C7"
"$PY" -B runbooks/p3_p0/card.py check-restore P3PDUA "$M" "$C7"
"$PY" -B runbooks/p3_p0/card.py put P3PDUA_A2 "$M" "$C"
"$PY" -B runbooks/p3_p0/card.py check-put P3PDUA_A2 "$M" "$C"
sudo umount "$M"
if findmnt --mountpoint "$M"; then exit 1; fi
K1="$C/put_K1.json"
```

互動版（每步可單獨貼上；失敗時只印出訊息，不會關閉 shell。看到 `STOP` 或 Traceback 就停在那一步）：

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
PY=/home/lab609/.venv/bin/python3; M=/mnt/sd; C7=results/p3_lab_20261207_P3PDUA_boot1; C=results/p3_card_a2_20261210_001; K1="$C/put_K1.json"
```
```bash
sha256sum results/rx_tracking_a2_impl_001/route_001/BOOT_P3PDUA_A2.bin results/p3pduA_agc_fix_001/BOOT_P3PDUA.bin
# 必須依序是 9a90142c…9334、af817d3b…f4cb
```
```bash
ls "$C7"/restore*.json 2>/dev/null && echo "STOP：12/07 已有 restore 收據" || echo ok
mkdir -- "$C" && echo ok || echo "STOP：$C 已存在"
```
```bash
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M" && findmnt --mountpoint "$M" -o SOURCE,UUID,FSTYPE,OPTIONS
# 必須看到 UUID 15FA-1B2F、vfat、rw
```
```bash
"$PY" -B runbooks/p3_p0/card.py restore P3PDUA "$M" "$C7"        # 應印出 restore: verified 12 files, BOOT 867e2b05…
"$PY" -B runbooks/p3_p0/card.py check-restore P3PDUA "$M" "$C7"  # 應印出 K1 PASS 867e2b05…
```
```bash
"$PY" -B runbooks/p3_p0/card.py put P3PDUA_A2 "$M" "$C"          # 應印出 put: verified 12 files, BOOT 9a90142c…
"$PY" -B runbooks/p3_p0/card.py check-put P3PDUA_A2 "$M" "$C"    # 應印出 K1 PASS 9a90142c…
```
```bash
sudo umount "$M"; findmnt --mountpoint "$M" && echo "STOP：仍在掛載" || echo unmounted
cat "$K1"
```

**PASS**：
- 兩個 check 都印出 `K1 PASS`；
- `$K1` 的內容為 `status=PASS`、`method=O_DIRECT`、`image=P3PDUA_A2`、`uuid=15FA-1B2F`、`verified_files=12`、`boot_sha256=9a90142c…9334`；
- `sudo umount` 成功。

任何一項不符就停止，保留輸出與兩個目錄，不要自行重寫。若 restore 成功但 put 失敗，先在卡片仍掛載時用 `sha256sum "$M/BOOT.bin"` 記下卡上的 BOOT，再回報。

## 2A. 單次開機（今晚用）

只冷開機一次：先在 OFF 下過開機關卡，再在 V3 作答前切到 ON。指令順序與 [shim 乾跑](../../results/a2_host_001/A2_SHIM_DRYRUN.json)相同。第 2 節完成後，在同一個終端（終端一）接著做，沿用 `PY`、`C`、`K1`。

1. 上電前確認以下事項：
   - 板卡斷電；
   - 接線為 DAC → 10 dB → ADC，沒有接天線或放大器；
   - 學弟沒有在用板卡；
   - UDP 10000–10002 沒被占用（`ss -uanp | grep -E ':1000[0-2]\b' || echo free` 應印出 free）。

2. 終端一：

   ```bash
   scripts/demo-day --mode conducted --image P3PDUA_A2 --k1 "$K1" --seconds 900 --sense-every 1 --upload-period 1.0
   ```

   終端會印出 `L=…`、`R=…`、`BOOTSESSION=…`。`L` 是這次開機的目錄，`R` 是 session 目錄，把兩者抄到終端二。看到「可以上電」才冷開機。

3. **開機關卡（實板 OFF 檢查）**：判準與 [BOOT_GATE.md](BOOT_GATE.md) 相同。A2 上電時是 OFF，所以開機關卡 PASS 就代表 A2 在 OFF 下的 S4 行為合格。FAIL 時依該文件斷電、冷卻，不要繼續往下。

4. **V3 四題出現時先不要作答**。這時 native 還沒啟動。在終端二逐段執行（互動版，每段可單獨貼上）：

   ```bash
   cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
   PY=/home/lab609/.venv/bin/python3
   L=<終端一印出的 L>
   R=<終端一印出的 R>
   ```
   ```bash
   ss -uanp | grep -E ':1000[0-2]\b' && echo "STOP：UDP 1000x 被占用" || echo free
   ```
   ```bash
   "$PY" -B runbooks/p3_p0/a2_track.py read --expect off --k 2 --output "$L/A2_TRACK_OFF_pre.json" || echo "STOP：OFF 讀回 FAIL，V3 拒答"
   ```
   ```bash
   "$PY" -B runbooks/p3_p0/a2_track.py set --mode on --k 2 --output "$L/A2_TRACK_ON_set.json" || echo "STOP：設 ON FAIL，V3 拒答，不要重試"
   ```

   **PASS** 條件：
   - `A2_TRACK_OFF_pre.json`：verdict 為 PASS，`after.applied` 是 `{enable: false, k: 2}`，`after.profile_nominal` 為 true。
   - `A2_TRACK_ON_set.json`：verdict 為 PASS，`written.value=3`，`after.requested` 與 `after.applied` 都是 `{enable: true, k: 2}`，`after.tracker_state` 為 `SEARCH`。`set` 寫入後會自己讀回，不需要另外讀。

   任何一項 FAIL：在 V3 四題拒答並停止，不要重試寫入。

5. 回到終端一作答。dashboard 的 RD 計數就是 SENSE 數。若接近終點時 SENSE 還不到 300，續期時另答 yes。RD 計數達到 300 以上後，按「停止本場」或讓它跑到 900 秒。

6. 等摘要印出後，在終端二執行：

   ```bash
   "$PY" -B runbooks/p3_p0/a2_track.py read --expect on --k 2 --output "$L/A2_TRACK_ON_post.json" || echo "FAIL：ON 讀回不符，這場不能當 ON 證據"
   ```
   ```bash
   "$PY" -B runbooks/p3_p0/a2_session_judge.py --session on "$R" --gate on \
     --track-pre "$L/A2_TRACK_ON_set.json" --track-post "$L/A2_TRACK_ON_post.json" \
     --session p3pdua_1209_boot1 results/tdm3_phone_day_p3_lab_20261209_P3PDUA_boot1_1796814906699787335 \
     --output "$L/A2_JUDGE.json"
   ```

   - 12/09 boot1 只作為 Doppler 底的 OFF 對照，不在任何閘門內。
   - `--track-pre`／`--track-post` 取兩份收據的 `after` 讀回，報告 misses／losses／early／late 在 session 前後的差值（結果表第二行 `track delta`），只報告、不作閘門。
   - 這四個計數器是 16-bit，會回繞，只在 ADC epoch reset 時歸零，所以差值按 2^16 取模計算。`post < pre` 時標記 `wrapped_or_reset`：僅憑數值無法分辨是回繞還是被歸零。
   - 用 shim 讀回測試的收據：[JUDGE_TRACK_SHIM.json](../../results/a2_host_001/JUDGE_TRACK_SHIM.json)，四項差值都是 0，因為 shim 的模型不會推進計數器。

**單次開機的 PASS 條件**：

- 開機關卡 PASS，`A2_TRACK_OFF_pre.json` PASS（這兩項就是實板 OFF 檢查）；
- `A2_TRACK_ON_set.json` 與 `A2_TRACK_ON_post.json` 都是 PASS；
- `A2_JUDGE.json` 的 `on` 為 PASS；
- 其餘條件同第 4 節的「ON 的 PASS 條件」。

單次開機**沒有**拿 A2 OFF 跑一整場 session 來比對 P3PDUA。若要補這項比對，就是完整版的開機 A。

## 2B. A2 OTA（13 cm 直接接板；OFF、WALK、OFF）

只冷開機一次，依序做：A2 寫卡 → conducted 開機關卡 → 設 a2_track ON → 板子不斷電換天線 → 三場 OTA（OFF、WALK、OFF）→ a2_track 讀回 → 斷電並還原卡。寫卡、開機關卡與每一場 OTA 都要另取當次授權。

整條流程已用 OTA shim 乾跑，結果 PASS（[收據](../../results/a2_host_001/ota_dryrun_002/A2_OTA_SHIM_DRYRUN.json)，腳本 [a2_ota_shim_dryrun.py](a2_ota_shim_dryrun.py)）。乾跑涵蓋以下步驟：

- 換卡鏈：從 `p3_card_p3pdua_20261210_001` 開始，在副本上用真的 card.py 跑完整條鏈；
- 封存 A2 S4 的離線評分；
- UDP 10000–10002 沒有人 listen、也沒有 native 時，執行 `a2_track` read OFF／set ON（迴路模型）；
- `demo.py --ota --image P3PDUA_A2 --boot-dir` 會接受 A2 的開機關卡，並拒絕 P3PDUA 的開機關卡；
- 三場 `--ota --image P3PDUA_A2 --windows 64` 的 shim session 都使用 A2 OTA native，都以 SECONDS_LIMIT 結束，且 `rx_enabled_after=false`；
- 結束後 read ON。

乾跑**沒有**涵蓋：第 4 步的換線、實板上的 TRACK_CFG，以及任何 RF。

**A2 OTA native**：`results/a2_host_001/ota/p3_continuous_session`，SHA-256 `decdd573d98c4e7c92e438899d930148e934c526fd3fcf1115c46abee24adb17`。
- 由 `a2_native.py tdm --ota` 建置：以 `native_ota` 的來源為基礎，只加上 #3 的兩處 A2 修改和新的映像登錄。
- 同一支腳本加 `--control` 重建時，產出與 `native_ota` 逐 byte 相同（`0cc781f7…`）。
- 用 `build.py --ota` 照原設定重建時，產出也與 `native_ota` 逐 byte 相同。
- `--image P3PDUA`（預設）的 OTA 路徑仍用 `native_ota`，沒有改動。

指令都是互動版，不加 `set -e`。每開一個新終端，先貼「變數」那段，之後每段都可以單獨貼上。看到 `STOP` 或 Traceback 就停在那一步。

**變數**（`DAY` 填當天日期；`CB` 是目前卡上 P3PDUA 的寫卡目錄。若 12/10 之後卡片又換過，`CB` 改成最後一次 put 的目錄）：

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
PY=/home/lab609/.venv/bin/python3; D="$PWD/results/demo_prep_003"; M=/mnt/sd; DAY=YYYYMMDD
CB=results/p3_card_p3pdua_20261210_001
C=results/p3_card_a2_ota_${DAY}_001
CR=results/p3_card_p3pdua_${DAY}_002
BOOTSESSION=P3PDUA_A2_${DAY}_OTA01
L="$PWD/results/p3_lab_${BOOTSESSION}"
GEO="雙 VERT2450 直接接板約 13 cm、垂直"
show_status() { "$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); print({k:d[k] for k in ("session","image","verdict","status","end_reason","rx_enabled_after","cleanup_error","first_error") if k in d})' "$1"; }
```

### 步驟 1：A2 寫卡（板卡斷電）

```bash
sha256sum results/rx_tracking_a2_impl_001/route_001/BOOT_P3PDUA_A2.bin results/p3pduA_agc_fix_001/BOOT_P3PDUA.bin
# 必須依序是 9a90142c…9334、af817d3b…f4cb
```
```bash
ls "$CB"/restore*.json 2>/dev/null && echo "STOP：$CB 已有 restore 收據，卡片不是這個目錄的狀態" || echo ok
mkdir -- "$C" && echo ok || echo "STOP：$C 已存在"
```
```bash
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M" && findmnt --mountpoint "$M" -o SOURCE,UUID,FSTYPE,OPTIONS
# 必須看到 UUID 15FA-1B2F、vfat、rw
```
```bash
"$PY" -B runbooks/p3_p0/card.py restore P3PDUA "$M" "$CB"        # 應印出 restore: verified 12 files, BOOT 867e2b05…
"$PY" -B runbooks/p3_p0/card.py check-restore P3PDUA "$M" "$CB"  # 應印出 K1 PASS 867e2b05…
```
```bash
"$PY" -B runbooks/p3_p0/card.py put P3PDUA_A2 "$M" "$C"          # 應印出 put: verified 12 files, BOOT 9a90142c…
"$PY" -B runbooks/p3_p0/card.py check-put P3PDUA_A2 "$M" "$C"    # 應印出 K1 PASS 9a90142c…
```
```bash
sudo umount "$M"; findmnt --mountpoint "$M" && echo "STOP：仍在掛載" || echo unmounted
cat "$C/put_K1.json"   # status=PASS、method=O_DIRECT、image=P3PDUA_A2、verified_files=12、boot_sha256=9a90142c…
```

PASS 條件與第 2 節相同。不符就停，保留 `CB`、`C` 與輸出。

### 步驟 2：conducted 開機關卡

接線為 DAC → 10 dB → ADC，不接天線或放大器。確認學弟沒有在用板卡，且 UDP 埠沒有被占用：

```bash
ps -eo user,pid,etime,cmd | grep -E 'm114064552|run_rf_stream|hw_server|vivado' | grep -v grep
ss -uanp | grep -E ':1000[012] ' && echo "STOP：UDP 1000x 被占用" || echo free
```
```bash
mkdir -- "$L" && cp "$C/put_K1.json" "$L/put_K1.json" && cmp "$C/put_K1.json" "$L/put_K1.json" && echo ok || echo "STOP：L 已存在或 K1 複製失敗"
```

在另外兩個記錄終端各貼一次「變數」，再啟動 UART logger 與 tcpdump。兩者一直開著，到步驟 7 斷電後才停（指令沿用 [RUNBOOK 第 1 節](RUNBOOK.md#1-現場檢查板卡斷電)）：

```bash
ls /dev/serial/by-id                     # 找出 PS UART 的名稱，接著執行 TTY=/dev/serial/by-id/那個名稱
: "${TTY:?先設定 TTY=/dev/serial/by-id/<PS UART 名稱>}"
K=results/lab_readiness_20261129_001/kit
sudo -u lab609 -g dialout "$PY" -IB "$K/uart_timestamp.py" log --dev "$TTY" --out "$L/uart.tsv"
```
```bash
( set -C; sudo tcpdump -p -ni enp2s0 -s 0 -U -w - 'host 192.168.5.128 or ether host 02:00:00:00:00:00' > "$L/session.pcap" )
```

這時才上電，並在 UART 核對開機訊息。接著在主終端執行開機關卡，現場逐題回答 S4 授權：

```bash
"$PY" -B runbooks/p3_p0/boot_gate.py run --boot-dir "$L" --session-id "$BOOTSESSION"
```
```bash
show_status "$L/BOOT_GATE/BOOT_GATE.json"                    # session=$BOOTSESSION、image=P3PDUA_A2、verdict=PASS
show_status "$L/BOOT_GATE/S4/p3_run/P3_SESSION_RECEIPT.json"  # status=COMPLETE、rx_enabled_after=false、cleanup_error 空
```

開機關卡在上電預設的 OFF 下執行（TRACK_CFG=2），所以 PASS 也就是實板 OFF 檢查通過。FAIL 時依 [BOOT_GATE.md](BOOT_GATE.md) 斷電、冷卻，不要繼續。

### 步驟 3：a2_track 設成 ON（OTA 授權作答前）

開機關卡結束後，到第一場 `ota_run` 啟動前，native 不在執行，UDP 10000 也沒有人占用，在這段時間設定：

```bash
ss -uanp | grep -E ':1000[012] ' && echo "STOP：UDP 1000x 被占用" || echo free
ps -eo pid,args | grep p3_continuous_session | grep -v grep && echo "STOP：native 仍在執行" || echo "no native"
```
```bash
"$PY" -B runbooks/p3_p0/a2_track.py read --expect off --k 2 --output "$L/A2_TRACK_OFF_pre.json" || echo "STOP：OFF 讀回 FAIL"
```
```bash
"$PY" -B runbooks/p3_p0/a2_track.py set --mode on --k 2 --output "$L/A2_TRACK_ON_set.json" || echo "STOP：設 ON FAIL，不要重試"
```

PASS 條件與第 2A 節第 4 步相同：
- OFF 讀回：`after.applied={enable: false, k: 2}`；
- 設 ON：`written.value=3`，`after.applied={enable: true, k: 2}`，`after.tracker_state=SEARCH`。

FAIL 時不要跑 OTA，直接跳到步驟 7。

### 步驟 4：板子保持上電，換成天線

S4 已停止、TRACK 已設 ON、還沒有啟動任何 OTA 場次，此時換線：
1. 拆下同軸線與 10 dB 衰減器；
2. DAC 與 ADC 各直接接一支 VERT2450，**不用延長線**；
3. 兩支天線都垂直，相距約 13 cm；
4. 外接衰減 0 dB，無放大器。

12/10 BOOT02 的紀錄顯示：經 SMA 延長線把 RX 拉到 0.5 m 時，PSS 同步就已失敗（[更正](../../results/ota_boot02_rd2_20261210_001/REPORT.md)），所以這裡固定用 13 cm 直接接板。實際幾何寫進 `GEO`，它會填入授權題，並記在 RF_AUTH.json。

**若換線時斷電或重開**：TRACK_CFG 會回到 OFF。回到步驟 2，用新的 `BOOTSESSION`／`L` 重來，步驟 3 也要重做。

### 步驟 5：三場 OTA（OFF、WALK、OFF）

```bash
ota_run() {
  OPENBLAS_NUM_THREADS=1 "$PY" -B "$D/demo.py" "$1" --ota --image P3PDUA_A2 --boot-dir "$L" --ota-geometry "$GEO" \
    --seconds 120 --windows 64 --sense-every 1 --keep 8 --disk-mib 2048
}
```

每場都會詢問 OTA 接線、時間與額度授權，依現場實況作答；續期提示答 `no`。每場結束後先確認清理完成（`rx_enabled_after=false`、`cleanup_error` 空），再讀回 TRACK，然後才開始下一場：

```bash
ota_run "$PWD/results/${BOOTSESSION}_a2_off_w64"     # OFF：人員離天線 2 m 以上、靜止
```
```bash
show_status "$PWD/results/${BOOTSESSION}_a2_off_w64/p3_run/P3_SESSION_RECEIPT.json"
"$PY" -B runbooks/p3_p0/a2_track.py read --expect on --k 2 --output "$L/A2_TRACK_ON_after_off.json" || echo "STOP：ON 讀回 FAIL"
```
```bash
ota_run "$PWD/results/${BOOTSESSION}_a2_walk_w64"    # WALK：一人在 1.2–1.5 m 以外來回走，不要靠近天線
```
```bash
show_status "$PWD/results/${BOOTSESSION}_a2_walk_w64/p3_run/P3_SESSION_RECEIPT.json"
"$PY" -B runbooks/p3_p0/a2_track.py read --expect on --k 2 --output "$L/A2_TRACK_ON_after_walk.json" || echo "STOP：ON 讀回 FAIL"
```
```bash
ota_run "$PWD/results/${BOOTSESSION}_a2_off_w64_r2"  # OFF：同第一場
```
```bash
show_status "$PWD/results/${BOOTSESSION}_a2_off_w64_r2/p3_run/P3_SESSION_RECEIPT.json"
```

- 每場 120 秒，上限是 120 SENSE。OTA 會保留全部 SENSE 的原始資料，每場約需 0.5 GiB。
- 若某場以 FAULT `NO_IQ_OR_WINDOWS` 結束（同步失敗）：
  - 收據保留；
  - 確認天線沒有被碰歪；
  - 先讀一次 TRACK（`--expect on`）再重跑，新目錄名稱加 `_r2`／`_r3`；
  - 同一場連續 3 次 FAULT 就停止，跳到步驟 7。
- 若某場以 FAULT `DRAIN_TERMINAL_COUNT_OR_TIMEOUT` 結束（Host 上傳晚於韌體的 25 ms 逾時；2026-12-14 `_a2_off_w64_r2` 的實例），比照上一條重跑，另外：
  - FAULT 場次保留但不採用；收據的 `windows_seen`、`missing_iq`、`stamp_pops` 是上一個 burst 的殘值，不可引用；
  - 重跑前先讀一次 TRACK，存成 `A2_TRACK_ON_before_rN.json`，結束後再存 `A2_TRACK_ON_post_rN.json`，作為該場的 `--track-pre`／`--track-post`。
- 若讀回顯示 OFF 或 K 不符：表示 session 初始化重設了 TRACK_CFG，之後的場次不能當作 ON 的證據。停止並回報，不要重設後繼續湊數。

### 步驟 6：a2_track 讀回

第三場結束、清理完成後執行：

```bash
ss -uanp | grep -E ':1000[012] ' && echo "STOP：UDP 1000x 被占用" || echo free
"$PY" -B runbooks/p3_p0/a2_track.py read --expect on --k 2 --output "$L/A2_TRACK_ON_post.json" || echo "FAIL：ON 讀回不符，這幾場不能當 ON 證據"
```

PASS 條件：verdict 為 PASS，`after.applied={enable: true, k: 2}`。

`a2_track` 的 misses／losses 計數器是 16-bit，會回繞。前後差值可以用 `a2_session_judge.py` 的 `--track-pre`／`--track-post` 報告（只報告，不作閘門）。

### 步驟 7：斷電並還原卡

1. 板卡斷電；
2. 在兩個記錄終端按 Ctrl-C 停掉 logger 與 tcpdump，記下 tcpdump 的 captured／received／dropped；
3. 取卡，然後還原。

這個做法與「還原原卡」那一節相同，只是目錄換成本節的 `C` 與新的 `CR`：

```bash
sha256sum results/p3pduA_agc_fix_001/BOOT_P3PDUA.bin     # 必須是 af817d3b…f4cb
mkdir -- "$CR" && echo ok || echo "STOP：$CR 已存在"
```
```bash
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M" && findmnt --mountpoint "$M" -o SOURCE,UUID,FSTYPE,OPTIONS
```
```bash
"$PY" -B runbooks/p3_p0/card.py restore P3PDUA_A2 "$M" "$C"        # 應印出 restore: verified 12 files, BOOT 867e2b05…
"$PY" -B runbooks/p3_p0/card.py check-restore P3PDUA_A2 "$M" "$C"  # 應印出 K1 PASS 867e2b05…
```
```bash
"$PY" -B runbooks/p3_p0/card.py put P3PDUA "$M" "$CR"              # 應印出 put: verified 12 files, BOOT af817d3b…
"$PY" -B runbooks/p3_p0/card.py check-put P3PDUA "$M" "$CR"        # 應印出 K1 PASS af817d3b…
```
```bash
sudo umount "$M"; findmnt --mountpoint "$M" && echo "STOP：仍在掛載" || echo unmounted
cat "$C/restore_K1.json" "$CR/put_K1.json"
```

PASS 條件與「還原原卡」相同。之後 P3PDUA 的 K1 改用 `$CR/put_K1.json`。

### 離線分析（下板後）

以兩場 OFF 為基準與 WALK 比較，方法與 BOOT02 相同（[REPORT](../../results/ota_boot02_rd2_20261210_001/REPORT.md)）。輸出目錄必須是新目錄：

```bash
R="results/${BOOTSESSION}_"
"$PY" scripts/ota-fan-rd2 ${R}a2_off_w64 ${R}a2_walk_w64 ${R}a2_off_w64_r2 --windows 64 \
  --labels OFF WALK OFF_b --cells 31 62 --pairs OFF_b:WALK --out results/${BOOTSESSION}_walk_rd2
"$PY" -B results/ota_next_20261210_001/scripts/missing_windows.py ${R}a2_off_w64 ${R}a2_walk_w64 ${R}a2_off_w64_r2 \
  --output results/${BOOTSESSION}_walk_rd2/WINDOW_CENSUS.json
```

缺窗普查的輸出可以直接和 BOOT02 的 P3PDUA 比較（[WINDOW_CENSUS.json](../../results/ota_next_20261210_001/WINDOW_CENSUS.json)）。依[缺窗與同步餘裕報告](../../results/ota_next_20261210_001/REPORT.md)的預期：
- A2 **不會**補回 PSS 沒偵測到的窗。A2 只在 aperture 內出現原本的 PSS candidate 時才發布窗；
- 預期消失的是「有 stamp、缺 IQ」與 ±32 tick 抖動這一類（BOOT01／BOOT02 的 11–20% burst）；
- 連續 3 窗缺失（4 slot 缺口）在 K=2 時會觸發 loss 並重新鎖定。報告列了 K=4 的選項，本節仍照預定用 K=2。

## 3. 完整版：開機 A，OFF（與 12/09 P3PDUA 比對）

1. 上電前確認以下事項：板卡斷電、接線為 DAC → 10 dB → ADC、沒有接天線或放大器、學弟沒有在用板卡、`ss -uanp` 確認 UDP 10000–10002 沒被占用。

2. 在子專案目錄執行 demo-day，參數與 12/09 相同：

   ```bash
   scripts/demo-day --mode conducted --image P3PDUA_A2 --k1 "$K1" --seconds 300 --sense-every 2 --upload-period 1.0
   ```

   看到「可以上電」才冷開機。終端會列出 `L`、`R`、`BOOTSESSION`，把這三個值抄到第二個終端。

3. **開機關卡**：判準與 [BOOT_GATE.md](BOOT_GATE.md) 相同。開機關卡在上電預設的 OFF 下執行。FAIL 時依該文件斷電、冷卻，不要繼續往下。

4. **V3 四題出現時先不要作答**。此時 native 還沒啟動。在第二個終端執行：

   ```bash
   PY=/home/lab609/.venv/bin/python3
   ss -uanp | grep -E ':1000[0-2]\b' || echo free     # 應印出 free
   "$PY" -B runbooks/p3_p0/a2_track.py read --expect off --k 2 --output "$L/A2_TRACK_OFF_pre.json"
   ```

   **PASS** 條件：
   - 收據 verdict 為 PASS；
   - `after.requested` 與 `after.applied` 都是 `{enable: false, k: 2}`；
   - `after.profile_nominal` 為 true（開機關卡的 S4 已寫入 R0／R1）。

   FAIL 就在 V3 四題拒答並停止。

5. 回到原終端作答，跑完 300 秒的 session，等摘要印出。

6. session 結束後讀回一次，確認 session 沒有改到設定：

   ```bash
   "$PY" -B runbooks/p3_p0/a2_track.py read --expect off --k 2 --output "$L/A2_TRACK_OFF_post.json"
   "$PY" -B runbooks/p3_p0/a2_session_judge.py --session off "$R" --gate-off off --output "$L/A2_JUDGE_OFF.json"
   ```

**OFF 的 PASS 條件**（對應 12/09 P3PDUA 的行為）：

- 開機關卡 PASS；`SUMMARY.md` 顯示 `COMPLETE`、終因 `SECONDS_LIMIT`、`RX enabled after False`、Serve RESTORED；記錄器 exit 都是 0。
- 兩份 `A2_TRACK_OFF_*.json` 都是 PASS。
- `A2_JUDGE_OFF.json` 的 `off:off` 為 PASS，具體是：
  - 沒有 FAULT 事件；
  - seq 全部連續；
  - 每個 burst 內的間隔只會是 123,776 或 123,776±32 tick。

  這就是 P3PDUA 原有的抖動型態，OFF 不要求間隔全部精確。DEGRADED 依成因分兩類（收據欄位 `degraded_by_cause`），OFF 兩類都只報告數量：
  - `PL_TRACKING`：該 burst 內至少有一個間隔不是 123,776，屬於 PL 追蹤問題；
  - `HOST_SHORT`：該 burst 內的間隔全部是 123,776，但 Host 收到的比預期少，屬於 Host 端少送。

12/09 兩場 P3PDUA 用同一支腳本重跑的參考數字（[重跑收據](../../results/a2_onboard_prep_001/JUDGE_DRYRUN_20261209_P3PDUA_002.json)，兩場都通過 OFF 判準；第一版收據 `JUDGE_DRYRUN_20261209_P3PDUA.json` 已被 _002 取代）：

| 場次 | SENSE | DEGRADED（PL_TRACKING／HOST_SHORT） | 精確間隔 | 偏 ±32 的間隔 | Doppler 底（中位數，保留的 8 張圖） |
|---|---|---|---|---|---|
| 12/09 boot1 | 145 | 0（0／0） | 2,175／2,175 | 0 | −48.1 dB |
| 12/09 boot2 | 59 | 2（2／0）：SENSE_0132、SENSE_0173，missing_iq 4、3 | 869／885 | 16（全部在那 2 個 DEGRADED burst） | −46.9 dB |

若拿 ON 閘門判這兩場，都是 FAIL：boot1 是因為 SENSE 不足；boot2 是因為 SENSE 不足，而且 PL_TRACKING＝2。這正是 A2 要消除的型態。

SENSE 數量取決於手機送圖量，不列為 OFF 的判準。

## 4. 完整版：開機 B，ON，連續 ≥300 SENSE

1. 開機 A 結束後，依現場程序斷電，記錄斷電時長與風扇狀態。上電前的檢查與第 3 節相同。

2. 執行 demo-day，最長 900 秒，每次都排 SENSE：

   ```bash
   scripts/demo-day --mode conducted --image P3PDUA_A2 --k1 "$K1" --seconds 900 --sense-every 1 --upload-period 1.0
   ```

   12/09 boot1 用 `--sense-every 2` 時，300 秒內有 145 個 SENSE；900 秒的 V3 授權上限為 900 個 SENSE。

3. 開機關卡的判準與第 3 節相同。開機關卡仍在 OFF 下執行，ON 要等開機關卡結束後才設定。

4. **V3 四題出現時先不要作答**。在第二個終端執行：

   ```bash
   PY=/home/lab609/.venv/bin/python3
   ss -uanp | grep -E ':1000[0-2]\b' || echo free     # 應印出 free
   "$PY" -B runbooks/p3_p0/a2_track.py set --mode on --k 2 --output "$L/A2_TRACK_ON_set.json"
   ```

   **PASS** 條件：
   - verdict 為 PASS；
   - `written.value=3`；
   - `after.requested` 與 `after.applied` 都是 `{enable: true, k: 2}`；
   - `after.tracker_state` 為 `SEARCH`。

   FAIL 就在 V3 四題拒答並停止，不要重試寫入。

5. 回到原終端作答。dashboard 的 RD 計數就是 SENSE 數。若接近終點時 SENSE 還不到 300，續期時另答 yes，每次最多加 300 秒。RD 計數達到 300 以上後，按「停止本場」或讓它跑到時間上限。

6. session 結束後：

   ```bash
   "$PY" -B runbooks/p3_p0/a2_track.py read --expect on --k 2 --output "$L/A2_TRACK_ON_post.json"
   "$PY" -B runbooks/p3_p0/a2_session_judge.py --session off "$R_OFF" --session on "$R" \
     --gate-off off --gate on \
     --track-pre "$L/A2_TRACK_ON_set.json" --track-post "$L/A2_TRACK_ON_post.json" --output "$L/A2_JUDGE.json"
   ```

   `R_OFF` 是開機 A 的 `R`。

**ON 的 PASS 條件**：

- 開機關卡 PASS；`SUMMARY.md` 終因為 `SECONDS_LIMIT` 或操作者停止，`RX enabled after False`，Serve RESTORED。
- `A2_TRACK_ON_set.json` 與 `A2_TRACK_ON_post.json` 都是 PASS。post 那份能證明整場 session 中 ON 沒有被重設。`TRACK_COUNT`、`TRACK_OFFSET` 的 misses／losses／early／late 列入報告，不作判準。
- `A2_JUDGE.json` 的 `on` 為 PASS：
  - SENSE ≥ 300；
  - PL_TRACKING 類 DEGRADED = 0（`--max-pl-degraded`，預設 0）；HOST_SHORT 類只報告數量，不作判準；
  - 所有 SENSE burst 內的間隔**全部**等於 123,776 tick；
  - seq 全部連續；
  - 沒有 FAULT；
  - RX 已關閉；
  - TDM_RECEIPT 的 DEGRADED 數與事件數一致。
- Doppler 底：`doppler_floor_median_db` 列出 OFF 與 ON 兩邊的中位數，**只用於報告，不作閘門**。demo 預設只保留最後 8 張 RD 陣列，收據會寫明實際用了幾張。

## 5. 停止規則與收尾

- 任何一項 FAIL：停在該段，保留 C、L、R、UART、pcap 與收據。不要用換模式、重寫設定或重播的方式湊出 PASS。
- 今晚的停損原則（[DECISIONS 12/10](../../docs/DECISIONS.md)）：
  - 開機關卡 FAIL：依 12/04 的規則斷電、重開；連續 3 次 FAIL 就停止並還原卡片。
  - `a2_track.py` FAIL：V3 拒答，停止並還原卡片。
  - 途中出現 PL_TRACKING DEGRADED：不要中斷，跑滿後再評分。
  - 時間不夠：OTA 優先。A2 至少跑 300 秒，結論註明實際的 N。
- `A2_TRACK_ON_post.json` 顯示 OFF 或 K 不符：這場 ON 不能當作 ON 的證據，停止並回報。這表示 session 初始化重設了 SSB AXI，需要另外查明原因。
- 需要立即停止時：dashboard 的「停止本場」、終端 Ctrl-C，或由現場操作者斷電，與 [DEMO_DAY_ONE_PAGE.md](DEMO_DAY_ONE_PAGE.md) 相同。

### 還原原卡

驗收結束、板卡斷電並取卡後，分兩步：
1. 用第 2 節的 `C` 還原成原卡 867e2b05；
2. 把 P3PDUA 放回（`af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`，檔案 `results/p3pduA_agc_fix_001/BOOT_P3PDUA.bin`），讓卡片回到 12/07–12/09 的狀態。

兩步都已包含在離線演練中（[收據](../../results/a2_onboard_prep_001/CARD_CHAIN_OFFLINE.json)）。

嚴格版：

```bash
set -euo pipefail
PY=/home/lab609/.venv/bin/python3
M=/mnt/sd
C=results/p3_card_a2_20261210_001
CB=results/p3_card_p3pdua_20261210_001
sha256sum results/p3pduA_agc_fix_001/BOOT_P3PDUA.bin   # 必須是 af817d3b…f4cb
mkdir -- "$CB"
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M"
findmnt --mountpoint "$M" -o SOURCE,UUID,FSTYPE,OPTIONS
"$PY" -B runbooks/p3_p0/card.py restore P3PDUA_A2 "$M" "$C"
"$PY" -B runbooks/p3_p0/card.py check-restore P3PDUA_A2 "$M" "$C"
"$PY" -B runbooks/p3_p0/card.py put P3PDUA "$M" "$CB"
"$PY" -B runbooks/p3_p0/card.py check-put P3PDUA "$M" "$CB"
sudo umount "$M"
if findmnt --mountpoint "$M"; then exit 1; fi
```

互動版：

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
PY=/home/lab609/.venv/bin/python3; M=/mnt/sd; C=results/p3_card_a2_20261210_001; CB=results/p3_card_p3pdua_20261210_001
```
```bash
sha256sum results/p3pduA_agc_fix_001/BOOT_P3PDUA.bin     # 必須是 af817d3b…f4cb
mkdir -- "$CB" && echo ok || echo "STOP：$CB 已存在"
```
```bash
sudo mount -o "rw,uid=$(id -u),gid=$(id -g)" UUID=15FA-1B2F "$M" && findmnt --mountpoint "$M" -o SOURCE,UUID,FSTYPE,OPTIONS
```
```bash
"$PY" -B runbooks/p3_p0/card.py restore P3PDUA_A2 "$M" "$C"        # 應印出 restore: verified 12 files, BOOT 867e2b05…
"$PY" -B runbooks/p3_p0/card.py check-restore P3PDUA_A2 "$M" "$C"  # 應印出 K1 PASS 867e2b05…
```
```bash
"$PY" -B runbooks/p3_p0/card.py put P3PDUA "$M" "$CB"              # 應印出 put: verified 12 files, BOOT af817d3b…
"$PY" -B runbooks/p3_p0/card.py check-put P3PDUA "$M" "$CB"        # 應印出 K1 PASS af817d3b…
```
```bash
sudo umount "$M"; findmnt --mountpoint "$M" && echo "STOP：仍在掛載" || echo unmounted
cat "$C/restore_K1.json" "$CB/put_K1.json"
```

**PASS**：
- `$C/restore_K1.json` 為 `boot_sha256=867e2b05…`、`verified_files=12`、`O_DIRECT`；
- `$CB/put_K1.json` 為 `image=P3PDUA`、`boot_sha256=af817d3b…`、`verified_files=12`、`O_DIRECT`；
- `sudo umount` 成功。

之後跑 P3PDUA 的 demo-day 時，用 `--k1 "$CB/put_K1.json"` 指向這次的新 K1。不帶 `--k1` 時，預設值會指向 12/08 的 K1 副本：內容相同，但那份不是這次寫卡的讀回。

若只想留下原卡 867e2b05、不放回 P3PDUA，就只做第一步（restore 與 check-restore），並在現場紀錄註明。

[判定腳本](a2_session_judge.py) · [追蹤設定 CLI](a2_track.py) · [CLI 離線測試](test_a2_track.py) · [開機關卡](BOOT_GATE.md) · [Demo 當天操作卡](DEMO_DAY_ONE_PAGE.md)
