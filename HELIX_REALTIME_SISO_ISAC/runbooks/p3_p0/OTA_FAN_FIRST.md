# OTA 風扇首測操作卡

在 `HELIX_REALTIME_SISO_ISAC` 目錄用一般使用者操作。每次冷開只做一次 conducted gate；風扇關、開及選配轉速各自啟動一個 V3 場次。風扇是待測桌扇，板卡散熱維持固定。

**1．板子斷電時準備。** 設定當次唯一的 `BOOTSESSION`（如 `P3PDUA_YYYYMMDD_BOOT01`，代入實際日期）及同卡有效的 `K1_SOURCE`。確認板卡獨占，先接 DAC → 10 dB → ADC。依現場卡在兩個記錄終端啟動 UART 及 enp2s0 全長 tcpdump，輸出為 `$L/uart.tsv`、`$L/session.pcap`，持續到最後一場清理完成。此時才上電，核對本次 UART 開機訊息。 [記錄器命令](RUNBOOK.md#1-現場檢查板卡斷電)

```bash
PY=/home/lab609/.venv/bin/python3
D="$PWD/results/demo_prep_003"
L="$PWD/results/p3_lab_${BOOTSESSION:?填本次冷開機 ID}"
mkdir "$L" && cp "${K1_SOURCE:?填同卡 put_K1.json}" "$L/put_K1.json" && cmp "$K1_SOURCE" "$L/put_K1.json"
```

**2．Conducted gate → 停 RF → 換線。** 在互動終端執行下式，現場逐題回答 S4 授權。等程序退出，檢查 gate 是本 BOOTSESSION 的 PASS、S4 原始收據為 COMPLETE、`rx_enabled_after=false`、`cleanup_error` 空。FAIL 或終態不清楚就依 gate 手冊停場。在 S4 已停止且尚未啟動 V3 的空檔，保持板卡供電，拆同軸／10 dB 衰減器，DAC 與 ADC 各接一支 VERT2450，兩端垂直、相距約 13 cm、無外接衰減或放大器。若曾斷電或重啟，回到第 1 步以新的 L 開始。 [Gate 判準](BOOT_GATE.md) · [歷史 VOP470 接線](../../../research/HELIX_P3_VOP470_OTA_FINAL_20261113_001/OPERATOR_COMMANDS.md)

```bash
"$PY" -B runbooks/p3_p0/boot_gate.py run --boot-dir "$L" --session-id "$BOOTSESSION"
show_status() {
  "$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); print({k:d[k] for k in ("session","verdict","status","rx_enabled_after","cleanup_error","first_error","end_reason") if k in d})' "$1"
}
show_status "$L/BOOT_GATE/BOOT_GATE.json"
show_status "$L/BOOT_GATE/S4/p3_run/P3_SESSION_RECEIPT.json"
```

**3．固定幾何與三個獨立場次。** 桌扇斷電時將鋁箔膠帶牢貼在塑膠葉尖，各葉片對稱配置，裝回護網。固定扇座、關擺頭，讓葉尖運動有朝向／遠離天線的分量；可將扇面斜對天線，避免扇軸正對天線。首測可將扇心放在距天線對中點約 1 m。記錄實際距離、角度、半徑、貼箔方式與檔位／實測 RPM，兩場保持相同。量測期間人員保持不動。

```bash
OFF="$PWD/results/${BOOTSESSION}_fan_off"
ON="$PWD/results/${BOOTSESSION}_fan_on"
ota_run() {
  OPENBLAS_NUM_THREADS=1 "$PY" -B "$D/demo.py" "$1" --ota --boot-dir "$L" \
    --seconds 120 --windows 16 --sense-every 1 --keep 8 --disk-mib 2048
}
ota_run "$OFF"
show_status "$OFF/p3_run/P3_SESSION_RECEIPT.json"
```

確認 OFF 清理完成後，開桌扇、等轉速穩定、人員回原位，再執行下一場。

```bash
ota_run "$ON"
show_status "$ON/p3_run/P3_SESSION_RECEIPT.json"
# 選配：ON 已清理且時間足夠，換檔、等穩定，再執行：
# ota_run "$PWD/results/${BOOTSESSION}_fan_speed2"
```

每場使用新目錄，在同一個持續供電的 L 下各答一次 OTA 接線、時間與額度授權。120 s 的上限為 120 SENSE、120 COMM、2,160 grids。兩個必做場都不開相機；此時 SENSE 連續執行，N=1 也讓日後若送入影像，感測採樣優先。續期提示答 `no`。Dashboard STOP 或 Ctrl-C 停場；等 `TDM_RECEIPT.json` 與 `p3_run/P3_SESSION_RECEIPT.json`，確認終因、`rx_enabled_after=false`、無 cleanup error 才換檔。OTA 自動保留全部 SENSE raw、索引及 stamp，`--keep 8` 只輪替 COMM；每場無相機約預留 **0.5 GiB**，另留 gate 與其他場次空間。

**4．收尾與離線比較。** 停記錄器並保存 capture 統計。執行以下命令，檢查兩場完整／排除的 burst 數，先比較固定基線 range bin 的非零 Doppler，再看全 range。圖與數值在新輸出目錄。 [方法、乾跑與預期頻率](../../results/ota_fan_first_001/REPORT.md)

```bash
"$PY" -B scripts/ota-fan-rd "$OFF" "$ON" "$PWD/results/${BOOTSESSION}_fan_rd"
```

**零 RF 預演。** 同一個 V3 入口省略 `--boot-dir` 就使用 OFFLINE_SHIM。已有本機 OTA Host build；若是在另一次 checkout 重建，用 `"$PY" -B "$D/build.py" --ota` 產生新的 `native_ota/`。歷史 build 目錄應保留。

```bash
OPENBLAS_NUM_THREADS=1 "$PY" -B "$D/demo.py" "$PWD/results/ota_shim_$(date +%s%N)" \
  --ota --seconds 15 --windows 16 --sense-every 1 --keep 1 --port 0
```
