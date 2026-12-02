# P3PD S4 重跑

沿用 12/02 burst S4 的 frame101、N=16、60 秒、零 priming，以及 conducted DAC → 10 dB → ADC。唯一的映像變數為 P3PD app。P3P PL 及波形 SHA 沿用舊 S4。[舊 S4 輸入](../../results/p3_lab_20261202_P3P_001/S4/P3_SESSION_CONFIG.json) · [BOOT 分區核對](../../firmware/p3pd/BOOT_MANIFEST.json)

1. 寫卡另取當次授權。在新的結果目錄設定 `IMAGE=P3PD`，沿用候選卡流程。若卡上仍是舊候選，先依該次備份與原清單還原。新卡的 `put_K1.json` 確認 O_DIRECT、12/12，BOOT SHA 為 `daee7173e42e63796adf606122ee7aebb8a070d05fe7f4e998fb6430b061ee9d`。完成 `sudo umount` 後使用此次冷開機的 session ID，開啟 UART 與完整 pcap，確認獨占、埠與 conducted 接線。[寫卡與還原](CANDIDATE_CARDS.md)
2. 取得本次 S4 的 RF 授權後，在子專案目錄執行下列指令。`L` 是本次含 K1 的新目錄，`BOOTSESSION` 是此次實際冷開機 ID。單次授權只涵蓋一次上傳、16 次播放。P3PD 的 K1 會自動選擇 drain 模式。

```bash
(
  set -euo pipefail
  : "${L:?}" "${BOOTSESSION:?}"
  PY=/home/lab609/.venv/bin/python3
  RID="P3PD_${BOOTSESSION}_S4"
  W=results/p3_replay_test_003/inputs/frame101_Waveform_0.bin
  echo "1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2  $W" | sha256sum -c -
  "$PY" scripts/p3-session authorize --output "$L/S4_AUTH.json" --run-id "$RID" \
    --session-id "$BOOTSESSION" --operator "$USER" --card-readback "$L/put_K1.json" \
    --max-seconds 60 --max-grids 16 --replay-copies 16
  "$PY" scripts/p3-session run --run-dir "$L/S4" --build results/p3pd_host_003 \
    --authorization "$L/S4_AUTH.json" --run-id "$RID" --waveform "$W" \
    --grids 16 --max-seconds 60 --replay-copies 16
)
```

3. 驗收 native 收據為 `COMPLETE`、`burst_drain=true`、`primings=0`、`trigger_tx_calls=1`、`trigger_rx_calls=0`。要求 `drain_requests=1`、`drain_status_valid=true`、`drain_sent=16`、`drain_timeout=false`、`drain_raw_grids=completed_grids=16`。16 份 raw 應各有 97,440 B，對應 192 個資料 datagram；DONE32 增 16、seq 逐一遞增、15 個 tick 差皆為 123,776、lost=0，結束後 RX 關閉且 cleanup_error 為空。核對 pcap 的 `drain 16`、READY、終態與資料封包，保存完整原始收據、raw、時戳、UART 與 pcap。另行記錄離線 CRC 的實際解碼分母。
4. 任一項不符即停在該次結果，中止可於另一終端執行 `touch "$L/S4/STOP_REQUEST.json"` 或按 Ctrl-C。Host 停止後續操作，已 commit 的 PL replay 仍可能播至第 16 份。緊急時由現場操作者斷電。
