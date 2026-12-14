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

---

## 增益實驗（2026-12-11 追加）

依據：[AGC 調查](../../results/agc_gain_survey_20261211_001/REPORT.md)、[回繞檢查與 QMC ×2 安全條件](../../results/agc_wrap_qmc_20261211_001/REPORT.md)。兩節都在第 2 步 gate PASS、已換成 13 cm 天線之後進行，**只限 OTA**。卡上必須是 P3PDUA 或 P3PDUA_A2（AGC 增益上限 0x7FF）。P3PD／P3PDU 在增益超過 ×8 時會翻轉極性，不做這兩節。

`agc_gain.py` 和 session 使用同一個 UDP 10000，所以只能在兩場之間執行：上一場已清理完畢（`rx_enabled_after=false`、`cleanup_error` 空），下一場還沒開始。每次執行前都先確認埠是空的，也沒有學弟的程序；只看，不對任何程序採取動作：

```bash
IMG=P3PDUA            # 卡上的映像：P3PDUA 或 P3PDUA_A2
G="$L/gain"; mkdir -p "$G"
port_free() { ! ss -uapn | grep -E ':1000[0-2]\b' && ! pgrep -u m114064552 -f run_rf_stream >/dev/null && echo "埠空、無他人程序"; }
ota_run64() {
  OPENBLAS_NUM_THREADS=1 "$PY" -B "$D/demo.py" "$1" --ota --image "$IMG" --boot-dir "$L" ${GEO:+--ota-geometry "$GEO"} \
    --seconds 120 --windows 64 --sense-every 1 --keep 8 --disk-mib 2048
}
```

### 5．QMC ×2（判斷 OTA 下 AGC 是否頂到上限）

**原理。** 在 AGC 之前，用 RFDC ADC 的 QMC 把增益加 ×1.9998（+6.02 dB）。
- AGC 若已頂到 ×8 上限（調查估計 OTA 需要約 40 倍），這 6 dB 會原樣出現在 grid 位準上。
- AGC 若還沒到上限，它會把多出來的增益吃回去，位準不變。

回繞裕度在 QMC ×2 下仍有 25.9 dB（13 cm 天線、無外接放大器）。最壞情況是 ADC 分量要達到 −24 dBFS 才會回繞，條件見上面的報告連結。QMC 設定不受 session preflight 或 initPlatform 影響，會一直保留，所以這一節結束時一定要 restore。

**順序：QMC1 → QMC2 → QMC1。** 三場使用同一幾何，人員保持靜止，場與場之間不移動天線。

```bash
ota_run64 "$PWD/results/${BOOTSESSION}_qmc1_w64"
show_status "$PWD/results/${BOOTSESSION}_qmc1_w64/p3_run/P3_SESSION_RECEIPT.json"
port_free && "$PY" -B runbooks/p3_p0/agc_gain.py read --environment ota --image "$IMG" --output "$G/before.json"
port_free && "$PY" -B runbooks/p3_p0/agc_gain.py set  --environment ota --image "$IMG" --qmc-gain 1.9998 --output "$G/set_qmc2.json" \
  || echo "STOP：set 不是 PASS。不跑 QMC2；若收據有 written，先執行下面的 restore"
```

讀回時，`set_qmc2.json` 必須同時滿足：
- `verdict=PASS`；
- `qmc_blocks` 為 `[0, 1]`（2026-12-14 實板讀回，與驅動原始碼一致）；
- 這些 block 都是 `gain_code=16382`、`gain_enable=true`、`phase_enable=false`、`phase_code=0`；
- `dsa_raw=[27, 27]`；
- AGC 字仍是 `0x80000320`。

若 app 指令被韌體拒絕（未初始化的相位參數超出 ±26.5），收據會寫 `changed no QMC block`，此時判定為 FAIL，什麼都沒改。遇到這種情況可以改用暫存器法：

```bash
port_free && "$PY" -B runbooks/p3_p0/agc_gain.py set --environment ota --image "$IMG" --qmc-gain 1.9998 \
  --method reg --blocks 0,1 --output "$G/set_qmc2_reg.json"
```

暫存器法的 block 依據是 rfdc_v11_1 對雙 converter tile、real 輸入 ADC 的對應 `[0, 1]`（`xrfdc_ap.c` 110–123 行），2026-12-14 已由 app 法在實板讀回確認。block 0、1 是同一顆 ADC 的兩個半速通道，位在混頻器之前，不是 I 與 Q 各一個，所以兩個必須設成相同的值。`[0, 2]` 是 I/Q 輸入時才有的對應，不適用這裡（舊版 runbook 誤寫）。如果實板讀回不是 `[0, 1]`，就停下來，不要改 block 重試。後面的 restore 要用實際生效的那份 set 收據。

```bash
ota_run64 "$PWD/results/${BOOTSESSION}_qmc2_w64"
show_status "$PWD/results/${BOOTSESSION}_qmc2_w64/p3_run/P3_SESSION_RECEIPT.json"
port_free && "$PY" -B runbooks/p3_p0/agc_gain.py read --environment ota --image "$IMG" --expect-qmc 1.9998 --output "$G/after_qmc2_run.json"
port_free && "$PY" -B runbooks/p3_p0/agc_gain.py set --environment ota --image "$IMG" --qmc-gain 1.0 --output "$G/set_qmc1.json" \
  || echo "STOP：沒有設回 ×1。仍執行下一行 restore，之後斷電重開，不要接著跑 qmc1_w64_r2"
port_free && "$PY" -B runbooks/p3_p0/agc_gain.py restore --environment ota --image "$IMG" --from "$G/set_qmc2.json" --output "$G/restore.json" \
  || echo "STOP：restore 不是 PASS，斷電前不要再跑 conducted"
port_free && "$PY" -B runbooks/p3_p0/agc_gain.py read --environment ota --image "$IMG" --output "$G/after_restore.json"
ota_run64 "$PWD/results/${BOOTSESSION}_qmc1_w64_r2"
show_status "$PWD/results/${BOOTSESSION}_qmc1_w64_r2/p3_run/P3_SESSION_RECEIPT.json"
```

- `after_qmc2_run.json` 為 PASS，表示整場 QMC2 期間設定都在；FAIL 就把 QMC2 這場標為設定不明，仍然照常 restore。
- **先設回 ×1 再 restore。** `restore` 會先把更新來源寫回 0，才觸發 tile event；驅動不允許這種 ADC 使用來源 0（`xrfdc_ap.c` 181–190 行），所以暫存器可能讀回正確，實際增益卻還停在 ×2。這是風險推論，尚未在實板證實。`set_qmc1.json` 要是 PASS，且 block 0、1 為 gain 1.0、`gain_enable=true`。若 QMC2 用的是暫存器法，這一步也加上 `--method reg --blocks 0,1`。
- restore 的 `--from` 一律用 QMC2 那份 set 收據，不要用 `set_qmc1.json`。
- `after_restore.json` 的各 block 要回到 `before.json` 的值（2026-12-14 實板冷開機是 gain code 0、gain 未啟用；未啟用就等於 ×1）。
- 以 `qmc1_w64_r2` 的位準確認實際增益：應與 `qmc1_w64` 相差 1 dB 以內；若高約 6 dB，就是 ×2 沒有解除。這項檢查只有在 QMC2 那場確實比 QMC1 高約 6 dB 時才有效；若 AGC 把增益吃回去，位準分辨不出 ×1 與 ×2。
- 斷電重開也會回到冷開機值，但仍以 restore 收據為準。
- conducted（換回同軸）之前必須先有 restore PASS；`set` 在 conducted 一律被拒絕。

**判讀（下板後，離線）：**

```bash
"$PY" -B runbooks/p3_p0/agc_gain_judge.py qmc \
  --run 1.0 "$PWD/results/${BOOTSESSION}_qmc1_w64" --run 1.9998 "$PWD/results/${BOOTSESSION}_qmc2_w64" \
  --run 1.0 "$PWD/results/${BOOTSESSION}_qmc1_w64_r2" --output "$PWD/results/${BOOTSESSION}_qmc_judge.json"
```

**位準 `delta_db`**：QMC2 相對兩場 QMC1 平均的 grid 位準差。兩場 QMC1 之間的漂移 `drift_db` 必須 ≤ 1 dB，否則判為 INCONCLUSIVE。

| 判定 | 條件 | 意義 |
|---|---|---|
| `CLAMP_CONFIRMED` | delta 約 +6 dB（±1.5 dB） | AGC 在上限，Host 端加增益有效 |
| `AGC_IN_RANGE` | delta 約 0 dB（±1.5 dB） | 調查的上限估計不成立；要回頭查是哪一步估錯了 |
| `WRAP_SUSPECT` | 任一場 `wrap_like>0`，或出現 \|v\|≥32000 | 優先於上面兩項；不要重做 QMC2，先看收據中的 `wrap` 計數 |

**缺窗率** `missed_rate = (要求窗數 − stamp 數) / 要求窗數`。`detection` 欄位比較 QMC2 與兩場 QMC1 的平均：差距 ≤ −0.02 為 BETTER，≥ +0.02 為 WORSE，其餘為 SAME。若 PSS 偵測受限於絕對幅度門檻（入口 126–144 code，裕度 2–4 dB），CLAMP_CONFIRMED 時應該看到 BETTER。

**同步失敗** `sync_failures` = 完全沒有開窗的 SENSE burst 數，若該場以 FAULT 結束（例如 `NO_IQ_OR_WINDOWS`）再加 1。QMC2 的值比 QMC1 多，就表示增益沒有幫上忙，反而有害；這時停止加增益。

收據中另列 `noise_db`／`snr_re_db`。只做 QMC 時，雜訊和訊號會一起放大，所以 SNR 應該不變；SNR 明顯下降時，要懷疑非線性。

### 6．Vref 階梯（800→400→200）——前置未完成，目前不能執行

**問題。** 每一場 session 在 preflight 都會把 AGC 字重寫成 `0x80000320`（Vref 800）。`agc_gain.py set --vref` 只在兩場之間有效：下一場一開始就被覆蓋，而 session 進行中 CLI 又拿不到 UDP 10000。因此，**現有工具無法讓一整場 OTA 跑在 Vref 400 或 200**。

可以在 preflight 之後寫 AGC 字的只有 `results/p3_session_ab_002` 的 A/B host，但它限 conducted，而且只接受 `0x320`／`0x80000320`／`0x80000200`／`0x80000400`。

**前置條件（需另行授權實作，本次沒有做）：**
1. OTA native 和 `demo.py` 要能在 preflight 之後寫入指定的 AGC 字，做法同 `p3_session_ab_002` 的覆寫加讀回，並把讀回值記進 session 收據；
2. 重建 OTA Host build；
3. 通過 shim 測試。

前置完成後的順序為：800 → 400 → 200 → 800。四場各跑一次 `ota_run64`，每場用自己的目錄；兩場 800 取平均作為參考，兩者差距（漂移）超過 1 dB 就判為 INCONCLUSIVE。判讀指令：

```bash
"$PY" -B runbooks/p3_p0/agc_gain_judge.py vref \
  --run 800 "$PWD/results/${BOOTSESSION}_vref800_w64" --run 400 "$PWD/results/${BOOTSESSION}_vref400_w64" \
  --run 200 "$PWD/results/${BOOTSESSION}_vref200_w64" --run 800 "$PWD/results/${BOOTSESSION}_vref800_w64_r2" \
  --output "$PWD/results/${BOOTSESSION}_vref_judge.json"
```

每一階相對 800 會得到下列其中一種判定：

| 判定 | 位準相對 800 | 意義 |
|---|---|---|
| `CLAMPED` | 不變（±1.5 dB） | 需要的增益仍超過 ×8 |
| `IN_RANGE` | 下降 20·log10(V/800)，即 −6 dB／−12 dB | AGC 回到可調範圍 |
| `INCONCLUSIVE` | 其他 | — |

調查估計 OTA 需要約 40 倍增益，即使 Vref 降到 200 也還需要約 10 倍，所以三階都應該是 CLAMPED。只要出現 IN_RANGE，就表示估計有誤。

Vref 降低只會讓 AGC 往小調，無法補 OTA 不足的增益；這組階梯用來確認是否頂到上限，以及缺窗率對位準是否敏感。缺窗率與同步失敗的判讀同第 5 節。只要確認上限，第 5 節的 QMC A/B 已經足夠，而且不需要新的 build。

**第 5 節判讀補充（2026-12-11）：干擾符號 WARN。** `agc_gain_judge.py qmc` 會比較 QMC2 那一場與兩場 QMC1 的 `interference_symbols`。兩場 QMC1 各自先按窗數換算到 QMC2 那一場的窗數，再取平均，作為預期值。以下任一條件成立就判 WARN：
- QMC2 的數量超過預期值的 2 倍（`--interference-ratio`）；
- QMC2 的數量比預期值多 3 個以上（`--interference-excess`）。

WARN 寫在收據的 `warnings` 與 `interference`，並在終端機印出 `WARN:`。**WARN 不改變判定，也不是 FAIL 閘門**，結束碼仍為 0。

出現 WARN 時，到 QMC2 那一場的 `runs[1].broadband_examples` 逐一檢查被標記的符號：超量約 6 dB、n90 約 1,000、而且不集中在子載波 610–630 附近的，視為疑似回繞。這類情況要記在當次紀錄，不要再做 QMC2。

背景：時域注入顯示，QMC ×2 下的孤立尖峰回繞約有 29% 會被歸成干擾符號，而不是 `wrap_like`（[REPORT §6](../../results/agc_wrap_qmc_20261211_001/REPORT.md)）。另一方面，12/10 BOOT02 同幾何的 OFF 場次，干擾符號數本來就在 4–36 之間波動，所以 WARN 可能只是正常起伏，需要人看過才能判斷。
