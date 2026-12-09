# HELIX MP4 OTA 結案與即時 SISO ISAC 交接

日期：2026-11-13。此文件是已封存實板證據與後續需求，不是即時串流或 sensing 已驗證的聲明。使用者決定結束以 MP4 兩輪各 47/47 作為本階段門檻；下一階段為 Live Camera → exact 4.900 GHz OTA → 接收影像網頁，搭配真實 RF visualization 和具相干性驗證的 Range–Doppler。

## 可引用的實板基準

- Conducted：`results/p3_mp4_30s_conducted_20261111_003/MOVIE_COMPLETE.json`；兩輪共 94/94 CRC/TB identity PASS，兩份 MP4 SHA 均 `1929b0f358fbd05362425c64b69316e543b1b7490201462683941558b54ae19b`，使用者畫面、聲音、播放至結尾確認分別在 `received/R1/PLAYBACK_CONFIRMATION.json` 和 `received/R2/PLAYBACK_CONFIRMATION.json`。這是 conducted 條件，不是 OTA 的連續穩定性證據。
- OTA：`results/p3_vop470_ota_final_20261113_001/MOVIE_COMPLETE.json` 與 `report_001/CHUNK_RESULTS.csv`。R1 45/47 PASS、C9 TIMEOUT_NO_DATA、C32 CRC FAIL；R2 47/47 PASS。R2 `received/R2/received.mp4`，121772 bytes，SHA 同上；`received/R2/VERIFIED.json` 綁定當次來源，`received/R2/PLAYBACK_CONFIRMATION.json` 是使用者實際觀察畫面、聲音和結尾。狀態 `MP4_OTA_SINGLE_RUN_E2E_VERIFIED`；同時 `TWO_RUN_RELIABILITY_NOT_DEMONSTRATED`。R1 不可改為成功，間歇性錯誤未結案。
- P3 candidate `HELIX_P3_GRID_PRELOAD_E81_001`；BOOT SHA-256 `867e2b05b92118efc8bca96a351a74ff835b2c5ee69c0ad373a0cfb6fec29a28`；本次 OTA Host binary `research/HELIX_P3_VOP470_OTA_FINAL_20261113_001/p3/acquisition_001/build/mp4_runner` SHA-256 `35bcecb1bb21aa22347d1fd2a3eff4dfa214fcf4c940155ac081a5acbb3a5b22`。實際版本綁定見原 campaign `CAMPAIGN.json`、`SESSION.json` 與封存 package，不從 Git HEAD 推導部署身份。
- PHY：exact 4.900 GHz、BW_LOW、30 kHz、n_re=145、QPSK 490/1024、TX7.2x → RX7.2x → Host；VOP code 470 的當次實板 preflight 與電壓證據在 `results/p3_vop470_ota_final_20261113_001/VOP_PREFLIGHT/RESULT.json`。OTA 天線、距離、拓樸以該 campaign `FIELD_EVIDENCE.json` 為準，不保證今天仍然成立。

## 失敗案例轉為系統需求

`research/HELIX_VOP470_OTA_R1_ANALYSIS_20261113_001/RESULT.md`：C9 的 P3 priming / measured 合格完成，而 Host 0 bytes；PSS、packet sync、RX export 等內部失效階段未知。C32 收到完整 grid，但三個 CB CRC FAIL、known-TX EVM 81.74%、14 個 symbol 均有 pre-FEC 錯誤；同 payload 的 R2 C32 EVM 21.59% 且成功。R1 非中心功率沒有局部塌陷。兩者不可混為同一根因；未證明 C32 為 TX FIFO underflow 或 ADC clipping。

## Live JPEG 與 sensing 的必要契約

- 每張獨立 JPEG 使用明確 frame ID、片段序號、長度與接收完成條件；CRC FAIL、timeout、缺塊或身分不符時丟棄或明顯標記失效，不顯示損壞或混用的影像。
- 失敗後，後續完整有效 frame 能自動恢復顯示；不得以 camera preview、TX source 或 replay 假作 RF 接收結果。每個顯示 frame 必須可追溯到該次 RF acquisition 與校驗。
- 明確量測各端點與分母：實際顯示 FPS、有效 goodput、frame loss、從錯誤至恢復的時間、端到端延遲，並分開 timeout、CRC、partial、過期等原因。尚無本系統的有效實測數值。
- 現有 P3 是按 acquisition 啟動的有限 one-shot／priming+measured 路徑，含封包、同步、completion 與 Host 解碼開銷；不能以 MP4 單輪成功宣稱連續串流、低延遲或預期 FPS 已達成。須設計 frame 邊界、背壓、丟棄及恢復並實測。
- sensing 必須對缺樣、時間戳、frame 間相位相干性及校準明確標記和驗證；缺樣或相位失相干時不可偽裝成連續 slow-time 量測或可信 Range–Doppler。此處沒有對應的實板相干性證據。

## 未執行的 campaign

`results/p3_vop470_ota_final_20261113_002/PARKED_NOT_REQUIRED_FOR_CURRENT_DEMO.json` 為行政停放標記，RF claim 未消耗；不是故障或完成紀錄，也不是 launcher 層的執行阻擋。未授權啟動。無需為本里程碑重跑 MP4。原成果和 claim 保留。
