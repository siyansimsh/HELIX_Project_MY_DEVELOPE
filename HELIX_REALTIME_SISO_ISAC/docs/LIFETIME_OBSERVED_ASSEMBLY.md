# 完整 lifetime assembly 的 HWE gate 與模型時序

後續 [同次Transaction observed control](TRANSACTION_OBSERVED_CONTROL.md)已以fresh HRC、actual HRE與actual AXM完成HDS/HWE/MAC閉環，取代本文件當時的保存request/AXM回應。本文件保留wrapper／時序階段原始範圍；正式PS decode／MMIO/IRQ／韌體與physical仍待完成。

`legacy_lifetime_observed_assembly.sv` 已從外層接入 HWE CSR。此處完整 assembly 指既有 legacy RX／ARP/IP/UDP／stream manager／返程／原 TX-RX MAC 與三時脈 reset fence；FFT/DSP、CPU、PHY 與韌體整合仍屬後續工作。完整 exact4.900GHz/30kHz continuous RF video／camera-phone／相干感測目標維持 ACTIVE。

原 `legacy_lifetime_cdc_assembly` 與原 core bytes 保持。HWE 使用 UDP clock，直接核對 raw HRT offer；permit 同時 gate VALID 與外部 READY，tap 以 core 實際 READY 計數。CSR 的 idle 條件包含 UDP local reset 已釋放與 lifetime valid。三個 raw reset 的任一 assertion 都會保留 HWE warm-reset fault；既有 lifetime fence 負責各 domain handoff 的中止。

`event_attach_ready` 表示 core lane／clock-release readiness；完整 CSR phase／nonce attestation 仍由 `hds_attach_hwe` 執行。此訊號尚未映射到實體 PS 位址。HWE 自身故障阻擋 HRT，不新增全域 RF_STOP 或停止其他 legacy traffic 的承諾。

## 同次 full-wrapper 驗證

[lifetime_observed_001](../results/lifetime_observed_001/RECEIPT.json) 使用目前 C binary 與 A53 artifacts，逐一核對 compiled C/header inputs 未變，沒有重編或重跑舊 15 個 C 案例與舊 CSR units。新鮮 RTL 使用完整 assembly，沒有 fixture MAC admission gate；file IPC 仍會暫停 model clocks。

| Case | 新觀察 | 結果 |
|---|---|---|
| 0 | 64-byte PS 經原 RX/MAC/router/legacy 路徑實收；一個 PS 回覆與一個 HRT 送出 | 2 FCS；MAC event 先於 fake DMA IOC，HCT/TX 退休後 ACK，healthy1。 |
| 1 | HRT 實際握手 3 words 後，全停鐘期間 pulse UDP reset | nonce777／retired0／tap3 保留，cause1；沒有 HRT wire frame 或 fake IOC，pending failed 一次。 |
| 2 | 同上，但 pulse RX reset | cause2；同樣不重新 arm／收養交易。 |
| 3 | 同上，但 pulse RF reset | cause4；同樣不產生健康完成。 |
| 4 | BEGIN 前已存在 raw offer | BEGIN 拒絕；0 TX cache prepare/start／0 DMA beats／0 wire frame。 |
| 5 | 一個 HRT 已完成／退休／ACK 後，在全停鐘期間 pulse RF reset | 既有 healthy1 不回滾；nonce777／retired1 保留，服務 fault。idle fault 由明確 `hwe_ready` probe→`hds_stop` 交付，尚非 IRQ。 |

合計 3 個完整 wire/FCS frames、2 個故障前的成功事件、4 個完成前故障案例與1個退休後故障案例。24 次 immutable packet readback 都早於 TX hooks；兩筆正常交易都實際先等到 MAC event，再提供 fake IOC，ACK 時 HCT pending0、TX idle、healthy count 尚0。

RX DMA/cache 是 fakes；HDS 的 control request 與 AXM target responses 是保存重播，尚未把本次 full assembly 的實際 HRE 接進 HDS。HDS/HWE 共用 model-time hook；XSim 三時脈為6.4／8.2／10ns，不授予實體共同時鐘、25ms、vendor reset 最小週期或 RF_STOP 資格。

## 新 OOC 與 scoped model timing

[OOC 保存資料的修正分析](../results/lifetime_observed_validation_001/SYNTHESIS_CORRECTED_QA.json)對應本次新 assembly：14,650 CLB LUTs、16,227 FF、26 BRAM tiles、DSP0、blackbox0。模型 clocks 為 UDP6.4／RX6.4／RF4.069ns，與 XSim profile 分開記錄。

Raw 44 個負 slack 接點，按欄位及新增 `core/` 階層核對，與先前 raw 接點集合完全相同。只將既有來源核對過的 scoped policy 重定位到新階層；仍檢查 INIT／ASYNC_REG／direct arcs／clock，沒有 blanket clock groups、CDC waiver 或 HWE path exceptions。

[修正後的 timing QA](../results/lifetime_observed_validation_001/TIMING_CORRECTED_QA.json)：44→0 failing endpoints，WNS **+1.292ns**；36 Gray bits bounded、105 receiving-stage paths 保持計時、4個跨域 CLR pins 的精確 cuts、2個同 UDP reset paths 保持計時。Cell properties 與 logical EDIF 前後相同，EDIF 只排除 creation timestamp 比較。

另一次唯讀開啟本次新 reviewed model DCP，取得[套用 policy 後的 HWE 查詢](../results/lifetime_observed_event_query_001/EVENT_QUERY_QA.json)：input100／output100／permit fanout100，共300條同 UDP clock 的正 slack 路徑。三組最差分別+1.502／+2.922／+2.786ns。沒有重做 synthesis 或重套 policy，也沒有開啟原 P3 DCP。

CDC 為29 warnings、0 critical；KEEP 屬性 critical warning仍未解。IO delay、physical clock/reset binding、PNR 與整板資格尚未取得，這裡的正 slack 限 scoped model。

兩份原 outer FAILED 收據均保留：第一次後處理讀錯報表目錄，第二次呼叫的既有 Tcl 寫出 reviewed DCP 後直接 exit，導致附加報表未執行。兩次 Vivado 都 return0。修正未來 method 並分析既有輸出；第二項所需的新增 event/permit 報表由上述獨立唯讀 query補齊。不能將這兩份原失敗收據改成 PASS，亦不能把它們歸類為授權不足或 RTL synthesis FAIL。

## 恢復與下一步

[Host110](../results/HOST_NETWORK_TESTS_110.json) 715/715 PASS，677 source pins 前後相同。恢復優先讀 [CURRENT_STATUS](CURRENT_STATUS.md)，追查時再讀[實驗索引](EXPERIMENT_INDEX.md)。

接續把同次 actual HRE output 接入 RX owner/HDS，將 AXM 保存回應換成同次實際 RTL backend；再完成 AXM/HWE MMIO decode／peer／deferred IRQ（含 idle fault 交付）、data-abort／stalled-MMIO 與 startup/main/linker。Production12TB 長時容量、Host end-to-end25ms、current BOOT/session 以及 continuous RF/video/sensing仍待驗收。新板卡／部署／RF／接線須當次明確授權。
