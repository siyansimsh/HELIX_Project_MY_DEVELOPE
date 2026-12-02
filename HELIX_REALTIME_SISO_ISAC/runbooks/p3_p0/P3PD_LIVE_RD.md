# P3PD 即時 RD

每個 burst 使用 frame101、一次上傳、一次 drain、16 次有限播放。整個 session 做一次 RFDC 設定。最後一框排空 TX FIFO，下一個 burst 重新上傳 97,440 bytes。每張圖獨立搜尋全域峰值，橫軸的 0 m 是該圖的峰值。畫面顯示峰值兩側 36 bins，保存的陣列包含全部 1,740 bins。

## 現場操作

1. 使用目前 P3PD 映像，核對當次 K1、冷開機、UART、pcap、獨占與 UDP 埠。conducted 接線為 DAC → 10 dB → ADC。原 12/02 的卡已還原，若需寫卡須另取當次授權。[卡片程序](CANDIDATE_CARDS.md)
2. 取得當次 RF 授權後，於子專案目錄的本機圖形桌面執行。以下示範授權最多三個 burst、每個 16 框，總共 48 框；若要改 B，兩條指令必須使用同一個 B。L、BOOTSESSION 與 put_K1.json 必須屬於當次操作。

```bash
(
  set -eu
  : "${L:?}" "${BOOTSESSION:?}"
  PY=/home/lab609/.venv/bin/python3
  B=3
  RID="P3PD_${BOOTSESSION}_LIVE_RD"
  "$PY" scripts/p3-session authorize --output "$L/RD_AUTH.json" --run-id "$RID" \
    --session-id "$BOOTSESSION" --operator "$USER" --card-readback "$L/put_K1.json" \
    --max-seconds 60 --max-grids "$((16*B))" --replay-copies 16 --rd-bursts "$B"
  MPLBACKEND=GTK3Agg "$PY" scripts/p3-session run --run-dir "$L/LIVE_RD" \
    --build results/p3pd_rd_host_005 --authorization "$L/RD_AUTH.json" --run-id "$RID" \
    --grids "$((16*B))" --max-seconds 60 --replay-copies 16 --rd-bursts "$B"
)
```

3. 每輪確認 DONE32 增加 16、drain 終態及實收份數相符、lost=0、seq 連續。COMPLETE 應有 16 個有效窗。PARTIAL 保存實收窗，依 123,776 ticks 槽距補零，首份定義為槽 0，首尾缺窗的絕對位置未知。少於兩份時畫面顯示資料不足。任何配對或時序錯誤均保留已收檔案並停止。圖上顯示搜尋得到的 bin 和 Doppler；conducted static 預期接近 0 Hz。
4. 關閉視窗、按 Ctrl-C，或在另一終端執行 `touch "$L/LIVE_RD/STOP_REQUEST.json"`。已 commit 的有限 burst 可播完當次 16 框。緊急時由現場操作者斷電。流程收尾關 RX 並將 replay 設定恢復為 0。遇到 TX fault 即結束當次操作。
5. 每輪結果在 `p3_run/Burst_i/`，含 raw、transport、逐窗 Grid、BURST.json、RD.json 及有效圖的 RD_dB.npy。陣列按 Doppler、距離排列，距離欄 870 對應相對 0 m。RD_SESSION.json 報首張到末張的平均顯示率，不含初始化。BURST.json 的命令子項與 drain、時間戳等區間有重疊，不宜相加。跨 burst 分別建圖；raw 與時間戳依順序配對，IQ 內沒有序號。
