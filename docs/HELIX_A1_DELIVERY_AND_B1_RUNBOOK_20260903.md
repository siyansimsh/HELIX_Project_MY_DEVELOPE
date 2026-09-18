# HELIX Priority 0 / A0 / A1 交付摘要與 B1 runbook — 2026-09-03

> Overall status：`CAMPAIGN_A_RETEST_01_STOPPED_FIRST_MEASURED_TIMEOUT / NEW_PROCESS_BUDGET_CONSUMED`<br>
> A2：`TECHNICAL_TX_OFF_PASS / OWNER_ATTESTED_ENGINEERING_SAFETY_PASS`  
> B1：`RUNTIME_PREFLIGHT_PASS / GRID_CAPTURE_FAIL / CRC_BER_UNAVAILABLE`<br>
> Authorization model：`ONE_VERSIONED_BOUNDED_CAMPAIGN / OWNER_REQUESTED_RETEST_01_TERMINAL / NO_AUTOMATIC_FURTHER_RETRY`<br>
> 2026-09-07 risk update：`BW_LOW_PACKET_SYNC_SPARSE_VALID_OPEN`；Host readiness 不代表 BW_LOW 成框已通過。Source/path-impact 與 Campaign A 判別方式見 §5.1、§8.1。
> 除 2026-09-03 已批准並完成的一次 A2 TX-off preflight 外，本文件不構成其他 RFSoC 操作、RF 發射、FPGA 修改、Vivado build、BOOT 產生、SD 部署或 cleanup 授權。

## 1. 本輪停點與 claim boundary

**最新更新（2026-09-08 20:36，接線修正後RETEST_01）：** Owner在原次結果後回報「接線接錯」，並明確要求再做一次Campaign A；故原次標為**owner-reported miswiring／setup-confounded**，原始readback／timeout／ledger／報告不改，但不得當作正確conducted路徑下的合格failure樣本。Owner其後確認「接線已修正，已重新冷開機，仍是既有 golden BOOT」，包含原20 dB路徑。依[新批准](../research/exact4900_campaign_a_retest_01/LIVE_APPROVAL.json)執行獨立同規格process：[RETEST_01結果](../results/operator_campaigns/exact4900_campaign_a_retest_01/REPORT.md)為preflight PASS、首筆仍0/97440 bytes／0/12 datagrams、`timeout_no_data`；本次僅1 priming＋1 measured，後4筆未送，exit2，離線CRC／BER unavailable。兩次授權與證據分開，不合併成兩個正確接線replicates。新runner只搬移evidence/approval路徑、狀態機與SDK byte-identical，45個Host/mock cases重新PASS、0 network syscalls；沒有改PHY、RTL或BOOT。本次新配額已terminal，不自動第三次重跑。Source sparse-valid候選機制／golden lineage／內部PSS與成框觀測界線不變。以下20:22及更早段落均為point-in-time歷史，以本段為current status。

**最新實測停點（2026-09-08 20:22，Asia/Taipei）：** Owner已回覆「已冷開機，仍是既有 golden BOOT」；actual `enp2s0` link／192.168.5.1／MTU9000／直連route通過。依[同一批准及真實checkpoint](../research/exact4900_campaign_a_preparation/LIVE_APPROVAL.json)只執行一次固定Campaign A：runtime RFDC、PL 28/28、LDPC 11/11及stale-queue preflight通過；1 RX-disabled priming後，首個measured `Packet_0`為 **0/97440 bytes、0/12 datagrams、timeout_no_data**，程序exit 2並停止其餘4筆。Ledger共2 TX attempts，沒有重新執行。[本次結果報告](../results/operator_campaigns/exact4900_campaign_a_v1/REPORT.md)及[transport原始receipt](../results/operator_campaigns/exact4900_campaign_a_v1/transport/Packet_0_transport.json)完整保留。離線分析=`NOT_RUN_INPUT_INCOMPLETE`，CRC／BER unavailable，B1未通過；不是0/5 CRC，也不是已建立baseline。RX shutdown僅有Host `enableRX 0`送出／無exception的source+ledger證據，沒有板端readback。PSS／packet_sync內部事件仍unavailable，既有sparse-valid候選機制尚非本次或歷史live根因證明。以下準備／批准階段敘述保留為point-in-time歷史。

Priority 0、A0、A1 與唯一一次 A2 TX-off preflight 已完成。Project owner 其後明確批准 threshold 與 B1 Host-only gate 實作；該 Host gate 已完成並停止在 live B1 前。Threshold/Host readiness 不是 live-RF 授權。後續授權粒度已更新為「一次批准一個versioned bounded campaign」；本次規則更新本身沒有批准任何live campaign。

2026-09-08 project owner批准「做下一步，做到板子上電驗證前」。已完成固定simulation grid的Host解碼與[隔離Campaign A準備版](../research/exact4900_campaign_a_preparation/REPORT.md)：CRC1/1、BER0/21504；acquisition binary／immutable spec／campaign-level admission／append-only ledger及45個Host/mock cases完成。**本次授權只到準備與離線測試，不包含上電驗證、連板、RFDC readback或TX。** 真正`LIVE_APPROVAL.json`尚未簽發；不把模擬decode、mock或歷史A2當作current live proof。

2026-09-08後續批准（覆蓋當前狀態，不改寫前段準備歷史）：project owner要求審閱並一次批准固定Campaign A、進入上電checkpoint/runtime preflight，首個measured grid不足97440 bytes／12 datagrams即停TX。[唯讀審閱](../research/exact4900_campaign_a_preparation/authorization_review/review_001/review.json)核對829個保存artifacts、22個source pins與16個canonical Host artifacts通過；已保存[同一campaign的owner approval](../research/exact4900_campaign_a_preparation/OWNER_APPROVAL.json)。**整體批准已取得，尚缺本次fresh cold-boot的physical confirmation，不再要求另一份campaign批准。** `LIVE_APPROVAL.json`待真實runtime facts齊全後才一次簽發；目前未建立live process／TX ledger、未連板、TX=0。

[Host唯讀狀態](../research/exact4900_campaign_a_preparation/authorization_review/review_001/host_network_observation.json)：原RFSoC NIC `enp2s0`當下NO-CARRIER、無IPv4、MTU1500；既有自動連線profile已配置`192.168.5.1/24、MTU9000`。上電後重新核對actual link／IP／MTU／route，不能把saved profile當runtime PASS，也不將目的IP走`enp131s0`／一般default gateway當正確RFSoC路徑。未改網路設定，未發ARP/ping/control probe；未要求重複確認RF接線或20dB衰減器。

以上準備／審閱階段沒有（後續實測以本節最新停點為準）：

- 載入或傳送 waveform、觸發 TX、擷取 live grid 或發射 RF；
- 修改 RTL、block design、constraints、Vivado、Vitis、bitstream、XSA 或 BOOT；
- 啟動 Vivado synthesis／implementation；
- 刪除、搬動或覆寫任何歷史結果與 active environment；
- 將 2.4 GHz RX7.2x evidence 稱為 exact 4.900 GHz evidence；
- 將 RX7.2x candidate 稱為 established baseline。

Project owner 已確認 XM655 HFB-4TO5 DAC01-to-ADC01、native DC block，以及同一顆反覆用於HELIX實驗的 `20 dB / DC-8 GHz / 50 ohm` conducted attenuator。此owner attestation足以作為B1準備依據；除非實體元件或路徑改變，不再要求照片、serial、型號查核或重複確認。A2 已產生 RFDC／PL／LDPC machine-readable register receipt，官方元件規格screening在20 dB下得到14.5 dB proxy margin。DAC VOP、ADC DSA與實際4.9 GHz功率／S21仍屬未量測項目，不把screening冒充量測。完整判定見 [`B1 preapproval packet`](../results/host_validation_20260903/b1_preapproval_host_closure_v1/B1_PREAPPROVAL_PACKET.md)。

## 2. 收斂盤點結論

| 類別 | 現行判定 | 本輪處置 |
| --- | --- | --- |
| Golden BOOT | `sdimage/BOOT_directrf_with_pmufw.bin`，SHA-256 `0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c` | `GOLDEN / FALLBACK / KEEP`；未修改、未部署 |
| FPGA source mechanism | `fpga/HELIX.tcl` + `fpga/src/` + `fpga/IP_REPO/` | canonical rebuild mechanism，但 current tree dirty，且尚未證明是 golden BOOT 的 byte-reproducible source |
| Vivado toolchain | `/home/lab609/Xilinx/Vivado/2022.2/settings64.sh`；可辨識 `xczu48dr-fsvg1517-2-e` | `ACTIVE / KEEP`；未搬動、未啟動 |
| Clean install probe | `/home/lab609/Xilinx_2022.2_clean` 是 WebPACK，缺 xczu48dr part data | `REFERENCE / NOT HELIX-CAPABLE`；不可取代 active toolchain |
| RX6 observability v1/v2 | v1 WNS `-3.944 ns`；v2 WNS `-0.100 ns` | `REJECTED / NEVER DEPLOY`；全部歷史與 build snapshot 保留 |
| FPGA generated trees | `.gen/.runs/.cache/.sim/.ip_user_files/.hw/.Xil` 合計約 7.75 GB；另有 failed／accidental XPR trees | `GENERATED / CONDITIONAL CLEANUP CANDIDATE`；在 unique source snapshot、核心 reports、DCP 與 hashes 固化且另行批准前，不刪除 |
| xinstall log | 628,748,514,834 bytes，約 585.57 GiB；mtime 固定於 `2026-09-03 04:16:19 +0800` | `CONTAINED / DELETE CANDIDATE AFTER APPROVAL`；無 active writer，未 kill、未 hash、未刪除或截斷 |

完整盤點見 [`HELIX_PROJECT_CONSOLIDATION_AUDIT_20260903.md`](../HELIX_PROJECT_CONSOLIDATION_AUDIT_20260903.md)；writer 證據見 [`xinstall containment receipt`](../results/host_validation_20260903/xinstall_writer_containment/README.md)。

## 3. A0 / A1 交付

| 項目 | 結果 | Evidence boundary |
| --- | --- | --- |
| Scope governance | [`scope-pivot decision`](HELIX_SCOPE_PIVOT_DECISION_20260903.md) 與 [`RX6 defect record`](HELIX_RX6_NONDET_001_DEFECT_RECORD.md) 完成 | RX6=`FROZEN_UNRESOLVED`；FPGA debug=`DORMANT_REOPENABLE`，不是永久放棄 |
| Exact-4900 candidate profile | exact 4900 MHz、BW_LOW、n145、QPSK、490/1024、TX7.2x→RX7.2x、97,440-byte／12-fragment contract 通過 Host validation | [`profile`](../experiments/waveform_profiles/4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x.json) 仍為 `live_rf_authorized=false`、port mapping=`UNRESOLVED` |
| A2 TX-off preflight | 唯一一次執行 exit 0；RFDC PASS、PL 28/28、LDPC 11/11、stale queue PASS、TX waveform 0、RX最後回到disabled | [`A2 receipt`](../results/hardware_validation_20260903/20260903_203912_A2_exact4900_bw_low_rx7_2x_txoff_preflight_rf4900_rxSPLIT7_2x_txSPLIT7_2x/A2_TX_OFF_RECEIPT.md)；只判為technical PASS，analog power/link budget仍open |
| B1 preapproval Host closure | Owner-attested 20 dB/DC-8 GHz/50-ohm safety screen PASS；B1-shaped dry-run exit 0、hardware skipped、TX/RX皆0；1 pass × 100 ms已選為candidate | [`preapproval packet`](../results/host_validation_20260903/b1_preapproval_host_closure_v1/B1_PREAPPROVAL_PACKET.md) 作為歷史前置證據；其後 threshold 與 Host gate 已閉合，live B1 authority 仍 open |
| B1 threshold + Host gate | Final policy=`PREDECLARED_APPROVED`；V2 獨立 C++ gate 無 HELIX/socket/IP/live mode；canonical roots hard-pinned；focused CTest 1/1 PASS；network syscall trace=0 calls | [`V2 Host gate summary`](../results/host_validation_20260903/b1_host_gate_implementation_v2/HOST_GATE_IMPLEMENTATION_SUMMARY.md) 與 [`V2 Host receipt`](../results/host_validation_20260903/b1_host_gate_implementation_v2/evidence/B1_HOST_GATE_RECEIPT_v2.json)；`live_authorization=false`。V1 歷史完整保留，但不作後續 live trust root |
| Current dry-run receipt | 目前 runner、profile、SSB、TX、MAT、decoder、draft policy 均已 hash-pin；`warmup=1`、`requested=5`、TX/RX皆 0 | [`manifest`](../results/host_validation_20260903/20260903_184652_A1_exact4900_bw_low_rx7_2x_final_host_contract_rf4900_rxSPLIT7_2x_txSPLIT7_2x/manifest.json) 只證明 Host contract；manifest SHA `e4a99da17e808bf8b946b8721dc66f6f68b78ca818e2aac5850eb0f6f9d964ea` |
| Canonical analyzer replay | 5/5 CRC、BER=0、5 channel products | [`replay summary`](../results/host_validation_20260903/20260903_175453_229_exact4900_bw_low_rx7_2x_analyzer_replay/replay_summary.json) 的 raw grids 來自 2.4 GHz/BW_HIGH；`exact_4900_rf_evidence=false` |
| B1 Host metrics | 2 組歷史 replay、40/40 hard-contract PASS；17/17 expected-negative PASS；V2 receipt/profile/policy identity chain 通過 MATLAB Host 驗證 | [`V2 validation summary`](../results/host_validation_20260903/20260903_140510_813_b1_metrics_v2_host_validation/validation_summary.json) 為 `PASS_HOST_ONLY`；exact-4900 B1 acceptance=false |
| P0 adapter | 重用 `HLXAPPV1`；97,440-byte grid receipt → 2,688-byte decoded TB → deterministic multi-block reassembly | [`adapter`](../scripts/helix_p0_rx7_adapter.py) 已測 priming、CRC、provenance、order、missing、duplicate、wrong mapping與atomic output；canonical MATLAB analyzer 尚未輸出 decoded-TB artifact/receipt |

主要 A1 identity：

```text
Current Host runner:
d34d02b26268e2280127e03453cd56615109f8075e9253d48bf248b715ba143a

A1 Host-only profile:
711b4650e13a81dbb3f49f9f10bd9630e8a4b8d27a520cc577d6f48ef96bbba9

SSB:
2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175

TX7.2x grid:
fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c

MAT reference:
1c8d4efc12c51062ea94f7ceb9ba7ceee32eb0914c479ad931f41d43a1d65336

Canonical RX7.2x decoder:
69e6a067c6d988cd1de6b4b1a27f8d08ddf1210160ccec742fdc7801fba1eb1d

B1 metrics analyzer:
b7d14219856a7f47aa2c8e2ec7f6ae3de54a0f828ea781f2a19da8a99cc05af8

B1 metrics validator:
0dcaffbe6602682bc862d88da93ecf7fe058ea8938cb65d414faf1de9de0351a

Draft, not-approved policy:
e3eb6fc70785c09fdad4236e7701b3d7875d63a75a123372f4ffdfbb7a8398bc

Approved B1 Host profile:
bd07043a3e1a75d01dbc0451f7169ff31c4f2dbf5b1393720a6d9f347c903f5d

Approved threshold policy:
ff9ec9f550141e6feeca3eae48e3c68ddd26c438de399845c0b5d3c805dc6ddf

Versioned metrics/acceptance analyzer:
3c8d1188539d5299d4ef12f012b9f23879f5b18a8eb3f612ed19fef40beb001d

B1 Host gate V2 binary:
8c38be47b711cf29ba38080e4b261fd2757c43904ac2f2f7e5a8c87125bebe4d

B1 Host gate V2 receipt:
96e23081909af8fee5a6ffb759ee2e4a7d9b2cd0bba5000e79d4fbbb83fe2685

Canonical decoder self-test receipt:
1760499412afdd2875771da519798c4322968802eef9ab53e15505852475d31f
```

這些是 A1 歷史與 B1 Host evidence identities，不是 live-TX authorization。歷史 A1 manifest 曾記錄無對應現存檔案的 self-test hash `06530caf…`；V2 明確記錄 continuity=false，改以目前可驗證的 canonical self-test `17604994…d31f` hard-pin，且未改寫舊 manifest。V1 gate source、binary、receipt與結果亦完整保留；因 V1 只驗證 caller-supplied hash 與檔案自洽，後續不得將 V1 receipt 當 live path 的 trust root。

## 4. 測試結果

| Test group | Result |
| --- | --- |
| 2026-09-04 checkpoint CTest suite，含 localhost UDP transport與歷史 S01 fail-closed tripwire | 48/48 PASS |
| P0 protocol / RX7.2x adapter | PASS；hardware access=false，transmitted waveforms=0 |
| Exact-4900 profile / catalog / malformed provenance | PASS；live attempt 正確得到 `LIVE_RF_NOT_AUTHORIZED` |
| B1 metrics historical replay | 40/40 hard-contract PASS；0 exact-4900 claim |
| B1 expected-negative matrix | 17/17 PASS；含 wrong split/MAT/RE mapping、truncation、raw hash、IQ/endian、schema、boolean、packet count、port enum與profile receipt |
| B1 Host gate V2 focused CTest | 1/1 PASS；canonical hashes hard-pinned；policy/profile/self-test/catalog replacement與同步自簽 hash 攻擊全數 fail closed。Wrong contract/BOOT/analyzer/PTRS/attenuator/1+5/grid/RFDC rejection coverage由 frozen V1 implementation/test evidence繼承，V1 identities未變 |
| B1 analyzer v2 Host validation | `PASS_HOST_ONLY`；V2 receipt SHA=`96e23081…2685`、runner SHA=`8c38be47…e4d` 可解析且驗證通過；dry 與 preflight fixture 皆 `FAIL_EVIDENCE_IDENTITY`、B1 acceptance=false；live receipt absent。此相容層目前不是 V2-only authority gate |
| B1 Host gate network/link audit | 0 network syscalls；無 HELIX shared-library dependency；未使用 ICMP |
| Independent differential review | PASS；沒有新增 HIGH issue |
| `git diff --check` | PASS |

`operator_campaign_s01_tests` 保留為歷史 S01 provenance tripwire。Frozen runner SHA 是 `c698cdfa...812a`，current runner 是 `d34d02b...43a`；測試會確認 wrapper 在建立 evidence 或接觸 hardware 前因 runner hash drift 而 fail closed，並將此正確拒絕計為 PASS。若日後提供 exact frozen binary，才會繼續執行完整 dry-run contract test；不得為了配合 current runner 而改寫 frozen campaign。

## 5. Campaign A 前置閘門

以下必須全部閉合，才可一次請求 `A. Exact-4900 Conducted Smoke Campaign` 的完整批准。Campaign A一旦依固定manifest獲批，preflight、B1 `1+5`、capture、decode、analysis、evidence與report不再逐步請示：

1. **已完成：** Project owner 批准並執行唯一一次 **A2 TX-off** hardware readback；未載入或傳送 waveform，完成後已停止。
2. **已完成B1準備層級：** [`A2 receipt`](../results/hardware_validation_20260903/20260903_203912_A2_exact4900_bw_low_rx7_2x_txoff_preflight_rf4900_rxSPLIT7_2x_txSPLIT7_2x/A2_TX_OFF_RECEIPT.md) 已記錄 active BOOT operator attestation、DAC tile 0/block 0、ADC tile 2/logical block 0、RFDC/NCO expected-versus-actual、BW_LOW PL 97,440-byte contract readback與operator-attested HFB-4TO5 path/DC block/20 dB；後續owner statement補足attenuator為20 dB、DC-8 GHz、50 ohm且多次沿用。實際功率／S21仍由live evidence判定，不再作為重複的照片前置要求。
3. **已完成：** 固定 attenuator descriptor 為 `lab609_fixed_20dB_dc8GHz_50ohm_reused_owner_attested`。B1 contract要求20 dB；0 dB禁止；B1中不得看到結果後臨時調整。除非元件或接線改變，不再重新詢問其規格。
4. **已完成：** 歷史 draft、proposal v1/v2 保留不動；已新建 [`approved policy`](../experiments/b1_policies/exact4900_bw_low_rx7_2x_b1_thresholds_APPROVED_v1.json)，狀態=`PREDECLARED_APPROVED`、SHA-256=`ff9ec9f550141e6feeca3eae48e3c68ddd26c438de399845c0b5d3c805dc6ddf`、`live_tx_authorization=false`。
5. **已完成：** A1 profile 保留不動；另建 [`B1 Host profile`](../experiments/waveform_profiles/4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x_b1_v1.json) 及 metrics/acceptance analyzer v2，並以 Host-only tests 驗證 profile/report/policy/A2/receipt identity chain。此 profile 仍明記 `live_rf_authorized=false`。
6. **2026-09-08 Host實作完成，後續唯一live process已結束：** [isolated acquisition runner＋ledger](../research/exact4900_campaign_a_preparation/REPORT.md) 已編譯及Host/mock測試，未修改frozen engine／SDK／RTL。其machine gate在任何hardware constructor之前要求`authorization_model=HELIX_BOUNDED_CAMPAIGN_V1`、固定campaign ID／version／bounds、immutable spec SHA、runner SHA及獨立approval；hard-pin V2 receipt `96e23081…2685`與V2 binary `8c38be47…e4d`，驗證`implementation_version=2`及canonical `trust_anchor`，negative tests拒絕V1。既有[V2 Host gate](../results/host_validation_20260903/b1_host_gate_implementation_v2/HOST_GATE_IMPLEMENTATION_SUMMARY.md)本身仍無連板能力；真正live approval在owner cold-boot確認後一次簽發，process budget已消耗。`rf.exact_4900_rf_evidence`由runtime state推導，只支持本次exact4900設定及TX執行證據，不表示grid／RF量測／B1 PASS；MATLAB相容解析不是authority gate。
7. Canonical analyzer → decoded 2,688-byte TB + hash-linked receipt export hook不是B1 smoke的前置阻塞；它是B1之後進live P0的gate，可立即平行做Host-only開發。
8. **當前停點：Campaign A已於首個measured timeout停止，唯一process budget已消耗。** 829個準備evidence、固定runner/spec及canonical Host pins已審閱；執行後再驗證pins不變。Physical checkpoint與runtime preflight已完成，不再要求重做確認；不得重跑原receipt／ledger或補發餘下4筆。已保存資料的離線分析與report完成。任何下一次live須是另行界定、明確批准的bounded campaign；不切carrier／BW／split規避問題。

不得用 `--allow-unverified-rfdc` 繞過 readback。

### 5.1 BW_LOW packet_sync sparse-valid：歷史停用、共用路徑與證據界線

2026-09-07 更新：**BW_LOW packet_sync sparse-valid 相容性尚待閉合；歷史 BW_LOW campaign 曾因 no-data／incomplete-slot 現象暫停；新模擬提供具體候選機制，但尚非歷史 live 根因證明。** 此風險適用於 exact 4.900 GHz／BW_LOW／SCS 30 kHz／n_re=145／QPSK／490/1024／TX7.2x→RX7.2x 主線的共用同步入口；改用 Host decoder 並未繞過該入口。

歷史文件與結果保留原文、原 carrier、原判定，以下是目前的關聯分析：

| 歷史 evidence | 原始結果與停點 | 現在可支持的關聯 |
| --- | --- | --- |
| [4.95-GHz feasibility profile](4P95_BW_LOW_OTA_FEASIBILITY_20260728.md)；[7/29 audit §8](BW_MODE_LOW_SSB_CP_SLOT_FILTER_AUDIT_20260729.md#8-與既有-corrected-port-capture-的關係)；[corrected RX6 pilot manifest](../results/phase3_controlled_indoor_ota_4p95_20260729/20260729_005648_4p95_bw_low_qpsk490_tx7_2x_rx6_pilot1_corrected_adc226_rf4950_rxSPLIT6_txSPLIT7_2x/manifest.json) 與其 `transport/Packet_{0..4}_transport.json` | 2026-07-29 OTA TX7.2x→RX6，0/5；全部 `timeout_no_data` | 沒有完整 RX6 輸出；不能由末端 timeout 判定 PSS 是否找到 |
| [7/29 audit §10](BW_MODE_LOW_SSB_CP_SLOT_FILTER_AUDIT_20260729.md#10-2026-07-29-rx8-exact-hardware-diagnostic)；[RX8 transport](../results/phase3_controlled_indoor_ota_4p95_20260729/rx8_exact_diagnostic/20260729_011803_4p95_bw_low_rx8_exact_diag1_rf4950_rxSPLIT8_txSPLIT7_2x/transport/Packet_0_transport.json) | 同 4.95 GHz／BW_LOW OTA，0/1；第一個 datagram 前 timeout，0/123,792 bytes | RX8 已繞過 OFDM 與 LDPC，候選範圍含 PSS、packet_sync、raw-slot export 與其上游 |
| [F01F transport](../results/operator_campaigns/20260730/F01F_2p4_bw_low_conducted_rx8/20260730_041826_F01F_2p4_bw_low_conducted_rx8_diagnostic1_rf2400_rxSPLIT8_txSPLIT7_2x/transport/Packet_0_transport.json)；[F01G transport](../results/operator_campaigns/20260730/F01G_2p4_bw_low_conducted_rx8_ssb_settle/20260730_042509_F01G_2p4_bw_low_conducted_rx8_ssb_settle_diagnostic1_rf2400_rxSPLIT8_txSPLIT7_2x/transport/Packet_0_transport.json) | 2026-07-30、2.4 GHz conducted／BW_LOW／RX8：F01F 無資料；F01G 僅 1 個 20-byte datagram，`unexpected_datagram_size`，沒有有效 raw slot | 問題也出現在 conducted；20 bytes 只證明 data-port 活動，不等同於模擬的 1 個 64-bit valid beat |
| [7/30 campaign decision](BW_MODE_LOW_CAMPAIGN_DECISION_20260730.md) | 暫停 BW_LOW；runtime PSS detection→packet-sync→raw-slot 未解，Host 無足夠內部觀測 | 此次 simulation 補上候選機制，並未回溯證明當時根因或解除 live qualification |

7/29 audit §7 曾以 RX8 timeout 推測異常「位於或早於 PSS detector/event gate」；此句保留為歷史判讀，**不再作為後續 campaign 的推論規則**。本次 fixture 已顯示 PSS 成立之後仍可因 packet_sync 成框失敗而沒有完整 slot。另依 source，RX8 是 slot-aligned **time-domain IQ**；舊 F01G 分析中的「frequency-grid」用語不沿用。

Source/path-impact 已核對如下。Split selection 在 SSB／packet_sync **下游**的 AXI switch；共用前段為 ADC/AGC→CFO correction→FILTER，FILTER 的 M00/M01 送 detector，M02/M03 送 packet_sync。

| RX split | Switch 與處理路徑 | 對 BW_LOW finding 的 source-level 適用範圍 |
| --- | --- | --- |
| RX8 | SSB output→switch S00/S01→M08/M09→combiner→raw export | 直接依賴同一 packet_sync；不是 pre-PSS free-running ADC capture |
| RX7.2x | SSB output→switch M00/M01→OFDM→switch S02/S03→M08/M09→combiner→grid export | 同一 packet_sync 後再做 CP/FFT/crop；繞過 CE/EQ/demapper/LDPC，未繞過同步／成框 |
| RX6 | SSB→OFDM→CE/EQ/PTRS→demapper→LDPC→switch S08/S09→M08/M09→combiner | 同一上游風險；不據此歸因 BW_HIGH intermittent CRC/BER 或 `STRICT_THIRD_ONLY` |

直接證據：[HELIX.tcl](../fpga/HELIX.tcl) lines 1181–1213、1246；[rx_driver.c](../arm_baremetal_app/rx_driver.c) lines 28–86；[SSB wrapper](../fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/SSB_TOP_v2_wrp.vhd) lines 324–425。Wrapper 將 `s02/s03_axis_tvalid` 直接接至 packet_sync，兩者同 fabric clock，入口沒有可把 sparse valid 轉成 continuous valid 的 FIFO／clock-enable adapter。

[FILTER repacker](../fpga/IP_REPO/5G_TESTBED/FILTER_DS_x8_v3_1.0/hdl/FILTER_DS_x8_v3_v1_0.vhd) lines 257–318 的 HBF CE 固定 1；每兩個 valid scalar samples 合成一個 SSR2 word。既有 [R0 trace](../research/helix_rx6_shadow_chain_20260904/runs/actual_matrix_003/cases/r0_rep1/trace/events.csv) 與 [R4-host trace](../research/helix_rx6_shadow_chain_20260904/runs/actual_matrix_003/cases/r4_host_rep1/trace/events.csv) 均核對到 HBF valid interval=4 clocks、repack/packet input interval=8 clocks、LOW detector interval=32 clocks；packet 入口因此是 **1 valid + 7 invalid clocks**，不是每 32 clocks。這是固定 pre-HBF continuous-input fixture 的 source/simulation cadence；deployed live 入口尚無 waveform receipt。

[packet_sync.vhd](../fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/packet_sync.vhd) lines 132–133 延遲 valid、178–200 在 trigger 後任何 invalid clock 落入 `else` 並 `lock <= '1'`。既有 [shadow report](../research/helix_rx6_shadow_chain_20260904/REPORT.md)、[summary](../research/helix_rx6_shadow_chain_20260904/runs/actual_matrix_003/analysis/summary.json)、[source manifest](../research/helix_rx6_shadow_chain_20260904/runs/actual_matrix_003/manifest/source_inputs_after.sha256) 與 [logs/artifact hashes](../research/helix_rx6_shadow_chain_20260904/runs/actual_matrix_003/manifest/output_files.sha256) 已核對，未重跑 simulation：6 lifecycles／12 fresh XSim processes lifecycle 內逐 byte 相同；raw PSS crossing=44844、accepted PSS=44867、CFO=68922／`0x7FC9A` 一致；全部只有 1 valid、1 sync、0 TLAST、0 complete frames。**Repeatability PASS 與 BW_LOW function PASS 是不同判定；此 fixture 的成框功能 FAIL。** 受測範圍是 actual vendor-IP leaves 加 steady-LOW glue，尚非完整 AXI wrappers／live RFDC／UDP chain。

Source 與 deployed-image 證據分開管理：

| Evidence level | 已核對 | 仍不能推論 |
| --- | --- | --- |
| Historical/current source | 7/29 RX8、7/30 F01G manifest 的 git commit 為 `6985cc0b270301fdb04e16ced30eca29d103911b`；其中 packet_sync、FILTER wrapper、SSB wrapper 與 current HEAD `4439a76…` 逐 byte 相同。packet_sync SHA=`ce33134917132e15c719d707612b186a10b93ff8dba95c8fafc90e85949cfe9c`；相關三檔 history 只有 initial import `95a1e24c` | repo source continuity 不是當時 image 的 build receipt |
| Golden archive topology | 已唯讀檢查既有 Vitis ZIP 中 `HELIX_directrf_platform/hw/HELIX_directrf.xsa`：SHA=`1ce399de…5c5b`；其中 bit SHA=`422217dd…78dc` 與 [golden inventory §3.3](../HELIX_PROJECT_CONSOLIDATION_AUDIT_20260903.md#33-vitis--firmware--golden-archive-inventory) 相符。`design_1.hwh` SHA=`5293bba4ca7d0c266ef7aa273cb066380e42ade12f55c4043dd3944bccabf31e`；FILTER Rev13→SSB Rev19→switch→OFDM Rev14，FILTER/SSB stream clocks 同為 245.76 MHz。Archived FreeRTOS/baremetal `rx_driver.c` 的 split routing 與 current 相同（全文僅換行格式不同） | XSA/HWH 沒有 packet_sync RTL body／source hash／build source snapshot；相同 IP revision 不能證明 FSM byte-exact 相同 |
| Historical deployed image | 7/29 corrected RX6/RX8、7/30 F01F/F01G manifests 的 `control.boot_image_sha256` 全空；F01F/F01G 有共用 boot-session assertion | 無法把歷史 live failure 直接綁到目前 golden 或受測 RTL |
| Current golden/deployment record | 本機 `sdimage/BOOT_directrf_with_pmufw.bin` SHA 仍為 `0da7ec42…2793c`；[9/3 A2 receipt](../results/hardware_validation_20260903/20260903_203912_A2_exact4900_bw_low_rx7_2x_txoff_preflight_rf4900_rxSPLIT7_2x_txSPLIT7_2x/A2_TX_OFF_RECEIPT.md) 是本機 hash + operator active-image assertion；數位 readback PASS、TX=0 | 不是 active SD runtime hash，也不是 packet_sync FSM／valid cadence 的板上量測；9/7 未重新連板 |

Vitis archive 路徑為 `/home/lab609/下載/HELIX_vitis_directrf_ws_noboot-20260819T214942Z-1-001.zip`，member prefix 為 `HELIX_vitis_directrf_ws_noboot/`。以上 metadata 直接從 archive 讀取，沒有解包覆寫工作環境。

20-byte datagram 的因果鏈仍缺證據：輸出還要經 [HELIX.tcl](../fpga/HELIX.tcl) lines 3031–3039 的 combiner→`rx_controlled_buffer`→stream-manager fragmentation→UDP；目前 shadow trace 止於 packet_sync，沒有這些 block 的 handshake/TLAST/length trace，也沒有 F01G payload 可與 BRAM word 比對。不得以長度巧合回推內部 valid 數。

### 5.2 packet_sync valid-gap 隔離 A/B 驗證

2026-09-07 已依本節原提案完成一次 R4-host 隔離 A/B（每臂一個獨立 XSim kernel，並非 candidate 的六-lifecycle qualification）：**唯一 RTL 變因是 packet_sync 在 `b0_validOut=0` 時保持 `lock`，不把合法空拍當作 frame abort**；輸出 valid/TLAST 在空拍仍為 0，reset、counter、RAM 地址、delay、PSS/CFO、fixed-point 與 pipeline 全部維持 control。只改 research copy，沒有修改 frozen production RTL。完整 [A/B report](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/REPORT.md)、[17 項 assertions / summary](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/runs/ab_002/analysis/summary.json) 與 [實際 kernel identity](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/runs/ab_002/receipts/kernel_process_identity.txt) 已保存。

- 共用已固定的 pre-HBF stimulus SHA=`d734945c298e948bb69a30e03031790405ff7aba6904a47000a64220bf5a0820`、R4-host reset sequence 與 1-in-8 cadence；兩臂使用同一份 inputs。既有短 fixture 總計僅 12,568 repack beats，少於名義 frame，不能用它宣稱 TLAST 修復。
- 兩臂共同在 target fixture 後追加 **131,072 個 valid-zero pre-HBF beats**（不是 invalid drain）；231,680-beat 完整 input SHA=`38c334273ebeb8f5177020a72729531ea7c511ba0e9b14c12723b2109a858555`。Dirty prelude 仍保留原 100,608 拍，以維持 R4 Host pulse／clock phase。首個 accepted PSS 前含該 event 的 25,177 行與舊 R4 相同，Host control trace 逐 byte 相同；延長不是兩臂間變因。
- **實測局部機制支持**：control 為 1 valid／1 sync／0 TLAST、無 complete frame；candidate 為 15,474 valid／1 sync／1 TLAST，只在最後 index 15473、cycle 168655 TLAST。兩臂 first valid=44871、第一拍相同；first interface divergence=44879，介面自168656到239873相同（不代表 internal counter/state convergence）。11 個 upstream event streams 全長 bit-exact 相同，accepted PSS=44867、CFO=68922／`7FC9A`。
- **RAM ordering PASS ≠ slot alignment PASS**：candidate 的 15,474 target beats 全部吻合未修改地址邏輯的獨立 reference、無地址跳拍／資料 mismatch，但 write-history 顯示 packet index 0–1032 為 1,033 拍 retained prelude、1033–4849 為 3,817 拍模型 startup zero、4850–15473 才是本次 target repack index 0–10623。不能把名義 frame 完成視為正確 slot/grid；本輪不調 delay、不疊加第二個修正。
- 17/17 assertions PASS 支持 local valid-gap handling 對成框的作用，**不證明** historical live root cause、golden FSM 相同、slot alignment／payload 解碼正確或 exact-4900 baseline 已成立。Restricted-sandbox launch failure `ab_001` 與成功執行的 `ab_002` 都保留；1,155 個 source/evidence hashes before/after 不變。Host P0／MP4 開發持續，live 路徑依既有 Campaign A 的 §8.1 判別，不因此自動凍結其他工作。

2026-09-07 已完成上述下一步：[固定 candidate／delay 的完整-slot alignment replay](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/REPORT.md)。保留 candidate SHA、delay=10447、slotLength=15472、R4 與原 dirty prelude，使用既有 SHA=`bf8bc8e0…f681a` full-slot pre-HBF fixture；未補 tail／IFS。獨立重建 TX reference 的 247,552 I/Q scalar components 全相同；51,479 packet words 的 RAM reference、47,583 target pre-FFT words 的 actual CP/FIFO source mapping 皆逐值通過，**但 alignment FAIL**：量得合成 FILTER phase=19 samples，名義 packet 起點相對 slot 為 −111 samples；actual frontend 的 symbol 1 仍在 ±200 CP-safe 範圍，symbols 2–14 超出 ±72，每個完整 short-CP symbol 的 FIFO 回填有 39 個名義 indices 落在前一 symbol。三個完整 14-symbol FFT-input groups 逐 word 相同，並不使錯誤 alignment 成為功能 PASS。

同一 fixture 的四個 PSS/CFO events 一致重複，但 packet 為 **51,479 valid／4 sync／0 TLAST**。前三個 PSS epochs 各 15,472 beats，下一個 PSS 優先重置原需 15,474 beats 的 counter；第四 epoch 為 finite-input 截短，兩者分開判讀。OFDM frontend 自行計數仍產生 46 個完整 + 1 個 partial symbols，證明 **packet TLAST、完整 pre-FFT symbol 數、正確 symbol alignment 是不同判定**。本輪未跑完整 FFT/grid/UDP，也未修改 production RTL；不能套用為 deployed golden／歷史 live 根因或 exact-4900 baseline 證明。

2026-09-08 已依授權完成 [delay-only 10447→10392 驗證](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/delay_10392/REPORT.md)：先用原 candidate＋actual vendor RAM 在 10447 重播既有完整-chain 邊界，全部 653,144 clocks／13 欄 trace 與原結果逐 byte 相同，才在另一個 XSim process 改 delay=10392；candidate／counter／fixture／R4 不變，HBF／PSS／CFO 沿用原 hash-linked records，沒有宣稱重跑。結果名義 phase **−111→−1**、42 個完整 short-CP symbols 的 **1638→0** 越界 indices；actual CP/FIFO 的 47,583 target FFT-input words 仍零 mismatch、FIFO error=0，46/46 完整 symbols 在名義 CP-safe 範圍內。此項為局部 alignment 改善的 intervention evidence，仍有 −1 sample residual，不等同完整 receiver／grid／decode PASS。

Packet 仍為 **51,479 valid／4 sync／0 TLAST**，所有 valid／sync／TLAST 時序與 10447 相同；counter/retrigger 問題沒有隨 delay 修復。`BW_LOW_PACKET_SYNC_SPARSE_VALID_OPEN` 維持 OPEN：受測 candidate／10392 fixture 的局部 CP boundary PASS，counter/TLAST、deployed-image／export 仍未閉合；原 10447 失敗與七月停用歷史保留。主線與 §8.1 bounded-campaign contract 不變，本輪未疊加 counter 修改，沒有重開 production RTL／BOOT／RF，也不將本結果升格為 exact-4900 baseline。

2026-09-08 後續 [frame-length／TLAST／TX-IFS audit](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/frame_contract_ifs/REPORT.md) 已確認：**15474 words 同時符合現有 packet counter 與 RX8 Host byte contract，均可追溯至 initial import；尚無證據可直接把它縮成 15472。** 固定 candidate／10392／全部 IQ-valid-reset，只在 packet 入口遮掉後三個 target PSS pulses，fresh XSim 即完成 **15474 valid／1 sync／1 TLAST（cycle 207087）**；actual CP/FIFO 的第一組 14 symbols／14336 words 與原 10392 對照逐 word、逐 cycle 相同。這是局部 retrigger 因果驗證，不是 live IFS 模擬或六-lifecycle qualification；原 upstream detector 四個 PSS/CFO records 沒有重算或改寫。

Fixture 的四個 slots 是無間隔 `repmat`，而 source `tx_ifs=0` 仍需 TX IDLE／pending trigger／FIFO 與 Host transfer 排程；**不得把 fixture 的連續 retrigger 當成已量得 live cadence**。SSB packet TLAST 還接 AGC `slot_finished`，但 OFDM 入口不讀 input TLAST，UDP fragmenter 依 transfer-size/MSS 自建 UDP TLAST；故無 packet TLAST 既不能忽略，也不能直接推導 no grid／no datagram。Production sparse-valid relock、actual TX/ADC cadence、switch/export/AGC 與 deployed-image 對應仍 OPEN，七月停用與 20-byte 的證據界線不變。下一個單一離線驗證是固定此 fixture／candidate／10392，接 actual OFDM FFT/crop 核對 **14×1740 complex samples／97440 bytes 與 output TLAST**；不是重新上板授權，主線與 §8.1 的 unavailable／fail-stop 規則不變。

2026-09-08 已完成上述 [actual OFDM FFT/crop→RX7.2x grid replay](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/REPORT.md)：固定同一 candidate／10392／single-PSS fixture 的 653144 clocks；未改 DUT 與唯讀觀測副本所有輸出逐 cycle 相同，pre-FFT trace 與前輪逐 byte 相同。**Target 14×1740 complex samples、97440 bytes、1 sync、1 TLAST PASS**；grid TLAST 在 word index12179／cycle209666，target FFT→slice→shift→crop→wrapper 逐 word 相符。Grid SHA=`c0a2f2fec16eb0f0db07a943f0bab9c47a338d914d31dd70abaa7da8935d35c0`；這是 offline serialized simulation grid，非 UDP capture／Host decode 或 deployed/live baseline。

另保留 **OFDM reset retained-valid OPEN**：dirty hard-reset 期間 shift/count valid 殘留，reset 剛拉高的 cycles100689、100690 仍有兩拍 crop/grid；release 後 shift/count 各殘留1/2拍，未再形成 grid。原 aggregate mapping=false 保留，target checks 與 reset 邊界分開記錄；未模擬 downstream reset/enable/buffer/CDC，不能把此兩拍等同實板輸出或歷史20-byte datagram。下一個低風險步驟是先核對 TX fixture/MAT reference，再對固定 simulation grid 作既有 Host receiver 離線 decode；本輪未執行，也未改 reset／counter／RTL／BOOT／RF。§8.1 的 live unavailable／transport／fail-stop 規則及主線 carrier/BW 不變。

2026-09-08已完成上述[固定grid的Host decode](../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/host_decode/runs/decode_002/receipt.json)：BW_LOW_2P4與exact-4900 MAT的Carrier/PDSCH/extension/trBlk相同；重編碼coded bits／PDSCH／grid及48720個TX int16全部相符。原grid SHA=`c0a2f2fe…35c0`不變，既有pinned decoder得到**CRC1/1 PASS、BER0/21504**。這是同一gap-hold candidate／10392／single-PSS counterfactual fixture，不是deployed BW_LOW或多session qualification；production sparse-valid與reset retained-valid仍OPEN。

同步完成[Campaign A準備](../research/exact4900_campaign_a_preparation/REPORT.md)：45個cases含22種mock sequence、10項ledger核心檢查通過；45次strace無network syscall。No-grid分析回`NOT_RUN_INPUT_INCOMPLETE`；將同一simulation grid放入新runner的原樣dry manifest，只驗證schema/decoder相容，B1仍false、metrics=`NO_VALID_METRICS`（無transport receipts），沒有補造live證據。新runner針對首個timeout／partial／錯fragment／counter failure停TX，不沿用generic loop中部分failure後`continue`的行為。Spec明列SDK constructor最多5次pre-TX initPlatform、failed receive會清partial payload，這兩項不是本輪已修復的問題。此準備結果不解除§8.1風險，不重開RTL，不改carrier/BW。

## 6. Threshold policy 已批准固定值

以下 deliberately strict engineering guard 已由 project owner 批准，但仍不是 4.9 GHz calibration。Canonical version 是 [`exact4900_bw_low_rx7_2x_b1_thresholds_APPROVED_v1.json`](../experiments/b1_policies/exact4900_bw_low_rx7_2x_b1_thresholds_APPROVED_v1.json)；SHA-256 `ff9ec9f550141e6feeca3eae48e3c68ddd26c438de399845c0b5d3c805dc6ddf`。歷史 [`proposal v2`](../results/host_validation_20260903/b1_preapproval_host_closure_v1/b1_threshold_policy_PROPOSED_v2.json) 保留不動，不得當作approved policy：

| Binding metric | Approved gate |
| --- | ---: |
| Equalized DM-RS normalized correlation | 每個 DM-RS symbol ≥ 0.95 |
| Packet QPSK RMS EVM | ≤ 30% |
| Per-symbol QPSK RMS EVM | 每個 data symbol ≤ 40% |
| Symbols 10–13 raw mean power ratio | ≥ 0.85 |
| Symbols 10–13 raw per-symbol power ratio | 每個 ≥ 0.75 |
| Exact int16 saturation count | 0 |

Raw unequalized DM-RS correlation與DMRS-interpolated CFR保持 nonbinding；known-grid reference-aided CFR只作 supportive evidence。

2.4 GHz歷史資料曾出現 equalized DM-RS最低約0.773、packet EVM最高約43.38%，同時仍能CRC PASS。上述提案刻意區分「可解碼」與「品質穩定」，不是把2.4 GHz percentile冒充4.9 GHz calibration。任何調整必須在B1前完成；不得看到B1結果後回改門檻追求PASS。

## 7. Campaign A NON-EXECUTABLE command template

下列命令已執行過一次，**僅供追溯，不得重跑**。真正[Campaign A approval](../research/exact4900_campaign_a_preparation/LIVE_APPROVAL.json)在cold-boot確認及actual route核對後簽發，SHA=`48289e3cbee11f6b2386f405fd0fcd978141ec02f2027f7a9ce8d0f8a64d6969`；[執行ledger](../results/operator_campaigns/exact4900_campaign_a_v1/budget.jsonl)已terminal `STOP_FAILED`。為相容frozen Host policy，receipt kind保留`HELIX_B1_LIVE_APPROVAL_V1`；一份receipt涵蓋整個Campaign A，不是per-command/per-run token。[Spec](../research/exact4900_campaign_a_preparation/builds/build_003/campaign_a_spec.json) SHA=`73dbf9f2…1334`、runner SHA=`9ed2f9cd…91ca`不變；[歷史未簽發template](../research/exact4900_campaign_a_preparation/APPROVAL_TEMPLATE_UNISSUED.json)仍保留false。真正receipt保持原樣作歷史批准證據，不將其`live_authorization=true`解讀為可再用一次。

```text
# ALREADY EXECUTED ONCE — TERMINAL FAILURE, NO RETRY
# research/exact4900_campaign_a_preparation/builds/build_003/campaign_a \
#   --execute-approved 48289e3cbee11f6b2386f405fd0fcd978141ec02f2027f7a9ce8d0f8a64d6969
# Receipt preserved at research/exact4900_campaign_a_preparation/LIVE_APPROVAL.json
# Current stop: FIRST_MEASURED_TIMEOUT_NO_DATA; LIVE_PROCESS_BUDGET_CONSUMED.
```

現有 `directrf-2p4-attenuation-programming-v1` protocol只接受2.4 GHz/RX6 contract，不得套用到此B1。

## 8. Campaign A 執行、驗收與停止規則

Campaign A一次批准的live sequence只允許：

```text
1 priming waveform while RX disabled
+ 5 measured waveforms
= maximum 6 TX triggers
```

- Campaign A只有這一個live process；PASS、FAIL、timeout、partial capture或例外都停止後續TX，不得把重啟process包裝成同campaign內的analysis step。既有capture的offline decode、analysis、evidence collection與final PASS／FAIL report仍依原批准完成，不重新請示。
- Campaign批准後，執行preflight、既有runner、預定packet數、capture、decoder／analyzer、NIC／socket counters、metrics、evidence bundle與final report都不再逐項請示。
- HELIX映像不回ICMP；不得把ping timeout判為失敗。Live前reachability只依預定NIC/route、L2 neighbor/ARP及runner control-channel結果判斷並留receipt。
- 不調 attenuation、不改 timing、不 rearm、不換 profile 後追跑到成功。
- 保存完整 result directory、executed command、manifest、raw grids、transport receipts與錯誤。
- 若需project owner手動開關板子或確認既定SMA路徑，只提出physical-action checkpoint；完成後仍在Campaign A固定範圍內即可繼續，不視為重新授權。
- 第二次live run不在Campaign A範圍內；必須先offline分類並取得新的或明確修訂的bounded campaign批准。

只有全部成立才可標為 B1 strict PASS：

- 5/5 measured grids，每個正好97,440 bytes；
- 每個正好12 fragments：`11 × 8192 + 7328`；
- stale-queue preflight PASS；無可偵測的truncation、unexpected source、duplicate、socket overflow、NIC drop/error或transport desynchronization；
- 5/5 TB CRC PASS且BER=0；
- predeclared equalized DM-RS、EVM與symbols 10–13 tail gates全部PASS；
- saturation count=0；
- BOOT、runner、profile、SSB、TX、MAT、canonical analyzer、metrics analyzer與threshold policy provenance完整；
- A2 RFDC、PL、physical path與attenuation receipt一致。

B1 PASS只代表 candidate smoke PASS。三個獨立cold-boot/session各`1+5`全部strict PASS後，才可升格為canonical exact-4900 baseline並開始live P0／short-MP4 integration。`3 sessions × 20 measured`用於formal reproducibility claim；`5×20`為選配。

### 8.1 Campaign A 的 BW_LOW 成框風險判別

此節補入既有 Campaign A 的 evidence／stop contract，不另建 campaign、gate 或 wrapper。下一次 live 前，versioned campaign spec／run note 必須引用 §5.1 的 `BW_LOW_PACKET_SYNC_SPARSE_VALID_OPEN`，固定本節判讀、可用觀測、輸出大小與停止位置；風險可在 bounded smoke 中受測，不要求先把未知根因宣稱閉合。RF/PHY 維持 exact 4.900 GHz、BW_LOW、SCS 30 kHz、n145、QPSK、490/1024、TX7.2x→RX7.2x；接線／衰減沿用已接受的 owner attestation，未變更時不重問。

每個 measured attempt 應在既有 evidence bundle 分開記錄下列五層；只有取得對應證據才填 PASS/FAIL，內部不可觀察事件填 `unavailable`：

| Layer | 可取得證據與判準 | 證據不足時的記法 |
| --- | --- | --- |
| PSS detection | 若已預先驗證且列入 campaign 的 event/metadata capture 可提供值，保存其來源與 timing；目前 B1 未建立此觀測 | `pss_event=unavailable`；RFDC/PL readback 或 timeout 都不能推導 crossing count／是否找到 PSS |
| packet_sync 成框 | 內部 valid/sync/TLAST/frame count 需可信 runtime probe；現有 XSim 結果只屬 simulation evidence | `packet_sync_runtime=unavailable`；不能把 12/12 repeatability、Host tests 或短 datagram 當 framing PASS |
| 完整 slot/grid 匯出 | 當次 RX7.2x 目標為 1740×14 complex int16 grid，即 97,440 bytes；檢查實際檔案大小、SHA、grid shape/content。完整 grid 支持共用鏈可供資料，但不是直接量得 PSS/packet_sync 內部事件 | 缺 grid 時 `complete_grid=false`、`export_failure_stage=undetermined`；本 split 的 raw RX8 slot 為 `unavailable` |
| Transport completeness | 每個 grid 正好 12 datagrams=`11×8192+7328`，保存 source/length/order/timestamps、stale queue、truncation/desync、可偵測 duplicate、socket/NIC counters，沿用既有 freshness limitation | 區分 before-first-datagram timeout、partial transfer、unexpected size；沒有資料不等於已證明 Host/NIC 故障 |
| Host decode | 僅對完整、hash-linked grid 跑 pinned analyzer；每包 CRC/BER、DM-RS/EVM、symbols 10–13 tail 與既有 threshold | 缺完整 grid 時 `decode=not_run_input_incomplete`，BER 記 unavailable，不補零、不硬湊 frame |

1 priming 在 RX disabled 下執行，不要求它匯出 grid；5 measured 的上限維持原定值，全部成功時共 **487,200 bytes／60 data datagrams**。第一個 measured grid 是本次對 affected mainline 的最早外部判別點，不額外增加 TX。若它無資料、不完整或錯尺寸，立即依既有 fail-stop 停後續 TX，保留 transport／control／NIC evidence及可取得的失敗原始資料，不把 partial bytes 命名成合法 `Packet_N.bin`；內部原因維持 `undetermined`。RX8 的 **123,792 bytes／16 datagrams=`15×8192+912`** 只作 route-impact 對照；未納入既有 campaign bounds 時不可在失敗後自行切 RX8 或追加一次 TX。

完整 97,440-byte grid 只通過 export/transport 部分；CRC/BER或品質失敗仍按下節離線分流。全部 5/5 及既有 strict criteria 通過才是 candidate smoke PASS，不能由一次完整輸出解除跨 session qualification。若 golden 上實際有完整 BW_LOW grids，而 current-source simulation 成框 FAIL，保留這項差異並回查 image/source、wrapper/valid cadence 與 stimulus equivalence；不挑掉其中一方證據。未取得 metadata 時保持 unavailable，不臨時加 sidecar、改 RX pre-arm order 或換 BOOT；F01H 的 ACK timeout 歷史亦不支持把 pre-arm 當既成 remedy。

Post-run metrics只在Host端、以新output directory執行：

```text
matlab -batch "cd('/home/lab609/HELIX_Project_My_Develope'); addpath('matlab'); analyze_rx7_2x_b1_metrics_v2('<B1_RESULT_DIR>', 'OutputDir', '<NEW_EMPTY_METRICS_DIR>', 'ThresholdPolicy', 'experiments/b1_policies/exact4900_bw_low_rx7_2x_b1_thresholds_APPROVED_v1.json');"
```

Metrics多檔輸出不是transactional atomic；若offline分析中斷，保留partial output並換新目錄重做分析，不必重做live capture。

### Freshness claim limitation

Queue preflight、bound drain、source endpoint、monotonic timestamps、socket overflow及NIC counters可降低並揭露已知stale/desync風險；但對未帶tag且byte-identical的payload，Host receipt不能電子證明它絕不可能來自舊資料。因此目前可宣稱：

```text
No stale condition was reported by the available transport receipts.
```

不可宣稱：

```text
Byte-identical stale payload was electronically impossible.
```

若advisor要求cryptographic freshness，須在B1前另行設計並Host驗證每packet nonce／sequence observability；本輪不擴增該功能。

### PASS / FAIL 分流

- Transport失敗：保存可取得的capture／transport evidence，依 §8.1 分清 upstream slot/grid 未產生與 transport 損失的證據；PSS／packet_sync runtime 若不可見就記 unavailable，不能只歸因Host/NIC/socket；不重發。
- Transport完整但DM-RS/EVM/tail失敗：進RF/sync/channel/grid offline分析；不臨時改衰減。
- CRC/BER失敗：以保存grid和pinned analyzer重播；不自動開Vivado。
- Evidence符合RX6/shared-FPGA substantive reopen trigger：另開bounded FPGA debug cycle。
- PASS：停止，另提B2a三個cold-session執行申請。

## 9. 十二週 MP4 主線

| 週次 | Exit-oriented work |
| --- | --- |
| W1–W2 | A1 Host contract與P0 adapter完成；decoded-TB export receipt持續Host-only平行開發 |
| W3 | A2 TX-off technical readback已完成；B1 preapproval Host packet與conditional link-budget screen完成 |
| W4 | 批准threshold並完成versioned Host gates；Campaign A完整範圍一次批准後完成preflight、B1 `1+5`與Host分析，過程中不逐步請示，PASS或FAIL都依stop rule結束 |
| W5 | B1 PASS後完成三個獨立cold-session `1+5`；Host P0持續平行開發 |
| W6 | live P0 arbitrary bytes、multi-block、duplicate/missing/out-of-order acceptance |
| W7–W9 | short MP4分塊傳輸、deterministic reassembly、original/recovered SHA-256一致 |
| W10 | `ffprobe`、playback、失敗恢復與demo automation |
| W11 | demo rehearsal與evidence bundle；時間允許才做`3×20` formal qualification |
| W12 | advisor demo緩衝、文件、重現腳本；MP4完成後才啟動sensing PoC |

若B1失敗，Host-only P0／MP4 emulator與reassembly工作繼續，不讓單次硬體問題凍結三個月主線。

## 10. FPGA debug 保留但受控

```text
Track = DORMANT_REOPENABLE
Current authorization = NONE
```

這不是永久禁止FPGA修改。進入RTL／Vivado仍是必須重新詢問的scope change；若project owner批准一個versioned bounded FPGA-debug campaign，可連續完成其中明列的Host simulation、source edit、build與evidence步驟，不需逐command請示。每個cycle預設最多5個工作天、一個primary hypothesis、一個independent variable、simulation-first、最多2次Vivado 2022.2 full implementation、最多1個timing-accepted candidate BOOT；未列入該campaign的packaging、deployment、board check或live TX仍不得推定獲准。

任何 candidate 在package前必須通過：setup `WNS ≥ 0 / TNS = 0`、hold `WHS ≥ 0 / THS = 0`、零未說明 unconstrained path，以及DRC/CDC/methodology review。Golden BOOT不可覆寫；所有pass/fail、燒錄與rollback歷史同等保存。完整contract見 [`RX6 defect record`](HELIX_RX6_NONDET_001_DEFECT_RECORD.md)。

## 11. 下一個 authority boundary

**Current override：** 原次之後owner新批准的接線修正後RETEST_01亦已完成，首筆no-data即停，共2次TX；[完整報告](../results/operator_campaigns/exact4900_campaign_a_retest_01/REPORT.md)。不得在這次新批准下自動追加TX或重跑；已保存資料的offline分析／report完成。原次接線受干擾的分類與本次owner-confirmed修正條件分開，不把原次當作另一個正確接線failure。下述先前單一offline驗證仍僅是提案；本輪未執行。

**最新停點（2026-09-08，以下兩段為較早的同日歷史）：** Campaign A已完成owner-confirmed冷開機、runtime preflight、唯一一次live process及離線收尾；首個measured為0 bytes／0 datagrams、`timeout_no_data`，TX attempts=2，其餘4筆未送。現有receipt／ledger已消耗，不可重試。完整結果見[Campaign A報告](../results/operator_campaigns/exact4900_campaign_a_v1/REPORT.md)。下一個建議是沿用既有unmasked-PSS packet trace，固定candidate／10392，僅補actual FFT/crop端對照，判別retrigger／packet TLAST缺失是否仍可產生完整grid；已有packet/pre-FFT結果不重做。這是offline提案，不是本次live根因結論或新硬體授權。Golden lineage／actual live ADC cadence仍unproven；任何下一次live或RTL/BOOT變更須另行固定bounded campaign。Exact4.900 GHz／BW_LOW主線保持，Host-only P0／MP4不凍結。

2026-09-08更新停點：**已完成固定simulation grid的Host decode與隔離Campaign A runner/spec/admission/ledger/Host tests，停在板子上電驗證前。** 歷史A2、owner-attested 20 dB/DC–8 GHz/50-ohm路徑、approved policy及pinned B1 Host artifacts沿用不變，不再重問未變動的接線／attenuator。真正Campaign A approval仍未簽發，沒有current board readback或exact-4900 live capture；mock、simulation與schema acceptance negative test不替代這些證據。下一個hardware步驟需完整Campaign A一次批准後的physical checkpoint及runtime preflight，而非逐stage/run/analysis批准。TX、RTL/BOOT變更與cleanup都不在本次準備授權內。

同日後續狀態：**固定Campaign A已審閱並取得一次性owner批准，現在只等待physical cold-boot checkpoint。** 同一批准涵蓋runtime preflight、最多1 priming＋5 measured、capture、offline analysis及report；首個不完整grid停後續TX，無重試，已保存資料仍可離線分析。當下Host `enp2s0`無link，saved profile有192.168.5.1/24、MTU9000但尚未active；在新session確認及actual route核對前不連板、不啟動live process。RTL/BOOT／carrier/BW/split／attenuation變更仍不在批准範圍。
