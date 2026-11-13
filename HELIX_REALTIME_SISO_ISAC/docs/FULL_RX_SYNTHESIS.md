# 完整 FFT→RXS1→Ethernet OOC mapping 與限定 CDC review

現版 `full_rx_synth_004/FULL_RX_SYNTH_RECEIPT.json` 為 `RESOURCE_PASS_CDC_REVIEW_REQUIRED`；對同一份 DCP 的 `full_rx_cdc_review_003/FULL_RX_DCP_REVIEW.json` 為 `CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED`。摘要為 `full_rx_synth_validation_001/RESOURCE_REVIEW_002.json`。這是 isolated mapped design／model clocks 的證據，沒有新 RTL simulation、FFT acquisition、CRC、RF、BOOT 或板卡命令。

## 實際 synthesis 範圍

`scripts/synth-full-rx-path` 重用已 pin 的81份 reference VHDL FFT／wrapper、被動 RX72 tap、RXR1/RXS1、兩 bank producer、frame CDC 及 UDP/IP/Ethernet engines。輸出仍只是 Ethernet AXIS，沒有 MAC FCS／ARP／PHY／RFDC／ADC 或現場 register backend。

兩份原 XCI 為唯讀來源。工作副本先把 `gen_directory` 限制為 `.`，再 `import_ip`；於 import、upgrade、synthesis target generation 前後確認實際 imported IP output directory 都在 fresh result root。原 `rx72_vendor_fifos_002` 只有 simulation targets，本輪另生成 synthesis targets，沒有拿 simulation wrapper 代替完整映射。

FIFO parameters 仍為32-bit、256／2048 depth、FWFT。Project 明確選用單一 `XPM_CDC` library；原 vendor source 與 archive 都有 SHA，沒有再以 `read_verilog` 重複定義同一批 XPM modules。`generate_synth_checkpoint=false` 只套在兩個 imported XCI，讓 IP 邏輯納入完整 OOC，而非留下黑盒。

| 完整 top 的 mapped resource | 數量 |
|---|---:|
| Total LUTs | 13225 |
| Logic LUTs／LUTRAM／SRL | 11980／1192／53 |
| Registers | 28890 |
| RAMB36／RAMB18 | 59／12，合計65 BRAM tiles |
| DSP | 36 |
| Black boxes | 0 |
| INIT0 FDPE custom event flops | 8（原 component6＋Ethernet2） |

總 FDPE 另含 FIFO reset 與 FFT FSM 的 INIT1；不能把全部 FDPE 都叫 lifetime event flops。此表只是資源與 reset-event mapping，不代表板上初始化或停止已合格。

## 重用同一 DCP，檢查真正的 bus counts

`synth-rxr1-control --review-full-receipt <receipt>` 核對成功收據及 DCP SHA，保存同 bytes 的 `INPUT.dcp`，另寫 reviewed DCP。Review 不重新 synthesis，也不生成新 IP。前後48125筆 cell／type／INIT inventory 經token化、單空白串接與排序後的 SHA 都是 `b017324191d927048e3b75a81a514d6c654cc4a548eed6404f250bd4c4d56e17`，沒有把 constraint review 當成另一份邏輯修補。

Full wrapper 固定 UNKNOWN metadata 為0後，RF／UDP snapshot source FF 被最佳化，不能沿用 component 的1024／1024假設：

| Bounded group | Source／destination FF | Budget ns | 實際 effective requirement ns |
|---|---:|---:|---:|
| Gray return | 12／12 | 4.069010416 | 4.069 |
| Frame commit pointer | 12／12 | 4.069010416 | 4.069 |
| Command bundle | 200／200 | 4.069010416 | 4.069 |
| RF snapshot | 621／1024 | 4.069010416 | 4.069 |
| UDP snapshot | 1002／1024 | 6.4 | 6.400 |

可重用 `rxr1_cdc_ooc.tcl` 保留原 component 的 scope／counts defaults；full review 明確指定 `receiver/` 及上述 source counts。每次都 assert exact count，並要求 `get_timing_paths` 回傳有效、未被覆蓋的 max-delay requirement，缺失時 fail closed。

先保存 imported exceptions，再 `reset_timing`，重新建立 model clocks，移除 blanket clock groups。最後只有15條限定 launch→first-receiving-stage single-bit exceptions，33個 FIFO receiving FF attributes，另核對原本已標 ASYNC_REG 的2個 egress receiving FF，合計35。第二級同步路徑繼續 timing；五組 buses 有 max-delay／bus-skew，沒有 clock-group blanket exception。

CDC 為 Critical0、CDC-3 Info15、CDC-6 Warning1、CDC-15 Warning12。`report_cdc` 此處未逐列列出 XPM bundled payload bits，不能由12個warnings推定只有12個crossing bits；三組 XPM bundles 的獨立 timing witnesses 仍需一起讀。Gray／bundled protocol與實體 metastability／placement 資格尚未封口，沒有 waiver。

## Clock 與 timing 的限制

執行 model periods 為 RF4.069010416ns／UDP6.4ns／control10.6ns，synthesis 先做 resource mapping，之後建立 review clocks。Scoped unplaced estimate 為 WNS+0.449ns／WHS+0.033ns；248個 input ports與366個 output ports沒有I/O delay，也沒有 HD.CLK_SRC／physical buffer binding、place 或 route。

`REFERENCE_CLOCK_AUDIT.json` 保存原 Tcl／wrapper line anchors：reference requested ADC245.76MHz、PS control100MHz、PS auxiliary125MHz，UDP source標156.25MHz。Reference 的 FFT config AXI 原接 PS control domain；目前候選的 FFT config AXI 為 RF domain，RXR1 AXI 才是獨立 control domain。**必須明確設計 clock conversion／binding，不能直接把原AXI wiring接上此候選。** 這些 source settings不是 deployed BOOT／現場clock讀回身份，100MHz也不等於10.6ns model。

因此 resource、正的 unplaced slack及Critical0都不授予 full physical CDC／routed timing／RF sample tick／phase／TX association資格。原 native binary／12TB／25ms gate、既有 RF claims均保持。

## 操作與停止

在 repository root 使用 fresh roots；PAUSED 後須先核對 `resume-check`，再明確 `helix-isac resume`，它只恢復 Host admission。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/synth-full-rx-path --root HELIX_REALTIME_SISO_ISAC/results/<new-full-root>
HELIX_REALTIME_SISO_ISAC/scripts/synth-rxr1-control --root HELIX_REALTIME_SISO_ISAC/results/<new-review-root> --review-full-receipt <saved-full-receipt>
```

兩入口使用 owned preflight worker與persistent pause gate。`--standby-before-archive` 可做前置inspection；`--standby-after-read` 在Vivado讀完sources後有界等待，適合核對停止。實際 `rxr1_synth_read_stop_001` 在Vivado PID仍live時收到CLI stop，於 `before_synthesis` 正常exit0、無DCP；不把未做synthesis算成resource／CRC失敗。

Tcl在各階段前後檢查原operation epoch的stop；長時間 `synth_design` 會自然完成目前階段，再阻止後續reports／checkpoint，不用force kill。若45秒內尚不能確認退出，CLI保留INTERRUPTED_OR_UNKNOWN。看不到foreign PID也要等origin wait＋durable completion。詳見[RUNNER_LIFECYCLE](RUNNER_LIFECYCLE.md)。

版本原位保存：full001誤把 `generate_synth_checkpoint` 套到非XCI file，full002的 `read_vhdl` Tcl多檔參數錯誤，均rc1且沒有DCP；003完整mapping但有8個duplicate-XPM compiler Critical Warnings，004改單一project library後為0，vendor bytes相同。Review001使用003的DCP；review002因封存期間測試檔變動而source guard FAILED、0 tool／無review收據；review003固定來源後使用004 DCP成功。Partial archive、失敗收據與前版source都保留，不追補成現版PASS。

遷移後 component 預設模式另以 `rxr1_synth_004` 實際通過：6個INIT0 async-event FF、14條single-bit exceptions與原1024／1024 snapshot widths均保留；同一個constraints helper的component defaults與full-top overrides分開驗證。此項沒有重新執行既有FFT／RF claim。
