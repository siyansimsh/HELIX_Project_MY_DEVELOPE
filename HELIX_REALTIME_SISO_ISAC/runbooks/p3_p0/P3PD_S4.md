# P3PD S4 重跑

沿用 12/02 burst S4 的 frame101、N=16、60 秒、零 priming，以及 conducted DAC → 10 dB → ADC。本次使用含 DRARM 的 P3PD app 與支援 PARTIAL 的 Host。P3P PL 及波形 SHA 沿用舊 S4。[舊 S4 輸入](../../results/p3_lab_20261202_P3P_001/S4/P3_SESSION_CONFIG.json) · [BOOT 分區核對](../../firmware/p3pd/BOOT_MANIFEST.json)

1. 寫卡另取當次授權。在新的結果目錄設定 `IMAGE=P3PD`，沿用候選卡流程。若卡上仍是舊候選，先依該次備份與原清單還原。新卡的 `put_K1.json` 確認 O_DIRECT、12/12，BOOT SHA 為 `43c559a71a3a42265d541d643cf0f09a5d3095b56a827966e3e292b7fbc2dea4`。完成 `sudo umount` 後使用此次冷開機的 session ID，開啟 UART 與完整 pcap，確認獨占、埠與 conducted 接線。[寫卡與還原](CANDIDATE_CARDS.md)
2. 取得本次 S4 的 RF 授權後，在子專案目錄執行下列指令。`L` 是本次含 K1 的新目錄，`BOOTSESSION` 是此次實際冷開機 ID。單次授權只涵蓋一次上傳、16 次播放。P3PD 的 K1 會自動選擇 drain 模式。

```bash
(
  set -euo pipefail
  : "${L:?}" "${BOOTSESSION:?}"
  PY=/home/lab609/.venv/bin/python3
  RID="P3PD_${BOOTSESSION}_S4"
  W=results/p3_replay_test_003/inputs/frame101_Waveform_0.bin
  echo "d3444f72b18d212278027de7d4fa9dae3004972ce6db9a3be2eb3ec2adb36138  results/p3pd_host_005/p3_continuous_session" | sha256sum -c -
  echo "1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2  $W" | sha256sum -c -
  "$PY" scripts/p3-session authorize --output "$L/S4_AUTH.json" --run-id "$RID" \
    --session-id "$BOOTSESSION" --operator "$USER" --card-readback "$L/put_K1.json" \
    --max-seconds 60 --max-grids 16 --replay-copies 16
  "$PY" scripts/p3-session run --run-dir "$L/S4" --build results/p3pd_host_005 \
    --authorization "$L/S4_AUTH.json" --run-id "$RID" --waveform "$W" \
    --grids 16 --max-seconds 60 --replay-copies 16
)
```

3. 保存 UART、pcap、native 收據、每一個 `engine/raw/Packet_i.bin`、transport 報告與 `Grid_i.json`。核對 `burst_drain=true`、零 priming、單一 TX／drain 命令、零 Host triggerRX、DONE32 增 16、收尾 RX 關閉與空白 cleanup_error。核對 pcap 的 READY、資料與終態，與收據頂層的 `drain_status`（十進位 u32）、`drain_sent`、`drain_timeout`、`drain_received`、`drain_raw_grids` 比對。
4. 依以下三種結果結束當次 session。另記錄實際 CRC 解碼分母。保留真實 tick，供後續 RD 補零使用。原始 IQ 中沒有窗序號，配對依據為到達順序與獨立時戳 FIFO。

| 收據 | 現場驗收 |
|---|---|
| COMPLETE | 終態 `0xD4D00010`，16 份完整 raw、16 筆配對、FIFO 空且 lost=0。S4 的等間隔驗收另核對 15 個 tick 差都是 123,776。 |
| PARTIAL | 1–15 份，終態帶 timeout，sent、實收、raw、配對數相同。seq 逐筆加一、tick 遞增、lost=0、最後 FIFO 空。保存各 tick 差，標明整批 16 份的目標仍待驗。 |
| FAULT | 保留已落盤的 raw、transport 與錯誤。讀不到有效終態時，sent 與 timeout 顯示 UNKNOWN。 |

5. 從 UART 保存整行 `DRARM hz=... n=... ticks_hex32=...`。從左至右每 8 個 hex 字元代表一次重觸發，延遲 µs 為 `int(hex8,16) * 1e6 / hz`。16/16 預期有 15 筆；14 份成功後，第 15 次觸發等待資料逾時，預期有 14 筆。逐筆比對 seq 與 RF tick 間距，記錄離群值。這段量測的兩端都在 A53，無法單獨指定 RF 漏窗的原因。[量測與時序分析](../../firmware/p3pd/S4_ANALYSIS.md)
6. 任一結果均停止，後續 RF 另行授權。執行中可 `touch "$L/S4/STOP_REQUEST.json"` 或按 Ctrl-C。已 commit 的 replay 最多播至第 16 份，緊急時由現場操作者斷電。
