# 下一階段有界實板方案（只準備，未執行）

本文件不授權部署或 RF。須先取得 `P3_INTEGRATED_BUILD_READY_NOT_DEPLOYED`，完成新 BOOT 對應的 acquisition binary／sealed launcher 身分綁定，再由使用者另行授權部署與 RF，並確認接線。

固定 exact 4.900 GHz、BW_LOW、QPSK、n_re145、490/1024、TX7.2x→RX7.2x、TX 固定 10 dB、RX 額外 0 dB、conducted。使用原三塊短片 C0→C1→C2、每塊原 priming＋measured、批次擷取後 canonical decoder；波形、SSB、分片、等待參數與 decoder 不另調。

| 版本 | session 與 campaign | 批次 | 額度 |
|---|---|---|---|
| 原 e81 | 新 session；新 campaign，不能沿用 E1 | R1 C0→C1→C2、R2 C0→C1→C2 | 6 acquisition / 12 TX / 6 RX / 0 retry / 0 ILA acquisition |
| P3 候選 | 部署後另一新 session；另一新 campaign | 同上 | 6 acquisition / 12 TX / 6 RX / 0 retry / 0 ILA acquisition |

原 e81 用原已封存 acquisition。P3 用新的身份綁定及 `p3_application_adapter.cpp` 之條件完成控制，不能直接執行舊 `helix-e1` 或偽造 e81 SHA 讓 gate 通過。這是「預載＋fault/完成契約」整體候選對照，新增完成 barrier 是明確差異。

開始前：核對各自 BOOT／BIT／LTX／Host binary SHA、實際開機 session、10 dB 接線、專網與 UART、板卡獨占、TX 停止；確認新 campaign 不存在且輸出可保存。不得覆寫既有 E1、P1、E2 或 P3 證據。

每塊保存：原 raw/PCAP/transport/decoder receipt、CB/TB CRC、TB SHA；P3 另保存 arm baseline、commit/release/start/complete counters 與 fault 原值。完整接收／partial／no-data timeout／CRC FAIL／identity FAIL／PASS 分列；未開始的區塊不算 CRC FAIL。

停止條件：P3 fault、控制異常、保存異常、錯誤 BOOT/profile/session、接線或安全條件失效，停止該整份 campaign。不得為湊分母重跑。一般 DATA timeout／CRC FAIL 依原既定分類保留；只有 P3 completion 與狀態健康才可進下一塊。

判讀：比較兩版可用性、內容正確性與同交易供料事件。六次 PASS 是有界實板結果，不直接改寫歷史兩筆 CRC 故障根因。若出現 fault，保留第一個異常與未開始清單，停止後再決定復原。

回退：原 e81 BOOT 與匹配 LTX 保留在 `../HELIX_RX72_PSS_RESET_UNCACHED_BUILD_001/artifacts/`，SHA 見 `INPUTS.json`。回退也是另行授權的部署／重新上電操作，建立新 session，使用原 e81 Host；本輪不執行。
