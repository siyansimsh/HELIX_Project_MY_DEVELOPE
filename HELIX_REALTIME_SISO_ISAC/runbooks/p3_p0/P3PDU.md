# P3PDU 首次 conducted 驗證

本候選使用 P3PD 的 FSBL、PMUFW 與 app，以及修過 LOW-BW UPS serializer 的 PL。先取得本次寫卡授權，使用新結果目錄與 `IMAGE=P3PDU`，依候選卡程序核對原卡、備份、寫入、O_DIRECT 重讀 12/12、`sudo umount` 並核對卸載。若目前卡上是其他候選，先依該次備份和授權還原原卡。冷開機前啟動 UART 及 pcap，記錄本次 BOOTSESSION，確認板卡獨占及 DAC → 10 dB → ADC，無天線或放大器。[候選卡操作](CANDIDATE_CARDS.md) · [BOOT 分區與 SHA](../../results/p3pdu_build_001/BOOT_MANIFEST.json)

| 身分 | SHA-256 |
|---|---|
| BOOT_P3PDU.bin、此次 put_K1.json 的 boot_sha256 | `4b759bd182f5724ed9f1c83a04c1d7bb5f5cb8db5f5da38c2141e8f6894ec959` |
| results/p3pdu_host_001/p3_continuous_session | `30a645a9c353723de8b9180fbc878b6a44c6baafd4d855abd57a4089cedce68c` |
| frame101_Waveform_0.bin | `1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2` |

每次冷開機先用品質關卡執行一次 S4，核對 w1–15 的 EVM、pilot SNR 與靜態 tap 相位。其 S4 收據供下列回歸使用；通過後才另行授權 S5。[冷開機品質關卡](BOOT_GATE.md)

## S4 回歸，然後另行授權 S5

在子專案目錄操作。將 `L` 設為本次含 `put_K1.json` 的新證據目錄，`BOOTSESSION` 設為本次實際冷開機 ID。在目前 shell 定義下列函式；定義本身不執行實驗。

```bash
p3pdu_burst() (
  set -euo pipefail
  : "${L:?}" "${BOOTSESSION:?}"
  case "$1" in
    S5) n=64 ;;
    *) return 2 ;;
  esac
  stage=$1
  rid="P3PDU_${BOOTSESSION}_${stage}"
  py=/home/lab609/.venv/bin/python3
  build=results/p3pdu_host_001
  wave=results/p3_replay_test_003/inputs/frame101_Waveform_0.bin
  echo "30a645a9c353723de8b9180fbc878b6a44c6baafd4d855abd57a4089cedce68c  $build/p3_continuous_session" | sha256sum -c -
  echo "1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2  $wave" | sha256sum -c -
  "$py" -c 'import json,sys; k=json.load(open(sys.argv[1])); sys.exit(0 if (k["image"],k["boot_sha256"])==("P3PDU","4b759bd182f5724ed9f1c83a04c1d7bb5f5cb8db5f5da38c2141e8f6894ec959") else 1)' "$L/put_K1.json"
  "$py" scripts/p3-session authorize --run-id "$rid" --output "$L/${stage}_AUTH.json" \
    --session-id "$BOOTSESSION" --operator "$USER" --card-readback "$L/put_K1.json" \
    --max-seconds 60 --max-grids "$n" --replay-copies "$n"
  "$py" scripts/p3-session run --run-id "$rid" --authorization "$L/${stage}_AUTH.json" \
    --run-dir "$L/$stage" --build "$build" --waveform "$wave" \
    --max-seconds 60 --grids "$n" --replay-copies "$n"
)
```

1. 冷開機 S4 由上方 boot_gate 取得當次 RF 授權並執行，輸出在 `$L/BOOT_GATE/S4`。一次上傳、一次有限 replay、一次 drain、零 priming。預期 DONE32 增 16、drain 終態 `0xD4D00010`、16 份完整 raw 和 16 筆 stamp，15 個相鄰 tick 差都是 123,776。
2. 停在 S4 核對並回報。S4 通過且操作者另行授權 N=64 後才執行 `p3pdu_burst S5`。預期 DONE32 增 64、drain 終態 `0xD4D00040`、64 份完整 raw 和 64 筆 stamp，63 個 tick 差都是 123,776。特別核對第 27 框前後，以及最後一次 completion 和 fault 欄位。
3. 各段均須 `COMPLETE`、sent=received=N、timeout=false、RX 已關閉、cleanup_error 空白。每份 raw 為 97,440 B，seq 逐份加一，lost=0，尾端時戳 FIFO 空。seq 可延續前一段，DONE32 以該段前後差核對。舊 4-bit 完成欄位每 16 次回繞，請同時保存完整狀態字。保留 UART（含 DRARM）、pcap、收據、逐窗 raw 與配對。各段可用 `scripts/p3-session decode --run-dir "$L/BOOT_GATE/S4" --output "$L/S4_decode" --limit 12` 離線抽驗前 12 份；S5 換獨立的 S5 路徑。記錄 CRC 分母及 frame101 TB SHA，12/02 的對照為 `2bcfa391537bee1b2f134e82f058b9224ed7e27ce92463dc543f570f9bd2c3a3`。[前次 conducted 解碼](../../results/p3_lab_20261202_P3PD_002/S4_decode/DECODE_RECEIPT.json)
4. PARTIAL、fault、計數／tick 不符、CRC 異常或 cleanup 失敗時，保留資料並停在該階段。可按 Ctrl-C，或在另一終端 `touch "$L/BOOT_GATE/S4/STOP_REQUEST.json"`（S5 改用 `$L/S5/STOP_REQUEST.json`）。當前已 commit 的 burst 仍可播至其 N 上限；需立即終止板上輸出時由現場操作者斷電。

舊 P3PD 即時 RD 操作可繼續採用原有 K1、P3PD 映像與 `results/p3pd_rd_host_005`。新的 P3PDU 首次測試只進行上述兩個獨立 burst。[P3PD 即時 RD](P3PD_LIVE_RD.md)
