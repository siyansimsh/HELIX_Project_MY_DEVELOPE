# P3PDUA conducted 驗證

使用 frame101、原 4.900 GHz LOW、Vref 800、DAC → 10 dB → ADC，在同一次冷開機比較三段。先核對本輪 [REVIEW.json](../../results/p3pduA_agc_fix_001/REVIEW.json) 的放行狀態、[映像登錄](images.json)、候選 BOOT 和支援 P3PDUA 的 Host build 收據。任一身分或驗收未完成，暫停在離線核對。

每次冷開機用同一個 S4 完成開機品質關卡。其 raw 及逐窗收據位於 `$L/BOOT_GATE/S4/p3_run`，以下 S4 極性複核直接使用該份資料。w0 品質單列於開機收據，版本驗證另列極性觀察。[開機品質關卡](BOOT_GATE.md)

## 卡片及 session

取得本次寫卡授權後，把 [候選卡流程](CANDIDATE_CARDS.md) 的 IMAGE 設為 P3PDUA，使用新的 L。原卡的 BOOT 應為 867e2b05…；如果卡上已有候選，先按該次備份還原。依序 put、check-put、sudo umount；核對 K1 完整 SHA 與 12 檔。操作者另行核准還原時，以同一個 IMAGE、L、備份執行 restore、check-restore、sudo umount，確認原卡 BOOT 全 SHA 及 12/12。

各段沿用同一 K1 與實際 BOOTSESSION。開啟 UART、pcap 並確認獨占。記錄 RFDC／PL readback，包含 AGC 使能值 0x80000320。S4、S5、RDGUI 各自需要新 run-id、空目錄及當次操作者 RF 授權。若 Host 尚未登錄本映像 SHA，停在此處。不可借用舊映像身分。

| 順序 | RF 上限與授權參數 | 實板通過條件 |
|---|---|---|
| S4 | 1 × 16；authorize 與 run 都用 replay-copies 16、總框數 16、60 秒 | COMPLETE；DONE32 增 16，drain 0xD4D00010，16 份 97,440-byte raw，各有一筆 stamp，15 個相鄰間距均為 123,776 ticks。逐窗與逐符號檢查通過。 |
| S5 | 另行授權 1 × 64；replay-copies 64、總框數 64、60 秒 | COMPLETE；DONE32 增 64，drain 0xD4D00040，64 對 raw／stamp，63 個間距相符；另核對 w26 前後無 TX protocol fault。逐窗與逐符號檢查通過。 |
| RDGUI | 另行授權 3 × 16；兩命令都用 replay-copies 16、rd-bursts 3、總框數 48、60 秒 | 三次各 COMPLETE、各增 16，逐 burst 重設相位參考為該 burst 的 w1，各有 16 對 raw／stamp。未作符號校正的 CONDUCTED_STATIC 圖，每張峰值搜尋均應落在零 Doppler bin。 |

總框數在 authorize 使用 `--max-grids`、run 使用 `--grids`。單 burst 參照 [S4／S5 命令](P3PDU.md)，多 burst 參照 [RDGUI 命令](P3PD_LIVE_RD.md)，將 build 和實際 K1 身分換成通過本輪核對的 P3PDUA。每段還需 lost=0、seq 逐窗加一、尾端 FIFO 空、RX 已關、無 cleanup error；按段保存 UART、pcap、配對、decode（可先前 12 份）與原始 RD。PARTIAL、fault、任一數字不符或極性可疑，保留資料並停在該段。可按 Ctrl-C 或建立本段 STOP_REQUEST.json，已提交的一次 replay 最多播完該次上限；需立即停 RF 時由現場操作者斷電。

## 極性判讀

每段對未修改的 raw 執行離線檢查。以下例子中的 L 是本次證據目錄；輸出檔須為新檔。

```bash
PY=/home/lab609/.venv/bin/python3
"$PY" -B runbooks/p3_p0/check_agc_polarity.py "$L/BOOT_GATE/S4/p3_run" --windows 16 --output "$L/S4_polarity.json"
"$PY" -B runbooks/p3_p0/check_agc_polarity.py "$L/S5/p3_run" --windows 64 --output "$L/S5_polarity.json"
for i in 1 2 3; do
  "$PY" -B runbooks/p3_p0/check_agc_polarity.py "$L/RDGUI/p3_run/Burst_$i" --windows 16 --output "$L/RDGUI_polarity_$i.json" || break
done
```

- 每窗從 symbol 2 的 580 個 DMRS 算 H。全 burst 擇一固定 range bin，比對每窗對 w1 的複數相位與振幅。兩群相差約 180° 為反相證據；保留原相位。w1 設定相對相位原點；若整個 burst 同時乘以 −1，僅由這些相對相位無法判定絕對符號。
- 每窗用自己的 DMRS 等化，逐符號對已知 frame101 計算複數投影、相位與相干度。這一步可找到窗內反相，整窗乘 −1 則會被同一窗的通道估計吸收。相位超過 ±160° 且相干度大於 0.95 列為反相；過渡符號的低相干、高 EVM 亦須列出。
- 穩態 w1 以後預期各窗相對相位在 ±20°、相對振幅 0.5–2、全 grid EVM ≤10%、pilot SNR 中位數 ≥23 dB，無反相或不明符號。w0 單列其 14 個符號，任何明確反相均應停；低相干的 w0 報為「無法判讀」。上述量為 conducted 資料品質判準，沒有直接觀測內部 gain_b1。CRC 即使通過仍須核對相位與 RD。
