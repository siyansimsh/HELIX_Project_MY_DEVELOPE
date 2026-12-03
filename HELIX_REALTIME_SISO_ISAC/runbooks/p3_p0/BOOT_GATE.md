# 冷開機品質關卡（P3PDU／P3PDUA）

每次冷開機以**第一個 RF session**做一次 S4。使用當次實際 BOOTSESSION、frame101、Vref 800、4.900 GHz、固定 DAC → 10 dB → ADC 接線。開機品質以這一次 burst 的運輸與 IQ 判定。換卡、重開機後，另起目錄重新授權。後續的 S5 或 RDGUI 仍需各自授權。

1. 開機前依原流程啟動 UART 與 pcap，確認板卡獨占、沒有天線或放大器、enp2s0 與 UDP 10000–10002 可用。保留同張卡最近一次有效的 12/12 O_DIRECT `put_K1.json` 至本次目錄，無須為關卡重寫卡。記錄上次斷電／本次上電時間、風扇狀態。保留 UART 到 SD Driver initialized successfully。
2. 在子專案根目錄的互動終端執行以下指令。L 指**該次實體冷開機**的目錄，BOOTSESSION 由操作者明確填入。程式從 K1 選映像，核對已登錄 BOOT 與 Host build。P3PDUA 需具備對應的放行與 localhost 收據。程式直接叫用原本的 authorize，每一項由當班操作者回答；授權只含一次 N=16、最多 60 秒。拒絕授權即停。

```bash
/home/lab609/.venv/bin/python3 runbooks/p3_p0/boot_gate.py run \
  --boot-dir "${L:?請指定這次開機的 results 目錄}" \
  --session-id "${BOOTSESSION:?請填這次開機的 ID}"
```

3. 程式先將 19 個既有唯讀 CSR 各讀兩輪寫入 `$L/BOOT_GATE/cold_csr.tsv`。上電基準需 DONE32、RX_nonempty、lost 均為 0、P3_STATUS 為 D3000000、兩個 IPSM 均 15，並通過時脈／FIFO／ADC 告警檢查。快照 socket 關閉後才執行 S4，一次上傳、一次 TX replay、一次板端 drain。途中可按 Ctrl-C 或在另一終端執行 `touch "$L/BOOT_GATE/S4/STOP_REQUEST.json"`。已提交的 replay 上限仍為 16；需立即終止輸出由操作者斷電。
4. 閱讀 `$L/BOOT_GATE/BOOT_GATE.json`。PASS 須同時符合下表。w0 仍要完整收到與配對，也記錄其 SNR、EVM、相位；其品質數值不參與判定。PASS 只代表這一次 S4。這次 S4 已是正式實驗的開場，不重播來湊第二張 S4 收據。

| 檢查 | PASS 條件 |
|---|---|
| 收發 | COMPLETE、DONE32 差 16、drain 終態 0xD4D00010、sent/received/完整 raw/配對各 16，無錯誤，RX 已關閉。每份 97,440 B、SHA 相符，seq 逐一遞增、15 個 tick 差均 123,776、lost=0。 |
| Pilot SNR | w1–15 全數有估值，580 個 DMRS 所估每窗 pilot SNR 的中位數 ≥23 dB。 |
| 全 grid EVM | w1–15 **每一窗** ≤10%，用該窗 DMRS 等化並對已知 X 比較。 |
| 跨窗相位 | 以 w1–15 的中位功率選單一最強 range bin，各窗有號 tap 相位相對 w1 均在 ±20° 內。保留原極性。 |

5. 品質 FAIL 時停止本次實驗、保存原目錄。確認 cleanup/RX 狀態，依現場程序斷電；**從斷電起先等待至少 5 分鐘**，記錄實際時長與降溫方式。重新冷開、使用新目錄並再次互動授權。**至多重試兩次**，含初次共三次；第三次 FAIL 即停並回報三份收據、UART／pcap 位置、斷電間隔與風扇狀態。這是操作建議，樣本尚未測得最低冷卻時間。若是程序中止、位址回讀異常、ADC 告警、操作者 STOP、cleanup_error 或板況不明，先停下查明，勿將它當作普通品質 FAIL 一直重啟。程式每次只執行一輪。

只要離線回算已存在的資料，使用 `score`。此入口不開 socket、不啟動 session，輸出要用新的檔名。

```bash
/home/lab609/.venv/bin/python3 runbooks/p3_p0/boot_gate.py score \
  "$L/BOOT_GATE/S4" --output "$L/BOOT_GATE/offline_check.json"
```

[八次開機的判準與限制](../../results/p3pdu_boot_sampling_001/REPORT.md) · [P3PDU 後續實驗](P3PDU.md) · [候選卡操作](CANDIDATE_CARDS.md)
