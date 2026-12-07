# P3 持續 session — conducted 上板 runbook（P0）

本次實驗請使用[分層上板清單](LAB_STAGED.md)，依序完成原卡 P0、P31、P3P N=0 的 S1／S2，再另行授權 P3P N=3。本文保留原 P0 操作及交易量測細節。


這份 runbook 給操作者在 lab 使用。範圍只到操作層：P3 BOOT 867e2b05 與原卡都不動、不寫 SD，也不使用 Vivado、JTAG 或 XSCT。每一個 RF session 都需要當次授權（單次使用的授權檔），而且都有上限：最長秒數與最大框數。

工具：`scripts/p3-session`（authorize／run／decode／metrics）、build `results/p3_continuous_build_001`。設計說明：[docs/P3_CONTINUOUS_SESSION.md](../../docs/P3_CONTINUOUS_SESSION.md)。

以下命令都在子專案根目錄 `HELIX_REALTIME_SISO_ISAC/` 執行：

```bash
PY=/home/lab609/.venv/bin/python3
B=results/p3_continuous_build_001
L=results/p3_lab_$(date +%Y%m%d)_001        # 本次 lab 的根目錄；存在就換下一個號碼
```

## 0. 出發前（離線，不需要授權）

1. 確認 build 與兩個離線測試都是 PASS：
   ```bash
   $PY -c "import json;print(json.load(open('$B/BUILD_RECEIPT.json'))['status'])"
   $PY scripts/test-p3-session --root results/p3_session_precheck_$(date +%Y%m%d) --build $B
   ```
   `test-p3-replay` 已有收據（results/p3_replay_test_003）。要重跑時用新的 root。
2. 原卡：12/01 restore 後逐檔核對 12/12（867e2b05）。本次不掛載也不寫卡。如果要再核對一次，只用唯讀方式：`sudo mount -o ro`，用 `dd iflag=direct` 計算 SHA，再 `sudo umount`。這一步由操作者決定。

## 1. 現場檢查（板卡斷電）

| 項目 | 指令或動作 | 通過條件 |
|---|---|---|
| 共用者 | `ps -eo user,pid,etime,cmd \| grep -E 'm114064552\|run_rf_stream\|hw_server\|vivado' \| grep -v grep` | 學弟沒有在用板卡；有程序在跑就只記錄、不碰 |
| UDP 埠 | `ss -uanp \| grep -E ':1000[012] '` | 沒有輸出 |
| 接線 | 目視 | DAC → 10 dB 衰減 → ADC（同 11/11：TX pad 10 dB、RX 不加）；**不接天線或放大器** |
| 網卡 | `ip -br addr show enp2s0`；`cat /sys/class/net/enp2s0/mtu` | UP、192.168.5.1/24、MTU 9000（上電後才會有 carrier） |
| SD | 原卡已插、開機模式 SD | — |

UART logger 與抓包用另外的終端開啟，沿用 B4.1 的慣例：
```bash
TTY=/dev/serial/by-id/<PS UART>          # 以 ls /dev/serial/by-id 核對
K=results/lab_readiness_20261129_001/kit
sudo -u lab609 -g dialout "$PY" -IB "$K/uart_timestamp.py" log --dev "$TTY" --out "$L/uart.tsv"
( set -C; sudo tcpdump -p -ni enp2s0 -s 0 -U -w - 'host 192.168.5.128 or ether host 02:00:00:00:00:00' > "$L/session.pcap" )
```
（先 `mkdir -p $L`。pcap 每框約 195 KB，300 框約 60 MB。）

## 2. 上電與開機判定

上電後在 UART 確認原版 P3 的正常開機，和 11/30 的對照組一樣：有 DAC00 Status、沒有 DMA error 洗屏。`carrier` 變成 1 後，`ip -br link show enp2s0` 應該是 UP。

有任何異常就停在這裡，斷電並記錄。

## 3. 每個 session 的步驟

每個 session 都要：先寫一份新的授權（單次使用）→ run → decode → metrics。上限要寫在授權裡，`run` 的參數不能超過授權。

**授權**（互動式；六項都要回答 yes）：
```bash
$PY scripts/p3-session authorize --output $L/S1_AUTH.json --run-id P3C_LAB_S1 \
  --session-id <當次 session，例如 P3_20261209_BOOT01> --operator <姓名> --max-seconds 30 --max-grids 1
```

**執行**：
```bash
$PY scripts/p3-session run --run-dir $L/S1 --build $B --authorization $L/S1_AUTH.json \
  --run-id P3C_LAB_S1 --grids 1 --max-seconds 30 --priming PER_GRID
```

**停止方式**：
- 正常停止：`touch $L/S1/STOP_REQUEST.json`，或在 run 的終端按 Ctrl-C。session 會停止送 trigger、送 enableRX 0、做 post snapshot、關閉 socket。
- 緊急：板卡斷電。
- 時間上限到時會自動停止。

**解碼與量測**：
```bash
$PY scripts/p3-session decode --run-dir $L/S1 --output $L/S1_decode
$PY scripts/p3-session metrics --run-dir $L/S1 --output $L/S1_METRICS.json --decode $L/S1_decode
```

### 建議的分段

每段都在前一段通過後才開始。各段使用新的授權與新的 run-id／run-dir。

| 段 | 參數 | 目的 | 通過條件 |
|---|---|---|---|
| S1 | 1 框、`--priming PER_GRID` | 等同 11/11 的單一 chunk 流程（只是改在持續 session 程式中執行） | receipt COMPLETE；decode CRC PASS |
| S2 | 30 框、SESSION_ONCE（預設） | 跨過 4-bit 計數 wrap；只初始化一次 | COMPLETE；30 框都完整；前 12 框解碼 CRC 全過 |
| S3 | 30 框、`--priming PER_GRID` | 與 S2 比較速率與穩定度 | 同 S2 |
| S4 | 300 框、`--max-seconds 120` | 有界的長 session，量測 grid rate | COMPLETE；metrics 完整 |

`decode` 每次最多 12 框（既有 decoder 的上限）；更多框時以 `--limit 12` 解碼前 12 框。

任何一段出現 FAULT_STOPPED 或 INTERRUPTED_OR_UNKNOWN，就停下來記錄，不重跑同一個授權。先離線讀收據，再決定下一步。

## 4. 量測項目（metrics 的輸出）

| 項目 | 來源 | 說明 |
|---|---|---|
| grid rate | Grid_i.json 的 Host monotonic 時間 | 每秒完成的框數 |
| Host 交易拆解 | 每框：迴圈與輸入準備、TX（triggerTX＋12 datagram）、fragmenter bit0 等待、RX（triggerRX 到收完）、UDP 接收、P3 output-complete、收據保存 | 中位數／p95／最大值 |
| RF airtime | 計算值：123,776 DAC beats ÷ 245.76 MHz ≈ 503.6 µs／框 | **不是量測值**；duty＝框數×airtime÷牆鐘 |
| UDP 接收 | library receive 呼叫內的時間 | 與 pcap 交叉核對 |
| fps、goodput | decode 收據：完成影格數、CRC PASS 的 TB 數×2688 B，除以 RF 迴圈牆鐘 | 這裡是事後解碼，不是即時顯示的 fps |

Host、RF、Browser 的時鐘彼此不同步，不相減。

## 5. 收工

1. 確認最後一個 session 的 receipt 有 `rx_enabled_after=false`。
2. 板卡斷電。按 Ctrl-C 停掉 logger 與 tcpdump，記下 tcpdump 的 captured／received／dropped。
3. SD 卡留在原處，不取出、不寫入。
4. 收據都在 `$L`（results/ 不在 git）。離線整理成 SUMMARY 之後，再決定要不要進 docs 與 commit。

## 6. 已知風險

- P3 app 75bc63fc 有兩個已知的潛伏缺陷：DMA 緩衝區指向 DDR 0 與 0x10000，以及 GIC 被重新初始化、FreeRTOS tick 停止（見 rebaseline_eval REPORT 第 3 節）。11/11 在同一次開機內處理過約 50 個 chunk 的命令量，沒有出問題。S4 的命令量相近（約 8 個命令／框×300 框），但長時間 session 的風險仍屬 UNKNOWN。出現異常就停。
- `rx_flush_per_grid`（預設開）每框會送 enableRX 0→1，以清除 controlled buffer 裡排隊的舊視窗。這是持續 session 的新行為，11/11 沒有這樣做；它的實板效果要由本次量測回答。
- 「同一個 TX grid 會對應到下一筆 RX」是依 11/11 的單框經驗推論。每框都要由 decode 的 CRC 與 TB 身分確認，不能只看長度。

## V3 連續 conducted demo

P3PDU／P3PDUA 的當次 boot_gate 通過後，依 [V3 現場流程](../../results/demo_prep_003/RUNBOOK.md) 啟動單一 SENSE／COMM session、dashboard 和相機入口。逐段授權、少送判讀、STOP 與滾動保存均在該流程內。V2.3 的有限場仍可由 [既有入口](../../results/demo_prep_002d/RUNBOOK.md) 啟動。
