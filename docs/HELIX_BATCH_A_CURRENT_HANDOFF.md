# HELIX Batch A — Current Handoff

2026-10-20 00:44最新實板結果：candidate_007以新動態Batch ID `HELIX16QAM_10DB_CHUNK1_RECHECK_005`完成唯一1＋1 acquisition嘗試，**`CONTROL_FAIL`／triggerRX回覆逾時或短回覆**。PCAP RX端點13筆／97,444 bytes，形狀不符；沒有保存合法raw，worker初始化1次但decode0筆，CRC／identity／前八個symbols異常是否重現均N/A。實際1 acquisition／2 TX reservations／2 triggerTX／1 triggerRX／0 retry，249 board commands；claim已消耗。原cleanup最後送出enableRX0，但cleanup_ok=false、無獨立RX-disabled確認；PCAP／worker已結束、Host lock已釋放。詳見 [live補充報告](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/LIVE_RESULT_SUPPLEMENT.md)；本批已停止，不追加RF或重組。

2026-10-20 Host入口修補已結案：candidate_007動態Batch ID及9項局部檢查保留，**同一binary可重用於不同合法的原Chunk1／10 dB單筆批次**；上述新RF批次直接沿用封存binary，沒有再次編譯或重跑Host smoke。candidate_006、舊pins及原始evidence未改。身分與操作入口見 [candidate_007 REPORT](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/acquisition_candidate_007/REPORT.md)；其中LIVE_NOT_EXECUTED是該Host修補階段的歷史狀態。

2026-10-19 23:33前筆MP4實板狀態見第31節及 [live result supplement](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/LIVE_RESULT_SUPPLEMENT.md)：`HELIX16QAM_10DB_CHUNK1_004` 完整收到97,440 bytes／12包、PCAP/raw一致，但fresh **CB CRC 0/6、TB CRC FAIL**；沒有DATA_READY／ACCEPT，worker STOP_FAILED退出，0 retry。先前10 dB原Chunk0 PASS_ONCE保留，未重跑。兩塊影片尚未完成，正式assembler目前也不支援跨batch來源重組。**最終 MP4 Demo：30秒／480p／有聲／TX7.2x→RX7.2x／逐步支援16QAM、64QAM／最終即時串流。** 歷史結果與已消耗額度不變。

更新：2026-10-15 16:09（Asia/Taipei）。**A01／A02 保留既有 PASS_ONCE；MP4 Chunk 0 timeout 後，另獲授權的一筆純 canonical TX7.2x→RX7.2x 也為 timeout_no_data，詳第 12、13 節。**兩筆各自實際用量 1 process／2 TX reservations／2 triggerTX／1 triggerRX，均已停止、無 retry。MP4 Chunk 1 未啟動。沿用 operator 約 15:37 重新上電後的新 successor session；未恢復舊額度。原始 evidence／歷史結果均未改寫。

**後續接線更正與新結果（第 14–16 節）：**操作者確認第 9 節 A02 RX8 PASS 及第 12、13 節兩筆 timeout 都使用 30 dB 衰減器取代預定 20 dB，原結果不變。約 18:25 重新上電並換回標示 20 dB 後，第 16 節的唯一純 RX7.2x 1+1 已完成 **PASS_ONCE**；未接續 MP4。

## 1. 原目標

Hardware-first Batch A：**A01 RX7.3 實板取得＋固定 Host 解碼；A02 RX8 實板時域擷取。**不重啟全面 XSim／參數矩陣。

[原 BATCH_A_PLAN](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_ZCU208_HARDWARE_CAMPAIGN_ELIGIBILITY_001/BATCH_A_PLAN.md)保留 case 契約；其中初版 READY=0/2 與 A01 入口缺口已被後續工作更新。提案中的 Batch 額度不是現存 live 授權。

## 2. A01 已完成成果

- Standalone／reusable 入口已建立，可綁定不同 run／session／output root／claim，保留防覆寫、額度與板卡獨占檢查。
- recorder→classifier 共用 run context／實際 PCAP／identity 路徑的整合已[完成離線修正](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_A01_POSTPROCESSING_BINDING_FIX_001/REPORT.md)。舊 RECHECK_003 的後處理錯誤與其 no-data 收發紀錄仍保留。
- **`A01_RX73_REBOOT_RECHECK_001` 已完成 A01「實板取得＋固定 Host 解碼」的單次功能目標。**重新上電後的原始 classifier 為 PASS，正式解讀維持 **PASS_ONCE**；不搬動資料，不要求為對齊 Batch 名稱再做一次。

真正成功 run 的完整路徑：

```text
/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_BATCH_A_RX73_STANDALONE_HOST_BINDING_001/A01_RX73_REBOOT_RECHECK_001/
```

| 項目 | 同一成功 run 的結果／身分 |
|---|---|
| BOOT SHA-256 | `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`；active BOOT 依 operator attestation |
| 實際 runner SHA-256 | `5009bb62d861808e81e8db0b6e52118b07fcebca5c5d69dda62838e3b7b615cc` |
| Profile | exact4.900GHz、20dB conducted、BW_LOW/SCS30、QPSK/n145/r490/1024、ssb_sync10392、TX7.2x→RX7.3 |
| Transport | **91,088 B／12 datagrams**（11×8192＋976）；PCAP/raw 一致；無額外 RX data、truncation 或已觀察的 drop |
| Positions／valid lanes／soft LLR | **22,772／21,867／43,734** |
| Pre-LDPC hard errors | 31，per-CB `[9,9,13]`；已由 LDPC 修正 |
| CRC／BER | **CB 3/3 PASS、TB CRC PASS、payload BER 0/21,504** |
| Payload SHA-256 | `abb6c05f86e9dc5c8817f54997396c9ee68895d5f41e35ba34a5877f501c1e1b` |
| Status isolation | 前置 21 RFDC config PASS；前置 15 status=`SKIPPED_BY_EXPERIMENT`；後置 36 reads 保留 |

必要 receipts：[POSTRUN_REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX73_REBOOT_SINGLE_RECHECK_001/POSTRUN_REPORT.md)、[原始 RUN_RESULT](../results/operator_campaigns/HELIX_BATCH_A_RX73_STANDALONE_HOST_BINDING_001/A01_RX73_REBOOT_RECHECK_001/RUN_RESULT.json)。前者連結原 manifest、decode、PCAP／raw 身分與 checksums。既有 candidate／launcher 路徑由該 run 的 `SESSION_AUTHORIZATION.json` 定位；舊 live command 不可直接重啟。

## 3. 最新追加 RX7.3

**目前可確認的最新已授權追加，就是上述 `A01_RX73_REBOOT_RECHECK_001`；已完成，本輪沒有再執行。**第 2、3 節指同一筆，只計一次。

| 項目 | 實際紀錄 |
|---|---|
| 執行時間 | 2026-10-14 23:56:48～23:56:49（+08:00） |
| Session | `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261014_APPROX2340_RX73_RECHECK_001`；operator 估計開機約 23:40 |
| 結果 | **PASS_ONCE**，詳第 2 節；不是另一筆重複性測試 |
| 已消耗用量 | **1 process／2 TX reservations／2 triggerTX／1 triggerRX；0 retry**；250 board-control datagrams |
| 結束 | 單筆授權已用完，ledger 已記完成；不重新啟用 claim／quota |

[原 ledger](../results/operator_campaigns/HELIX_BATCH_A_RX73_STANDALONE_HOST_BINDING_001/A01_RX73_REBOOT_RECHECK_001/engine/budget.jsonl)與[事後核對](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX73_REBOOT_SINGLE_RECHECK_001/postrun/POSTRUN_REVIEW.json)均可對應同一 run。

本輪未找到此 run 之後另一筆已綁定且待完成的 RX7.3 attempt。前輪「同 session 下一筆」只是建議，沒有自動產生授權或結果。若另有尚未交回 receipts 的追加 run，必須個別記 **RESULT_PENDING**，其 session／用量為 UNKNOWN；不得用此 PASS 代填或合併不同 run。

## 4. 尚未解決的獨立缺陷

**Shared RX no-data root cause＝UNKNOWN。**「開機後未完成正常初始化」與「運行中失常、既有恢復流程不足」尚未區分；power-cycle 後恢復及本筆 PASS 均不是 `ROOT_CAUSE_FIXED`。

既有 A01 triage 中的最後 no-data 與該次 A01 PASS，其 BOOT 聲明、runner、profile、fixture、前置 status 開關相同，但期間確有開機／其他平台操作，並非只改電源的受控對照。此歷史比較不涵蓋第 12 節的新 MP4 payload。普通 RX reset 與完整 boot 的狀態涵蓋不同；register 相同不證明 FSM／FIFO／CDC 相同。原 13-read 計畫只讀 2 筆且狀態歸屬不完整，**不是失敗狀態快照**。

詳[既有 triage 的 power-on 補充](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_SHARED_RX_NO_DATA_ROOT_CAUSE_TRIAGE_001/RX73_POWERON_UPDATE.md)。保留此獨立缺陷，不把 A01 單次功能完成改寫成可靠性結案；目前不追加 RX7.3/RX7.2x 診斷。

## 5. A02 下一步

**最小 RX8 Host 接入已完成（第 7 節），並已完成首次實板 capture contract PASS_ONCE（第 9 節）。**沿用原 acquisition／1＋1／completion barrier／cleanup 與 reusable run context；不重做 A01，不追加 live。

| 可重用成果 | 已有資格／必要限制 |
|---|---|
| [RX8 Host contract qualification](../research/exact4900_candidate_fix/build_abr_cc_successor/reports/rx8_host_length_buffer_parser_contract_qualification_001/REPORT.md) | `RX8_HOST_CONTRACT_123776_OFFLINE_QUALIFIED`；同目錄 `candidate/lib/radio_control_10392.cpp`、`candidate/rx8_frame_contract.py`、`candidate/analyze_rx8_visibility.py`。既有 11 個離線 contract cases 通過；binary 是 mock probe，**不是 live runner** |
| [Producer XSim 永久證據](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX8_FRESH_XSIM_SUCCESS_EVIDENCE_SEAL_001/REPORT.md) | `RX8_FRESH_XSIM_EVIDENCE_SEALED_PASS`；資料在同目錄 `fresh_run/`。Target 15,472 paired beats＝30,944 complex samples＝123,776-byte equivalent；marker、ordering、termination／額外 valid 檢查通過 |
| Canonical fixture | `packet_boundary.txt` 已封存，source／fixture 身分可由上述 XSim `fresh_run/SOURCE_IDENTITY.json`、`SNAPSHOT_IDENTITY.json` 追溯；不重生 waveform、MAT 或 fixture |
| A02 Host binding 已完成 | **123,776-byte source** 已接到原 1＋1 acquisition；新 RX8 dispatch／run context／identity／完整 PCAP／classifier 與 binary 已離線驗證。使用第 7 節的新入口；原 qualification mock probe 仍不是 live runner |

A02 固定驗收：**123,776 B／16 datagrams（15×8192＋896）**，不能有第 17 包；LE int16 `I0 I1 Q0 Q1`、Q15、既有 marker／I/Q visibility 指標。16 包是下游 Host contract，producer XSim 未模擬 UDP packetizer。沒有獨立 live golden waveform，不加任意數值 PASS 門檻，不要求 TB CRC／BER。

RX8 是**同步後、pre-FFT 擷取**，不是 free-running ADC；0 bytes 不能直接解讀成 ADC 無訊號。已完成的長度、fixture 與 producer XSim 工作不再重做；舊 RX8 qualification 文件中的 PRE/POST 提案不沿用為本次工作範圍。

## 6. 當前操作狀態

| 項目 | 最新已知與界線 |
|---|---|
| 板卡 session／BOOT | Operator 確認 10/15 約 15:37 重新上電，仍為未更換的 successor SD／BOOT；新 session `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261015_APPROX1537_MP4_FIRST_LIVE_001`。10/14 舊 session 已結束；未新增 BOOT identity 命令 |
| Owner | 延續 operator-attested lab609 獨占；16:08:59 native Host 核對純 RX7.2x 測試後共享 lock 已釋放 |
| Host 程序／PCAP／ports | MP4 與後續純 RX7.2x runner／capture 均已結束，10000／10001／10002 空閒；既有 UART screen 保留 |
| 最後 cleanup | 10/15 16:07:14.330330，純 RX7.2x 的 `enableRX 0` 已送出；無獨立硬體 disabled-state readback |
| UART | 本次在既有 screen PID 1056386 啟用 task log 後關閉記錄；0 bytes，沒有本次 UART 內容證據。沒有另開接收器；A02 舊 UART log 保留，不冒充新 session |
| 授權／用量 | MP4 與另獲授權的純 RX7.2x 各 1 process／2 TX reservations／2 triggerTX／1 triggerRX，均已關閉、無 retry；MP4 Chunk 1 未發送。A01／A02 舊 claim／已消耗額度不變 |

**目前停在：A01／A02 既有 PASS_ONCE、MP4 Chunk 0 與後續純 canonical RX7.2x 均 timeout_no_data、shared no-data 根因仍 UNKNOWN。**所有本次已授權工作完成並停止，不自動追加其他 cases／RF。


## 7. A02 Host 整合已完成（2026-10-15）

任務 `HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001`：**`BATCH_A_A02_RX8_HOST_READY`／`LIVE_NOT_EXECUTED`**。不重做已完成 Host build／離線確認；若未來實板獲授權，從本任務的逐 run pending launcher 承接。

- [REPORT／待授權命令](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/REPORT.md)
- [Build receipt](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/BUILD_RECEIPT.json)、[binary／launcher／source identity](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/SOURCE_AND_RUNNER_IDENTITY.json)、[source diff](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/SOURCE_DIFF.patch)
- [22 項離線檢查](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/offline_checks/verification_002/OFFLINE_TEST_RESULTS.json)：兩個 contexts 的 recorder→實際 PCAP→parser/analyzer→classifier 通過；第 17 data datagram 拒絕，控制 ACK／Host TX／其他 UDP 不混算；missing/identity error 分類與無 raw 指標限制通過。
- 原順序 A、RX-disabled priming、completion barrier／timeout／cleanup 保留；source scope 與 6-case sequence mock 通過。qualified parser／analyzer byte-exact，無 RTL／BOOT／ARM firmware／waveform／DSP math 修改。
- 新 binary SHA：`3277dd63eebc16f894cae5c2ff4cf66fe9ca35747b32524d67006b30f49185e5`。可重用於不同 run；沿用共享 board lock，每個 run 均需獨立授權／claim。
- `SESSION_AUTHORIZATION.template.json` 為 **false／PENDING**。未建立 live run／claim，未啟用 1 process／2 TX reservations／2 triggerTX／1 triggerRX 提案額度，無 retry。板卡當前 session／owner 仍未確認。

完成後已停止。這是 Host ready，不是 RX8 live PASS、RF/ADC 全鏈完成或 shared no-data 根因修復。


## 8. A02 首次 live 的準備階段紀錄（已由第 9 節完成結果接續）

使用者已授權 `HELIX_BATCH_A_A02_RX8_FIRST_LIVE_001` 單筆 1／2／2／1、無 retry；新 run ID `A02_RX8_FIRST_LIVE_001`。封存 binary／launcher／fixture／profile 與 native Host 路由／ports／lock 已核對，未重編或重做資格化。

當時 `WAITING_OPERATOR_STATE_CONFIRMATION / LIVE_NOT_EXECUTED`：已一次詢問現場 session 延續、lab609 獨占、20 dB 接線與原 UART 記錄狀態，尚未收到回答。sudo 需使用 operator Terminal 本機認證。未建立 session authorization、live output／claim，live process／TX／trigger／board commands 全為 0。

承接 [FIRST_LIVE REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_BATCH_A_A02_RX8_FIRST_LIVE_001/REPORT.md) 及已準備的 `MANUAL_LIVE_COMMAND.sh`；收到現場確認後才啟動這一筆。A01 PASS_ONCE、A02 Host ready 與 shared no-data UNKNOWN 均不變。


## 9. A02 首次 RX8 live 已完成 — PASS_ONCE（2026-10-15）

`HELIX_BATCH_A_A02_RX8_FIRST_LIVE_001`／run `A02_RX8_FIRST_LIVE_001` 已於 **01:16:57～01:16:58（+08:00）**完成唯一一筆，原 classifier=`RX8_CAPTURE_CONTRACT_PASS`，正式解讀為 **RX8 live capture contract PASS_ONCE**。沒有修改 classifier 或重跑。

| 項目 | 本筆結果 |
|---|---|
| Bytes／RX data datagrams | **123,776／16**（15×8192＋896） |
| Samples | **30,944 complex samples**／**15,472 paired SSR2 beats equivalent** |
| PCAP／raw | 逐 byte 一致；PCAP drops／socket overflow／NIC error-drop／truncation／extra RX data 均為 0 |
| Marker | I0、I1 的 paired-beat indices 都為 **[0]** |
| Visibility | RMS 0.006359179952 FS；mean power −43.931977703 dBFS；zero ratio 0；saturation／near-full-scale words 0／0 |
| 用量 | **1 process／2 TX reservations／2 triggerTX／1 triggerRX，0 retry**；249 board-control datagrams |
| Cleanup／ownership | `enableRX 0` 已送出，無獨立 readback；01:17:41 Host lock／ports／runner／capture 釋放確認 |

Session 與 BOOT 延續第 3 節既有成功 session，由本次 operator「全對」確認；runner SHA 為第 7 節的 `3277dd63eebc16f894cae5c2ff4cf66fe9ca35747b32524d67006b30f49185e5`。完整 identity／PCAP／raw SHA、原 manifest／ledger／visibility／checksums 見 [POSTRUN_REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_BATCH_A_A02_RX8_FIRST_LIVE_001/POSTRUN_REPORT.md) 及 [原 RUN_RESULT](../results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_FIRST_LIVE_001/RUN_RESULT.json)。

A01 保持原 PASS_ONCE，不計新 transaction。A02 不做 TB decoder／CRC／payload BER，不宣稱 UDP 直接量測 PL TLAST、RF/ADC 全鏈完成或重複性已成立；shared no-data 根因仍 **UNKNOWN**。本次 claim／ledger／額度已結束，**完成後停止，無 retry／補跑／追加 case**。

## 10. MP4 應用 bridge 接入（2026-10-15，Host 環境缺口待處理）

`HELIX_MP4_RF_APPLICATION_BRIDGE_001` 已完成可重用兩塊入口與 Host build，沿用封存 4193-byte／2-chunk MP4、HLXAPPV1、TX7.2x waveform、RX7.2x Host decoder／assembler及 successor 1+1 原順序 A。兩個不同 context 的 recorder／classifier、缺塊／CRC／身分錯誤拒絕、第一筆失敗即停止均通過離線測試；保存的實際 decoder receipts replay 也重組出原 SHA 的 4193 bytes。沒有新 RF。

狀態為 **MP4_RF_APPLICATION_BRIDGE_BLOCKED／LIVE_NOT_EXECUTED**。唯一 blocker：本機 MATLAB 新啟動 decode 未產生 backend 輸出，ServiceHost 記錄 `AuthenticationServiceError`，尚待 operator 本機登入／授權就緒。該 task-owned MATLAB process 已停止；不能將保存 decoder receipt 的 replay 當本輪新 decode PASS。

完整入口、實際 binary／launcher SHA、來源差異、測試、補做尚缺 fresh decoder 的命令與待授權 live 計畫見 [MP4 bridge REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/REPORT.md)。入口另有 offline-readiness gate，目前拒絕 live。未來上限 2 acquisition processes／4 TX reservations／4 triggerTX／2 triggerRX、無 retry、第一筆失敗即停止；本輪未啟用此額度，也未取得實際板卡 lock。

A01／A02 的既有 PASS_ONCE、claim／消耗額度與 shared no-data **UNKNOWN** 均不變。未修改 Monitor、RTL、BOOT、ARM firmware、DSP／decoder math；未做其他 split／參數 campaign。先承接唯一 Host 環境缺口，實板兩塊傳輸與播放另行授權。

## 11. MP4 fresh Host decode 已完成（接續第 10 節，2026-10-15）

`HELIX_MP4_FRESH_DECODE_MANUAL_HOST_RECOVERY_001` 完成 **MP4_RF_APPLICATION_BRIDGE_HOST_READY／LIVE_NOT_EXECUTED**。操作者登入後，Ubuntu native 環境確認 MATLAB R2025b Update 4／5G Toolbox 25.2 可執行；兩個不同 synthetic RX raw 各完成一次新的固定 Host decode，CB CRC 均 3/3、TB CRC PASS、decoded TB 與各自 chunk identity／payload SHA 相符。沒有用舊 decoder receipts 代替，也沒有繞過 backend hash gate。

本次 fresh decoded TB 經既有 HLXAPPV1 assembler 重組為 **4,193 bytes**；SHA-256 為 `e49d34e7953c3408549fc6c6ce914048c2a6d558da47513d32ba78d2e09d33e4`，與原 MP4 相同。首次同一 Python process 的 Chrome 媒體檢查遇到 `Bad file descriptor`，未發布成功檔案；保留該紀錄，使用既有獨立 assemble CLI 對同一 fresh outputs 完成重組與媒體檢查，沒有重跑 decoder。人工播放 NOT_RUN。

詳見 [fresh recovery REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_FRESH_DECODE_MANUAL_HOST_RECOVERY_001/REPORT.md) 與 [新驗證 receipt](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_FRESH_DECODE_MANUAL_HOST_RECOVERY_001/RECOVERY_VALIDATION.json)。Bridge readiness／runtime pins 已依新證據更新，原 BLOCKED receipts 存於 recovery 的 `before/`。application framework／binary／waveform／decoder math 均未改動或重建。

本輪 acquisition processes／TX reservations／triggerTX／triggerRX／board commands 全為 **0**，未連接 ZCU208，未取得 board lock；Batch plan 仍 `execution_authorized=false`。下一步等待另次明確的兩塊 MP4 RF 授權（原提案上限 2／4／4／2、無 retry、第一筆失敗即停止）。A01／A02 的既有結果與 shared no-data **UNKNOWN** 保持原樣，完成後停止。

## 12. MP4 首次兩塊 live 已停止（2026-10-15）

`HELIX_MP4_RF_TWO_CHUNK_FIRST_LIVE_001`：**MP4_RF_CHUNK_FAIL／PLAYBACK_NOT_RUN**。Operator 確認約 15:37 由原 successor SD／BOOT 重新開機，並明確核准本筆 2／4／4／2、無 retry。MATLAB R2025b／5G Toolbox、封存來源 140 個 SHA pins、native Host 與 PCAP 啟動均通過；沒有重編、重生 waveform 或修改 decoder／acquisition。

**15:51:50～15:51:51，Chunk 0 原 classifier=`TRANSPORT_FAIL — timeout_no_data`：0 bytes／0 個 RX data datagrams。**全 UDP PCAP 保存 461 packets，含 24 個 Host TX data，所載 canonical priming＋Chunk 0 waveform bytes／SHA 與封存來源一致；2 次 triggerTX 與1 次 triggerRX ACK 符合，completion 0→1 barrier PASS。PCAP kernel drop、socket overflow、NIC error/drop delta 均 0。這些只界定 Host transport／control 證據，未定位 RF／ADC／同步內部機制。

實際 **1 acquisition process／2 TX reservations／2 triggerTX／1 triggerRX，0 retry**；250 Host→board control datagrams。第一塊失敗即停止，**Chunk 1 未啟動**。無 raw，未呼叫 live Host decoder，CB／TB CRC、chunk identity、payload BER、重組 SHA 與媒體驗證均 N/A／NOT_RUN；沒有 recovered MP4，沒有用 TX reference 或舊 synthetic decode 補資料。

PCAP 最後 control=`enableRX 0`；沒有獨立 disabled-state readback。15:53:41 native Host 確認 runner／tcpdump、HELIX ports 與共享 board lock 已釋放。新 session 的既有 screen log 與 UART slice 為 0 bytes，不能宣稱 UART 無錯誤。Batch／child claim、consumed marker、manifest、ledger、transport／PCAP、cleanup、checksums 均保存，未使用額度不可重啟。

詳見 [本次 REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_TWO_CHUNK_FIRST_LIVE_001/REPORT.md)、[RESULT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_TWO_CHUNK_FIRST_LIVE_001/RESULT.json) 與 [原 Chunk 0 classifier](../results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/HELIX_MP4_RF_TWO_CHUNK_FIRST_LIVE_001_C0/RUN_RESULT.json)。A01／A02 既有 PASS_ONCE 保持原樣；共享 no-data 根因仍 **UNKNOWN**。已停止，未追加實驗或 root-cause campaign。

## 13. 額外授權的純 canonical TX7.2x→RX7.2x 單筆（2026-10-15）

使用者另要求「幫我做一次純txrx7.2測試 我看看是否還timeout」。`HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001` 於 **16:07:13～16:07:14** 執行唯一一次：**TRANSPORT_FAIL — timeout_no_data，0 bytes／0 datagrams，等待 201.447084 ms**。沿用約 15:37 successor session、exact 4.900 GHz／20 dB／BW_LOW／SCS30／QPSK／n145／490/1024／10392；新授權、新 output 與 consumed marker，不動 MP4 舊額度。

重用先前純 RX7.2x 的可重用 binary `6fdfa19e3b22b148318d7c797131793c3c5836ddc0363ee59422355e21238b88` 與 canonical waveform，未重新編譯或重生。完整 PCAP 的兩次 Host TX 各 97,440 bytes 都與 canonical waveform 逐 byte 相同；沒有 RX data，kernel drop／socket overflow／NIC error-drop 均 0。Completion 0→1 與 trigger ACK 通過。

本筆實際 **1 process／2 TX reservations／2 triggerTX／1 triggerRX，0 retry**；最後 `enableRX 0` 已送出，無獨立讀回；16:08:59 Host lock／ports／runner／capture 釋放。無 raw，未 decode，CRC／BER／payload SHA N/A。UART log 0 bytes，不作機制證據。

完整 [REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001/REPORT.md) 與 [RUN_RESULT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001/RUN_RESULT.json) 已保存。此現象也出現在 canonical payload；但兩筆 runner 不同，不是僅換 payload 的受控對照，根因仍 **UNKNOWN**。已停止，不追加測試。

## 14. shared RX no-data：接線更正與內部觀察方案（2026-10-15，未執行）

操作者事後更正：第 12、13 節兩筆 0-byte 交易當時是以 **30 dB 衰減器取代 20 dB**，標稱 conducted 總衰減 30 dB。原收包結果與封存 classifier 不改寫，但原先「當日按 20 dB fixture 實測失敗」的解讀不再成立；多出的標稱 10 dB 衰減可能造成 PSS 前訊號不足，尚無 PSS event／ADC I/Q 的直接證據，根因維持 **UNKNOWN**。

既有 cleanup 後 13 筆 route／Stream Manager 唯讀結果是 **CONFIGURATION_MATCH_DATAFLOW_UNKNOWN**，不作內部資料流證據；見 [13-read REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_SHARED_RX_ROUTE_SM_POST_RX72_READBACK_001/REPORT.md)。後續方案與目前映像 probe 可行性見 [內部資料流觀察補件](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_SHARED_RX_NO_DATA_ROOT_CAUSE_TRIAGE_001/INTERNAL_DATAFLOW_OBSERVATION_ADDENDUM_20261015.md)：封存 source 有 PSS 前 I/Q、事件、packet_sync、OFDM、M08/M09 與 shared export 訊號，但目前 BOOT 沒有可確認、可操作的匹配 probe map；DCP 的唯讀 debug-core 查詢受本機 SD-FEC license 阻擋。這只是下一筆診斷的設計／可行性確認，未改 RTL／BOOT、未連板或發 RF，也沒有承接任何舊 live 額度。

## 15. 30 dB 受影響 run 補註與 20 dB 單筆待授權計畫（2026-10-15）

按操作者事後確認，第 9 節 A02 RX8、第 12 節 MP4 Chunk 0 與第 13 節純 canonical RX7.2x 的 **planned attenuation=20 dB、actual attenuation=30 dB（30 dB 取代 20 dB）**。三筆各自新增獨立的 [A02 接線補註](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_BATCH_A_A02_RX8_FIRST_LIVE_001/ATTENUATION_CORRECTION_20261015.md)、[MP4 接線補註](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_TWO_CHUNK_FIRST_LIVE_001/ATTENUATION_CORRECTION_20261015.md) 與 [canonical 接線補註](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001/ATTENUATION_CORRECTION_20261015.md)；原 manifest、PCAP、receipts、checksums 與消耗額度均維持原樣。A02 的 `RX8_CAPTURE_CONTRACT_PASS`／PASS_ONCE 仍成立，但屬 **30 dB 實際接線**；後兩筆原 `timeout_no_data` 也仍成立，卻**不再是今日 20 dB canonical fixture 的失敗樣本**。A02 與後兩筆屬不同 boot session／交易，不能把 30 dB 單獨認定為 no-data 根因；shared 根因仍 **UNKNOWN**。

內部 instrumentation、PSS 門檻／`ssb_sync` 修改及重複狀態稽核暫停。唯一下一筆規劃是[20 dB canonical RX7.2x 1+1 待授權計畫](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX72_CANONICAL_20DB_SINGLE_RECHECK_001/REPORT.md)：沿用第 13 節同一 source plan、binary、waveform、BOOT 與 PHY，使用[新的 pending run context](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX72_CANONICAL_20DB_SINGLE_RECHECK_001/RUN_CONTEXT_PENDING.json)，上限 1 process／2 TX reservations／2 triggerTX／1 triggerRX、0 retry。須先由操作者安全換回並確認實際衰減器標示、reboot／其他接線變更、當前 session／BOOT／ownership，另行明確核准才可建立新授權並執行。**目前 LIVE_NOT_EXECUTED、額度消耗 0**；不從本交接自動取得 RF 權限。PASS 僅準備回 MP4，FAIL 則停止再依證據決定。

## 16. 20 dB 純 canonical RX7.2x 單筆已完成（2026-10-15）

第 15 節為執行前快照；操作者其後確認安全換回標示 **20 dB** 的衰減器，約 **18:25** 重新上電，沿用原 successor SD／BOOT SHA `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`，未 JTAG 重燒；其餘 DAC01→ADC01 接線不變，lab609 獨占，並明確核准這一筆 1／2／2／1、無 retry。建立獨立新 session／run context／授權／claim，舊額度未重用。

`HELIX_RX72_CANONICAL_20DB_SINGLE_RECHECK_001` 於約 **18:31** 執行唯一 1+1，結果 **RX72_20DB_CANONICAL_PASS_ONCE**。收到 **97,440 bytes／12 RX data datagrams**；全 UDP PCAP 的 RX data 與 raw 逐 byte 一致，無額外 RX data／truncation／kernel drop，兩次 Host TX 各與封存 canonical waveform 相同。fresh Host decode **CB CRC 3/3、TB CRC PASS**；本次 decoded TB 與封存 canonical TB bit-exact，**BER 0／21,504**。實際 **1 process／2 TX reservations／2 triggerTX／1 triggerRX，0 retry**。Cleanup 最後 `enableRX 0` 已送出，**無獨立 disabled-state readback**；runner／tcpdump 已結束、ports 與板卡鎖釋放。

完整證據見 [本次 REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX72_CANONICAL_20DB_SINGLE_RECHECK_001/REPORT.md) 與 [RUN_RESULT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX72_CANONICAL_20DB_SINGLE_RECHECK_001/RUN_RESULT.json)。本次相對 30 dB timeout **同時改變 attenuation 與 boot session**，不能據此單獨判定先前根因或宣稱修復；shared no-data 根因仍 **UNKNOWN**。A01／A02 原 PASS_ONCE 與各自接線補註維持。**已停止；MP4 只可另行規劃／授權，本輪未執行。**

## 17. 20 dB MP4 兩塊首次重查已停止（2026-10-15）

第 16 節為較早交易的收尾狀態。本次操作者另行明確核准 `HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001` 的 **2 processes／4 TX reservations／4 triggerTX／2 triggerRX、0 retry**；並確認自 18:31 canonical PASS 後，約 18:25 successor session、標示 20 dB 的 DAC01→ADC01 接線、RFDC 設定與板卡獨占均未變。原 Bridge 140/140 runtime pins 及 R2025b Host preflight 通過，使用新 batch context、授權與 claim；沒有沿用 30 dB 前筆的額度。

約 18:50，Chunk 0 與 Chunk 1 各完整收到 **97,440 bytes／12 RX data datagrams**，兩筆全 UDP PCAP 的 RX data 都與保存 raw 逐 byte 一致，無 kernel drop、truncation 或額外 RX data；兩次 priming 與各自 measured TX 都與封存 waveform 逐 byte 相同。Chunk 0 fresh decoder **CB 3/3、TB CRC PASS、chunk identity PASS**，因此進入 Chunk 1。Chunk 1 MATLAB 正常退出，但 **CB 0/3、TB CRC FAIL**；其 decoded TB 沒有通過身分 gate，也未交給 assembler。終態 **MP4_RF_CHUNK_FAIL／LIVE_EXECUTED_STOPPED_NO_RETRY／PLAYBACK_NOT_RUN**；沒有 recovered.mp4、檔案 SHA／媒體驗證或播放器入口。這是完整收包後的內容解碼失敗，**不是**本次 `timeout_no_data`，也不能據此推定 PSS／RFDC／OFDM 等內部原因。

實際額度 **2／4／4／2，0 retry**，已消耗並關閉；兩筆 PCAP 最後均觀察到 `enableRX 0` 命令送出，沒有獨立 disabled-state readback。runner／tcpdump 已退場，UDP ports 與共享板卡鎖已釋放。完整 [LIVE_REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001/LIVE_REPORT.md)、[RESULT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001/RESULT.json) 與 [57/57 checksum 驗證](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_TWO_CHUNK_20DB_RECHECK_001/LIVE_CHECKSUM_VERIFICATION.json) 分別保存；原 batch／child manifest、claim、ledger、PCAP、raw 與 CRC receipts 不改寫。A01／A02 原 PASS_ONCE 與 shared no-data 根因 **UNKNOWN** 不變。**本筆到此停止，不 retry、不補跑或追加其他測試。**

## 18. MP4 反序實板批次與原後處理失敗（2026-10-15）

`HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001` 按原 wire index **[1,0]** 執行。原 Chunk 1 先完成 97,440 bytes／12 data datagrams、fresh CB 3/3、TB CRC 與 chunk identity PASS，才執行原 Chunk 0；後者亦全部 PASS。兩筆各有完整 PCAP/raw 身分與原 cleanup 證據，實際用量 **2 processes／4 TX reservations／4 triggerTX／2 triggerRX，0 retry**。兩份本批 decoded TB 後續可重組出原 4,193-byte MP4、SHA `e49d34e7953c3408549fc6c6ce914048c2a6d558da47513d32ba78d2e09d33e4`，但原 live runner 在 inline 後處理遇 `Bad file descriptor`，其 `BATCH_RESULT.json` 保留 **STOP_FAILED_NO_RETRY／exit 1**，不能改稱全程自動成功。詳見[反序 LIVE_REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_REVERSE_ORDER_DIAGNOSTIC_001/LIVE_REPORT.md)與原批次 `BATCH_RESULT.json`。反序結果不單獨證明前批 Chunk 1 失敗的根因已修復。

## 19. MP4 Host 後處理正式入口離線驗證（2026-10-15）

`HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001` 對第 18 節**已保存的兩份 fresh live decoded TB**，用新增的可重用獨立 Host postprocess CLI 完成嚴格 source/CRC/identity gate、原 wire index 重組、**4,193 bytes／原 SHA exact**、新媒體解碼到尾 PASS。這筆新驗證的狀態是 **HOST_POSTPROCESS_OFFLINE_PASS／PLAYBACK_NOT_RUN**；TX、板端命令及 MATLAB decode 均為 **0**。缺塊、CRC fail、身分不符不發布成功檔案；媒體階段失敗保留已成立的 RF/decode 與用量，不重發 RF。原 `BATCH_RESULT`、partial、後續獨立 recovery、checksums 全部保留；原 EBADF 的精確 syscall 因舊 wrapper 只保存一行錯誤而仍 **UNKNOWN**。新正式路徑有完整 traceback，舊 live inline 路徑及其 runtime pins 未改。完整證據、差異、正式命令與 native Totem 播放命令見[本次 REPORT](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/REPORT.md)。此離線修正不重寫第 18 節 live 終態，也不產生新 RF 授權。

## 20. MP4 正常操作改為分段交接（2026-10-15，Host-only 接入）

第 18 節的兩塊 RF 收發／fresh decode 與實際接收資料重組有成功證據；第 19 節的新獨立後處理路徑為 **OFFLINE PASS**。原舊 live 入口仍會自動進入曾出錯的 inline assembly，因此下一批正常 Demo 應改用新增的可重用 `helix_host.mp4_capture_decode` 入口，只完成**已授權 RF acquisition＋fresh decode**，在兩塊都通過時把批次狀態明列為 `LIVE_TWO_CHUNK_DECODE_PASS_POSTPROCESS_PENDING`；接著由 `helix_host.mp4_postprocess` 以該批實際 batch root 驗證 receipts、重組與媒體；操作者明確要求時才以 Totem 播放**該批 receipt 指向的檔案**。既有 Bridge、child runner 與 runtime pins 不修改；失敗不發第二塊或補跑，後處理錯誤不抹去已成立的 RF/decode。

此接入只完成[操作命令與交接說明](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/DEMO_OPERATION.md)及[最小 Host-only dispatch 檢查](../research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_POSTPROCESSING_AND_DEMO_CLOSEOUT_001/DISPATCH_OFFLINE_CHECK.json)；**新的整套 live 三步操作尚未實板驗證，也未取得新 live 授權**。原第 18 節 `exit 1`、舊結果與播放紀錄各自保留，原 `Bad file descriptor` 的精確根因仍 UNKNOWN。本輪 TX／板端命令／MATLAB decode／自動播放皆為 **0**。現有 fixture 無音軌；未準備或授權新的有聲素材、多塊 live 或感測 RF 工作。

## 21. 三塊有聲素材 Host 整合（2026-10-16）

`HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001` 完成 **MP4_THREE_CHUNK_AV_HOST_READY／LIVE_NOT_EXECUTED**。新素材7,708 bytes／1.164s／H.264 160×96＋AAC-LC 16kHz mono；三塊有效資料2,624／2,624／2,460 bytes，offset0／2,624／5,248。既有generator產生三份獨立waveform，synthetic RX7.2x按[2,0,1]順序送固定MATLAB fresh decoder，各CB3/3、TB CRC與chunk identity PASS。正式獨立postprocess按wire index重組，與原檔SHA **`e92bb50c9ec11c912a33efde8b61b5332a52817f46b1fd6595c8f1c19348f7df`** 完全一致，影像／音訊均由原生GStreamer解碼到EOS。新有聲片人工聽看與A/V同步尚待operator回報；舊4,193-byte片的人工影像確認依使用者回報保留。

可重用有限N排程由合法application plan取得每塊身分，保留1+1、completion barrier、cleanup要求、CRC／identity stop gate與no retry；本輪僅驗證三塊。Scheduler16項、native／path／CLI11項通過；五種缺塊／CRC／identity錯誤均拒絕發布。原兩塊live acquisition及新三塊Host數據分開保存，沒有用synthetic結果改寫live終態。

舊Python／C++兩塊限制另以隔離Host Bridge successor接入：新spec與N份child plans綁定source／context／waveform，實際compiled offline-layout按[2,0,1]接受含chunk2的三份plan，11/11介面檢查通過。原acquisition／cleanup及舊140個pins保持；新binary硬拒live，未建立authorization，不能直接作為三塊RF執行檔。

保存live raw的Host效能比較：兩塊各啟MATLAB共18.3014s，同process連續兩塊9.0928s，4/4 CRC與bytes相符；warm第二塊packet-only0.1996s，樣本數有限，尚非持續goodput。16QAM隔離gain候選已完成5,379-byte numerical round-trip、CB6/6、TB及SHA PASS，但正式resolver仍BLOCKED_UNCHANGED，HLXAPPV1容量／LOW同步／10392／live資格未完成。Native FPGA QPSK-only不等同RX7.2x Host demapping限制。

**最終 MP4 Demo：30 秒／480p／有聲／TX7.2x→RX7.2x／逐步支援 16QAM、64QAM／最終即時串流。** 本次短片不算最終串流。完整source diff、receipts、原生播放命令、latency及30秒碼率／容量／chunk預算見 [REPORT](../research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/REPORT.md)。下一筆優先為固定decoder的有限persistent MATLAB Host實驗；本輪完成後已停止，board commands／RF TX／live acquisition／live authorization皆0，未動RTL／BOOT／ARM或其他三條主線。

## 22. 有限persistent MATLAB Host資格（2026-10-16）

`HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001`：**MP4_PERSISTENT_DECODE_HOST_OFFLINE_PASS／LIVE_NOT_EXECUTED**。重用原production DSP與正式Python分析／preview／receipt；一個MATLAB process初始化一次，依sealed workload逐筆接收12個明確jobs。來源為第21節三份synthetic raw及既有兩份live成功raw，重播逐筆標記；36/36 CB、12/12 TB CRC、decoded TB逐byte／SHA及chunk identity全部PASS。每TB仍新建原nrDLSCHDecoder，兩條LDPC／CRC與maximum10 iterations保留，reference只在解碼後核對。兩組public MAT／PTRS檔案SHA各自保留，載入值等價驗證後才共用固定配置。

正式服務量27,831 application bytes含重播，唯一來源容量11,901 bytes，不是新增RF或媒體傳輸。整批15.6174s／14.256kbps；後續11筆MATLAB job median124.846ms，正式Host服務median465.240ms，warm序列25,207 bytes／5.135947s＝39.264kbps。Python preview median299.821ms是目前正式路徑最大warm成本；MATLAB內CE／EQ／PTRS median86.957ms。Startup觀測約4.662–4.667s、初始化0.386s；最後ACK至exit4.027s為收尾合計，純shutdown N/A。

23項明標mock worker介面負測通過，另用一筆真實MATLAB截短raw例外確認：CE／LDPC前停止、完整getReport／traceback保存、下一筆未提交或解碼。後筆失敗保留前筆receipts由介面負測核對，無restart／retry；本輪正向仍恰12筆，沒有重跑cold baseline、三塊影音資格或RF。

三塊有聲素材已完成Host-only數值與排程接入，不能再將「尚無waveform／PHY decode」作現行缺口。Compiled candidate保持HOST_ONLY／live硬關閉，source-run postprocess保持synthetic-only；新worker未接入session／authority-bound live acquisition、capture／classifier及live postprocess handoff。16QAM既有isolated numerical PASS未擴張。完整命令、source diff、逐筆驗證與時間表見 [本次REPORT](../research/HELIX_MP4_PERSISTENT_MATLAB_HOST_QUALIFICATION_001/REPORT.md)。當時建議的preview延後工作已由第23節完成；本節歷史RF／board commands／live authorization皆0。

## 23. Deferred preview Host資格（2026-10-17至18）

`HELIX_MP4_DEFERRED_PREVIEW_HOST_QUALIFICATION_001`：**MP4_DEFERRED_PREVIEW_HOST_OFFLINE_PASS／LIVE_NOT_EXECUTED**。`persistent_decode.py --preview-mode deferred`沿用相同五份來源、原12-job順序及固定MATLAB adapter，完成一輪12/12實際decode、36/36 CB、12/12 TB CRC／decoded bytes／SHA／chunk identity PASS；初始化一次、12次ACCEPT，未重跑舊baseline或媒體資格。

每筆原數值／CRC／identity gate、正式summary／seal／JOB_RECEIPT保存後，另存preview PENDING與DATA_READY，才送ACCEPT。整批DATA_READY在最後ACK後發布；MATLAB退出後從各job保存且hash-bound的raw／channel／summary產生12張圖，全部COMPLETE。Preview狀態獨立，失敗保留已驗證資料，不重decode／retry；immediate仍為預設相容模式。只改Python排程與錯誤處理，production analysis／MATLAB adapter／decoder math未改。

Warm資料可交付時間median142.234ms，25,207有效bytes／warm序列至整批DATA_READY＝115.350kbps；前輪含preview的formal receipt median465.240ms／39.264kbps。整批27,831有效bytes在7.870s時已可用，全部診斷完成wall15.640s（舊15.617s）。總工作量沒有因延後繪圖消失；這些是Host保存資料重播服務率，非RF goodput、媒體交付或串流PASS。實測版source與最後兩項錯誤分支補強分開封存，最終錯誤處理另以focused mocks核對；詳見 [REPORT](../research/HELIX_MP4_DEFERRED_PREVIEW_HOST_QUALIFICATION_001/REPORT.md)。

近期順序：**deferred preview（完成）→16QAM版本化profile／TBS／framing／application契約→多塊live與常駐解碼整合→原生增量播放**。16QAM的5,315 application bytes與CB6仍為既有隔離候選，不宣稱正式接入或速度乘二；剩餘CE／EQ／PTRS成本只記錄，本輪不繼續微調。Compiled candidate的HOST_ONLY／live硬關與source-run postprocess的synthetic限制保留。RF／board commands／live authorization皆0；未修改RTL、BOOT、ARM、waveform或decoder設定，未安裝套件、啟動XSim、加入ARQ或播放器串流。完成後停止。

以上為第23節結案時狀態；其後16QAM application Host接入已由第24節完成，LOW同步／live限制維持。

## 24. 16QAM application contract Host整合（2026-10-18）

`HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001`：**MP4_16QAM_APPLICATION_CONTRACT_HOST_PASS／LIVE_NOT_EXECUTED／BW_LOW_TIMING_LIVE_UNVERIFIED**。明確版本化 `HELIX_RX72X_16QAM_GRID_GAIN_V1` 沿用pinned candidate generator；整grid gain=sqrt(5)/3保留原作用範圍及rounding順序，48,720 components通過原golden text gate。DMRS／PTRS及固定RE一併受gain影響，獨立SSB text不改，未另調pilot或LLR。原catalog／canonical decoder／adapter不改。

Fresh TBS／LDPC推導為43032 bits＝5379 bytes、G87468、BG1、C6、K7744、Zc352；原64-byte HLXAPPV1 header與CRC語義保留，capacity5315由TBS推導。兩塊新TB各5379 bytes：index0 offset0／valid5315／padding0；index1 offset5315／valid2393／padding2922。QPSK預設仍2688／2624，沒有在wire header新增offset欄位。

兩份distinct synthetic RX7.2x raw由同一persistent MATLAB process真正解碼，固定初始化一次，CB12/12、TB2/2、bytes／SHA及chunk identity皆PASS；每TB獨立decoder狀態，reference僅後驗證。每筆DATA_READY先於ACCEPT，兩張preview批次後COMPLETE。Recorder、worker、handoff與assembler共同綁定同一RUN_CONTEXT、plan／profile、raw／TB／receipt；預覽失敗可保留資料成果，CRC／身分失敗仍拒絕後續發布。

正式postprocess依wire index重組7708 bytes，SHA **e92bb50c9ec11c912a33efde8b61b5332a52817f46b1fd6595c8f1c19348f7df**。新GStreamer原生檢查：12個distinct video frames、19456 audio samples、影像及音軌皆EOS；未自動播放，人工A/V同步未驗收。首筆／第二筆MATLAB755.883／216.055ms，analysis→DATA_READY798.847／254.019ms；兩筆有限服務率58.549kbps，非steady-state或live goodput。未重跑QPSK三塊或12-job benchmark。

局部驗證：19項framing／mock application、10項真實sealed profile拒絕、11項persistent handoff及1項舊QPSK source pin guard通過，範圍分列於REPORT。舊QPSK default codec bytes仍exact；舊sealed plan綁舊p0 source SHA，current validator按原gate拒絕BACKEND_CHANGED，沒有覆寫舊證據或擅自重新資格。使用前輪最後修補worker b237d00b…為起點，本輪新source identity已由這兩筆16QAM fresh decode驗證，未沿用舊量測版時間。

下一步為多塊live／常駐解碼的Host交接準備；16QAM RF前須另案驗證LOW時間域、10392、priming與幅度契約。Compiled candidate保持HOST_ONLY／live硬關閉，source-run postprocess仍synthetic-only。未連板、RF／authorization皆0，未修改RTL／BOOT／ARM、整合native demapper、安裝套件或執行XSim／64QAM／ARQ／串流播放器。完整source diff、命令、計時與receipts見 [REPORT](../research/HELIX_MP4_16QAM_APPLICATION_CONTRACT_HOST_INTEGRATION_001/REPORT.md)。完成後停止。


## 25. 16QAM BW_LOW live adapter準備（2026-10-19）

`HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001`：**MP4_16QAM_BWLOW_LIVE_ADAPTER_READY／LIVE_NOT_EXECUTED／BW_LOW_TIMING_LIVE_UNVERIFIED**。直接重用第24節sealed16QAM profile、兩份waveform／TB（5315＋2393有效bytes）及7708-byte原片SHA；沒有重新生成waveform、重跑兩塊synthetic numerical或12-job benchmark。

沿既有successor核對BW_LOW／SCS30、FFT2048、CP400／144、slot30944、ssb_sync10392、1740×14 grid、97440bytes／12 data datagrams。未發現必須停止的source設定衝突。TX7.2x／RX7.2x活動路徑旁路native mapper／LDPC；保留既有native QPSK／3CB初始化與readback，Host application另外綁16QAM／TBS5379／CB6。Whole-grid gain也影響embedded SSB／pilots；相同standalone SSB來源不等於實際幅度相同，LOW lock／品質尚待實板驗證。

正式隔離candidate003重用原acquisition／barrier／cleanup與全UDP PCAP／classifier；保留canonical QPSK RX-disabled priming、order A、每塊1＋1、固定timeout與0 retry。新batch／child／C++檢查current session、parent authority／claim／proposal、strict UTC expiry及有限預算；每塊開始前再檢查期限。先通過當筆raw／PCAP／manifest gate，才向已初始化16QAM worker提交COMMIT／JOB；CB6／TB／identity／receipt／DATA_READY全部通過才進下一塊，preview批次後處理。新後處理只接受本批live schema與fresh decoded receipts，沿原assembler依wire index重建與native AV檢查；舊production synthetic guards保留。

局部檢查：acquisition26／batch16／worker12／postprocess12通過；跨模組mock使用真實worker Python路徑與assembler通過。另1個MATLAB process成功初始化16QAM後在錯job hash拒絕，attempt_count=0，沒有新TB decode。Mock重建7708bytes不算新RF／數值／影音成功。完整stdout／stderr、source diff／SHA、三版candidate與修補依據保存；原11份parent source identity不變。舊QPSK runtime pins原封不動，137/140現行符合，3個差異為第24節前後已存在的共享source變動，舊wrapper仍fail-closed，不能宣稱本輪恢復資格。

單一待授權batch `HELIX16QAM_TWO_CHUNK_001`，原wire順序[0,1]；提案上限 **2 acquisition processes、1 persistent MATLAB、4 TX reservations／4 triggerTX／2 triggerRX、0 retry**。兩塊都通過才重組7708bytes／原SHA並native AV解碼，人工播放另列。Inactive模板保持false，沒有有效授權／consumed claim／live namespace。READY不代表BW_LOW或16QAM RF PASS。見 [REPORT](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/REPORT.md)、[proposal](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_001/PROPOSAL.json)及[待授權命令](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/PENDING_LIVE_COMMANDS.md)。未連板／RF、改RTL／BOOT／ARM／DSP、安裝套件或啟動其他主線；已停止，等待新的兩塊live授權。

## 26. 16QAM 初始live工作停止於首次Host smoke gate（2026-10-19；後續由recovery_001修復交接）

`HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001`沿candidate_003做單筆synthetic正向job smoke。MATLAB真正收到動態job並fresh解碼：CB6/6、TB CRC與Chunk 0 identity PASS；新JOB_RECEIPT保存。發布DATA_READY時，隔離job目錄中已有前輪複製過來的DATA_READY，no-overwrite gate停止，未送ACCEPT；MATLAB worker `accepted_count=0`後STOP_FAILED。本次沒有執行Chunk 0/1 acquisition、RF TX、trigger、板端命令；沒有live授權、claim、PCAP、live raw、postprocess或新媒體驗證。Operator回覆現場條件都沒改變，但positive-job完整交接未過，依stop gate不進RF。五次MATLAB啟動呼叫及個別路徑失敗、fresh結果與SHA見[本輪REPORT](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/REPORT.md)／[RESULT](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/RESULT.json)。

在本節所記錄的 smoke checkpoint 時，16QAM RF尚未實測；其後 live 結果見第27節。最終目標維持30秒／480p／有聲、TX7.2x→RX7.2x、逐步支援16QAM／64QAM並達成即時串流。

其後 `recovery_001` 使用白名單新 job root，完成一筆 saved synthetic Chunk 0 的 MATLAB fresh decode、CB6/6、TB CRC、identity、decoded TB SHA、receipt、DATA_READY、ACCEPT及worker COMPLETE／exit 0，結果為 **`MP4_16QAM_VALID_JOB_HANDOFF_PASS`／`LIVE_NOT_EXECUTED`**。這只修復前述 fixture 的 Host handoff 阻塞，不是新RF或live decode。證據見[補充報告](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/REPORT_SUPPLEMENT.md)及[機器收據](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/recovery_001/run_001/RECOVERY_RESULT.json)。

## 27. 16QAM candidate_003 首次兩塊 live batch 停於 MTU gate（2026-10-19）

承接第26節已完成的 positive-job recovery 與操作者對同一 successor session／現場／批次額度的明確核准，使用原 proposal `HELIX16QAM_TWO_CHUNK_001`、candidate_003 compiled runner SHA `707f1673c4b81b7a4b9936676e13b21ac3af200753a7a55abc3457184ebada1f`、profile `HELIX_RX72X_16QAM_GRID_GAIN_V1`、worker adapter identity SHA `ff3833ef7b6399d6768b90a8613452c54fe8430edf0130edb09743703833e4a3`。Session `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261015_APPROX1537_MP4_FIRST_LIVE_001`、operator `lab609`；BOOT SHA `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906` 是 operator-attested，非 active SD／PL readback。一次性授權期限至 `2026-10-19T14:52:45Z`，批次 claim 已消耗。

Chunk 0 acquisition process 啟動後，runner 在建立 radio/control 之前檢查 `enp2s0` MTU，要求至少 8220，隨即以既有 `CONTROL_FAIL` 分類停止：`RX route MTU cannot carry configured UDP traffic`。本次事後唯讀值為 MTU 1500，沒有變更網路設定。全 UDP PCAP 完成但收到0 packets、0 drops；沒有raw／RX datagram／fresh decode，LLR、CRC、BER均N/A。persistent MATLAB worker（R2025b Update 4）初始化16QAM profile一次、0 jobs、0 ACCEPT，後因上游 stop gate abort 結束。Chunk 1 `NOT_STARTED`，沒有postprocess或影音驗證。

實際用量：1 acquisition process、0 board commands、0 RF TX、0 TX reservations、0 triggerTX、0 triggerRX、0 retry；1 MATLAB worker 啟動／初始化、0 decode jobs。PCAP與worker程序已退出；沒有執行板端cleanup命令或獨立RX-disabled readback。結果為 **`CONTROL_FAIL`／`STOP_FAILED_NO_RETRY`**，是Host network precondition fail，不是RF／transport／內容解碼失敗，也不構成16QAM RF PASS。Chunk 0 output root、batch claim、consumed authority與所有receipts保留；禁止重跑本batch或補跑Chunk 1。

既有計時：MATLAB spawn→driver ready 4.772 s、spawn→initialized ready 5.100 s、spawn→exit 9.889 s；MATLAB process-local初始化段325.498 ms；worker batch monotonic wall 9.891 s。PCAP約13:58:16.699Z啟動；獨立acquisition duration、decode／DATA_READY及postprocess時間N/A。

本次整理後的執行摘要見 [live result supplement](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/LIVE_RESULT_SUPPLEMENT.md)；原始封存 [REPORT](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/REPORT.md) 保持來源索引指定的bytes。`RUN_RESULT`、`BATCH_RESULT`、usage ledger、PCAP、MATLAB worker receipts與traceback見 [live batch receipts](../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_001/)。下一個最小工作是離線確認／處理 `enp2s0` MTU，使其符合runner至少8220的既有gate；之後需使用新的output／claim及新的明確批次授權。不可重用本次已消耗授權或output root。16QAM RF、BW_LOW動態同步、兩塊重組及原生影音仍未驗證。


## 28. 16QAM candidate_004 continuation prepared; initial Codex sudo cache checkpoint (2026-10-19)

以下是operator在Ubuntu terminal執行本批之前的狀態快照；其後實際執行結果記於第29節。

MTU已修正，`enp2s0` Host readback為9000。上一筆 `HELIX16QAM_TWO_CHUNK_001` 的authorization／claim已消耗，故未重用其輸出或權限。依操作者核准，隔離建立 `HELIX16QAM_TWO_CHUNK_002`／candidate_004；candidate_003維持原hash。candidate_004只將batch ID換為002並將readiness改綁proposal-local檔案；未改PHY、decoder、MATLAB worker、RTL、BOOT或ARM。新runner SHA `30aa543bc456b149abc4c51de68feaeaedee97b633b3382fc1d481dd29204768`，兩塊offline layout及proposal check PASS。

新batch授權期限為 `2026-10-19T14:52:45Z`，上限仍是2 acquisitions／1 persistent MATLAB worker／4 TX reservations／4 triggerTX／2 triggerRX／0 retry。Codex native-host preflight完成前段檢查後，在 `sudo -n true` 停止；未建立claim/output、未消耗新authorization、未執行acquisition或RF。使用者需在[Ubuntu operator terminal命令](../research/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/proposal_002/PENDING_LIVE_COMMANDS.md)所示同一shell先 `sudo -v`，再以一般 `lab609` 身分執行 preflight && execute；不必重跑Host smoke或重複確認已沿用的現場條件。完整差異與receipt見[補充報告第candidate_004段](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/LIVE_RESULT_SUPPLEMENT.md)。目前RF／decoded chunks／MP4仍未產生；授權過期後不可重用或延長。

## 29. candidate_004 / `HELIX16QAM_TWO_CHUNK_002` live result (2026-10-19)

操作者在既有 Ubuntu terminal 先執行 `sudo -v`；`preflight-live` 回報 `LIVE_PREFLIGHT_PASS_NO_BOARD_COMMANDS`、`actual_rf_tx=0`，其後同一命令鏈進入 `execute-live`。這表示 preflight 無板端命令，不表示後續 execute 未發送。執行用 candidate_004 runner SHA `30aa543bc456b149abc4c51de68feaeaedee97b633b3382fc1d481dd29204768`、sealed 16QAM application profile `HELIX_RX72X_16QAM_GRID_GAIN_V1`；BOOT SHA `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906` 與 session `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261015_APPROX1537_MP4_FIRST_LIVE_001` 按原授權為 operator-attested。新 batch 授權已消耗，原期限 `2026-10-19T14:52:45Z`，不延長、不重用。

Chunk 0 acquisition 在 2026-10-19 14:20:54 UTC（22:20:54 Asia/Taipei）啟動。child `RUN_RESULT.json` 的分類是 **`TRANSPORT_FAIL`／`timeout_no_data`**：measured RX 收到 **0／12 datagrams、0／97,440 bytes**，第一個 datagram 到達前 timeout；LLR、CRC、BER、chunk identity 均 N/A，未建立 raw，沒有 MATLAB decode job。全 UDP PCAP 共 461 packets，其中 Host→RFSoC 有 24 data datagrams／194,880 bytes（兩份 97,440-byte TX waveform payload）；RFSoC→Host data 為 0 packets／0 bytes，PCAP observer 記錄完整 capture，NIC/socket已觀察 drop 為0。這些證據界定為本次 RX transport no-data，不據此推斷 RF 輸出品質或共享 root cause。parent traceback 中 `ACQUISITION_STOP: 0` 是 wire index 0 的 stop 傳遞；實際 child exit code 為2，child stdout及 `RUN_RESULT` 才是 transport分類依據。

實際用量為 **1／2 acquisition processes、250 board commands、2／4 TX reservations、2／4 triggerTX、1／2 triggerRX、0 retry**。順序 A 的兩次 TX trigger已送出，measured receive無資料；Chunk 1 為 **NOT_STARTED**。有限 MATLAB worker 已啟動、16QAM固定配置初始化一次（R2025b Update 4），之後依 stop gate 收到 abort並退出；`attempt_count=0`、`accepted_count=0`，沒有 decoder結果、DATA_READY、postprocess或MP4。worker的獨立 accounting 標示 `board_commands=0/rf_tx=0`，其範圍只計 Host worker；acquisition用量以 Chunk 0 `RUN_RESULT.json`／`USAGE_RECEIPT.json` 為準。

計時方面，worker spawn→driver ready約4.793秒、spawn→initialized ready約5.122秒、spawn→exit約10.832秒；其初始化內段約322.6 ms。measured receive首次datagram等待約205.2 ms後timeout。完整acquisition外圍時間沒有較細粒度 monotonic receipt，記 N/A；解碼、DATA_READY、postprocess與preview皆 N/A。`RUN_RESULT` 記錄 cleanup command path已執行／`cleanup_ok=true`，但 `independent_RX_disabled_readback=false`，且最後 `enableRX 0` transaction ACK為false；因此不宣稱有獨立硬體 RX-disabled readback。

既有 `UART_LIVE_001.log` 被run context引用；attempt內的UART receipt保存前4096 bytes（SHA `c375ebb98fc9c2646839762e13092b375caaec926e9aa135c26bae849386caae`），當前來源檔為6610 bytes（SHA `667f15b7d4c7b85a3bb77576b1a653815bfcc6c23e231f3546455882f99334a6`）。自動 `UART_EVIDENCE.json` 仍標 `PENDING_OPERATOR_OBSERVATION`，故UART不作為此次 transport分類依據。主要 evidence為 [BATCH_RESULT](../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_002/BATCH_RESULT.json)、[C0 RUN_RESULT](../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_002_C0/RUN_RESULT.json)、[PCAP summary](../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_002_C0/observability/helix_udp.summary.txt)、[worker result](../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_002/worker/BATCH_RESULT.json)、[完整 traceback](../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_TWO_CHUNK_002/python_traceback.txt)。candidate_003、sealed 原始任務 REPORT及舊 run均未覆寫。

結論：本次是已進入實際 acquisition 的 **Chunk 0 transport no-data failure**，不是 preflight拒絕，也不是 RF payload CRC／decoder失敗。16QAM RF reception、兩塊 fresh decode、7708-byte SHA重組、媒體解碼與人工播放皆未通過／未執行。依0 retry stop gate，本 batch到此結束；任何後續實板嘗試都必須使用新輸出／claim與新的明確批次授權，先針對接收端 no-data 取得最小可判讀依據，不得從本次結果宣稱根因已修復。

## 30. 10 dB／原16QAM Chunk 0單次RF與fresh decode PASS（2026-10-19 23:17）

`HELIX16QAM_10DB_CHUNK0_003` 使用隔離candidate_005，只排程原wire index0；原兩塊plan、waveform、whole-grid gain、ssb_sync10392、RFDC設定、acquisition順序／barrier／timeout及decoder保持。操作者確認停止RF後將20 dB換成10 dB、未reboot，核准本筆至23:45。修正當前session attestation為 `HELIX_SUCCESSOR_OPERATOR_ATTESTED_20261019_CONTINUITY_10DB_003`；不沿用已知錯誤的舊session ID，也不宣稱發生新開機或已直接讀回BOOT。最後實際開機時間UNKNOWN。

結果 **`RX72_CAPTURE_CONTRACT_PASS`／`LIVE_DATA_VALIDATED_HOST_WORKER_PASS`**：完整97,440 bytes／12 datagrams，PCAP與raw逐byte相符，已觀察drop／truncation／額外RX端點包均0。一次fresh decode完成CB6/6、TB CRC、原Chunk0 identity；5379-byte decoded TB與對應reference逐byte／SHA相符，有效application交付5315 bytes。正式receipt、DATA_READY、ACCEPT與worker COMPLETE／exit0皆成立；deferred preview COMPLETE。原20 dB no-data evidence不改。

實際用量 **1 acquisition、1 MATLAB worker／1 decode、249 board commands、2 TX reservations／2 triggerTX／1 triggerRX、0 retry**。Chunk1 `NOT_STARTED`，MP4重組／影音解碼／播放均未執行。原cleanup命令路徑完成，但沒有獨立RX-disabled readback；PCAP與worker已退出、共享lock已釋放。授權／claim已消耗，本批停止，不得重用。

Decision-directed equalized PDSCH EVM約14.36%；已取得的RFDC狀態沒有fabric FIFO asserted，RX7.2x int16 grid未碰數值rail，但ADC過載／削波與類比功率仍UNKNOWN。本筆支持降低衰減後通訊成功，不證明PSS唯一根因、穩定性或兩塊MP4完成。完整來源、時間、SHA與收據見 [live補充報告](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/LIVE_RESULT_SUPPLEMENT.md)及 [BATCH_RESULT](../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK0_003/BATCH_RESULT.json)。後續最小應用工作是另獲授權的兩塊同批live傳輸／重組，不能以本筆Chunk0補進另一批。


## 31. 原16QAM Chunk 1單筆：transport PASS／fresh CRC FAIL（2026-10-19 23:33）

`HELIX16QAM_10DB_CHUNK1_004`：沿用第30節operator確認未reboot的session、10 dB接線與獨占條件，另核准至23:45。candidate_006只從成功candidate_005衍生新批次／原wire1選擇／2393有效bytes記帳；收發核心、waveform、PHY、worker與decoder不變，沒有重跑Chunk0或Host smoke。

23:33:26收到 **97,440 bytes／12 datagrams**，PCAP/raw相符、完整形狀及checksum PASS、額外RX端點包與PCAP drop皆0。Fresh MATLAB attempt1次，CB CRC **0/6**、TB CRC FAIL，六個CB均10 iterations，5379-byte decoded TB SHA不符reference；chunk identity驗收未到達，已驗證application交付0 bytes。未發布JOB_RECEIPT／DATA_READY，ACK為REJECT，worker STOP_FAILED／exit1、accepted_count0。EVM約104.82%為decision-directed equalized值，不據此判斷PSS、衰減或硬體根因。

實際 **1 acquisition／1 worker、250 board commands、2 TX reservations／2 triggerTX／1 triggerRX、0 retry**。原cleanup命令路徑完成，沒有獨立RX-disabled readback；worker與PCAP結束，lock已釋放。既有RFDC設定readback與前筆相同，DAC0／ADC2 PLL lock=1、已列fabric FIFO asserted=0；類比功率／過載／削波裕量仍UNKNOWN。所有失敗raw／channel／decoded TB／traceback保留，未追加診斷或RF。

正式live assembler要求同一batch／context／claim／worker內的完整兩塊，目前不支援直接組合前筆Chunk0和本筆Chunk1；本筆又未通過CRC，因此不重組、不播放。授權／claim已消耗，本輪停止。詳見 [live補充報告](../research/HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001/LIVE_RESULT_SUPPLEMENT.md)及 [backend summary](../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_10DB_CHUNK1_004/worker/jobs/JOB_000/analysis/split7_2x/backend_summary.json)。
