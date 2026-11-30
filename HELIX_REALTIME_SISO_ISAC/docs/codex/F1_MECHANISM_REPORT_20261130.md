# FSBL F1、PFS1 開機故障與硬體修法審查

2026-11-30｜ZCU208，重建 A `c213540a…`｜離線 RTL／XSim

**在 PS 端初值確實為 0、隔離輸出也假設為 0 的模型，就能重現兩個映像的差異。** 舊 FSBL 的第一個短高脈衝讓 TX 設定介面進入有效期，隨後的低脈衝使 TX profile 記下 reset fault。它經 TX owner 接到 PFS1 的 `F_REQUEST`，即使 DAC 未啟動、watchdog 未武裝，也會鎖住 emergency。只把同一個模型改成 F1 的單次釋放，便重現 B3 冷開機到 GPIO 初始化的兩個 CSR 值。**機制在整合模型中成立；那次實板最先動作的子來源仍未量到。** 建議近期保留有實板收據的 F1 映像，正式硬體候選從 TX native 設定介面的開機資格著手，保留真正 fault 的立即停機能力。[原板 RTL 模擬](board02/observations.tsv) · [修法 diff](TX_NATIVE_COLD_QUAL.diff)

## 實板基準與量測界線

- 已重算兩個 BOOT 的 SHA，分別符合 SD 讀回 `3cea8587…`、`df5321db…`。PMUFW 區及自 `0x3b600` 起的 PL＋app 逐 byte 相同。舊 FSBL 是 `7e4b7197…`；B3 的 `ad5fead1…` 同時含 F1 與 F1D 計時。舊板在 main 與 post_gpio 皆為 `st=6, flt=0, su=0x53470130`，main 的 14 個 bank 字中前 13 個皆 0，`0x134=0x00010000`。B3 對應為 `st=flt=0, su=0x53470100 → 0x53470101`，未捕捉 bank。兩者 main 的 ATB ISR 都是 0。[檔案重核](source_evidence.json) · [舊 UART](../nov30_physical_Jr85Dj2x/B2d2/uart.tsv) · [B3 UART](../nov30_physical_Jr85Dj2x/B3/uart.tsv)
- B3 在 isolation removal 函式返回後，讀到 PS GPIO `DATA_5=OEN_5=0`。B2d2_v2 沒有 F1D，將同一初值套給舊 FSBL 是成對驗證的假設。5,551,565 個 99,999,001 Hz 計數約 **55.5162 ms**，涵蓋 DONE 返回到 removal 返回；46 counts 到 reset_config，156 counts 為 F1 函式耗時。這三個區間都沒有 PL pin 或 PL clock 探棒。舊 ELF 的兩次 `usleep(1)` 各輪詢 100 個 CNTPCT ticks，加上 MMIO 與呼叫開銷；舊板高低脈寬沒有量測。[F1D 原始碼差異](../../firmware/lab_nov30/fsbl_f1_all.diff) · [舊 ELF 反組譯](fsbl_old.disasm.txt)

## PS8 到各 domain

PS8 硬核的 `EMIOGPIOO[95]` 直接接 `pl_resetn0`；一般 GPIO 資料與 T 各只匯出 `[94:0]`。合成 wrapper 沒有以 OEN、DIRM 或 T 對 bit 95 做三態或改拉高。OEN=0 能確定的是 **PL wrapper 仍傳硬核 O 腳位**。隔離時硬核 O 腳的電位無法從該 assign 推出。本機 PS8 UNISIM 殼只把 `EMIOGPIOO_out` 接到輸出；FSBL 發出 PMU power-up request 並輪詢 status，PMU 軟體入口轉 ROM service。這些來源都未提供該腳在 55.5162 ms 內的箝位波形。[合成 wrapper 第 2320–2326 行](../ps_board_113_integrated_rtl_rebuild_004/opt/work/board/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_zynq_ultra_ps_e_0_0/hdl/zynq_ultra_ps_e_v3_4_1.v) · [子網表第 13019 行](../ps_board_113_integrated_rtl_rebuild_004/opt/work/board/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_zynq_ultra_ps_e_0_0/design_1_zynq_ultra_ps_e_0_0_sim_netlist.v) · [PS8 primitive](/home/lab609/Xilinx/Vivado/2022.2/data/verilog/src/unisims/PS8.v) · [舊 FSBL 時脈設定第 1283、1307 行與 PMU 輪詢第 19658 行起](/home/lab609/HELIX_fw/directrf_ws_orig/HELIX_vitis_directrf_ws_noboot/HELIX_directrf_platform/zynqmp_fsbl/psu_init.c) · [PMU ROM 入口](/home/lab609/Xilinx/Vivado/2022.2/data/embeddedsw/lib/sw_apps/zynqmp_pmufw/src/xpfw_rom_interface.h)

| 域 | 實際接線及資格 |
|---|---|
| PS／CSR／HPM1 | `pl_resetn0` 直接給 PFS1、HPM1 的 `ps_resetn` 與五個 `proc_sys_reset.ext_reset_in`。第一顆 `rst_ps8_0_96M` 實接 PL0 99.999 MHz，周邊 reset 給 PFS AXI CSR、TX native PS 設定等。CSR 的穩定期 262,144 拍，約 2.62 ms。HPM1 還要等 PFS 的 `run_udp_resetn`，各自同步後再計數。 |
| Watchdog／monitor | `rst_ddr4_0_333M1` 實接 PL1 124.999 MHz；其周邊 reset 為 `cfg_monitor_resetn`。watchdog 用兩拍同步釋放直接來的 PS reset，要求兩者連續有效 262,144 拍，約 2.10 ms；之後原始 PS reset 與 monitor reset 各有獨立非同步 sticky。外部 fault request 另有獨立非同步鎖存。 |
| Ethernet／raw fence | PL1 那顆 reset IP 的正相 peripheral reset 餵給 GT 控制。PHY 的 TX/RX reset 各經反相後送 PFS；`phy_tx_clk` 約 156.25 MHz，同時對應 `rst_ps8_0_96M1`。raw tap 在 UDP 域將 UDP、MAC RX、ADC 設定 reset 分別同步釋放，三者皆就緒再計 262,144 拍，約 1.68 ms。raw 停止與 watchdog emergency 各自能封鎖後續釋放。 |
| ADC／DAC | `rst_ps8_0_96M3 → peripheral_aresetn2 → PFS.cfg_rf_resetn` 在 ADC 域；`rst_ps8_0_96M2 → peripheral_aresetn3 → TX native.rf_cfg_resetn` 在 DAC 域。兩個 245.76 MHz 時脈都來自外部差分 PL clock 經 MTS clock wizard，分別是 clk_out2、clk_out1。TX 設定域可以看到 DAC 時脈邊緣，即使資料介面的 `dac_axis_resetn` 仍為 0。 |

五顆 reset IP 的外部 reset 都是低有效，使用對應時脈濾波與依序釋放；實例的 `dcm_locked=1` 是接常數。FSBL 原始碼在早期開啟 PL0／PL1 的 CLKACT。這證明設計與設定；F1D 的計時器運轉、稍後的 UART 和 ARP，無法逐段證明每個 PL 時脈的起始時間。舊板在 main 已捕捉 snapshot，依正常 RTL 必須先有 UDP 取樣、raw tap armed、ADC 設定 reset 被觀測釋放，以及 PS 收到 bank。可把時序下限推至 **main 前**；第一次約 1 µs 高脈衝內的 DAC 邊緣仍是本模型的關鍵假設。[板級連線第 6345、29043、29268、29364、29900、30031 行](../../board/bd/design/design_1.bd) · [生成的 reset 實例第 17473 行起](../ps_board_113_integrated_rtl_rebuild_004/opt/work/board/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/synth/design_1.v) · [MTS clk_wiz 頻率參數](../../board/bd/design/ip/design_1_clk_wiz_0_0/design_1_clk_wiz_0_0.xci) · [PFS raw fence／snapshot](../../board/rebuild_a/rtl/helix_pfs1_0/platform_fault_fence_shared_s02.sv) · [watchdog RTL](../../board/rebuild_a/rtl/helix_pfs1_0/ps_sideband_watchdog_emio_candidate_002.sv)

## XSim 如何分出成因

舊 `tb_f2` 將 `local_owner_fault` 接 0，S2 的 TSV 只列 0x008、0x00c、0x200；它證明另一組輸入可得到相同三個 CSR，未逐字讀回 0x134。本次接上板用 TX native lifetime、完整 TX owner、FPD ATB OR、PFS1／HPM1、四顆相關的 vendor reset wrapper 與 XPM。Host／AXI 交易與 RF 流量保持閒置。PHY reset 仍採行為延遲，PS8 隔離、時脈啟動、寫暫存器時點均為刺激；main/post_gpio 對照軟體階段，並未模擬 ARM 開機的牆上時間。所有符合判定來自 AXI 讀回，含 RRESP；只在已捕捉時讀完整 bank。[舊案例](../pfs1_f2_board_signature_20261130_001/RESULTS_board.tsv) · [本次 TB](tb.sv) · [TX 接腳](owner_instance.svh) · [輸入 SHA 與執行命令](board02/receipt.json)

| 原板 RTL 的刺激 | main → post_gpio 的 `su` 低三碼 | 分辨結果 |
|---|---|---|
| 舊 FSBL，MTS 早，無外加故障 | `130 → 130` | 逐值符合 B2d2_v2；TX profile `0x20`、WD `0x4`、raw=0，完整 bank 符合 |
| F1，同樣 MTS 早 | `100 → 101` | 逐值符合 B3；WD／TX fault=0，無 bank |
| 舊 FSBL，MTS 晚 | `120 → 121` | PFS clean，與舊板不符；TX native guard 最後仍為 0，是只看 PFS 容易漏掉的設定路徑問題 |
| 舊 FSBL，MTS 晚，在低脈衝人工注入 2 ns ATB | `130 → 130` | 同樣符合舊板，這次 TX fault=0。這是反例；沒有實板 ATB 線的波形支持該注入 |
| F1，MTS 晚 | `100 → 101` | B3 單獨的 clean 值無從區分 MTS 早晚 |
| 假設硬核箝高，PS0／PS1 可計數達 3 ms，removal 回到 DATA=0；舊／F1 | 兩者均 `110 → 110` | 兩案均有 WD `0x3`、CSR local fault=1，與 B3 衝突。只能排除具備上述時脈及可見下降緣的模型 |
| F1 完成後 5 ms，再打 1 µs 真 warm reset | `110 → 110` | 當時尚未開 GPIO 或 ARM，WD reset bits、raw fault、CSR warm fault 仍鎖存 |

另依 F1D 計數完整模擬 **55.5162046 ms** 的 DONE 至 removal 窗口，兩案均假設隔離輸出 0、PL0／PL1／MTS／UDP 時脈持續走動，全程使用原板資格／timeout 參數。舊序列於 55.518799175 ms 打開 TX native guard、55.519267325 ms 關閉、55.519275365 ms 鎖存 TX owner／WD request。F1 在同一時刻首次打開 guard 後保持 clean。舊板 main／post_gpio 與完整 bank、F1 的兩階段 CSR 各自逐值符合；此間隔是 B3 的實測值，套到舊板屬控制變因。[完整長時窗兩案](duration01/observations.tsv) · [舊序列事件 log](duration01/old_55ms.log) · [F1 事件 log](duration01/f1_55ms.log)

讀值中，`0x200.bit5` 彙總 CSR 本地、watchdog 與 raw tap 的 pre-qual reset 記號；`bit4` 含 startup fault／IRQ。`0x134.bit16` 記錄 emergency 類別，沒有對外提供 watchdog 子位。三者分別回答「何時看過 reset」、「有無停機」及「屬於哪類」，因此不能由其逆推出舊板的 WD=3。

舊 FSBL、早時脈案的先後次序是：TX native 的 PS 端 `legacy_reset_lifetime` 在首次釋放幾拍後設 armed；兩級 CDC 與 RF 端 release 打開 `guard_cfg_resetn`；TX profile 設 `rf_ever`；舊 FSBL 拉低，native epoch 及 guard 關閉；`tx_profile_guard` 留下 `F_RESET=0x20`；TX owner 在 DAC 時脈上留住 `rf_owner_fault`；ATB OR 把它送到 watchdog 的 `F_REQUEST=0x4`。到此 DAC 仍關閉、TX 控制 reset 仍低、ATB 刺激為 0。PFS 先停，再於 `0x134` 寫 emergency 類別。這條路徑不需假定 PS8 把 0 變成 1，也不需先滿 watchdog 的 2.10 ms 穩定期。[事件次序](board02/old_early.log) · [TX native](../../board/rtl/design_1_helix_tx_native_lifetime_0_0/helix_fft_native_lifetime.v) · [profile 第 23–38 行](../../board/rtl/helix_tx_owner_0/tx_profile_guard.sv) · [owner 第 261–269 行](../../board/rtl/helix_tx_owner_0/helix_tx_owner_mount.v) · [ATB OR](../../board/rtl/design_1_fpd_atb_pfs_fault_0/helix_fpd_atb_fault.v)

EMIO 63／64 組合需要對應腳位已驅動且資料為高；`output_disabled_while_armed` 需要已武裝。現有 GPIO 記錄、FSBL 的寫入與未 ARM 的開機時序都不支持這些來源。ISR=0 則只是 PS 的讀值，不能排除隔離邊界短暫的 ATB 輸出。舊 S2 的 WD `0x3`、本次自然產生的 WD `0x4` 與手動注入案例都說明 `0x134.bit16` 的解析度。若日後要求實板定因，最能區分的是在同一次開機保留首次 `guard_cfg_resetn` 釋放／下降、`profile_faults[5]`、`rf_owner_fault`、`fpd_atb_irq`、WD reset/request 各子位，以及 DAC 時脈在首脈衝期間是否有邊緣；每個時脈域各自鎖存事件，再同步讀出；尤其應保留最先的 subtype 與後續累積位元，避免停機引發的次生 reset 倒置因果。[GPIO／request 合成路徑](../../board/rebuild_a/rtl/helix_pfs1_0/ps_pl_emergency_route_shared_s02.sv) · [ATB 注入收據](board02/old_late_atb.log)

## 硬體設計與選路

**首選硬體草稿是把 F2 的「穩定後才認領第一次使用期」延伸至 TX native 設定來源。** 只在 TX 的 `native_epoch` 選用 262,144 個連續 PS 設定時脈，約 2.62 ms；沿用兩拍同步釋放，短 reset 會重新計數，qual 前設定介面保持關閉。一旦 `armed` 設立即保持到重新配置；其後原有非同步 reset 鎖存、PFS raw fence、ATB／provider 停機、100 ms watchdog 與 DAC permit 均沿原路徑工作。這直接處理最早過早啟用的狀態，也避免在 RF 晚起時留下永久無效的 native epoch。這是可評估的有界修法，適用於正常約 1 µs 脈衝；合法開機若也允許任意長的首次高電位，單憑 reset 波形無法區分它與真正 warm reset。[限定 TX 的兩檔 diff](TX_NATIVE_COLD_QUAL.diff) · [草稿 XSim](draft01/observations.tsv)

| 路線 | S0-1 與 A1 的影響 | 工作量與主要風險 |
|---|---|---|
| 正式採用 F1 | SD 冷開機已有一次實板 clean；A1 的 10 ms heartbeat、100 ms timeout 與 ARM 契約可沿用。需釘選新 FSBL 身分，保留原版 BOOT 對照。 | 無 PL 重建。須把 F1 與 F1D 分清、固定建置輸入、重新驗證 BOOT；同一函式也用於 PS-only reset 與 JTAG handoff，正式化宜明定適用啟動路徑。 |
| TX native 首次穩定期 | 原版 FSBL 可保留。早、晚 MTS 的原版 FSBL 均得 `st=flt=0, su=…120 → …121`，native guard 最後為 1；F1 得 `…100 → …101`。兩種 post_gpio 值均為 kit 可接受值。A1 首次設定需等 guard 有效，正式時應量測啟用時序。 | 須重建對應子件、重新整板、CDC／reset／timing 與實板驗證。RX 的同名 native epoch 原始碼相同，接到 FCG1 RF reset；需要獨立驗其開機契約。草稿只覆蓋 TX 子件。 |
| 直接延長 watchdog qual、改由第一個上升緣計時 | 現版已在兩個 reset 穩定釋放後計數。本案的 `F_REQUEST` 在 qual 之前即有效；延長計數無法消除 TX 的 sticky profile fault。 | 若將全部外部 request 一起遮掉，會丟失短暫的真 ATB／provider 事件；若單純加長期限，會擴大真正 warm reset 的盲區。 |
| 明確的軟體交棒 | 若未來需支援無上界的 FSBL 波形，可定義一次性 PS 本地 `boot_complete`，經 domain 同步後才開啟設定所有權；交棒前零許可，真正 emergency 一直有效。交棒之後 warm reset 必須終止使用期。 | 需版本化 CSR／握手及 A1 初始化。在第一個普通讀取時自動認領，會讓診斷讀改變安全狀態；若等 UDP 才交棒，又會有啟動依賴。交棒前的 PS-only reset 辨識需獨立可信標記。 |

若另立支援任意長初始高電位的硬體版本，建議把 **開機／運行的分界** 定義為一次性的交棒與各域確認。PS 經不依賴 UDP／RF 的本地介面提交；各域在本地同步釋放及原本的連續 N 拍滿足後回 ACK，全部 ACK 才允許第一個會改變狀態的交易。等待中故障請求仍進非同步 terminal stop；逾時或缺鐘保持 inhibit，已確認的使用期只由重新配置清除。這會改變「交棒前已連續穩定 N 拍也須視下一次 reset 為 warm」的原契約，須另定 PS-only reset 的可信來源，不能當作 F2 的透明修補。對現有原版 FSBL 的短脈衝，優先採前述 TX 草稿。

**草稿的安全回歸。** 5 個案例涵蓋原版 FSBL 早／晚 MTS、F1、人工 ATB、F1 釋放 5 ms 後的真 warm reset。後者在尚未 ARM 時就先出現 WD `0x2`，最後 `wd=0x7, raw=0x7, flt=1, st=0xe`；`0x134` 是首次歸因，live sticky 可繼續增加。人工 ATB 在尚未取得 TX 許可時也照常停機。這些是 RTL/XSim 層的結果。[warm 事件次序](draft01/f1_warm.log) · [草稿案例原始收據](draft01/receipt.json) · [既有 Stage 0b 預期值](../lab_readiness_20261129_001/kit/COMBINED.md)

**升格前的驗證計畫。** 用原版 FSBL／F1 各掃 MTS、PHY 早晚與時脈相位；跨越首個高脈衝及 qual 的 N−1／N／N+1 拍，檢查首筆 AXI 交易與 TX／RX 設定 guard。qual 後分別在未武裝、已 ARM＋收到心跳、時脈停止三種狀態注入真 reset／短脈衝，檢查停機鎖存、UDP／RF reset、DAC inhibit 與重啟隔離；另測真 ATB、provider、ARM-drop、heartbeat timeout、相同邊緣的心跳優先權。最後再驗證子網表 INIT、CDC、recovery/removal、路由時序、F2/W-a 關卡，以及兩種 FSBL 的實板冷／暖對照。真硬體脈寬、異步 PRE 最小寬度與亞穩態要由後兩層驗收。[F2 設計與既有回歸](../pfs1_f2_candidate_001/HANDOFF_F2.md) · [正式重建 A 凍結紀錄](../../docs/REFERENCE_FREEZE_c213540a.md)

## 驗收與執行範圍

逐案依各自的預期檢核：原板判別案例 8/8、原板完整長時窗 2/2、硬體草稿 5/5。分母包含刻意產生 fault 的反例；現場唯一根因、完整整板重建與 A1 實板資格仍待各自驗證。[機器判定](JUDGMENT.json) · [判定程式](judge.py)

先在共用主機用 `ps` 查到學弟的 Vivado GUI 與休眠中的 `xsimk`，分核心取樣時 CPU 18 為 100% idle。XSim 2022.2 使用單核心、SCHED_IDLE、idle I/O 與單執行緒 elaboration，所有案例依序執行。新增的 TB、草稿、工具輸出與報告均置於此結果目錄。未連板、存取 SD、使用 XSCT/JTAG、執行 implementation 或變更正式原始碼、Claude 工作區與 Git。[資源取樣](draft01_resource.txt) · [長時窗取樣](duration01_resource.txt)

保留兩個前置失敗目錄供稽核。`baseline` 的 TB 初稿引用了錯誤的 TX module 名稱；`board01` 修正連結後通過 elaboration，隔離環境的 XSim 啟動報 Tcl 例外，未取得設計觀測值。有效原板案例始於 `board02`。[第一次 elaboration log](baseline/elab.log) · [隔離環境的啟動 log](board01/old_early.log)
