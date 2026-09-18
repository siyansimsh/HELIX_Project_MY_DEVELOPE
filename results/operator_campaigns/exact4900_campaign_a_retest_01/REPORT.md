# Campaign A — owner-requested corrected-wiring retest 01

2026-09-08 20:36:33–20:36:34（Asia/Taipei）。**Preflight PASS；首個measured仍timeout_no_data，按規則停止。B1未通過。**

## 本次結果

| 項目 | 結果 |
| --- | --- |
| 新授權 | Owner：「我剛剛發現是我接線接錯 請再做一次Campaign A」；不是原批准下的自動retry |
| 本次physical checkpoint | Owner：「接線已修正，已重新冷開機，仍是既有 golden BOOT」；確認範圍包含原conducted路徑與原20 dB attenuator |
| Host runtime | enp2s0 UP/LOWER_UP，192.168.5.1/24，MTU9000，192.168.5.128直連；HELIX UDP ports未佔用 |
| 固定RF／PHY | exact4900 MHz、BW_LOW、SCS30 kHz、n_re145、QPSK、490/1024、TX7.2x→RX7.2x；20 dB不變 |
| Runtime preflight | RFDC 1 pass及raw readback PASS；PL28/28、LDPC11/11（兩次讀值一致）、SSB LBM、stale queue PASS |
| TX／ledger | 1個新process（PID610131）；2 TX attempts＝1 RX-disabled priming＋1 measured |
| 首個measured | **0/97,440 bytes、0/12 datagrams**；`timeout_no_data`，receive window約207.327 ms |
| 預期輸出 | 14×1740 complex samples；`11×8192+7328=97440` bytes；實際沒有完整grid |
| 停止 | exit2，ledger=`STOP_FAILED`；其餘4個measured未送，沒有再次live重跑 |
| Host cleanup | `enableRX 0`送出路徑完成、無cleanup exception；命令無ACK／板端readback，不能宣稱電路狀態已獨立驗證 |
| Transport | 6個檢查用NIC error/drop deltas均0；SO_RXQ_OVFL enabled、記錄delta0，但無datagram帶回ancillary樣本，不是完整零丟包證明 |
| Offline分析 | MATLAB R2025b Update4、exit0；`NOT_RUN_INPUT_INCOMPLETE`，CRC／BER unavailable、live_acceptance=false；沒有補零／假造raw Packet檔 |

## 與前一次分開解讀

| 執行 | 接線證據 | 可支持的結論 |
| --- | --- | --- |
| [原次Campaign A](../exact4900_campaign_a_v1/REPORT.md)，20:22 | 其後owner回報「接線接錯」 | 原始timeout／TX／readback紀錄全部保留，但不能當作「正確conducted接線下」的合格failure樣本或RTL歸因依據 |
| 本次RETEST_01，20:36 | 本次owner明確確認修正、保留原20 dB與重新golden cold boot | 此owner-confirmed條件下仍觀察到no-data；不能只憑先前接線錯誤就認為本次路徑已可用，也不證明硬體內部根因 |

兩次不是同一配額內重試，也不能合併成兩個正確接線的reproducibility樣本。本次沒有自動延長或第三次TX campaign。錯接的實際connector、修正細節與RF功率/S21沒有獨立量測；active BOOT為operator attestation，不是Host讀出的active SD SHA。分配的session ID `CAMPAIGN_A_RETEST01_20260908_COLD_BOOT_02`僅識別本次確認。

PSS detection、CP/CFO events、packet_sync valid/TLAST、板內完整slot/grid事件仍**unavailable**；只能確認本次Host data socket沒有收到grid datagram。不能由timeout倒推PSS是否找到、把sparse-valid模擬候選機制宣告為本次根因，或推導BW_HIGH RX6 CRC/BER／STRICT_THIRD_ONLY。Candidate／10392／single-PSS完整grid與Host解碼PASS仍僅屬未部署simulation證據；golden source equivalence仍unproven。Manifest的`exact_4900_rf_evidence=true`只表示設定readback與TX API成功，不代表量測RF頻譜、grid或B1通過。

## 隔離方式與驗證

未動原runner／spec／approval／ledger／capture／reports。原binary固定綁定已消耗的結果根目錄，因此在[新research目錄](../../../research/exact4900_campaign_a_retest_01/REVIEW.json)建立同規格副本：

- `campaign_a.cpp`只改1行evidence/approval base目錄。
- `contract.json`只改`live_result_root`與`live_approval_path`；所有RF、PHY、reset/priming、1+5/6-attempt、first-failure-stop條件不變。
- SDK library、acquisition核心、build recipe、offline analysis wrapper逐byte相同；test只將「live root不得存在」指向新目錄。
- 新binary重新執行45個Host/mock cases、22種sequence，全部PASS且network syscall=0。前後Host-only approval checks均通過22個source pins與16個canonical Host artifacts。這是防護邏輯／證據一致性PASS，不是live functionality PASS。
- 原次seal的28項在本次更新current runbook前全部通過；原result與approval等25項非current-doc artifacts保持不變。Current runbook的後續事實另行更新，不改舊seal來掩飾文件版本差異。

```text
New runner SHA256: 477cba8cedfe0847670b0734c71756f793b29a453ad0e4ccb62cae989f14a054
New spec SHA256:   a36a6446de06deccd609e7766201aec61fd7cb33603eec44d8f400bffd14b6f2
New approval:      fd71ee100902d1b56fa8d0802ff7da1673e88c3bb4d86c619007d02b9d512343
New manifest:      2ecf79b5547a54e8a4cf8e82e288271df0e8b5b39aeb01f026d4e9e0deaf86ab
Unchanged library: 2a507486b81822e1d1aa9b5f782851fc930ddfe824b82941d8cd2ccae8a21b3c
Golden archive:    0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c
```

## 原始證據與命令

- [Owner新授權](../../../research/exact4900_campaign_a_retest_01/OWNER_RETEST_APPROVAL.json)、[physical checkpoint](../../../research/exact4900_campaign_a_retest_01/physical_checkpoint.json)、[runtime Host](../../../research/exact4900_campaign_a_retest_01/runtime_host.json)、[新execution receipt](../../../research/exact4900_campaign_a_retest_01/LIVE_APPROVAL.json)。
- [Build receipt](../../../research/exact4900_campaign_a_retest_01/builds/build_001/build_receipt.json)、[45-case summary](../../../research/exact4900_campaign_a_retest_01/tests/suite_001/TEST_SUMMARY.json)、[review](../../../research/exact4900_campaign_a_retest_01/REVIEW.json)。
- [Manifest](manifest.json)、[ledger](budget.jsonl)、[Packet_0 transport](transport/Packet_0_transport.json)、[stage availability](stage_evidence.json)、[outer process result](../../../research/exact4900_campaign_a_retest_01/live_process_initial.json)。
- [Offline receipt](offline_analysis_001/receipt.json)、[evidence consistency](evidence_verification.json)。Checksum清單為本目錄`SHA256SUMS`，從repo root核對；舊資料完整性見`prior_artifacts_verification.json`。

工作目錄`/home/lab609/HELIX_Project_My_Develope`。以下均是**已執行命令，只供追溯；live不得重跑**：

```text
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_campaign_a_retest_01/prepare.py build_001
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_campaign_a_retest_01/test_preparation.py build_001 suite_001
research/exact4900_campaign_a_retest_01/builds/build_001/campaign_a --check-approval research/exact4900_campaign_a_retest_01/LIVE_APPROVAL.json fd71ee100902d1b56fa8d0802ff7da1673e88c3bb4d86c619007d02b9d512343
research/exact4900_campaign_a_retest_01/builds/build_001/campaign_a --execute-approved fd71ee100902d1b56fa8d0802ff7da1673e88c3bb4d86c619007d02b9d512343
/usr/local/bin/matlab -batch "addpath('/home/lab609/HELIX_Project_My_Develope/research/exact4900_campaign_a_retest_01'); finish_analysis('/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/exact4900_campaign_a_retest_01','/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/exact4900_campaign_a_retest_01/offline_analysis_001');"
```

本次新批准已用完，重跑工作到此完成。不追加live、切RX8/BW_HIGH/carrier、修改frozen RTL、synthesis/implementation或新BOOT。Exact4.900 GHz/BW_LOW主線不變；B1尚未成立，不能直接進live P0/MP4。下一步應針對同步／成框／export的可觀測性或既有offline fixture安排單一驗證，不能再用相同末端timeout推定內部stage；不自動啟動新campaign。
