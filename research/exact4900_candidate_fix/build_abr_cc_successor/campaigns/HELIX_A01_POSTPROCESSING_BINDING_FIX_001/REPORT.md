# HELIX_A01_POSTPROCESSING_BINDING_FIX_001

`A01_POSTPROCESSING_BINDING_OFFLINE_FIXED`

本輪 actual TX = 0、board commands = 0。未執行 acquisition、MATLAB 解碼計算或 XSim；原 live 額度保持已使用狀態。

## 修正結果

修改目前 reusable A01 的 `candidate/run_a01.py`、`classify_a01.py`、`live_capture.sh`，加入共用的 `a01_context.py`。C++ runner、acquisition、RF profile、parser 數值處理、decoder math 與 PASS 條件保持原樣。

- `RUN_BINDING.json` 帶入 run ID、session、output root、實際 PCAP 路徑及 identity receipt 路徑／SHA。recorder 與 classifier 共用這份 binding；PCAP 來源由既有 `PCAP_OBSERVER.json` 明確指定，未使用 glob 或任意檔名搜尋。
- review run ID 與來源 acquisition run ID 分開記錄。manifest、ledger、session、claim 與額度依來源交易核對；build identity 只證明 binary／plan／BOOT 身分，不採用其準備階段的零用量或 NOT_STARTED 欄位判斷 live 狀態。
- 在 classifier／decoder 前保存 `USAGE_RECEIPT.json`。後處理例外仍保留已知用量；真正缺少 PCAP 時，無法觀察的 trigger 次數是 null，不補造為零。
- 缺少 raw 時記錄 `SKIPPED_NO_RAW`，不啟動 parser／decoder；LLR／CRC／BER 沒有可用結果。
- 保留結果、防覆寫、capture 封存、identity 及 quota 核對。原 RECHECK_003 授權與已存在輸出由既有驗證拒絕，未重新開啟 live 額度。

先前 recorder 已更改 run metadata 與 PCAP 路徑，而 classifier 仍使用舊固定值；saved-trace 檢查未涵蓋這段交接。這次驗證直接經過同一 reusable entry、共享 recorder handoff、原 parser 與 classifier，修正的是這個整合缺口。

## 離線驗證

[完整測試結果](verification_final/OFFLINE_TEST_RESULTS.json)；實際 argv／exit code 位於 `verification_final/commands/`。

| 情境 | 結果 |
|---|---|
| A：RECHECK_003 receipts 與 all-UDP PCAP | `TRANSPORT_FAIL`，reason=`timeout_no_data`；0 B／0 datagrams |
| A：原交易用量 | 1 process／2 TX reservations／2 triggerTX／1 triggerRX；acquisition=`EXECUTED` |
| A：無 raw | decoder 未執行，`decoder=null`、`LLR=null`，CRC／BER／payload SHA 為 N/A |
| B：有效 sealed trace 與 decoder receipts | `PASS`，22,772 positions／21,867 lanes／43,734 LLR；CB 3/3、TB PASS、BER 0/21,504、payload SHA exact |
| B：pre-LDPC hard errors | 40，per-CB=[6,18,16]；未加入 hard-error 必須為零的條件 |
| C：缺失已交接 PCAP | `HARNESS_EVIDENCE_ERROR`，保留已保存的完整來源用量 |
| C：review run ID／manifest run ID 不符 | `HARNESS_BINDING_ERROR` |
| C：identity 不符 | `HARNESS_IDENTITY_ERROR` |
| C：後處理例外 | `HARNESS_CLASSIFICATION_ERROR`，acquisition 仍為 EXECUTED，原用量不變 |
| C：來源 PCAP 本來就缺失 | `HARNESS_EVIDENCE_ERROR`；保留 ledger 的 1 process／2 reservations，trigger 次數為 null |
| D：兩個新 offline contexts／不同 PCAP 檔名 | 各自 recorder → summary → classifier 路徑一致，均正確分類 |
| 防覆寫／舊授權 | 已有 result、已封存 capture、舊授權被拒絕 |

B 重新執行既有 parser，並核對封存 decoder receipts 的 raw SHA、LLR bytes 與 recovered payload SHA。這是明確標示的離線重播，未重新啟動 MATLAB、未算成新 live／新 XSim 證據。

## RECHECK_003 重新分類

[獨立 review 結果](verification_final/A_NO_DATA/RUN_RESULT.json) 引用原 attempt ID、原結果及來源檔案的 SHA。原始 `RUN_RESULT.json` 仍是 `HARNESS_CLASSIFICATION_ERROR`；沒有改寫成新結果。

本次重分類的觀察結果為 **TRANSPORT_FAIL / timeout_no_data**。它保留原 live 用量；review 本身 actual TX／board commands = 0。這個結果仍只證明當次 Host／PCAP 未取得 RX data，未定位 FPGA 內部原因。

## 來源與歷史保存

- [Exact diff](SOURCE_DIFF.patch)
- [更新後來源身分](UPDATED_SOURCE_IDENTITY.json)
- [受保護輸入 hashes](PROTECTED_INPUT_HASHES.json)：58 個檔案均保持原 SHA，包括原 PCAP、manifest、ledger、RUN_RESULT、POSTRUN_REVIEW、既有 checksums 及未改動的功能來源。
- 修改前 Python／shell 副本在 `before/candidate/`，逐項符合舊 `LOCAL_RUNTIME_PINS.json`。
- 舊 checksums／runtime pins 保留為舊版本紀錄；新版使用新增的 `POSTPROCESSING_RUNTIME_PINS.json`。沒有將舊 checksum 改寫成新版本。
- Runner 未重編，SHA 仍為 `1752e15a1a426891745ef0cf7859949044e93734f9c24711f99c451d4d6d7312`。

完成後停止；本輪未新增任何實板測試。
