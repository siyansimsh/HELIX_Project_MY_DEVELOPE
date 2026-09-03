# HELIX Priority 0 / A0 / A1 交付摘要與 B1 runbook — 2026-09-03

> Overall status：`HOLD_BEFORE_LIVE_B1 / THRESHOLDS_AND_HOST_GATE_COMPLETE`  
> A2：`TECHNICAL_TX_OFF_PASS / OWNER_ATTESTED_ENGINEERING_SAFETY_PASS`  
> B1：`PASS_HOST_ONLY_B1_READY / LIVE_NOT_AUTHORIZED / NOT_RUN`  
> Authorization model：`ONE_VERSIONED_BOUNDED_CAMPAIGN / CURRENT_APPROVED_LIVE_CAMPAIGN=NONE`  
> 除 2026-09-03 已批准並完成的一次 A2 TX-off preflight 外，本文件不構成其他 RFSoC 操作、RF 發射、FPGA 修改、Vivado build、BOOT 產生、SD 部署或 cleanup 授權。

## 1. 本輪停點與 claim boundary

Priority 0、A0、A1 與唯一一次 A2 TX-off preflight 已完成。Project owner 其後明確批准 threshold 與 B1 Host-only gate 實作；該 Host gate 已完成並停止在 live B1 前。Threshold/Host readiness 不是 live-RF 授權。後續授權粒度已更新為「一次批准一個versioned bounded campaign」；本次規則更新本身沒有批准任何live campaign。

本輪沒有：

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
6. **尚未授權：** 建立可實際 acquisition 的 exact-4900 live runner 與 bounded-campaign authorization ledger。本輪的 [`V2 Host gate`](../results/host_validation_20260903/b1_host_gate_implementation_v2/HOST_GATE_IMPLEMENTATION_SUMMARY.md) 沒有任何連板或 TX 能力；未來 Campaign A receipt 必須在任何 hardware constructor 前 fail closed 驗證，且 machine gate 必須同時要求 `authorization_model=HELIX_BOUNDED_CAMPAIGN_V1`、固定campaign ID／version／bounds、`implementation_version=2`、canonical `trust_anchor`、hard-pin V2 receipt `96e23081…2685` 與 runner `8c38be47…e4d`，並以negative test明確拒絕V1。現有 MATLAB相容解析不可單獨擔任live authority gate。`rf.exact_4900_rf_evidence` 只能由 runtime execution state 推導。
7. Canonical analyzer → decoded 2,688-byte TB + hash-linked receipt export hook不是B1 smoke的前置阻塞；它是B1之後進live P0的gate，可立即平行做Host-only開發。
8. **當前停點：** A2、threshold、B1 Host profile/gate/metrics review 已完成。Project owner仍需在live-capable runner與Campaign A receipt／manifest完成唯讀審查後，對完整Campaign A明確批准一次。批准後不再針對preflight、command、packet、capture或analysis重複請示。A2、Host gate與本次policy update都不自動包含Campaign A live authority。

不得用 `--allow-unverified-rfdc` 繞過 readback。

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

下列內容目前**不可執行**：A2、approved threshold policy與純Host gate已完成，但尚不存在經審核的live-capable acquisition runner、bounded Campaign A authorization ledger或`HELIX_B1_LIVE_APPROVAL_V1` receipt。為相容frozen Host policy，receipt kind名稱暫時保留；其語意必須是涵蓋整個Campaign A的`BOUNDED_CAMPAIGN`，不是per-command或per-run token。每行保持註解以防誤貼執行。

```text
# DO NOT RUN — NOT AUTHORIZED
# <AUTHORIZED_EXACT4900_B1_RUNNER> \
#   --mode loopback \
#   --name B1_exact4900_bw_low_rx7_2x_<UNIQUE_RUN_ID> \
#   --ip 192.168.5.128 \
#   --network-interface <RFSoC_ROUTE_NIC> \
#   --rf-profile 4p9-hfb-4to5 \
#   --rf-path-confirmed \
#   --rf-environment conducted \
#   --attenuation-db 20 \
#   --attenuator-id lab609_fixed_20dB_dc8GHz_50ohm_reused_owner_attested \
#   --bandwidth low \
#   --rx-split 7.2x \
#   --tx-split 7.2x \
#   --mod QPSK \
#   --n-re 145 \
#   --code-rate 490/1024 \
#   --warmup-packets 1 \
#   --packets 5 \
#   --inter-packet-us 100 \
#   --expected-rx-bytes 97440 \
#   --udp-mss 8192 \
#   --require-all-packets \
#   --rfdc-program-passes 1 \
#   --rfdc-settle-ms 100 \
#   --waveform-profile experiments/waveform_profiles/4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x_b1_v1.json \
#   --waveform-profile-sha256 bd07043a3e1a75d01dbc0451f7169ff31c4f2dbf5b1393720a6d9f347c903f5d \
#   --boot-image-sha256 0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c \
#   --runner-sha256 <AUTHORIZED_RUNNER_SHA256> \
#   --ssb-sha256 2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175 \
#   --tx-sha256 fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c \
#   --mat-reference-sha256 1c8d4efc12c51062ea94f7ceb9ba7ceee32eb0914c479ad931f41d43a1d65336 \
#   --post-decoder-sha256 69e6a067c6d988cd1de6b4b1a27f8d08ddf1210160ccec742fdc7801fba1eb1d \
#   --decoder-self-test-sha256 1760499412afdd2875771da519798c4322968802eef9ab53e15505852475d31f \
#   --b1-threshold-policy-sha256 ff9ec9f550141e6feeca3eae48e3c68ddd26c438de399845c0b5d3c805dc6ddf \
#   --b1-host-gate-receipt-sha256 96e23081909af8fee5a6ffb759ee2e4a7d9b2cd0bba5000e79d4fbbb83fe2685 \
#   --b1-live-approval-receipt <APPROVED_BOUNDED_CAMPAIGN_A_RECEIPT> \
#   --b1-live-approval-receipt-sha256 <APPROVED_CAMPAIGN_A_RECEIPT_SHA256> \
#   --fresh-boot-confirmed \
#   --boot-session-id <B1_UNIQUE_COLD_BOOT_SESSION_ID> \
#   --replicate-id B1_SMOKE_R1 \
#   --sequence-position 1 \
#   --run-note <PREDECLARED_B1_NOTE> \
#   --result-root <NEW_EMPTY_B1_RESULT_ROOT>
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

- Transport失敗：保存capture，進Host/NIC/socket offline triage；不重發。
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

本輪到此停止。A2 technical TX-off、owner-attested 20 dB/DC-8 GHz/50-ohm engineering safety screen、approved threshold policy、versioned B1 Host profile、純Host gate與metrics/acceptance analyzer v2皆已完成；不再要求attenuator照片或重複確認。本輪沒有建立live-capable runner、bounded Campaign A approval receipt或實際exact-4900 capture。Live path實作時仍須加入V2-only receipt/runner machine gate與V1 rejection test。Campaign A、TX、Vivado/RTL/BOOT與cleanup均未獲授權；下一次真正的live authority request應是完整`A. Exact-4900 Conducted Smoke Campaign`的一個campaign-level批准，而不是多個stage／run／analysis批准。
