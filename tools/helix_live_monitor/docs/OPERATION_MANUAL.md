# HELIX Live RX Monitor Phase 1.5 操作手冊

## 1. 用途與安全邊界

本工具用來觀察 HELIX Host 已經保存的 RX7.2x 檔案，或在既有 HELIX
實驗寫檔時，以唯讀方式追蹤新產生的檔案。資料路徑固定為：

```text
existing Host capture
    → read-only file watcher/parser
    → bounded ring buffer
    → GUI
```

Monitor 不會：

- bind UDP 10000、10001、10002；
- 建立第二個 HELIX receiver；
- 啟動 RX、TX、RF 或實驗 runner；
- 修改 receiver、RTL、BIT、BOOT、firmware 或 RFDC；
- 將 `NO DATA` 解讀成 ADC、PSS、`packet_sync` 或 RF root cause。

本手冊中的 replay、headless 與 synthetic 指令都不會發射 RF。

## 2. 先選擇使用情境

| 使用情境 | 建議入口 | 是否需要 contract |
|---|---|---|
| 新的 canonical Fresh015 實驗，實驗前先開 GUI | `start_canonical_4p9_bwlow_monitor.sh` | launcher 自動帶入 exact 4.9 contract |
| Replay 完整、含 direct `run_N` 的 campaign | `--replay <campaign-root>` | canonical 4.9 campaign建議帶 exact contract |
| Replay 單一 canonical `run_N` 或 `run_N/engine` | `--replay <run-root>` | 有 manifest 時通常不需要；Fresh015 可加 exact contract 強制比對 |
| Replay 舊式 flat result root | `--replay <result-root>` | 有 manifest 時不需要 |
| 只有一個已知 RX7.2x n_re=145 Packet bin | 建立唯讀 symlink staging，再 `--replay` | 使用 minimal shape contract |
| 只測 GUI 與圖形，不使用歷史資料 | `--synthetic` | 不需要 |
| 測試檔案逐步出現 | `--follow-latest` + progressive producer | 使用 exact contract；producer 明確標示 synthetic |
| 無桌面或只想驗證 parser | 加 `--headless` | 依來源而定 |

## 3. 安裝與環境檢查

以下命令都從 repository root 執行：

```bash
cd /home/lab609/HELIX_Project_My_Develope
```

確認 venv 與 CLI：

```bash
test -x tools/helix_live_monitor/.venv/bin/python
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py --help
```

若尚未建立 venv：

```bash
python3 -m venv tools/helix_live_monitor/.venv
tools/helix_live_monitor/.venv/bin/python -m pip install \
  -r tools/helix_live_monitor/requirements.txt
```

Ubuntu/X11 若顯示 `Could not load the Qt platform plugin "xcb"`，先確認：

```bash
ldconfig -p | grep libxcb-cursor.so.0
```

缺少時由操作員在 terminal 安裝：

```bash
sudo apt-get install libxcb-cursor0
```

`QT_QPA_PLATFORM=offscreen` 只適合自動 screenshot 或沒有顯示器的測試，
不會開出可互動的桌面視窗。

## 4. Monitor 接受的 RX7.2x contract

Canonical `n_re=145` Packet 必須符合：

| 欄位 | 必要值 |
|---|---|
| Packet bytes | 97,440 |
| component | little-endian signed int16 |
| beat order | `I0 I1 Q0 Q1` |
| complex samples | 24,360 |
| grid | 1,740 subcarriers × 14 OFDM symbols |
| reshape | subcarrier-fast、column-major |
| normalization | `/1024` |

只有檔案大小等於 97,440 **不足以證明格式**。操作員仍需從來源 manifest、
runner 或既有實驗文件確認它確實是 RX7.2x frequency grid。工具會
fail-closed 驗證可取得的 manifest、transport、analysis 與 SHA-256 關聯。

## 5. GUI 狀態的意義

| GUI 狀態 | 意義 | 是否畫 signal plot |
|---|---|---|
| `WAITING` | run、manifest、Packet 或 transport 尚未出現 | 否 |
| `NO DATA` | 已有明確 zero-byte timeout transport receipt | 否 |
| `PARTIAL` | Packet 太短、格式不完整或 evidence 尚有衝突 | 否 |
| `COMPLETE | RAW GRID` | exact-byte RX7.2x grid 已通過驗證 | 是，raw/pre-equalization |
| `COMPLETE | CANONICAL ANALYSIS` | SHA-bound canonical MAT 已出現 | 是，含 CFR/equalized |
| `COMPLETE | DECODED RESULT` | fixed decoder、CRC、BER、payload evidence 已通過 | 是，含 decoder metrics |

Raw grid 的 constellation 永遠標示為：

```text
Raw / Pre-equalization constellation (all grid REs)
```

只有通過 canonical summary、raw SHA、維度與 MAT association 的資料才會標成
equalized constellation。

## 6. 情境 A：Canonical 4.900 GHz BW_LOW 人工實驗

### Terminal A：先啟動 Monitor

`NEW_CANONICAL_RESULT_ROOT` 必須是新實驗將要寫入、尚未使用過的 result
root。Monitor 可以在該目錄出現前啟動：

```bash
cd /home/lab609/HELIX_Project_My_Develope
export NEW_CANONICAL_RESULT_ROOT=/absolute/path/to/new/canonical/result_root

tools/helix_live_monitor/scripts/start_canonical_4p9_bwlow_monitor.sh \
  "$NEW_CANONICAL_RESULT_ROOT"
```

Launcher 使用：

- exact 4.900 GHz；
- `BW_MODE_LOW`；
- RX/TX `SPLIT7_2x`；
- QPSK、490/1024、`n_re=145`；
- runtime SSB delay 10392；
- completion-barrier protocol；
- 97,440-byte fail-closed contract。

它只追蹤 direct `run_N` 中數字最大的 run，不看 mtime，也不遞迴猜目錄。

### Terminal B：UART 與 passive PCAP observer

確認唯一既有 UART `screen` logger 已經 armed，再唯讀追蹤 log：

```bash
export UART_LOG=/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/fresh015_completion_barrier_repro_successor_observer_staging_001/uart_console.log
test -f "$UART_LOG"
tail -F "$UART_LOG"
```

不要手動再開一個 `tcpdump`。Canonical campaign launcher 會逐 run 管理 passive
PCAP，並保存到 `run_N/observability/`。Live Monitor 不碰 live socket。

### Terminal C：HELIX experiment

Monitor 不提供 RF authorization。Terminal C 必須使用為新 result identity
另行審查及授權的 launcher：

```bash
export CANONICAL_CAMPAIGN_LAUNCHER=/absolute/path/to/authorized/new_campaign_launcher.sh
export LIVE_APPROVAL_SHA256=<sha256-bound-to-that-new-campaign>

"$CANONICAL_CAMPAIGN_LAUNCHER" --prelaunch-check "$LIVE_APPROVAL_SHA256"
"$CANONICAL_CAMPAIGN_LAUNCHER" --execute-approved "$LIVE_APPROVAL_SHA256"
```

已完成的
`fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_successor_001`
是封存 replay evidence；其 wrapper 已綁定 spent result root，不可拿來執行新實驗。

## 7. 情境 B：Replay 現有 Fresh015 5/5 campaign

這是目前最完整的 offline replay 範例：

```bash
cd /home/lab609/HELIX_Project_My_Develope

tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --replay results/operator_campaigns/fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_successor_001 \
  --contract tools/helix_live_monitor/config/exact4900.example.json \
  --fps 10 --history 16
```

它會依序 replay `run_01` 到 `run_05`。預期每個 run 都能顯示：

- raw frequency grid；
- symbol/average magnitude；
- raw 或 equalized constellation；
- CFR magnitude/phase；
- transport telemetry；
- DMRS correlation、EVM；
- CB CRC、TB CRC、BER、payload integrity。

只驗證 parser、不開 GUI：

```bash
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --replay results/operator_campaigns/fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_successor_001 \
  --contract tools/helix_live_monitor/config/exact4900.example.json \
  --headless --fast --history 16
```

Replay 是唯讀操作，不會重新執行 RF experiment。

## 8. 情境 C：Replay 單一 canonical run

指定 `run_N`：

```bash
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --replay results/operator_campaigns/fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_successor_001/run_03 \
  --contract tools/helix_live_monitor/config/exact4900.example.json
```

也可以指定該 run 的 `engine`：

```bash
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --replay results/operator_campaigns/fresh015_tx_fragmentation_completion_barrier_reproducibility_5x_successor_001/run_03/engine \
  --contract tools/helix_live_monitor/config/exact4900.example.json
```

Parser 會從 `engine` 找 raw/transport/manifest，並到同一 `run_03` 的
`decode/canonical` 與 fixed result 找後續 analysis。

## 9. 情境 D：Replay 舊式 flat RX7.2x result

歷史 E03 是 2.4 GHz `BW_MODE_HIGH`，有五個 97,440-byte RX7.2x Packet：

```bash
export E03_ROOT=results/operator_campaigns/20260729/E03_2p4_qpsk490_rx7_2x_ota_grid_control/20260729_024314_E03_2p4_qpsk490_rx7_2x_ota_grid_control_rf2400_rxSPLIT7_2x_txSPLIT7_2x

tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --replay "$E03_ROOT" --fps 10
```

此情境不要帶 `exact4900.example.json`，因為該 contract 會正確拒絕
2.4 GHz/BW_HIGH manifest。Parser 會使用 E03 自己的 manifest。

其他保存完整的 flat result 也使用相同方式：

```bash
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --replay /absolute/path/to/result_root
```

Result root 應直接包含 `manifest.json`、`raw/`、`transport/`，以及可選的
`metadata/`、`analysis/split7_2x/`。

## 10. 情境 E：Replay 歷史 NO DATA result

```bash
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --replay results/operator_campaigns/exact4900_campaign_a_retest_01
```

預期顯示：

- `NO DATA`；
- received 0 / expected 97,440 bytes；
- 0 / 12 datagrams；
- `last_data_monotonic_ns: N/A`；
- detailed state `timeout_no_data`。

這只證明該歷史 Host receive attempt 沒收到資料，不能定位 FPGA/RF 內部失敗。

## 11. 情境 F：只有一個 RX7.2x Packet bin

### 11.1 何時可以使用

只有在來源文件已證明該檔案是：

- RX7.2x frequency grid；
- n_re=145；
- 14 symbols；
- LE int16 `I0 I1 Q0 Q1`；
- subcarrier-fast ordering；

才可使用以下方法。**不能只看 `.bin` 副檔名或 97,440-byte 大小就猜格式。**

### 11.2 先做唯讀檢查

```bash
export PACKET_BIN=/absolute/path/to/known_rx7_2x_Packet.bin

stat -c 'bytes=%s path=%n' "$PACKET_BIN"
sha256sum "$PACKET_BIN"
```

Canonical n_re=145 應為：

```text
bytes=97440
```

### 11.3 建立 symlink staging

不要搬動或改寫原始 evidence。Staging 只放在 monitor 的 ignored output：

```bash
export STAGING=/home/lab609/HELIX_Project_My_Develope/tools/helix_live_monitor/output/manual_packet_replay_001

test ! -e "$STAGING"
mkdir -p "$STAGING/raw"
ln -s "$(readlink -f "$PACKET_BIN")" "$STAGING/raw/Packet_0.bin"
```

如果已經有與 Packet_0 明確配對的 transport JSON，可以一併連結：

```bash
export TRANSPORT_JSON=/absolute/path/to/Packet_0_transport.json
mkdir -p "$STAGING/transport"
ln -s "$(readlink -f "$TRANSPORT_JSON")" \
  "$STAGING/transport/Packet_0_transport.json"
```

不要把其他 run 或其他 Packet 的 transport JSON 配上來。

### 11.4 Replay 單一 bin

```bash
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --replay "$STAGING" \
  --contract tools/helix_live_monitor/config/rx7_2x_nre145_minimal.json
```

Minimal contract 只宣告 grid shape/packing 所需的 RX7.2x n_re=145 byte
contract；RF carrier、BW、modulation、code rate 與 provenance 顯示 `N/A`，不會把
來源不明的歷史 bin 錯標成 exact 4.9 GHz。

只有 raw bin 時可以看到：

- frequency grid；
- symbol magnitude；
- average magnitude；
- raw/pre-equalization constellation。

沒有 SHA-bound canonical analysis 時，CFR、equalized constellation、DMRS、
EVM、CRC、BER、payload integrity 會保持 `N/A`。這是預期行為。

## 12. 情境 G：Synthetic GUI 測試

不讀任何實驗檔案：

```bash
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py --synthetic --fps 20
```

畫面會明確標示 `SYNTHETIC DATA`，不能當作 RF 或 decoder 結果。

Headless overload 測試：

```bash
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --synthetic --headless --fast --frames 200 --history 64
```

## 13. 情境 H：測試檔案逐步出現

此測試只會在 `tools/helix_live_monitor/output/` 建立 synthetic 資料，不會碰
HELIX sockets 或 RF。

### Terminal A

```bash
export DEMO_ROOT=/home/lab609/HELIX_Project_My_Develope/tools/helix_live_monitor/output/manual_progressive_demo_001

tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --follow-latest "$DEMO_ROOT" \
  --contract tools/helix_live_monitor/config/exact4900.example.json \
  --interval-ms 100
```

### Terminal B

```bash
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/scripts/progressive_file_producer.py \
  --output "$DEMO_ROOT" --stage-seconds 1
```

GUI 應依序顯示：

```text
WAITING → NO DATA → PARTIAL → COMPLETE | RAW GRID → COMPLETE | DECODED RESULT
```

Producer 拒絕覆寫已存在的 output directory。若要重跑，請使用新的名稱。

## 14. 哪些專案輸出目前可以餵入

### 14.1 可直接使用

| 檔案／目錄 | 用途 |
|---|---|
| 完整 flat RX7.2x result root | `--replay` 或 `--watch-dir` |
| canonical campaign root，含 direct `run_N` | campaign replay 或 follow-latest |
| `raw/Packet_N.bin` | exact-byte raw grid |
| `transport/Packet_N_transport.json` | status、byte/datagram counts、Host timestamps |
| `manifest.json` | RF/PHY/capture recorded configuration與 scalar pairing |
| `metadata/Channel_Est_N.bin` | exported CE producer counts |
| `analysis/split7_2x/summary.json` + channel MAT | 舊式 canonical CFR/equalized |
| `run_N/decode/canonical/summary.json` + channel MAT | Fresh015 canonical CFR/equalized |
| fixed decoder JSON + payload bins | DMRS、EVM、CRC、BER、payload integrity |

### 14.2 可使用，但必須保持整組 association

- Canonical MAT 不能單獨餵入；必須有 summary、Packet index、raw SHA 與維度。
- Fixed decoder JSON 不能單獨餵入；必須有 raw、manifest、transport、summary、
  decoded/reference payload 與一致 SHA-256。
- Transport JSON 必須與同一 run、同一 Packet index 配對。
- `Channel_Est_N.bin` 必須與同一 Packet index 及 n_re 配對。

### 14.3 Phase 1.5 目前不支援

| 資料 | 原因 |
|---|---|
| RX6 Packet，常見 2,904 bytes | 不是 RX7.2x grid contract |
| RX8 Packet，現有樣本常見 123,792 bytes | Phase 2 未實作；不會拿 RX8 當 RX7.2x |
| BOOT `.bin` | 開機映像，不是接收資料 |
| TX waveform `.bin`／MAT reference | transmit/reference 資料，不是 Host RX Packet |
| PCAP | Monitor 不解析或接收 UDP；PCAP 仍由 campaign observer 保存 |
| UART `.log`／`.raw` | 可用 `tail` 或其他工具看，但不進 signal plots |
| CSV／TSV／report.txt | 不直接產生 grid；GUI 使用已審查的 JSON/MAT contract |
| PNG screenshot | 只有圖片，不能還原可信的 complex samples |
| 任意大小或來源不明的 `.bin` | 無法僅靠副檔名判定 dtype、packing、stage、shape |

## 15. 目前 repository 的唯讀盤點結果

`results/operator_campaigns` 目前共盤到 144 個 `.bin`。其中符合
`Packet_*.bin` 命名的主要群組為：

| Packet bytes | 數量 | Manifest 宣告／判定 | Phase 1.5 |
|---:|---:|---|---|
| 2,904 | 99 | RX6 | 拒絕 |
| 97,440 | 28 | 13 個 capture roots；manifest 宣告 RX7.2x、n_re=145 | 可 replay |
| 123,792 | 5 | RX8 | 拒絕 |

已確認可立即測試的代表來源：

1. Fresh015 exact 4.9/BW_LOW successor 5/5：完整 raw、transport、canonical
   analysis、fixed decoder 與 payload evidence。
2. E03 2.4 GHz/BW_HIGH：五個歷史 RX7.2x Packet 與 canonical analysis。
3. `exact4900_campaign_a_retest_01`：沒有 raw Packet，但有明確 NO DATA
   transport evidence，適合驗證空圖與 timeout telemetry。

這份盤點只描述目前檔案與 manifest，不會把歷史資料重新宣稱成新的 live
baseline、目前硬體狀態或因果證據。

## 16. GUI 操作

- `History offset (0=latest)`：0 是最新 snapshot；數字增加可看保留的舊 slot。
- `OFDM symbol`：選擇 0–13。
- `Grid magnitude: mean across symbols`：勾選顯示 14 symbols 的平均 magnitude；
  取消後顯示目前選定 symbol。
- `Unwrap CFR phase`：只改 phase 顯示，不改原資料。
- `Frequency waterfall`／`CFR waterfall`：選擇歷史 magnitude 類型。

Waterfall 的 row 是 retained packet/history，不代表均勻 RF sample time。

## 17. Output 與紀錄

每次啟動會建立：

```text
tools/helix_live_monitor/output/<UTC timestamp>/
```

常見內容：

| 檔案 | 內容 |
|---|---|
| `config.json` | resolved CLI options |
| `source.json` | source path 與 mode |
| `contract.json` | 此次使用的 monitor-only contract |
| `parser_provenance.json` | canonical parser source pins |
| `telemetry.jsonl` | 每次 published snapshot |
| `monitor.log` | errors/warnings/completion |
| `summary.json` | 最終 snapshot、count 與 producer status |
| `screenshot.png` | 只有指定 finite GUI screenshot 時才有 |

原始 experiment result 不會被 Monitor 修改。

## 18. 常見問題

### `invalid_manifest`

Manifest 的 RX split、n_re、byte count 或 supplied contract 不一致。不要繞過；
先確認你選到的是 RX7.2x result root，且沒有錯用 exact 4.9 contract。

### `PARTIAL`，但檔案看起來已存在

檔案存在不代表 publication 完成。Monitor 會等待 inode/size/mtime 穩定，並要求
exact bytes。若 writer 仍在寫，下一個穩定 poll 會更新。

### Raw grid 有圖，但 equalized/CFR 是 N/A

只有 raw Packet，或 canonical MAT/summary 尚未出現或 association 驗證失敗。
Monitor 不會把 raw constellation 改名為 equalized。

### BW_LOW CFO 是 N/A

目前 Host CFO 換算固定依賴 240 kHz 路徑，沒有可信 BW_LOW Hz conversion；
Monitor 不猜 30 kHz scaling。

### `NO DATA`

只表示保存的 Host receive evidence 是 zero-byte timeout。ADC、PSS、
`packet_sync`、OFDM 與 RF 內部狀態仍是 unknown。

### GUI 更新慢

降低 FPS 或 history：

```bash
tools/helix_live_monitor/.venv/bin/python \
  tools/helix_live_monitor/python/live_monitor.py \
  --replay <result-root> --fps 10 --history 32
```

## 19. 建議操作原則

1. 有完整 result root 時，直接 replay root；不要抽出單一 bin。
2. 有 manifest 時讓 manifest 管理 RF/PHY provenance，不要額外套錯 contract。
3. 單一 bin 僅在格式已有外部證據時使用 minimal shape contract。
4. Analysis artifact 必須保持同 run、同 Packet、同 SHA association。
5. 每次先看 banner 狀態與 telemetry，再解讀 plots。
6. 歷史 replay、synthetic、live observation 三者不要互相改名。
7. 不要用 Monitor output 推論未匯出的 FPGA 內部 stage。
