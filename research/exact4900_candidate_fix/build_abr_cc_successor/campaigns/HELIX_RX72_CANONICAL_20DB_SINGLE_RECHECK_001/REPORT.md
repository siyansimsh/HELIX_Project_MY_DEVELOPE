# HELIX_RX72_CANONICAL_20DB_SINGLE_RECHECK_001 — 待授權單筆計畫

狀態：**PLANNED_NOT_AUTHORIZED／LIVE_NOT_EXECUTED**。本輪只保存 [新 run context](RUN_CONTEXT_PENDING.json) 與此計畫；沒有建立 `authorization.json`／claim、結果目錄或 PCAP，沒有連板、readReg、TX、RF、build、waveform generation、ILA／RTL instrumentation、PSS 門檻／`ssb_sync` 變更或重複內部狀態稽核。

## 為何只做這一筆

操作者於 2026-10-15 事後確認 A02 RX8、MP4 Chunk 0 與後續純 canonical RX7.2x 測試，均誤用 **30 dB 衰減器取代原定 20 dB**；見各自的 [A02 補註](../HELIX_BATCH_A_A02_RX8_FIRST_LIVE_001/ATTENUATION_CORRECTION_20261015.md)、[MP4 補註](../HELIX_MP4_RF_TWO_CHUNK_FIRST_LIVE_001/ATTENUATION_CORRECTION_20261015.md)、[RX7.2x 補註](../HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001/ATTENUATION_CORRECTION_20261015.md)。A02 原 capture-contract PASS_ONCE 與後兩筆 `timeout_no_data`、PCAP、receipts、checksums 不變；這三筆都不能當作今日 20 dB canonical 條件下的結果。下一次先在恢復 20 dB 後，用**剛才純 RX7.2x 的同一入口／canonical waveform／successor BOOT 與 PHY**執行唯一一筆 1+1；這是新結果，不借用舊授權或舊 run ID。

來源身分已唯讀核對：原 [plan](../HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001/plan/plan.json) SHA `4706ec7611d0f5dd5109ce8e52101e7ff102f496b6d12d9072c8cef53bbfe6bd`；可重用 acquisition binary SHA `6fdfa19e3b22b148318d7c797131793c3c5836ddc0363ee59422355e21238b88`；canonical waveform 97,440 B，SHA `b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b`；`scripts/helix` SHA `5f1737ea40e8f9452e88d344ad517c31217a10db46e067d5718f518eb70c4f9b`。其餘 backend 與 canonical TB pins 見 run context。原 plan `application=null`，無 MP4 payload；BOOT SHA 預期 `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`，須在下一筆由操作者重新確認仍是該映像。

## 待完成的操作條件

1. 操作者**安全換回**既定 DAC01→ADC01 conducted **20 dB** 路徑，記錄實際衰減器標示、總衰減、換接以外是否另有接線變更，以及自前筆以來是否 reboot／JTAG／換 BOOT。若 reboot，建立新 boot session；若未 reboot，也須重新聲明當前 session 連續性。任一身分或 fixture 不符，停止，不改 gain／初始化或設定補救。
2. 核對 board owner／共享互斥鎖、專用網路、現有 UART observer 與全 UDP PCAP 權限。新的 recorder 必須**確認 PCAP 已啟動才允許 TX**；不能沿用前筆已關閉的 UART PID 或 observer receipt。新 `SESSION`、`OBSERVERS`、`ELIGIBILITY` 與明確的一次性 `authorization.json` 需綁同一 run ID／output root，且僅在 operator 明確核准 **1 process／2 TX reservations／2 triggerTX／1 triggerRX、0 retry** 後建立。此時不得重啟舊 `.consumed` 授權。
3. 在板卡鎖內重用同一非 campaign-bound acquisition binary、原 plan、`scripts/helix run --execute-live`、既有 recorder／classifier 與 fresh output root。原順序 A：RX disabled → 1 RX-disabled priming → completion barrier 0→1 → enableRX → 1 measured TX → triggerRX／collect → cleanup。保持原 timeout、gain、reset、`ssb_sync=10392`、波形與 decoder math；不加 retry 或其他收發。

**操作命令骨架（尚不可執行；先完成上述門檻與新授權／觀察器）：**在既有 operator Terminal wrapper 持有板卡鎖並驗證全 UDP PCAP 已啟動後，broker 呼叫必須是同一份 context：

```bash
cd /home/lab609/HELIX_Project_My_Develope
scripts/helix run --plan research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001/plan/plan.json --execute-live --authorization research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_RX72_CANONICAL_20DB_SINGLE_RECHECK_001/authorization.json --output results/manual_host/HELIX_RX72_CANONICAL_20DB_SINGLE_RECHECK_001
```

這不是繞過 wrapper 的獨立 TX 命令；未來 wrapper 應沿用前筆 [run_once.py](../HELIX_RX72_CANONICAL_AFTER_MP4_SINGLE_CHECK_001/run_once.py) 的板卡鎖、PCAP-before-TX、額度消耗與 cleanup 規則，以新 context 產生自己的 receipts。舊 `MANUAL_LIVE_COMMAND.sh` 是單次入口，會拒絕再次使用，不能直接重跑。

## 完整單筆驗收與停止

保存全 UDP PCAP、raw／transport／manifest／ledger／claim、source 與 run identity、cleanup 實際證據。期望 RX7.2x 為 **97,440 B／12 data datagrams**（11×8192＋7328）；Host TX、ACK 與其他 UDP 不算 RX data，完整 attempt 要檢查 drop、truncation 與額外 RX data。只有 raw 完整且與 PCAP RX data 一致，才用原 `scripts/helix decode --run <新 output>/run` 進行 fresh Host decode；CB CRC **3/3**、TB CRC PASS，再將**本次 decoded TB** 與封存 `canonical.tb` 比較，預期 bit errors **0／21,504**。原 live broker archive 不自動帶 BER reference，故不可把無 BER 欄位冒稱 BER=0；比對只作 post-decode 驗收，reference 不進 decoder。若無 raw，CRC／BER 為 N/A。

若完整收包且上述 CRC／BER 均通過，記單筆 **RX72_20DB_CANONICAL_PASS_ONCE**，只準備回到 MP4 下一步，**不在本筆自動發 MP4**。若仍 `timeout_no_data` 或任何 transport／CRC／BER／身分失敗，照原 classifier 與實際證據記 FAIL，完成 cleanup 後停止；不自動追加 ILA、內部稽核或其他收發。PASS 或 FAIL 都不是 shared no-data 根因的直接證明。

## 實際單筆結果（2026-10-15 18:31，Asia/Taipei）

**RX72_20DB_CANONICAL_PASS_ONCE。** 操作者確認約 18:25 重新上電，沿用未變的 successor SD／BOOT（SHA `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`），安全換回標示 **20 dB** 的衰減器；除這兩項外 DAC01→ADC01 路徑未變，板卡由 lab609 獨占。這是新 [SESSION](SESSION.json) 的 operator attestation，沒有本筆板端 BOOT hash 量測。新 [授權 receipt](OPERATOR_AUTHORIZATION_RECEIPT.json) 綁本 run 上限 1／2／2／1、無 retry；未沿用 15:37 session 或舊 `.consumed` 額度。

既有 plan、canonical waveform、source binary／backend SHA 與規劃時相同；binary 僅逐 byte 複製至本 context 的 `binding/`，**沒有重編、重生 waveform 或修改 PHY／decoder math**。本次 wrapper SHA `0dc60dca55554e3b72c7c916afc0f26b660cbee39b12fd73593413c9dc614554`、薄 broker launcher SHA `974ad05a5461ce3ffd93679aa6210156dc0e3041b3bb040f832f66e9ef95e164`。sudo 密碼只由 operator 在本機 Terminal 輸入；acquisition runner uid=1000，沒有整個以 root 執行。UART 使用既有 root screen PID 1056386 的附掛記錄，未開第二個 serial receiver；本次 UART log 0 bytes，不作無錯誤證據。

| 驗收項目 | 實際證據 |
|---|---|
| 1+1 順序／用量 | ledger 僅 `PRIMING_RX_DISABLED` 與 `MEASURED_0` 兩次 reservation；completion barrier 0→1 PASS。**1 process／2 TX reservations／2 triggerTX／1 triggerRX／0 retry**；194 Host→board control datagrams。 |
| RX data | **97,440 bytes／12 datagrams**（11×8192＋7328），24,360 complex samples；socket overflow delta 0。 |
| 全 UDP PCAP | **361 datagrams**：194 Host control、131 board control replies、24 Host TX、12 board RX data。PCAP kernel drop 0、truncation 0、額外 RX data 0；NIC error/drop deltas 0。 |
| 身分／完整性 | 兩次 Host TX 各與 canonical waveform 逐 byte 相同。PCAP 中 12 筆 RX data 串接後與保存 raw **逐 byte 一致**；raw SHA `ac779f8ff69cf9cbfa901426dfe0a26a1dad7cbb332b2fe45f1258ee07c52c44`，PCAP SHA `8585464bdad1ac2c26d56ccbbd9820c63be5089a56dfcdab656cd33bffc9403c`。 |
| fresh Host decode | 本次 raw 的 decoder `decode_status=PASS`；**CB CRC 3/3、TB CRC PASS**。本次 decoded TB 與封存 canonical TB 均為 2,688 bytes／SHA `abb6c05f86e9dc5c8817f54997396c9ee68895d5f41e35ba34a5877f501c1e1b`，post-decode bit errors **0／21,504，BER=0**。Reference 未進 decoder；既有 live archive 的 BER 欄原為 N/A，本項來自獨立的 decoded-TB 比對。 |
| cleanup／ownership | PCAP 最後 Host control 為 **18:31:51.406743 `enableRX 0`**；只證明命令已送出，無獨立 disabled-state readback。runner／tcpdump 已結束，HELIX UDP ports 空閒，共享板卡鎖可取得並立即釋放。 |

來源／結果見 [actual run context](RUN_CONTEXT_ACTUAL.json)、[RUN_RESULT](RUN_RESULT.json)、[原 acquisition outcome](/home/lab609/HELIX_Project_My_Develope/results/manual_host/HELIX_RX72_CANONICAL_20DB_SINGLE_RECHECK_001/capture/ACQUISITION_OUTCOME.json)、[raw](/home/lab609/HELIX_Project_My_Develope/results/manual_host/HELIX_RX72_CANONICAL_20DB_SINGLE_RECHECK_001/capture/raw/Packet_0.bin)、[PCAP](observability/helix_all_udp.pcap)、[PCAP/raw receipt](receipts/PCAP_RAW_IDENTITY.json)、[fresh decode／BER receipt](receipts/FRESH_DECODE_AND_BER.json)、[control／cleanup receipt](receipts/CONTROL_AND_CLEANUP.json)、[Host release](receipts/POSTRUN_HOST_RELEASE.json) 與 [decoder summary](/home/lab609/HELIX_Project_My_Develope/results/manual_host/HELIX_RX72_CANONICAL_20DB_SINGLE_RECHECK_001/run/analysis/split7_2x/summary.json)。`scripts/helix decode` 的通用 `scope=OFFLINE_ONLY_NOT_RF_VALIDATED` 字串是 Host 分析工具標籤；本筆 live 來源由 capture request／manifest 的 `NEW_LIVE_CAPTURE`、新 claim／ledger、PCAP／raw 關聯另行確認，不把工具標籤當成 RF 是否執行的唯一判準。

本次必要產物另列於 [CHECKSUMS.sha256](CHECKSUMS.sha256)，**46／46** SHA 檢查通過。相對先前 30 dB 兩筆 timeout，本次**同時改變了衰減器與 boot session**，不能單由這次 PASS 判定 30 dB 是先前 no-data 的唯一根因，也不宣稱 shared no-data 已修復。A01／A02 原 PASS_ONCE 與事後 30 dB 接線補註保持不變。**本輪到此停止，MP4／其他 RF／ILA／內部稽核均未接續。**
