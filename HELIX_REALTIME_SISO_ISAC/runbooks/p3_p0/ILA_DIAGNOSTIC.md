# P3PDUA 現場 ILA 診斷 S4

這一場要量到正常窗的第一個 marker、p6 的 IDLE／PROCESS 極性，以及 p7／p8 的計數拍位。RF 預算是 **frame101、一次上傳、1 SENSE × 16、0 COMM、16 grids、60 秒**。boot_gate 與診斷 S4 各自消耗一次現場授權。

| 順序 | RF 授權 | 繼續的條件 |
|---|---|---|
| 1. 記錄、冷開機 | 無 RF。開機與板卡使用由當班操作者確認 | 當次 BOOTSESSION、P3PDUA K1、獨占、UART、pcap 與 conducted 接線齊全 |
| 2. 普通 boot_gate | **需要一次普通 S4 授權** | HW Manager 與板子斷線，當次 `BOOT_GATE.json` 為 PASS |
| 3. 私有 JTAG、零 RF A 與 E | 無 RF。另須取得本時段對這條 JTAG 的使用同意 | 同一條持續連線取得 `WAIT.json` 與 `UPLOAD.json` 兩份 PASS |
| 4. 診斷 S4 | **需要新的一次診斷 S4 授權** | `s4_normal` 已 WAIT，逐項核對問卷。每場只有一次發送機會 |
| 5. 上傳、校準與收尾 | 無新增 RF | 已有終態、RX 已關、cleanup 無錯；若已觸發 TX，還須 DONE32 增量 16。只有 FULL 才上傳 |

## 1．冷開機與普通 boot_gate

從子專案根目錄執行。`L` 為本次冷開機的絕對路徑，`BOOTSESSION` 由現場填入。啟動原 UART logger、enp2s0 完整 pcap，核對已卸載的卡對應的 `$L/put_K1.json`、板卡獨占、DAC → 10 dB → ADC、無天線及放大器，維持 JTAG 斷線。上電後保留開機 UART。先依普通問卷回答每題。若已有同一次開機的普通 PASS，直接使用原收據。[普通關卡與判讀](BOOT_GATE.md)

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
export L BOOTSESSION
: "${L:?請指定本次開機的絕對目錄}" "${BOOTSESSION:?請指定本次冷開機身分}"
PY=/home/lab609/.venv/bin/python3
"$PY" -B runbooks/p3_p0/boot_gate.py run --boot-dir "$L" --session-id "$BOOTSESSION"
```

FAIL 或 PROCEDURE_STOP 就停在這裡並保存證據。換卡或冷重開後使用新開機目錄。普通 S4 的 STOP 是 `$L/BOOT_GATE/S4/STOP_REQUEST.json`。

## 2．建立操作者的私有連線

先與學弟確認當次時段與序號 `582512176741A` 的實體線。保存 `ps -eo user,pid,ppid,args`、`ss -ltnp`、`ss -uanp` 的相關列，確認 UDP 10000–10002 與預定 port 狀態、自己的 UART logger、tcpdump 及未連板的其他 GUI。核對 `lsusb -t`、Xilinx 裝置 serial、if00 的 driver symlink 和 `/dev/bus/usb` 對應節點權限。BOOT05 曾有 if00 被 ftdi_sio 佔用及 udev 權限不足；如重現，先由管理者確認。現場程序只使用自己的程序及唯一已協調的 target。若還有其他線、既有 listener、或附屬 cs_server 的歸屬不能確認，就停在主機端。[BOOT05 前置檢查與收據](../../results/ila_demod_busy_plan_001/PLAN.md)

用同一終端環境設定 `RID`、`ILA_LOG`、`DIAG_ROOT`，再讓兩個終端繼承這些值（或明確複製）。`DIAG_ROOT` 須為新路徑，命名只用英數及底線，至多 64 字元。設計固定 4.900 GHz。[兩顆 ILA 與 probe 對照](../../results/ila_demod_busy_plan_001/PROBES.tsv)

```bash
export RID="${BOOTSESSION}_ILA_S4_01"
export DIAG_ROOT="$L/$RID"
export ILA_LOG="$(mktemp -d "$L/ila_log_XXXXXXXX")"
export ILA_ENTRY="$PWD/runbooks/p3_p0/ila/field.tcl"
export ILA_LAUNCHER="$PWD/runbooks/p3_p0/ila/vivado_host.sh"
export P3_ILA_PORT=43121
```

終端 A（零 RF）：確認 port 空閒後，在前景啟動自己的 server。保留 PID 與 log，若它已經退出就中止本次連線。

```bash
/home/lab609/Xilinx/Vivado/2022.2/bin/hw_server -p0 -s "tcp:127.0.0.1:$P3_ILA_PORT" -L"$ILA_LOG/hw_server.log"
```

終端 B 從一般的互動 Bash 啟動。使用下列包裝程式直接啟動 Vivado，略過 `settings64.sh`。它在 Vivado 啟動前以 `env -0` 保存操作者的環境，快照僅本人可讀，退出時清除。Tcl 啟動的 Python、問卷與 runner 均從快照還原環境，移除動態載入器及 Xilinx、Python、Tcl 的覆寫設定。之後的 discover、A、E、S4、上傳都在同一個 interpreter 執行。若 discover 失敗，保存 log，重試使用新 run-id 與目錄。

```bash
cd "$ILA_LOG" || exit 1
"$ILA_LAUNCHER" -mode tcl \
  -log "$ILA_LOG/vivado.log" -journal "$ILA_LOG/vivado.jou" \
  -source "$ILA_ENTRY"
```

```tcl
p3ila::discover $::env(DIAG_ROOT) $::env(BOOTSESSION) $::env(P3_ILA_PORT) 582512176741A
p3ila::dryrun
```

兩步各會輸出一行 `"check": "ILA_HOST_ENV"`、`"status": "PASS"`。核對 Python 為 `/home/lab609/.venv/bin/python3`、native SHA 開頭 `189a6dbc`、`ldd_relocations=PASS` 與 `native_no_config=STOP_BEFORE_BOARD`。本機實測載入 `/usr/lib/x86_64-linux-gnu/libstdc++.so.6.0.30`。最後一項是執行檔無參數啟動的預期值。自檢在 discover 連硬體前執行，dryrun 再做一次，遇錯就停在該步。[Vivado 2022.2 batch 自檢收據](../../results/ila_host_env_001/REVIEW.json)

先停在此處審閱四個 profile。每個 profile 列出 5 個 core 設定和 21 個 probe compare，包含 Vivado 回報的唯讀旗標、現值、需求值與預定動作。核對 `CONTROL.CAPTURE_MODE` 現值與需求均為 `ALWAYS`、動作為 `VERIFY`。尚無校準時，long_narrow 的 p6 會標示 `<PROCESS>`；取得校準後可執行 `p3ila::dryrun long_narrow /完整路徑/CALIBRATION.json` 看確定值。dryrun 只讀取。若報錯，保留 log 並停在該處。操作者確認後，再於同一個 Tcl 執行：

```tcl
p3ila::rehearse
```

`discover` 先查本次 boot_gate 與 loopback listener 的 UID、PID、執行檔，再核對唯一 target、`xczu48dr_0`、LTX SHA `0648ec42…`、兩顆 CORE_UUID 與深度。只在第一次 arm 前掛 LTX 並執行 discovery 所需的一次 refresh。

- **A（零 RF）**。在 IDLE 的 input core 做一次獨立的即時取樣，FULL 才上傳 `rehearsal_wait/PREARM.csv`。核對 131072 拍 p2（`s00_axis_tvalid`）全為 0。遇到 1、未知值、缺樣或無法讀回就停在此處。正式 arm 僅比較 **p2=1**，p4（ARESETN）與其他 probe 都是 don't care。需連續 WAIT 至少 180 秒，每 20 秒記錄 STATUS，任一間隔超過 30 秒或離開 WAIT 就停。
- **E（零 RF）**。arm 前重讀同一連線 A 的 `rehearsal_wait/PREARM.csv`，核對 SHA 與 A 的收據相符、131072 拍 p2 全為 0。僅以 **p2（s00_axis_tvalid）=0** 自然觸發，p4（ARESETN）為 don't care。FULL 時在同一連線匯出 CSV 與 .ila，核對 131072 列、唯一 TRIGGER 在 position 257、該列 p2=0，以及兩檔 SHA。B／C／D 是另次選做的零 RF 鑑別，會改變連線的操作應安排於此場之外。12/08 的 `_03` 閒置擷取中，131072 拍全為 p4=1、p2=0。診斷 S4 要有同次 A 與 E 的 PASS。[當次閒置擷取](../../results/p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_03/rehearsal_wait_idle_after_sessions.csv)

已 discover 的 Vivado 再次 source `field.tcl` 會清掉 Tcl 的 context、probes 和 current。切換新版時請先在原 interpreter 執行 `p3ila::finish` 與 `exit`。保留自己的私有 server，依本節使用新的 RID、DIAG_ROOT 與 Vivado log，再進行 discover 和 dryrun。先前已建立的 `rehearsal_wait/` 保留作原場證據。`s4_normal` 與 `long_narrow` 的 WAIT 預檢讀取 core STATUS，p4 閒置為 0 或 1 都可。兩者仍以 p4=1、p2=1、marker=1 為共同必要條件，長場另加原有的校準條件。

### 12/08 同次 BOOT01，由 `_04` 接續 `_05`

`_04` 已 finish 並退出。loader 在 native 進入 main 前失敗，原授權缺少 `.consumed` 與 claim，且 60 秒期限已過。保留原目錄。確認仍為同一次開機、獨占、UART／pcap 持續，以及自己的私有 server 仍在 43121 後，在新的普通 Bash 執行下列指令。既有 `ila_env.sh` 內的 RID 是 `_02`，這裡明確改用 `_05`。開機已改變時，從第 1 節開始。

```bash
(
  set -e
  cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
  source results/p3_lab_20261208_P3PDUA_boot1/ila_env.sh
  export RID="${BOOTSESSION}_ILA_S4_05"
  export DIAG_ROOT="$L/$RID"
  if [[ -e "$DIAG_ROOT" ]]; then echo "STOP: $DIAG_ROOT already exists" >&2; exit 1; fi
  launcher="$PWD/runbooks/p3_p0/ila/vivado_host.sh"
  ILA_LOG=$(mktemp -d "$L/ila05_log_XXXXXXXX")
  cd "$ILA_LOG"
  "$launcher" -mode tcl -log vivado_05.log -journal vivado_05.jou -source "$ILA_ENTRY"
)
```

在新 Tcl 逐行執行，上一步通過才進下一步。

1. `p3ila::discover $::env(DIAG_ROOT) $::env(BOOTSESSION) $::env(P3_ILA_PORT) 582512176741A`。核對 Host 自檢 PASS、target 與兩顆 ILA。
2. `p3ila::dryrun`。核對第二次 Host 自檢 PASS 及四個 profile。
3. `p3ila::rehearse`。在本連線重新取得 A（WAIT ≥180 秒）與 E（自然 FULL、觸發位置 257），看到 `Zero RF A and E passed on this connection.`。
4. `p3ila::s4`。此步為唯一 RF 步驟。核對 `s4_normal` WAIT 與 `_05` 身分，操作者重新逐題授權，限 frame101、1×16、60 秒。需要 STOP 時使用此場的 `_05/S4/STOP_REQUEST.json`。

## 3．診斷 S4 與停止方式

仍在終端 B，得到 A、E 的 PASS 後才執行下一行。這一行會先 arm、顯示 target 和證據 SHA，**當班操作者逐題回答**後才會啟動 native。拒絕任何一題即結束。問卷結束建立 60 秒單調 deadline；主機預檢與啟動時間都算在內。請先確認終端 C 可操作 STOP。

```tcl
p3ila::s4
```

`s4_normal` 只比較 p4=1、p2 valid=1、p0[0] marker=1，position 1024，單窗 131072 拍，p6/p7/p8 只觀察。arm 後讀回全部 21 個 compare、位置、深度與模式，才寫 `$DIAG_ROOT/s4_normal/ILA_ARM.json`。Host 驗證 A/E、私有 server 與同一 Tcl 父程序。`RF_AUTH.json` 綁定這份檔案的 SHA。native 依診斷 schema、K1、BOOTSESSION、run-id、固定 RF 上限、一次性 claim、deadline 與 STOP 驗證。其他 schema 會在連板前被拒絕。普通 S4 與 TDM 繼續使用原入口。[診斷 CLI](../../scripts/p3-session-ila) · [native](../../src/helix_isac/capture/p3/p3_session_main.cpp)

RF 期間只從原 core 讀 STATUS。監測到 target、私有 server 或狀態異常時送 STOP。終端 C 可執行以下指令；也可對執行中的場次按 Ctrl-C。已提交的有限 replay 最多播完當次 16 格，需要立即切斷 RF 時由在場操作者斷電。保留原生錯誤、UART、pcap 與 claim，不重送。

```bash
touch "$DIAG_ROOT/S4/STOP_REQUEST.json"
```

正常 S4 預期 `COMPLETE`、DONE32 增量 16、`drain_status=0xD4D00010`、16 raw／16 stamp、lost=0、`rx_enabled_after=false`。若 `BURST_EXTRA_WINDOW_OR_LOSS` 等故障出現，照原流程停場；只在已核對到本場終態且 RX 關閉時取回證據。`WAITING FOR TRIGGER` 寫 `NO_HIT`，其他未滿狀態寫 `INCOMPLETE`，兩者都不呼叫 upload。FULL 才在同一連線保存兩個檔案及其 SHA。隨時唯讀查詢可用 `p3ila::status`；連線中斷時保留 log，這場的持續性證據即中止。

## 4．校準與收尾

完整 S4 與 FULL capture 皆成立後，在終端 C 讀取已存資料並人工確認。核對兩個已接納 marker 相距 123776 拍、當拍 p6=IDLE／count=0、次拍 p6=PROCESS／count=1、前窗末符號 13 的有效拍 p7=1088…1095。若 probe 延遲或實值與假設不同，保留原 CSV，校準維持未確認。

```bash
/home/lab609/.venv/bin/python3 -B scripts/p3-session-ila calibrate "$DIAG_ROOT" "$BOOTSESSION"
```

`CALIBRATION.json` 綁定正常窗、LTX、RF 終態和操作者確認。`long_narrow` 取用實測 PROCESS 極性與 p7/p8 遮罩。往後的新診斷目錄可用 `p3ila::arm long_narrow /完整路徑/CALIBRATION.json` 載入校準，腳本會重新從來源 CSV 核對拍位。這個指令只設定觸發。首場的 RF runner 只涵蓋上面的 S4，長場另行安排當次預算與授權。此時回終端 B 收線，再由終端 A 的操作者結束自己的 server。

```tcl
p3ila::finish
exit
```

應保存 `BOOT_GATE/BOOT_GATE.json`、`put_K1.json`、`rehearsal_wait/STATUS.tsv` 與 `WAIT.json`、`rehearsal_full/UPLOAD.json`、各 profile 的 `ILA_ARM.json`、`RF_AUTH.json` 與 `.consumed`、`S4/P3_SESSION_CONFIG.json`、`S4/p3_run/{AUTHORIZATION_CLAIM,P3_SESSION_RECEIPT}.json`、raw／stamp、`s4_normal/UPLOAD.json`、可用的 `CAPTURE.csv`／`CAPTURE.ila` 及 Vivado、server、UART、pcap 紀錄。只在同窗事件可辨識時對 busy 或下游排空作判讀。[判讀條件](../../results/ila_demod_busy_plan_001/PLAN.md#5-從一筆-capture-作判讀)

## Host 版本與離線重建

| 現場檔案 | SHA-256 |
|---|---|
| P3PDUA BOOT | `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb` |
| 普通 boot_gate Host | `36e03ef11640e7a9d3716ab3d2bb7fb4b5f1c79785ec8281ec3659e2dda7b22d` |
| 診斷 native Host | `189a6dbcc35418a6264846b5f07799c41debbcebf5dd3a5eeabb39d6215d6716` |
| `p3pdua.ltx` | `0648ec42653dd6fbde5bcd8b589f2685e7e3506552fda2bfd172c1808a30febe` |
| `frame101_Waveform_0.bin` | `1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2` |

本機已保存診斷執行檔與建置收據。在具備既有 P3 原始物件的全新工作目錄，才需從子專案根目錄重建。這只編譯 Host，產物目錄須全新。[建置收據](../../results/ila_diagnostic_host_001/native_release/BUILD_RECEIPT.json) · [離線驗證收據](../../results/ila_diagnostic_host_001/REVIEW.json)

```bash
PYTHONPATH=src /home/lab609/.venv/bin/python3 -B -c 'from pathlib import Path; from helix_isac.capture.p3.build import build; build(Path("results/ila_diagnostic_host_001/native_release"))'
```

要離線重現 loader 鑑別，可在子專案根目錄的普通 Bash 執行下列命令。測試只載入 Tcl 函式、啟動本機子程序。測試字串用來檢查換行、空白與等號能逐位還原。

```bash
(
  set -e
  repo=$PWD
  cd "$(mktemp -d /tmp/claude-ila-env-XXXXXXXX)"
  export P3_ILA_ROUNDTRIP=$'a=b c\n$[test];"'
  nice -n 10 "$repo/runbooks/p3_p0/ila/vivado_host.sh" -mode batch -notrace \
    -source "$repo/tests/ila_diagnostic/vivado_host_env.tcl"
)
```
