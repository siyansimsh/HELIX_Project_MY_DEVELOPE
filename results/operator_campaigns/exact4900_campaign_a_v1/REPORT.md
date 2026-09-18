# Campaign A — exact 4.900 GHz / BW_LOW

2026-09-08 20:22:16–20:22:17，Asia/Taipei。**結論：runtime preflight PASS；首個 measured grid FAIL，依規則停止，沒有重試。**

## 1. 本次結果

| 階段 | 實際證據／結果 | 解讀界線 |
| --- | --- | --- |
| Physical checkpoint | Owner：「已冷開機，仍是既有 golden BOOT」 | Operator attestation，不是Host讀出active SD hash；session ID為本次確認分配的識別碼，不是板端boot timestamp |
| Host路徑 | enp2s0 UP/LOWER_UP、192.168.5.1/24、MTU9000；192.168.5.128直連 | 原profile自動啟用，未改Host網路／RF接線／20 dB attenuation |
| RFDC | 1 programming pass；NCO及ADC calibration raw readback PASS | exact4900設定證據，未量測實際RF頻譜／功率 |
| PL／LDPC／SSB | PL 28/28、LDPC 11/11（兩次讀值穩定）、SSB LBM 0x0006007E PASS | Register correctness，不代表receiver成框成功 |
| Stale queue | prebind空；bound data/metadata drain均0 | 未帶入已排隊datagrams |
| TX／process | 唯一PID 602912；TX 2次＝1 RX-disabled priming＋1 measured | Max 6為上限，不是失敗後仍可用的剩餘配額；後4筆未送 |
| 首個measured Packet_0 | `timeout_no_data`，0/97,440 bytes，0/12 datagrams，receive約203.835 ms | 第一個datagram前timeout；不是20-byte事件，不是partial frame已被收到 |
| Transport counters | 6個檢查用NIC error/drop deltas均0；SO_RXQ_OVFL enabled、記錄delta0 | 沒有grid datagram帶回ancillary counter，不能把socket delta0升格為獨立零丟包證明；更不能排除上游/export問題 |
| Cleanup | Source catch path執行`enableRX 0`，無`RX_DISABLE_UNCONFIRMED`，process正常exit 2 | Host send完成的source+ledger證據；fire-and-forget，板端最終RX狀態未readback |
| Host decode／metrics | `NOT_RUN_INPUT_INCOMPLETE`；CRC、BER unavailable；live_acceptance=false | raw目錄沒有完整grid，未補零／截短／假造Packet檔；不是CRC 0/5或BER=0 |

固定contract保持：SCS30 kHz、n_re145、QPSK、490/1024、TX7.2x→RX7.2x，預期14×1740 complex samples＝97,440 bytes；datagram lengths=`11×8192+7328`。未改carrier/BW/split、attenuation、production RTL或BOOT；未synthesis／implementation／program板。

## 2. 階段可觀測性與歷史關聯

- PSS detection、accepted PSS、CP/CFO event/value、packet_sync valid/TLAST/frame length：**本次live unavailable**，metadata未開。Timeout不能倒推出「PSS沒找到」或「packet_sync已找到但未成框」。
- 完整slot：RX8 raw slot不在本campaign範圍，unavailable。完整RX7.2x grid未觀察到；板內OFDM/crop是否曾輸出完整grid，unavailable。
- Host transport：可確認data socket在本次接收窗口收到0 datagrams；NIC measured-window增加2個RX packets／120 bytes，但未保留封包內容，不能指定其用途或等同grid片段。
- Host decode：沒有完整input，不執行CRC／BER／quality計算。這是acquisition FAIL，不是decoder已被測出FAIL。
- [7/30 BW_LOW停用決策](../../../docs/BW_MODE_LOW_CAMPAIGN_DECISION_20260730.md)的no-data／incomplete-slot歷史維持原判定；本次另增加**exact4.900 GHz／BW_LOW／RX7.2x**的live no-data證據，並未改寫歷史carrier或因果。
- [共用路徑與source/image界線](../../../docs/HELIX_A1_DELIVERY_AND_B1_RUNBOOK_20260903.md#51-bw_low-packet_sync-sparse-valid歷史停用共用路徑與證據界線)仍成立：RX7.2x在source level未繞過PSS／packet_sync。Shadow fixture中PSS成立而packet_sync遇合法valid gaps relock，是具體候選機制；**仍不能宣稱它是本次／歷史live failure、BW_HIGH RX6 CRC/BER或STRICT_THIRD_ONLY的已確認根因**。
- [candidate/10392→actual OFDM FFT/crop的完整grid模擬](../../../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/REPORT.md)及其Host CRC1/1、BER0既有結果不重做：它是未部署gap-hold candidate與single-PSS counterfactual fixture，並非此golden BOOT或actual live cadence驗證。Global reset retained-valid風險仍OPEN。
- 本次`manifest.rf.exact_4900_rf_evidence=true`表示已授權、非dry、設定readback通過且TX API成功；**不是完整grid、頻譜量測、B1 PASS或reproducible baseline標記**。

## 3. Evidence與identity

| Claim | 原始artifact／定位 | Confidence |
| --- | --- | --- |
| 真實批准／cold boot／Host route | [LIVE_APPROVAL](../../../research/exact4900_campaign_a_preparation/LIVE_APPROVAL.json)及其4個SHA綁定evidence；[physical checkpoint](../../../research/exact4900_campaign_a_preparation/authorization_review/review_001/physical_checkpoint.json) | High：user statement／Host runtime；active-image byte identity未實測 |
| 一次process、僅兩次TX、首筆fail即stop | [budget.jsonl](budget.jsonl)，PROCESS_CLAIM→PREFLIGHT_COMPLETE→2 reservations→MEASURED_RECEIPT→STOP_FAILED；[outer process result](../../../research/exact4900_campaign_a_preparation/authorization_review/review_001/live_process_result.json) | High |
| Runtime readback與固定PHY | [manifest.json](manifest.json)，rf.raw_register_readback、phy與capture；[run.log](run.log) | High：register/API層 |
| 首個grid0 bytes／0datagrams | [Packet_0_transport.json](transport/Packet_0_transport.json)，receive/datagrams/nic | High：Host receive窗口 |
| 內部事件不可得 | [stage_evidence.json](stage_evidence.json) | High：觀測能力界線，不是內部狀態判定 |
| RX disable證據上限 | [acquire catch](../../../research/exact4900_campaign_a_preparation/campaign_a_core.hpp) lines145–152；[enable_rx_radio](../../../lib/radio_control.cpp) lines244–248；[sendCmd](../../../lib/cmd_manager.cpp) lines23–46 | High：source semantics；沒有板端readback |
| 沒有grid不解碼 | [offline receipt](offline_analysis_001/receipt.json)；MATLAB R2025b Update4，exit0 | High |
| Pins未變／ledger與結果相符 | [evidence_verification.json](evidence_verification.json)，10項一致性checks及postrun Host-only pin validation | High：evidence consistency，不是functional PASS |

```text
Runner SHA256:   9ed2f9cd55615a8adaa407bf00154128a17b5a36469d337f97a7fd3033ea91ca
Spec SHA256:     73dbf9f22f2dbd0a31fba1df7b54aac5e3735c2a023004c3dc94538aeff51334
Approval SHA256: 48289e3cbee11f6b2386f405fd0fcd978141ec02f2027f7a9ce8d0f8a64d6969
Manifest SHA256: de573cf03133766ee5159795a8a731c65c8a9ff6bfebd6fd09e64e7c6828da24
Golden archive:  0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c
```

前後Host-only pin checks驗證固定spec的22個source pins及V2 Host receipt的16個provenance artifacts；前置review驗證829個保存的preparation artifacts。`OWNER_APPROVAL.json`及`APPROVAL_TEMPLATE_UNISSUED.json`保留當時狀態，未回寫。各檔checksum見本目錄`SHA256SUMS`；它封存本次capture、離線分析與批准紀錄，不追溯改封舊結果。

## 4. 已執行命令（只供追溯，不得重跑live）

工作目錄：`/home/lab609/HELIX_Project_My_Develope`。

```text
research/exact4900_campaign_a_preparation/builds/build_003/campaign_a --check-approval research/exact4900_campaign_a_preparation/LIVE_APPROVAL.json 48289e3cbee11f6b2386f405fd0fcd978141ec02f2027f7a9ce8d0f8a64d6969

research/exact4900_campaign_a_preparation/builds/build_003/campaign_a --execute-approved 48289e3cbee11f6b2386f405fd0fcd978141ec02f2027f7a9ce8d0f8a64d6969

/usr/local/bin/matlab -batch "addpath('/home/lab609/HELIX_Project_My_Develope/research/exact4900_campaign_a_preparation'); finish_analysis('/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/exact4900_campaign_a_v1','/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/exact4900_campaign_a_v1/offline_analysis_001');"
```

Live只執行一次、exit2；MATLAB一次、exit0。Host-only `--check-approval`在live前後各一次，沒有連板，也不消耗另一process budget。Live與MATLAB在Host實際network/license namespace執行，未修改工具／binary以绕過pin或admission。

## 5. 停點與下一個單一驗證建議

**Campaign A已terminal；不重跑、不補發4筆、不改receipt使其可再用。** 本輪到此完成capture、offline analysis及report；未另做硬體探測。B1未通過，不能直接進live P0／MP4，也不能將此路徑標為baseline；Host-only P0／MP4工作不因此凍結。

下一個最高資訊量的驗證建議是**在既有隔離shadow harness做一次「不mask後續PSS的startup/retrigger fixture對照」**：固定同一pre-HBF IQ／gap-hold candidate／delay10392／actual FFT+crop，只將既有single-PSS counterfactual改成fixture自然PSS事件，檢查accepted PSS是否截斷packet_sync frame及97,440-byte grid；先引用已有unmasked trace，僅補FFT/crop端尚缺的對照。這只檢查尚未閉合的retrigger成框機制，不冒充本次沒有capture到的live ADC input／實際PL command-cycle cadence。不得同時改delay、reset、packet_sync或TX IFS。另以既有golden build artifacts核對source/image lineage，若無法證實則維持unproven，不能用source-level結果宣告golden已定位或修復。

這是下一項**提案，未在本次Campaign A內執行**。任何新live／RX split切換／RTL或BOOT修改均須另行明確界定的bounded campaign；主線維持exact4.900 GHz／BW_LOW。
