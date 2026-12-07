# 2026/12/07 P3PDUA conducted demo 實機摘要（BOOT01–04）

**V2.3 在 BOOT04 的 30 張長場交付 30/30 張 CRC 通過的 JPEG 和 30 張原始 RD，零 PARTIAL。** 暖態 JPEG 發布平均 **1.823 s**，較 V2.2 縮短 **12.6%**。線性 p95 為 **2.053 s**，最大 **2.197 s**。28 個間隔中有 4 個超過 2 s，分別止於第 9、10、29、30 張。同日四個 Host 版本均使用 P3PDUA，波形經 ZCU208／XM655 的 DAC → 10 dB → ADC 靜態傳導迴路。展示使用 HTTP 測試 JPEG、已知 frame101 感測 grid、4.900 GHz、30 kHz SCS、1740 子載波、QPSK、LDPC 490/1024、TX/RX 7.2x。[四版計時與資料來源](DAY_SUMMARY.json) · [V2.3 長場發布時間線](../tdm23_20261207_230824/PUBLICATIONS.json)

## 四版實機速度

| 版本與開機 | 長場 JPEG／RD | 暖態間隔 | JPEG 平均 s | 線性 p95 s | 最大 s | >2 s | JPEG fps | RD Hz | 整場 wall s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [V2 · BOOT01](../tdm2_30_20261207_180847/TDM_RECEIPT.json) | 24／24 | 22 | 4.717 | 5.175 | 5.665 | 22/22 | 0.212 | 0.211 | 149.631 |
| [V2.1 · BOOT02](../tdm21_20261207_202542/TDM_RECEIPT.json) | 30／30 | 28 | 3.397 | 3.709 | 3.968 | 28/28 | 0.294 | 0.296 | 136.725 |
| [V2.2 · BOOT03](../tdm22_20261207_214051/TDM_RECEIPT.json) | 30／30 | 28 | 2.085 | 2.301 | 2.783 | 17/28 | 0.480 | 0.482 | 95.414 |
| [V2.3 · BOOT04](../tdm23_20261207_230824/TDM_RECEIPT.json) | 30／30 | 28 | **1.823** | **2.053** | **2.197** | **4/28** | **0.549** | **0.550** | **95.789** |

以各角色自己的單調時鐘發布時間計算。JPEG 從第 2→3 張開始，到倒數第二→最後一張為止，RD 同樣取 SENSE 自己的相鄰間隔。fps／Hz 是各自平均間隔的倒數。wall 包含暖機、預覽、操作者授權及收尾。V2.3 長場的 native session 為 60.045 s，按整場 wall 計為 0.313 JPEG fps。V2.2 的相應值為 68.313 s、0.314 JPEG fps。V2.3 的收益出現在連續發布期間。V2 使用持續輸入，V2.1 起長場使用逐張取走的 producer，各版本分屬不同冷開機。[逐場資料](DAY_SUMMARY.json) · [計時函式](../demo_prep_002c/audit.py#L44)

## BOOT04 的實測依據

- **開機品質。** 23:03 起記錄，UART 的 FSBL 首行為 23:04:00 +08:00。BOOT 為 `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`。boot_gate 收到並配對 16/16 窗。w1–15 pilot SNR 中位數 **23.862 dB**，比 23 dB 門檻高 0.862 dB，EVM 與靜態 tap 相位均通過。BOOT01–03 依序為 28.351、28.704、27.133 dB。四次均 PASS，這批資料未量出這次 SNR 較低的原因。[BOOT04 關卡](../p3_lab_20261207_P3PDUA_boot4/BOOT_GATE/BOOT_GATE.json) · [K1 身分](../p3_lab_20261207_P3PDUA_boot4/put_K1.json) · [UART](../p3_lab_20261207_P3PDUA_boot4/uart.tsv) · [前三次開機](../demo_onboard_20261207_v22/REVIEW.json)
- **短場 23:06。** 2/2 JPEG CRC、2 張 RD，`GRID_LIMIT`，wall 34.554 s。四筆預留為 SENSE 16、COMM 2、SENSE 16、COMM 2，累積用量與 DONE32 依序為 **16、18、34、36**。兩張 JPEG 場沒有排除首個間隔後的暖態樣本。[短場收據](../tdm23_20261207_230634/TDM_RECEIPT.json) · [四筆用量](../tdm23_20261207_230634/RF_RESERVATIONS.tsv)
- **長場 23:08。** 同一開機、encoder 與 SENSE 重疊、自然 CPU 親和性 0–19、OPENBLAS=1、完整 pcap。60 筆預留逐筆對回 job SHA、波形 SHA、drain 份數與 DONE32，累積 540 grids。30 張接收 JPEG 各自與輸入逐 byte 相同，TB SHA 與 decoder proof 的 CRC 相符。兩場均只初始化一次，以 `GRID_LIMIT` 結束，收尾 RX 已關閉。demo native 為 `93ebb083499fb390638bf956c1db9dfb485cc5470a2a0eb5dab0a008315329f6`，boot_gate 使用 `36e03ef1…`。[長場用量](../tdm23_20261207_230824/RF_RESERVATIONS.tsv) · [native 終態](../tdm23_20261207_230824/p3_run/P3_SESSION_RECEIPT.json) · [Host 設定](../tdm23_20261207_230824/HOST_START.json) · [UART／pcap 封存 SHA](../p3_lab_20261207_P3PDUA_boot4/LOGS_SHA256.txt)

## 全天產品與極性

| Host／開機 | demo 場次及結果 | CRC 通過 JPEG | 已發布原始 RD |
|---|---|---:|---:|
| V2／01 | 短場 2／2，有限輸入 6／30，持續輸入 24／24 | 32 | 56 |
| V2.1／02 | 首次預覽在授權前逾時 0／0，短場 2／2，長場 30／30 | 32 | 32 |
| V2.2／03 | 首場 `BURST_EXTRA_WINDOW_OR_LOSS` 0／0，短場 2／2，長場 30／30 | 32 | 32 |
| V2.3／04 | 短場 2／2，長場 30／30 | 32 | 32 |
| **合計** | **11 次啟動，含授權前逾時與已上 RF 的故障場** | **128** | **152** |

表中每場以 JPEG／RD 表示。152/152 張 demo 原始 RD 的全圖峰值均為 **0 Hz**，Host 極性校正關閉。BOOT01 的 RDGUI 資格驗證另有 9 張原始 0 Hz 圖，單獨計數。BOOT04 新增 32 個 demo 感測 burst 與 1 次 gate，共 528 窗，以同一個 checker 重算，對 w1 的整窗反相與逐符號反相均為 0。全天相同判定範圍為 **166 段、2,704 份不同 raw SHA**（demo 2,432 窗、資格驗證 272 窗），兩種反相各 **0/2,704**。V2 達秒數上限後的 16 份未配對 raw、V2.2 首場故障的 14 份未正式配對 raw 均在此分母之外。12/03 修正前 P3PD BOOT02 的 RDGUI 第三張曾出現 **+248.19 Hz**。以上適用於靜態傳導量測。[本日總表及 BOOT04 逐段判定](DAY_SUMMARY.json) · [前三次的 raw 身分與判定](../demo_onboard_20261207_v22/products.json) · [修正前對照](../p3pd_boot_variation_001/REPORT.md)

## 下一個決策點

BOOT03 已觀察到 16 筆 stamp、板端只送出 14 份 IQ。早到 32 RF ticks 的候選與 demod 忙碌模型吻合，當拍的 FSM 與下游握手仍缺 ILA 波形。依操作者決定，下次先用既有 ILA 區分 demod 忽略 marker 與後段排空，再決定是否採用方案 A 的固定節拍追蹤；ILA 操作與 PL 修改均待另行通知。[BOOT03 故障收據](../demo_onboard_20261207_v22/drain.json) · [ILA 程序](../ila_demod_busy_plan_001/PLAN.md) · [方案 A](../rx_tracking_proposal_001/PLAN.md)

本版接續已封存的 BOOT01–03 審查。12/07 下午的逐包分析與 dashboard 截圖、晚間前三版的長尾分解及圖表，分別見[下午報告](../demo_onboard_20261207/REPORT.md)與[晚間 V2.2 報告](../demo_onboard_20261207_v22/REPORT.md)。
