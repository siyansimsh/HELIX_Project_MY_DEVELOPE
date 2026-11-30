# RX native 開機驗證與重建 B 修改清單

2026-12-01｜ZCU208｜重建 A `c213540ad1737cffcf89255347884d56bac06f1eed46e58d56acb13fb643e4dc`｜離線 XSim／設計審查

**建議重建 B 同時延後 TX、RX native epoch 的首次啟用。** 舊 FSBL 在兩組合理的 ADC 時脈起動條件下都能使 RX 設定路徑失效。只修 TX，時脈早起會留下 FCG1 reset fault 並觸發 PFS1；時脈晚起則連 fault 都沒有，卻無法讀取 FCG1。兩側套用 COLD_QUAL 後，兩組均可讀回 FCG1 ID 與零 fault。近期 B4 繼續以 F1 和既有 PL 為基礎；本次驗證涵蓋 RTL 模型，實板首次 RX 子原因仍未知。[RX 原始觀察](rx01/observations.tsv) · [整板基準](../../docs/REFERENCE_FREEZE_c213540a.md)

## 1. RX 有兩種失敗，修法要同時涵蓋

RX、TX 兩個 OOC 來源目錄內的 lifetime core、mount、release 三檔逐 byte 相同，但子 DCP 各有自己的身分與連線。PS `rst_ps8_0_96M` 是 RX native epoch 的 reset；RX 的 RF 側另接 ADC `rst_ps8_0_96M3`。PS permission 經 XPM、RF clock-seen 和兩拍 release 才打開 guard。它同時驅動 FCG1 的 RF reset、`legacy_fft_cc` 與 `fcg1_cc` 的 M 端及 `fft_cfg_ps_cc` 的 S 端。FCG1 的控制端和 `fcg1_cc` 的 S 端則接 HPM1 target。FCG1 每域各有 retained ever-up、reset event；RF fault 變成 `rf_causes[8]`，經 PFS1 的三級 RF→UDP CDC 進 ordinary causes。TX owner 的 fault 則進 watchdog request，兩條路徑可以在同一次開機成立。[BD 第 12055–12174、29163–29175、29486–29490 行](../../board/rebuild_a/bd/design/design_1.bd) · [native mount 第 17–36 行](../../board/rtl/design_1_helix_fft_native_lifetime_0_0/helix_fft_native_lifetime.v) · [FCG1 第 24–45、125–128 行](../../board/rtl/design_1_helix_fcg1_0_0/fft_config_guard_cp400_001.sv) · [FCG cause 第 87–103 行](../../board/rtl/design_1_helix_fcg1_0_0/helix_fft_config_mount.v) · [PFS1 第 24–75 行](../../board/rebuild_a/rtl/helix_pfs1_0/platform_fault_fence_shared_s02.sv)

| 模型與刺激 | RX 最後狀態 | PFS1／AXI 觀察 |
|---|---|---|
| A、舊 FSBL、ADC 早起 | guard 首次打開後關閉；native fault=`1`，FCG1 `F_RESET=0x20`，RF cause=`0x100` | TX watchdog=`4`，首因 bank `0x134=0x10000`。main/post_gpio 的 `0x200` 都是 `0x53470130`；首因 bank 沒有保留並存的 RX 子因。 |
| 只修 TX、其餘相同 | RX fault 與上列相同；FCG1 的 RF event=1，ctrl event=0 | TX／watchdog fault 均零，PFS1 卻因 ordinary RF cause 停住；`0x134=0x100`，UDP／target 回到 0。這個控制組隔離出 RX 的影響。 |
| A 或只修 TX、舊 FSBL、ADC 晚起 | native fault=`1`，guard 從未開過；FCG1 RF ever=0，FCG1 fault=0 | PFS1 無 fault、UDP／target 均 1。128 個 UDP 週期內，FCG1 ID 的 AR 握手數為零。 |
| TX＋RX 修正、舊 FSBL、ADC 早／晚 | 兩案 guard 都只升一次，native／FCG1／watchdog fault 均零 | `0x200=0x53470120 → 0x53470121`。從 `fcg1_cc` 的 UDP 端讀到 `+0x14=0x46434731`、`+0x10=0`，皆為 OKAY。 |
| A＋F1 早起；TX＋RX 修正＋F1 早／晚 | 三案均只放行一次、無 fault | 上述兩個 FCG1 讀值均正確；`0x200=0x53470100 → 0x53470101`。 |
| TX＋RX 修正，舊 FSBL 或 F1，最終釋放 5 ms 後真 warm reset | 兩案實測皆關閉 guard，RF 與 ctrl event 各為 1，FCG1 保留 0x20；F1 案先完成一次 FCG1 ID 讀，舊序列案在未讀 FCG1 前重置 | 停機後 target=0、native fault=1、PFS1 首因 0x10000。[兩案判定](rx01/JUDGMENT.json) |

刺激沿用前次 L0=0 的受控模型。這次取 7 µs 初始低電位與 1 µs 高、1 µs 低；早起的 ADC 全程走動，晚起則至最後釋放後 5 µs 才開。資格期使用原值 262,144 PS 拍（約 2.62 ms），warm reset 脈寬 1 µs。包含真實 reset wrappers、XPM、TX owner、PFS1、HPM1、RX native、FCG1 mount 與實際 `fcg1_cc` IP。ID／fault 是經 converter 的 AXI read；板級地址解碼、PS CPU、FFT slave 寫入／seal、整條 legacy 讀取與 RF 流量未納入此次交易。FFT data、DAC 與 permit 全程關閉；XSim 無 SDF、無板端時脈／reset 波形。前次 55.5162 ms 長窗是另一份 TX 收據。早起原版案例的 RX guard 在 9.599495 µs 打開、10.063575 µs 關閉，10.067545 µs 出現 FCG1 fault；這些時間相對本 TB 的起點。[接線與讀取測台](rx_fixture.svh) · [早起逐事件 log](rx01/a_old_early.log) · [前次長窗](../codex_f1_mechanism_001/duration01/observations.tsv) · [本次輸入 SHA／命令](rx01/RECEIPT.json)

**11/11 個 RX 情境符合各自預期**，其中四個是故障重現（A 與僅修 TX 的早／晚各一案）；合格的正常讀取同時核對 RRESP 與資料。首版離線判讀器共用了範例字典，將兩個舊 FSBL 的預期 CSR 誤套成 F1 值，初判 9/11。修正為每案獨立期望後，用原始 log 與同一張 TSV 重新判讀，未重跑模擬。[原判讀](rx01/JUDGMENT_classifier_001.json) · [修正判讀](rx01/JUDGMENT.json)

## 2. 重建 B 的三類修改

| 修改位置與 diff | 行為與 XSim 驗收 | timing／CDC 與重建範圍 |
|---|---|---|
| **(i) TX、RX native**。各自的 `board/rtl/design_1_helix_{tx,fft}_native_lifetime_0_0/{legacy_reset_lifetime.sv,helix_fft_native_lifetime.v}`。[四檔 diff](TX_RX_COLD_QUAL.diff) | 通用預設為 0；只在兩個 native mount 選 262,144。PS release 連續有效且冷事件已清，才允許首次 armed。warm sticky、RF 原有同步及原有 FCG1、watchdog 契約均保留。實測見上表。送整合前另掃臨界 N−1/N/N＋1、短 reset、各 clock 停／復、正在等待 AXI R 或 seal 時真正 warm reset。合法開機首個高平台若也能長逾資格窗，需另訂交棒契約。 | 先重建兩個 native 子 DCP；未變的 FCG1 可沿用。每側增加 18-bit 計數器及 PS 釋放鏈，檢查 counter carry／比較與 reset recovery/removal、ASYNC_REG 級間與跨子件 reset 扇出。最終須整板 link／opt／place／route。 |
| **(ii) PFS1 直接讀 ready**。`ps_control_fabric_three_pages` 匯出 PS 域狀態，經 HPM1 兩層 wrapper 接到 PFS1；PFS1 同時取真正的 UDP 與 target release。[六檔 RTL diff](READY_CSR.diff) | 新頁內唯讀 word 見下一節。XSim 驗收需覆蓋 UDP clock 停止、armed 和 target 到達次序、R 背壓時 reset 下降、連讀、fault 後讀、未對齊或未知位址、寫入違規。 | HPM1、PFS1 均須重建子件；新增跨子件 ports，還須從 B 的 BD／IP 定義生成上層 netlist、stub 與包裝。舊 A 的頂層黑盒介面不能原樣換入。整板比對 BD/XCI、接線、同步器、地址/readback、實作 XDC 與 XSA/HWH。 |
| **(iii-a) CDC 原第 7 列**。`stream_manager_rx_owner.legacy_slot_recv` 在 UDP clk 用一個有 reset 的 FF 輸出。[diff](ROW7.diff) · [原始碼身分 MANIFEST 第 379、1252 行](../../board/MANIFEST.tsv) | legacy done 晚一個 UDP 拍（6.4 ns），descriptor 的 valid/ready、完成和取消沿原邏輯。掃 `fragmenter_done` 與 `descriptor_owned` 同時清除、連續 slot、reset、不同兩鐘相位；每筆合法 legacy 完成只產生一個目的 start，descriptor 完成不得產生 start。以候選項執行同源 027 數位兩格，比對 2×97,440 bytes 與兩個 SHA。[原 027 對照](../ps_board_113_manager_pre_mask_sid1_027_001/QA.json) | Stream Manager 單獨 OOC，核對 generated 與 ip_repo 同名來源皆命中候選；packetizer 維持原兩拍同步器。預期去除首級前 LUT2 glitch，整板 CDC 原唯一 Critical 應消失；依端點重查，不替該列增 waiver。 |
| **(iii-b) TIMING-7、第 15 列、GPIO、DSP、MTS／pl_sysref** | 各項修改位置、條件式 XDC 草稿、XSim 行為項目與量測分母見附件。純 XDC 變更要靠 routed STA、coverage 和 CDC 驗收。 | 時脈群與板級 I/O XDC 可沿用子件；DSP scoped XDC 或 clk_wiz 生成條件若改動，須重產受影響子件。五項均須整板核對。[逐項修改清單](CONSTRAINTS.md) |

## 3. PFS1 ready CSR 契約草稿

建議在新映像的 PFS1 白名單加入 **`0xB0030204`**。A 的資料路徑為 PS→`axi_interconnect_7/M25_AXI`→PFS1，M25 與 CSR 同用 PS 側 peripheral reset。HPM1 取用另一個 aperture。HPM1 的 `startup_armed` 保留到重新配置，target 則以 UDP 時脈四拍解除。建議 BD 只新增 `helix_hpm1_control_0/hpm_diag_ps[1:0] → helix_pfs1_0/hpm_diag_ps[1:0]`，再將既有 `helix_hpm1_control_0/target_resetn` 扇出到 `helix_pfs1_0/hpm_target_resetn`。run_udp_resetn 在 PFS1 內已有來源。三者只進觀測邏輯，讀取者不參與 reset 或 admission。[BD 第 28735、29460、30015、30304 行](../../board/rebuild_a/bd/design/design_1.bd) · [HPM1 mount 第 182–197 行](../../board/rtl/helix_hpm1_control_0/ps_hpm1_control_bd_mount.v) · [HPM1 bridge 第 35–69、91–94 行](../../board/rebuild_a/rtl/helix_hpm1_control_0/ps_control_fabric_three_pages.sv)

| 新 word | 定義 |
|---|---|
| `0x52440100 \| flags` | bits 0/2 為實際 `run_udp_resetn`／`target_resetn` 的獨立三級 PS 同步見證；bits 1/3 為 PS 暫存的 HPM1 `startup_armed`／`bridge_faults!=0`；bit 4 為 PFS1 IRQ。bits 5–7 為 0。 |
| 讀取 | M25 與 PS clock 正常、PS AXI reset 已解除且無未消費的 R 時，AR 握手後立即由本地 FF 輸出 RVALID／OKAY；RREADY 低時資料保持。讀 0x204 不清除或鎖存 fault、不 bind、不取 bank、不 ARM。保留既有 0x200 與版本 word。 |
| 使用 | 韌體依已核對映像的 manifest 白名單選擇寄存器，用有期限的輪詢；flags 低五位為 0x07 才是「兩個 release 已被看見、HPM 已 armed、當下無觀測 fault」。各域有取樣延遲，讀完後狀態仍可能變化。已出現 fault 則保存 PFS 證據、停止；不先發一筆可能卡住的 target 存取再試圖用同一 master 診斷。 |
| 界線 | 這個 word 不保證 UDP 封包可通、目標時脈仍在跑、FCG1 或任意 AXI slave 可回、NET1/LWE 已 bind，或 DAC 可開。各目標操作仍需既有 timeout／ATB 與各自資格。若需安全區分「RX native 被鎖死」，應另提供經 PS 同步的 RX guard 見證。A 與沿用 A 的 B4 讀 0x204 會 SLVERR 並鎖存 `local_faults[1]`；不可在舊映像掃此位移探測功能。[A 解碼第 49–58、75–85 行](../../board/rebuild_a/rtl/helix_pfs1_0/platform_status_csr_emio_feedback_candidate_002.sv) |

**ready CSR 已做 HPM1 bridge＋PFS1 CSR＋XPM 的 XSim 單元驗證，34/34 個檢查點通過。** UDP clock 停止、release 仍低時可取 0x52440100；只拉高 UDP release 且讓 PS qual 完成，得到 0x52440103（armed=1、target=0）；UDP clock 恢復後得到 0x52440107。RREADY 低時再停 UDP／拉低 reset，已接受的讀值保持，下一讀顯示 0x5244010A（armed、bridge fault）。合法連讀未改 nonce、mask、fault、IRQ 或 bank；另驗鄰近未知位移與有效 strobe 寫入新 word 各回 SLVERR。此單元將 HPM qual 縮為 12 拍，以實際 bridge 產生 armed／target；PFS IRQ 由測台獨立驅動。完整 PS interconnect、六檔 wrapper 的 BD 整合、未對齊負例及實板主機 timeout 仍待驗。[ready 測台](ready_tb.sv) · [逐項 log](ready01/ready.log) · [輸入與判定](ready01/RECEIPT.json)

## 4. B4 與重建 B 的獨立決策

**B4 可否上板：待 B4 擁有者交付映像證據。** 本次結果支持保留 F1，沒有新增「先換 PL 才能測 B4」的依賴。B4 使用既有 PL 時，依該版白名單、確認 F1 FSBL／PL／app／BOOT partition 身分、NET1/LWE 與 IRQ owner 的離線收據、對應 kit 和停止條件，再由操作者決定上板。新的 0x204 或重建 B 的 XSim 均不能用作 B4 的 GO。[實板總結與三項既有契約缺口](../../docs/LAB_20261130_SUMMARY.md)

**重建 B 何時開跑：** 凍結上述 overlay 與 BD 介面、確認變更子件的 SHA／未改子件的身分、完成候選的子件與跨域回歸，並明定 a03/b02、GPIO、SYSREF 哪些納入、哪些延後。授權後可與 B4 的實板觀察並行，前提是不同映像和收據根目錄、B4 沿用既有 PL、主機資源可用，且有丟棄未通過候選的安排。建置採改動子件 OOC＋對應上層重建＋整板 native link／opt／incremental implementation，保留 A 作回退；是否 reuse 以實際報表判定。[A 的子件流程](../../tests/rtl/rtl_rebuild/rebuild_a_children.py) · [A 的整合流程](../../tests/rtl/rtl_rebuild/rebuild_a.py)

正式升格須重驗 A 九關卡，另加第 7 列消失、新 ready 路徑與兩個 cold qual 的結構／功能、exception coverage、I/O 契約。A 的 WNS 僅 +0.003 ns；B 的 setup／hold／recovery／pulse width、CDC、readback、watchdog windows、BRAM 與 veto 皆無新 routed 實測。Veto 依 Slow/max 44 ENARDEN＋104 WEA；A 的 3,912 ps 是舊量測值，3,922 ps 是既有 XSim 界。超過覆蓋但不超過 4,069 ps 須依新最差值跑 816 案，超過 4,069 ps 或漏測端點則失敗。[A 九關卡](../ps_board_113_integrated_rtl_rebuild_a_003_gates_002/GATES.json) · [veto 判定程式](../../tests/rtl/rtl_rebuild/veto_gate.py)
