# UDP、RF reset 與整板資料路徑審查

目前整合實繞參考為 `20656f34…`，16 setup／10 recovery、零 hold／removal／pulse。WNS／TNS −2.052／−28.177 ns。此版保留 117 子件與同源 027，納入 BRAM 21 的局部路由和三個已驗的同步首級資料預算。當前阻礙列在文末。[最新整合收據](../results/ps_board_113_integrated_three_first_stages_001/QA.json)

> 2026-11-24 註：上段的整板違例數（16 setup／10 recovery，WNS／TNS −2.052／−28.177 ns）已被從 RTL 完整重建的候選 rtl_rebuild_004 取代（WNS +0.001 ns，違例 0），見文末「RTL 完整重建（rtl_rebuild_004）」。20656f34 仍是正式參考，候選尚未升格。
> 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。

**控制架構的採用決策。** 同一版採用 TX 設定封存資格、AXM 私有 context 與有效許可、RF 本地發布 veto，以及 manager 的遠端保持與本地 PRE mask。兩個 bank 的發布裁決以實際授權及本地 veto 為準。Profile 684 個舊目標、AXM 255 個現行全來源腳、clock-valid 181 個舊目標與固定 TX 在本版雙角通過。保留原 OFDM／FFT／FIFO 介面與非同步緊急停止。[控制決策矩陣](#控制架構整合決策) · [同源 027](../results/ps_board_113_control_integration_027_review_001/QA.json) · [實繞固定腳](../results/ps_board_113_integrated_final_fixed_guards_001/QA.json)

**實體剩餘與取捨。** 16 個 setup 分成九個跨時脈控制、四個相關 ADC→DAC 的 BRAM 20 腳、兩個 RXR 及一個 TXbuildGrid。十個 recovery 來自 HPM1 五、SID1 二、PFS 二、manager 一。BRAM 21 的同源分支已轉正，BRAM 20 在限定重繞後仍由 decoder／combiner 的兩個競爭輸入限制。同版已用真實 AXI 設定、兩個 bank 及實繞停止延遲對帳在途授權。對已形成的 UDP reset 事件，只要 RF 第一緣在 DAC 本地封鎖前，仍可能完成一次合法動作。其餘停止來源與實體取樣界線見文末。[違例逐腳清單](../results/ps_board_113_integrated_three_first_stages_001/work/BOARD_FAIL.tsv) · [ADC 兩個分支](../results/ps_board_113_integrated_adc_bram_branch_001/QA.json)

目前離線開發基線為 012 `a1973ffd…`。全板有 20 個 setup、18 個 recovery，WNS／TNS −3.302／−51.893 ns，hold／removal／pulse 違例均為零。ADC→DAC 的 2,392 個 setup、2,387 個 hold 端點均通過。TX／RXR 復鐘的交易驗證及新候選見文末。 [採用版完整收據](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/adc_directed/SELECTED.json)

先前的時序比較以 **68／0／0** 的整板為參考，WNS −2.650 ns、TNS −34.987 ns，routed DCP 為 `84a5a4fcfe3e0cf23fa23d1b99e60dbc07b21a119da0d7beb516b061c0379109`。原生 UDP 與兩個 PFS RF release CLR 已完成離線驗收。新 TX 交易版為 164／0／0，停鐘後具資料隔離的 stream manager 版為 311／0／0。兩版各自在 68 的實體參考上只換一個原生子 DCP。68 版仍有停鐘 reset 後舊資料可能送到新格的缺陷。[四版同階段比較](../results/ps_board_068_transaction_portfolio_001/ROUTED.tsv) · [可攜審查包](../results/ps_board_068_transaction_portfolio_001/HELIX_BOARD_TIMING_REVIEW.zip)

本次使用 Vivado 2022.2、ZCU208 的完整實作和保存的數位刺激。實驗起點是已繞線的 347／0／0 版，UDP 整字握手版是 191／0／0。下表按 setup 加 recovery、hold 加 removal、pulse 的順序列計數。各候選的輸入 DCP 及完整 SHA 見個別 QA。

| 完整繞線 | setup／hold／pulse 違例 | WNS／TNS（ns） | 可用的證據 |
|---|---:|---:|---|
| 347 比較基準 | 347／0／0 | −3.881／−159.891 | 原 BRAM 分流、reset 分支及已知 RFDC 參考 |
| UDP 整字握手 | 191／0／0 | −3.241／−92.050 | 117 個子 DCP、全板與同版 UDP 數位接收 |
| 191 上聯合重繞 AGC A[6]、A[8]、共同輸出 | 184／0／0 | −3.241／−90.588 | RFDC 負端點 17→10，保留作資料路徑參考 |
| 191 的 placed DCP 上分流 DAC completion CE | 210／0／0 | −3.267／−61.114 | 64 個 CE 分成 16／48，保留作局部比較 |
| 191 上改接既有 emergency 記錄 | 189／2／0 | −2.650／−85.554 | 新增 2 個 removal 違例，最差 −2.630 ns |
| 117 個子 DCP 重新連結，獨立 RF 停止保持 | 189／0／0 | −2.650／−82.433 | 兩個遠端 recovery 移除，兩個真實本地解除及級間 max／min 合格 |
| 獨立 RF 停止保持，加上已核對的 AGC 三段路由 | 182／0／0 | −2.650／−80.970 | 169 setup、13 recovery，僅 ADC 同域比 189 版少 7 個 |
| 182 版上替換原生 TX 格首子 DCP | 83／0／0 | −2.650／−35.709 | DAC 同域 110→42，ADC 同域 37→6；兩個 CLR 的 10 筆 max／min 相同 |
| 83 版合併四個 RX 負載與兩個 AGC 負載 | **68／0／0** | **−2.650／−34.987** | ADC→DAC 12→0、ADC 同域 6→3，實際路由與各獨立試驗相符 |
| 83 版替換原生 ARM 比較 TX 子 DCP | 237／0／0 | −2.650／−94.612 | epoch 目標改善，`begun` 限制 106 個固定腳 |
| 68 版替換已驗證的序號上限與 ARM 比較 TX 子 DCP | 274／0／0 | −2.650／−115.858 | 107 個固定 TX 腳、126 個 ADC→DAC 端點違例 |
| 68 版單換 TX 交易裁決 | 164／0／0 | −2.650／−63.985 | 102 個固定 TX 負腳均經同一個 profile→bank valid，另有 33 個 ADC→DAC 違例 |
| 68 版單換本地 guard 的 stream manager | 311／0／0 | −3.302／−80.684 | 停鐘後資料隔離通過，169 個 ADC→DAC 違例，五個遠端 recovery 仍列入正式 STA |

182 版以 189 版 routed DCP 為輸入。先確認三段起始 PIP 集合、兩個 DSP 競爭輸入的 setup／hold 與獨立實驗完全一致，才重繞該三段。新 PIP 又與先前 184 版逐一相同。41 個時脈組中只有 ADC 同域的端點數由 44 降至 37。RFDC→AGC 由 17 降至 10（最差 −0.048 ns）。全部 2,313 筆 CDC、25 筆 critical、有效 XDC 順序與 scope、原 UDP、SID1、RF 本地十項均相同。整板 595,657 個 setup 端點有 182 個失敗，590,166 個 hold 及 183,747 個 pulse 端點均通過，最差 hold／pulse 為 +0.009／+0.129 ns。DCP SHA-256 為 `4e4f2b8179080c964cd8c30f83f6db408dacb74449b98f761f24ae1c3513ef0f`。[完整實體收據](../results/ps_board_033_rf_agc_joint_001/QA.json) · [182 個端點](../results/ps_board_033_rf_agc_joint_001/ENDPOINTS.tsv) · [可攜審查包](../results/ps_board_033_routed_review_pack_001/HELIX_BOARD_TIMING_REVIEW.zip)

| 182 版的正式分類 | 負端點 | 實際來源與終點 |
|---|---:|---|
| DAC 同域 setup | 110 | TX `read_count[12]` 到 completion／fault 108 個，FIFO BRAM 讀出 2 個 |
| ADC 同域 setup | 37 | 本地 data release 21 個、RFDC→AGC 10 個、issued-sequence 6 個 |
| ADC→DAC setup | 12 | decoder 5 到 BRAM 控制 9 個、decoder 3 到 BRAM 資料 3 個 |
| 其餘跨時脈 setup | 10 | UDP→DAC 4 個、UDP→ADC 4 個、UDP→PS0 1 個、ADC→UDP 1 個 |
| recovery | 13 | 各時脈組的 PRE／CLR，來源與時脈已分列 |

[依檢查種類、時脈及起迄分組](../results/ps_board_033_rf_agc_joint_001/FAMILIES.tsv) · [完整展開路徑](../results/ps_board_033_rf_agc_joint_001/work/FAILURES.rpt)

## UDP 驗收

Vivado 載入 117 個子 DCP，較 347 版只有 UDP 不同。新 UDP 子 DCP 為 `f4b175b0…`，雙輸入 FFT 為 `c6d75567…`，頂層為 `81ca3af5…`。191 版繞線 DCP 為 `2747e5db…`，274,320／274,320 條可繞網路完成，黑盒與 routing error 都是 0。[實際載入清單](../results/ps_board_033_udp_coherent_opt_002/LOADED_CHILDREN.json) · [UDP 實際編譯檔](../results/ps_generated_joint_xsim_027/UDP_BINDING.json) · [FFT 實際編譯檔](../results/ps_generated_joint_xsim_027/FFT_BINDING.json)

增量比對命中 99.91% 元件與 99.96% 網路。放置後實際沿用 99.91% 元件、99.84% 網路。繞線後實際沿用 99.91% 元件、99.67% 網路及 98.99% 接腳。舊 BRAM LUT4 真值表及 30／36 負載均已重建。有效 XDC 未帶入原先 3 組 LOC／BEL 與 2 筆指向同一 LUT 的 LOCK_PINS，實際 placed 元件仍位在原位置、原 BEL，reset 的 I0、I1 仍實際接 A4、A3。RX reset 支路保有全部 42 個 PIP。PS reset 網路的 877 個負載相同，1,011 個 PIP 共用，各有 9 個不同。[最終沿用](../results/ps_board_033_udp_coherent_impl_001/work/routed/REUSE.rpt) · [四個元件實際放置](../results/ps_board_033_191_dac_postplace_001/work/ORIGINAL_PHYSICAL_REFERENCES.tsv) · [同腳實體比較](../results/ps_board_033_191_fixed_physical_001/QA.json)

AXI 端保留送出的整個字，req 穿過 3 個目的時脈同步級。當第三級已為 1、目的端舊 req 仍為 0 時，下一個上升緣才一次寫入目的暫存器。最早取樣是在第一個可能接到 req 的上升緣之後再過 3 個完整目的週期，即 3 × 6.400 = 19.200 ns。內部 ACK 取自目的 req 暫存器，經 3 個來源時脈級回傳。送出端等待 ACK 上升、再下降才釋放該字。停鐘會延後取樣。ARP 的六個相位／偏斜案例在復鐘後第四及第五個邊緣分別核對發布前後的完整字。[實作 RTL](../src/helix_isac/transport/rtl/isac_udp_address_word_cdc.v) · [實際 XPM 版本與量測](../results/ps_board_033_191_acceptance_001/QA.json) · [ARP／FCS](../results/ps_board_033_udp_coherent_packets_001/REPORT.md)

64 筆資料 max-delay 都有計時，最差裕量 +18.494 ns。IP、gateway 各 32 個接點，實際 skew 為 0.791、0.630 ns。64 筆跨非同步時脈的資料 min 由 datapath-only 約束排除。req／ack 四個跨入第一級的非同步路徑，其 max、min 在 XPM 範圍內排除。八個同步級間連接各有 setup 與 hold。整個 PS0→UDP setup 群由 64／333 失敗改善為 0／333，WNS 由 −1.413 變為 +9.568 ns。[逐路徑 max／min](../results/ps_board_033_191_acceptance_001/UDP_TIMED_AND_IGNORED.tsv) · [IP skew](../results/ps_board_033_udp_coherent_impl_001/work/routed/BUS_SKEW_ip.rpt) · [gateway skew](../results/ps_board_033_udp_coherent_impl_001/work/routed/BUS_SKEW_gateway.rpt)

正式 CDC 明細由 2,376 變 2,316。移除舊式逐位同步的 64 筆 CDC-3，新增兩個字各自 req／ack 的 4 筆 CDC-3。另有 4 筆 CDC-12 更換代表起點，規則、時脈及目的腳相同，critical 共 28 筆。兩個 XPM 各帶入一筆資料 max-delay、bus-skew 及供應商 CDC-15 waiver，另有四個限定第一同步級的 false path。其他時序命令依 scope 與原順序核對一致。XDC 比對只正規化 waiver 產生時間及 scope 語法。[逐項 CDC 差異](../results/ps_board_033_191_acceptance_001/CDC_DIFF.tsv) · [逐項有效 XDC 差異](../results/ps_board_033_191_acceptance_001/EFFECTIVE_XDC_DIFF.tsv) · [原 DCP 內 XDC 身分](../results/ps_board_033_191_acceptance_001/XDC_MEMBERS.tsv)

027 的 16／16 個步驟均有終態收據。24 個 RXR datagram 組成兩格各 97,440 B，29 個 Ethernet FCS 正確，247,552 個 DAC words 完成比對。同批 raw 由 Host MATLAB 驗得 6／6 CB CRC、2／2 TB CRC 通過，完整 TB 配對到 JPEG 影格 1 與 11，逐 byte 驗得 1,305 與 1,186 B。027 使用保存的 ADC 刺激及較早 PFS 測試包裝，當前 shared-S02 RF reset 另用實際產生的 PFS 包裝驗證。[027 收據](../results/ps_generated_joint_xsim_027/RECEIPT.json) · [同批 Host 解碼](../results/ps_generated_joint_xsim_027_decode_001/REPORT.md)

## 兩個 RF release CLR

191 版的兩個 FDCE 共用同一個 active-high CLR，INIT=0、CE=1、兩級均為 ASYNC_REG。第一級 D=1，第二級 D 接第一級 Q。對 12 個實際 LUT、47 個輸入及 30 個不同來源，按各 LUT 的映射 INIT 建立完整布林函數，再分別固定每個來源為 0 與 1。每種可敏化極性均有一組在原 LUT 真值表重算的見證。以下生命期從 PL 配置 GSR 解除到下次配置 GSR 為止。[逐腳與生命期表](../results/ps_board_033_191_rf_model_001/SOURCE_LIFETIME.tsv) · [布林見證](../results/ps_board_033_191_rf_model_001/COFACTOR_WITNESSES.json) · [兩級 D／CE／CLR](../results/ps_board_033_191_census_001/work/ROOTS.tsv)

| 實際來源 | Q 上升對 CLR 的作用 | 生命期及 STA 處理 |
|---|---|---|
| watchdog sticky bits 0–6 | 推向停止 | 依次為 monitor reset、PS reset、request、stale ARM、ARM drop、timeout、heartbeat count overflow。七個 FDRE 都是 INIT0、R=0，各自已證明 Q=1 時 D=1。CE 只影響何時設起 |
| watchdog armed、兩個 ever-up、TX ctrl／RF owner fault | 可推向停止 | 五個 FDRE 的保持性逐顆驗證。armed 透過已 armed 後關閉 GPIO 輸出的路徑起作用。owner_permit 是 GPIO enable、watchdog permit 與首個 heartbeat 的組合。它沒有獨立暫存器 Q 直接進入這兩個 CLR |
| watchdog request、provider、兩個 reset event、三個 raw event | 推向停止 | 兩個 FDPE 的 D=Q。其餘五個有 C=CE=0。皆從 INIT0 由 PRE 記住事件 |
| XPM RF launch 與本地 cold guard 第二級 | 推向解除 | 本地 launch 可重新封鎖，cold guard 在真實 RF 邊緣首次升起。原版 setup／removal 分別為 +0.037／+0.868 與 +0.161／+0.843 ns。第一級至第二級 D 的 setup／hold 為 +3.676／+0.096 ns |
| PS8 硬體腳、monitor reset 產生器 | 視輸入而定 | O[63]、O[64] 與 FPD ATB IRQ[21] 為正向。O[95] 對應 pl_resetn0，與 monitor resetn 都是反向。TN[31]、TN[32] 反向，TN[63]、TN[64] 在不同輸入組合有兩種極性。PS8 子 DCP 中四個 TN 各經 LUT1 反相才進入 GPIO T。對外部可變來源保留雙向分析 |

硬體真值表的可敏化條件允許其餘來源獨立變化。對 GPIO 與 reset 的具體順序，另以原生 parent 驗證停鐘脈衝、復鐘及首次歸因。未將未觀察的 PS 軟體行為當成不可達證明。[映射 INIT、CE、reset 與各來源](../results/ps_board_033_191_census_001/work/LEAVES.tsv) · [PS8 EDIF 輸出綁定](../results/ps_board_033_191_rf_model_001/PS8_NETLIST_BINDING.json) · [實際 shared-S02 parent](../results/ps_generated_board_synth_033/SHARED_RTL/ps_pl_emergency_route_shared_s02.sv)

bit 1 在 route_028、bit 4 在 route_029 都只做過記憶體內診斷。前者收據記錄正式例外新增 0，後者記錄未寫回 checkpoint。正式 pre-place 腳本當時納入 bits 0、2、3。191 版重新驗證 bits 1、4、5、6 後，只試套各自 Q 下降到兩個 CLR 下降的 setup 例外，每個物件都要求精確命中。480 個邊緣／模式組合中，只有這 8 項從 timed 轉為 user-ignored。其餘 472 筆含全部 240 筆 min 逐欄相同。兩級內的 D 仍有計時。全板仍是 191／0／0，WNS −3.190 ns 移至 provider event。外部來源與本地解除仍各自保留。既有 bit 6 的固定分析上限 3.292 ns、下限 3.900 ns，沒有可同時達到兩個角落的單一資料延遲值。[舊 bit 1](../results/ps_board_028_watchdog_bit1_pfs_001/QA.json) · [舊 bit 4](../results/ps_board_029_bit4_rf_scope_001/REPORT.md) · [bit 6 窗口](../results/ps_board_033_watchdog_windows_001/REPORT.md) · [實際命中腳](../results/ps_board_033_191_rf_scope_001/work/EXACT_MATCHES.tsv) · [例外覆蓋](../results/ps_board_033_191_rf_scope_001/work/COVERAGE.rpt)

RF 試套收據的 CDC 等同性檢查只比較了欄名。重新比對完整列值後，2,316 筆總數、28 個 critical 與其目的腳相同，其中 ordinary-sample、UDP release 的 2 筆 CDC-12 由 bit 3 改列 bit 4。以下逐項檔案為更正結果。[完整欄位更正](../results/ps_board_033_191_acceptance_001/RF_MODEL_CDC_DIFF.tsv)

歷史 DAC XPM 候選處理 DAC 端 owner permit。PFS cold guard→D 候選改動冷啟動條件的位置。此次兩個候選都保留 RF launch XPM、原 cold guard 和最後兩級，差異在 warm stop 的保持位置。共用既有 monitor sticky 記錄的候選，在原生 PFS 包裝的 12 案與基準逐筆相符。對兩個 CLR 的 64 組真值於子網表和整板 ECO 都相同，274,318 條可繞網路全通。它將真實 RF launch recovery 改善至 +1.996 ns，cold guard 至 +2.045 ns。monitor 端 FDPE 的最差 removal 為 −2.630 ns，固定其餘項的資料延遲上限為 1.890 ns、下限為 3.947 ns。保留原 removal 判定，淘汰這個版本。第一次子網表檢查把 STA 的 C 起點誤當 Q。已在保存的子 DCP 以實際驅動 Q 重驗。第一版 ECO 完成正式 STA 後，可選的試套腳本因變數被覆寫而終止。上表採用已完成的原約束 STA。[兩個實際 RTL 的差異](../results/rx_time_tx_bram_preparation_001/BOARD_033_191_RF_RETAINED_001/CANDIDATE.diff) · [原生停鐘功能](../results/ps_board_033_191_rf_retained_001/candidate_sim/stdout) · [完整 removal 報告](../results/ps_board_033_191_rf_retained_route_001/work/raw_clr_min.rpt) · [整板 STA](../results/ps_board_033_191_rf_retained_route_001/work/TIMING.rpt)

### 原生 117 個子 DCP 的 RF 修正

原生 PFS 子 DCP `5333c76a…` 只在 RF 停止分支增加一個 INIT0 FDPE。原 emergency 同時驅動新 FF 的 PRE 和既有監控記錄的 PRE。新 FF 的 C、CE、D 都接地，可在所有時脈停止時設起，Q 會保持至下次 PL 配置。兩個最終 FDCE 都保留在 SLICE_X53Y217。RF launch、cold guard、三個 raw sticky 與新增事件共六個輸入，兩個 CLR 的 64 種組合均已在實際子設計及 routed 網表重算。[實際差異](../results/rx_time_tx_bram_preparation_001/BOARD_033_RF_TERMINAL_001/CANDIDATE.diff) · [映射、極性與驅動來源](../results/ps_board_033_rf_terminal_clean_001/work/TERMINAL_routed.tsv) · [實際位置與時脈](../results/ps_board_033_rf_terminal_clean_001_census_001/work/STOP_SITES.tsv)

手動加入單一 FF 的 ECO 遺留兩條未完整繞線的常數網路。改用獨立目錄重新連結原生 117 個子 DCP，其餘 116 個 SHA 完全相同。此版完整繞通 274,317／274,317 條，黑盒 0，四項指定 DRC 違例 0。網表匹配 cells／nets 均 99.99%。placed 實際沿用 cells／nets／pins 為 99.99／99.98／99.97%，routed 為 99.99／99.65／98.12%。189 個負端點已對帳成 176 setup、13 recovery。UDP 64 條 max-delay 最差仍為 +18.494 ns，兩字 skew 仍為 0.791／0.630 ns，SID1 的 52 筆逐欄一致，SSB words 仍是 0／+2.612 ns。[局部 ECO 的原始路由狀態](../results/ps_board_033_rf_terminal_001/work/ROUTE.rpt) · [117 個實際載入](../results/ps_board_033_rf_terminal_clean_001/LOADED_CHILDREN.json) · [原生 routed 驗收](../results/ps_board_033_rf_terminal_clean_001/QA.json) · [重用明細](../results/ps_board_033_rf_terminal_clean_001/work/routed_REUSE.rpt)

兩個 CLR 各自的 launch recovery／removal 為 +3.435／+0.074 ns，cold guard 為 +3.310／+0.124 ns，兩個本地級之間 D 的 setup／hold 為 +3.676／+0.096 ns。原生繞線 SDF 在 fast 與 slow corner 都列出 terminal PRE 最小高脈寬 275 ps。從該 PRE 已有效設起算，到兩個 CLR 的時序模型傳播為 415–870 ps，到第二級 Q 為 501–1,044 ps。上游最後一個 emergency LUT 輸出至 PRE 的 routed interconnect 另為 152–323 ps。外部物理來源能提供的脈寬仍待量測。[真實解除十項 max／min](../results/ps_board_033_rf_terminal_clean_001/work/LOCAL_RF.tsv) · [SDF 各段、corner、脈寬](../results/ps_board_033_rf_terminal_sdf_001/QA.json) · [實際停止網路](../results/ps_board_033_rf_terminal_clean_001_census_001/work/STOP_INTERCONNECT.tsv)

原本 5 個來源到兩個 RF CLR 的 10 個 setup 限定已失去結構路徑，逐一確認 fan-out、max、min 均無直達。舊 RF owner 約束的 8 個目的縮成仍連通的 6 個，新增的 XDC 文字是縮小後的原命令。有效 XDC 差集為刪 5、加 1 條 `set_false_path`。另 9 條內容及 scope 相同的 XPM 命令改變列序。依實際 `report_exceptions` 還原優先關係，兩版都列出相同的 24 組部分覆寫與 6 筆原有 invalid endpoint。CDC 2,316→2,313，critical 28→25。3 個遠端來源到 RF 第一級 CLR 的 CDC-12 移除，另外 3 個 CDC-12 的代表來源更換，目的腳各自相同。UDP、XPM、其他 fan-in 的 removal 及真正本地解除繼續受檢。[retired 10 對](../results/ps_board_033_rf_terminal_clean_001/work/RETIRED_SCOPES.tsv) · [XDC 逐命令](../results/ps_board_033_route_comparison_001/udp_rf/EFFECTIVE_XDC.tsv) · [覆寫關係與 9 條重排](../results/ps_board_033_rf_constraint_review_001/QA.json) · [CDC 逐列](../results/ps_board_033_route_comparison_001/udp_rf/CDC.tsv)

整板相較 191 版的 43 個時脈組，189 版有 41 組，8 組的報告有差異。PS1→UDP recovery TNS 由 −6.177 改善至 −2.869 ns，仍有 4 個端點。相反方向 UDP→PS1 的 TNS 由 −1.020 變為 −1.192 ns，仍是 2 個端點。274,317 條全通的 189 版 DCP 為 `536c89bf…`。在這個版本上，decoder 0／5 經 I0、I1 的 max／min 分母仍各 256，最差值與 191 版一致。DAC 108 個 owner 端點的兩個固定起點也逐對核過，最差 `read_count[12]`／`begun[9]` 維持 −0.568／−0.079 ns。[時脈組變動](../results/ps_board_033_route_comparison_001/udp_rf/GROUPS.tsv) · [189 個端點、同一組 BRAM 與 DAC 路徑](../results/ps_board_033_rf_terminal_clean_001_census_001/QA.json)

在原生 PFS、實際 DAC stop boundary 上接回同版 TX owner 和雙 bank，對照原版及 RF 保持版各 12 案。每版有 6 格在第 2 個字停止，6 格在完整 12,180 個字已發布、輸出受背壓時停止。每版共 73,092 個字由真正的 buffer 握手接受。恢復 DAC 時脈後，owner epoch 各由 1 轉為 2 一次，abort 保留各自的舊 nonce、epoch 1 與格序號 1，只有部分格設 partial。舊資料輸出、完成事件與 stale rearm 均為 0。首次擴充測試停在部分格的複合期望式。第二份將滿格與部分格拆開，逐一輸出具寬度的 bank、committed、valid 實值，再核對兩版相同的外部行為。[兩版各 12 案與身分](../results/ps_board_033_rf_epoch_002/QA.json) · [故障前與復鐘後的實值](../results/ps_board_033_rf_epoch_002/candidate_sim/stdout)

## 剩餘資料路徑

191 個端點中有 176 個 setup、15 個 recovery，已依 13 個 clock pair／path group 對帳。DAC 同域 110 個，其中 108 個的最差起點從 `begun[9]` 轉為 `read_count[12]`，另 2 個為 FIFO BRAM 讀出。固定這兩個起點分別對同一批終點量測，`begun[9]` 每個 setup 改善 0.303–0.431 ns，`read_count[12]` 每個退步 0.175–0.304 ns。ADC 同域 44 個分為本地 data-release 21 個、RFDC→AGC 17 個、issued-sequence 6 個。SSB words 的目標仍為 0 個違例，最差 +2.612 ns。[全部 191 個端點](../results/ps_board_033_191_acceptance_001/ALL_191.tsv) · [每個起點及共同終點群](../results/ps_board_033_191_acceptance_001/FAMILIES.tsv) · [444 筆固定對比較](../results/ps_board_033_191_fixed_physical_001/EXACT_PAIRS.tsv)

ADC 與 DAC 同由 MTS 的 MMCME4_ADV CLKOUT1、CLKOUT0 產生，主時脈相同，週期 4.069 ns、上升相位 0.000 ns、下降緣 2.034 ns。維持同步 STA。兩個 decoder 均經 combiner I0、I1 測至相同 256 個 BRAM EN／WE 腳。decoder 0／5 經 I0 的最差 setup 為 +0.186／+0.301 ns。經 I1 為 −0.038／−0.089 ns，各有 4／9 個負端點。四種路徑的最差 hold 依序至少 +0.487 ns。全組正式負端點為 12，其中 9 個由 decoder 5 到控制腳、3 個由 decoder 3 到資料腳。下一個受控候選應處理 I1 的共用路徑，同時追蹤這兩類終點及 I0。[實際生成時脈](../results/ps_board_033_191_census_001/work/CLOCK_PROPERTIES.tsv) · [相同 BRAM 比較](../results/ps_board_033_191_census_001/work/COMBINER.tsv) · [完整時脈展開](../results/ps_board_033_191_census_001/work/decoder5_I1_max.rpt)

目前沿用串流與 FIFO 邊界。若需在 valid／ready 路徑加暫存級，每筆 pending 資料應保存 data、valid、TLAST、格與 epoch 身分、fault。只有在目的 FIFO 的寫入握手才計入 accepted。必須核對滿載的拒收、缺格的身分與 fault、reset 清除的 pending／FIFO 數、已輸出順序及每格唯一完成事件。既有實測分母為上游交付 66,216、FIFO 接受 65,652、輸出 65,620、reset 清除 32。[既有受控緩衝邊界](RX_SID1_SSB_BOARD_TIMING.md)

DAC 的 108 條路徑共有 `grid_release`，105 條經一段 0.383 ns 的共用連線，64 條終於相同 completion CE。post-place 對這 64 個 CE 的同步 LUT 做單點受控分流，逐個驗證 LUT 真值與輸入，實際分成 16／48。放置階段全板 283／48 改為 283／5。繞線後雖然目標的 read_count、begun 固定 setup 最差為 −0.083、−0.104 ns，整板仍由 191 增為 210，WNS 亦退步。下一步優先檢討真正的 buffer acceptance 與 completion／fault 提交邊界，使一次交易的格身分、完成及錯誤決策一起登錄。[post-place 候選](../results/ps_board_033_191_dac_postplace_001/QA.json) · [代表完整路徑](../results/ps_board_033_191_fixed_physical_001/work/candidate/DAC_FIXED_max.rpt)

AGC 三段聯合候選將 A[6] 的延遲預算縮短 92 ps，使它接近已量測的 A[8] 輸入。兩者與共同 P[22]→LUT 一起解繞、設限、重繞。兩條輸入的實際 PIP 改變，共同輸出的 7 個 PIP 保持相同。固定 setup 由 −0.073／+0.018 改為 +0.061／+0.100 ns，hold 由 +1.354／+1.316 變為 +1.285／+1.274 ns。43 個時脈組只有 ADC 同域有變動，44→37 個違例。全板 CDC 逐列相同。若需處理餘下 10 個 RFDC 負端點，先按 DSP 輸入與共同暫存終點重分群，保留此組已量測的輸入路由。[四筆 setup／hold 與全板比較](../results/ps_board_033_191_agc_three_001/QA.json) · [43 個時脈組](../results/ps_board_033_191_agc_three_001/GROUPS.json)

### DAC 與 AGC 候選如何取捨

DAC completion CE 分流後，DAC 同域由 110 降至 85 個負端點，TNS −45.269→−10.228 ns。ADC→DAC 卻由 12 增至 57，TNS −0.614→−3.686 ns，ADC 同域由 44 降至 43。共有 11 個時脈組的數字變動，CDC、有效 XDC 及 SID1 的 52 筆關係相同。AGC 三段版的 184 個負端點已對帳為 169 setup、15 recovery，I[6] 在 191／184 兩版由 −0.118 改善至 −0.014 ns。其餘 42 個時脈組逐項相同。[DAC 逐組與約束](../results/ps_board_033_route_comparison_001/udp_dac/QA.json) · [AGC 逐組與約束](../results/ps_board_033_route_comparison_001/udp_agc/QA.json) · [184 個端點與完整時脈路徑](../results/ps_board_033_191_agc_three_001_census_001/QA.json)

共用 monitor sticky 的 RF 候選保留了 28 個 critical 中的 25 個，3 筆 CDC-12 消失、出現 1 筆 CDC-10，加總為 26。另有 24 筆 CDC-3 更換明細，原報告與新報告的起點、終點及說明逐列保存。此版有 2 個負 removal，已淘汰。[CDC 逐項差異](../results/ps_board_033_route_comparison_001/udp_retained/CDC.tsv) · [四個變動時脈組](../results/ps_board_033_route_comparison_001/udp_retained/GROUPS.tsv)

### 在實際讀出邊緣記住格首

`helix_tx_owner_mount` 內的雙 bank 緩衝在 `m_valid && m_ready` 且 `read_count==0` 時發出 `grid_release`。owner 在同一拍判斷 release、CP、DAC 完成與 first fault。候選在同步 BRAM 載入輸出字、選擇 bank 的同一拍記錄它是否為格首。背壓期間與資料一起保持，只有該字實際被接收時才發出 release。reset 清除標記與 valid，既有 published／sticky fault 邏輯隔離殘留資料。[實際編譯的雙 bank RTL](../results/ps_generated_board_synth_025/RTL/tx_continuous_grid_buffer.sv) · [同一版 owner 對完成與 fault 的判斷](../results/ps_generated_board_synth_025/RTL/helix_tx_continuous_owner.sv) · [候選差異](../results/rx_time_tx_bram_preparation_001/BOARD_033_GRID_HEAD_001/CANDIDATE.diff)

實際子 DCP 的 SHA `1b2d8949…` 可追至 025 的原生合成。033 保存的雙 bank RTL 與 025 真正編譯的輸入均為 `637f82f2…`。工作樹通用版的同名檔 SHA 為 `a290f49d…`。這次候選以 025 的實際輸入製作，候選 diff 的基準檔及重新連結的子 DCP 皆已保存 SHA。這組 RTL 的 16 案 XSim 在 718,132 個雙側時脈邊緣核對 10 個輸出，包含兩個整格滿載、背壓、TLAST 錯誤、部分格逾時、reset 後清除與故障注入。格長 12,180 的六格測得 73,080 個輸入與輸出、6 次 commit、6 次 release。獨立合成中，`grid_release` 的 14 個 `read_count` 起點已換成一個格首 FF，兩版均為 44 個 RAMB primitive。4.069 ns OOC 下輸出 setup +3.170→+3.706 ns，hold +0.155→+0.141 ns。這些值適用於獨立模組。[原始合成記錄](../results/ps_generated_board_synth_025/INPUT/HELIX/HELIX.runs/design_1_helix_tx_owner_0_0_synth_1/runme.log) · [16 案、兩份網表與同腳完整 STA](../results/ps_board_033_grid_head_001/QA.json)

整板比較時需固定 108 個 owner 終點，對帳 `read_count`、`begun`、新格首及同一批完成 CE／fault 腳的 max、min、群內 TNS 與負端點。ADC→DAC 分開追蹤 decoder 0／5 經 I0／I1 的 256 個 EN／WE，及 decoder 3 的資料腳。對 191 版最差 I1，decoder 0 的 3.582 ns 資料延遲中連線占 3.128 ns，decoder 5 的 3.634 ns 中連線占 3.100 ns，兩者來源與目的的時脈相移皆為 0.305 ns。這提供了先保留同步 STA、共同評估 I1 兩側連線與控制負載的依據。[decoder 0 完整時脈路徑](../results/ps_board_033_191_census_001/work/decoder0_I1_max.rpt) · [decoder 5 完整時脈路徑](../results/ps_board_033_191_census_001/work/decoder5_I1_max.rpt) · [RX 兩條 lane 與實際 FIFO 接受點](../results/ps_board_033_rx_buffer_native_review_001/REPORT.md)

已把格首候選放回產生實際 TX 子 DCP 的 module-reference 配方。新子 DCP `2c7e5d35…` 與原版的 1,036 個接腳與方向、2 個 RAMB18E2、64 個 RAMB36E2、唯一待整板連結的 FFT converter 及子 DCP 內的 XDC 位元組都相同。在實際 owner 階層，`grid_release` 的 14 個計數器起點確實換成一個格首 FF。首次查詢將 net 物件傳給需要 pin 的 Tcl 參數。已對保存的兩份子 DCP 直接查 leaf driver 並取得完整結果。[原生 TX 子 DCP 與核對結果](../results/ps_board_033_grid_native_review_001/QA.json) · [實際候選起點](../results/ps_board_033_grid_native_review_001/work/candidate_starts.tsv)

189 版整板最差端點現為 ADC packetizer 的 `latched_fault_reg` 到 UDP `issue_fault_udp_reg[0]/D`。實際 setup 要求 0.003 ns、WNS −2.650 ns、邏輯級 0、資料 0.279 ns。CDC 報告辨識為兩級 ASYNC_REG 的 CDC-3。ADC 與 UDP 的 clock-interaction 為 `No Common Clock`。前述 ADC／DAC 仍同源。packetizer 可在 reset 清除 fault，UDP 的兩級則受 session reset 控制。下一個模型核對應以故障保持、兩種 reset 先後與目的端觀察為主，量兩級間 max／min，再決定第一級是否適用單一精準的資料延遲約束。這個假說未寫入 XDC。[來源 VHDL](../results/ps_generated_board_synth_033/INPUT/fpga/IP_REPO/packetizer_sid1_1_0/src/packetizer_top_sid1.vhd) · [目的端兩級 RTL](../results/ps_generated_board_synth_033/SID1_RTL/sid1_udp_board_aggregate.sv) · [逐端點報告](../results/ps_board_033_rf_terminal_clean_001_census_001/ENDPOINTS.tsv) · [時脈互動](../results/ps_board_033_udp_coherent_impl_001/work/routed/CLOCK_INTERACTION.rpt)

### 獨立 ADC 與 UDP reset 及同批 TX owner 對照

在 182 版中，ADC fault FF 的 Q 直接進入 UDP 的第一級 D，第一級 Q 唯一負載是第二級 D。兩級都映射為 INIT0 的 ASYNC_REG。首級正式 max／min 是 −2.650／+1.187 ns，資料延遲 0.279／0.108 ns，兩個時脈無共同來源。本地級間 setup／hold 為 +6.167／+0.025 ns。較早在 1,205 個負端點版本對首級試套 4.069 ns 資料限制，首級 max 改為 +3.842 ns，首級 min 被工具列為 ignored。本地兩級均保留計時。[182 版四條展開路徑及真實負載](../results/ps_board_033_packet_fault_cdc_001/QA.json) · [舊版約束試套](../results/ps_board_033_routed_packetizer_fault_bound_001/REPORT.md)

實際整板生成的 Verilog 把 RX 軟 reset 同時接到 packetizer 的 `aresetn` 和 SID1 的 `adc_resetn`。UDP session 另由 legacy reset 與 PFS MAC reset 控制。先前原生停鐘測試的四案使用協調 reset。本輪另用實際載入的 SID1 子 DCP `e10ccc6d…` 對應的九份 RTL、原生 packetizer 及 wrapper，分別驅動這三個腳。每案都確認有一次錯誤描述器被 UDP 及 ADC 接受，停住 UDP 時脈，並在復鐘時持續提出另一筆有效描述器。[生成 Verilog 接點與編譯身分](../results/ps_board_033_packet_fault_reset_split_001/QA.json) · [先前四案與協調 reset](../results/ps_board_033_sid1_packetizer_fault_003/REPORT.md)

只重置 ADC 1 或 8 個上升緣時，來源 fault 降為 0。復鐘第 1 個 UDP 邊緣記住來源中止，第 2 個關閉原視窗，最終 flags 為 `0x90`。只重置 legacy UDP 或 PFS MAC 8 個 ADC 邊緣時，來源 fault 保持為 1，舊視窗在復鐘第 1 個邊緣失效，第 14 個觀察到同步故障，最終 flags 為 `0xc0`。四案各觀察 80 個 UDP 上升緣，新描述器在 UDP 與 ADC 端實際接受均為 0，資料及完成均為 0，協調重置後可重新開啟。[逐案輸出](../results/ps_board_033_packet_fault_reset_split_001/simulate/stdout)

027 的兩格成功波形也單獨送入舊版與格首候選的真實 TX owner 和雙 bank。兩邊每拍比較資料、TLAST、格提交、釋出、CP、DAC、fault、nonce 與 epoch；共 317,946 個邊緣。24,360 個格資料先後均被接受，另施加 2,435 拍輸出背壓。30,944 個 CP、247,552 個 DAC 轉移仍產生兩次完成，對應原波形第 848,399、972,175 拍，seq 1、2，epoch 1。此處重播的是保存的數位轉移，027 原始接收的 Host CRC 及 JPEG 收據仍各自對應原始 raw。[候選 owner 同拍對照](../results/ps_board_033_grid_owner_trace_001/QA.json) · [原批 raw 的 CRC 與 JPEG](../results/ps_generated_joint_xsim_027_decode_001/QA.json)

格首與 RF 停止合併後，也將新版雙 bank 放入同一個原生 RF epoch 測試。六個部分格各接受 2 個字，六個已發布格各接受 12,180 個字。12 筆 abort 的 nonce、原 epoch、首末 sequence、partial 與 182 版逐欄相符，復鐘後舊格輸出及完成均為 0。[格首與 RF 聯合測試](../results/ps_board_033_grid_rf_epoch_001/QA.json)

### 83 個負端點的整板與選版依據

格首版的 routed DCP SHA-256 為 `afbc4011e858f4a4f867acac63cfcabb2dd574894fa3d286007fbd4a4a013259`。117 個載入的子 DCP 有 116 個 SHA 與 182 版相同。274,314／274,314 條可繞網路全部繞通，四項指定 DRC 的違例為 0。cells／nets 網表匹配為 99.98／99.99%。placed 的 cells／nets／pins 實際重用為 99.98／99.96／99.89%，routed 為 99.98／99.51／96.89%。66 個 BRAM 負載的驅動、LOC、BEL 都與已驗收的 RF 版相同。595,660 個 setup／recovery 端點有 83 個違例，590,169 個 hold／removal 與 183,748 個 pulse 端點全數合格，最小裕量分別是 +0.009／+0.129 ns。[整板與載入身分](../results/ps_board_033_grid_owner_board_001/QA.json) · [實際放置重用](../results/ps_board_033_grid_owner_board_001/work/placed_REUSE.rpt) · [實際繞線重用](../results/ps_board_033_grid_owner_board_001/work/routed_REUSE.rpt) · [66 個 BRAM 腳](../results/ps_board_033_grid_owner_board_001/work/ACTUAL_66.tsv)

兩個 RF CLR 的 10 筆 max／min、UDP 整字的 152 筆關係、SID1 reset 的 52 筆都與 182 版逐欄一致。SSB words 負端點仍為 0，最差 +2.612 ns。987 個有效 XDC 項目的順序、命令與 scope 全部相同。CDC 有三對 CDC-12 更換代表起點，目的腳與規則相同。PFS→DAC 第一個 CLR 由 watchdog sticky bit 3 改列 armed，ordinary-sample 與 UDP release 則由 armed 改列 sticky bit 3。[SID1](../results/ps_board_033_grid_owner_board_001/work/SESSION_RESET_RELATIONS.tsv) · [SSB words](../results/ps_board_033_grid_owner_board_001/work/SSB_WORDS_OPT.rpt) · [CDC 與約束逐列](../results/ps_board_033_grid_owner_board_001/QA.json)

採用此版的主要依據是 DAC 同域 110→42、TNS −45.269→−1.532 ns，以及 ADC 同域 37→6、TNS −1.066→−0.239 ns。ADC→DAC 仍是 12，WNS −0.186、TNS −0.614 ns。也有三組收緊，UDP→DAC 的 TNS 由 −9.065 變為 −9.102 ns，PL1→UDP recovery 由 −2.869 變為 −3.182 ns，UDP→PL1 recovery 由 −1.192 變為 −1.298 ns。RFDC→AGC 的負端點 10→6，最差由 −0.048 變為 −0.147 ns，落在 I[9]。182 版的三段 AGC 繞線仍作為獨立比較參考。[全部 41 個時脈組](../results/ps_board_033_grid_owner_board_001/GROUPS.json) · [64 個 RFDC 輸出端點](../results/ps_board_033_grid_owner_board_001/work/RFDC_AGC.tsv)

固定的 108 個 TX 完成／fault 腳在 182 版全由 `read_count[12]` 限制。新格首與原先的 `begun[9]` 對每一腳均有正裕量，setup 最差 +0.522／+0.153 ns，hold 為 +0.206／+0.774 ns。40 個仍負的固定端點現由同一個 `epoch[38]` 起動。最差是到 `fault_sequence_select[1]/D`，slack −0.129 ns，共 13 個邏輯級，資料延遲 4.096 ns 中邏輯 1.525、連線 2.571 ns。下一個 TX 實驗應在實際 owner 的 arm／epoch 比對和首次 fault 決策處切分，先核對 arm 與 reset 同拍、nonce／epoch 過期、已滿兩格同拍歸還 credit、故障與完成同拍時對外通報的 sequence，再以此 108 腳驗收。[固定來源與逐腳 max／min](../results/ps_board_033_grid_owner_board_001/work/TX_FIXED.tsv) · [最差路徑與時脈展開](../results/ps_board_033_grid_owner_board_001/work/TX_worst_max.rpt) · [實際 owner RTL](../results/ps_generated_board_synth_025/RTL/helix_tx_continuous_owner.sv)

83 個端點已逐一與展開的 STA 比對。12 個出現負裕量的時脈／檢查群各自和正式 TNS 在報告捨入誤差內相符。70 個 setup 分成 DAC 同域 42（40 個 owner、2 個 FIFO BRAM 資料）、ADC 同域 6（全部為 AGC）、ADC→DAC 12、其他跨域 10。另 13 個 recovery 涵蓋 ADC raw release 2、ctrl reset event 1、startup fault PRE 1、request event PRE 1、target release 4、UDP／ordinary release 4。固定 108 腳的負 slack 逐腳加總 −45.251→−1.503 ns，108 個當前 hold 最差 +0.076 ns。14／41 個時脈組有數值或分母變動。[83 個起訖點、共同家族與完整時脈](../results/ps_board_033_grid_route_review_001/QA.json) · [108 腳配對表](../results/ps_board_033_grid_route_review_001/DAC108_PAIRED.tsv) · [每個負端點](../results/ps_board_033_grid_route_review_001/ENDPOINTS.tsv)

本版 ADC／DAC 仍由同一 MMCME4_ADV 輸出，相對波形及時序要求相同。decoder 0／5 經 I0 到同一組 256 個 EN／WE，最差 setup +0.186／+0.301 ns，hold +0.576／+0.487 ns。經 I1 的 setup −0.038／−0.089 ns，負端點分別 4／9，hold +0.685／+0.704 ns。正式 ADC→DAC 的 12 個由 9 個 decoder 5 控制腳及 3 個 decoder 3 資料腳構成。保持這兩類的同步計時，下一個實體比較應針對共用 I1 控制負載，在同 256 腳量 max／min，同時監看 I0 和三個資料腳。[兩支路原始表](../results/ps_board_033_grid_route_review_001/work/COMBINER.tsv) · [實際生成時脈](../results/ps_board_033_grid_route_review_001/work/CLOCK_PROPERTIES.tsv) · [逐項 CDC 變動](../results/ps_board_033_grid_route_review_001/CDC_DIFF.tsv)

在 83 版的獨立 Vivado 記憶體工作階段，沿用四案獨立 reset、四案協調 reset 的結果，只對 ADC fault FF 到 UDP 第一級 D 試套一個來源週期 4.069 ns 的 datapath-only 限制。該腳 max 改為 +3.815 ns，遠端首級 min 從 +1.187 ns 變為 user-ignored，整板 hold 分母 590,169→590,168。第二級 D 的 setup／hold 仍為 +6.167／+0.025 ns。只有 ADC→UDP 一個時脈組改變，CDC-3 增加 datapath-only 註記。2,313 筆 CDC、25 筆 critical 均相同。診斷值是 82／0／0、WNS −2.603、TNS −33.058 ns，新最差是 reset_block 的 peripheral reset 到 stream_manager 的 `vt_single_sync_rx_rst/dff_reg[0]/D`。正式 DCP 仍使用原有效 XDC，計 83／0／0。若將精準首級預算納入原生實作，須在 link／place／route 按同一腳複核實際 coverage 與本地 hold。[首級與本地 max／min、全板對比](../results/ps_board_033_packet_fault_model_001/QA.json) · [試套後的完整首級時脈](../results/ps_board_033_packet_fault_model_001/work/after/FIRST_D_MAX.rpt)

AGC 三條原有實體路徑已在 83 版直接讀回。A[6]、A[8] 各有 5、10 個 PIP 被替換，共同輸出原來 7 個 PIP，現在 5 個。兩個固定輸入經 P[22] 到 I[14] 的 setup／hold 分別為 +0.004／+1.306、+0.028／+1.298 ns。六個負輸出 I[5]、I[7]、I[8]、I[9]、I[12]、I[14] 的逐一完整路徑全部經 **A[13]**。最差經 P[17] 到 I[9]，−0.147 ns，邏輯 2.049 ns、連線 1.816 ns，該端點的最差 hold +0.978 ns。下一個 AGC 候選可直接處理 A[13] 及 P[17] 分支，並以六個終點的 setup／hold、原 A[6]／A[8] 固定路徑和全部 64 個端點驗收。[三組 PIP 與六個輸出逐腳比較](../results/ps_board_033_grid_agc_compare_001/QA.json) · [I[9] 完整時脈路徑](../results/ps_board_033_grid_agc_compare_001/work/I9_max.rpt)

最新審查包包含 196 份逐檔檢查 SHA-256 的本機來源，附選版說明、實際編譯 RTL、候選 diff、有效 XDC、CDC 差異與完整路徑。根目錄的 `decision.json` 可直接定位剩餘三組資料路徑和首級約束的驗收條件。[整板時序審查包](../results/ps_board_033_routed_review_pack_002/HELIX_BOARD_TIMING_REVIEW.zip) · [封包 SHA 與檔案數](../results/ps_board_033_routed_review_pack_002/QA.json)

### 83 端點版上的兩項實體對照

ADC 與 DAC 來自同一顆 MMCM，兩者週期為 4.069 ns。本輪保留兩者的 setup 與 hold，對 combiner I1 及三個 BRAM DIN 分別以當前路徑缺額設定最大延遲，以最快實體延遲及當前 hold 裕量設定最小延遲。布局、BRAM 的 30／36 負載分流及串流 RTL 沿用原版。每份報告均覆蓋 decoder 0、5 經 I0、I1 到同一組 256 個控制腳的 max／min，共 2,048 筆，另追蹤三個 DIN 的 max／min。[四個實際預算](../results/ps_board_083_rx_branches_001/work/BUDGETS.tsv) · [BRAM 路徑與全板比較](../results/ps_board_083_rx_branches_001/QA.json)

| 與 83 版同階段的完整繞線 | setup／hold／pulse 違例 | WNS／TNS（ns） | 變動的時脈組 |
|---|---:|---:|---|
| 83 版原路由 | 83／0／0 | −2.650／−35.709 | 比較基準 |
| I1 與三個 BRAM 資料腳 | 71／0／0 | −2.650／−35.094 | ADC→DAC 12→0，2,392 個 setup 最差 +0.003 ns |
| AGC A[13] 與 P[17] 到 I[9] LUT 的兩段 | 80／0／0 | −2.650／−35.601 | ADC 同域 6→3，最差 −0.147→−0.103 ns |

兩個獨立實驗各繞通全部 274,314 條網路，各僅一個時脈組變動，有效 XDC 與完整 CDC 列一致。RX 的 256 腳控制集合各分支均合格，兩個 decoder 經 I1 的合計最差 +0.027 ns，三個固定 DIN 最差 +0.236 ns。這次沿用既有功能驗收中的真實 FIFO 接受計數。原測試在滿載時上游交付 66,048 words，其中 65,540 實際寫入、508 拒收。[兩個 decoder 的完整路徑](../results/ps_board_083_rx_branches_001/work/after/COMBINER.tsv) · [固定資料腳](../results/ps_board_083_rx_branches_001/work/after/DATA.tsv) · [同一原生緩衝及滿載、reset 驗收](../results/ps_board_033_rx_buffer_native_review_001/REPORT.md)

AGC 的舊 A[6]、A[8] 與共同 P[22] 的 PIP 全部保持。對 A[13] 及 P[17] 分別改變 4／20 與 7／12 個舊／新 PIP。A[6] 與 A[8] 經 P[22] 到 I[14] 的固定 setup／hold 仍是 +0.004／+1.306 及 +0.028／+1.298 ns。第一次 driver 查詢在繞線前中止。第二次以實際共用 net segments 與完整時序路徑確認兩個接腳。[實際 DSP 與 LUT 接線](../results/ps_board_083_agc_a13_002/work/P17_CONNECTION.tsv) · [64 個輸出與三條固定路徑](../results/ps_board_083_agc_a13_002/QA.json)

### TX owner 的 ARM 比對與實際 mailbox

在產生原生子 DCP 的兩份 RTL 中，mailbox 已先保存完整指令，再發出 ARM 脈衝。候選在前一個 RF 邊緣註冊非零 epoch、完整 epoch 相符、key 及非零 nonce 的判斷，收到脈衝時仍檢查當拍的 reset、busy、armed、fault 與序號狀態。直接呼叫 owner 的預設參數保留當拍判斷。32 案兩側對照涵蓋錯誤高位 epoch、錯誤 key、零 nonce 與不同 reset 邊緣。原生子 DCP 的 1,036 個腳、2 個 RAMB18、64 個 RAMB36 與內含 XDC 相符，子網表量得 epoch[38] 對 108 個固定腳的可達數縮到 7 個。[實際 RTL 差異](../results/rx_time_tx_bram_preparation_001/BOARD_083_ARM_FIELDS_001/CANDIDATE.diff) · [32 案功能對照](../results/ps_board_083_arm_fields_003/QA.json) · [子網表報告](../results/ps_board_083_arm_native_001/QA.json)

使用保存的 027 兩格、實際 ARM 101／END 102／狀態查詢 103 與相同的背壓重播。上游交付、buffer 實收、輸出各 24,360 筆，另有 2,435 拍背壓。30,944 個 CP 與 247,552 個 DAC 轉移後，在原時間計數 848399 與 972175 完成 sequence 1、2，同屬 epoch 1。最後一次狀態回讀 completed=2。兩格 Host CRC 與影像仍引用同批 027 的原始解碼收據。[ARM／END 與兩格對照](../results/ps_board_083_arm_trace_002/QA.json) · [原始 Host 解碼](../results/ps_generated_joint_xsim_027_decode_001/REPORT.md)

### 另一個 UDP→DAC reset 接點

stream manager 的 FIFO reset 來自 peripheral reset 與已在 UDP 域同步的 GPIO 控制。兩者經 LUT2（INIT=0x8）後進入 DAC 域的兩個 FDRE，兩級均 INIT=1、CE=1、R=0。此接點有自己的 CDC-10。從實際載入的兩份子 DCP 匯出功能網表，分別拉低兩個 LUT 輸入及兩者同時拉低，每種各覆蓋 0、1、2、3 個目的時脈邊緣，另測兩來源交錯解除。脈衝內若有零個邊緣，兩級保持 11，真正的 FIFO reset 接腳全程保持 1；若有一個邊緣，原始來源解除時仍是 10，下一個邊緣才把低值送到 FIFO；有兩個邊緣時兩級都已變成 0。首份 testbench 在 FDRE 模型的 100 ps 輸出延遲前讀值，最後收據改在 201 ps 讀取。此試驗沒有送出封包。若系統須接收整段停鐘期間的事件，後續設計要保存待處理 reset，待兩域實際清除 FIFO 後才重開格交付，再以未完成的格與舊身分驗收。[已匯出的實際網表收據](../results/ps_board_083_stream_reset_001/RECEIPT.json) · [12 案及交錯解除](../results/ps_board_083_stream_reset_002/QA.json)

### AGC 的同拍架構候選

舊 024 候選把 bypass 實作成 Q8 單位增益，保留一拍輸出。已核對 022 實際合成來源、024 測試輸入、033 保存的 wrapper／AGC／AXI／divider 與 83 版載入的 AGC DCP。既有真實 divider 測過四個 lane、兩種模式各 65,536 個 16-bit 符號及 37 次 gain 變動。四顆 DSP48E2 已映射 PREG=1。對 64 個輸出逐腳反查，四個 lane 的 reset→RSTP 與 CLK→輸出可取得 STA；sample 端的邏輯 fanout 可達 DSP_OUTPUT 的 ALU_OUT，但 opt 及 1,682／1,682 條網路完整繞通的獨立設計，均未從 sample 或真正的 sequential launch 取得對應 DSP 資料捕捉的 max／min。先前以 clock 集合取得的「registered」代表路徑實際起於 aresetn。此候選保留功能與映射證據，整板選版仍依真正受計時的 RFDC 輸出。下一次架構對照須取得實際輸入到資料暫存器的 setup／hold，並同時核對 gain/bypass 對應的同拍取樣。[原功能收據](../results/ps_board_024_agc_preg_003/QA.json) · [四個 lane 的實際起迄點](../results/ps_board_083_agc_dsp_arcs_001/work/MODEL.tsv) · [獨立 routed 網表與覆蓋](../results/ps_board_083_agc_dsp_routed_001/QA.json)

### 選用 68 端點版及 237 端點 ARM 候選的取捨

從 71 版實際讀回四個 RX 分支的 PIP，均與獨立 RX 補正後相同。AGC 兩分支的原 PIP、fast／slow 延遲、hold 下限也符合先前試驗，才進行兩段重繞。最後六個 PIP 集合與各自選中的參考逐一相同。全板 595,660 個 setup／recovery 端點有 68 個違例，590,169 個 hold／removal 與 183,748 個 pulse 全合格。68 個分為 DAC 同域 42、ADC 同域 3、其他跨域 setup 10、recovery 13。有效 XDC 的 987 項依序相同，2,313 個 CDC 判定逐欄相符，含 25 個 critical。真實 RF launch recovery／removal +3.435／+0.074 ns、cold guard +3.310／+0.124 ns、第一級至第二級 setup／hold +3.676／+0.096 ns。[逐網比對](../results/ps_board_083_joint_branches_001/work/REPLAY.tsv) · [全部 68 個端點與種類](../results/ps_board_083_joint_review_001/ENDPOINTS.tsv) · [真實解除腳](../results/ps_board_083_joint_review_001/work/LOCAL_RF.tsv)

ARM 預比較改動同一份原生 TX child，其餘 116 個子 DCP 均依 SHA 核對。與 83 版比較，網表匹配 cells／nets 99.61／99.90%，placed 實際沿用 cells／nets／pins 99.55／99.19／99.36%，routed 實際沿用 99.55／99.15／98.11%。83 版與候選的 placed 結果為 182／0／0 與 150／9／0，routed 結果為 83／0／0 與 237／0／0。候選原來 9 個 hold 已修復，正式 TNS 從 −35.709 變為 −94.612 ns。兩份保留的實作都沿用原 XDC。ARM 版有兩筆 CDC-12 的代表來源從 watchdog sticky 改列 armed，目的端仍為 ordinary-sample 與 UDP release 的第一級 CLR，critical 總數 25。[placed 沿用報告](../results/ps_board_083_arm_board_001/work/placed_REUSE.rpt) · [routed 沿用報告](../results/ps_board_083_arm_board_001/work/routed_REUSE.rpt) · [全部時脈組與 CDC 差異](../results/ps_board_083_arm_board_review_001/QA.json)

| 完整繞線的固定目標 | 83 原版 | 採用的 68 版 | ARM 237 版 |
|---|---:|---:|---:|
| DAC 同域負端點／TNS（ns） | 42／−1.532 | 42／−1.532 | 108／−50.956 |
| ADC 同域負端點／TNS（ns） | 6／−0.239 | 3／−0.132 | 6／−0.239 |
| ADC→DAC 負端點／TNS（ns） | 12／−0.614 | 0／0.000 | 100／−8.632 |
| 固定 108 個 TX 腳中的 setup 負端點 | 40 | 40 | 106 |

ARM 版的 epoch[38] 到固定腳只剩 7 條最差 +1.401 ns，預比較 FF 到全部 108 腳最差 +1.263 ns。現在 99 個負端點由 `begun[14]`、7 個由 `begun[41]` 起動。最差到 `first_fault[10]/CE`，−0.723 ns，18 個邏輯級，邏輯 1.388 ns、連線 3.198 ns。實際路徑跨過 buffer 的 valid、grid_commit 與 owner 的 fault 決策。路由器在第 33 次迭代列出 TX owner 的 D[174]、D[176] 及四個擁塞 tile。這些是該次路由的觀測，個別擁塞 net 對最差路徑的貢獻仍需按網路核對。[最差 TX 展開路徑](../results/ps_board_083_arm_board_001/work/TX_worst_max.rpt) · [逐腳跨版本對照](../results/ps_board_083_timing_decision_001/PAIRED_108.tsv) · [實際擁塞名單](../results/ps_board_083_arm_board_001/work/iter_33_CongestedCLBsAndNets.txt)

下一個 TX 架構對照以 68 版作實體參考，檢查 `begun != MAX64` 經 `flow`、真正的 `take` 與 `grid_commit` 回到同拍 fault／completion 的長路徑。可在 `begun` 真正更新時同步記住已達序號上限的狀態，以 reset、MAX64−1 與 MAX64 證明一致性；同時追蹤 epoch 比較，防止重新露出 40 個原始端點。驗收須同拍核對滿兩格 credit 歸還與新首 word、故障與完成競合、nonce／epoch／sequence 及停鐘 reset。實體上仍以 108 固定腳、ADC→DAC 的 2,392 個端點、全板 TNS 與 hold 三者共同決定是否納入。兩個完整繞線的原始程序在附加 Python 統計步驟中止，這裡的分類來自同 SHA 的唯讀 DCP 與既有正式 STA。[實際 owner RTL](../results/ps_board_033_grid_native_001/work/source/RTL/helix_tx_continuous_owner.sv) · [審查包與 SHA](../results/ps_board_083_timing_decision_001/QA.json)

ARM 版 ADC→DAC 的 100 個正式違例有 97 個 decoder 5 控制端點（72 WEA、25 ENARDEN）及 3 個 decoder 3 資料端點。固定查相同 256 腳時，decoder 0 經 I0／I1 分別有 19／62 個負值，decoder 5 有 1／97 個；同一目的端經不同起點與輸入的數字不可相加。68 版在這四個集合各為 0／256。stream manager 兩個 LUT 輸入的實際來源同為 UDP 時脈，目的為 DAC，68 版首級 I0 的 setup／hold −2.603／+0.196 ns，I1 為 −2.432／+0.175 ns；本地級間為 +3.676／+0.096 ns。[ARM 的兩個 decoder 逐腳表](../results/ps_board_083_arm_board_review_001/work/COMBINER.tsv) · [68 版的六筆 reset 路徑](../results/ps_board_083_joint_review_001/work/STREAM_CDC.tsv)

ARM 版六段候選網路的起始 PIP 均等於 83 版原路由；ADC→DAC 改變的其餘連線仍使初始負端點由 12 增到 100。即使把兩項 ADC 實體改善完整移植、消除其所有負端點，單是 TX 的 106 個固定負腳就已超過採用版全板的 68 個，因此本輪停止在 ARM 版疊加路由。[六段 PIP 與當前延遲](../results/ps_board_083_arm_board_review_001/work/PHYSICAL_BRANCHES.tsv) · [交付封包的 158 份來源與 SHA-256](../results/ps_board_083_timing_decision_001/QA.json)

### TX 序號上限、stream manager 停鐘與資料身分

TX owner 的 `begun` 在 reset 歸零，之後僅在實際接受一格的首 word 時增加。新候選在同一個邊緣記住舊值是否為 MAX64−1。即使該 word 同拍造成格式故障，abort 仍帶有 MAX64 的身分。直接測試在可控的 idle 狀態植入一致的六個 64-bit 計數器，經過真正的 ready／valid 達到序號上限。涵蓋最後一格的背壓、完整 END、同拍歸還最後一個 credit、CP 錯誤否決 credit，以及故障後 warm reset。43 案、764 個邊緣、31 個輸出與原生參考一致。同一批 027 數位轉移重播得到 24,360 個接受、寫入與輸出，2,435 拍背壓，兩個完成仍在第 848,399 和 972,175 拍。[直接與 mailbox 驗證](../results/ps_board_068_sequence_limit_001/QA.json) · [027 重播](../results/ps_board_068_sequence_trace_001/QA.json)

三份原生 TX 子 DCP 的 1,036 個接腳、BRAM、FFT converter 及內含 XDC 均相符。ARM 單改版的 `begun[14]`、`begun[41]` 各可經雙 bank 真正的 `grid_commit` 到達 108 個固定腳，序號候選兩者均為 0。新 INIT0 上限 FF 經該路徑可達 108 腳，OOC 最差 setup +1.064 ns。全體固定腳的 OOC 最差仍為 −0.292 ns，起點已移到 `bridge_faults[4]`。每個 OOC 數字使用 4.069 ns 子設計時脈。[三份網表逐腳 max／min](../results/ps_board_068_sequence_native_001/QA.json) · [候選最差路徑](../results/ps_board_068_sequence_native_001/work/candidate_worst_any_max.rpt)

**stream manager 的 FIFO reset 與 PFS 的 RF release CLR 是兩條獨立路徑。** FIFO 的兩個 reset 來源都在 UDP 域，經 AND 後由 RF 域兩級 INIT1 FDRE 取樣。在已選整板的原生 stream manager 功能網表，slot A 的三個字都寫入 BRAM。RF 停鐘期間完成 warm reset，隨後經 AXI word 7 提交 slot B。六個原版案例都把三個 A 字當成 B 的完整資料交付，外部有 TLAST、slot B completion 與零 fault。單把 FIFO 改為非同步停止與本地兩拍解除，在 B 等到復鐘後才提交的三案均正確。若提早提交，三案均在 RF 停住時送出兩個 A 字，後續 256 個 UDP 邊緣內未見 TLAST 或完成。GPIO 單獨重置時均先引發舊格 fault 8，之後經 peripheral reset 才能提交 B。[實體來源與級間時序](../results/ps_board_083_joint_review_001/work/STREAM_CDC.tsv) · [原生 FIFO 的部分格與滿載](../results/ps_board_068_stream_fifo_001/QA.json) · [十二個完整描述器結果](../results/ps_board_068_stream_descriptor_002/QA.json)

新候選令 RF 端持有 FIFO reset，等待實際配置的三級輸入同步器與 reset FSM 記住請求，並核對 FIFO 的 TREADY 降低後重新升起。此 FIFO 使用 FULL_RESET_VALUE=1，寫、讀端的 reset 握手須完成才能重新提供空間。只有 RF 端確認完成，才恢復寫入並將允許訊號經兩級同步送回 UDP，放行描述器、fragmenter 與兩端握手。此依據綁定這顆原生 FIFO 的配置。最初採用同名 IP repository 模型時，其 FIFO 缺寫入計數輸出，無法展開。實際生成的 register slice 為直通配置 0，該同名來源則為 1，後續測試採用真正載入的 FIFO 模型。[候選 RTL 差異](../results/rx_time_tx_bram_preparation_001/BOARD_068_STREAM_RESTART_002/CANDIDATE.diff) · [FIFO reset 控制](../results/rx_time_tx_bram_preparation_001/BOARD_068_STREAM_RESTART_002/fifo_restart.sv)

原生子 DCP 的 487 個接腳、2 個 RAMB18E2、2 個 RAMB36E2 及內含 XDC 與採用版相符，兩者均已連結所有子模組。重新匯出此 DCP 的功能網表，對三個 reset 來源組合、提前與正常提交、部分或滿載共 12 案逐筆計數。部分格實寫 1 字，滿載實寫 17 字且連續四拍受背壓。每案 slot B 均寫入並交付三個 B 字，舊字 0、reset 期間的 B 寫入 0、TLAST 及完成各 1。六個含 side profile 的案例，真正 issue 與 consume 各 1。第二次 reset 在 UDP 停鐘前由來源 FF 實際取樣，已核對 UDP 停鐘時無新放行。外接側帶完成由測試端驅動。本地 ACK 級 OOC setup／hold 為 +6.104／+0.084 ns，跨域第一級仍受預設時脈關係檢查，OOC max 為 −0.289 ns。[原生合成與接點](../results/ps_board_068_stream_native_001/QA.json) · [合成後的十二案](../results/ps_board_068_stream_mapped_001/QA.json)

在合成後的同一顆 stream manager，用 AXI 為兩格各建立描述器，將原 027 的兩個 raw 當成輸入。以 64-bit 小端序送入並從實際輸出還原位元組。每格均有 12,180 筆 AXI 輸入接受、12,180 筆 BRAM write-enable、12,180 筆 UDP 側交付及 12 個精確 TLAST，只有一次對應 slot 的完成。每格輸出承受 5,415 拍背壓，停滯期間的 data 與 TLAST 穩定。兩份輸出逐 byte 等於當初 Host 解碼的 97,440 B。原 CRC 與 JPEG 收據沿用同一對 SHA；本次量測是串流段重播。[合成後實際輸出與雜湊](../results/ps_board_068_stream_grid_002/QA.json) · [同批 Host CRC 和影格](../results/ps_generated_joint_xsim_027_decode_001/QA.json)

117 個子 DCP 的獨立 stream manager 對照只更換這一顆子件。opt 階段全板 WNS 同為 −1.095 ns，setup 由 330／TNS −95.289 變為 332／−97.510 ns，hold 由 331,951 變為 331,961，pulse 兩版皆為 0。兩個真實 UDP 來源到 RF 兩個 CLR 仍有可達解除，peripheral 的 recovery／removal 為 −0.864／−0.560 ns，GPIO 為 −0.763／−0.614 ns。兩個 UDP CLR 的四組數值均為正。RF 回送 ACK 到 UDP 第一級 setup／hold 為 −1.095／−0.146 ns，第二級為 +5.956／−0.055 ns。有效 XDC 依序相同。CDC 筆數 2,313→2,314，Critical 同為 25；原 CDC-10 由第一級 D 移到 RF CLR，回送 ACK 新增一筆 CDC-3。這個候選可用來驗證資料隔離，仍須處理真正的解除邊緣。下一個離線設計應讓兩個來源都能在停鐘時鎖住停止狀態，僅在 RF 本地確認請求後釋放，並逐一檢查獨立時脈停住、立即再次 reset 與 ACK 回送。[同階段全板與逐條 CDC 差異](../results/ps_board_068_stream_opt_001/QA.json) · [全部 24 條 max／min 關係](../results/ps_board_068_stream_opt_001/work/candidate/RESET.tsv)

### 68 版與最新 TX 候選的正式選版

序號候選在 Vivado 2022.2 載入 117 個子 DCP，其中 116 個與參考的 SHA 相同。274,288 條網路全通，正式為 261 setup、13 recovery、0 hold、0 pulse。整板 WNS／TNS 由 −2.650／−34.987 變成 −2.650／−115.858 ns；hold／pulse 最差仍為 +0.009／+0.129 ns。網表的元件／網路匹配率為 99.64／99.91%，實際 placed 元件／網路／接腳沿用率為 99.54／99.17／99.30%，routed 為 99.54／99.08／97.50%。原 30／36 BRAM 分流的 66 筆實體對照一致，六個 RX／AGC 參考網路只有 rx1、rx2、rx3 重現 68 版的 PIP。987 條有效約束依序相同、CDC 同為 2,313 筆及 25 critical。兩筆 CDC-12 的代表起點由 watchdog sticky[3] 變為 armed，目的仍為 ordinary sample 與 UDP 第一級 CLR。UDP 152、SID1 52、本地 RF 10 筆逐欄一致，原 SSB counter 負端點為 0，最差 +2.612 ns。[選版與重用](../results/ps_board_068_sequence_decision_001/DECISION.json) · [實際六段網路](../results/ps_board_068_sequence_board_001/work/PHYSICAL_BRANCHES.tsv) · [所有 274 個端點](../results/ps_board_068_sequence_board_001/ENDPOINTS.tsv)

固定 108 個 DAC 端點中，負數由 40 增至 107，最差由 −0.129 變為 −0.779 ns。新上限旗標本身有 45 個負腳，最差 −0.070 ns。105 個最差負腳由 begun[2] 限制，兩個由 BRAM 限制。代表路徑抵達 completed[15]/CE，12 級、邏輯 1.107 ns、連線 3.570 ns，已離開先前經雙 bank grid_commit 的路線。其最大資料網路延遲為 0.714 ns，來自扇出 11 的 D[137]。110 份展開時脈報告的資料網名，與迭代 14、34 記錄的擁塞網名逐一比對，精確交集為 0。ADC→DAC 兩個 MMCM 輸出仍同源、同相、4.069 ns。全群由 0／2,392 變成 126／2,392，WNS −0.311 ns、TNS −13.807 ns。125 個由 static router 的 ctrl_reg_synch[32] 出發，到 92 個 WEA 與 33 個 ENARDEN；另 1 個由 decoder 0 到 DINADIN。對相同 256 個 BRAM 腳分別指定 decoder 0 經 I0／I1 及 decoder 5 經 I0／I1，setup 負數為 72／6／15／17。四個集合的 min 均合格。RFDC→AGC 由 3／64 變為 6／64，最差 −0.103→−0.090 ns。[固定 TX 逐腳比較](../results/ps_board_068_sequence_decision_001/PAIRED_108.tsv) · [展開時脈與資料網延遲](../results/ps_board_068_sequence_decision_001/REP_DATA_NETS.tsv) · [decoder 兩輸入 max／min 共 2,048 筆](../results/ps_board_068_sequence_board_001/work/COMBINER.tsv)

保留 68 版，結束單獨搬動比較器或重繞單腳的嘗試。下一個 TX 設計先在 68 版分清命令驗證、實際首字入列與同拍 fault／完成的優先權。在原生 mailbox 與兩份 owner 的逐拍比較，真實 END 在 phase 1 驗得序號 1，若同拍接受下一格首字，phase 2 已看到 begun=2，產生 F_END=0x200、bridge fault=8，末筆 abort 身分為 2，命令未套用。兩個相鄰案例（無首字、首字延至 phase 2）均保留序號 1、正常套用 END。三案均由外部命令與資料握手驅動。前兩次測台在 XSim 展開未使用的動態時脈 task 時失敗，移除後取得三筆完整收據。下一個設計以同一筆真正接受的事件保存 data、keep、TLAST、nonce／epoch／sequence 及 fault，並使 CP／DAC 同拍返回的 credit 與 completion 共同裁決。滿載、缺格、停鐘 reset、END 跨拍及故障驗證先通過，再對 108 個 TX、2,392 個 ADC→DAC、六個既有實體分支和全板做同階段比較。[真實 END 與入列的三個逐拍結果](../results/ps_board_068_end_phase_003/work/END_PHASE.tsv) · [三版完整時脈對照](../results/ps_board_068_sequence_decision_001/CLOCK_PAIRS.tsv)

### TX 命令與完成事件的同拍裁決

以 68 版為實體參考。mounted mailbox 在 phase 1 驗證 END 序號，固定命令欄位直到 phase 2。這段期間只有真正接受首字的邊緣會改變 begun。候選在 phase 2 觀察上一拍的 begin_event、已檢查的空序號及當前 in_flight；直接呼叫者仍使用當拍的完整序號。CP／DAC 的完成裁決先計算尚未扣除退休格的六個 stage 餘額，再由同一個通過 fault 檢查的退休事件更新 credit、completed 與 complete_event。資料路徑的 data、keep、TLAST、準備／有效握手仍同拍進入原生雙 bank。

XSim 對 262,144 組帳本 bit pattern、六種事件位元與既有 fault 的組合逐一比較，F_ORDER 判定差異 0；其中 65,536 組要求退休，32,768 組同時有格首與退休。43 個直接案例另在 764 個邊緣逐拍核對 31 個對外觀測量。原生 mailbox 六個 END 案中，序號 1 與新首字同拍仍得 fault 0x200、abort_last 2；若同拍退休的是最後一格，得到 0x220（F_END、F_HOLE）、bridge fault 8、completed 1。若還有一格在途，兩格正常連續完成；空 END 正常結束。027 重播的 24,360 個實寫與輸出、30,944 個 CP words、247,552 個 DAC words，以及序號 1、2 在 848,399、972,175 拍的完成均與對照一致。[逐拍及完整組合](../results/ps_board_068_transaction_001/QA.json) · [六個 END 案](../results/ps_board_068_transaction_001/work/END_PHASE.tsv) · [同批 027](../results/ps_board_068_transaction_trace_001/QA.json)

相同 native recipe 的三個 TX 子 DCP 具有 1,036 個接腳，RAMB18／RAMB36 為 2／64、轉換器黑盒及內含 XDC 相同。先前 274 版的 begun[2] 可達 108 個固定腳，在新網表降為 0；同組負腳由 93 降為 64，OOC 最差由 −0.292 變成 −0.013 ns，現在由 cp_words[6] 限制 completed CE。本次子 DCP 為 88a14ad6…。[原生三版 max／min 與編譯身分](../results/ps_board_068_transaction_native_001/QA.json)

### stream manager 的來源保持與 RF 本地解除

兩個實際 warm reset 來源在 UDP 域。第一個候選將來源保持到 RF 回覆，並把 reset 的撤回收在一顆 RF FDPE 的 PRE。原生控制錐的 11 個 FF、LUT INIT、CE／D／PRE 與兩個獨立時脈，產生 118 個可達狀態。10 種遠端 PRE 解除時 CE 均為 0，但 PRE 的下降邊緣仍然存在。在 117 個原生子 DCP 的整板 opt，該 PRE 的 recovery／removal 仍為 −0.660／−0.662 ns。peripheral 與 GPIO 到來源 FF 的本地 recovery／removal 分別為 +5.579／+0.140、+5.680／+0.086 ns，RF 本地到五個 CLR 各為 +3.448／+0.033 ns。這份結果保留原有時序檢查。[來源保持版完整 opt 路徑](../results/ps_board_068_stream_stop_opt_001/QA.json) · [原生 PRE 可達表](../results/ps_board_068_stream_stop_graph_001/QA.json)

下一個候選使用兩個重疊的停止來源。UDP 的 source_hold 可在 RF 停鐘時立即斷開資料流，RF 的 local_guard 由 RF 時脈更新。兩者的 OR 接到 FIFO 重啟狀態的 CLR。RF 觀察到 local_guard 已經有效才回覆來源；來源撤回時，RF 端仍保持停止。原生功能網表的輸出 LUT2 INIT=4’hE。枚舉 160 個可達狀態與 4,640 次轉移，10 種 source_hold 下降轉移都無法讓該 CLR 解除；可達的 CLR 解除均由 RF 本地時脈觸發。在此二值模型中，從來源撤回到本地 guard 下降至少經過三個 RF 上升緣。第一同步級允許各自延後取樣，實體路由差、類比亞穩態與 pulse width 另行核對。新子 DCP 的 12 個 descriptor／停鐘案例通過；兩格 027 原始輸出逐 byte 相同，各有 12,180 次實寫、12 個 TLAST 與一次完成。[完整原生狀態證明](../results/ps_board_068_stream_guard_graph_001/QA.json) · [合法來源邊緣與 12 案](../results/ps_board_068_stream_guard_mapped_001/QA.json) · [兩格回讀](../results/ps_board_068_stream_guard_grid_001/QA.json)

同一份合成後 manager 網表也接受了第二次短 reset。每次把 RF 停在指定邊緣，讓真正的 peripheral 來源 FF 送出一個 6.400 ns 的 UDP 週期。八種時點從 request 尚未獲准，到回覆已到、source_hold 下降、FIFO 重啟，以及 write_epoch_ready 再次成立。部分格與滿載格各跑八次。舊格分別實寫 1 或 17 字；全部 16 案的新格均實寫並送出 3 字、1 個 TLAST、1 次完成，舊格混入為 0。[實際控制狀態與 16 格資料計數](../results/ps_board_068_stream_guard_retrigger_002/QA.json)

本地 guard 版的 117 子 DCP 在 opt 階段有 338 個 setup／recovery、331,972 個 hold／removal，對照為 330、331,951，pulse 兩者皆為 0。五個 RF 本地解除的 recovery／removal 各為 +3.343／+0.082 ns，五個遠端來源的形式檢查各為 −0.753／−0.615 ns。兩個新增的 CDC-7 critical 位於 fifo_resetn 和 write_epoch_ready 的 CLR，舊來源到 reset 第一同步級的 CDC-10 已移除；總 critical 25→26。兩個來源 FF 到新 source_hold 的同域 PRE 仍接受 recovery 與 removal，兩個舊來源到 FIFO CLR 的直接組合路徑均已中斷。有效 XDC 的指令、順序與作用範圍相同。[44 筆完整路徑及 CDC 差異](../results/ps_board_068_stream_guard_opt_001/QA.json)

### 164 端點 TX 整板與實際資料路徑

TX 交易候選載入 117 個子 DCP，只有 TX 更換，274,341 條可繞網路全數繞通。正式結果為 151 個 setup、13 個 recovery，WNS／TNS −2.650／−63.985 ns，hold／pulse 零違例，最差 +0.009／+0.129 ns。固定 108 個 TX 腳的違例在 68、274、164 三版依序為 40、107、102 個。對 164 版逐腳追蹤，102 個皆來自 profile guard 的 rf_ever，並經過 core_permit 與實際雙 bank 的入口 valid，其中 19 條再經 grid_commit。最差為到 first_fault[2]/CE 的 14 級路徑，邏輯 1.348 ns、連線 3.088 ns、時脈偏斜 −0.044 ns。其中最慢的一段資料網扇出 128、延遲 0.427 ns。先前的 begun[2] 已離開這批最差路徑。[164 版逐端點](../results/ps_board_068_transaction_board_001/ENDPOINTS.tsv) · [完整代表路徑](../results/ps_board_068_transaction_board_001/work/TX_worst_max.rpt)

與 68 版相比，DAC 同域 42→105，ADC→DAC 0→33／2,392，後者全部來自 xbar 的 ctrl_reg_synch[32] 到 BRAM，涵蓋 21 個 WEA 與 12 個 ENARDEN。另以相同的 256 個實際 BRAM 腳固定來源，decoder 0 經 I0／I1 的負數為 6／3，decoder 5 為 0／6，四組 hold 都合格。這些數字是指定路徑，正式負端點按每腳最差起點另行對帳。六個既有實體分支中五個保住採用版的 PIP 集合，rx0 改變。網表 cells／nets 匹配率 99.61／99.90%，routed 實際重用 cells／nets／pins 為 99.56／99.03／97.47%。有效 XDC 順序相同，2,313 筆 CDC 中有三個 CDC-12 更換代表來源。[完整整板收據](../results/ps_board_068_transaction_board_001/QA.json) · [實際六支路](../results/ps_board_068_transaction_board_001/work/PHYSICAL_BRANCHES.tsv)

在 164 版的同一個 LUT 輸出，獨立限定 12 個 profile FF，對 108 個固定腳分別取得 max 與 min，共 2,592 筆。rf_ever 在配置生命期僅能升起一次，sealed 成立時 rf_ever 必為 1。放寬 seal 請求到任一健康 RF 邊緣後，6 個抽象狀態、96 組轉移仍符合此不變量。從實際資料入口看，即使排除 rf_ever 這一來源，11 個其他來源合計仍覆蓋 95 個負腳。ctrl_sync[2] 有 95／108 個負腳，最差 −0.424 ns，rf_event 有 94 個、−0.397 ns；另外八個 sticky fault 各有 14 至 88 個。12 個來源的固定 hold 均為正。首次查詢因 net 物件無法直接傳給該 Vivado 命令而中止，成功版以展開報告的 LUT 輸入、階層別名及唯一輸出核對同一條 net。[真實來源、端點與完整時脈](../results/ps_board_164_profile_cone_002/QA.json) · [2,592 筆逐腳結果](../results/ps_board_164_profile_cone_002/work/PROFILE_PATHS.tsv)

下一個 TX 架構實驗以雙 bank 真正寫入的邊緣為界。在停止或 fault 到達的當拍阻擋新寫入，以同一筆事件保存寫入銀行、data、keep、TLAST、nonce、epoch 和 sequence，再交由本地帳本裁決 commit、release、credit 與 completion。滿載又同拍退休時，必須核對是否真的接受下一格首字；最後一格 END、停鐘再啟動及 fault 與 DAC 完成同拍要各核對外部事件。先用已保存的逐拍觀測和兩格 027 比對，再決定是否重做整板。實作驗收沿用採用版的 108 個 TX 腳、2,392 個 ADC→DAC 端點與六個實體分支。


### 311 端點的 stream manager 整板

此版以 68 版為實體參考，117 顆原生子件中更換 stream manager。274,339 條可繞網路全通，293 個 setup、18 個 recovery，WNS／TNS −3.302／−80.684 ns。590,196 個 hold／removal 及 183,764 個 pulse 端點均為正裕量，最小 +0.008／+0.129 ns。網表 cells／nets 匹配率為 99.98／99.99%，routed 實際重用 cells／nets／pins 為 99.97／99.85／99.15%。原有 PFS RF 10 筆、SID1 52 筆、UDP 152 筆及 BRAM 66 個負載的驅動與位置已逐列核對。SSB words 仍為 +2.612 ns。獨立兩版的固定 ADC→DAC 腳使用同源生成時脈。此版 ADC→DAC 負端點為 169／2,392，121 個由 xbar ctrl_reg_synch[32] 起動，decoder 0／7／3／6／2 分別限制 28／9／9／1／1 個，其餘 ADC 同域有 21 個 RFDC→AGC 負端點。全板 routed 與各時脈組應分開看待。[整板逐時脈組](../results/ps_board_068_transaction_portfolio_001/CLOCK_PAIRS.tsv) · [同腳比較](../results/ps_board_068_transaction_portfolio_001/FIXED_108.tsv)

UDP 的 peripheral 與 GPIO 到來源 PRE 的 recovery／removal 分別為 +2.905／+1.600 及 +3.063／+1.484 ns。四條 request、hold、ACK、ready 進入各自第一同步級的 setup 分別為 −2.067、−2.120、−3.286、−3.302 ns，四條 min 皆有正裕量。其後各本地同步級間 setup／hold 最小 +3.633／+0.098 ns。五個 FIFO CLR 的 RF 本地解除 recovery 最小 +1.113 ns、removal 最小 +1.340 ns。五個遠端來源到 CLR 的形式 recovery 仍列負值，最差 −1.995 ns；五個 removal 皆為正，最小 +0.053 ns。整板使用原有效 XDC。[44 條 routed 關係](../results/ps_board_068_stream_guard_board_001/work/candidate/RESET.tsv) · [兩條原始 reset 別名](../results/ps_board_068_stream_guard_board_001/work/candidate/ALIAS.tsv)

補查綁定原 routed DCP 的完整 SHA `464c0add93e230debc1f9d52566826a851986a93971ce97502002e687ae1e077`。初次報表的 Tcl 把既有純量當成陣列，312 行正式 census 與 44 條控制關係已保存。修正版使用相同 DCP，在獨立程序由五個 CLR 接腳向回解析。11 個 FF 的功能、INIT、同步屬性與時脈均已核對。2¹¹ 個 FF 指派乘上 8 種 peripheral、GPIO 與返回 ready 組合，共 16,384 組，各 primitive 的每個控制輸入與五個實際 CLR 的值均與已證明的原生網表相同。[補查收據及原始 DCP](../results/ps_board_068_stream_guard_board_query_001/QA.json) · [逐項功能證明](../results/ps_board_068_stream_guard_routed_proof_001/QA.json)

五個腳共用一個 OR LUT。遠端 Q 到 LUT 輸入的路由範圍為 1,033–1,998 ps，本地為 76–142 ps。快慢角 SDF 對五個實際腳均保有 RECREM 與 CLR 高脈寬 275 ps 的檢查。把兩角 FF、路由及 LUT 的最早／最晚傳播帶入，在兩個實際 FF 時脈腳量測，local 上升至 remote 下降的必要間隔下限為 −0.788 ns，remote 下降至 local 下降的下限為 +2.060 ns。這是所需的啟動邊緣間隔；實際跨時脈相位、上電及再次非同步停止的涵蓋仍分開列管。本版保留五個遠端 recovery、實際解除的 removal 及全部本地檢查。[兩角傳播與計算方法](../results/ps_board_068_stream_guard_routed_proof_001/LAUNCH_SEPARATION.json)

CDC 由 2,313→2,321，critical 25→26。新增四筆 CDC-3、兩筆 CDC-7、三筆 CDC-15，移除一筆 CDC-10。相對 68 版，按同一時脈組、檢查種類與目的腳核對，63 個端點兩版皆負，248 個僅在 311 版出現，5 個僅在 68 版出現。decoder 0 經 I0／I1 各有 67／0 個負腳，decoder 5 各有 18／4 個，每組分母 256，四組 hold 皆通過。六條指定支路中 rx1、rx2、rx3 的 PIP 集合與 68 版相符，rx0、AGC A[13] 及 P[17] 改變。兩個新版本共 174 份代表路徑的資料網未命中當輪壅塞快照中的同名 net，仍須用實際佈局和同腳時序判斷退步成因。[CDC 逐項](../results/ps_board_068_transaction_portfolio_001/CDC_CHANGES.tsv) · [網表、放置與實際繞線重用](../results/ps_board_068_transaction_portfolio_001/REUSE.json) · [四版取捨與可重現資料](../results/ps_board_068_transaction_portfolio_001/README.md)

### 2026-11-21 真實寫入事件與 311 停鐘隔離的聯合驗證

使用 311 的合成後 stream manager，依保存的 BD 接回 M01_RF_AXIS 與新 TX 雙 bank。聯合測台在 RX FIFO 已寫 17 筆、TX FIFO 已寫 18 筆但僅 4 筆進入 TX bank 時停鐘。RX GPIO 停止回報 fault 8，TX 保留原 epoch。另施加 peripheral reset 與 DAC fence 停止後，舊部分格在 epoch 1 中止。epoch 2 兩格的 24,360 筆 TX 資料在 UDP、FIFO 接受、FIFO RAM、實際 bank 與 grid 輸出逐筆對齊。RX 兩格各 97,440 B 與 027 相同，沿用原同批 Host CRC／JPEG 收據。CP／DAC 事件由局部測台驅動，PFS 完整控制另有 12 個實際停鐘案。[雙向聯合收據](../results/ps_board_068_bank_joint_boundary_005/QA.json) · [完整逐字記錄](../results/ps_board_068_bank_joint_boundary_005/work/TX_WRITES.tsv)

修改後的同拍 F_ORDER 條件與原生 RTL 在 262,144 個二值組合相符。相同 TX RTL 的 10 個寫入案例、6 個 mailbox END 案例、12 個 PFS 停鐘案例已重驗。滿載退休與待寫首字同拍另驗 24 組，包括有效／過期 END、CP fault、buffer fault、cancel 的組合。健康且無 END 時接受新格並完成舊格，有效 END 時僅完成舊格，22 種 fault 均阻止退休。[等價比對](../results/ps_board_068_prestate_proof_001/QA.json) · [24 種同拍裁決](../results/ps_board_068_bank_joint_coincidence_001/work/COINCIDENCE.tsv)

68 原生 TX、首個 bank 收據候選、加入新 fault 裁決後，固定 108 腳的 OOC setup 違例分別為 104、108、107，群內最差分別為 −0.251、−0.959、−0.557 ns，hold 最差均為 +0.077 ns。三版各自以 12 個指定來源穿過實際 bank valid 查得 2,592 筆 max／min。新版本 105 個負腳都仍受 rf_ever 以外的來源限制。固定群最差是 CP 字計數 bit 10 到 first_fault[0]/CE，經 18 層 LUT。這輪保留完整局部證據，下一個 TX 架構實驗應分開當拍健康退休與 fault 身分發布；整板時序代價仍待量測。[原生 TX 逐腳比較](../results/ps_board_068_bank_joint_native_001/QA.json) · [穿過真實 valid 的所有組合](../results/ps_board_068_bank_joint_pair_001/work/joint_through.tsv)

同源 FF 到 121 個相同 BRAM 腳（34 個 ENARDEN、87 個 WEA）的 setup 最差由 +0.105 降至 −0.378 ns，hold 最小由 +0.693 升至 +0.904 ns。121 條 max 與 121 條 min 的邏輯支路接點全數相同；setup 的中位連線延遲增加 0.335 ns、邏輯延遲增加 0.062 ns、clock skew 差為 0.000 ns。全部 121 條 setup 路徑都經過兩段變慢的連線。從 decoder 3 的輸出到 combiner I0 為 +0.243 ns，combiner 輸出到 controlled buffer 的 fifo_0_i_1/I1 為 +0.091 ns。兩段共 +0.334 ns，是後續在 311 已知佈局上聯合調整的具體對象。相同 FF 與其同步屬性保留，須重查兩個 combiner 輸入、121 腳、2,392 腳與 hold。 [全部同腳 max／min](../results/ps_board_068_bank_joint_pair_001/BRAM_PAIRED.tsv) · [逐段對照](../results/ps_board_068_bank_joint_branch_001/MATCHED_BRANCHES.tsv) · [實際 RTL、有效 XDC、候選差異與時脈報告](../results/ps_board_068_bank_joint_review_001/JOINT_BOARD_REVIEW.zip)

### 2026-11-21 真寫入描述器與 311 資料路由

從第一個 RAM 寫入接受到最後一個 DAC 字退休，每個 slot 保存自己的 nonce、epoch 與 sequence。第二版保留 311 的停鐘隔離，通過 24 個同拍案，兩個 bank 都驗到同拍讀舊身分、再以新首字配置。第一次候選在第 14 拍漏計 release，兩格資料雖然寫完，DAC 完成仍為零。修正組合裁決後，同批聯合模擬回收 24,360 次真寫入、30,944 個 CP 字、247,552 個 DAC 字及 2 次完成。兩格 RX raw 逐 byte 對上已完成 CRC 與 JPEG 比對的 Host 解碼輸入。[首版診斷](../results/ps_board_068_descriptor_diagnose_001/edge_simulate/stdout) · [滿載同拍事件](../results/ps_board_068_descriptor_reuse_002/work/DESCRIPTOR_EVENTS.tsv) · [同批聯合驗證](../results/ps_board_068_descriptor_joint_002/QA.json)

原生子件的 107 個動態固定腳 setup／hold 全正，最差 +0.320／+0.091 ns。第 108 個 CE 接 VCC，同一 FF 的 D 為 +0.533／+0.136 ns。12 個 profile 來源仍能經實際 bank valid 到這 107 個腳。和 68 原生子件逐一比對 1,284 對相同起點、切點與終點，setup 全部改善，中位數 +0.660 ns，邏輯中位數少 3 級。CP bit 10 到最末字旗標 D 現為 +3.465 ns。Vivado 將兩個 12,180×65 bank 改映射成各 22 顆 RAMB36。映射後測試實際看到全部 44 顆寫入，兩格 027 及兩格可識別地址的資料共 48,720 個字全深度吻合。[原生路徑與綁定](../results/ps_board_068_descriptor_map_001/QA.json) · [同起終點比較](../results/ps_board_068_descriptor_native_pair_001/QA.json) · [映射後 RAM 驗證](../results/ps_board_068_descriptor_ram_001/QA.json)

在 311 網表同時重繞 decoder 3→combiner I0 及 combiner→FIFO 兩段，保留 117 個子 DCP。193 版為 175 setup＋18 recovery、hold／pulse 零違例。相較 311 移除 118 個端點、零新增，全板 WNS −3.302 ns，TNS −80.684→−68.045 ns。121 個同源 BRAM 控制腳 setup 負數 121→3，最差 −0.378→−0.057 ns，hold 最小 +0.904→+0.749 ns。ADC→DAC 全群剩 51／2,392，其中 48 個直達 BRAM DIN，另 3 個為同一 BRAM 的控制腳。已逐項核對 CDC、有效 XDC、UDP、SID1、RF reset；193 為 311 網表的實體參考。[正式 routed 收據](../results/BOARD_311_SHARED_BRANCH_QUERY_001/QA.json) · [51 條逐端點三版比較](../results/BOARD_311_SHARED_BRANCH_RESIDUAL_001/ENDPOINTS.json)

### 2026-11-21 共用 valid、第一級 CDC 與五個 FIFO CLR

在相同 117 個子件的整板 opt，描述器只替換 311 的 TX 子 DCP。68／311／描述器的 setup＋recovery 分別為 330／338／230，WNS 均 −1.095 ns，TNS −95.289／−101.633／−53.103 ns。新 TX 固定腳 107 個動態 setup 全正，最差 +0.134 ns。兩個參考的 108 個全負、最差 −0.634 ns。新候選尚有 13 個固定 hold 負裕量，另有一個接 VCC 的 CE，其 D 腳 setup／hold 為 +0.347／−0.003 ns。普通 ADC→DAC 的 2,392 個 setup 端點全正，hold 有 1／2,387 負；另外列出兩個非同步 CLR。相同順序的 XDC、44 筆 manager 路徑與各時脈起源已核對。[同階段 117 子件比較](../results/ps_board_068_descriptor_board_opt_002/QA.json) · [時脈及例外群組](../results/ps_board_068_descriptor_board_opt_002/ADC_CLOCK_PAIR_GROUPS.json)

193 的全板 WNS 來自 RF write_epoch_ready/Q 到 UDP ready_sync[0]/D。0.003 ns 邊緣要求、−2.950 ns clock skew 與 0.237 ns 資料延遲產生 −3.302 ns。Vivado 將這組 RF MMCM→GT TXOUTCLK 列為 No Common Clock 與兩級 CDC-3，同域第一到第二級仍有 +5.967／+0.132 ns。二值模型中允許四個跨域第一級分別保留上次取樣，任一時脈可停止，FIFO-ready 可變化。311 以及單一 RF 解除候選分別探索 368 與 376 個狀態，全部 2,225 與 2,261 次轉移都維持 read admission 對應當期 write-ready。實體到達時間、窄脈衝與亞穩態仍按各自的檢查保留。[193 最差完整路徑](../results/BOARD_311_SHARED_BRANCH_QUERY_001/work/candidate/ready_D_max.rpt) · [握手可達狀態](../results/ps_board_311_ready_epoch_model_001/QA.json)

311 原五個 CLR 在加入實體來源到 PRE 的延遲後，32 個再停止案例仍只交付新字，slow corner 有 6 案無法保證兩路到達先後。獨立的局部 manager 改由單一 RF Q 驅動這五個 CLR，非同步停止、兩級本地解除。12 個停鐘案、24 個映射後相位案（含原六案）及 TX 002／027 都通過。原生子件五個 CLR 的 recovery／removal 為 +3.613／+0.170 ns，兩個同步級 PRE 為 −0.467／+0.147 ns，並有 source_hold 扇出的 CDC-11。這份 manager 未載入本輪描述器整板，後續須獨立比較實體成本。[實際來源延遲與六案](../results/ps_board_311_guard_reassert_source_002/QA.json) · [新 manager 的 24 案](../results/ps_board_311_guard_sync_phase_001/QA.json) · [原生 reset 與 CDC](../results/ps_board_311_guard_sync_release_native_001/QA.json)

### 002 的故障交付窗口與 003 的同拍停止

002 已放置的聯合版有 94 setup、18 recovery、60 hold、0 removal、0 pulse。全板 setup WNS／TNS −3.302／−56.610 ns，hold WHS／THS −2.995／−12.119 ns。全數 172 個負檢查以相同時脈組、起終點與裕量對上。同域 DAC 的 56 個負 hold 內，46 個由 committed_successor 出發。全板最差 hold 是另一條跨時脈的 ctrl_poison 到 ctrl_sync[0]/D。原實體參考的 cell／net 結構匹配為 99.11%／99.62%，此輪放置後仍沿用 98.85%／98.24%。[逐端點與 65 份代表時脈報告](../results/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_PATHS_001/QA.json) · [實體重用量測](../results/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_001/work/placed_REUSE.rpt)

接回實際 TX mount、ATB 合併與 PFS 後，002 在末字 CP fault 仍記真實 RAM commit，該格的 grid、DAC、completion 都是零。但在 bank 已開始讀出、DAC 有在途字時，fault 取樣後下一個 DAC 邊緣各多接受一個 grid 與 DAC 字；下游原先背壓時也可能在 fault 後才接受舊格首字。全速時脈和其餘時脈暫停兩種情境皆重現。據此停止 002 完整 route，與 68 的 routed 時序代價仍未量測。故障當拍已發生的交易保留在收據。[八組閉環腳位](../results/ps_board_068_descriptor_fault_fence_002/QA.json) · [002 路由決策](../results/rx_time_tx_bram_preparation_001/BOARD_068_DESCRIPTOR_ROUTED_002/DECISION.json)

003 在 core 登記 fault 的同一個 DAC 邊緣使原有 retained RF stop FF 成立。八個配對案例的故障當拍 RAM、grid、DAC、commit／credit 等與 002 相同。加入 grid 格式、starvation 與 DAC 缺拍共 11 個 fault，隨後 88 個採樣邊緣 grid／DAC 皆零交付，舊 epoch、nonce、sequence 仍歸入原 abort。健康格完成 12,180 字寫入及讀回、15,472 個 CP、123,776 個 DAC 與一次 completion。測試採用實際 mount／PFS 的數位腳位，RF 側由已建立的 profile 和 ARM 狀態起跑。[新候選差異](../results/rx_time_tx_bram_preparation_001/BOARD_068_DESCRIPTOR_TX_003/PARENT.diff) · [故障與健康收據](../results/ps_board_068_descriptor_fault_fence_004/QA.json)

003 原生 DAC 最差 setup／hold 為 +0.905／+0.061 ns，107 個動態 TX 腳 +0.915／+0.077 ns，原 CE 的實際 D +1.031／+0.150 ns。原 RF retained FF D 的 setup 從 002 的 +2.913 ns 變為 +0.905 ns，hold +0.091→+0.094 ns；此時它是該域最差 setup，為 13 層邏輯。003 的 64 顆 RAMB36 加 2 顆 RAMB18 經映射後全深讀寫 48,720 字，1,607,760 次原語地址與資料核對全部通過。[003 原生時序](../results/ps_board_068_descriptor_native_003/QA.json) · [66 顆 RAM 的資料、位址及背壓](../results/ps_board_068_descriptor_ram_003/QA.json)

193 routed 參考的 RFDC wrapper 在硬 DAC 端直接接收 64 個 DATA_DAC0；TVALID 輸出仍被 TX 內部觀測，wrapper 僅宣告該輸入。在資料原先為 1、需歸零的條件下，追蹤 RF sticky FF 經 PFS 到本地介面最後資料閘。慢角從來源 C 到兩個 CLR 的已知延遲合計 2.6493 ns，尚缺一個反相 XPM assertion arc；代入其正緣模型的 0.174 ns 時為 2.8233 ns。再計末級 CLR→Q 及資料路由，64 腳得到條件最大 5.3554～6.2190 ns。即使略掉未確認的 arc，仍為 5.1814～6.0450 ns。這裡的比較基準是 4.069 ns 名目週期，真實 setup／hold 要由發送與取樣兩端的時脈及器件檢查校正。193 沿用舊 TX 子件，此量測支持檢查保留同一顆 RF sticky FF、就地關閉資料與 reset 的候選。[實際 64 個資料腳與 LUT 極性](../results/ps_board_193_tx_stop_aperture_001/QA.json) · [逐位元慢快角](../results/ps_board_193_tx_stop_aperture_001/DATA64.json)

同配置 PFS 聯測以原生 watchdog、產生的 GPIO reset 分支、映射後 311 manager、真實 TX mount 和原生 config lifetime 驅動。003 與 004 的兩格各自在同一 epoch 1 完成 24,360 次真寫入、30,944 CP、247,552 次 DAC 握手和兩個 completion。期間 RX-only GPIO 使第三個 slot 101 在 17 次真寫入後留下 fault 8 與 pending，61 個 DAC 邊緣後 RX FIFO 再次 ready，舊 slot 零輸出。最後以 FPD ATB 在停鐘時觸發終端停止，恢復全部時脈並嘗試 GPIO rearm 後觀察 275 個邊緣，TX bank、grid、DAC 與額外 completion 皆零。CP 測台刻意持續提供 valid／ready，直通腳仍顯示 275 次握手，兩個實際 IP 的 reset 線維持低。先前直接驅動 owner_run 的 epoch 1→2 仍是元件刺激；實際終端 PFS 在本配置保持停止。[003 系統邊界](../results/ps_board_068_descriptor_pfs_session_003/QA.json) · [004 系統邊界](../results/ps_board_068_descriptor_004_pfs_session_002/QA.json)

004 以同一顆配置生命期 RF sticky FF 的 Q 配合原 reset 狀態，就地關閉 grid 和 DAC 介面。11 個原 fault 案的 99 個觀測點與 003 相同；當中央停止線刻意保持健康時，本地 Q 能將原為全一的 64 位資料、KEEP、LAST、VALID、READY 及界面 release 關閉。另以本地 Q 為零、全部時脈停止，遠端 ATB 仍可獨立停止。原生合成 DCP `a8b95fc4…` 的直接組合 fan-in 涵蓋 64／64 個 DAC 資料輸出以及所有 13 個介面控制與 keep 腳，前一版為 0／64 和 0／13。原生 DAC 最差 setup／hold +0.590／+0.061 ns，107 個固定 TX 動態腳 +0.600／+0.077 ns，RF retained D +0.590／+0.093 ns。實際最末 LUT 腳與 RFDC 接收時脈仍需由同版整板驗收。[004 的實際七個來源](../results/rx_time_tx_bram_preparation_001/BOARD_068_DESCRIPTOR_TX_004/SOURCES.json) · [本地與遠端隔離案例](../results/ps_board_068_descriptor_fault_fence_007/QA.json) · [原生 77 個輸出的對照](../results/ps_board_068_descriptor_native_004/QA.json)

以 193 的實際 RFDC 原語補齊取樣條件。64 個 DATA_DAC0 腳各有真實 FABRIC_CLK setup／hold timing arcs。將 source C、目的 clock insertion、器件 setup／hold 與 uncertainty 合併，並以零跨來源 CPR 計，下一個上升緣可用 4.438～4.492 ns。已知段先省略反相 XPM 延遲，64／64 仍超出此窗口 0.6924～1.5799 ns；納入條件延遲時 0.8664～1.7539 ns。同拍 hold 的重建最小裕量為 +2.4498 ns。OFDM 六個邏輯切點觸及 37 個不同 FF 的 48 條路徑，條件下一拍 44／48 負，最差 −0.6286 ns。193 的 fault FF 要經非同步 reset 級才達硬資料腳，這是逐段重建的 aperture。004 直接路徑可用同一個網表正式查 rising stop 到 falling data 的 setup 與 hold。[取樣窗口與零 CPR 計算](../results/ps_board_193_tx_capture_aperture_001/APERTURE_CLASSIFICATION.json) · [每個實際接收腳](../results/ps_board_193_tx_capture_aperture_001/APERTURE_ROWS.json)

### 004 的整板 opt 與真實 DAC 同拍退休

004 使用 117 個原生子件，TX 以外的 116 個與 311 隔離基線相同。整板 opt 的 setup／recovery 為 230，WNS −1.095、TNS −53.103 ns，與 002 的同階段結果相同。68 參考在同階段有 330 個，WNS −1.095、TNS −95.289 ns。004 的 hold／removal 為 332,477，WHS −0.762 ns，pulse 零違例。107 個 TX 動態腳的 setup 最差 +0.261 ns，12 個 hold 為負。常數 CE 所在 FF 的 D 為 +0.474／+0.011 ns。[004 實際 117 個子件與逐腳結果](../results/ps_board_068_descriptor_board_opt_004/QA.json)

從 retained fault Q 上升追至 64 個 RFDC DATA_DAC0 下降，在同一個 FABRIC_CLK 模型下，下一拍 setup 最差 +2.924 ns，同拍 hold 21／64 負、最差 −0.021 ns。正常原始字的下降 setup／hold 最小 +2.717／+0.039 ns。OFDM 六個 valid 切點實際通往 37 個 FF 的 48 條分支，fault 路徑的 setup／hold 最差 +2.438／+0.094 ns。全數 64 個 DAC 及六個 OFDM 末級 LUT 都有 fault Q 的實際輸入，truth table 在故障時逐一夾零。此處為放置前估計。[完整取樣分母及極性](../results/ps_board_068_descriptor_capture_opt_004/QA.json)

六個滿載情境使用正式格長。每案先實寫兩格 24,360 字，在第一格的第 123,776 個 DAC 字被接受時，同拍提供第三格首字。健康且無 END 時，該首字真正寫入 bank 0，退休序號 1，同一個描述器 slot 改存序號 3，序號 2 保留。合法 END 歸還一個 credit 並阻止新首字。CP 錯誤、錯誤 END 及其組合的四案共檢查 32 個後續緣，舊 nonce／epoch 及 abort 範圍 1–2 保留，額外寫入、grid、DAC 與 completion 均為零。兩份初版測台的複合斷言與實際欄位相衝，最終收據改以獨立逐欄位比對並追完故障窗口，使用同一套 RTL。[完整格長的同拍證據](../results/ps_board_068_descriptor_004_mount_turnover_003/QA.json)

004 opt 的 2,321 筆 CDC 明細有 27 筆 Critical，002 為 26 筆。在相同的 RFDC 同步器首級 D，原 release 最後級 Q 直達的 CDC-3 變為本地 sticky 與 remote release 組合產生的 CDC-10。這個四級同步器會控制 POR、等待事件和 DAC ready 回授。原 IP 的 false path 只針對第一級，三組後續級間時序均保留。005 局部候選把 RFDC 的 clock-valid 接到專用 DAC FF，OFDM 與 UPS 繼續使用原本的立即停止。005 的 027 兩格及停鐘後 275 個邊緣均通過。依正常啟動的測台時序，專用 Q 比原 release 晚 4.069 ns，接上真實 RFDC XPM 的 100 MHz 目的端在第一個有效 DAC 字之前已看到有效。[逐項 CDC 差集](../results/rx_time_tx_bram_preparation_001/BOARD_311_SHARED_BRANCH_DESCRIPTOR_004/OPT_CDC_002_004.json) · [四級同步器及下游](../results/ps_board_004_rfdc_clock_valid_003/QA.json) · [005 同批數位與停鐘驗證](../results/ps_board_068_descriptor_005_pfs_session_001/QA.json)

### 005 的單一 clock-valid 來源與 RFDC READY 回授

在 36 組公開的冷啟動刺激中，RF 端 profile guard 每案都實際接受 AW 與 W 各一次，當時尚未 ARM。v32 於 1,236,142 ps 讓遠端 release 及本地 retained fault 在同一個 DAC 緣上升。004 的零延遲功能模型未觀察到可計寬的脈衝。另兩案遠端早放行一拍，004 的管理輸入高了 4.069 ns。005 的專用 source FF 在這三案都維持零。原生綜合後唯一輸出 driver 是 INIT=0 的 FDCE/Q，D 的 setup／hold 為 +0.590／+0.101 ns，CLR 的 recovery／removal +3.439／+0.254 ns。68 版對照的 12 個來源仍能通到全部 107 個 TX 動態腳，005 原生 setup／hold 最差 +0.600／+0.077 ns。[合法 AXI 交付與同緣觀察](../results/ps_board_004_rfdc_classification_001/QA.json) · [005 原生 FF、時序與 1,037 個埠](../results/ps_board_068_descriptor_native_005/QA.json)

再將 TX 的 DAC READY 接回生成的 RFDC 路徑。測台使用實際 DAC0 POR 狀態機、指令 ROM 的 E/F 時鐘等待與完成、100 MHz 的 clock-valid 同步、done 資格與回送 DAC 時脈的 XPM。供電和 PLL 健康是數位刺激的前提。POR done 在 2.275 µs 上升，DAC READY 在 2.301019 µs 上升，首個 DAC 資料到達在 353.891102 µs。兩格合計 247,552 筆 DAC 及兩次完成，全部 TX 真寫及描述器事件與 004 相同。停鐘 ATB 當下立即遮住資料，復鐘後 POR 退回等待。275 個觀測緣沒有新增寫入、grid、DAC 或完成。005 的六個滿載退休案例也與 004 保持逐欄一致。[RFDC 實際 READY 閉環與兩格 027](../results/ps_board_068_descriptor_005_rfdc_return_001/QA.json) · [滿載同拍逐欄比對](../results/ps_board_068_descriptor_005_mount_turnover_001/QA.json)

005 的 66 個 BRAM 原語型別、參數與所有 pin 都和 004 一致。379 個其他已映射 cell 中有 11 個 read-counter LUT 重排。在所有通向未改邏輯的八個輸出上窮舉 16,768 組輸入，實際 Boolean 值完全相同。兩個外部 bank 控制 LUT 及所有 bank 模組接線也一致，因而沿用 004 的完整深度 RAM 測量。[原語逐腳身分](../results/ps_board_068_descriptor_005_ram_binding_001/QA.json) · [網表邏輯等價](../results/ps_board_068_descriptor_005_ram_logic_001/QA.json)

004 保留放置網表供硬端點時序與共同的 OFDM／UPS reset 量測。完整 routing 停在可達的 RFDC 管理 CDC-10。005 專用管理 FF 的接線另由相同 116 個子件的正式整板連結檢查。[004 完整繞線選擇與未關閉條件](../results/ps_board_068_descriptor_004_route_decision_001/QA.json)

### 2026-11-21 交易與停鐘放行的放置及原生結果

004 放置後為 85 setup、18 recovery、36 hold、零 pulse，WNS／TNS −3.302／−55.937 ns。002 同階段為 94、18、60、0，WNS／TNS −3.302／−56.610 ns。兩版共 204 個相異的違例項目，其中 107 個都違例、65 個在 004 消失、32 個在 004 新增。DAC 同域 hold 有 54 個恢復，另外 32 個新生。兩版固定 ADC→DAC 的 2,392 個 setup 腳仍有 51 個負裕量，最差 −0.450 ns。004 的 107 個 TX 動態腳為 +0.369／+0.042 ns，另查常數 CE 所對應的 D 為 +0.527／+0.186 ns。[固定起訖比較及完整 clock 報告](../results/ps_board_068_descriptor_place_pairs_004/QA.json)

004 的冷啟動同拍情境可達。放置後，舊放行邏輯到達 OFDM／UPS 的 13,274 個暫存器，其中 12,949 個 FDCE CLR、8 個 FDPE PRE。275 ps 庫脈寬是元件要求。若假設當時的資料位元為 1，保存的 fast／slow 模型各有 19／18 個硬 DAC 腳存在遠端 release 先抵達的同角落樣點，最長相差 54／71 ps。這些是逐腳靜態延遲及重合條件；實際錯取樣仍未知。005 新增專用 RFDC 狀態 FF 後，OFDM／UPS 的公共 reset 仍由舊組合邏輯驅動。006 將同一個合格 FF 的 Q 接到公共 reset。[全部目的腳、模型與條件](../results/ps_board_004_cold_reset_per_pin_001/QA.json) · [005 真實頂層接線差集](../results/ps_board_068_descriptor_board_opt_005r3/GRAPH.json)

006 同版通過 36 個冷啟動、14 個停止／故障、六個正式格長同拍案例。36 案中的一案在 ARM 前讓兩個來源同緣上升，兩案只隔一拍，三案的公共 release 與 RFDC 狀態均維持低。健康啟動時，兩者都較原遠端 release 晚 4.069 ns。兩格 027 的帳本有 24,360 次真寫、30,944 次 CP、247,552 次 DAC READY 握手、兩次完成。終端 ATB 停鐘後觀察的 275 個 DAC 緣沒有新握手或完成。供電與 PLL 健康、ARM／END 交易輸入及標記 DAC 字由測台提供，DAC0 POR 的 E/F、同步器及回送 READY 使用原生模型。兩格 RX raw 逐 byte 等於 027 的 Host 解碼輸入。[006 同版四組收據](../results/ps_board_006_common_release_local_001/QA.json)

006 原生 DAC 的公共 reset 與 RFDC 狀態均來自同一個 INIT=0 FDCE/Q。FF 的 D 為 +0.924／+0.101 ns、CLR 為 +3.522／+0.213 ns；107 個 TX 動態腳為 +0.934／+0.077 ns，第 108 個的 CE 固定為高，其 D 為 +1.159／+0.150 ns。編譯後的 bank 改用 44 個 RAMB36E2，005 使用 64 個 RAMB36E2 與 2 個 RAMB18E2，須分別查核原語接線。原生分析的 RFDC、OFDM、UPS 負載由整板階段另計。[原生映射、來源與 78 個介面腳](../results/ps_board_068_descriptor_native_006/QA.json)

006 健康放行時 Q 上升，全停鐘時 remote CLR 能讓 Q 下降。資格 FF 的 D 及原 sticky FF 的 D 經過 16,384 個組合核對，兩者互補。Q 回自身 D 的四種方向都有原生時序，保留上升、下降與非同步解除檢查。006 對照 68，12 個來源乘 107 個動態腳的 1,284 組 setup 路徑全部改善，中位 +1.121 ns 與少五層邏輯；對 005 為 +0.171 ns 與少一層。實際 core_permit、owner permit 與 bank_write 切點都仍可到 107 腳，grid_commit 到其中 34 腳。邏輯綜合將名為 bank_write 的 net 與 RAM WEA／EN 分成不同支路。006 原生全深測試在 48,720 個寫入及讀回逐拍核對實際腳，涵蓋 194,880 個有效寫入切片、194,880 個讀取切片及四次 commit／receipt／release／TLAST。該測台的輸入是預先授權的 owner valid 與 commit 許可。[附完整時脈的 68／005／006 配對](../results/ps_board_006_profile_compare_001/QA.json) · [各控制切點及 128 個物理 RAM 控制腳](../results/ps_board_006_profile_through_002/QA.json) · [44 顆 RAMB 的全深收據](../results/ps_board_068_descriptor_ram_006_003/QA.json) · [可達方向與回授假設](../results/ps_board_006_common_feedback_logic_001/QA.json)

005 與 004 在整板 opt 都有 230 個 setup／recovery，WNS −1.095 ns，TNS 分別 −53.069 與 −53.103 ns。實際 RFDC clock-valid 首級的規則由 CDC-10 Critical 變成 CDC-3 Info，另一個 CDC-12 的目的腳相同、代表來源改變。985 條有效 XDC、stream manager 的 44 筆 reset 時序及 145 個 DRC Warning 全數逐項相同。005 只分離管理狀態，因此停止在 opt。004 的放置結果保留了舊 OFDM／UPS 兩源冷啟動的逐腳證據。004 的 64 個硬 DAC 資料腳確認 fault setup／hold +1.499／+0.738 ns，48 條 grid 支路的 fault setup／hold +1.990／+0.247 ns。[005 整板 opt](../results/ps_board_068_descriptor_board_opt_005r4/QA.json) · [CDC 全差集](../results/ps_board_068_descriptor_board_opt_005r4/CDC_NORMALIZED.json) · [004 硬接收腳放置時序](../results/ps_board_068_descriptor_capture_place_004/QA.json)

006 整板 post-opt 的新公共 FF 在 OFDM、UPS、RFDC 外部及管理同步首級均是唯一來源。直接負載 13,957 個、沿組合網路可達 16,241 個終點。Q 升與降到 64 個硬 DAC 腳的 setup／hold 最差同為 +2.773／+0.035 ns，到 48 條 grid 分支同為 +2.383／+0.134 ns。12,957 條非同步解除均有 recovery／removal，最差 +3.273／+0.120 ns。30 個未出現在全群時序查詢的腳另逐腳核對，其中 28 個 RAM WEA bit 在當前寬度沒有對應時序 arc，兩個 XPM 首級 D 由原有精確 false path 涵蓋。整板 setup／recovery 230，WNS／TNS −1.095／−53.103 ns；107 個動態 TX 腳的 setup 最差 +0.767 ns，hold 有 12 個負腳、最差 −0.062 ns。新 FF 自己的 D hold 為 −0.038 ns。這些都是放置前的估計，遠端停鐘 assertion 的 CLR→Q 延遲須與本地時脈的 C→Q 路徑分開量。005／006 的 CDC 逐項核對相同、145 項 DRC Warning 詳情相同。[實際子件及整板時序](../results/ps_board_068_descriptor_board_opt_006/QA.json) · [完整扇出與角落](../results/ps_board_068_descriptor_board_opt_006/FANOUT_QA.json) · [30 個腳的庫模型與例外](../results/ps_board_068_descriptor_006_pin_review/QA.json)

完整 006 原生 TX 網表以真正的 TGP／TCC AXI 和原 OFDM、UPS AXI-Lite slaves 執行 profile 寫讀、seal、bootstrap、ARM 與 END。原生 cfg converter 的 42 埠空模組綁回原生成件後，其餘原語均保持原貌。從物理 RAM 的 WEA／EN 觀察 24,360 次實寫，對照 452 個合成 FF。兩組 descriptor 的有效身分位元合計比對 94,952,448 次，實際兩個 DAC 尾拍在第 123,776／247,552 筆觸發，valid 由 11→10→00，completed 由 0→1→2。測台供給 PFS 允許／停止、已標記的 DAC 字與 CP。另一實例在第 17 字後停鐘並維持非零 DAC 輸入：101 ps 的資料、valid 仍為高；UNISIM 模型的三個 FF 在 100／200／300 ps 清除，復鐘後 275 緣均無新寫入或交付。此時間觀察採用無 SDF 的原語模型。[真正 AXI 與完整網表逐事件收據](../results/ps_board_068_descriptor_mapped_session_006_002/QA.json)

005 與 006 的有效 XDC 輸出分別是 985 與 947 條。39 條 ASYNC_REG 在 006 被序列化成一個 list；展開後原指令順序相同，兩份 DCP 的 39 個 FDRE 唯一命中，逐一確認時脈與 ASYNC_REG=true。兩份原生報告的 465 個 exception 先後、優先權與狀態相同，435 個有效、24 個既有部分覆寫、6 個既有無效。005→006 的 CDC 2,321 筆逐項一致。[編譯後同步單元](../results/ps_board_068_descriptor_006_xdc_semantics/QA.json) · [原生例外與優先權](../results/ps_board_068_descriptor_006_xdc_semantics/NATIVE_EXCEPTION_COMPARISON.json)

### 006 整板放置與繞線判準

006 放置為 112 個 setup／recovery、89 個 hold、零 pulse，WNS／TNS −3.302／−58.511 ns，WHS／THS −2.995／−11.727 ns。其 placed DCP 的 SHA-256 為 `6712c27fd2d32a9529d180da9ba79497d760eb67845b02edaef5a5b15c947a9d`。Vivado 的增量 RuntimeOptimized 覆蓋命令列 ExtraTimingOpt，002、004、006 均如此。匯入前的匹配率是 cells 99.08%、nets 99.62%；實際重用是 cells 98.81%、nets 98.15%、pins 96.44%。十個指定分支的 PIP 各自完全等於 193 donor。原彙整程式將未計時 UDP 路徑的空值轉成十進位數時中止；以既有報告補收，保留全部 152 筆，80 筆有時序、72 筆由既有例外涵蓋，Vivado 放置與查詢各只執行一次。[終態與補收](../results/ps_board_068_descriptor_006_placed_recovery_002/QA.json)

與 004 相比，共 234 個曾違例的腳，106 個持續、33 個恢復、95 個新生。新生的九個 setup 包括六個 RAM 讀到 OFDM（七層 RAM cascade 加兩層 LUT）、兩個公共放行至寫入控制、以及一個 UDP command_fault 至 DAC peer_sync 首級。最差 RAM→OFDM 為 −0.106 ns，其中邏輯 2.589 ns、連線 1.251 ns；兩個寫入控制最差 −0.015 ns，連線 2.768 ns。新生 hold 86 個，已恢復的 33 個也都是 hold。兩個來源的本地 public D setup／hold 最差 +0.079／−0.002 ns，全核對的 107 個 TX 固定腳為 +0.053／+0.042 ns。ADC→DAC 2,392 個 setup、2,387 個 hold 的起訖與裕量逐列相同，AGC 仍有 21／64 負腳，原 18 個 recovery 也逐腳相同。[全板違例配對](../results/ps_board_068_descriptor_place_pairs_006/INTERPRETATION.md) · [九個新增 setup 的實際路徑](../results/ps_board_068_descriptor_place_pairs_006/NEW_MAX_BUDGET.json)

公共放行 Q 到 64 個硬資料腳的雙向 setup／hold 為 +1.112／+0.857 ns，48 條 grid 分支為 +1.879／+0.355 ns。遠端非同步停止另從 remote Q 下降起算，經公共 FDCE CLR 到硬 DAC 的 fast.min 為 1.460–1.675 ns、slow.max 為 2.985–3.350 ns。四個代表網路在放置後仍標為 CONFLICTS，外部低有效 CLR 的下降沿缺直接 SDF IOPATH；報告保存實際反相、原生內部弧與條件。九個新 setup 及本地 D hold 具有可辨別的連線延遲，且同一完整網表已有必要的停鐘與交易功能收益。據此採用單次完整 route 直接量測這些腳、89 個 hold 和所有既有 reset。[停鐘非同步傳播](../results/ps_board_006_remote_assert_place/REMOTE_ASSERTION.json)

### 006 完整繞線與選版

006 以實際 bank 寫入建立格身分，保留 311 的停鐘隔離，通過局部故障、滿載交接與兩格資料核對後執行一次整板 route。Vivado 增量流程實際採用 RuntimeOptimized，命令列指定 NoTimingRelaxation。275,993 條可繞網全數完成，路由錯誤為零。routed DCP SHA-256 為 `237593621c84afb53e42946d811c24730ca777acb0cf0cc935143816a0811319`。原 Host 比對器讀到 193 歷史表缺少 family 欄時中止。保留原收據，按 mode 與目的腳確認兩版各 242 筆唯一對應，再從同一批 Vivado 輸出補收。[單次繞線原始收據](../results/ps_board_068_descriptor_routing_review_006/RECEIPT.json) · [補收與完整時序](../results/ps_board_068_descriptor_006_routed_recovery/QA.json)

| Routed 整板 | Setup | Recovery | WNS／TNS（ns） | Hold／removal／pulse 違例 |
|---|---:|---:|---:|---:|
| 68 時序參考 | 55 | 13 | −2.650／−34.987 | 0／0／0 |
| 193 保留 311 manager 的實體參考 | 175 | 18 | −3.302／−68.045 | 0／0／0 |
| 006 實際寫入身分與公共放行 | 118 | 18 | −3.302／−62.403 | 0／0／0 |

006 的 placed 89 個 hold 端點和原弧均通過，最差 +0.030 ns，全板最差 hold +0.003 ns。相對 193 有 111 個同目的腳、同時脈組仍違例，82 個轉正、25 個新生。原 18 個 recovery 仍負，最差 −1.995 ns。全板 WNS 位於 stream manager 的 write_epoch_ready→ready_sync[0]/D。ADC→DAC 保留 2,392 個 setup 查詢，47 個負、最差 −0.478 ns。RFDC→AGC 有 6／64 個負、最差 −0.063 ns。10 個實體觀測腳的 8 條不同網中，6 條 PIP 集合完全相同。網表 cells／nets 匹配率 99.08%／99.62%，實際 cells／nets／pins 重用率 98.81%／97.67%／95.03%。006 的 placed 與 routed CDC 的 2,321 筆逐項相同。對 193 同有 26 筆 Critical，3 筆新增、3 筆移除，涉及 RFDC clock-valid 首級來源及兩筆 watchdog 代表起點。[同階段三版逐腳對帳](../results/ps_board_006_routed_comparison_001/ROUTED_COMPARISON.md)

12 個 profile 來源仍經 core_permit 可達 107 個動態 TX 固定腳。指定來源的 1,284 組 setup／hold 全部通過，最差 +0.439／+0.444 ns。開放所有起點時，34 個固定腳均由 write_count_reg[12] 經 bank_final_slot 限制，另有同一起點達到 rf_owner_fault/D。最差路徑為 −0.246 ns，十層邏輯用 1.040 ns、連線用 3.161 ns。下一個局部候選應由實際已接受寫入的計數預判格尾，在停等時保持。需與 006 兩個 bank 的實際寫入腳、TLAST、fault、END、滿載同拍退休及同批兩格的身分逐拍對帳，再比較 34 個既有端點。五個 RAM cascade→OFDM 資料腳仍有 setup，最差 −0.279 ns，另保留獨立的 RAM 讀出延遲預算。[受限起點與固定腳](../results/ps_board_006_routed_profile_check_001/QA.json) · [最差 TX 完整時脈報告](../results/ps_board_006_routed_comparison_001/tx_write_count.rpt)

公共放行 Q 到 64 個硬 DAC 腳的本地 setup／hold 最差 +0.481／+0.907 ns，到 48 條 grid 分支為 +1.901／+0.397 ns。12,957 個非同步控制腳的 recovery／removal 最差 +0.184／+0.543 ns，另有九個 OFDM 同步 R 腳的 setup 仍負，最差 −0.040 ns。遠端停止邊緣到 64 個硬腳的 slow.max 為 3.206–4.193 ns，七個腳超過一個名目 DAC 週期 4.069 ns。該估計採 routed 連線及器件內部反相後的 CLR↑→Q↓ 原生弧，外部 CLR↓ 缺直接 SDF 註記。遠端停止與 DAC 邊緣的相位未限定，任意相位的下一拍取樣保證仍待建立。[遠端停止模型與逐腳證據](../results/ps_board_006_remote_assert_routed/REMOTE_ASSERTION.json)

006 作為下一輪離線整合基線。保留 68 的資料通路時序與 311 的隔離行為作對照。精簡包收錄 006 真正編譯的 RTL、有效 XDC、同批資料收據、候選 diff 和完整時脈路徑，完整包另含各階段的歷史實驗。[同階段選版表](../results/ps_board_068_descriptor_selection_006/SAME_STAGE.tsv) · [精簡審查包](../results/ps_board_068_descriptor_review_001/FOCUSED_REVIEW_006.zip) · [完整證據包](../results/ps_board_068_descriptor_review_001/DESCRIPTOR_BOARD_REVIEW.zip)

### 007 格尾預判的原生比較

007 將下一個寫入地址是否為格尾，改由兩個 BRAM write enable 更新的一個暫存位表示。未實寫時維持原地址與格尾狀態。對 1、2、4、12,180、16,384 字格長，與 006 逐拍對照共 257,302 個時脈邊緣。36 個冷啟動、14 個故障、六個滿載交接的事件均一致。原生 PFS、manager 與 READY 回授的同批 027 聯測也一致，24,360 筆實寫帳本、descriptor 帳本與兩格各 97,440 B raw 全部逐位元組相同。復鐘後 275 個觀察邊緣維持零新寫入、grid、DAC 與完成。[逐拍 BRAM 對照](../results/ps_board_068_descriptor_007_bank_002/QA.json) · [027 帳本與 Host 輸入](../results/ps_board_068_descriptor_007_session_001/QA.json)

在 006 routed 中由原計數位限制的同一組 35 腳，007 的 native max/min 都已找不到原計數位的直達路徑。從新格尾 FF 出發的最差 setup +1.871 ns，新 FF 的 D 為 +1.738／+0.112 ns。從所有起點查詢，35 腳的最差起點全部改為公共放行 FF。35 腳 setup 全部退步，中位 −0.127 ns，最小裕量由 +0.924 降到 +0.620 ns，hold 最小由 +0.101 至 +0.107 ns。完整 107 個固定腳的 setup 也全部退步。兩個 bank 在 Vivado Timing Optimization 由各 22 顆 RAMB36E2 重映射為各 32 顆 RAMB36E2、另各一顆 RAMB18E2，增添映射差異。這一版停在 native，006 繼續作 routed 基線。[原生 35／107 腳配對](../results/ps_board_068_descriptor_007_native_001/QA.json) · [007 最差路徑](../results/ps_board_068_descriptor_007_native_001/work/tail_007_worst_max.rpt)

008 只將預判旗標送到 owner，恢復 RAM 內部收據、格式檢查與 grid_commit 的原計數比較。與 006 的五種格長逐拍對照同樣通過。原生合成的 35 個目標中 34 個 setup 退步、一個改善，中位差 −0.127 ns，setup／hold 最差 +0.920／+0.110 ns。107 個固定腳 setup 全部退步，66 顆 BRAM 的映射差異也保留。35 腳最差仍同源於公共放行 FF，代表路徑 12 層邏輯，延遲 3.045 ns 含 2.445 ns 估計連線。007／008 都沒有進入整板 opt 或 routing。[008 對照收據](../results/ps_board_068_descriptor_008_bank_001/RECEIPT.json) · [008 原生比較](../results/ps_board_068_descriptor_008_native_001/QA.json)

公開放行 FF 在 007 的最差路徑經 full turnover 准入、實際 bank_write、grid_commit 與 current_mask 至首故障 CE。006 的正式 mount 中，grid_commit 要求實際寫入，寫入需要 core_permit，而 core_permit 要求 armed 與無既有 fault。下一個適合實作的候選是在 mounted owner 中因式分解無法與未 armed 或已有 fault 同時發生的 commit 條件，保留通用 owner 的異常檢查，以及當拍的 DMA 接受、故障、release／CP／DAC 裁決。先做逐拍互斥與滿載檢查，再看全組 native 起點。原 18 個 recovery 與其他整板資料群維持各自驗收。[公共放行到交易故障的本機分析](../results/rx_time_tx_bram_preparation_001/BOARD_068_DESCRIPTOR_TAIL_008/OWNER_PATH_REVIEW.md)

### 009 格提交條件與 010 記憶體比較

006 的實際接線滿足 `grid_commit → bank_write → buffer permit → (armed && faults==0)`。從實際 RTL 等式與 mount 接線對 256 個二值組合核對，inactive 分支與 `grid_commit` 同拍成立的案例為零。009 將此條件做成預設為零的參數，只在正式 mount 啟用，並在時脈邊緣檢查 permit。通用 owner 各在未 armed 與已有 fault 時仍可偵測獨立 commit；分組測試確認兩種模式在未 armed 時都以 `F_ORDER` 捕捉 release、CP 與 DAC。[來源證明](../results/rx_time_tx_bram_preparation_001/BOARD_068_DESCRIPTOR_COMMIT_009/SOURCES.json) · [獨立故障驗證](../results/ps_board_068_descriptor_009_probe_001/QA.json)

009 的 36 個冷啟動、14 個故障、六個滿載交接與 027 聯測均逐事件吻合 006。24,360 筆實寫、兩筆完成及描述器帳本一致，兩格各 97,440 B raw 逐位元組吻合已完成 Host 解碼的輸入。復鐘後 275 緣無新增 RAM 寫入、grid、DAC 或完成。[同批比較](../results/ps_board_068_descriptor_009_session_001/QA.json)

009 在原生合成中移除了 006／007 的格提交組合分支，原計數位對 35 個目標的 max/min 均無直達路徑。35 腳完整 setup 最差由 +0.924 降到 +0.725 ns，34 腳退步，中位差 −0.371 ns；最差 hold 由 +0.101 降到 +0.096 ns。34 個腳的最差來源變成 `rf_ever`。切點確認 `rf_ever` 及公共放行仍各經 `bank_write` 到全部 35 腳，最差 setup 分別 +0.725／+0.737 ns。107 個固定腳有 96 個 setup 退步。原始切點查詢曾只以別名查 net，後續以實際連接腳展開 segments 才取得 driver，使用相同已完成的 DCP。009 留在原生階段。[35／107 腳時序](../results/ps_board_068_descriptor_009_native_001/QA.json) · [網表切點補查](../results/ps_board_068_descriptor_009_native_cut_review_002/QA.json)

007、008、009 都先推成每 bank 22 顆 RAMB36E2，經 Vivado timing optimization 後改成每 bank 32 顆 RAMB36E2 加一顆 RAMB18E2。010 將 006 實際使用的 36、18、9、2 位切片明確寫進兩個 bank，共用原寫入／讀出地址和邊緣。五種格長共 257,302 緣通過逐拍讀寫、完整 64 位資料與 TLAST 對照。[010 RAM RTL 驗證](../results/ps_board_068_descriptor_010_ram_lanes_001/QA.json)

以相同 010 記憶體 RTL 配對 006 與 009 控制，兩份 DCP 皆為 44 顆 RAMB36E2，各 bank／資料片的寬度、串接位置與原語數一致，編譯輸入只差 009 的五份控制／接線檔。兩份的 35／107 個腳全部同名可計時。35 腳的最差 setup 由 +0.932 降至 +0.730 ns，35 腳均退步，中位 −0.371 ns；最差 hold 都為 +0.096 ns。107 腳仍有 96 個 setup 退步。固定這項映射差異後，009 的 setup 退步仍在。34 個最差起點仍是 `rf_ever`，其中代表路徑經 profile 資格、入口 valid、`bank_write`、`retire_frame`，最後到 `completed_reg[12]/CE`。010 只完成 RAM RTL 驗證及以兩套控制配對的原生合成。整板保持 006。[固定記憶體映射的完整配對](../results/ps_board_068_descriptor_010_compare_001/QA.json)

下一輪使用 010 的相同記憶體分割作原生對照，追查 `stalled_write.retire_dac` 與 `accepted_write.retire_dac` 在真實末拍何時不同。要保留滿載同拍退休／首字、END、故障當拍 veto、descriptor 身分及停鐘語意。先用實際 BRAM WE 和末拍 trace 分離本來可退休的事件與新寫入造成的否決條件，再評估可在接受事件之前完成的資格判斷，不改動公開 DAC 放行或 XDC。

### 011 實際寫入與同拍退休

用 010 的實際兩個四片 bank、原 006 owner，以及縮短為 4／4／8 字的 grid／CP／DAC，直接驅動並觀察九個 DAC 末拍。滿載的健康第三格首字實寫，舊格退休；同一位置的錯誤首字被擋住，WE=00，舊格仍退休。部分格已開始時，早 TLAST、缺 TLAST 和錯誤 KEEP 分別在 WE=10 時寫入原地址並觸發 F_GRID，舊格退休被否決，abort 保留 nonce、epoch 及格 1–2。合法 END、錯誤 END、正常部分格末字及 CP／DAC 同拍收尾也各有對照。錯誤 KEEP 由可調 KEEP 的縮短測台注入，正式 mount 的輸入 KEEP 固定 FF。[原退休裁決的九組實測](../results/ps_board_068_descriptor_011_baseline_trace_001/QA.json)

011 以原本無新寫入時的退休資格為準，由真實 WE 與入站格式／格尾錯誤共同否決。通用 owner 保留預設裁決。對 bounded ledger 的 9,792 組狀態與事件組合驗證，前提為待提交與待 DAC 帳本加上部分格等於 in-flight、grid release 有待提交格、合法末字有正在收集的格，以及 head validity 與非空帳本一致。45 組允許退休，另有 45 組由實寫格式判斷否決。實際 RTL 在 active RF 正緣檢查這些前提及新舊 retirement mux 相等。縮短測台的 354 個邊緣與九組觀測逐列相同。[011 來源與有限帳本證明](../results/rx_time_tx_bram_preparation_001/BOARD_068_DESCRIPTOR_RETIRE_011/FACTORED.json) · [對照結果](../results/ps_board_068_descriptor_011_factored_trace_001/QA.json)

011 的正式尺寸冷啟動、故障、滿載交接與同批 027 皆通過。兩格 24,360 次實寫、兩次退休、descriptor 帳本與兩份各 97,440 B raw 逐位元組相同。復鐘後 275 緣維持零新增 RAM 寫入、grid、DAC 或完成。滿載與 027 的測台將四片 RAM 重組為原觀測字，原本觀察的 TLAST、地址及資料以相同方式比對。[011 同批 027 帳本](../results/ps_board_068_descriptor_011_session_001/QA.json) · [011 滿載交接](../results/ps_board_068_descriptor_011_turnover_001/QA.json)

011 與 010 的 006 控制組有同樣 44 顆 RAMB36E2、bank／片寬／串接順序、介面與有效 XDC。原 35 個目標和 107 個固定腳全部配對。22 個完成 CE 的 setup 全部改善，最差 +1.101→+1.137 ns；11 個首故障 CE 全部退步，最差 +0.932→+0.886 ns；其餘兩個 fault D 最差 +1.145→+1.131 ns。35 腳整體中位 +0.036 ns，最差 hold 維持 +0.096 ns。107 腳 setup 83 改善、24 退步，最差 hold 維持 +0.077 ns。全原生 DAC 時脈最差 +0.886／+0.061 ns。011 的 35 腳最差來源都在 `rf_ever`。最差到 `first_fault_reg[0]/CE`，量得 11 層邏輯、0.778 ns 邏輯與 2.301 ns 尚未放置的連線估計。011 保留為同拍退休對照，整板基線維持 006。[同映射的原生配對](../results/ps_board_068_descriptor_011_native_001/QA.json) · [首故障路徑](../results/ps_board_068_descriptor_011_native_001/work/commit_011_all_max.rpt)

下一個局部候選將分析可在寫入結果到達前平行取樣的 first-fault payload 與兩個結果，明確保留 `core_fault_on_sample` 到 `rf_fault_on_edge` 的同拍停止及 fault mask sticky。讀回需要與既有 `first_fault` 的同拍可見性、空閒保持、reset 時 in-flight abort、epoch 用盡與既有 fault 的優先順序一致。現有命令快照以第 23 個 32-bit word 讀取 `first_fault`，因此須逐緣比對該 word、epoch 與 abort。若工具重映射首故障 CE，以完整新接收腳及原 22 個完成腳共同驗收。

### 012 首故障取樣與命令快照

012 在正式 mount 平行分別取樣寫入及未寫入的故障值和各自的有效位，並取樣實際 `bank_write`。故障發生的同一個 RF 正緣之後，輸出立即選用已取樣的值，保存暫存器在下一緣接續保持。原 `core_fault_on_sample`、`rf_fault_on_edge`、sticky `faults` 與 011 的退休判斷沿用原路徑。通用 owner 保留預設的首故障更新。80,000 組二值單緣轉移比較原規則與新發布，涵蓋前一個發布、後續 fault、reset abort 及 epoch 飽和優先序；RTL 半拍後亦與原規則暫存器核對。[有限狀態轉移](../results/rx_time_tx_bram_preparation_001/BOARD_068_DESCRIPTOR_FIRST_FAULT_012/PRIORITY_PROOF.json) · [九個末拍及四個優先序測試](../results/ps_board_068_descriptor_012_directed_001/QA.json)

以實際 TCC1 雙時脈 mailbox 進行 ARM。當第三個命令取快照的 RF 正緣同時接受錯誤首字 TLAST，已核對真 BRAM WE、當拍 fault、同緣後可見的 `first_fault=4`。命令依原先的採樣時點回傳 word 23 為 0；下一次命令讀到 4。初版小測台缺 XPM 所需的 `glbl`，以原 Vivado 的 `glbl.v` 完成補測。全尺寸 027 fixture 直接驅動已資格化的控制脈衝，沒有觸發 TCC1 快照，原彙整程式對該 fixture 的快照數期待因此失敗。從原終態 XSim 輸出重查 24,360 筆寫入、描述器帳本與兩格 raw，沿用已完成的模擬；快照由獨立 mailbox 測試證明。[實際命令讀回](../results/ps_board_068_descriptor_012_mailbox_002/QA.json) · [全尺寸資料補收](../results/ps_board_068_descriptor_012_session_review_002/QA.json)

011／012 的原生 TX DCP 使用相同 44 顆 RAMB36E2 映射、介面和有效 XDC。舊首故障 13 個 CE 加 13 個 D 的最差 setup／hold 為 +0.886／+0.098 ns；012 實際取樣、發布和保持的 33 個 D、11 個動態 CE 合計為 +1.431／+0.081 ns。word 23 的 13 個動態 D 最差由 +3.789／+0.081 變成 +3.402／+0.072 ns。當拍停止的 `rf_owner_fault_reg/D` 由 +1.131／+0.096 變為 +1.049／+0.096 ns。舊 35 腳的 11 個首故障 CE 已重新映射；餘下 24 腳仍同名，22 個 setup 改善、兩個退步。107 腳中有 93 個仍同名可計時。全原生最差由 +0.886 轉至 `fault_sequence_select_reg[0]/CE` 的 +0.871 ns，hold 維持 +0.061 ns。保留新舊首故障及命令快照的逐腳結果，進入第一輪整板 post-opt 篩選。[原生配對及實際暫存器](../results/ps_board_068_descriptor_012_native_001/QA.json)

012 完成整板 post-opt。117 個載入子 DCP 中只有 TX owner 的 SHA 改變，實際源建頂層與其餘 116 個 SHA 相同。006／012 的全板 setup／recovery 同為 230，WNS／TNS −1.095／−53.103 ns，pulse 違例均零。未放置的 hold 計數 332,452→332,446，WHS −0.762 ns，THS −14,957.089→−14,957.392 ns。947 條有效 XDC 的順序與內容相同，DRC 的 145 筆逐項一致。[整板量測](../results/ps_board_068_descriptor_board_opt_012/QA.json)

同階段首故障接收群的最差 setup／hold 為 +0.767／−0.040→+1.270／−0.058 ns。實際 word 23 的 D 為 +3.628／−0.058→+3.241／−0.067 ns，當拍 stop D 為 +0.757／−0.038→+0.888／−0.043 ns。93 個同名 DAC 固定腳 setup 66 改善、27 退步，中位 +0.255 ns；最差 setup 降到 +0.710 ns，最差 hold 為 −0.048 ns。14 個舊首故障相關腳已重映射，另以實際 33 個 D 及 11 個動態 CE 核對。64 個硬 DAC 與 48 條 grid 分支的公共放行最差仍為 +2.773／+0.035、+2.383／+0.134 ns。ADC→DAC 原 2,392 個普通 setup 與 2,387 個普通 hold 數值逐項相同，兩個非同步 CLR 的最差 recovery／removal 由 +2.896／+0.047 變為 +2.977／+0.014 ns。RFDC→AGC 的 64 個端點與 stream manager 的 44 筆 reset 相同。[固定腳與新接收腳](../results/ps_board_068_descriptor_012_post_opt_pairs_001/QA.json)

CDC 兩版都是 2,321 筆與同一組等級計數。三筆 CDC-12 的代表來源在同一 `clk_pl_1` 從 `armed_reg` 換成 `sticky_faults_reg[3]`。唯讀補查 ordinary sample、UDP、TX DAC 的三個 CLR，分別有 23、24、24 個同名且一致的結構起點。三個接收原語、INIT、CLR 極性、ASYNC_REG、組合 LUT 真值表及逐輸入驅動腳亦一致。兩個來源在前兩個 CLR 的 max/min 裕量逐項相同，TX 首級兩個來源均沿用原本未受計時的結果。保留原有 CDC-12 狀態及對真實解除的檢查。[三個 CLR 的實際網表](../results/ps_board_068_descriptor_012_cdc_representatives_001/QA.json)

012 進入下一輪單次受控放置。選擇依據是首故障群 setup 改善 0.503 ns、數位與命令語意通過、全板 post-opt setup 計數相同、ADC 群及公共放行完整覆蓋，以及實際 CDC 變更查明。放置對照採相同 193 實體參考，比較 006 與 012 的實際 cell／net／pin 重用，優先守住 word 23 及 local stop 的 hold、兩個 CLR removal、原 BRAM→OFDM 路徑以及 35 個舊腳和新首故障實體腳。006 仍為整板 routed 基線。

012 放置期間另以同一個已載入整板的 TX 子 DCP 功能網表補查首故障。真實 TGP AXI 寫讀四個 OFDM／UPS 設定並 seal，真實 TCC AXI 依序查詢、ARM、查詢、再次查詢。第 3 個命令的快照 CE 與格式錯誤的格首 TLAST 同拍。當拍在 44 顆 RAMB36E2 的實際 ENARDEN／WEA 上觀察到 bank 0 的四個資料片同時寫入，stop FF 置位，首故障值對外成為 4，該次快照仍回 0；第 4 次命令讀到 4。整案只有一次寫入。初版測台引用了 006 的 RAM 原語名稱，未能展開；補測綁定 012 自身的 44 筆 native inventory。cfg converter 的空模組插入原生成模型，其餘 mapped 網表逐位元組相同。模擬使用原語功能模型。[同一份原生網表的 AXI 與實寫收據](../results/ps_board_068_descriptor_012_mapped_fault_002/QA.json)

311、193、006 三份 routed 的 stream manager 各保有 44 條相同的 reset／握手 max/min，以及同一份 reset alias 表。完整時脈報告亦逐項對上實體站點、弧、邊緣與延遲，差項為增量標記及整板時脈根扇出。保留 311 的二值及角落分析，006 的逐網 PIP 和 SDF 同一性仍待單獨證明。四個跨域握手首級與五個遠端 CLR 各自列管，候選的 TX 放置收益不會關閉這兩組。[三個 routed DCP 的報告對帳](../results/rx_time_tx_bram_preparation_001/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/MANAGER_ROUTED_CORRELATION.json)

### 012 受控放置與全數違例對帳

相對 006 placed，012 的全板 setup／recovery 由 94／18 降為 87／18，hold 由 89 降為 54，pulse 均為 0。WNS／TNS 從 −3.302／−58.511 ns 變為 −3.302／−55.989 ns，WHS／THS 從 −2.995／−11.727 ns 變為 −2.995／−8.712 ns。以端點、時脈對、路徑群與檢查類型對帳，109 個持續違例，90 個舊腳轉正，兩個 BRAM 寫入腳的舊名稱消失，50 個新違例均為 hold。DAC 同域 setup 10→4、hold 85→49；ADC→DAC 普通 setup 51／2,392，最差 −0.450 ns，2,387 個普通 hold 最差 +0.084 ns，逐腳相同；RFDC→AGC setup 21／64，最差 −0.108 ns，亦逐腳相同。[全數違例與端點狀態](../results/ps_board_068_descriptor_place_pairs_012/QA.json) · [時脈組與共用路徑](../results/ps_board_068_descriptor_place_pairs_012/GROUPS.json)

012 的網表 cell／net 匹配為 99.04%／99.62%，放置完成後的實際 cell／net／pin 重用為 98.78%／98.16%／96.37%。相同 193 參考的 006 分別為 99.08%／99.62% 與 98.81%／98.15%／96.44%。十個指定分支各自保留相同 donor PIP 集合。Vivado 的增量放置指令實際為 RuntimeOptimized。[012 實際放置重用報告](../results/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/work/placed_REUSE.rpt)

新增最大 hold 是 UDP `command_fault_reg/C` 到 DAC `mailbox/peer_sync_reg[0]/D`，同一弧的 006 placed setup／hold 是 −2.275／+0.122 ns，012 變為 +1.239／−2.871 ns。兩版 hold 的時脈偏斜為 +3.088／+3.086 ns，資料網路延遲估計為 3.356／0.361 ns。006 routed 在該弧保留 −2.432／+0.335 ns。兩時脈在 006 的 interaction report 為 No Common Clock，CDC-3 對應兩級 ASYNC_REG。此首級接收 CTRL sticky fault，需保留首級檢查，並把實際級間時序及停鐘復歸時的排隊命令順序列入判斷。[012 同腳 hold 完整時脈](../results/ps_board_068_descriptor_place_pairs_012/work/failures.rpt) · [006 routed 弧](../results/ps_board_006_routed_comparison_001/mailbox.rpt)

006 首故障的 13 個 D 與 13 個 CE 整組最差 setup／hold 為 +0.103／+0.078 ns，012 重映射為 33 個 D、11 個動態 CE，整組 +0.623／+0.044 ns。word 23 的 D 由 +3.490／+0.036 變為 +2.979／+0.049 ns，當拍 stop D 由 +0.250／+0.076 變為 +0.360／+0.084 ns。兩版 64 個 BRAM→OFDM D 均可計時，負 setup 6→2、最差 −0.106→−0.039 ns，hold 最差 +0.208→+0.219 ns。ADC→DAC 的兩個 CLR 最差 recovery／removal 為 +2.365／+0.124→+2.342／+0.130 ns。公共放行的 64 個硬 DAC 接收腳及 48 條 grid 支路，雙向最差分別為 +1.159／+0.902 與 +1.883／+0.368 ns。[012 逐腳放置 QA](../results/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/QA.json) · [實際接收腳與 BRAM 出口](../results/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/work/PUBLICATION.tsv)

947 條有效 XDC 的順序與內容相同。CDC 同為 2,321 筆，含 26 筆 Critical；對 006 placed 的三筆差異仍是相同目的腳的 CDC-12 代表來源，先前已查實際組合結構。對 012 post-opt 的兩筆差異是同一 PS reset FF 在放置採用的 replica。放置 DRC 增加 130 筆 RTSTAT-11、4 筆 PDIL-1，這兩類的實作結果需在路由後核對。012 送進單次完整 route，量測 50 個新 hold、18 個 recovery 以及 BRAM、首故障的改善實際可保留多少。[CDC 差異](../results/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/CDC_VS_006_PLACED.json) · [放置 DRC](../results/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/DRC_VS_006_PLACED.json) · [繞線決策](../results/rx_time_tx_bram_preparation_001/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/ROUTE_DECISION.json)

### 012 完整繞線與剩餘路徑

012 以同一個 placed DCP 完成唯一一次整板 route，增量流程實際採用 RuntimeOptimized，命令列指定 NoTimingRelaxation。276,079 條可繞網全數完成，路由錯誤 0。routed DCP SHA-256 為 `d6d34b39bc30ecfc4ba6b5d5961be70aea49b5a2518342567b460fe280629bd6`。相對 006 routed，所有負端點以檢查群、時脈對和目的腳對帳，80 項持續、56 項退出、23 項新增，其中持續的 62 項仍由同一個起點限制。012 的 54 個 placed hold 端點及原始弧全部通過，最小報告值 0.000 ns。[路由狀態](../results/ps_board_068_descriptor_routing_review_012/work/ROUTE.rpt) · [逐腳按群對帳](../results/rx_time_tx_bram_preparation_001/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/ROUTED_PATH_LEDGER.json)

| 同為 routed | 68 時序參考 | 006 | 012 |
|---|---:|---:|---:|
| Setup／recovery | 55／13 | 118／18 | 85／18 |
| WNS／TNS（ns） | −2.650／−34.987 | −3.302／−62.403 | −3.302／−61.308 |
| Hold／removal／pulse | 0／0／0 | 0／0／0 | 0／0／0 |
| ADC→DAC 負 setup／2,392，最差 | 0，+0.003 | 47，−0.478 | 46，−0.418 |
| RFDC→AGC 負 setup／64，最差 | 3，−0.103 | 6，−0.063 | 6，−0.125 |

舊固定 TX 名稱在 012 有 93 個可配對，006 的全組 107 腳中有 34 個負 setup，012 的 93 腳中有 1 個。012 的剩餘腳是實際 `wrote_bank_reg[1]` 到 `fault_sequence_select_reg[1]/D`，為 −0.066 ns。BRAM→OFDM 的違例由 5 降至 1，僅剩 bit 23，−0.111 ns。公共放行 Q 到 OFDM 同步 R 的負 setup 由 9 增至 14，最差 −0.040→−0.249 ns；兩版的代表路徑邏輯均為 0.079 ns、連線 4.049→4.243 ns。RFDC→AGC 的最差移至 Q bit 2，經 A[6]／P[10]，邏輯 2.040 ns、連線 1.807 ns、skew −0.313 ns。I bit 14 經 A[16]／P[22]，為 −0.108 ns。下一輪以實際共同輸出及 A[6]、A[8]、A[16] 競爭起點量 max/min。[完整路徑與 DSP 腳](../results/ps_board_068_descriptor_routing_review_012/work/descriptor/FAILURES.rpt) · [ADC 與 AGC 分群](../results/rx_time_tx_bram_preparation_001/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/ROUTED_PATH_LEDGER.json)

ADC→DAC 是同一 MMCM 的兩個輸出，名目週期均 4.069 ns，保留同步時序。012 的 46 個負 setup 起點包括 decoder 0 的 23、decoder 4 的 12、decoder 8 的 6、`ctrl_reg_synch_reg[37]` 的 3、decoder 2／6 各 1。decoder 0、5 經同一 combiner I0／I1 到固定 BRAM 腳，每一輸入／方向都有 256 個實測，max 與 min 均正。當中 012 四個 max 最差為 +0.025、+0.104、+0.125、+0.049 ns。普通 hold 的 2,387 腳全部通過，最差 +0.084 ns；兩個跨域 CLR 的 recovery／removal 最差 +1.817／+0.387 ns。[時脈來源](../results/ps_board_068_descriptor_routing_review_012/work/descriptor/CLOCK_ORIGINS.tsv) · [兩個 combiner 輸入](../results/ps_board_068_descriptor_routing_review_012/work/descriptor/COMBINER.tsv)

012 的 UDP 64 條 payload max-delay 最差 +18.494 ns，IP／gateway 的實際 bus skew 為 0.791／0.630 ns，預算各 19.200 ns，與 006 的原 req/ack 及 152 筆整字路徑逐欄相同。兩個 PFS local CLR 的最差 recovery／removal 為 +3.310／+0.074 ns。stream manager 44 筆路徑逐位元組與 006 相同，保留五個遠端 CLR recovery 及四個跨域握手首級的獨立 signoff。mailbox sticky fault 首級 −2.186／+0.036 ns，同域首級至次級 +3.639／+0.097 ns。XPM request 第一級沿用原精確例外，其本地級間 +3.670／+0.101 ns。若兩路第一級分別在 RF 邊緣 `r` 接受 request、`f` 接受 fault，256 組二值控制模型中，`f≤r+3` 可在命令裁決前擋住 ARM，`f≤r+4` 在 core 仍可擋住，`f≤r+5` 時仍擋住資料開啟。實體先後要以兩路實際到達、復鐘相位和取樣另行核對。[UDP skew](../results/ps_board_068_descriptor_routing_review_012/work/descriptor/BUS_SKEW.rpt) · [mailbox 兩路時序](../results/ps_board_068_descriptor_routing_review_012/work/descriptor/MAILBOX_CDC.tsv) · [取消與 ARM 拍序模型](../results/rx_time_tx_bram_preparation_001/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/MAILBOX_EDGE_ORDER.json)

012 routed 的首故障實體接收群最差 setup／hold +0.443／+0.063 ns，word 23 D 為 +2.160／+0.043 ns，當拍 stop D 為 +0.189／+0.100 ns。公共放行到 64 個硬 DAC 資料腳為 +0.245／+0.902 ns，48 條 grid 支路為 +1.911／+0.333 ns。依和 006 相同的原語內部 CLR 模型、SDF 連線及實際資料腳，遠端非同步停止的 slow.max 為硬 DAC 2.835–4.130 ns、grid 1.169–2.220 ns。超過名目 4.069 ns 的硬 DAC 腳從 7 降至 1，外部 CLR 下降沿在兩角仍無對應 SDF arc。實際遠端事件相位及晶片取樣未量測。[012 物理接收腳](../results/ps_board_068_descriptor_routing_review_012/work/PUBLICATION.tsv) · [遠端停止新舊配對](../results/ps_board_012_remote_assert_routed/COMPARISON.json)

012 routed 實際重用率為 cells／nets／pins 98.78%／97.65%／95.03%。對 193 的十個指定腳有九個保住完整 PIP，P17 為 5→9 個 PIP、交集 2。006／012 routed 均有 157 筆 DRC Warning，僅一條 RTSTAT-10 的網路清單換項；四個指定 DRC 規則均為零。有效 XDC 全部相同，012 placed→routed 的 2,321 筆 CDC 逐項相同。006 routed→012 有三個相同目的腳的 CDC-12 代表來源替換，Critical 都為 26。選 012 作下一輪離線 routed 開發基線，依據同版物理寫入與首故障驗收、BRAM 與停止路徑量測、hold 收斂，以及逐項隔離出的公共放行／AGC 退步。18 個 recovery、mailbox 與 manager CDC、真實復鐘相位維持待驗。[繞線終態](../results/ps_board_068_descriptor_routing_review_012/RECEIPT.json) · [基線選擇與來源](../results/rx_time_tx_bram_preparation_001/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/ROUTED_SELECTION.json)

下一個物理候選已圈定 OFDM B3 資料暫存器的 64 個同步 R 腳，各保留 Q 兩邊緣和 max/min。012 該組 hold 最差 +0.667 ns，006 為 +0.658 ns。先查這組在 Q 與實際目的站點間的共同分支和扇出，再決定受控 post-place 調整，並用硬 DAC、grid 和解除 CLR 的實際覆蓋驗收。[64 腳與 256 筆固定比較](../results/rx_time_tx_bram_preparation_001/BOARD_311_SHARED_BRANCH_DESCRIPTOR_PLACE_012/NEXT_OFDM_RESET_SCOPE.json)

### 012 公共放行網路的四個 OFDM reset 出口

006 與 012 均從唯一的 FDCE/Q 連到整個公共放行網。006 的來源位於 `SLICE_X63Y163/SLICEM.GFF2`，012 為 `SLICE_X62Y162/SLICEL.EFF`。實際匯出並連通 006 的 12,183 個 PIP、3,451 個實體出口及 012 的 12,256 個 PIP、3,471 個實體出口。兩版 64 個 B3 I/Q 同步 R 腳的 slice 出口逐腳相同。012 的 14 個負 setup 腳比 006 多 254–2,127 ps 的 slow.max 連線延遲，中位增加 452 ps。[兩版圖與接腳收據](../results/ps_board_012_ofdm_reset_tree_002/QA.json) · [64 路實際逐腳比較](../results/rx_time_tx_bram_preparation_001/BOARD_012_OFDM_RESET_TREE_002/BRANCH_COMPARISON.json)

14 腳對應 `X105Y107/SRST1`、`X106Y102/SRST2`、`X106Y111/SRST1`、`X106Y111/SRST2`，各有 3、4、4、3 個邏輯負載，全部是本輪負 setup 的 FDRE R。三個出口共用一段僅供應這三個出口的末端分支；另一個出口有獨立四個末端 PIP。以每腳真實 net delay 和 STA setup／hold 取交集，四組 router 目標為 213–3,945、215–3,947、222–3,961、226–3,963 ps，max 值預留 10 ps 報告數值裕量。用原 routed 副本做一次限定繞線，驗收原 256 筆 setup／hold、其他 3,467 個實體出口的完整路徑、全板 STA、DRC、XDC 和 CDC。[定向繞線輸入與範圍](../results/rx_time_tx_bram_preparation_001/BOARD_012_OFDM_RESET_PIN_ROUTE_001/WINDOWS.tsv)

初次匯出已取得完整 012 PIP 及 13,961 個邏輯接腳。比較 Tcl 活物件集合時觸發 500 元素顯示上限，後段 012 延遲與 006 未執行。補查以命名索引比對，保留已輸出的 012 圖，只補 012 四角 net delay 和原先未讀的 006 參考。[原始收據](../results/ps_board_012_ofdm_reset_tree_001/RECEIPT.json) · [補查終態](../results/ps_board_012_ofdm_reset_tree_002/RECEIPT.json)

四個出口在一次定向實驗中全部成功繞線。64 個 B3 同步 R 腳在兩個 Q 邊緣的 256 筆實測中，負 setup 從 14 降為 0，最差 −0.249→+0.338 ns，hold 最差 +0.667 ns。僅四個目標出口改變，每個實體接收站點保留。公共放行網移除 28 個舊 PIP、加入 8 個，其他 3,467 個出口的完整 PIP 順序逐一相同。整板仍是 276,079 網全通、0 路由錯誤，預定六個 DRC 規則皆為 0。有效 XDC 逐條同序，CDC 2,321 筆逐列相同，含 26 個既有 Critical。[定向實體結果](../results/ps_board_012_ofdm_reset_pin_route_review_001/QA.json) · [兩方向完整前後時脈報告](../results/ps_board_012_ofdm_reset_pin_route_001/work/AFTER_rise_max.rpt)

原 Vivado 完成四個指定目的端並正常退出，保存候選 DCP 與全部報告。外層收據程式把 `#` 開頭的 Tcl 原始碼回顯內 `Unbound pin` 誤判為實際錯誤，Host 彙整因此未啟動。補收檢查原始輸出、真正終態及檔案身分，以原報告完成 QA。[原始收據](../results/ps_board_012_ofdm_reset_pin_route_001/RECEIPT.json) · [唯讀補收](../results/ps_board_012_ofdm_reset_pin_route_review_001/RECEIPT.json)

唯讀重開保存候選 `2c8d93d3…` 後，依全部時脈群和 TNS 對帳，正式 setup／recovery 是 **71／18**，WNS／TNS −3.302／−58.722 ns，hold／removal／pulse 違例均為零。14 個退出端點全是四個目標出口的 B3 同步 R。其他 89 個負端點的起點、裕量、時序需求、資料延遲與邏輯層數逐筆一致，無新違例。選此副本續作離線開發基線。[正式終態](../results/ps_board_012_ofdm_reset_final_001/QA.json) · [實際 DCP 與選擇](../results/rx_time_tx_bram_preparation_001/BOARD_012_OFDM_RESET_FINAL_001/SELECTED.json)

ADC→DAC 的 46 筆保留，decoder 0 佔 23 筆，decoder 4 佔 12 筆，後者有 9 筆重用 `m_axis_tdata[292]` 邏輯，代表路徑的資料連線為 3.726 ns、邏輯為 0.384 ns。下一個候選先核對 decoder 4 的共同資料分支、同一 BRAM 的 decoder 0 競爭路徑，以及已通過的 combiner 兩輸入，使用原相關時脈的 STA。[實際 46 腳及固定驗收範圍](../results/rx_time_tx_bram_preparation_001/BOARD_012_OFDM_RESET_FINAL_001/NEXT_ADC_DATA_SCOPE.json)

### 012 四網 ADC→DAC 資料分支

以四出口版的實際 routed 圖及完整時脈報告分群。35 個由 decoder 0／4 限制的負 setup 分布在 `m_axis_tdata[292]`、`[293]`、`[302]`、`[312]` 四個 MUXF8 輸出，各有 9、3、8、15 個目標腳。各實體網是 32 負載，最末 MUXF8→BRAM 連線的 slow.max 報告介於 2.086–2.531 ns。decoder 0／4 共有八顆實體 BRAM，各路徑使用不同 DIN 腳；在這批 BRAM 上獨立查詢兩個起點，各取得 896 個 max 和 896 個 min。ADC 與 DAC 仍由同一 MMCM 的 CLKOUT1／CLKOUT0 提供，兩者名目週期都是 4.069 ns，使用原相關時脈 STA。[MUXF8 與實體 BRAM 對帳](../results/rx_time_tx_bram_preparation_001/BOARD_012_ADC_DATA_FOUR_BRANCH_001/BASELINE_MUX_SEGMENTS.json) · [首輪量測時脈](../results/ps_board_012_adc_data_four_branch_001/work/CLOCKS.tsv)

用每腳全板 hold、setup 和角落 net delay 建立實體窗口，四網分別以共同窗口定向路由。第一輪原 35 個腳全轉正。兩個其他 `[312]` 負載在同一 PIP 路徑上仍量得不同的慢角延遲，BRAM 37／49 的 DINADIN[20] 分別增加 42／24 ps，setup 從 +0.019／+0.012 變為 −0.023／−0.011 ns。這顯示同一接收腳的 PIP 序列須和實際延遲一起核對。第一輪 ADC setup 為 13／2,392，2,387 筆 hold 全部通過；combiner 兩輸入的 2,048 筆逐列相同。[35 腳、兩個負端點與實體證據](../results/rx_time_tx_bram_preparation_001/BOARD_012_ADC_DATA_FOUR_BRANCH_001/PARTIAL_REVIEW.json)

Vivado 已在第一輪保存 DCP、實體圖、XDC、CDC 和正式 STA。從 Tcl 啟動系統 Python 3.10 時繼承了 Vivado 的 Python 3.8.3 `PYTHONHOME`，全板端點彙整因此未執行。原 DCP 和報告保留，兩腳修補使用該候選副本，彙整子程序明確去除繼承的 Python 環境。[首輪工具收據](../results/ps_board_012_adc_data_four_branch_001/RECEIPT.json)

兩腳修補依實測取共同 393–2,012 ps 窗口，setup 的路由目標保留 50 ps 餘量，以涵蓋首輪量到的 42 ps 位移。BRAM 37／49 的 setup 變為 +0.334／+1.064 ns，hold 為 +0.535／+0.160 ns。相對四出口版，只有標定的 37 個資料腳的 PIP 路徑改變，其餘 91 個負載仍走原路。當中 61 腳的 slow.max 連線延遲仍有變動，因此保留完整 2,392 setup／2,387 hold 的 STA 順序對帳。[兩腳測量與定向窗口](../results/ps_board_012_adc_data_collateral_001/work/REPAIR_WINDOWS.tsv)

修補版的最終 STA 對帳為全板 36 setup、18 recovery，hold／removal／pulse 各零，WNS／TNS −3.302／−53.056 ns。全部 54 個剩餘端點的起點、裕量、需求、資料延遲及邏輯層數逐欄相同，無新違例。ADC→DAC 負 setup 46→11，最差 −0.418→−0.166 ns；全組 hold 最差 +0.084 ns。BRAM 分流 66 個接腳、combiner 2,048 筆、有效 XDC 及 CDC 2,321 筆均一致。276,079 條可繞網全通，六個指定 DRC 規則為零。[完整 routed 負端點](../results/ps_board_012_adc_data_collateral_001/work/FAILURES.tsv) · [四網與競爭源比較](../results/ps_board_012_adc_fixed_competitors_001/QA.json)

修補的工具程序正常完成，Host 比對發現競爭源的接收腳集縮成四網 128 個直接負載，與前測 896 腳不等。第三個程序沿用已保存的候選 DCP，逐腳查同一份 896 腳的 decoder 0、4 max/min，並從第二份收據補齊總結，沒有重跑兩次定向繞線。[修補原收據](../results/ps_board_012_adc_data_collateral_001/RECEIPT.json) · [固定競爭端點收據](../results/ps_board_012_adc_fixed_competitors_001/RECEIPT.json)

兩組各核對固定 896 個接收腳。原 35 個目標由 decoder 0 發起的最差 setup／hold 為 +0.117／+0.503 ns，decoder 4 為 +0.135／+0.440 ns。選取 `0c8604b9…` 作新的離線 routed 基線。ADC→DAC 尚餘八個 DIN 端點，其中六個由 decoder 8 經 `m_axis_tdata[294]` 驅動，另為 decoder 2／6 各一個。其餘三個由 `ctrl_reg_synch_reg[37]` 到 BRAM 21 的 ENARDEN／WEA，已保留實際接點和固定 combiner 範圍，後續分開驗收。[基線選擇](../results/rx_time_tx_bram_preparation_001/BOARD_012_ADC_FIXED_COMPETITORS_001/SELECTED.json) · [剩餘 11 條實際路徑](../results/rx_time_tx_bram_preparation_001/BOARD_012_ADC_FIXED_COMPETITORS_001/NEXT_ADC_REMAINING_SCOPE.json)

### 012 的最後八個 ADC→DAC 資料腳

在三條 MUXF8 網上重繞八個原負 setup 的 DIN 腳。三網各 32 個負載，只有指定八腳改走新的 PIP。BRAM 52 的 DINADIN[21] 首輪 setup 由 −0.030 轉為 +1.019 ns，hold 由 +0.609 變成 −0.014 ns。該段 FAST_MIN 由 1,022 降至 473 ps，STA hold 減少 623 ps，比連線差多 74 ps。第二輪僅替該腳用 650 至 1,867 ps 的實體路由窗口，按正式 max/min 驗得 setup +0.575 ns、hold +0.299 ns。全部八腳最差 setup／hold 為 +0.319／+0.264 ns。首輪 Vivado 正常完成，Host 彙整因缺專案 Python 路徑中止。後續從原收據與已存報告補收，首輪重繞只執行一次。[首輪與補收](../results/ps_board_012_adc_last_din_001/HOST_REVIEW_RECEIPT.json) · [正式全板 QA](../results/ps_board_012_adc_last_din_hold_001/QA.json)

副本 `eb096533…` 的 276,079 條可繞網全通。全板由 36 setup、18 recovery 變為 28 setup、18 recovery，WNS／TNS −3.302／−52.549 ns，hold／removal／pulse 違例皆零。其餘 46 個負端點逐欄相同。ADC→DAC 的 2,392 個 setup 只餘三個寫入控制負腳，2,387 個 hold 最小 +0.084 ns。decoder 0、4 各依原 896 腳逐一查 max/min，decoder 2、6、8 各依同批 2,048 腳逐一查 max/min，2,048 筆 combiner 路徑及 66 個 BRAM 分流接點全保留。有效 XDC 同序、CDC 逐列相同，指定六項 DRC 為零。[基線與剩餘 26 組違例](../results/rx_time_tx_bram_preparation_001/BOARD_012_ADC_LAST_DIN_HOLD_001/SELECTED.json)

BRAM 21 的 ENARDEN、WEA[0]、WEA[2] 各接到 RAMB36E2 的高低半部 site pins，共用 `mem_reg_bram_21_i_3/O`，該網有八個邏輯負載。另有同起點的 WEA[1] setup 僅 +0.002 ns。四腳納入同一候選，保留先前 66 個寫入分流及上游 `helix_we_memory_copy` 的 30 負載分支，獨立查驗 44 筆 manager 時序、RF 本地解除與 UDP 實際 skew。[四腳候選](../results/rx_time_tx_bram_preparation_001/BOARD_012_BRAM21_WRITE_CONTROL_001/PLAN.json) · [初始 site pins 與角落](../results/ps_board_012_adc_last_din_001/work/BEFORE_BRAM21_SITE.tsv)

### BRAM 21 終端候選與下一段實體路徑

四個控制腳同繞後，ENARDEN、WEA[0]、WEA[1]、WEA[2] setup 分別為 −0.077、−0.002、−0.008、−0.018 ns。ENARDEN 的 slow.max 由 875 增至 894 ps，WEA[0] 由 864 降至 830 ps。WEA[1] 新增違例，因此淘汰這個候選。保留原 66 個分流，重查的 44 個 manager reset／握手、RF 本地解除、UDP 152 筆資料及同步、IP／gateway skew 0.791／0.630 ns 都與原 012 相同。另一個試驗從八個 DIN 已驗收的 `eb096533…` 開始，保留 RAM 終端，改查共用 `helix_we_memory_copy/O` 到 `mem_reg_bram_21_i_3/I0` 的 12 個 PIP。這段先向西、再折返東邊，slow.max 為 374 ps，另有同網 29 個受保護負載。[終端試驗 QA](../results/ps_board_012_bram21_write_control_001/QA.json) · [上游 PIP 與候選窗口](../results/rx_time_tx_bram_preparation_001/BOARD_012_BRAM21_SPLIT_INPUT_001/SPLIT_INPUT_EVIDENCE.json)

### Manager 的 RF 本地確認

獨立子件沿用已證的兩級 RF 停止 FF 和五個 FIFO CLR，由已實際設起的 RF 停止狀態回報 ACK，移除從 `source_hold` 另接 RF 資料同步級的支路。144 個可達狀態和 756 次轉移均通過六項停鐘／握手不變量。原 12 個停鐘、BRAM 部分／滿載、舊新格隔離、fault 與完成的 XSim 摘要逐欄相同。[模型與實際 RTL 差異](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_HOLD_FANOUT_MODEL_001/QA.json) · [12 個原生 XSim 案例](../results/ps_board_012_manager_hold_fanout_xsim_001/QA.json)

原生子件沒有原 `source_hold_ff` 的 CDC-11。RF 本地 ACK setup／hold +3.729／+0.094 ns，五個本地 CLR recovery／removal +3.609／+0.172 ns。兩個 RF 停止 FF 的 PRE 仍是 `source_hold_ff/Q` 驅動，各有 recovery −0.465 ns、removal +0.146 ns。在兩個來源撤回轉移中，實際 PRE 下降可達，兩級的 D 同時維持 1。這項二值證據保留給實體釋放分析，兩個 PRE 的 max/min 依舊受檢。候選尚未掛入整板。[子件拓撲與 CDC](../results/ps_board_012_manager_hold_fanout_native_001/QA.json) · [來源下降與原生邊緣](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_HOLD_FANOUT_MODEL_001/PRE_RELEASE_EVIDENCE.json)

### BRAM 21 共用輸入的 routed 終態

只改 `mem_reg_bram_21_i_3/I0` 的路由。該腳由 12 個 PIP 變為 8 個，slow.max 374→220 ps，fast.min 203→127 ps。其餘 29 個同網負載維持原 PIP 路徑，其中 22 個量得角落延遲變化。下游兩顆 BRAM 21／53 的八個接腳、site pins、PIP 和角落延遲均相同。BRAM 21 四腳 setup 最少 +0.097 ns，hold 最少 +0.780 ns。原同源時脈 STA 的 2,392 個 setup 與 2,387 個 hold 全正，最差 +0.003／+0.084 ns。[實體圖、全板端點與收據](../results/ps_board_012_bram21_split_input_001/QA.json)

初次比較沿用「2,048 筆 combiner 裕量逐值相同」的條件，因修改的正是兩個 decoder 共用的寫入控制支路而未選取。從原輸出核對全部 2,048 個起終點、時脈及已計時弧，只有資料延遲和裕量改變。BRAM 21／53 的固定 32 個 setup 改善 154–155 ps，32 個 hold 減少 75–76 ps，最差保有 +0.589 ns。其餘 992 個 setup 變動 −5 至 +6 ps，992 個 hold 變動 −1 至 +4 ps，最差仍為 +0.140／+0.530 ns。整個 ADC→DAC 表有 357 筆裕量或資料延遲變動，起點替換為零。用同一批報告完成獨立處理，路由沒有重執行。[兩個 decoder、兩個 combiner 腳的完整有號差量](../results/rx_time_tx_bram_preparation_001/BOARD_012_BRAM21_SPLIT_INPUT_001/QUALIFIED.json)

選 `3a347785…` 作 012 的離線整板基線。276,079 條網全通、六項 DRC 為零。全板由 28 setup、18 recovery 變為 25 setup、18 recovery，WNS／TNS −3.302／−52.435 ns，hold／removal／pulse 數均為零。剩餘 43 項的完整起終點、裕量、需求、資料延遲與邏輯層數逐欄一致。CDC 2,321 筆及有效 XDC 同序，66 個分流、44 個 manager reset／握手、RF 本地解除、UDP 152 筆和兩個 bus-skew 0.791／0.630 ns 逐項核對。兩個 97,440 B 的 012 raw 與 027 Host CRC／JPEG 輸入逐位元組相同。下一輪查 RFDC→AGC 六腳及獨立的 manager PRE 實體釋放。[新 DCP 與 25 組餘項](../results/rx_time_tx_bram_preparation_001/BOARD_012_BRAM21_SPLIT_INPUT_001/SELECTED.json) · [同批 027 原始資料身分](../results/rx_time_tx_bram_preparation_001/BOARD_012_ADC_LAST_DIN_HOLD_001/SAME_BATCH_027_IDENTITY.json) · [AGC 競爭腳](../results/rx_time_tx_bram_preparation_001/BOARD_012_BRAM21_SPLIT_INPUT_001/NEXT_AGC_SCOPE.json)

### 012 RFDC→AGC 的兩個主要 DSP 支路

現版 Q 路兩個固定起點經同一個 P[10]，A[6]／A[8] 完整時脈 setup 為 −0.125／−0.124 ns，hold +1.359／+1.363 ns。兩個 RFADC→DSP 實體段的 slow.max 均為 1,371 ps。I 路四個負端點共用 A[16]，此網有 31 個實際負載。依同一原約束的 fast.min、全局 hold、slow.max 設限，試驗兩個 Q 輸入、共同輸出、I 路 A[16] 與 A[2]。Q 的兩個輸入改走新 PIP，固定 setup 到 −0.116／−0.118 ns，共同 P[10] 葉腳仍走原 PIP。A[16] 的 slow.max 由 1,412 變為 1,452 ps，原四條負路徑退步約 39 ps，I[11] 新增負 setup。工具的五個 max-delay 路由目標均未達到。[固定輸入邊緣、實際 PIP、全 64×max/min](../results/ps_board_012_agc_cohort_001/QA.json)

試驗全板 26 setup、18 recovery，WNS／TNS −3.302／−52.603 ns，hold／removal／pulse 為零。ADC→DAC 4,779 項、combiner 2,048 項、CDC、有效 XDC、RF 本地解除及 UDP 檢查仍相符。定向候選未納入，離線基線續用 43 違例版。後續轉向同拍暫存重分配，避免再次嘗試同一個 DSP 輸出腳，並查實際 sample 捕捉與註冊後跨 DSP 到輸出兩側。[試驗收據](../results/ps_board_012_agc_cohort_001/RECEIPT.json)

### Manager PRE 在本地 guard 下解除

前一個本地 ACK 版本的遠端來源實際可解除兩個 PRE。新試驗用同一顆 LUT2 的 INIT 0xE 合併 source_hold 與本地 guard，只驅動兩個前端 FDPE 的 PRE，保持五個實際 FIFO CLR 由最後 RF FF 驅動。144 個可達狀態及 756 個轉移維持原隔離，12 個停鐘／交易案例逐項相同。新的功能網表用相同 311 routed 來源飛行時間重播 24 個重新停鐘案例，觀察到 48 次來源撤回皆保持兩個 PRE、40 次 PRE 下降皆由 RF guard、24 次停鐘中設起。兩個測試相位的最短 guard 至來源撤回分別為 18.660／18.680 ns。[相位重播與實際腳位](../results/ps_board_012_manager_guarded_pre_phase_001/QA.json)

原生子件的本地解除至兩 PRE recovery／removal 為 +3.522／+0.213 ns，五個本地 CLR 為 +3.609／+0.172 ns。原始跨域 remote arc 仍受檢，為 −0.538／+0.184 ns，且工具判定一筆 CDC-10 Critical。最短 18.660 ns 為功能網表測試觀測值。要證明實體遮蔽，仍須以同版 placed 的 guard／ACK／source 路徑核對兩個 LUT 端輸入的角落先後，以及新停止與舊 guard 撤回交錯時的 PRE 脈寬。候選維持獨立子 DCP。[實際原生最大／最小報告](../results/ps_board_012_manager_guarded_pre_native_001/QA.json) · [實體量測門檻](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_001/PHYSICAL_HANDOFF.json)

### AGC 同拍輸入暫存的子件驗收

候選在原資料取樣緣同時保存四個 16-bit lane、當拍 gain 和 bypass，再由乘法及選擇器提供輸出。原 AGC estimator 繼續接原 RFDC 資料，樣本延遲維持一拍。實際 divider 的 133,697 拍均符合原資料、wrapper 腳和 AGC 狀態，含每種模式 65,536 個有號輸入、37 次增益變動與三次 AXI 寫入。[同拍 XSim 與 RTL 差異](../results/ps_board_012_agc_input_register_xsim_001/QA.json)

在相同 4.069 ns OOC I/O 試驗中，原、新均核對 64 個 sample capture 與 64 個實際 DSP 資料弧。輸入 capture setup 最小 +2.192→+4.019 ns，hold −0.042→−0.075 ns。新暫存經 DSP 到輸出最小 setup／hold +1.891／+0.499 ns。所有時脈起點到外部輸出最差 setup +3.929→+1.881 ns，顯示乘法延遲已移到輸出側。依生成流程把同份候選 RTL 合成為實際原生子 DCP，369 個連接腳及方向與 012 一致、內含 XDC 逐位元組相同。下一個整板測量要沿實際 RFDC C→新 sample D 核對 min，同時量 DSP→下游消費者的 max/min。[逐位時序及邏輯映射](../results/ps_board_012_agc_input_register_native_001/QA.json) · [原生子 DCP 及實際編譯路徑](../results/ps_board_012_agc_input_register_child_001/QA.json)

在選定的 43 版唯讀查得 64 個 AGC 輸出暫存 Q 經 7,296 個到達關係通往 CFO 的 896 個實際接收腳。每個輸出針對全扇出取最差 max/min，64 個 setup／64 個 hold 的最小值為 +0.353／+0.483 ns。整板驗收固定這份接收腳清單及真實的 RFDC launch，逐一對帳新暫存映射。在同階段原 012 的 117 個子 DCP 中，已核對原始 SHA，預定輸入只替換 AGC。[下游時序與固定接收腳](../results/ps_board_012_agc_output_scope_001/QA.json) · [下一輪輸入身分](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_INPUT_REGISTER_PILOT_001/NEXT_BOARD_INPUTS.json)

### 單一 AGC 子件的整板 post-opt

同一原生整板 link／opt 已逐個核對 117 顆子 DCP 的實際讀取，僅 AGC 的 SHA 改變。RFDC 的 64 個資料位從實際硬核資料腳到新的 sample D，setup 最小 +0.988→+3.051 ns，hold 最小 +0.008→+0.002 ns。原定 896 個 CFO 名稱、7,296 個可達關係均保留。實際受計時的分別是 6,936 個 setup／6,936 個 hold，固定起終點集合對帳。CFO setup 最小 +2.137→+0.051 ns，hold 由 −0.041→+0.060 ns，原 64 個負 hold 轉正。迫使資料實際經 DSP 的最小 hold 是 +0.428 ns。最差 setup 由 `sampled_gain_reg[6]` 出發，資料延遲 3.829 ns，其中邏輯 3.176、估計連線 0.653 ns。[固定兩側、實際編譯及 DSP 路徑](../results/ps_board_012_agc_input_register_board_opt_001/QA.json)

全板 setup／recovery 仍 230，WNS／TNS −1.095／−53.103 ns。此階段的 hold 負腳由 332,446 降至 332,408，WHS −0.762 ns；有差異的時脈組只有 ADC 同域。普通 ADC→DAC 的 2,392 setup／2,387 hold 及另計的兩對非同步檢查逐項相同，原 CDC、RF 本地解除、manager 與 UDP 時序均一致。工具的 XDC 匯出從 985 變為 947 列，逐個確認實際的 39 個 `ASYNC_REG` 屬性使用相同接收單元，其餘 946 條命令及排列順序一致。default DRC 由 145 到 149，新增四個 AGC DSP B 輸入未用內建管線的 DPIP-2 警告。[原 XDC 屬性實測及全板差量](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_INREG_BOARD_OPT_001/PLACEMENT_ADMISSION.json)

以最新 routed `3a347785…` 作實體參考執行一次受控放置，原始 routed 採用版維持 43 個違例。整板放置和舊 012 placed 會分別保存，舊 placed 使用較早 donor。並行執行的 027 重播直接使用原 ADC 刺激、完整 AGC／CFO／FFT／MAC fixture，只有新 AGC 的實際編譯來源不同。待兩個 97,440 B 的輸出完成才比較與原 Host CRC／JPEG 輸入是否逐 byte 相同。[單次放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_INREG_PLACE_001/PLAN.json) · [027 編譯與兩格驗收計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_027_REPLAY_001/PLAN.json)

Manager guarded-PRE 的 487 個腳、內含 XDC 已與 012 實際載入的 child 逐項相符。先前 PRE 有效設起後，二值同步模型最早在第 2 個 RF 緣撤回末級 CLR，第 10 個緣拉高 FIFO resetn，第 11 個緣達寫入就緒；第一至最後對應緣的名目時間為 4.069、36.621、40.690 ns。此範圍以前置 PRE 脈衝確實被辨認及乾淨 RF 取樣為前提。實體上須比較 raw hold 和本地 guard 兩支路到同一 LUT 的 fast／slow，到兩 PRE 的脈寬、skew 與 recovery／removal 繼續保留。[實際 child 身分](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_001/BOARD_BINDING_AUDIT.json) · [同步低脈衝下限](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_001/PRE_LOW_GAP_GATE.json)

### 012 單一 AGC 子件的放置結果

以選定的 43 違例 routed DCP 作 donor，網表匹配 cells／nets 為 99.94%／99.98%，placed 報表的當前重用為 99.92%／99.85%。Vivado 執行的是增量 `RuntimeOptimized`。相較使用較早 donor 的 012 placed，setup／recovery 由 105 增至 630，WNS 同為 −3.302 ns，TNS −55.989→−428.370 ns，hold／removal 54→4，pulse 均為 0。XDC 與 CDC 的比較結果一致，66 個既有 BRAM 分流驅動及位置保持相同，普通 ADC→DAC 的 2,392 setup／2,387 hold 最差 +0.003／+0.084 ns。另兩組非同步 max/min 仍納入逐腳附件。[放置、配對與重用收據](../results/ps_board_012_agc_input_register_placed_001/QA.json)

64 個 RFDC 位元到新取樣器的最差 setup／hold 為 +1.725／+0.724 ns。固定的 6,936 個 CFO setup 關係由 0 個違例增至 6,764，對應 593 個接收腳，含 340 個 DSP M 資料腳、192 個 DSP 輸出暫存腳及 61 個 fabric FF 資料腳。起點依最差路徑分為 `sampled_gain_reg[4]` 的 5,424 條和 bit 5 的 1,340 條。6,936 條 hold 全過，最差 +0.498 ns。最差 setup −1.070 ns 經兩組 DSP，資料延遲 4.861 ns，其中邏輯 3.176 ns、連線估計 1.685 ns，skew −0.234 ns。以相同時脈與邏輯計算，該弧的連線預算為 0.615 ns，單是 bypass LUT 到 CFO DSP B[16] 的放置估計已達 1.245 ns。這版結束於放置，保留 43 違例 routed 012，027 同批 raw 重播沿用原程序。下一個 AGC 架構需保留 AGC 與 CFO 運算之間的暫存邊界，並以真正受計時的取樣腳和原 sample／gain／bypass 同拍語意先做局部驗證。[最差完整時脈路徑](../results/ps_board_012_agc_input_register_placed_001/work/candidate/CFO_0_I_15_max.rpt) · [全部固定 CFO 配對](../results/ps_board_012_agc_input_register_placed_001/PAIRS.json)

### 012 guarded-PRE 的整板 opt

實際 link 的 117 個子 DCP 僅 stream manager 改變。archive XDC、487 個介面腳、其餘 116 個 DCP SHA 及有效的 39 個 `ASYNC_REG` 物件已逐項對帳。全板 opt 的 setup／recovery 230→226，WNS／TNS −1.095／−53.103→−1.095／−50.302 ns。兩個 PRE 的 RF 本地下降 recovery／removal 最差 +3.361／+0.074 ns，UDP source hold 的形式檢查為 −0.733／−0.624 ns，下游五個 FIFO CLR 的本地解除為 +3.448／+0.033 ns。普通 ADC→DAC、UDP 資料預算、bus-skew 與 RF 本地解除逐列一致。CDC 2,321→2,316，critical 26→25，移除兩筆 FIFO CLR 的 CDC-7，加入第一級 PRE 的 CDC-10。只更換 manager 的獨立放置已啟動，續查 raw hold 與本地 guard 到同個 OR LUT 的兩角延遲及兩個 PRE 的有效邊緣。繼續保留原 XDC 時序檢查。[整板 opt 結果](../results/ps_board_012_manager_guarded_pre_board_opt_001/QA.json) · [物件、約束與放置條件](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_BOARD_OPT_001/PLACEMENT_ADMISSION.json)

### TX 雙 bank 到 OFDM 的固定範圍

選定 012 的 bit 23 剩餘 setup 為 −0.111 ns，由 bank 0 的八顆 RAMB 級聯起動，資料延遲 3.843 ns，其中邏輯 2.601 ns、連線 1.242 ns。級聯七段各 0.032 ns；級聯外兩段為 0.471、0.498 ns，末段 0.049 ns。在同一選定 routed DCP 的副本上查兩個 bank 到全部 64 個 OFDM 資料腳的 max/min、未限起點的競爭路徑和兩個 bit 23 實際 PIP 集合。依本輪的 setup／hold 餘裕篩選兩段實體候選。[選定 DCP 與八顆 RAMB 範圍](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_OFDM_NEXT_SCOPE_001/SCOPE.json) · [唯讀查詢計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_OFDM_NEXT_SCOPE_001/PLAN.json)

同一條 4.069 ns DAC 時脈下，兩個 bank 各取得 64 個 setup 及 64 個 hold。Bank 0 唯一負 setup 是 bit 23 的 −0.111 ns，該位 hold +0.720 ns，全組 hold 最差 +0.277 ns。Bank 1 全組 setup／hold 最差 +0.046／+0.222 ns，bit 23 為 +0.158／+0.248 ns。不限定來源的 64 腳仍只有 bit 23 負 setup，hold 最差 +0.164 ns。Vivado 唯讀程序正常關閉；原 Python 審查缺模組搜尋路徑，兩筆實體列另多出一個 `+` 欄位。已在獨立結果從原 384 筆時序與兩份完整 max/min 確認並修整該欄，保留原始收據與報表。[完整固定 bank 配對與補驗](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_OFDM_NEXT_SCOPE_001/BANK_READBACK.json)

定向候選已核對上述兩網各有一個實際負載。由同一 bit 23 的 111 ps setup 缺口，分配每段縮短 76 ps，預留合計 41 ps 名目 setup 裕量。兩段 fast.min 為 233／256 ps，slow.max 471／498 ps，逐段 through hold 最小 +0.720／+0.654 ns。候選路由器的 max 目標為 395／422 ps，兩段同時測試。依實際兩角結果、雙 bank 全 384 條 timing rows、全板違例、ADC→DAC、UDP bus-skew、CDC 與固定 BRAM 分流判斷採用。[兩段路由及整板驗收計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_OFDM_NEXT_SCOPE_001/ROUTE_PLAN.json)

兩個指定負載的路由目標未達，路由器分別回報 533／561 ps。兩段回到原 PIP，兩角的實際 net delay、384 筆固定時序及全板 43 筆違例均相同。WNS／TNS −3.302／−52.435 ns，hold／removal／pulse 均為零。ADC→DAC 普通群、UDP 0.791／0.630 ns bus-skew、CDC、六項 DRC 及 BRAM 分流通過保護檢查。停止同址兩段重繞。Bank 0 專用 LUT3 現位於 `SLICE_X62Y156`，共享 LUT6 與 OFDM 接收 FF 同在 `SLICE_X52Y127`，末段僅 0.049 ns。接下來只評估搬動專用 LUT3，以其三個實際上游、共用選擇器及附近空 BEL 先做唯讀篩選。[候選終態](../results/ps_board_012_tx_bram_ofdm_bit23_route_001/QA.json) · [鄰近 BEL 及實際 fan-in 查詢](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_OFDM_NEXT_SCOPE_001/LUT_SITE_PLAN.json)

查到八個空 BEL，選 `SLICE_X58Y140/F6LUT` 後，304,776 個已放置 primitive 的位置與 BEL 對帳只有 bank 0 專用 LUT3 搬動。XDC 匯出增加該 LUT 的 LOC 與 BEL，時序命令逐欄相同。兩個目標資料段的 slow.max 分別由 471／498 ps 變為 697／634 ps，bit 23 setup／hold 由 −0.111／+0.720 ns 成為 −0.530／+0.881 ns。Bank 1 及其餘 42 個整板違例對帳相同，WNS／TNS −3.302／−52.854 ns，全板仍為 43，hold／removal／pulse 均零。因同址繞線與單顆 LUT 搬移兩種受控方案都未改善，結束此範圍的物理微調。[八個 BEL 與三輸入完整時序](../results/ps_board_012_tx_bram_ofdm_lut_site_scope_001/QA.json) · [實體搬移與整板終態](../results/ps_board_012_tx_bram_ofdm_lut_move_001/QA.json)

固定 012 實際合成的 grid buffer 以 `load_output` 在已發布 bank 發出同步 RAM 讀，使用同一拍的 `selected_output_bank` 和 head tag，`output_word[64]` 隨 64 位資料提供 TLAST。`grid_release` 只在已接受的首輸出字，現有 `read_next` 只在送出非末字後推進。如果試驗在 RAM 與共用 select 間設暫存，需同時分開已發讀、暫存佔用、OFDM 已接收三個狀態，帶同一個 bank／epoch／格序號及 head／TLAST。滿載同拍出入需保存舊讀與新讀各自的 tag。fault、停鐘 reset 和 epoch 更換必須阻止暫存殘留被發送。編譯與本地逐拍確認吞吐量、讀發行後 reset、首字 ACK、stall 和末字；與現行 24,360 筆真實接收後才評估新子件進整板放置。[實際編譯的讀出與寫入紀錄 RTL](../results/ps_board_068_descriptor_012_native_001/work/source/RTL/tx_continuous_grid_buffer.sv)

### 012 guarded-PRE 放置與 routed 兩角候選

單換 manager 的放置已完成。與仍使用較早 donor 的 012 placed 對照，setup／recovery 105→37，WNS 同為 −3.302 ns，TNS −55.989→−40.379 ns，hold／removal 54→2，pulse 為零。66 個分流位置與驅動相同，ADC→DAC 普通群及額外兩對均為正。兩個真實 PRE 的本地 recovery／removal 各 +3.354／+0.215 ns；UDP 來源的形式檢查各 +1.169／−2.725 ns，其中 removal 時脈偏斜 +2.985 ns、資料延遲 0.372 ns。下游五個 FIFO CLR 的本地解除最差 +3.157／+0.161 ns。放置的 CDC critical 仍為 25，只有兩列其他模組的代表起點切換至 reset replica。兩個 PRE 共用 OR LUT，本地、遠端輸入尚有 antenna，輸出到 PRE 尚未完整繞線。已將這份 placed DCP 獨立送往 routed 兩角查詢，保留所有 timing checks，並輸出實際 clock pin、FF、LUT 與 PRE 的 max/min、SDF REC/REM 與 pulse 項目。前輪的 18 個採用版 recovery 仍獨立追蹤。[manager placed 收據](../results/ps_board_012_manager_guarded_pre_placed_001/QA.json) · [routed 兩角計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_PLACE_001/ROUTE_PLAN.json)

Guarded-PRE 的 276,079 條網路全部繞通。實際增量繞線策略為工具覆寫後的 `RuntimeOptimized`。整板群統計為 244 setup／recovery、零 hold／removal／pulse，WNS／TNS −3.302／−73.567 ns。固定 2,392 個普通 ADC→DAC setup 接收腳有 203 個退步至負裕量，最差 −0.351 ns。其中 163 個由 `ctrl_reg_synch_reg[32]` 起動，40 個由 decoder read select 起動。受測的 2,387 個同組 hold 均正，另計的兩組 reset 目的腳也全正。CDC 從 placed 到 routed 2,316 筆逐項相同，包含既有的 25 筆 critical 和 manager PRE 的 CDC-10。原 XDC 有效命令對帳一致。此 routed 結果供 reset 機制審查，整板仍採 43 版。[routed 完整時序及 CDC](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_PLACE_001/ROUTED_READBACK.json)

兩個 PRE routed 本地 recovery／removal 各 +1.081／+1.436 ns，UDP source hold 形式檢查各 −1.918／+0.066 ns。五個 FIFO CLR 本地解除最差 +3.212／+0.198 ns，兩級 RF stop pipe +3.744／+0.066 ns。按兩角 SDF、FF C→Q、到 OR 的路由與 LUT 估算，兩個 PRE 均要求本地上升相對遠端下降至少領先 −0.717 ns，下一次本地下降至少落後遠端下降 1.905 ns。兩角保有 PRE high／low 275 ps 與 falling PRE recovery／removal。Vivado 的八組 rising 查詢無 recovery／removal 弧，原審查腳本錯把它們列為必要項，已從完整原報表補驗八組下降弧和 SDF。保留原例外與源保持行為。[實際路徑、SDF 和補驗](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_PLACE_001/ROUTED_READBACK.json)

新的異步停止從固定 D=0 的 source FDPE 的 PRE→Q arc 起算。更正原通用 C→Q 計算法後，fast／slow 角要讓 OR 一直為高，source PRE 需比 RF guard 的本地下降 C 緣領先 1.277／1.929 ns。兩者同時起動時，按同角的極端 SDF 傳播組合，兩個目的 PRE 的低脈衝上限分別為 1.635／2.711 ns。因此可在一個名目 4.069 ns RF 週期內出現低脈衝，還需核對其與接收緣、實際 permit 入口及復鐘相位的關係。本計算使用兩個元件腳的相對時點。[已核對的 PRE→Q 與實際共同路由](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_PLACE_001/PRE_EDGE_LAUNCH.json)

正常交接的名目下限可由 RTL 的實際取樣順序導出。local guard 上升後，RF ACK 最早下一個 RF 緣生效，UDP 首級可在隨後第一個可用緣接收，再經第二級與使用已更新 CE 的下一緣撤回來源。下限為一個 RF 加兩個 UDP 週期，16.869 ns。source hold 撤回後，request 最早隔一個 UDP 緣下降，RF 首級接收後再經第二級與 local guard 更新兩個 RF 週期，下限 14.538 ns。上電 INIT 及再次斷言的競爭需分開判斷。這兩個數字採用乾淨名目時脈且允許跨域相位間隔趨近零。後續須對照各 FF 實際時脈腳與兩角延遲，延續保留 CDC-10 及形式 recovery。[守門 RTL 與真實回覆順序](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_001/fifo_restart.sv)

獨立 manager routed 的 `source_hold_ff/PRE` 由 `INIT=4'h7` 的 NAND 驅動。兩個有效低來源分別為 peripheral reset 的 FDRE 與 GPIO 同步第 4 級，兩者實際時脈均為 6.400 ns TXOUTCLK。LUT I0／I1 的 routed slow.max 為 2.429／2.249 ns，LUT 輸出到 source PRE 為 0.607 ns。依已取回的六組本地 max/min，以兩個報表的最小 DCD−SCD 並扣 setup uncertainty，正常順序的同域實體時脈腳間隔分別估為 15.903／13.775 ns，高於兩角 OR 正常遮蔽門檻。這組估計用乾淨取樣順序和零跨域等待，仍需區分新的斷言相位、停鐘復甦和亞穩態。[來源 PRE fan-in](../results/ps_board_012_manager_pre_ingress_001/QA.json) · [正常交接的實際時脈腳估計](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_PLACE_001/NORMAL_HANDOFF_CLOCK_PIN_REVIEW.json)

從兩顆實際 UDP 來源 FDRE 的 C 腳起算，兩個目的 PRE 的 slow corner 斷言延遲為 peripheral 5.266–7.804 ns、GPIO 5.238–7.640 ns。若來源 C 與 RF guard C 同時起動，低間隙上限分別為 5.861／5.697 ns，已跨過 4.069 ns 的穩定 RF 週期。先前的 2.711 ns 長度是從 source FDPE 的 PRE 腳起算。再納入末級 PRE→Q 與五條實際 CLR 支路，從兩級已設起、restart count 為零的狀態，在新斷言相對 guard 下降的 ±1 個名目 RF 週期範圍內，最寬的保守取樣窗為 11.218 ns，最多涵蓋 3 個乾淨 RF 緣。它可能短暫移除末級 CLR，穩定時脈模型中的 FIFO resetn／write epoch ready 分別至少需要 10／11 緣。第一次匯出找不到最佳化後的容器，改用實際可解析的三個父階層，取得六個同版 SDF 切片。修正回讀器的局部變數遮蔽後沿用輸出。復鐘實際週期間隔、亞穩態和全部斷言相位仍需獨立確認。[外部 FDRE 到 PRE 的兩角](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_PLACE_001/REASSERTION_SDF_READBACK.json) · [下游 CLR 的條件取樣窗](../results/rx_time_tx_bram_preparation_001/BOARD_012_MANAGER_GUARDED_PRE_PLACE_001/REASSERTION_SAMPLING_APERTURE.json)

### 012 AGC 的完整 027 數位重播

XSim 以同一個原生 AGC 候選 SHA 完成既有全部 ADC→FFT→MAC 路徑。兩格各 97,440 bytes，與原 027 及 Host 實際解碼輸入逐 byte 相同，沿用同批 6／6 CB、2／2 TB CRC 及 JPEG 影格 1、11。保留 24 個 RXR datagram、29 個 FCS，TX 獨立原 fixture 的 grid／OFDM／DAC 記錄逐份相同。繼承的末段 reviewer 比較舊 joint status，已從已關閉的結果補驗，前 15 個工具均正常完成，無須重播。AGC 候選仍停在放置篩選。[實際 AGC SHA、兩格與 Host 雜湊](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_027_REPLAY_001/AGC_027_READBACK.json)

### 012 TX 的 per-bank 讀出暫存

由 012 實際原生 RTL 換成兩個 bank 各自先暫存 64 位 data 與 TLAST，再進共用選擇器。BRAM response 槽與輸出槽分開保留，pop／capture／issue 可同拍。Grid release 由實際首字握手發出。16 個既有 grid buffer 案例加針對性逐拍測試通過，測得 30 次同時 pop／capture／issue、正常雙 bank 周轉首批三格共 21 個無氣泡連續轉移、兩個有待取 BRAM response 的停鐘 reset，以及一個非法 TLAST 後的封鎖。初次 elaboration 補上 012 三個新增寫入觀測腳，末段 reviewer 的 aggregate continuity 應為 35，含兩個復歸後的新格各 7 個轉移，已核對原模擬終態。[逐拍、reset 與錯誤寫入](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/XSIM_READBACK.json)

接回實際 TX mount 和映射後的 manager，兩格 24,360 筆真寫入含 bank、地址、data、keep、TLAST、nonce、epoch、sequence、credit、fault、commit 逐筆與 012 對照相同。兩筆 release 晚 2／1 拍，allocate 時點一致，這份測台的 CP 和 DAC 驅動及完成時點相同。RX 輸出也與原 027 Host 兩格相同。另啟動真實生成 OFDM／UPS 的單獨重播，直接查 30,944 筆 CP 和 247,552 筆 DAC 數位輸出。[已掛載的交易證據](../results/ps_board_012_tx_bram_registered_read_session_001/QA.json) · [生成 OFDM／UPS 重播計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/GENERATED_PLAN_002.json)

同原生 recipe 實際只改 buffer。1,036 個子件腳、內嵌 XDC、44 顆 BRAM 每 bank／lane 的寬度與級聯均相同。兩個 bank 各有 65 個 fabric 暫存器，可達相同 64 位 grid 資料和 TLAST。130 條 BRAM→capture 的 max/min 全過，最差 +1.021／+0.178 ns。capture CE 的最差 +3.324／+0.217 ns，新增 read controller 最差 +2.629／+0.083 ns。原生全子件 setup／hold +0.871／+0.061 ns→+0.795／+0.061 ns。只換此 TX 子件的整板 post-opt 已啟動，量測兩段資料時序、capture CE、既有 TX 固定腳、ADC→DAC、UDP、reset 與 CDC。[原生實際腳、時序和 DCP](../results/ps_board_012_tx_bram_registered_read_native_001/QA.json) · [整板 opt 方案](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/BOARD_OPT_PLAN.json)

整板 post-opt 確認共 117 個實際載入子 DCP，僅 TX owner SHA 改變。兩個 bank 的 130 個 BRAM→capture setup／hold 最差 +0.908／+0.021 ns，兩組 capture CE 為 +3.090／+0.078 ns。兩 bank 各 64 個固定 OFDM 腳與全部起點競爭組都完成配對，setup 最差由 +0.667 變為 +3.514 ns。OFDM capture 的新短路徑最差 hold −0.053 ns，64 個固定終點在 pre-place 結果為負。整板 setup／recovery 都是 230，WNS／TNS 同為 −1.095／−53.103 ns，hold／removal 332,446→332,563，pulse 為零。普通 ADC→DAC 的 4,779 筆與 UDP、manager、本地 RF 保護逐欄相同。另收錄兩個 DAC release CLR 的 hold +0.014→−0.005 ns。CDC critical 仍為 26，只有同一 CDC-12 的起點從 watchdog sticky[3] 改列 armed；全 fan-in 將逐腳回讀。39 個 ASYNC_REG 實際物件與其他有效 XDC 命令對帳一致，DRC 無新增。以選定 012 試一次增量放置，查短 hold、兩級資料和受保護的 66 個 BRAM 分流。[同階段全板結果](../results/ps_board_012_tx_bram_registered_read_board_opt_001/QA.json) · [增量放置與 CDC 全來源計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/PLACE_PLAN.json)

生成 OFDM／UPS 的同批兩格重播已終收。實際載入 012 的 12 份 TX RTL 和 012 生成 wrapper。重放 198 筆 AXI 設定，回讀四筆原生 PS 設定寫入。24,360 個 grid、30,944 個 CP、247,552 個 DAC 字的 data／KEEP／TLAST／trigger 與保存的數位對照逐筆一致。DAC 有 247,551 個連續拍差，最終六個 TCC1 階段各完成兩格。初次展開因 005 包裝器引用舊 mount 名稱停止，改用已綁定的 012 包裝器後才執行模擬。原終態收據的六個工具均正常關閉。[生成 OFDM／UPS 及資料逐筆收據](../results/ps_board_012_tx_bram_registered_read_generated_002/QA.json)

以目前採用 routed 012 作實體 donor，TX-only 候選已完成放置。對照為使用較早 donor 的原 012 placed，整板 setup／recovery 105→42、hold／removal 54→18、pulse 為零，WNS／TNS −3.302／−55.989→−3.302／−52.259 ns。網表匹配 cells／nets 99.69%／99.90%，placed 實際重用 cells／nets／pins 99.53%／99.05%／99.09%。66 個 BRAM 分流位置與驅動器一致。兩組 BRAM→capture 最差 +0.488／+0.158 ns，capture CE +2.508／+0.179 ns。兩個 bank 與競爭起點的 192 條 OFDM setup 由 4 條負裕量清為零，合計最差 setup／hold +0.940／+0.059 ns。普通 ADC→DAC 最差 +0.003／+0.084 ns。放置的有效 XDC 對帳一致，同一 PFS CDC-12 腳的 26 個邏輯起點逐筆相同。保留的 18 筆負 hold 涉及控制等路徑，進入單次增量繞線，後續以 routed 收據判定。[放置結果](../results/ps_board_012_tx_bram_registered_read_placed_001/QA.json) · [整板繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/ROUTED_READ_PLAN.json)

TX-only 候選完成繞線，276,207 條可繞網路全通，routing errors 為零。布線器實際使用增量 donor 的 `RuntimeOptimized`，覆寫命令的 `NoTimingRelaxation`。cells／nets 網表匹配 99.69%／99.90%，routed 實際重用 cells／nets／pins 為 99.53%／98.88%／96.12%。130 個 BRAM→capture 最差 setup／hold +0.363／+0.164 ns，130 個 capture CE +0.298／+0.175 ns，192 個兩 bank 與不限起點的 OFDM 路徑 +0.892／+0.029 ns。原 bit 23 bank 0 的 setup −0.111 ns 成為 +3.056 ns，目的腳不限來源改為 +1.964 ns，對應 hold +0.359 ns。66 個 BRAM 分流、UDP 兩字 0.791／0.630 ns bus-skew、manager／本地 RF 保護及有效 XDC 對帳一致。CDC 仍為 2,321 筆，其中 26 筆 critical，同一 PFS CDC-12 的代表起點由 sticky fault bit 3 改為 armed，完整 26 個邏輯起點相同。六項共同比較的 DRC 兩版均零，保留候選全規則報告的 157 筆供單版查閱。原審查器誤拿六項基線報告和候選 default rule deck 比較，已用原始已關閉報表補驗，保留原收據。[修正回讀與同階段比較](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/routed_readback/QA.json) · [繞線工具原收據](../results/ps_board_012_tx_bram_registered_read_routed_001/RECEIPT.json)

整板為 32 setup、18 recovery、零 hold／removal／pulse，WNS／TNS −3.302／−53.188 ns；原採用版 25／18，−3.302／−52.435 ns。回復 7 個端點、新增 14 個、保留 36 個，其中 12 個新增 setup 都是 ADC→DAC 的固定 BRAM 資料腳。2,392 個受測 setup 最差由 +0.003 變為 −0.262 ns；2,387 個 hold 皆為正，最差 +0.123 ns。新負端點中，decoder 9→FIFO 0 `DINADIN[27]` 有 9 個，decoder 6→`DINADIN[21]` 有 2 個，decoder 5→`DINADIN[5]` 有 1 個。最差鏈由同一 MMCM 的 CLKOUT1→CLKOUT0 計時，具 +0.205 ns clock skew，4.096 ns 資料延遲中有 3.736 ns 為連線，其中 32 負載的末段資料網為 2.537 ns。整板仍採原 43 版，保留已驗的 TX 結構供下階段使用。已啟動唯讀固定起點的配對，對兩版查 12 條資料線的 max/min、decoder 0／5 經 combiner I0／I1 同 256 個腳與兩個生成時脈。[新增與回復的端點](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/routed_readback/PASSED_AND_REMAINING.json) · [實際完整 clock/path 報告](../results/ps_board_012_tx_bram_registered_read_routed_001/work/FAILURES.rpt) · [唯讀再分群](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/adc_regression/PLAN.json)

12 個固定起點的 max／min 配對已終收，兩版實際時脈來源、波形、相位與 12 條 setup 的 skew 逐欄一致。最差 decoder 9 同起點由 +0.472→−0.262 ns，末段 `dina[27]` 1.838→2.537 ns，邏輯 0.321→0.360 ns。其九個負腳的末段各增 0.370–0.728 ns。decoder 5 的 `dina[5]` 末段增 0.582 ns，decoder 6 的兩腳末段相同，退步集中在共用 selector 第一段 +0.033 ns。12 個新負 setup 端點的同起點 hold 最差 +1.120 ns。兩個 decoder（0／5）經 combiner I0／I1 各有 256 個 max 和 256 個 min，兩版本全為正。下一步僅對上述三條路核對 physical leaf、BEL 和實際 PIP，查採用版路由能否提供受控的增量實體參考。[相同起終點與兩角回讀](../results/ps_board_012_tx_read_adc_regression_001/QA.json) · [三網實體唯讀計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/adc_route_reuse/PLAN.json)

固定路由的候選必須先確認實際 driver、所有負載所在的 BEL 與 LUT 腳位。即使網名與 sink 名相同，也需先查 donor PIP 資源是否已被候選的其他網路占用。這輪三網只收集映射與路由，後續依結果才選擇保留或重建分支。[Vivado 2022.2 UG903 Fixed Routing](https://docs.amd.com/r/2022.2-English/ug903-vivado-using-constraints/Fixed-Routing)

三網的實體比對已終收。兩版的唯一 driver、全部負載與 site nodes、實際 pin／BEL 映射均相同。`dina[5]` 各 32 個負載，369／340 個 PIP 只有 270 個共用。`dina[27]` 各 32 個負載，319／324 個 PIP 只有 61 個共用。decoder 6 selector 各 38 個負載，137／130 個 PIP 共用 111 個。查原本 absent 的 donor PIP（依序 99、258、26）與所在 nodes 是否被候選的其他網路占用後，才試套物理資源。採用條件仍包含 TX 兩級、普通 ADC→DAC 全部固定腳、66 個 BRAM 分流、UDP、CDC、整板時序和 DRC。[實體映射、PIP 差集與收據](../results/ps_board_012_tx_read_adc_reuse_scope_001/QA.json)

兩個 routed 版本的 18 個 recovery 目的腳逐一相同。以完整展開路徑分類，stream manager FIFO 有 5 個、SID1 ADC raw release 2 個、HPM1 暖重置 PRE 1 個、HPM1 UDP target release 4 個、PFS startup fault 和 watchdog request PRE 各 1 個，PFS UDP／sample release 各 2 個。Manager、SID1、HPM1 的 12 個裕量相同，PFS 兩個事件 PRE 各退 0.002 ns，PFS 兩組 release 共四個各增 0.082 ns，仍有負裕量。[兩版 18 個 recovery 逐腳對帳](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/routed_readback/RECOVERY_GROUPS.json)

### HPM1 INIT0 啟動邊界

採用 012 實際載入的 HPM1 子 DCP 和封存原生 SHA 一致。用 012 生成 `design_1_helix_hpm1_control_0_0` wrapper 合成，524 個介面腳與 in-context XDC 對帳一致。新兩級映射為 INIT0 / ASYNC_REG FDCE，原先直達 `startup_armed_reg/D` 的 `ctrl_resetn` 起點改為本地 release pipe 第二級，原 `ctrl_reset_event_reg/PRE` 的暖重置來源保留。原生用 10.0／6.4 ns 介面時脈查域內啟動，setup／hold +9.516／+0.103 ns 變為 +9.518／+0.085 ns。已啟動單獨重掛 HPM1 的整板 post-opt，查實際 UDP→PS 的啟動與暖重置路徑。[生成 wrapper 與原生映射](../results/ps_hpm1_startup_cdc_012_mounted_native_001/QA.json) · [117 子件唯獨更換 HPM1 的計畫](../results/rx_time_tx_bram_preparation_001/HPM1_STARTUP_CDC_012_NATIVE_001/BOARD_PLAN.json)

整板 post-opt 已終收，117 個實際子 DCP 只有 HPM1 SHA 改變。UDP→`startup_armed/D` 的 max/min 由 +0.002／−0.336 ns 變成無該弧。UDP→原暖重置 PRE 仍為 −0.112／−0.260 ns，新兩個 CLR 也各為 −0.112／−0.260 ns。既有暖重置的 CDC-15 換成 CDC-7，啟動 D 腳的 CDC-1 換成同步 release 第一級的 CDC-9，critical 數維持 26。總 setup／recovery 230→232，WNS／TNS −1.095／−53.103→−1.095／−53.302 ns，hold／removal 332,446→332,449，pulse 維持零。ADC→DAC 固定範圍、UDP、manager／RF 局部保護和 145 筆整板 default DRC 對帳一致。匯出的 39 個既有 ASYNC_REG 物件一致，候選新增兩個 RTL 屬性。保留此版作啟動路徑的獨立證據，先處理暖重置 PRE 與新增 CLR 的實際解除，再決定是否放置。[整板 post-opt](../results/ps_hpm1_startup_cdc_012_board_opt_001/QA.json) · [CDC 逐項比較](../results/ps_hpm1_startup_cdc_012_board_opt_001/CDC_DELTA.json) · [物件及 DRC 回讀](../results/rx_time_tx_bram_preparation_001/HPM1_STARTUP_CDC_012_NATIVE_001/BOARD_XDC_READBACK.json)

### HPM1 暖重置的黏滯事件

用與 INIT0 啟動版相同的 012 生成 wrapper。保留 PS 域兩級啟動 release、PS reset 事件及原目標 reset；control 暖事件改由已 arm 與 raw reset 共同驅動 INIT0 FDPE。原生映射確認該 FF 的 C、CE、D 都接地，PRE 的來源是 `startup_armed` 和 `ctrl_resetn`，在原生查詢無 PRE recovery／removal 時序弧。七個 XSim 案含 GSR 後的 arm 前短脈衝、arm 後短脈衝、暖停止時 PS 無時脈。後者保留 IRQ；arm 後立即被 reset 的已排隊讀取回 SLVERR、目標接受零。相同三頁 CSR／PFS 治具接受 AW／W／AR 各 9 筆，DECERR、SLVERR、逾時首因 `0x00000800` 與零遲到握手均一致。已單獨送整板 post-opt，續查 PRE 映射、跨域報告與原 raw release CLR；復鐘相位與實際 PRE 脈寬仍待驗。[七案與原生映射](../results/ps_hpm1_warm_sticky_012_native_001/QA.json) · [三頁 CSR 及 PFS](../results/ps_hpm1_warm_sticky_012_aperture_001/QA.json)

### 012 TX 暫存的 ADC 局部繞線

占用查詢以原 50 版副本逐一讀取已繞網路，只記錄三條 ADC 網涉及的 PIP／nodes 和擁有者。另用獨立副本，以實際資料位 5／27 負腳和 decoder 6 共用 LUT 腳為 11 個目標，先重新查 max／min，再分批把可用 fast.min／slow.max 代入 Vivado 的 pin 級繞線窗。這項試驗由 Vivado 使用當前資源尋路，預先重查由同一 driver 直達這 11 腳，不套用 donor 的固定路由或新的 timing exceptions。整板仍以原 43 版作採用參考。[唯讀占用計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/adc_occupancy/PLAN.json) · [分支時序控制計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/adc_directed/PLAN.json)

局部繞線終態採用 `a1973ffd…` 作新的 012 離線整板基線。與未修的 50 版相比，只清除 12 個 ADC→DAC setup，沒有新增違例，剩餘 38 筆完整路徑列逐欄一致。Vivado 對 selector 的解線曾回報同一物理分支涉及多於一個 sitepin，其後 276,207 條可繞網全部繞通並核對完整全板。ADC→DAC 普通 setup／hold 共 2,392／2,387 個，全為正，最差 +0.006／+0.123 ns。先前的 43 版作可回溯參考，WNS 保持 −3.302 ns，TNS −52.435→−51.893 ns，20 setup、18 recovery，hold／removal／pulse 為零。

TX 兩級資料報告、95 個 TX 固定腳、66 個 BRAM 分流、UDP、manager／RF 保護與有效 timing XDC 通過對帳。從 50 版到新基線的 2,321 筆 CDC 逐項相同。兩字 bus-skew 保持 0.791／0.630 ns，六項同範圍 DRC 皆為零。完整 default DRC 157→157，`RTSTAT-10` 一筆換項。與舊 43 版相比，原先的 TX bit 23 問題已解除，仍有兩個新的 AGC 負腳 −0.017／−0.001 ns，AGC 共五腳、最差 −0.135 ns。初次審查在 Python 模組搜尋路徑退出，原 Vivado 步驟已正常關閉並保存 DCP；修正審查入口後以同一批報告補驗。[採用決策與回退識別](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/adc_directed/SELECTED.json) · [全板補驗](../results/ps_board_012_tx_read_adc_directed_readback_001/QA.json)

獨立 HPM1 整板 post-opt 已終收，實際讀入 117 個子 DCP，只換 HPM1。暖事件 FDPE 的 C、CE、D 仍接地，PRE 由採用殼層的 PFS UDP release 與 PS startup armed 共同驅動。相較前一個 INIT0 HPM1 post-opt，已移除暖重置 PRE 的 CDC-7 及對應事件來源的一筆 CDC-3，CDC 2,321→2,319，critical 26→25，沒有新 CDC 列。Setup／recovery 232→231，WNS／TNS −1.095／−53.302→−1.095／−53.190 ns；原兩級啟動 CLR 仍為 −0.112／−0.260 ns。整板有效 XDC 相同，ADC→DAC 固定時序及 145 筆 default DRC 對帳。仍是獨立的 HPM1 證據，經實際啟動 CLR 與停鐘脈寬檢查後才評估放置。[HPM1 單子件完整 post-opt](../results/ps_hpm1_warm_sticky_012_board_opt_001/QA.json) · [CDC 差異](../results/ps_hpm1_warm_sticky_012_board_opt_001/CDC_DELTA.json)

### 38 版剩餘端點

20 個 setup 中，同域為兩個 FIFO1 BRAM 輸出與五個 AGC；13 個跨時脈 setup 中，有 12 筆與實際 CDC-3 報告的起終點一致，另一筆為 HPM1 啟動 CDC-1。已有獨立 HPM1 post-opt 證據。RF↔UDP 的最差兩筆在 manager 的 write-epoch-ready 與 ACK 首級，−3.302／−3.286 ns。已啟動對採用副本的唯讀 12 腳核對，查直接來源、Q 的所有實體負載、第二級及級間 setup／hold。18 個 recovery 保持八個原邏輯群，仍保留原檢查。

新 AGC 群的四個 I 腳共用該 DSP 的 A[16]，負路徑經 P[17]／P[20]／P[21]／P[22]，另一個 Q 腳經第二個乘法器的 A[6]→P[19]。舊實驗已直接試過 A[16]、A[6]、A[8] 和 Q 的 P[10]，整板由 43 變為 44；更早的單 P[22] 繞線回到原 PIP。新實體方案須解釋如何同時保護 AGC 資料對齊與下游 CFO。50 版 donor 掃描在 38 版局部繞線通過後依實驗範圍正常停止，保留停止收據。[38 筆逐腳分群](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/adc_directed/REMAINING.json) · [相同起迄腳的 CDC 唯讀計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/cdc_first_stages/PLAN.json) · [舊 donor 查詢停止收據](../results/ps_board_012_tx_read_adc_occupancy_001/RECEIPT.json)

採用版的 12 個 CDC-3 已完成實腳核對。每個第一級 D 只有報表所列的遠端起點，第一級 Q 各自只直達一個同域第二級 D，24 個暫存器均標有 ASYNC_REG。全部級間最差 setup／hold 為 +3.633／+0.025 ns，最差整板的 manager ready 首級對應本地級間 +5.967／+0.132 ns。ADC／DAC 來自同一 MTS MMCM 的 CLKOUT1／0，UDP 6.400 ns 來自 GTYE4 TXOUTCLK，以 QPLL 為 master。後續依各來源的最短保持期、停止後復鐘及級間保護，評估能否建立逐腳資料延遲模型。現有約束與全部違例仍保留。[12 組實腳、生成時脈及同域級間收據](../results/ps_board_012_38_first_stages_001/QA.json)

### 38 版 CDC 來源生命期與逐腳延遲試驗

以採用的 routed DCP 逐腳回讀 12 個來源 D、CE、R／CLR、PRE、INIT 與 LUT 真值表。TX command fault、TX control poison、FCG1 control reset event、外層 RXR UDP fault、RXR command fault 與內層 RXR UDP fault 二值置位後均保持。其餘為四個 manager 握手訊號、可被本地 reset 清除的 packetizer fault，以及可在 UDP 拍邊界清除的 RX fragmenter active。以現有 STA 的相位與偏斜固定後，三條 RF／ADC→UDP setup 容許的最大資料延遲已為負。九條 UDP→RF／ADC 的 slow.max 上限比 fast.min 下限少 0.390–0.445 ns，無法靠改同一條線同時滿足這套檢查。保留實際本地級間時序。[來源映射與每條 max/min 窗](../results/ps_board_012_38_cdc_source_lifetime_001/QA.json)

重用已對上整板子 DCP SHA 的 manager 二值模型，新增對各訊號「還沒被第一級看到就返回」的觀察。在 368 狀態、2,225 條轉移中，ACK 與 stop request 都未找到這類返回。Write-ready 高脈衝和 source-hold 兩種極性都找到可忽略的脈衝，當時沒有 read admission 繞過 write-ready。另以實際 fragmenter、前置 AXIS slice、VHDL 同步器及 restart RTL 跑四種 RF 相位，各有停鐘與不停鐘。八案的 active 均實測 6.400 ns，四個停鐘案同步輸出均未升高，八案在 stop 後均無錯誤的 write offer，重啟後各送出一個 fresh word。該測台不含實際 FIFO RAM，先前的實寫與兩格資料仍沿用原收據。[manager 可達性觀察](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/cdc_source_lifetime/MANAGER_OBSERVABILITY.json) · [fragmenter 八案](../results/ps_board_012_38_transfer_active_pulse_001/QA.json)

在 38 副本的記憶體中，僅對三個持續型輸入逐個試用一個實際 UDP 來源週期 6.400 ns 的 `set_max_delay -datapath_only`。TX profile poison、RXR 外層／內層 UDP fault 的新 max 裕量分別為 +1.466／+1.867／+2.165 ns。只有這三條首級跨域 min 被 Vivado 列為 ignored，其他合計 42 筆固定弧、35 筆剩餘負端點、ADC→DAC、UDP 與 reset 表逐欄相同。WNS 維持 −3.302 ns，TNS 試算 −51.893→−45.906 ns。CDC 只有對應三個首級的約束註記改變。保存有效 XDC、命中範圍和分析結果供審查，採用版仍是 38，沒有輸出修改過的 DCP。TX／RXR command fault 留待復鐘時序比對，因為其與已進入 XPM 的請求存在相對順序要求。[三條試套、48 筆弧與完整差異](../results/ps_board_012_38_retained_bound_001/QA.json) · [Vivado 2022.2 非同步訊號約束](https://docs.amd.com/r/2022.2-English/ug903-vivado-using-constraints/Constraining-Asynchronous-Signals)

### TX／RXR mailbox 復鐘時的取消順序

38 版實際 TX／RXR 兩條命令線各走三個 ASYNC_REG，再由 XPM 產生註冊 request。兩條取消 fault 各走兩級。唯讀核對兩個 request 首級的 fast.min／slow.max interconnect 分別為 0.086／0.173 ns、0.199／0.407 ns。取消首級的整條 slow.max 資料延遲為 **5.210／4.328 ns**。在 RF 首緣緊貼來源 fault 上升緣的名目模型，若停鐘前 request 尚未採樣，消費者會在復鐘第 5 緣取樣 request，fault 須在第 3 緣前進入其首級。若 request 已前進一級，取樣分別提前到第 4／2 緣。後者只有 4.069 ns 名目窗，扣除兩條實測延遲後為 −1.141／−0.259 ns，尚未計 setup aperture 及各時脈腳偏斜。原報表審查把 Tcl 單一物件名稱的括號當成不同接點，已沿用閉檔報表補驗單一負載。[實際四條繞線與相位窗](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/cdc_ordering/ORDER_READBACK.json)

用實際兩份 mailbox RTL 與 Vivado 2022.2 的 XPM，僅在 fault 首級前注入已量得的 slow.max 延遲，於 fault 發行後 0.200 ns 恢復名目 4.069 ns RF。六案重現三種情況。未提前取樣 request 時，兩者在復鐘第 5 緣都已有 veto。提前取過一級且注入延遲時，兩者均在第 4 緣看到 request、直到第 5 緣才看到 fault。相同提前取樣使用零延遲時，fault 已在第 3 緣有效。第一份測台插入導線時先於 TX fault 宣告，Verilog 編譯退出。以新目錄調整宣告順序後完成。範圍為 mailbox 在 RF 緣的 request／fault，外部 PFS、owner、START／ARM 實際接受與任何 DAC／FIFO 寫入尚未驗證。TX 已核對 command fault 還有一路經 CTRL sticky owner fault 進入 PFS，需以同一相位證明外部阻擋早於實際接受。兩條相對順序尚未解決的 command fault 仍維持原時序約束。[六個復鐘案例](../results/ps_board_012_38_mailbox_phase_xsim_002/QA.json)


## 38 版 TX／RXR 的復鐘寫入與 START 授權

所選 routed 網表的 TX mailbox fault 先進 UDP 6.400 ns 的 `ctrl_owner_fault` 暫存器，再到 PFS 的 startup、watchdog 與 RF terminal 非同步 PRE。PFS 的 monitor clock 為 8.000 ns。RXR mailbox fault 的 488 個展平終點均在 RXR instance，跨入 RF 的路徑命中本地同步首級。Vivado 已輸出所選 PFS 子 DCP 的功能網表。首次後處理把展平的 EMIO bus 欄位當作標量比對而失敗，已直接核對封存輸出並保留原收據。[實際接線與網表識別](../results/ps_board_012_38_mailbox_pfs_binding_001/BINDING_READBACK.json)

| 實際 RTL 測試範圍 | 復鐘取消結果 | 未取消正控制 |
|---|---|---|
| 38 版 TX mailbox、owner、雙 bank、DAC reset 邊界 | 10 案涵蓋取消前 0–4 個 RF 取樣緣，有／無 PFS 各五案。RAM 寫入、commit、receipt、release 與輸出均為 0。最靠近邊界的一案有 ARM pulse。接 PFS 五案，DAC reset 均於 fault Q 後 6.500 ns 關閉 | 12,180 字寫入，1 次 commit、receipt 和 release，12,180 字 data／TLAST 讀出一致 |
| 38 版 RXR mailbox、admission fence、registered-write producer 與 FIFO | 使用 4.328 ns fault 路徑，取消前有 2、3 個 RF 取樣緣時，復鐘接受並寫入 1、2 字，各消耗 1 個 sequence。兩案均無完整格、無封包。取消前有 0、1 個取樣緣及 0 ns 對照無寫入 | 12,180 字實際寫入、1 次整格 commit、12 個 FIFO 出口封包 |
| RXR START 來源授權原型 | 7 案涵蓋部分取樣及來源仲裁同拍取消。授權、RF START、RAM 寫入、sequence 增量、commit、封包均為 0 | 1 次來源授權、12,180 字寫入、1 次 commit、12 個 FIFO 出口封包。受測相位的首字接受為 RF 第 20 緣，原版為第 6 緣 |

兩份原版模型均只向 fault-Q 到第一級 D 注入該 routed slow.max 資料延遲。TX 為 5.210 ns，RXR 為 4.328 ns，RF 復鐘第 1 緣在 source fault Q 後 200 ps。PFS、其他連線及 reset 用功能模擬，未套 SDF。TX 首輪測台混用了 provider 狀態與實際 watchdog 回報，第二輪只更正該觀察條件。TX 的完整 OFDM／UPS 與 027 證據仍沿用同版已完成收據。[TX 11 案](../results/ps_board_012_38_tx_owner_resume_002/QA.json) · [RXR 6 案](../results/ps_board_012_38_rxr_owner_resume_001/QA.json) · [TX 首輪收據](../results/ps_board_012_38_tx_owner_resume_001/RECEIPT.json)

RXR 原型先在 RF 端凍結 pending START 的 200 bit 請求，將 cookie 回報原 CTRL owner。CTRL 在同一緣裁決 cancel 和授權，核對 cookie 後才發出原凍結請求。最終 RF 端再核對完整 request，並沿用原 PREPARE ticket、nonce、epoch 與首序號檢查。新增兩條內部 XPM 握手，仍待證明來源授權後的 cancel 行為、兩次 START 中間的 STOP／drain 及原生子合成時序。新增路徑需單獨核對 64-bit、200-bit 兩組 coherent transfers 和控制端取樣，之後按同批 027 驗證，再評估是否進入整板 post-opt。[原型 8 案與適用範圍](../results/ps_board_012_38_rxr_start_authority_001/QA.json)


原型的同 epoch 兩次 PREPARE／START／STOP 已驗證。每個視窗由獨立來源持續提供整格字，先略過已開始的誘餌格，再收下一個完整格。24,360 個輸出 payload 字逐一核對，兩次 STOP 各對帳整條 FIFO 資料量和相同 epoch。另一個已授權部分格的取消案，在來源 cancel 時已接受 16 字，復鐘後又寫入 4 字才收到 RF 否決。最終 abort 記錄為 epoch 1、sequence 1，完整格和封包均為 0。取消先於來源授權與取消晚於來源授權的結果分別由兩份收據保存。[連續視窗及晚取消](../results/ps_board_012_38_rxr_authority_windows_001/QA.json)

RXR 原生子 DCP 共編譯 17 份 RTL，與 38 版輸入只差 `rxs1_status_port.sv`，模擬用的 fault 注入已去除。原生輸出 in-context XDC 成員逐 byte 相同。在獨立子 DCP 加入 4.069／6.400 ns 取樣時脈後，原版及原型各有 33 個 setup 違例、WNS −0.322 ns、hold／pulse 為零。兩條新 XPM 的 64／200 個資料 max 路徑皆存在，但沿用 OOC 3003／1000 ns 預設上限。實際控制協定的三個目的週期為 19.200／12.207 ns。資料上限、bus-skew 及級間 setup／hold 仍須在整板時脈範圍核對。後處理將 Tcl 列印的 error 字樣辨識為工具錯誤，補驗使用已關閉的輸出，未重開 DCP。[原生來源與 XPM 元件](../results/ps_board_012_38_rxr_authority_native_001/QA.json) · [子模組名目時脈比較](../results/ps_board_012_38_rxr_authority_nominal_001/NOMINAL_READBACK.json)

027 保存的 `FFT_OUT` 和 `ROUTER_OUT` 共 24,360 個字逐筆相同。使用保存的 SOF／LAST 和兩格起點時間間隔，以格內連續送字重播到同一份原生 RXR RTL，取得 24 個 FIFO 出口封包。兩份輸出 raw 各 97,440 bytes，與原 Host 輸入逐 byte 相同，對應原結果 6／6 CB、2／2 TB CRC 與 JPEG 影格 1、11。重播範圍由保存的 FFT 字開始，出口是 FIFO，ADC 與 MAC 仍沿用原 027 實驗。[兩份新 raw 的逐 byte 對帳](../results/ps_board_012_38_rxr_authority_027_001/QA.json) · [原 Host CRC／JPEG](../results/ps_generated_joint_xsim_027_decode_001/REPORT.md)


接近 LAST 的三案確認來源授權和格交付是兩個不同事件。取消時剩 1 或 4 字，字仍在 RF 看到 fault 前完成寫入，兩案各有 1 格 commit、12 個 FIFO 出口封包，身分保持原 epoch 1／sequence 1。剩 5 字時只再寫 4 字，未見 LAST，留原身分 abort，零封包。原型只涵蓋來源授權前的取消。若要保證來源 cancel 先於格的合法交付，就必須在 cancel 的 CTRL／UDP 時脈裁決格發布，並保留已合法發布格的不可變身分。兩個格 bank 在取得發布授權前仍須能保留或隔離，credit、STOP／drain 與重置都需依實際寫入、commit 及發布事件驗證。這個門檻比續調單條 cancel 路由更能解決跨時脈競速。[三個實際 LAST 競速案例](../results/ps_board_012_38_rxr_authority_near_last_001/QA.json)


### 單換 RXR 的整板 post-opt

117 個實際載入的子 DCP 只有 RXR 更換，TX 資料讀出候選和其他 116 個 SHA 全同。與採用版相同階段的 setup／recovery 由 230 變為 231，WNS 同為 −1.095 ns，TNS 為 −53.103／−53.100 ns。負端點淨增在 ADC 同域，205→206。兩版皆未放置，hold 數 332,563／333,045、最差同為 −0.762 ns，pulse 均為零。固定 TX 的 190 筆和 ADC→DAC 的 4,783 筆 max/min 都逐列相同。UDP、PFS 本地 RF 及兩份 reset 守門報告逐 byte 相同。首次報表缺少 pin 查詢函式，後續由同一 post-opt DCP 的副本完成唯讀補查。[整板 post-opt 終態](../results/ps_board_012_38_rxr_authority_board_readback_001/QA.json)

回報 cookie 的 64 位 RF→UDP 上限為 19.200 ns，最差裕量 +18.963 ns，post-opt skew 0.409 ns。授權 request 的 200 位 UDP→RF 上限為 4.069 ns，最差裕量 +3.832 ns，XPM 對此寬度的 scope 未生成單獨 bus-skew。兩向資料上限都在三個目的時脈完整週期的 19.200／12.207 ns 預算內。四筆新增 CDC-3 都是 XPM req／ack 的 ASYNC_REG 首級，critical 維持 26。其他有效 XDC 差異僅為現有 FIFO 30 個 ASYNC_REG 的等價物件列法。待同域格發布與取消競速有可接受結果，再進一步評估 placement 與 routed skew。選定的 routed 38 版和原有效約束仍作後續比較基準。[各 bit 路徑](../results/ps_board_012_38_rxr_authority_board_readback_001/work/RXR_AUTHORITY_CHANNELS.tsv) · [bus-skew](../results/ps_board_012_38_rxr_authority_board_readback_001/work/RXR_AUTHORITY_BUS_SKEW.rpt) · [逐筆 CDC](../results/ps_board_012_38_rxr_authority_board_readback_001/CDC_DELTA.json)


## RXR 整格發布與取消裁決

整格 LAST 先完成 RF bank，發布權仍留在 CTRL／UDP。RF 把 192-bit nonce／epoch／sequence 凍結在單一尚未完成的 request，由 CTRL 在實際 request 取樣緣檢查當拍 cancel 與黏滯 fault。1-bit 決策回到 RF 後，需命中相同身分與仍處於 READY 的 bank。允許的格進入既有序列器，拒絕的格釋放 private bank 並留下 abort 身分。先前已在 CTRL 核准的同一格，可在沒有破壞性 transport reset 的情況下排空。

11 個 XSim 情境涵蓋來源取消時尚餘 1／4／5 字、同拍發布取消、已核准後停鐘取消、兩個 private bank 滿載、健康雙 bank、同 epoch 和新 epoch。1／4 字的案例仍可寫完本地 BRAM，CTRL 拒絕後零發布、零封包。5 字案例沒有完成 LAST。兩個 private bank 滿載時，第三個 SOF 沒有寫入 RAM，並留下序號 3 的拒絕身分。CTRL 恢復後拒絕兩個 private bank，無封包。健康雙 bank 的 24,360 字、24 包及新 epoch 的 nonce／epoch／sequence 均逐項校驗。[11 個情境與裁決身分](../results/ps_board_012_38_rxr_grid_publication_003/QA.json)

停鐘短 AXIS reset 的初版在 FIFO 已停止後仍留下 producer valid。新版沿用同一個 FIFO retained lifetime 訊號，覆蓋回覆尚未到、核准已抵達但尚未開始、部分第一包已入 FIFO 三個相位，均無完整封包。已進 FIFO 的部分包為 31 字，復鐘後 producer 清除；等候核准的兩案無資料進 FIFO。首輪測台曾在刺激更新同一模擬時間推進 RF 邊緣，後續將刺激提前 1 ps，保留原 RF 週期及 source fault 至第一個復鐘緣的 200 ps。[早期原型及 reset 證據](../results/ps_board_012_38_rxr_grid_publication_002/QA.json) · [最終 11 案](../results/ps_board_012_38_rxr_grid_publication_003/QA.json)

原生綜合沿用原 RXR module reference。17 個編譯來源中有 4 份與 routed 38 的 RXR 子件不同，其中 1 份是先前已核對的 START 授權，另 3 份接入 producer／session／FIFO 壽命；發布模組隨 session 一起編譯。新跨域資料為 192-bit offer 與 1-bit decision，兩者各有六個 ASYNC_REG，原封裝 XDC 成員相同。保存的 027 兩格同版 RTL 重播各得 97,440 bytes，與既有 Host 原始輸入逐 byte 相同，保留原 6／6 CB、2／2 TB CRC 及兩張 JPEG 的身分關聯。最後第 24 個 FIFO 封包持續回壓 161 緣，data／KEEP／LAST／USER 穩定，STOP 待實際交付才完成。[原生編譯與資源](../results/ps_board_012_38_rxr_publication_native_001/QA.json) · [027 與 STOP](../results/ps_board_012_38_rxr_publication_027_001/QA.json)


### RXR 發布計數與 PFS 排空

整板 RXR mount 的 `rx_route_drain_pfs_001` 會從 `rx_commit_last_rf` 累加一格 12 包，並在第一個 RF route fault 凍結目標。舊版在 LAST 已進 BRAM、CTRL 已拒絕發布的一案仍設定目標 12，交付 0，觸發排空 deadline。沒有完成 LAST 的對照組目標為 0。新的排空邏輯讓 RF 仍以實際 LAST 做捕獲量標記。CTRL／UDP 用同一個發布事件記錄已裁決量及准許量，對清所有捕獲格後只等待准許的包數。硬斷 transport 造成未裁決時，保留有界 deadline。[舊目標重現](../results/ps_board_012_38_rxr_publication_route_count_002/QA.json) · [六個新排空情境](../results/ps_board_012_38_rxr_publication_route_drain_001/QA.json)

新排空邏輯已在原生 RXR mount、AXI 前端和 Ethernet／IPv4／UDP 序列器下驗證。真實 CANCEL register 寫入前後的兩個案例各有 0／12 個序列化封包。正常 027 兩格的 24 個封包均核對 IP／UDP checksum，重組 raw 與原 Host 輸入逐 byte 相同。台架刻意等最後一筆 owner completion，來源的 STOP bank 維持未交付。owner completion 是台架在實際序列器 LAST 後的控制，MAC XGMII 和實板量測另有既有授權界線。[掛載與 027 驗證](../results/ps_board_012_38_rxr_route_publication_mount_001/QA.json)

早期 wide FIFO 壽命訊號版本的整板只換 RXR，歸屬仍是 117 個子 DCP 中的單一更換。與 START-only post-opt 比較，setup／recovery 由 231 增至 1,761，新增淨量落在 ADC 同域（206→1,736），WNS 仍 −1.095 ns，TNS −53.100→−288.618 ns。190 筆固定 TX、4,783 筆 ADC→DAC 與既有 UDP／RF reset 守門逐列相同。最差新增群從 ADC 同域 peripheral reset 經 SSB、FFT 的事件 fault 到 RXR issued-sequence CE，15 層，代表路徑 −0.450 ns，資料延遲 4.254 ns，含邏輯 0.813 ns。新 offer／decision 的 post-opt 資料上限為 4.069／12.207 ns，全部受測資料 max 路徑合格。該版停在 post-opt。[整板篩選與四條資料 CDC](../results/ps_board_012_38_rxr_publication_board_opt_001/QA.json) · [完整 setup 代表路徑](../results/ps_board_012_38_rxr_publication_board_opt_001/work/candidate/TIMING.rpt)

新版將 FIFO 的組合壽命／可用條件從 ADC 擷取和 RAM 寫入判斷移走，保留專用黏滯短 reset 經既有 storage reset 入口，並各自裁決擷取與序列器關閉。回歸覆蓋 5 個受影響的擷取／reset 案及 6 個排空案，原競速、31 字的破壞性 reset、雙 bank 正常排空及有界未裁決皆零非預期封包。分離版本尚待掛載來源重驗和同階段時序比對。[新版局部回歸](../results/ps_board_012_38_rxr_route_split_lifetime_001/QA.json)


### AXI 同拍接受與窄化 reset 的整板差異

AXI 前端的 legal CANCEL 判斷原在 CTRL 取樣後置位 `cancelled`。用實際 AW／W 在 XPM 目的請求就緒的前一個 CTRL 緣交付，可讓合法 CANCEL decode 與發布裁決同拍。舊前端在該緣 `cancel_valid=0`，核准後序列化 12 包。共享原合法 decode predicate 後，當拍優先否決，序列化 0 包，排空目標為 0。兩案的 AXI B response 合法，沒有強制內部狀態。最新合成版的 CLK 名目比較為 33→33 個 setup，WNS −0.321 ns。發布授權暫存器的 setup 由 +4.547 變為 +4.226 ns，hold 皆 +0.072 ns。[同緣量測](../results/ps_board_012_38_rxr_axi_cancel_edge_001/QA.json) · [原生編譯](../results/ps_board_012_38_rxr_axi_cancel_native_001/QA.json) · [相同名目時脈](../results/ps_board_012_38_rxr_axi_cancel_nominal_001/QA.json)

最新原生來源的掛載台架有四案。AXI 取消先於核准時零包，先核准再取消時排空 12 包，正常 027 交付 24 包，兩個 private bank 都完成才恢復 UDP 時，在 28,707 個 UDP 週期排空 24 包。用 6.400 ns 換算為 183.725 µs，距 32,768 週期上限約 25.990 µs。兩格經 Ethernet／IPv4／UDP 序列器重組與既有 Host raw 相同。台架以確實接受的序列器 LAST 及受控 owner completion 驗證等待條件。[最新四案與封包核對](../results/ps_board_012_38_rxr_axi_cancel_mount_001/QA.json)

含排空邏輯及窄化 storage reset、使用前版 AXI decode 的整板 post-opt，僅換 RXR 的 1／117 個子 DCP。從早期 1,761 下降至 687，TNS −288.618→−97.283 ns，WNS −1.095 ns。START-only 同階段為 231，ADC 同域為 206；窄化版仍有 662 個同域負項。最差新增代表從 ADC peripheral reset 到 RXR bank context CE，14 層，−0.194 ns。190 筆固定 TX、4,783 筆 ADC→DAC、UDP 和 RF reset 守門相同，新增的 CDC 仍為四筆 info 級 XPM 控制紀錄。CDC 總數由 2,325 增為 2,329，critical 維持 26。下一個結構檢討範圍為已接受的 SOF 到 per-bank metadata 使能，需保留 raw WEA 同拍故障優先、序號與 immediate abort 身分。選定的 routed 38 保持比較基準。[整板窄化評估](../results/ps_board_012_38_rxr_route_split_board_opt_001/QA.json)


逐端點配對窄化 reset 的 687 項與 START-only 的 231 項。106 項共同，125 項已消失，581 項新增，全部由同一 ADC peripheral reset 暫存器出發。新終點分布為 producer 261、route-drain 186、fence 134。以原始 WEA／LAST 的實際接受緣保留同拍故障裁決，優先檢討如何用已接受的格首／LAST 記錄隔離這三組後續記帳，並核對同拍 route fault 的 watermark、需要立即 abort 的首字和排空判斷。審查包包含最新 17 份原生編譯來源、8 份實際來源差異、窄化版有效 XDC 和完整時脈路徑。實際整板 687 的來源與最新 AXI 修正版的名目測試在包內標示。[全部端點](../results/ps_board_012_38_rxr_route_split_opt_census_001/QA.json) · [精簡審查包](../results/ps_board_012_38_rxr_publication_review_001/RXR_PUBLICATION_REVIEW.zip)

### RXR 以已接受的 SOF／LAST 更新記帳

RXR 保留原 RF 緣的 RAM 寫入條件與同拍 fault 優先。實際接受的 SOF 同時鎖存 bank 與 context，下一個 RF 緣更新該 bank 的 context 與擷取計數。若下一緣已 reset，abort 用同一筆暫存的 epoch／sequence。排空從已登記的 LAST 計數，第一個 route fault 的下一緣取 watermark，可納入故障緣已接受的 LAST。局部 XSim 通過 7 個擷取及 8 個排空案例，包括兩緣之間停鐘、首字後立即 reset、雙 bank、被否決的 LAST、准許的 LAST 與第一個 route fault 同緣。兩個 LAST 邊界案的排空目標分別為 0 與 12。[逐緣測試與記帳收據](../results/ps_board_012_38_rxr_accepted_events_001/QA.json)

原生編譯 17 份來源中，有 6 份相較最近 AXI 修正版改動、9 份相較採用 RXR 子件改動，封裝 XDC 相同。名目時脈下兩版都是 33 個 setup，WNS／TNS −0.321／−9.054 ns，最差 hold +0.046 ns。LUT 6,448→6,411、FF 15,333→16,042、BRAM tile 維持 52。以 transport reset 來源為起點的 producer 循序負載由 1,959 降至 547。額外 FF 包括先取樣每格 context，實際放置與繞線成本仍須量測。[原生來源與元件](../results/ps_board_012_38_rxr_accepted_events_native_001/QA.json) · [相同名目時脈下的比較](../results/ps_board_012_38_rxr_accepted_events_nominal_001/QA.json)

掛載版再次由真實 AXI AW／W 對到發布裁決的同一個 UDP 緣，合法 CANCEL 的核准、序列化封包與排空目標皆為 0。雙 bank 滿載後恢復 UDP，28,707／32,768 個週期完成 24 包，與先前掛載量測相同。正常 027 的 24 包驗 IP／UDP checksum 並重組為各 97,440 B 的兩格。與原實驗送入 Host 解碼的 raw 逐位元組相同，沿用同批 Host 的 6／6 CB、2／2 TB CRC 與兩張 JPEG 收據。掛載測台的 owner completion 由真實序列器 LAST 握手後的控制刺激提供。[原生掛載與兩格比對](../results/ps_board_012_38_rxr_accepted_events_mount_001/QA.json)

整板 post-opt 實際載入 117 個子 DCP，只改 RXR。相對 687 版，setup／recovery 為 43，WNS 同為 −1.095 ns，TNS −97.283→−17.623 ns，ADC 同域 662→18。START-only 與採用版的同階段總數各為 231／230。Pulse 皆為零，未放置的 hold／removal 333,760→334,018，WHS 維持 −0.762 ns。190 筆固定 TX、4,783 筆 ADC→DAC、UDP、RF 本地解除及 manager reset 守門逐欄相同。相較 687 版，2,329 筆 CDC 明細含 26 筆 critical 身分無差異，有效 XDC 無增刪。四條資料通道的 457 個 max-delay 位元均在 budget 內，START probe／grant 及 publication offer／decision 的最小裕量分別為 +18.963／+3.832／+3.832／+11.970 ns。[整板 post-opt](../results/ps_board_012_38_rxr_accepted_events_board_opt_001/QA.json) · [117 個載入子件](../results/ps_board_012_38_rxr_accepted_events_board_opt_001/LOADED_CHILDREN.json) · [CDC/XDC 比對](../results/ps_board_012_38_rxr_accepted_events_board_opt_001/CDC_DELTA.json)

逐腳比對 687 版，43 項都已存在，清除 644 項，包括 producer 324、fence 134、route drain 186。比 START-only，25 項共同，206 項消失，新增 18 項均為同一 ADC peripheral reset 到 producer，代表為 `ram_write_address_q_reg[10]/S`，−0.042 ns，13 層邏輯。因整板目標群明顯改善、掛載端逐案通過，已用獨立副本和採用的 routed 38 作 incremental reference 啟動放置。沿用 66 個 BRAM 腳的實體分流與現有 XDC，分別核對網表匹配率、實放重用、固定資料路徑、四條 RXR CDC 資料通道與 manager reset。依放置終態決定是否繼續 routing。[43 項逐腳對帳](../results/ps_board_012_38_rxr_accepted_events_opt_census_001/QA.json) · [增量放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_accepted_events_place/PLAN.json)

同樣重開 placed DCP 比較，前版／候選 setup／recovery 是 42／301，WNS 同為 −3.302 ns，TNS −52.259→−94.592 ns。Hold／removal 18→329，WHS −0.183→−0.216 ns，pulse 零。ADC 同域 setup 6→268、hold 0→290，UDP 同域 hold 1→39。原放置程序在記憶體內的報告是 299／249，保留該份報告以辨識分析階段。後處理曾因兩個 Python 欄位同名而退出，修正後沿用已關閉的 DCP 與報表完成核對。[補驗終態](../results/ps_board_012_38_rxr_accepted_events_placed_readback_001/QA.json) · [放置器原報表](../results/ps_board_012_38_rxr_accepted_events_placed_001/work/placed_TIMING.rpt) · [同階段正式報表](../results/ps_board_012_38_rxr_accepted_events_placed_001/work/candidate/TIMING.rpt)

66 腳 BRAM 分流的來源、LOC、BEL 相同。網表匹配 cells／nets 98.09%／99.45%，post-place 實際 reuse cells／nets／pins 97.63%／96.49%／96.74%。ADC→DAC 的 2,394／2,389 個 setup／hold 腳全正，最差 +0.006／+0.123 ns。固定 TX setup 3→2 個，雙 bank 讀出兩級與控制均有正裕量。原 UDP、RF 本地及 manager reset 的固定報表相同。四條新增 RXR 資料通道共 457 個 max 腳皆在預算內。相較舊 placed，CDC 2,321→2,329，八個新項是 XPM 控制 CDC-3。另三組 CDC-12 保留相同 CLR 目的，報表來源換為相同設計內的另一個 watchdog 來源。Critical 仍為 26。18 條新增 XDC 都在四個 RXR XPM 通道內。保留 routed 38 為採用版，候選停在 placement。[實際重用](../results/ps_board_012_38_rxr_accepted_events_placed_001/work/placed_REUSE.rpt) · [CDC 逐列](../results/ps_board_012_38_rxr_accepted_events_placed_readback_001/CDC_DELTA.json) · [有效 XDC 差集](../results/ps_board_012_38_rxr_accepted_events_placed_readback_001/XDC_DELTA.json)

兩份 placed 的 301／329 項已逐腳對帳。Setup／recovery 共有 36、移除 6、新增 265，新增全部在 ADC 同域。147 筆從 FCG1 `data_release_pipe_reg[2]` 起算，112 筆從 RXR 本地 START payload 暫存器起算。終點集中於 `issued_sequence` 89 筆、reservation nonce／epoch 111 筆及 capture word 28 筆。最差新增 setup 為 −0.417 ns，有 13 層 LUT。資料延遲 3.972 ns 包含 0.920 ns 邏輯與 3.052 ns 估算連線，clock skew −0.394 ns。舊 18 筆 hold 均消失，新 329 筆中有 112 筆由 `capture_ahead_rf` 出發，55 筆由 `context_sample` 到 `bank_context`。代表 hold −0.216 ns，零邏輯層、資料延遲 0.173 ns，clock skew +0.328 ns。[逐腳差異](../results/ps_board_012_38_rxr_accepted_events_placed_census_001/QA.json) · [代表路徑與時脈](../results/ps_board_012_38_rxr_accepted_events_placed_001/work/candidate/TIMING.rpt)

下一個局部候選先隔離 SOF 嘗試、實際寫入和序號提交三個時點。保留錯格仍消耗正確序號、同緣 fault 仍禁止寫入及立即 abort 身分。另核對 PREPARE nonce／epoch 的凍結條件，減少 context 與排空計數中相鄰的寬暫存副本。用目前 placed 固定起迄腳同時驗上述 setup 與短路徑 hold，保護既有 66 腳、ADC→DAC、TX 兩級與 reset 再觸發完整 routing。

### RXR 序號提交與單一排空水位

SOF 嘗試先登記一個位元，序號狀態於下一個 RF 緣提交。對外序號仍包括待提交的事件，保留每個實際寫入及拒收嘗試所見身分。BRAM 的同拍准入維持，序號上限用已提交高位與待提交位直接判定。Metadata 可由原始 SOF 在空 bank 先寫好，只有當拍 BRAM 接受才把該 bank 轉為擷取狀態。末字已退休的同緣重用，讀取舊身分後才更新 metadata。排空水位由單一 RF counter 保持，第一個 fault 的下一個 RF 緣納入同拍已接受的 LAST，之後維持凍結。UDP 決策與准許封包數各維持單一 counter。這些更動用來縮短序號控制，並消除 placed 版 `context_sample`、`capture_ahead_rf` 的寬 FF 到 FF 路徑。[候選 RTL 與產生方式](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_issue_retirement/build.py)

9 個擷取及 8 個排空案例完成。測台僅為序號上限預先給定 `MAX−2`、`MAX−1`，連續 SOF 經真實寫入與拒收邏輯，兩案各接受一字，下一拍拒收仍保留原 abort 身分，序號均停在 `MAX`。排空台架讓第一個 fault 同緣的實際 LAST 將水位設為 12，再注入較晚的 LAST，水位仍是 12。原生合成使用 17 份 RTL，當輪只改 producer、session、route drain 3 份。封裝 XDC 相同，CLB registers 16,042→15,090，LUT 6,411→6,491，BRAM 52 tiles。[逐拍結果](../results/ps_board_012_38_rxr_issue_retirement_001/QA.json) · [原生來源與映射](../results/ps_board_012_38_rxr_issue_retirement_native_001/QA.json)

原生掛載四案各送 0／12／24／24 個序列化封包，滿載雙 bank 28,707 個 UDP 週期完成排空。另單獨驗真實 AXI CANCEL 與發布同拍，核准、輸出、排空目標均為 0。正常 027 的兩格各 97,440 bytes，從真實序列器封包重組後與已有 Host 輸入逐位元組相同。子件名目時脈下整體仍為 33 個 setup、0 個 hold，WNS／TNS −0.321／−9.054 ns。目標群最差 setup，序號 +1.181→+3.172 ns，bank context +3.443→+1.719 ns，reservation +1.203→+0.778 ns，RF 水位 +3.619→+3.251 ns。這個子件量測未包含實板 clock skew，已啟動同一份整板的單子件 post-opt 篩選。[序列器與實際 AXI](../results/ps_board_012_38_rxr_issue_retirement_mount_001/QA.json) · [同域目標群 max/min](../results/ps_board_012_38_rxr_issue_retirement_nominal_001/QA.json)

另一個 fence 候選只改 reservation 的取樣條件。閒置時追蹤本地 epoch／nonce，進入 prepared、running 或 stopping 時保留該身分。既有 active STOP 若通過原檢查，當拍 producer 身分已等於保存身分。待完成 PREPARE、START 時 epoch 改變、運作中短 RF reset、active STOP 及 idle STOP 等四條序列，兩份實際 fence 的所有輸出逐拍相同。準備用同一序號／水位子件合併此單一差異量測，保留原 epoch 不符與黏滯 reset 檢查。[四案逐拍比對](../results/ps_board_012_38_rxr_idle_reservation_001/QA.json)

序號／水位整板 post-opt 實載 117 子 DCP，只替換 RXR。43 個負 setup／recovery 端點逐腳相同，整板 WNS −1.095 ns，TNS −17.623→−17.029 ns。18 個 ADC 同域 RXR RAM 寫址端點最差 −0.042→−0.009 ns。未放置的 hold／removal 334,018→333,540，pulse 零。190 筆固定 TX、4,783 筆 ADC→DAC、原 UDP 和 reset 守門逐欄相同。四條 RXR 通道的 457 個 max 資料位元均在原預算內，CDC 和有效 XDC 無差異。這個量測用來檢查邏輯與約束，實體 hold 須由放置複驗。[整板單子件篩選](../results/ps_board_012_38_rxr_issue_retirement_board_opt_001/QA.json) · [逐腳對帳](../results/ps_board_012_38_rxr_issue_retirement_opt_census_001/QA.json)

原生編譯合併 fence 候選後，相較序號／水位版只有 1／17 份 RTL 改動。五個掛載情境保留 027 兩格 raw 完全相同、AXI 同拍零包及滿載 28,707 個週期的排空。子件 reservation setup 裕量從 +0.778 改善為 +3.437 ns，hold 同為 +0.093 ns。其餘四個目標群的 max／min 最大變化為 0.004 ns。整體名目 33 setup、零 hold。已用同一套有效約束及 117 個子件啟動獨立 post-opt 對照。[原生編譯](../results/ps_board_012_38_rxr_idle_reservation_native_001/QA.json) · [掛載](../results/ps_board_012_38_rxr_idle_reservation_mount_001/QA.json) · [名目 max/min](../results/ps_board_012_38_rxr_idle_reservation_nominal_001/QA.json)

reservation 整板對照亦僅替換 1／117 子件。與序號／水位版的 43 個 setup／recovery 逐腳相同，WNS −1.095 ns，TNS −17.029→−16.957 ns。18 個 ADC 同域 RXR 端點的最差為 −0.005 ns，pulse 零。457 個 RXR 資料 max 腳皆在預算內，190 筆固定 TX、4,783 筆 ADC→DAC 及原 UDP／reset 守門、CDC 與 XDC 差集均對帳。已用 `a1973ffd…` routed 38 作增量參考啟動放置，保留 66 個 BRAM 腳分流並量八組 RXR 實際 setup／hold。[整板篩選](../results/ps_board_012_38_rxr_idle_reservation_board_opt_001/QA.json) · [43 筆端點差異](../results/ps_board_012_38_rxr_idle_reservation_opt_census_001/QA.json) · [增量放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_idle_reservation_place/PLAN.json)

重開 placed DCP 的正式比較，前一 RXR 版→本版為 301→1,000 個 setup／recovery、329→241 個 hold／removal，WNS −3.302 ns，TNS −94.592→−401.879 ns，pulse 零。原放置程序內即時報表為 813／201，另存以辨識分析時點。八個目標群中，`issued_sequence` 對應的 `sequence_retired`、bank context、reserved nonce／epoch 均無 setup 違例，nonce／epoch 最差 setup +2.678／+2.650 ns。`capture_word` 有 28 個 setup，RF 水位有 58 個 hold。最差新增代表由 `sequence_retired_reg[6]` 到 `response_words_reg[496]/CE`，−0.705 ns，13 層含六個 CARRY8。資料延遲 4.257 ns，含邏輯 1.571 ns 與估算連線 2.686 ns，clock skew −0.398 ns。下一版提前登記數值，將進位移出廣域控制與回覆。[放置終態及固定腳](../results/ps_board_012_38_rxr_idle_reservation_placed_001/QA.json) · [完整時脈報告](../results/ps_board_012_38_rxr_idle_reservation_placed_001/work/candidate/TIMING.rpt)

66 個 BRAM 腳分流相同，ADC→DAC 的 2,394 個 setup 仍全正。2,389 個 hold 中，三個負腳從同一個 ADC peripheral reset 到受控緩衝的兩個狀態 FF R 腳及 `wr_en_reg/S`，最差 −0.035 ns。原 UDP／RF reset 固定報告相同，CDC critical 維持 26，四條 RXR 資料 max 皆在預算內。候選停在 placement，保留已採用的 routed 38。[守門及 CDC 對帳](../results/ps_board_012_38_rxr_idle_reservation_placed_001/QA.json)

逐腳比對 301 違例的 RXR placed 版，本版 setup／recovery 新增 903、移除 204、共有 97。897 個新增端點從 `sequence_retired` 起算，終點包括 `response_words` 720 個、`reserved_cookie` 64 個、`reserved_first` 64 個。Hold／removal 共有 55、新增 186、移除 274。完整端點表同時保留前一個基準 placed 42／18，三份資料採同一比較鍵。[三版逐腳分群](../results/ps_board_012_38_rxr_idle_reservation_placed_census_001/QA.json)

序號回覆候選在 RF 本地先登記下一個序號。SNAPSHOT 從已提交或待提交暫存值選出同一拍可見序號，PREPARE／START 在合格的 idle 階段讀已登記數值，避免再做廣域加一。10 個擷取與 8 個排空案例完成。新案例把實際 XPM 的 SNAPSHOT 與首字實寫同拍，RF 與 CTRL 皆回覆 issued／starts 各 1，後續 abort 的序號為 1，BRAM 只接受一字。此候選進入原生和名目時序核對。[同拍 SNAPSHOT](../results/ps_board_012_38_rxr_sequence_readback_001/QA.json)

序號回覆版原生 17 檔中改 3 檔，封裝 XDC 相同。掛載再次核對 027 兩格、真實同拍 AXI CANCEL 及滿載排空 28,707 週期。相同名目時脈下，回覆目標 setup +0.905→+1.329 ns，最差起點由 `sequence_retired` 改為 START grant 暫存器。`capture_word` +0.779→+0.979 ns，回覆目標 hold 維持 +0.059 ns。WNS／TNS −0.321／−9.054 ns，仍有 33 個 setup、零 hold。CLB registers 15,089→15,152，LUT 6,507→6,377，BRAM 維持 52。整板篩選加入回覆與首序號的固定目標群，以相同 117 子件及原 XDC 量測。[原生編譯](../results/ps_board_012_38_rxr_sequence_readback_native_001/QA.json) · [掛載驗證](../results/ps_board_012_38_rxr_sequence_readback_mount_001/QA.json) · [名目量測](../results/ps_board_012_38_rxr_sequence_readback_nominal_001/QA.json)

序號回覆整板 post-opt 維持單換 RXR 的 1／117 子件。43 個 setup／recovery，WNS −1.095 ns。TNS 由 reservation 的 −16.957 變為 −17.551 ns，脈寬違例為零。回覆、首序號、capture word 目標 max 裕量分別為 +0.436／+0.517／+0.085 ns，三組代表最差都從 ADC peripheral reset 出發。原固定 TX、ADC→DAC、UDP／reset 守門逐欄相同，CDC 與 XDC 無差異，四條通道的 457 個 max 腳均在預算內。由於舊版主要在放置後暴露 carry 與 clock skew，保留該階段作下一比較門檻。[整板終態與目標群](../results/ps_board_012_38_rxr_sequence_readback_board_opt_001/QA.json)

43 項逐腳對帳相同，18 個 RXR 寫址負腳最差為 −0.038 ns。序號回覆版通過同版掛載與相同約束的篩選，已沿用 routed 38 作增量捐贈參考啟動 placement。重開後將量回覆、首序號、已提交／下一序號、capture word 與水位等 11 組目標 max／min，並復驗 ADC→DAC 三個 reset 控制腳及原實體分流。[逐腳差異](../results/ps_board_012_38_rxr_sequence_readback_opt_census_001/QA.json) · [本輪放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_sequence_readback_place/PLAN.json)

以採用 routed 38 和 reservation placed 的唯讀副本，將 peripheral reset 與 FIFO reset 固定到同一批三個 `rx_controlled_buffer` 接點。24 個 max／min 路徑均命中同一對 ADC／DAC 時脈。以第 0 狀態 FF 為例，peripheral 的 min 資料連線 1.307→0.772 ns，clock skew +0.473→+0.737 ns，hold +0.764→−0.035 ns。FIFO reset 的資料連線 1.218→0.801 ns，clock skew +0.478→+0.746 ns，hold +0.662→−0.026 ns。兩源的 setup 仍至少 +0.976 ns。最差 hold 的分析角由 donor 的 fast 變為 reservation 的 slow。三個目的腳共用 `S02_AXIS_ARESETN_1`，routed 38 的狀態為 `ROUTED`，reservation placed 為 `CONFLICTS`，此版資料延遲是估算值。固定兩源六對弧留作序號回覆版繞線後的比較。[完整起迄腳與兩角報表](../results/ps_board_012_38_adc_dac_reset_donor_001/QA.json)

序號回覆版重開 placed DCP 後，與 reservation placed 同口徑的 setup／recovery 由 1,000 降至 38，TNS −401.879→−49.972 ns，WNS 維持 −3.302 ns。Hold／removal 由 241 增至 270，THS −23.006→−28.371 ns，最差 −2.489 ns。Pulse 零。即時放置報表另有 206 個估算 hold，正式比較採一律重開 DCP 的報告。11 組 RXR 目標的 setup 均為正，回覆、首序號、擷取字序分別 +0.050、+0.092、+0.014 ns。最差 hold 為 UDP `command_fault` 到 RF `ctrl_fault_sync[0]`，同一首級在 routed 38 的 setup 是 −1.937 ns；繞線檢查保留原約束，另量兩級同步弧。[同階段放置報告](../results/ps_board_012_38_rxr_sequence_readback_placed_001/QA.json)

66 個 BRAM 腳、位置及 BEL 一致。ADC→DAC 2,394 個 setup、2,389 個 hold 全正，最差 +0.006／+0.123 ns，原三個 reset 負腳均恢復。四條 RXR 資料通道的 457 個 max 腳在原預算內。CDC 與 XDC 相較 reservation placed 的逐項差集皆空。增量網表匹配 cells／nets 98.10%／99.47%，放置後實際沿用 cells／nets／pins 97.57%／96.43%／96.62%。同版 027 與取消功能增加，加上 11 組 setup 改善，已啟動一次完整離線繞線，原 routed 38 留作採用基線。[實體重用](../results/ps_board_012_38_rxr_sequence_readback_placed_001/work/placed_REUSE.rpt) · [完整繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_sequence_readback_route/PLAN.json)

放置逐端點比對 reservation，setup／recovery 共有 37、移除 963、新增 1，移除項中 955 起於舊 `sequence_retired`。唯一新增為 ADC 同域 `memory_reg_bram_0/CLKBWRCLK` 到 `m_data_reg[33]/D`，−0.015 ns。Hold／removal 共有 121、移除 120、新增 149。保留三份歷史 placed 端點表與新報告，可核對移除舊 carry 後出現的短路徑。[放置差集與代表報告](../results/ps_board_012_38_rxr_sequence_readback_placed_census_001/QA.json)

### 序號回覆版完整繞線與下一個路徑切分

2026-11-21 完成一輪增量繞線。載入同一整板的 117 個子 DCP，替換 RXR 一件，採用版的 66 個固定 BRAM 腳及其 LOC／BEL／驅動保持。網表 matches cells／nets 為 98.10%／99.47%，繞線後工具回報實際重用 cells／nets／pins 為 97.57%／96.23%／93.88%。278,217 條可繞線的網全部繞通，routing errors 為 0。整板 setup／recovery 38→71，WNS 同為 −3.302 ns，TNS −51.893→−53.058 ns。Hold／removal 0→1，WHS −0.001 ns，pulse-width 違例為 0。逐腳差集為 36 項共同、2 項已清除、36 項新增。已清除的兩項均為 DAC 同域 FIFO BRAM→輸出暫存；固定 TX 的 95 個 max／95 個 min 皆非負。採用指標仍是原 routed 38。[完整繞線收據](../results/ps_board_012_38_rxr_sequence_readback_routed_001/RECEIPT.json) · [逐腳差集](../results/ps_board_012_38_rxr_sequence_readback_routed_001/FAILURE_DELTA.json)

ADC→DAC 的 2,394 個 setup、2,389 個 hold 均非負。固定三腳的 ADC peripheral reset 與 FIFO reset 共六對 max/min 也通過，兩來源代表 hold 為 +0.764／+0.728 ns；相同 FIFO 來源在採用版為 +0.662 ns。原 UDP 資料表、兩字 skew 0.791／0.630 ns 及原 RF local checks 保持。相對採用版，四條新 RXR 握手的 457 個資料 max 全部在各自上限內，最差裕量依序為 +17.669、+2.323、+3.076、+11.946 ns。新 XDC 18 條均限定在 XPM instance，CDC 增加 8 項握手資訊，三個既有 CDC-12 接點改列同 fan-in 的代表來源，critical 總數仍為 26。兩筆 reset guard 的差異均是 peripheral RESET→既有 `source_hold_ff/PRE`，max +2.905→+4.738 ns、min +1.600→+0.623 ns。DRC 規則與數量相同，RTSTAT-10 的列舉順序和截斷內容不同。[時序、CDC、XDC 與守門](../results/ps_board_012_38_rxr_sequence_readback_routed_001/QA.json)

UDP `command_fault` 到 RF 首級的 hold 從放置估算 −2.489 ns 回到 +0.121 ns，setup 仍為 −1.899 ns；本地兩級間 setup／hold +3.724／+0.075 ns，首級唯一負載為第二級，兩級均保有 ASYNC_REG。沿用原 RTL，以 routed 報告的 2.909／4.297 ns 資料延遲、兩個復鐘相位及三個距 LAST 窗重播共 12 案。取消後允許私有 bank 退休已接受的寫入，最多 4 字；完成 LAST 的 5 案均由 CTRL 拒絕發布，12 案均零 grant、零包。這組測試證實有限組數位相位的裁決，CDC 實體簽核仍須依首級與真實解除檢查完成。[同步級逐腳](../results/ps_board_012_38_rxr_sequence_readback_routed_001/work/RXR_CANCEL_FIXED.tsv) · [12 案重播](../results/ps_board_012_38_rxr_sequence_readback_routed_cancel_phase_001/QA.json)

35 個新增 setup 全在 4.069 ns ADC 同域，逐條穿過 FFT `publish_window_and_input_fault_i_2` 及 `publish_window_and_input_fault`。22 條從 `expected_symbol_reg` 到擷取字序 CE／R 及一個 bank state CE。最差 −0.106 ns，13 層、邏輯 1.096 ns、連線 2.555 ns、skew −0.405 ns。另 13 條從 `b4_countSC_reg[11]` 到私有寫址暫存器 S 腳，含複本。最差 −0.095 ns，12 層、邏輯 0.929 ns、連線 2.800 ns、skew −0.302 ns。單一新增 hold 是 producer `epoch_reg[19]` 到 fence `reserved_epoch_reg[19]`，零邏輯層，與兩個 setup 群屬不同弧。[共同 LUT 與 36 條路徑資料](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_write_address_stage/ROUTED_PATHS.json)

寫址候選只改 RXR producer 一檔。位址暫存每拍取樣，BRAM 寫入仍由前拍實際接受的 `ram_write_pending` 決定，資料取樣及同拍 fault 否決沿用原條件。XSim 10 個擷取案例逐緣核對 85,264 次寫入的 enable／address／data，8 個排空案例與原版結果一致。後續原生合成核對 FFT 即時 admission fault 是否移出寫址 fan-in，並追蹤位址及 WEA 的 max/min。Capture word 與 bank state 群另行保留，待以相同板階段比較前後再決定切分。[單檔變動與假說](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_write_address_stage/PLAN.json) · [寫入與排空收據](../results/ps_board_012_38_rxr_write_address_stage_001/QA.json)

單腳修正的備份 DCP 已完成全板重測。只重新繞 `epoch_reg[19]`→`reserved_epoch_reg[19]/D` 的一個 sink。取現場 311／600 ps fast.min／slow.max 分支延遲計出 332–3,938 ps 交集，改後實測 476／913 ps，hold −0.001→+0.196 ns、setup +3.368→+3.054 ns。全板 53 setup、18 recovery、零 hold／removal 及 pulse，WNS／TNS −3.302／−53.058 ns，原 71 個 max 違例腳完全相同。12 份固定守門、有效 XDC、CDC 逐項相同。DRC 同為 157 筆，RTSTAT-10 仍回報 134 nets 並截取前 15 項，顯示順序不同。此副本作 RXR 實體候選，主基線維持 routed 38。[單腳及全板守門](../results/ps_board_012_38_rxr_sequence_readback_epoch_hold_001/QA.json)

寫址候選原生實編 17 份 RTL，只有 producer 的 SHA 不同，封裝 XDC 相同，53 顆 BRAM primitives 合計 52 tiles。source admission fault 在 94 個寫址資料／控制有來源接點的扇入中命中 0 次，在 WEA pending 的 D 中仍命中一次。使用 4.069／6.400 ns 名目時脈，寫址 setup +0.901→+1.747 ns、hold 皆 +0.061 ns；WEA setup／hold +1.472／+0.308→+1.465／+0.310 ns。Capture-word setup +0.979→+0.984 ns。原生掛載 027 兩格各 97,440 bytes，24 個經校驗的 UDP 封包重組結果與原 Host 輸入一致。實際 AXI 同拍取消零封包，滿載正常排空 28,707 個 UDP 週期。已以相同 XDC／117 個子件啟動單替換 post-opt 篩選。[原生扇入](../results/ps_board_012_38_rxr_write_address_stage_native_001/QA.json) · [名目 max/min](../results/ps_board_012_38_rxr_write_address_stage_nominal_001/QA.json) · [027 與 AXI 掛載](../results/ps_board_012_38_rxr_write_address_stage_mount_001/QA.json)

對照採用的 routed 38 與零 hold 的序號回覆候選，18 個 recovery 目的腳一致。分為 stream manager 5、SID1 ADC raw release 2、HPM1 PRE／UDP target 1／4、PFS startup／watchdog request PRE 各 1、PFS UDP／ordinary-sample release 各 2。SID1 兩腳的代表起點改為 ADC peripheral reset，最差 −1.969→−2.075 ns。PFS UDP／ordinary-sample 的四條改由同一 sticky fan-in 的 bit 3 成為最差起點，−0.838／−0.668→−0.519／−0.300 ns。早期兩個 `rf_release` CLR 的十筆本地 max／min 逐欄相同，launch、cold guard、級間的 min 仍是 +0.074／+0.124／+0.096 ns。保留每個實際 release 結構的各自檢查。[18 腳與對應 RF 本地弧](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_sequence_readback_epoch_hold/RECOVERY_KEYS.json)

寫址版與序號回覆版整板 post-opt 實載 117 個子 DCP，只有 RXR 一件 SHA 不同。全板 setup／recovery 43→25，WNS 同為 −1.095 ns，TNS −17.551→−16.868 ns。Pulse 違例為 0。Pre-place hold／removal 333,583→333,585，最差同為 −0.762 ns，實際 hold 留待放置及繞線。寫址／WEA／擷取字序／bank setup 分別 +1.576／+0.838／+0.090／+0.134 ns；固定兩類 FFT 起點的寫址最差 setup +2.771 ns。既有固定 ADC→DAC、TX、UDP、RF reset 表逐列相同，CDC 逐項與有效 XDC 無差集。已用 epoch hold 修正後的 RXR 71 作放置工作參考，主採用指標維持 routed 38。[整板篩選](../results/ps_board_012_38_rxr_write_address_stage_board_opt_001/QA.json) · [放置計畫及對照門檻](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_write_address_stage_place/PLAN.json)

重開寫址候選的 post-opt 副本後，25 個 setup／recovery 按時脈對逐腳收齊。25 項和前一版的起迄腳、slack、資料及邏輯層數逐欄相同。移除的 18 項全部由同一 ADC peripheral reset 出發，目的均為 RXR producer 寫址暫存器。新增為零。第一次 Python 彙整傳入了尚未展開的 CSV iterator，原始 Vivado 收據與資料表已保存；恢復步驟只讀兩份表，新增 Vivado 命令為零。此結果可歸因至 post-opt 寫址有效化路徑，routed 的兩個 FFT 起點仍以增量放置和繞線 STA 作各自的判定。[逐腳終態及恢復證據](../results/ps_board_012_38_rxr_write_address_stage_opt_census_recovery_001/QA.json)

寫址候選重開 placed DCP 後，與序號回覆 placed 同口徑的 setup／recovery 38→37，WNS 同為 −3.302 ns，TNS −49.972→−50.964 ns。Hold／removal 270→26，WHS −2.489→−0.225 ns、THS −28.371→−2.707 ns，pulse 零。放置程序內部初報 27 個 hold，正式比對採重開值 26。寫址 setup +1.186 ns，5 個寫址 hold 最差 −0.180 ns。WEA setup／hold +0.500／+0.443 ns，擷取字序與 bank setup +0.110／+0.107 ns。固定 FFT 起點到寫址 setup +2.470 ns。這些 hold 用實際繞線再驗。[重開 placed 完整報告](../results/ps_board_012_38_rxr_write_address_stage_placed_001/QA.json)

網表 cells／nets 匹配率 99.91%／99.98%，放置後實際 cells／nets／pins 重用率 99.85%／99.58%／99.65%。66 個固定 BRAM 腳全相符，ADC→DAC 2,394／2,389 維持 +0.006／+0.123 ns，TX 95／95 全正，四條 RXR 的 457 個 max 都在界限內。原 UDP、RF 本地解除及 reset 表與實際 routed 71 捐贈版對帳，CDC 和有效 XDC 相對上一 placed 逐項不變。依固定守門與寫址改善啟動一次完整離線繞線。[重用明細](../results/ps_board_012_38_rxr_write_address_stage_placed_001/work/placed_REUSE.rpt) · [完整繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_write_address_stage_route/PLAN.json)

寫址版 278,216／278,216 條網路完全繞通，routing errors 為 0。136 setup、18 recovery，hold／removal／pulse 皆零，WNS／TNS −3.302／−56.377 ns。實際重用 cells／nets／pins 99.85%／99.43%／97.61%。寫址全群 setup／hold +1.175／+0.067 ns，放置的五個寫址 hold 全轉正。WEA 群 +0.327／+0.433 ns。固定 FFT 來源到寫址、擷取字序與 bank 的 setup 也全正。擷取字序／bank 另外有 14／1 條 setup 為負，最差 −0.092／−0.059 ns，均以上游本地 START grant 作為最差路徑。[同版繞線報告](../results/ps_board_012_38_rxr_write_address_stage_routed_001/QA.json)

與零 hold 的 RXR 71 比較，45 項共同、26 項移除、109 項新增。移除原 13 個 OFDM 到寫址以及 13 個 `expected_symbol` 到擷取字序 CE。另有 9 個相同目的保留但最差起點改為 START grant。109 個新增包含 99 個由 `held_start` 出發的同 ADC 時脈負腳，79 個在回覆 CE、18 個在保留 cookie CE、2 個在第一序號 CE。代表最差 −0.077 ns，12 層含 5 個 CARRY8，資料 3.930 ns，含邏輯 1.065 ns、連線 2.865 ns，經 629 負載的 `response_send28_out`。另有 6 個新增 START grant→擷取字序接點、3 個 RXR BRAM 串接讀出到 `m_data`、1 個 ADC→DAC。BRAM 8→`m_data[5]` 最差 −0.237 ns，七個 RAMB36E2、邏輯 2.578 ns、連線 1.483 ns。路由初輪兩條 bank-context 網路壅塞，工具將重疊清除；其對 99 個回覆／保留端點的個別影響尚待實體配對。[154 項來源、群組與代表路徑](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_write_address_stage_route/ROUTED_DELTA_GROUPS.json) · [壅塞紀錄](../results/ps_board_012_38_rxr_write_address_stage_routed_001/work/iter_49_CongestedCLBsAndNets.txt)

唯一新 ADC→DAC 負腳為 decoder 7 `sel_rd_reg`→BRAM 7 `DINADIN[28]`，setup +0.150→−0.017 ns，總資料 3.636→3.803 ns，同腳 hold 維持 +0.621 ns。原 66 個 BRAM 分流資料、固定 TX、manager／RF reset、UDP 兩字 skew 0.791／0.630 ns、取消首級及本地同步弧逐項保持。18 個 recovery 目的與最差起點相同，其中五個 PFS 間隔改善 0.006 ns。四條 RXR 握手 457 個 max 皆通過，offer 最小 +3.076→+2.800 ns。CDC、有效 XDC 相比 RXR 71 皆無差集。採用版仍為 38，RXR 71 保留作功能與實體參考。接續候選應拆開 START 身分裁決、回覆 enable 和實寫放行，先逐緣驗同拍 fault、首字、取消及發布，再放置。[完整守門與差集](../results/ps_board_012_38_rxr_write_address_stage_routed_001/QA.json)

### START 身分比較與回覆衝突拆分

沿用寫址版的 154 個 routed 負端點定位。代表 `held_start[100]`→`response_words[504]/CE` 穿過 200 位元等值判定、5 個 CARRY8、`rf_request` 與共用的 `pending` 錯誤，再到 629 負載的回覆 enable。固定 99 個原 routed 端點，保留每腳各自從 held、grant pulse 及任何來源的 max/min。第一候選把比較分 17 組，並在 `pending` 時以已判定的 `request_valid` 取代一般命令內容錯誤。既有擷取、SNAPSHOT、取消、短 reset 與兩 bank 行為在 166,490 個 RF 緣與 106,193 個 CTRL 緣逐緣一致。新增兩個實際 XPM START 緣測試。Grant 消耗當拍 SOF 未寫入，下一拍正常接收一字，同拍 admission fault 則零寫入。200 個單位元故障、全反相與無 probe 均拒絕。原生 17 組輸出映射到 16 個 LUT4 與一個 LUT6。首次彙整把內部網列為結果，已由保存的網表與網路表恢復，新增 Vivado 次數為零。掛載 027 兩格與驗收過的 Host 輸入逐位元組相同，AXI 同拍取消零封包。[逐拍對照](../results/ps_board_012_38_rxr_grant_decode_001/QA.json) · [200 位元錯配](../results/ps_board_012_38_rxr_grant_identity_faults_001/QA.json) · [原生映射](../results/ps_board_012_38_rxr_grant_decode_native_recovery_001/QA.json) · [掛載 027](../results/ps_board_012_38_rxr_grant_decode_mount_001/QA.json)

第一候選的名目子件固定 99 腳皆命中。從 `held_start` 的最差 setup 由 +1.472 退至 +0.760 ns。代表路徑 16→12 層、CARRY8 9→0，資料 2.493→3.205 ns，主要差在估算連線 1.655→2.406 ns。從 grant pulse 的最差 setup +1.652→+1.776 ns，所有來源最差 setup +1.374→+0.760 ns。WEA 名目 setup 由 +1.465 退至 +1.064 ns。兩份子件均無 hold 違例。候選停在原生子件。[99 腳 setup／hold](../results/ps_board_012_38_rxr_grant_decode_nominal_001/QA.json)

第二候選保留完整 200 位元等值判定，將已在回覆中的重疊判定接原傳輸交付，STOP 直接用原傳輸 opcode 判定。既有正常與故障 12 案維持逐拍結果。另在實際 XPM 交付 SNAPSHOT 後向 RF 端注入不屬於現時序的 grant。前版在 mismatch 登記前接受一字，候選當拍回報衝突並拒絕該字，兩版均保持黏滯 protocol fault。此案使用注入，驗證的是異常重疊時的本地反應。原生合成用新的 3 份 RTL；寫址、producer 與 CDC 封裝沿用既有版本。[合法逐拍與異常重疊](../results/ps_board_012_38_rxr_grant_delivery_001/QA.json)

第二候選的原生 17 份來源只有 3 份控制 RTL 不同，53 顆 BRAM primitives 及嵌入 XDC 相同。名目子件沿用保存的前版報告，兩邊 99 個固定 CE 都在。從 `held_start` 的定向 setup／hold 引腳 99→0；全部來源 max／min 仍各 99，最差 +1.374／+0.323→+1.430／+0.324 ns。從 grant pulse 的固定 max +1.652→+2.624 ns，min +0.604→+0.578 ns。回覆組最差 setup +1.329→+1.564 ns，擷取字序 +0.984→+1.187 ns，WEA +1.465→+1.617 ns。整體 33 setup、0 hold／pulse，TNS −9.054→−9.060 ns。LUT 6,381→6,322，暫存及 BRAM 數相同。027 的 24 個封包重組兩格資料與 Host 輸入一致，AXI 同拍取消零包，雙 bank 在 28,707 個 UDP 週期排空。已啟動 117 個子 DCP 的單替換整板 post-opt，量新舊同階段的 99 腳與實際扇入。[名目 99 腳](../results/ps_board_012_38_rxr_grant_delivery_nominal_001/QA.json) · [027 與 AXI](../results/ps_board_012_38_rxr_grant_delivery_mount_001/QA.json)

第二候選整板只替換 RXR，117 份實際載入中 116 份 SHA 相同。與寫址版同階段比較，固定 99 個 CE 的 `held_start` 方向 max／min 均由 99→0，這批腳的組合扇入起點由 1,594→745 個，其中 `held_start` 直接起點由 200→0。所有來源仍各有 99 筆，最差 setup／hold +0.481／+0.184→+0.375／+0.185 ns。Grant pulse setup +1.492→+2.464 ns。既有 ADC→DAC／TX／UDP／本地 reset 固定表、CDC 及有效 XDC 相同。全板 post-opt setup／recovery 25→57，WNS −1.095 ns、TNS −16.868→−19.478 ns，脈寬零。32 個 ADC 同域負腳落在擷取字序 28、bank 狀態 4。代表從本地 ADC peripheral reset 經 OFDM 視窗、FFT admission fault 與捕獲控制到 `capture_word[0]/S`，−0.116 ns、14 層，資料 3.907 ns 含估算連線 3.132 ns。候選停在 post-opt，已啟動逐腳對帳。[同階段 99 腳與整板結果](../results/ps_board_012_38_rxr_grant_delivery_board_opt_001/QA.json) · [代表負弧](../results/ps_board_012_38_rxr_grant_delivery_board_opt_001/work/WRITE_all_capture_word_max.rpt)

後續 producer 候選以原有的 RAM 寫入判定及 source fault 優先權更新擷取字序／bank。實際 WEA、位址、資料及 count 更新週期維持原模型。配對 XSim 擴充比較擷取字序、bank、拒絕及 abort；原有 13 個流程結果一致。新增的兩 bank 滿載情境在舊格最後一字完成的同一緣，第三格向同一個退休 bank 寫入首字。整個情境共 24,361 次實寫，原兩格交付 24 包，第三格被 reset 中止後保留 sequence 3。已啟動原生單檔合成與固定目標檢查。[擷取狀態與同拍 bank 重用](../results/ps_board_012_38_rxr_capture_accept_state_001/QA.json)

57 個 setup／recovery 已逐腳收齊。原 25 個目的全部保留，新增 32 皆從 ADC peripheral reset 出發，分為擷取字序 CE／R／S 14／13／1 及 bank CE 4。既有 25 項僅 UDP command fault 首級估算資料增 0.006 ns，由 −0.485 降到 −0.491 ns。原生實寫狀態候選雖通過 027／同拍重用，名目 capture-word setup +1.187→+1.131 ns，WEA +1.617→+1.415 ns。固定 99 腳 held 扇入依舊移除，整體同為 33 setup、0 hold／pulse。候選停在原生子件。已另啟動以一位 accepted advance 登錄並轉送有效索引的逐拍驗證。[57 腳逐項](../results/ps_board_012_38_rxr_grant_delivery_opt_census_001/QA.json) · [原生名目](../results/ps_board_012_38_rxr_capture_accept_state_nominal_001/QA.json) · [原生掛載](../results/ps_board_012_38_rxr_capture_accept_state_mount_001/QA.json)

索引轉送版只改 producer。以一位 `capture_advance_pending` 保存該拍實際接受的寫入，下一拍用 `active_capture_word` 轉送當前索引。同拍寫入地址、連續接受、LAST、abort 與兩 bank 退休重用維持 14 個擷取、8 個排空案例的所有已驗結果。原生只改一檔，名目擷取字序 setup／hold 由 +1.187／+0.071 變 +2.943／+0.087 ns，現起點是本地擷取字序暫存器。WEA +1.617／+0.310→+1.587／+0.309 ns，寫址 +1.744／+0.061→+1.747／+0.091 ns。固定 99 腳 held 路徑仍無，其他來源 setup／hold +1.430／+0.324 ns 相同。兩版整體 33 setup、0 hold／pulse，LUT 6,322→6,364、registers 15,153→15,156，52 個 BRAM tiles 相同。027 掛載兩格逐位元組一致、取消零包，已開始單替換整板 post-opt。既有 99 腳參考表沿用保存結果。[逐拍索引](../results/ps_board_012_38_rxr_capture_count_forward_001/QA.json) · [名目時序](../results/ps_board_012_38_rxr_capture_count_forward_nominal_001/QA.json) · [027 與 AXI](../results/ps_board_012_38_rxr_capture_count_forward_mount_001/QA.json)

索引轉送候選實際整板 post-opt 57→29 setup／recovery，WNS −1.095 ns 同值，TNS −19.478→−17.014 ns。擷取字序 28→0，setup −0.116→+2.782 ns。WEA setup +0.691 ns，寫址 setup +1.586 ns。Bank 控制 4 個負腳仍在，最差 −0.051 ns。99 個固定 CE 仍有所有來源 max/min，最差 +0.375／+0.185 ns，`held_start` 仍無直達弧。相對寫址版，四條 RXR 資料 max 全在界限，固定 ADC→DAC／TX／UDP／reset、CDC／有效 XDC 相同。增量放置沿用守門全正的 RXR 71 副本，本輪以放置後的實際接點結果判定繞線。[整板 post-opt 與守門](../results/ps_board_012_38_rxr_capture_count_forward_board_opt_001/QA.json) · [實體放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_capture_count_forward/PLACE_PLAN.json)

29 個 post-opt 負腳已逐筆收齊。相對隔離版 57 項，移除擷取計數 CE／R／S 14／13／1，共 28，新增為零。相對寫址版 25 項，原 25 個目的保留，新增四個仍為 ADC peripheral reset→bank CE。固定 ADC→DAC、TX、reset 及 CDC／XDC 比對以同版 QA 為準。增量放置已進入參考網表重用分析。[29 項逐腳對帳](../results/ps_board_012_38_rxr_capture_count_forward_opt_census_001/QA.json)

2026-11-21 16:46 台灣時間，索引轉送候選的增量放置與重開 DCP 量測完成。相對原寫址候選的同階段比較，setup／recovery 37→46、hold／removal 26→103、pulse 均為 0。WNS 仍為 −3.302 ns，TNS −50.964→−48.445 ns。最差 hold 為 UDP `command_fault_reg` 至 ADC `ctrl_fault_sync_reg[0]/D`，−2.465 ns。網表 cells／nets 匹配 99.54%／99.89%，放置後 cells／nets／pins 實際重用 99.06%／98.25%／98.55%。Vivado 以增量 donor 的 `RuntimeOptimized` 覆寫命令指定的放置策略。[正式放置 QA](../results/ps_board_012_38_rxr_capture_count_forward_placed_001/QA.json) · [重開 DCP 的完整 STA](../results/ps_board_012_38_rxr_capture_count_forward_placed_001/work/candidate/TIMING.rpt) · [放置重用報告](../results/ps_board_012_38_rxr_capture_count_forward_placed_001/work/placed_REUSE.rpt)

固定 99 個 CE 的所有起點 setup／hold 最差 +0.162／+0.325 ns，`held_start` 的直接扇入及計時路徑均為零。擷取字序 +2.284／+0.033 ns，寫入使能 +0.286／+0.286 ns，寫址 +0.670／+0.075 ns。八個 bank 負腳同源 `expected_symbol_reg[0]`，含 CE 四個、D 兩個、S／R 各一個。最差 −0.240 ns，資料 3.768 ns 中路由 2.491 ns、邏輯 1.277 ns。固定 ADC→DAC 2,394 max／2,389 min、TX 各 95 腳與 RXR 四條握手 457 筆 max 皆為正。BRAM 66 個分流腳、UDP 字、原 RF／reset 保護、有效 XDC 和 CDC 明細與前版 placed 相符。已啟動一次增量繞線，保留四個原 peripheral reset→bank CE 配對與八個 FFT→bank 配對的 max/min，並檢查取消跨域兩段延遲和全板 hold。若取消延遲改變，須以實際 routed 值回歸復鐘相位後再判斷採用。[bank 完整時脈路徑](../results/ps_board_012_38_rxr_capture_count_forward_placed_001/work/WRITE_all_capture_bank_max.rpt) · [增量繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_capture_count_forward/ROUTE_PLAN.json)

2026-11-21 17:03 台灣時間，候選 routed DCP `dc59e75b…` 的 278,273 條可繞網路全通，routing errors 為零。整板 33 setup、18 recovery，hold／removal／pulse 均為零，WNS／TNS −3.302／−53.116 ns。相對同階段 154 版，移除 117、保留 37、新增 14 個端點。相對 71 donor，移除 34、保留 37、新增 14。相對採用 routed 38，移除兩個 DAC FIFO setup、保留 36（包括 18 個 recovery）、新增 15 個 ADC 同域 RXR setup。有效 XDC 無差異，CDC 2,329 筆含 26 筆 critical 與 71 donor 逐列相同。預設 DRC 兩版同為 157 筆，`RTSTAT-10` 的摘要列以不同網路範例列出同樣的 134。網表匹配 cells／nets 99.54%／99.89%，routed 的 cells／nets／pins 實際重用 99.06%／98.04%／96.06%。Vivado 沿用 donor 的 `RuntimeOptimized`。[正式 routed QA](../results/ps_board_012_38_rxr_capture_count_forward_routed_001/QA.json) · [51 項時脈對與三版逐腳對帳](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_capture_count_forward/ROUTED_CENSUS.json)

固定 99 腳 setup／hold 最差 +0.099／+0.342 ns，`held_start` 無直接扇入。擷取字序 +1.933／+0.049 ns、寫入使能 +0.287／+0.312 ns、寫址 +0.658／+0.072 ns。ADC→DAC 2,394／2,389 筆最差 +0.006／+0.123 ns，TX 各 95 筆為 +0.004／+0.067 ns。66 個 BRAM 分流腳、原 RF／reset 及 UDP 守門保持，UDP IP／gateway skew 為 0.791／0.630 ns，四條 RXR 握手 457 筆 max 皆正。兩個 bank 合計新增九個控制 setup，全部經 FFT `expected_symbol_reg[0]`，最差 −0.237 ns。四條 peripheral reset→bank CE 的固定 setup 轉為 +0.041 至 +0.072 ns，min 皆為正。其餘六個新增 setup 是四個 BRAM→serializer 資料腳和兩個 RAM 寫入資料 CE。暫態七條壅塞網與 51 個展開負路徑的資料網名無交集。下一個局部候選應將實際接受事件與 bank 狀態更新拆開，先逐拍核對 reset、LAST、abort、背壓和退休同拍重用。BRAM 讀路徑獨立量測。[十二組固定起迄腳](../results/ps_board_012_38_rxr_capture_count_forward_routed_001/work/ROUTED_BANK_RESET_PAIRS.tsv) · [完整負路徑](../results/ps_board_012_38_rxr_capture_count_forward_routed_001/work/FAILURES.rpt)

RXR 取消首級的 routed fast／slow data 由 2.909／4.297 改為 2.976／4.369 ns，首級原 setup 仍 −1.965 ns、hold +0.183 ns，本地第二級 setup／hold +3.724／+0.075 ns。用同版 RTL、兩個實測 data delay、兩個復鐘相位與三個格位置跑 12 案。每案有 1–4 個已進私有 bank 的字，無授權發布、無序列器封包。候選 027 的兩份 97,440 B raw 綁定到原 Host 輸入，沿用 6／6 CB、2／2 TB CRC 及 JPEG 1／11 證據。保持 routed 38 為採用基線，routed 51 為下一輪功能整合參考。[12 案復鐘](../results/ps_board_012_38_rxr_capture_count_forward_routed_cancel_phase_001/QA.json) · [027 raw 身分](../results/ps_board_012_38_rxr_capture_count_forward_mount_001/QA.json) · [同批 Host 解碼](../results/ps_generated_joint_xsim_027_decode_001/REPORT.md)

雙 bank 各自裁決的候選保留實際寫入判定及原本同拍優先權。逐拍擷取與排空結果一致，滿載退休同拍重用仍為 24,361 實寫、24 包及第三格 abort sequence 3。17 份原生編譯來源只改 producer，53 個 BRAM primitives 相同。原生掛載 027 兩格 raw、24 個 UDP 包及 AXI 合法同拍取消零包一致。用同一 OOC 時脈條件，33 個 fault 輸入口採相同零延遲作為子件邊界量測，fault→bank setup 由 +1.636 降為 +1.562 ns，均為 10 級。Bank 全來源 setup +1.148→+1.091 ns，serializer setup +0.507→+0.431 ns。99 個固定 CE 保持正裕量且無 held 起點。該候選停在 OOC，下一個方案獨立登錄事件，再以本地事件轉送當拍有效 bank 狀態。[逐拍](../results/ps_board_012_38_rxr_bank_events_001/QA.json) · [同條件 OOC 比較](../results/ps_board_012_38_rxr_bank_events_nominal_001/QA.json) · [027 與 AXI](../results/ps_board_012_38_rxr_bank_events_mount_001/QA.json)

同一 routed 51 的四條 serializer 路徑先走 `CASDINB/CASDOUTB` 並經兩級 LUT，邏輯為 2.471–2.617 ns，路由為 1.141–1.474 ns。最差目的為 `m_data_reg[19]/D`，−0.162 ns。相同 FFT 起點到兩個寫入資料 CE 的 13 級路徑資料延遲為 3.526 ns，路由占 2.511 ns，setup 均 −0.014 ns。後續可用不同候選分別查短深度記憶體讀出及已登錄 WEA 能否保護資料暫存。讀出候選需先驗證兩 bank 寫址、同址交遞、標頭轉 payload、封包 TLAST、滿載與停止排空。[四個讀路徑、兩個寫入 CE](../results/ps_board_012_38_rxr_capture_count_forward_routed_001/work/FAILURES.rpt)

獨立登錄 first、LAST、release、send、deny，再由本地暫存事件轉送當拍有效狀態的候選，完成逐拍實寫、滿載同拍退休及原生掛載。兩格各 97,440 B、24 包、合法同拍取消零包。原生 17 份來源仍只改 producer，53 個 BRAM primitives。相同 OOC 條件下，fault→bank setup +1.636→+1.822 ns，命中暫存腳 12→6。十個事件暫存器的最差 setup +1.110 ns，四個狀態退休腳的本地 setup +3.616 ns，資料讀出 setup +0.507→+0.730 ns。寫入資料／WEA setup 分別 +1.333→+1.123 與 +1.587→+1.377 ns。固定 99 個 CE 及整體 33 setup、0 hold／pulse 均維持。已啟動整板 post-opt，實際只替換 RXR 子件，先查寫入路徑取捨、原 99 腳及既有資料與 reset 守門。[原生](../results/ps_board_012_38_rxr_bank_event_retirement_native_001/QA.json) · [同條件 OOC](../results/ps_board_012_38_rxr_bank_event_retirement_nominal_001/QA.json) · [027 與 AXI](../results/ps_board_012_38_rxr_bank_event_retirement_mount_001/QA.json) · [整板計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_bank_event_retirement/BOARD_PLAN.json)

登錄事件整板 post-opt 由 29 降為 25 個 setup／recovery。WNS 同為 −1.095 ns，TNS −17.014→−16.874 ns。放置前 hold 估算 333,583→333,585，最差同為 −0.762 ns，pulse 仍為零。Bank 本地退休 state 最差 setup +3.455 ns；首字、LAST、release 登錄分別 +0.128、+0.134、+0.134 ns。固定 FFT 起點可達上述三個事件，最差 +0.147／+0.153／+0.153 ns，已無可計時的 FFT→退休 state 路徑。WEA +0.697 ns、寫入資料 +0.440 ns、serializer +0.617 ns。99 腳最差 +0.375／+0.185 ns，原 held 路徑為零。117 個子 DCP 中 116 個相同。ADC→DAC／TX／UDP／RF reset 守門、有效 XDC 及 CDC 所有列與原索引轉送版 post-opt 相同。已以 routed 51 為實體 donor 啟動增量放置，接續查實際 bank 事件路徑、固定 ADC／DAC／99 腳及 hold，再決定繞線。[正式整板 post-opt](../results/ps_board_012_38_rxr_bank_event_retirement_board_opt_001/QA.json) · [本地事件與原 FFT 配對](../results/ps_board_012_38_rxr_bank_event_retirement_board_opt_001/work/FFT_FIXED_STARTS.tsv) · [增量放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_bank_event_retirement/PLACE_PLAN.json)

重開同一 post-opt DCP，25 個 setup／recovery 端點已逐筆收齊。原索引轉送版的四個 ADC peripheral reset→bank CE 端點全部消失，其餘 25 筆逐欄一致，新增為零。與更早的寫址版同有 25 個目的腳，24 筆完整列值相同。放置沿用原程序。[重開 DCP 逐腳對帳](../results/ps_board_012_38_rxr_bank_event_retirement_opt_census_001/QA.json)

Serializer 另以 routed 51 的 RTL 試做 2,048 字深分段，最後一段維持原 24,360 個可用地址。RAM 讀使能與讀出段索引同拍保存，原寫入接受、地址及資料仍沿用原事件。雙 bank 逐拍、同拍退休及原生掛載 027 通過，兩格各 97,440 B、24 包、合法 AXI 同拍取消零包。實際 OOC RAMB 讀串接圖深度 8→2 個 blocks，producer BRAM 43→48，整個 RXR 子件 BRAM primitives 53→58。128 個 serializer setup／hold 最差由 +0.507／+0.112 改為 +1.730／+0.133 ns；實際 BRAM 寫入 enable、地址與資料的 max/min 皆為正。固定 99 個 CE 仍全數正裕量，原 held 起點為零。已另啟動只替換該 RXR 子件的整板 post-opt，與登錄 bank 事件版各自量測。[同條件 OOC、RAMB 映射及寫入腳](../results/ps_board_012_38_rxr_serializer_segments_nominal_001/QA.json) · [027 與 AXI](../results/ps_board_012_38_rxr_serializer_segments_mount_001/QA.json) · [獨立整板計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_serializer_segments/BOARD_PLAN.json)

登錄 bank 事件版正式重開 placed，比原索引轉送版同階段的 setup／recovery 46→42、hold／removal 103→32，最差 hold −2.465→−0.134 ns，pulse 均為零。WNS 同為 −3.302 ns，TNS −48.445→−52.821 ns。FFT→首字、LAST、release 事件腳 setup 最差 +0.148／+0.171／+0.078 ns，本地退休狀態 +3.132 ns。WEA setup／hold +0.272／+0.421 ns，寫入資料 +0.051／+0.241 ns，寫址仍有五個估算 hold。Serializer 有六個 setup、兩個 hold 違例。固定相同 BRAM 起點到 `m_data_reg[19]/D` 的 setup −0.210→−0.273 ns，時脈 skew 與邏輯延遲均相同，連線增加 0.063 ns。99 CE 皆正，最差 +0.087／+0.342 ns，held 扇入為零。66 個 BRAM 分流及 ADC→DAC、TX、UDP 和 reset 守門通過，CDC／作用 XDC 無差異。網表 cells／nets 匹配 99.76%／99.91%，放置後 cells／nets／pins 實際重用 99.66%／99.26%／99.35%。依 bank 事件與守門結果選擇一次增量繞線，保留 66 組競爭起訖的 max/min 核對。[正式 placed QA](../results/ps_board_012_38_rxr_bank_event_retirement_placed_001/QA.json) · [實際重用](../results/ps_board_012_38_rxr_bank_event_retirement_placed_001/work/placed_REUSE.rpt) · [繞線與固定路徑](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_bank_event_retirement/ROUTE_PLAN.json)

獨立 BRAM 分段整板 post-opt 為 25 個 setup／recovery，WNS／TNS −1.095／−16.874 ns。完整連結後 producer 的 48 個 BRAM 保持最多兩顆串接，serializer setup +1.617 ns、WEA +0.673 ns、bank 控制 +0.144 ns。99 個 CE max/min 仍全正，最差 +0.274／+0.110 ns，held 路徑為零。固定資料、UDP、RF reset、CDC 與有效 XDC 對照一致。[分段整板 post-opt](../results/ps_board_012_38_rxr_serializer_segments_board_opt_001/QA.json)

只在同一個 RXR producer 合併 bank 登錄與 BRAM 分段。逐拍、滿載同拍退休、原生掛載 027 兩格、24 包及合法 AXI 同拍取消零包皆通過。聯合 OOC 的 BRAM 讀串接仍為兩顆，serializer setup／hold +1.922／+0.118 ns；fault→bank setup +1.822 ns、bank 事件暫存器 +1.477 ns、退休狀態 +3.616 ns。WEA 和寫入資料 setup +1.744／+1.490 ns，實際寫入 enable、位址及資料 max/min 皆正。99 個 CE 最差 +1.356／+0.324 ns，held 路徑為零。已開始 117 子件單替換 post-opt 篩選。[聯合成對 OOC](../results/ps_board_012_38_rxr_bank_and_serializer_nominal_001/QA.json) · [聯合 027 與 AXI](../results/ps_board_012_38_rxr_bank_and_serializer_mount_001/QA.json) · [聯合整板計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_bank_and_serializer/BOARD_PLAN.json)

Bank 事件單獨版 routed `4e4316e3…` 全數繞通 278,251 條網路，31 setup、18 recovery、零 hold／removal／pulse，WNS／TNS −3.302／−52.916 ns。相對 routed 51 移除 12、保留 39、增加 10。相對採用 routed 38 移除兩個 DAC FIFO setup、保留 36，增加 13 個 ADC 同域 RXR setup，分為七個 serializer、四個寫入資料 CE、一個 `capturing_reg/D` 及一個首字事件腳。原九個 bank 控制端點已移除，首字腳 −0.001 ns、其餘 bank 事件組為正。132 個固定 max/min 全數取得實際路徑，99 CE 最差 +0.083／+0.342 ns。ADC→DAC 2,394 max／2,389 min、TX 各 95、66 個 BRAM 分流、UDP、RF reset、CDC 及有效 XDC 守門保持。以相同的 2.976／4.369 ns routed 取消首級延遲重測本版 bank RTL，12 案皆零授權發布、零封包。Routed 38 繼續作採用基線。[正式 routed QA](../results/ps_board_012_38_rxr_bank_event_retirement_routed_001/QA.json) · [49 個路徑與時脈對](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_bank_event_retirement/ROUTED_CENSUS.json) · [12 個復鐘案例](../results/ps_board_012_38_rxr_bank_event_retirement_routed_cancel_phase_001/QA.json)

聯合版整板 post-opt 為 25 個 setup／recovery，WNS／TNS −1.095／−16.874 ns。Producer 保留 48 個 BRAM、讀出最多兩顆串接，serializer setup +1.809 ns、WEA +0.697 ns、寫入資料 +0.440 ns。Bank 首字、LAST、release setup 分別 +0.128／+0.134／+0.166 ns，99 CE 最差 +0.320／+0.185 ns。作用 XDC、ADC→DAC、TX、UDP 及現有 RF reset 報表一致。CDC 仍為 2,329 筆、26 critical，其中三筆 CDC-12 在相同 CLR、時脈對、嚴重度與例外狀態下換列代表來源。已啟動兩份 post-opt 副本的三個 CLR 完整扇入、映射與 max/min 比較。[聯合整板結果](../results/ps_board_012_38_rxr_bank_and_serializer_board_opt_001/QA.json) · [三筆 CDC 差異](../results/ps_board_012_38_rxr_bank_and_serializer_board_opt_001/CDC_VS_CAPTURE_FORWARD.json)

2026-11-21 18:07 台灣時間，三個 CDC-12 的唯讀回讀完成。Ordinary sample、UDP、DAC CLR 分別有 16／17／17 個扇入起點 cell，兩版完整連線、暫存器 INIT、反相、時脈及 LUT 真值表的 158／188／187 列完全相同，六筆 max/min 表與有效 XDC 也相同。每筆新舊報告來源均在兩版實際扇入中。三筆差異為報告代表起點換列，原檢查仍存在。依聯合版的 post-opt 讀出收益及此比對結果，以 routed 49 保留的 66 個 BRAM 分流與固定資料守門啟動增量放置。[CLR 完整映射與兩角比對](../results/ps_board_012_38_rxr_bank_and_serializer_cdc_cones_001/QA.json) · [聯合版增量放置](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_bank_and_serializer/PLACE_PLAN.json)

### PFS UDP 與 ordinary-sample 的 recovery

以 routed 49 逐腳回讀另外四個 UDP 時脈 CLR。兩對都是 INIT0、active-high CLR、CE=1 的 FDCE 同步級。29 個不同來源對四腳共有 928 個邊緣／max-min 組合，ordinary sample 每腳有 25 個布林支援來源，UDP 每腳有 29 個。對映射後的 LUT 真值表求正、負差分，七個 watchdog sticky Q 的上升都只會令這四腳維持或進入 CLR 斷言。七個 FDRE 的初始化、R、CE、D 與 42 筆儲存腳 max/min 另有回讀，能證明 Q 置位後保持至下一次配置。兩對本地 Q→D 最差 setup／hold 分別為 +6.045／+0.086 ns、+6.077／+0.071 ns。變動外部來源、`reset_launch` 與真正解除仍受檢。[實際映射、來源角色與 928 筆時序](../results/ps_board_012_49_pfs_udp_release_census_001/QA.json)

在相同 routed DCP 的記憶體副本中，只試套七個 Q 下降至四個 CLR 下降的 setup 查詢，逐一鎖定原語與實際腳。只有指定 28 筆由 timed 成為 user-ignored，其餘 900 筆與本地四條 max/min 逐欄一致。整板仍為 49 setup／recovery、零 hold／pulse，WNS −3.302 ns，TNS −52.916→−51.999 ns。四腳的最差來源換成 `provider_event_reg`，ordinary／UDP 各為 −0.318／−0.537 ns。CDC 總數和嚴重度相同，其中一筆報表列換項。原 DCP 與有效 XDC 保持原樣。從原始邊緣表保守排除具保持性來源的下降後，DDR reset 產生器仍提供真實解除。Ordinary recovery／removal 為 −0.059／+0.169 ns，UDP 為 −0.278／+0.307 ns。相同固定分析下的最小／最大資料界線分別為 1.155／1.888 ns 與 1.133／1.873 ns，應連同兩個分支的實際路由與取消語意檢查。[記憶體試算與 28 組精確命中](../results/ps_board_012_49_pfs_udp_release_scope_trial_001/QA.json) · [真實解除配對界線](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_release_census/PFS_REACHABLE_WINDOWS.json)

同一 DCP 的四條 DDR 解除各已取得相同起迄、相同邊緣的 expanded clock max/min，逐腳回算與 928 筆邊緣表相符。Ordinary／UDP 的 slow.max 邏輯為 0.219／0.221 ns、連線為 1.728／1.930 ns。共用的首段是 181 負載 `cfg_monitor_resetn`，slow.max／min 為 0.717／0.497 ns。其餘分支各自獨立。固定其他路徑項時，ordinary 的末段網需兼顧 min ≥0.201 ns、max ≤0.501 ns，UDP 的末段雙負載網需兼顧 min ≥0.275 ns、max ≤0.617 ns。兩對末段與本地級都需保留檢查。Vivado 原量測正常關檔，初次後處理把命令標頭內 Q 當成時序表的起始腳；沿用八份封存報告按實際時序表補驗。另已將 116 組布林見證在原始 LUT 真值表逐件重算。[實際八份 clock 路徑與每段網路](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_release_census/PFS_REAL_RELEASE_READBACK.json) · [布林見證核對](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_release_census/PFS_BOOLEAN_WITNESS_RECHECK.json)

將試算後仍有 STA 檢查的所有來源一併納入，末段網路的單線調整沒有共同解。每個 ordinary CLR 的 7 筆 recovery／15 筆 removal 要求末段 slow.max ≤0.242 ns、fast.min ≥0.278 ns。每個 UDP CLR 的 8／16 筆分別要求 ≤0.358 和 ≥0.472 ns。四腳都是保留檢查的 `provider_event_reg` 限制 recovery、`armed_reg` 限制 removal。上述界線固定原時脈、邏輯與其餘資料分段，先查 provider 與 armed 在 reset、停鐘及重新啟用間的生命期，必要時改源端／本地解除結構。[四腳的完整末段交集與限制來源](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_release_census/PFS_COMMON_TAIL_WINDOW.json)

### 聯合 RXR 放置

重開後，事件單版與聯合版在相同 placed 階段的 setup／recovery 為 42→35，WNS 同為 −3.302 ns，TNS −52.821→−49.911 ns。Hold／removal 為 32→74，WHS −0.134→−2.689 ns，最差落在 UDP `udp_fault_level_reg` 到 ADC `udp_fault_sync_reg[0]/D`，pulse 仍為零。Serializer setup 六個違例全部轉正，最差 −0.291→+0.542 ns，剩三個 serializer hold，最差 −0.128 ns。Bank 首字／LAST／release setup +0.227／+0.317／+0.197 ns，WEA +0.173 ns、寫入資料 +0.008 ns。99 CE 均正，最差 +0.077／+0.295 ns。66 個 BRAM 分流、ADC→DAC、TX、UDP、reset 守門及有效 XDC 保持一致。網表 cells／nets 匹配 99.37%／99.71%，placed 實際重用 cells／nets／pins 為 99.09%／97.79%／98.15%。三個 CDC-12 同樣換列代表來源，已用實際 placed DCP 比對完整映射與 max/min。[正式 placed 結果](../results/ps_board_012_38_rxr_bank_and_serializer_placed_001/QA.json) · [placed CDC 回讀計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_bank_and_serializer/PLACED_CDC_CONES_PLAN.json)

實際 placed 的三個 CLR 映射、物件、起點時脈、真值表與有效 XDC 逐欄相同。Ordinary／UDP 的最差 recovery 各改善 +0.038 ns，最差報告來源由 sticky bit 0 換成 bit 6，removal 同值。DAC 原未計時的 `rf_owner_fault_reg` 路徑仍是同腳同規則，資料估算 +0.143 ns。初版繞線前檢查要求物理估算逐欄相同；依實際差異改為驗證結構、約束、計時狀態及已計時裕量。已啟動一次聯合版增量繞線，固定 73 組來源與目的的 max/min，另回讀實際 RAMB 串接圖與所有全板違例。[實際 placed CLR 結果](../results/ps_board_012_38_rxr_bank_and_serializer_placed_cdc_cones_001/QA.json) · [聯合版繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_bank_and_serializer/ROUTE_PLAN.json)

### 聯合 RXR 繞線結果

聯合版 278,390 網路全通、零 routing errors。正式時序為 58 setup、18 recovery、零 hold／removal／pulse，WNS／TNS −3.302／−53.033 ns。事件單版是 31 setup、18 recovery，WNS／TNS −3.302／−52.916 ns。相對事件單版，逐腳移除 12 個 setup 並新增 39 個。網表 cells／nets 匹配 99.37%／99.71%，routed 報表的實際 cells／nets／pins 重用為 99.09%／97.47%／95.79%。DRC 共 157 筆，僅 RTSTAT-10 的 134 個無可繞線負載代表列改動。[正式 routed 收據](../results/ps_board_012_38_rxr_bank_and_serializer_routed_001/QA.json) · [全板分群對帳](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_bank_and_serializer/ROUTED_CENSUS.json)

48 個 producer BRAM 的最長讀出串接為兩顆，36 個節點深度一、12 個深度二。七個原 BRAM→serializer 負端點已移除，新讀出 setup／hold 最差 +0.068／+0.074 ns。兩個讀取使能 `send_word`→BRAM ENBWREN 另有負 setup，最差 −0.089 ns。固定 146 筆來源／終點的兩角量測中，132 筆計時，14 筆對應七個已移除的舊 BRAM 起點。Bank 首字／LAST／release setup +0.078／+0.213／+0.178 ns。固定 99 個 grant CE 全正，最差 +1.630／+0.707 ns，無 held 起點。六個新增寫資料 CE 加兩個共同端點共八個違例，最差 −0.090 ns。新增的 23 個 `context_pending`→fence CE 由 20 個回覆與三個保留 cookie 組成，最差 −0.064 ns，代表路徑 12 層含六個 CARRY8，3.852 ns 資料延遲由 1.141 ns 邏輯與 2.711 ns 連線構成。[逐腳雙角回讀](../results/ps_board_012_38_rxr_bank_and_serializer_routed_001/work/ROUTED_EVENT_PATH_PAIRS.tsv) · [完整時脈路徑](../results/ps_board_012_38_rxr_bank_and_serializer_routed_001/work/TIMING.rpt)

ADC→DAC max 固定 2,394 端點新增六個 decoder 8→BRAM 資料腳，最差 +0.006→−0.245 ns，2,389 個 min 維持全正。TX 95／95、66 個分流與固定 reset 均通過，UDP 兩字 skew 維持 0.791／0.630 ns。RFDC→AGC 兩個端點退出、兩個新增，新最差 −0.146 ns。原 38 違例版仍保留為採用參考。聯合版本身的取消首級 routed 資料 min／max 為 3.078／4.518 ns，以這兩值、兩個復鐘相位與三個格位置重播 12 案，零發布、零封包。本版同批 027 兩格 raw 已與原 Host 6／6 CB、2／2 TB CRC 和 JPEG 1／11 身分相合。[兩位準復鐘重播](../results/ps_board_012_38_rxr_bank_and_serializer_routed_cancel_phase_001/QA.json) · [同批掛載](../results/ps_board_012_38_rxr_bank_and_serializer_mount_001/QA.json)

Routed CDC 三筆 CDC-12 各有 158／188／187 列完整扇入，起點數為 16／17／17，兩版的腳、邏輯及來源時脈逐欄相同。新舊三組代表起點均出現在兩版實際網表。Ordinary／UDP recovery 最差由 −0.547／−0.766 改為 −0.370／−0.589 ns，removal 同為 +0.092／+0.110 ns。DAC 兩個原未計時路徑的物理估算分別變化 +0.050／−0.133 ns，計時狀態相同。有效 XDC 沒有加減。現有 CDC 嚴重度與數量維持 26 Critical、1,233 Warning、1,070 Info。[實際 routed 三個 CLR 比對](../results/ps_board_012_38_rxr_bank_and_serializer_routed_cdc_cones_001/QA.json)

兩份 ADC→DAC 報表的 4,783 個端點與 mode 鍵完全相同。六個新負腳集中在 BRAM 34–39 的 `DINADIN[22]`，各自最差來源從 decoder 0 `payload_a[32]` 換成 decoder 8 `sel_rd`，報表都為四層邏輯。Max slack 在 routed 49 為 +0.327 至 +0.646 ns，新版為 −0.245 至 −0.001 ns。相同六腳的 min 從 +0.370 至 +0.552 ns 移到 +0.728 至 +0.885 ns。後續應在相同來源／BRAM 腳逐對量 max／min，並核對 combiner 兩個輸入，才可收斂到可變更的實體段。[routed 49](../results/ps_board_012_38_rxr_bank_event_retirement_routed_001/work/ADC_DAC.tsv) · [聯合 routed](../results/ps_board_012_38_rxr_bank_and_serializer_routed_001/work/ADC_DAC.tsv)

精確回讀各版 48 筆，24 筆同來源／端點有有效時序，全部經 MUXF8 I1。兩個 combiner 輸入的起點清單同為 27／21，decoder 5 在 I0；受測 decoder 0 的 `payload_a[32]` 與 decoder 8 的 `sel_rd` 走 I1。全部計時由同一顆 MTS MMCM 的 CLKOUT1→CLKOUT0，setup／hold 要求為 4.069／0.000 ns。六個 decoder 8 路徑的邏輯與斜差逐項相同，slow.max 淨增 0.633–0.728 ns 對應共享 `dina[58]` 的末段，12 組 min 仍為正。Decoder 0 的同一末段也增加 0.633–0.728 ns，前段部分抵銷，最差 setup 仍為 +0.269 ns。若下一版重現六腳，可先比對同一網路、BRAM 位置及 PIP，再只處理該路由分段，驗收全部固定 4,783 腳的雙角時序。[原始逐腳回讀](../results/ps_board_012_76_adc_dac_decoder8_readback_001/QA.json) · [逐條資料／時脈／連線對帳](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/adc_dac_decoder8/PAIRED_CONTRIBUTION.json)

### 下一個局部候選

僅在聯合版實際 fence 中分開求 `start_count == observed_sent` 與 `start_ahead == observed_sent`，再依已登錄 SOF 選值。原 checkpoint 的代表路徑從 `context_pending` 進入加法 carry，後續再經過 quiet CE 的 carry 與比較。新候選以職責相同的兩個比較隔離 carry，原計數、狀態欄位與故障門檻仍走同一份 RTL。雙實例逐拍比較五案共 91 個邊緣，包含有格未排空的 STOP，並逐拍比較安靜判定與所有外部輸出。原生 17 份 RTL 流程已啟動，後續先同約束對照 23 個 fence CE、原 99 CE 與整體最差路徑，再決定是否增加同批回歸及整板篩選。[逐拍收據](../results/ps_board_012_76_rxr_quiet_start_compare_001/QA.json) · [原生編譯計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_quiet_start_compare/NATIVE_PLAN.json)

四個 CLR 的其餘限制來源也已做實體管腳回讀。Provider／request 為 INIT0 自回授 FDPE，armed／monitor-ever／PS-ever 已有 FDRE 單調保持證明，五者的映射真值表皆只允許上升推向 CLR 斷言。30 筆 D／CE／R 或 PRE 的 max/min 回讀顯示，armed 最差 min +0.021 ns，兩個 ever 的 CE min +0.281／+0.081 ns。Provider 的 PRE 無回傳的計時或 user-ignored 路徑，request 的真實 PRE recovery／removal 為 −0.174／+0.411 ns。現階段保留現有檢查。此回讀的 Vivado 量測已完成，第一次 Python 審查引用錯誤模組層級，30 筆已用保存表重做檔案與管腳交叉驗證。[PFS 限制來源的保存讀回](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_release_census/PFS_LIMITING_SOURCE_STORAGE.json)

Quiet 拆分以原生 RXR module-reference 合成，17 個實際來源只有 `rxs1_admission_capture_fence.sv` 的 SHA 改變，58 個 BRAM 與內嵌 XDC 一致。相同 RF／UDP 名目時脈的 23 個 CE 最差 setup +1.408→+2.161 ns，代表路徑 15→8 層，資料延遲 2.557→1.804 ns，min +0.678→+0.468 ns。99 個 grant CE 全正，最差 setup／hold +2.569／+0.520→+2.827／+0.515 ns，held 無計時直達路徑。整體名目 setup 仍為 33，WNS／TNS −0.319／−9.058→−0.321／−9.060 ns，hold／pulse 為零。[原生 17 份來源](../results/ps_board_012_76_rxr_quiet_start_compare_native_001/QA.json) · [同約束 23 與 99 CE](../results/ps_board_012_76_rxr_quiet_start_compare_nominal_001/QA.json)

同批 027 兩格各 97,440 B 逐位元等於原 Host 輸入，正常兩格 24 包均完成，滿載 UDP 排空 28,707 週期，實際 AXI 同拍取消為零授權／零包。此單一子件已開始 117 子件整板 post-opt，包含原版與候選的 23 個精確 CE max/min、99 CE 與固定守門。[同批與 AXI 回歸](../results/ps_board_012_76_rxr_quiet_start_compare_mount_001/QA.json) · [整板篩選計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_quiet_start_compare/BOARD_PLAN.json)

整板 post-opt 讀入 117 個子件，116 個 SHA 相同，只有 RXR 子 DCP 更換。全板 25 setup／recovery 與 −1.095／−16.874 ns WNS／TNS 同值，未放置 hold／removal 333,446→333,445、WHS 同為 −0.762 ns，pulse 仍為零。精確 23 個 CE 最差 setup 由 +1.247 改善至 +2.001 ns，15→8 層、資料延遲減 0.754 ns，hold +0.538→+0.329 ns。99 個 CE 所有起點最差 setup／hold +0.320／+0.185→+0.578／+0.104 ns，held 無計時直達。固定 ADC→DAC、TX、UDP 及 reset 六份表逐 byte 相同，CDC 2,329 筆、有效 XDC 均無增減。[整板 post-opt 及 23 個 CE 逐腳回讀](../results/ps_board_012_76_rxr_quiet_start_compare_board_opt_readback_001/QA.json)

第一次整板報告已保存 DCP、時序及守門，追加的查詢遇到原報告 Tcl 已關閉設計。補驗僅重開兩份已保存的 post-opt DCP。保留原失敗收據，沒有重跑整板 opt。因目標群改善且守門相同，已使用聯合版之前相同的 routed 49 donor 啟動增量放置，待比對 23 個精確 CE、原 99 個 CE、serializer、ADC→DAC、reset、CDC 與 hold。完整繞線留在放置守門之後。[原整板收據](../results/ps_board_012_76_rxr_quiet_start_compare_board_opt_001/RECEIPT.json) · [受控放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_quiet_start_compare/PLACE_PLAN.json)

Quiet placed 已完成同階段雙 DCP 回讀。精確 23 個 context CE 皆有 max/min，最差 setup／hold 由 +0.165／+1.009 變為 +1.078／+0.538 ns，setup 代表路徑由 12 層降到 7 層。原 99 CE 全源最差 +0.014／+0.263 ns，held 仍無直達。66 個分流、4,783 個 ADC→DAC 與 190 個 TX 固定量測均通過，UDP／本地 RF／reset 與 CDC／XDC 相同。Serializer setup +0.294 ns，三個 hold，最差 −0.070 ns。全板 setup／recovery 35→36，WNS 持平 −3.302 ns，TNS −49.911→−51.693 ns。Hold／removal 74→83，WHS −2.689→−0.234 ns，pulse 均零。網表匹配 cells／nets 99.55%／99.77%，實際 placed 重用 cells／nets／pins 99.34%／98.54%／98.66%。依目標 setup 改善及固定守門啟動一次受控路由。目標 23 個 CE 的兩角量測、聯合 76／donor 49／採用 38 的違例差集與 routed hold 繼續受檢。[Quiet placed 終態](../results/ps_board_012_76_rxr_quiet_start_compare_placed_001/QA.json) · [一次繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_quiet_start_compare/ROUTE_PLAN.json)

### PFS UDP 終端停止保持候選

採用版實際綁定的 PFS 子 DCP 為 `5333c76a…`。候選只在該版本的 `platform_fault_fence_shared_s02.sv` 加獨立 INIT0 FDPE，C／CE／D 接地，PRE 接現有 emergency 訊號。同一訊號繼續驅動 RF 終端保持及既有 startup 記錄。新增的 Q 進 ordinary-sample 及 UDP release 的兩對 CLR，UDP 保留真正的本地 `reset_launch` 與三個 raw fault。兩組 release 保留原來的兩級 FDCE。這次的修改位置是 UDP 停鐘時的緊急停止記錄，先前 DAC XPM 與 RF cold guard→D 實驗的作用位置分別在 DAC owner 與 RF 冷啟動路徑。[既有及候選差異](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_terminal/CANDIDATE.diff)

相同原生 generated top 下的 14 個 XSim 案例具有相同外部結果。原有 12 案包含停鐘 ATB、PS／DDR monitor 短 reset、EMIO provider／owner 脈衝、raw reset、掉 ARM 與 timeout。新增兩案核對停止先發生時抑制普通首因，以及普通首因已封存後仍保持原診斷。四個實際映射 CLR 的 64 組真值各自與預期方程相等。6.400 ns 子件模型下，兩組級間 setup／hold 為 +6.104／+0.084 ns，真正 UDP launch 的兩腳 recovery／removal 為 +5.821／+0.220 ns。已用採用 012 整板配方做單一 PFS 子件 post-opt，原 RF request／startup PRE 與新 PRE 的實體停止窗口需繼續驗證。[14 案原生封裝](../results/ps_board_012_49_pfs_udp_terminal_xsim_001/QA.json) · [原生映射與本地路徑](../results/ps_board_012_49_pfs_udp_terminal_native_001/QA.json) · [117 子件計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_terminal/BOARD_PLAN.json)

以同一份 012 TX／映射後 manager／實際 PFS generated wrapper 重播 027，編譯僅替換 PFS fence。24,360 次實際 TX 寫入帳本逐列一致，allocate、release、CP、retire 共八筆的時點完全相同。兩格各 97,440 B 逐位元符合原 027 Host，原 fixture 同時驗證 RX-only 停止的 17 個舊字未輸出，以及終端停止復鐘後零寫入、零 grid。該掛載測台的 CP／DAC 仍為合成事件驅動。[同批 027 掛載](../results/ps_board_012_38_pfs_udp_terminal_session_001/QA.json)

Post-opt 117 個實際載入子 DCP 中只有 PFS 更換，四個 CLR 對舊 RF source 的 max/min、ignored 與結構查詢皆為零。第一份 opt 已完成並保存 raw DCP，沿用的舊檢查因要求六個舊接點各有時序而退出。重新開啟保存的 raw DCP 後，精確例外只保留原兩個仍連通的 PRE 下降對下降 setup，其各自 removal +0.129／+0.037 ns 與 CTRL 真實 recovery −0.113 ns 在套用前後逐值相同。CDC 新增零筆、移除四筆對應 CDC-12 critical，26→22。有效 XDC 唯一差異是把該命令從六個腳收窄到兩個。固定資料及 reset 守門逐欄相同。[範圍、保留檢查及 CDC](../results/ps_board_012_38_pfs_udp_terminal_board_opt_readback_001/QA.json)

同階段 setup／recovery 仍為 230，WNS −1.095 ns，TNS −53.103→−52.913 ns。實際 UDP launch 兩個 CLR 的 recovery／removal 各 +5.699／+0.076 ns；兩組本地級間 setup／hold +5.956／−0.055 ns，仍待放置收斂。以採用 routed 38 只放置 PFS 候選，與 Quiet 的 routed 49 繞線獨立執行。PFS 的實體 PRE 脈寬、到 CLR 及到 Q 的停鐘與運轉停止窗口留待同版放置／繞線量測。[PFS 放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_terminal/PLACE_PLAN.json)

採用 routed 38 的 PFS `stop_boundary` 已匯出封存 fast／slow SDF。原四個 CLR 與三個 PRE 的高脈寬檢查均為 275 ps。兩個 CLR 最後級有相同的前段 branch `watchdog_emergency_INST_0_i_1_incr/O`。若選定的 I0／I1 上升弧被 sensitized，該輸出至 ordinary 兩個 Q 的 fast 為 631.7–828.1 ps、slow 為 868.5–1,284.5 ps；至 UDP 兩個 Q 的 fast 為 708.3–942.7 ps、slow 為 962.0–1,440.2 ps。另逐筆保存原 startup／request／RF terminal PRE 的固定輸出到 Q 資料。此量測鎖定已繞線的局部比較起點。上游實際故障事件的可達性和接收端下一拍接受需另帶入。同一候選若取得 routed，應重新核對 PRE 門檻及到 ordinary／UDP Q 的共同起點與支路。[採用版實際腳與角落](../results/ps_board_012_38_pfs_udp_aperture_baseline_001/QA.json) · [同一分支逐項延遲](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_terminal/BASELINE_BRANCH_PAIR.json)

PFS 候選已重開 placed DCP，為 34 setup／recovery、0 hold／removal、0 pulse，WNS／TNS −3.302／−48.368 ns。Ordinary／UDP 級間 setup／hold 分別 +6.045／+0.086、+6.077／+0.071 ns；兩個真 UDP CLR 的 recovery／removal 同為 +5.019／+0.479 ns。66 個受保護 BRAM 腳與 4,783 個 ADC→DAC 量測通過。固定 TX 兩個負腳與採用 routed 38 的整列資料相同（−0.020／−0.007 ns）。四筆 CDC-12 持續移除、有效 XDC 只是原六腳命令收窄至兩個 PRE。實際 placed 重用 cells／nets／pins 99.99%／99.96%／99.98%。已用同一置放 DCP 啟動一次 route，收到後會核對新 PRE 高脈寬、四個 CLR/Q 的兩角傳播及同一套局部解除檢查。[PFS 放置結果](../results/ps_board_012_38_pfs_udp_terminal_placed_001/QA.json) · [route 及 SDF 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_terminal/ROUTE_PLAN.json)

### Quiet 繞線與 FFT 回覆使能

Quiet routed 107 為 89 setup、18 recovery、0 hold／removal、0 pulse，WNS／TNS −3.302／−55.600 ns。278,461 網全通。相對前一個 76 版，有 27 個消除、58 個新增、49 個保留。23 個 context CE 的定向 max/min 全正，最差 +0.731／+0.725 ns。serializer +0.056／+0.012 ns。原六個 ADC→DAC `dina[58]` 與八個寫資料 CE 均轉正。保留 66 分流、TX 190 腳、原 UDP 與 reset 守門。用實際 fence SHA `eb06a5c3…` 及本版 2.976／4.369 ns 的取消資料延遲重播，12 案零授權、零封包。採用版依舊是 routed 38。[Quiet routed](../results/ps_board_012_76_rxr_quiet_start_compare_routed_001/QA.json) · [取消重播](../results/ps_board_012_76_rxr_quiet_start_compare_routed_cancel_phase_001/QA.json)

新增的 58 個負端點中有 54 個是 FFT `b4_countSC`→RXR response word CE。同組共 68 個。最差 −0.183 ns，經 `event_fire`、fault 判斷、629 負載的 `response_send2_out` 網。3.963 ns 資料延遲中 3.099 ns 為連線、末網 0.727 ns。下一個候選採用現有 UDP status bank 的握手空閒取樣模式。原裁決邊緣與有效 payload 相同，回覆 CE 只由 pending 與握手閒置控制。XSim 七案通過有效 payload、停止、ACK 期間保持、等待 PREPARE 遇 source fault 與 pending 時出現 transport delivery。原生正在核對唯一 RTL 修改與 CE／D 實際映射。[正式新增／移除端點](../results/ps_board_012_76_rxr_quiet_start_compare_routed_001/FAILURE_DELTA_routed_76.json) · [局部七案](../results/ps_board_012_107_rxr_reply_bank_draft_xsim_001/QA.json)

回覆暫存器候選已完成原生合成，原始 17 個編譯來源中只替換 fence，嵌入 XDC 與 BRAM 數相同。同一名目時脈及 35 個 incident 來源下，原有 68 個回覆 CE 的 max/min 直達路徑均消除。全源 CE 最差 setup／hold 為 +1.632／+0.344→+3.414／+0.241 ns，最差 setup 從 13 層降至 1 層。68 個對應 D 腳全源最差改善至 +2.005／+0.077 ns，原有 4 個 incident D 維持可計時，最差 setup +2.731→+2.698 ns。四個控制腳最差 setup +1.555→+1.824 ns，hold +0.074 ns。掛載回歸的 027 兩格各 97,440 B 與原 Host 輸入逐位元相同，24 個 UDP checksum 通過，滿載取消後既有資料 28,707 週期排空，AXI 同拍取消為零 grant、零包。已啟動只換單一 RXR 子 DCP 的整板 post-opt，以實際 FFT counter 接回後的 68 個 CE、D 和既有資料守門決定後續實作。[原生量測](../results/ps_board_012_107_rxr_reply_bank_draft_nominal_001/QA.json) · [同批 027 掛載](../results/ps_board_012_107_rxr_reply_bank_draft_mount_001/QA.json) · [整板比較計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_reply_bank_draft/BOARD_PLAN.json)

### PFS UDP 終端停止繞線結果

PFS 單子件候選已繞通 276,207 個網路，零 routing errors。採用 012 routed 38 到候選的 setup／recovery 由 20／18 變為 23／14，WNS 同為 −3.302 ns，TNS −51.893→−48.507 ns，hold／removal／pulse 均為零。四個 PFS CLR recovery 及四個舊 critical CDC-12 已移除，CDC 逐項新增零筆。精確例外仍只將原六腳收窄至既有兩個 PRE。兩組本地級間 setup／hold 保持 +6.045／+0.086 與 +6.077／+0.071 ns。兩個真正 UDP 解除腳的 recovery／removal 為 +4.626／+0.676 ns。66 個 BRAM 分流位置、UDP／RF／reset 守門一致。ADC→DAC 2,394 個 max 及 2,389 個 min 的最差值仍是 +0.006／+0.123 ns。95 個固定 TX max/min 的最差為 +0.004／+0.067 ns。匹配 cells／nets 為 99.99%／99.99%，實際 routed 重用 cells／nets／pins 為 99.99%／99.92%／99.68%。[正式繞線及局部結果](../results/ps_board_012_38_pfs_udp_terminal_routed_001/QA.json) · [重用報告](../results/ps_board_012_38_pfs_udp_terminal_routed_001/work/routed_REUSE.rpt)

新 FDPE 的 PRE 高脈寬檢查是兩角均 275 ps。在最保守的同角 interconnect 上，新 PRE 輸入導線的起點至少需維持高 321.1 ps（fast）或 406.3 ps（slow），才涵蓋該 PRE 的最小高脈寬。直接前級 LUT 已重新分解，原共用 LUT 輸出在新 SDF 中消失。以兩版同一個實際保留 Q 起點比較，涵蓋七個 sticky bits、request／provider、monitor／PS reset 共 11 個來源，兩角各 44 組到四個 Q 的條件延遲。Ordinary 的 slow 最長 2.732→1.993 ns，UDP 的 slow 最長 2.887→2.586 ns。88 組的各自上界皆改善，最少改善 111.9 ps。比較從來源已鎖存的 Q 開始，外來非同步脈衝的捕捉、競爭邊緣與接收端採樣仍須單獨驗證。[雙角同來源比較及脈寬](../results/ps_board_012_38_pfs_udp_terminal_routed_001/APERTURE_DELTA.json)

全部 37 個負端點已逐腳對帳。移除四個 CLR 和四個資料 setup，新增七個 RFDC→AGC 同域 setup。現有十個 AGC 負腳都在第一個 I lane，七個共用 DSP A[16]、三個共用 A[1]。A[16] 的 31 負載段為 1.490 ns，最差到 I[14]（P[22]）為 −0.124 ns，邏輯 2.076 ns、連線 1.766 ns、skew −0.317 ns。兩個既有 PRE 的真實 CTRL recovery 仍為 −0.369／−0.296 ns。已用同兩份 routed DCP 啟動唯讀配對，量測兩 PRE 保留的 removal 與 64 個 AGC D 腳 max/min，採用基線仍是 012 routed 38。[逐腳、時脈及 DSP 分群](../results/ps_board_012_38_pfs_udp_terminal_routed_001/REMAINING.json) · [唯讀配對計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_udp_terminal/ROUTE_FOLLOWUP_PLAN.json)

兩個既有 PRE 與 64 個 AGC D 腳的同路徑比較已完成。採用版→候選的 CTRL 真實 recovery／removal 在 startup 為 −1.023／+0.839→−0.369／+0.514 ns，在 request 為 −0.176／+0.414→−0.296／+0.475 ns。原 RF 的兩筆 setup 限縮只針對舊下降弧，實際 removal 仍計時為 +2.693／+2.654 ns。AGC 全 64 腳 setup 負數為 5→10，最差 −0.135→−0.124 ns。RFDC 與全源 hold 均零違例，最差分別 +0.788 與 +0.359 ns。保留候選供後續 reset／AGC 獨立審查。[原腳配對與完整時序](../results/ps_board_012_38_pfs_udp_terminal_routed_followup_001/QA.json)

### 回覆暫存器的整板 post-opt

117 個實際載入子 DCP 中只改 RXR。原版 68 個 FFT→回覆 CE max/min 路徑在新版均查無直達，全部 68 個 CE 仍由其他來源計時。全源 CE 最差 setup／hold +0.578／+0.204→+3.254／+0.101 ns，setup 11 層降至 1 層。68 個 D 的全源 setup +0.849→+0.816 ns，原有最差 hold −0.062 ns 及 68 個負端點相同。FFT 至四個 D 的最差 max/min 仍正（+0.866／+0.334 ns）。四個控制腳的全源 setup +0.501→+0.635 ns，最差 hold −0.065 ns 相同。原 23 個 context CE 中，20 個回覆 CE 的目標起點路徑消除，其餘三個 cookie CE 仍正（+1.970／+0.244 ns）。[補驗後整板證據](../results/ps_board_012_107_rxr_reply_bank_draft_board_opt_readback_001/QA.json)

整板 post-opt 為 25 setup／recovery，WNS／TNS −1.095／−16.874 ns，兩版相同。未放置 hold 為 333,445→333,444，WHS 仍 −0.762 ns，THS −15,012.459→−15,012.952 ns。CDC 2,329 筆、有效 XDC 與六項固定 ADC→DAC、TX、UDP／reset 守門皆同。Vivado 已成功保存完整兩份報表及 DCP。第一次 Python 彙整引用錯的 timing helper，保留原失敗收據，以新結果目錄只跑 Python 補驗。輸入 DCP SHA 及已載入的 117 個子 DCP 重新核對。依目標路徑改善已啟動同 routed 49 donor 的增量放置，將和 Quiet 的 placed 版本對照。[原收據](../results/ps_board_012_107_rxr_reply_bank_draft_board_opt_001/RECEIPT.json) · [補驗收據](../results/ps_board_012_107_rxr_reply_bank_draft_board_opt_readback_001/RECEIPT.json) · [增量放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_reply_bank_draft/PLACE_PLAN.json)

### 兩個 PFS PRE 的可達邊緣與替代結構

在獨立 routed 37 的同一份 DCP 回查，兩個 INIT0 FDPE 均以 8.000 ns monitor clock 運作、CE=1、D 回接自身 Q，PRE 為高有效。Startup／request 的實際 LUT 支援分別為 25／11 個來源。400 組 source 與 PRE 邊緣、max/min 以及有效 XDC 已保存。CTRL owner fault 是 INIT0 FDRE，R=0、CE=1，實際 LUT 在 Q=1 時對所有其他輸入組合皆維持 D=1。D 的 setup／hold 為 +3.406／+0.441 ns。在同一次配置內，CTRL Q 只有上升可達，且單獨上升只會斷言 PRE。兩個負 recovery 都是模型仍計時的 CTRL Q 下降→PRE 下降。PS GPIO、方向控制、FPD IRQ 與 DDR reset 等其他來源保留個別邊緣分類。[實際扇入、LUT 與 400 筆邊緣](../results/ps_board_012_37_pfs_surviving_pre_census_001/QA.json)

獨立記憶體 STA 只限定 CTRL Q 下降至兩個 PRE 的下降 setup。只有該兩筆從 timed 轉為 user-ignored，其他 398 筆、兩條原 removal、整板 hold／pulse 及逐項 CDC 皆同。整板 setup／recovery 37→35，WNS −3.302 ns，TNS −48.507→−47.842 ns，兩個 PRE 剩餘最差 recovery +6.153／+6.261 ns。試算未產出新 DCP，原有效 XDC 和 routed 文件保留。[精確命中與整板對照](../results/ps_board_012_37_pfs_surviving_pre_scope_trial_001/QA.json)

另一個 RTL 候選以兩個 PRE-only INIT0 FDPE 取代 monitor 取樣的 Q 回授，直接停鐘路徑、來源極性與上層握手保持同一結構。14 個原案件簽名相同。新增六案把 600／1,200 ps 的測台脈衝放在 monitor 緣前 100 ps、同時與後 100 ps。兩個 latch 都保持，IRQ 仍早於 snapshot，復鐘後新增 DAC 接受為零。以原生 wrapper 確認兩個 C／CE／D 均接地，保留三個原 ASYNC_REG 接收首級。Monitor 與 PS 兩級路徑的最差 max/min 原生估算分別為 +7.704／+0.084、+9.704／+0.084 ns，前後相同。合成完成後原參考的 C 回查漏處理頂層 port，已用獨立唯讀補驗，候選 DCP SHA 相同。上述脈衝案例為功能模擬，整板繞線後須回查對應實際高脈寬及停止傳播。[20 案數位功能](../results/ps_board_012_37_pfs_surviving_pre_xsim_001/QA.json) · [實際原生綁定與兩級檢查](../results/ps_board_012_37_pfs_surviving_pre_native_readback_001/QA.json)

新 PRE 候選與同批 027 兩格各 97,440 B 一致，24,360 次真實 TX 實寫及八個交易邊緣逐列相同，終端停鐘復歸後零新增寫入和格。已啟動單換 PFS 的整板 post-opt。既有 RF-only 例外只隨兩個失去時脈的 PRE 退出，後續核對兩路 assertion 仍有實際接線、三個接收鏈級、固定資料路徑與 CDC 報告的原因。另啟動 AGC 唯讀比較，固定 A[16]／A[1] 的十個負腳、三個 A[2] 競爭條件及 Q 路 A[6]／A[8] 共同輸出，取得同起迄 max/min 及實體分段。[同批掛載](../results/ps_board_012_37_pfs_surviving_pre_session_001/QA.json) · [整板 post-opt 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/pfs_surviving_pre/BOARD_PLAN.json) · [AGC 共用路徑計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/agc_pfs_branch_readback/PLAN.json)

兩個 PRE-only 的整板候選在 `opt_design` 前的 PFS 啟動時脈查核退出。實際既有 XDC 為 startup fault 第 5 位 `startup_fault_event_reg/C` 到 `startup_sync0_reg[4]/D` 的 8.000 ns datapath-only max-delay。方案把 C 接地，因此該完整起迄弧已失去啟動時脈。保留這個板級守門，PRE-only 結果留在原生與 027 層級。直接把 Q 設為資料路徑起點會造成 path segmentation，Vivado 會改動經過該節點的 max/min 路徑。現階段沿用完整 8.000 ns 邊界與已成功對帳的精確 CTRL 邊緣試算。AGC 第一個唯讀程序在工具查詢時發現十個 I 路徑的 DSP 階層多了一層終點前綴，已保留收據，在新目錄依真實 DSP 層級重啟比對。[整板退出收據](../results/ps_board_012_37_pfs_surviving_pre_board_opt_001/RECEIPT.json) · [原有效 XDC](../results/ps_board_012_38_pfs_udp_terminal_routed_001/work/EFFECTIVE.xdc) · [Vivado 2022.2 Path Segmentation](https://docs.amd.com/r/2022.2-English/ug903-vivado-using-constraints/Path-Segmentation) · [AGC 校正計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/agc_pfs_branch_readback/RETRY_PLAN.json)

AGC 的 15 組實際 RFDC→DSP→D 組合，兩版各 30 筆 expanded max/min，均已配對。A[16] 的同一 31 負載段 slow.max 從 1,412 增至 1,490 ps。若其餘分段與時脈固定，候選需低於或等於 1,366 ps 才能涵蓋同群最差 −0.124 ns。A[1] 的三負載段 1,326→1,421 ps，需低於或等於 1,364 ps，採用版既有分段落在此上限內。競爭 A[2] 至同三個終點最差仍 +0.056 ns。兩條 Q 路 A[6]／A[8] 共用 P[10] 的 setup 為 +0.337／+0.187 ns，兩個同 input pin 的全源 hold 均超過 +1.100 ns。I 路 A[16]／A[1] 全源 hold +1.318／+1.286 ns。先按這兩個 I 輸入及其分支驗收後續物理候選。首兩個 query 的 DSP 階層與 net 物件傳遞已更正，沿用已完整量測的 30 份原版時序報告。[15 組路徑、物理段及可用預算](../results/ps_board_012_37_agc_branch_pair_003/QA.json)

### RXR 回覆暫存器的 placed 比較

已重開本版 placed DCP，以相同 routed 49 donor 對 Quiet placed。原 68 個 FFT→CE max/min 均有計時，候選該來源組合沒有直達路徑。68 CE 全源最差 setup／hold +0.014／+0.496→+2.597／+0.295 ns。68 個對應 D 全源最差 +0.413／+0.056→+0.295／+0.036 ns，四個控制腳 +0.215／+0.150→+0.274／+0.100 ns。原有 context 發起的 20 個回覆 CE 路徑消除，三個 cookie CE 的最差 max/min 為 +1.365／+0.606 ns。原 99 CE 全正 +0.174／+0.261 ns。Serializer 最差 setup／hold +0.294／−0.070→+0.259／−0.047 ns，仍是三個 hold 負端點。[本版與同階段對照](../results/ps_board_012_107_rxr_reply_bank_draft_placed_001/QA.json)

全板 setup／recovery 36→38，WNS 同為 −3.302 ns，TNS −51.693→−51.836 ns。Hold／removal 83→64，WHS／THS −0.234／−7.061→−0.210／−4.505 ns，pulse 均為零。固定 ADC→DAC 的 2,394／2,389 腳與 95／95 個 TX 實測均為正，66 個 BRAM 位置保留，2329 筆 CDC、有效 XDC 與既有 UDP／reset 守門相同。網表 cells／nets 匹配為 99.39%／99.66%，實際 placed cells／nets／pins 重用為 99.08%／98.17%／98.32%。依回覆 CE 的結構改善與固定守門，已以同一 placed DCP 啟動一次完整受控繞線。將核對 68 個 CE／D、兩角、全板逐腳差集及復鐘取消。[實體重用與守門](../results/ps_board_012_107_rxr_reply_bank_draft_placed_001/QA.json) · [繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_reply_bank_draft/ROUTE_PLAN.json)

### RXR 回覆暫存器完整繞線

模型以 placed SHA-256 `145e04c7…` 獨立執行一次完整繞線，實際 routed SHA-256 `4cc315c5…`。278,466 條可繞網全數完成，錯誤為零。28 setup、18 recovery、0 hold／removal／pulse，WNS／TNS −3.302／−51.086 ns。相對 Quiet 107 版，71 個違例移除，其中 68 個為回覆 CE，新增 10 個，保留 36 個。相對採用 38 版，保留 35 個、移除 3 個、增加 11 個。網表 cells／nets 匹配 99.39%／99.66%，實際 routed 重用 cells／nets／pins 為 99.08%／97.80%／96.48%。[繞線收據與固定路徑](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/QA.json)

68 個回覆 CE、68 個對應 D、四個控制腳的全源最差 setup／hold 分別為 +1.345／+0.345、+0.115／+0.049、+0.031／+0.094 ns。FFT→68 回覆 CE 查無計時直達。Serializer 為 +0.048／+0.069 ns，三個 placed hold 均已退出。兩組 ADC→DAC、固定 TX 與 66 BRAM 守門通過。固定 grant 來源的 max/min 為 +1.921／+0.673 ns。99 個固定 CE 的全源查詢有四個 setup 為負，皆屬 `observed_sent` 到 `reserved_cookie`，最差 −0.027 ns。Quiet 至本版 2,329 筆 CDC 與有效 XDC 逐項相同。相對歷史 routed 49 的三筆代表來源換列在 Quiet 已出現。採用 38 至本版有原型 RXR 相關 CDC 差異，保留單獨比較。[逐腳與兩個 CDC 對照](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/QA.json) · [Quiet CDC 對照](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/CDC_DELTA_routed_107.json) · [採用 38 CDC 對照](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/CDC_DELTA_routed_38.json)

相對採用 38 版新增的 11 個端點已依原始 full-clock 報告分群。FFT 的 `expected_symbol`→`stopping` 為 −0.091 ns，13 層，邏輯 0.966 ns、連線 2.841 ns。XPM grant 至 capture 與兩個 bank release 共三個，最差 −0.054 ns，邏輯 0.903 ns、連線 3.110 ns。六個 `observed_sent`→cookie CE 最差 −0.027 ns，代表路徑 8 層含 4 個 CARRY8，邏輯 0.995 ns、連線 2.820 ns。AGC I[15] 是 −0.003 ns。後續應分別按擷取裁決、bank 同拍退休與 quiet 的實際扇出比較，保留 38 作採用基線。[全 46 個違例與新 11 個分群](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/REMAINING.json)

按本版 primary cancellation data 弧的 2,976／4,369 ps，搭配復鐘首緣 199／2,200 ps 與三個剩餘字數，使用本版實際 fence SHA `b1f461e2…` 跑完 12 案。完整格仍依 denied 收尾，零 grant、零封包。保存同版既有原生與 027 收據。[12 案本版復鐘回歸](../results/ps_board_012_107_rxr_reply_bank_draft_cancel_phase_001/QA.json)

### 獨立 AGC A[1] 候選

唯讀檢查證明 A[1] 的 RFADC 驅動端與三個 leaf loads 邏輯身分相同，第三個負載 `abs_data_in_I[7]_i_8/I1` 的候選實體腳由參考 B4 改為 B6。整網移用在路由改動前退出。改由實際候選腳做單 DSP leaf 限窗路由。第一輪把原三組配對的 1,364 ps 當成必須與全腳查詢相等，執行前發現全 A[1] setup 為 −0.063 ns、hold +1.286 ns，實際上限 1,358 ps。已移除不必要的等值檢查，沿用全腳實測上限與同一 placed mapping，在新結果根執行單支路試驗。路由改動、兩個其他 leaf 延遲、全板 setup／hold、CDC 與無關網路指紋待該程序終態。[實體接腳移用收據](../results/ps_board_012_37_agc_a1_reference_restore_001/RECEIPT.json) · [全腳上限](../results/ps_board_012_37_agc_a1_directed_001/work/WINDOW.tsv) · [受控支路計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/agc_a1_branch_transfer/LIVE_SCOPE_PLAN.json) · [Vivado 2022.2 Fixed Routing](https://docs.amd.com/r/2022.2-English/ug903-vivado-using-constraints/Fixed-Routing)

### AGC A[1] 支路終態

全網路指紋查詢在改線前觸發主機換頁，已依收據核對程序身分後以 SIGTERM 結束，回傳 −15。新目錄只對同一 DSP A[1] 接腳去線及繞線，並比對 PIP、三個同網負載、64 個 AGC 輸出、全板 STA、DRC、CDC 和有效 XDC。其他網路的逐條路由身分未量測。[中止收據](../results/ps_board_012_37_agc_a1_directed_002/RECEIPT.json) · [支路繞線與全板量測](../results/ps_board_012_37_agc_a1_directed_003/QA.json)

A[1] PIP 已改變，DSP 負載的慢角實讀由 1,421 降至 1,370 ps，仍超出全腳上限 1,358 ps。其餘兩個負載的慢角變化為 −1／+7 ps。通過 A[1] 的全源最差 setup／hold 分別為 −0.012／+1.256 ns，臨界 setup 終點為 I[14]。三個原先配對的輸出中 I[0]、I[6] 轉正，I[2] 仍 −0.022 ns，需區分全 A[1] 弧與各輸出的全來源最差路徑。PFS 獨立候選整板 setup／recovery 37→35，WNS 同為 −3.302 ns，TNS −48.507→−48.460 ns，hold／pulse 均為零。276,207 網全通，六項 DRC 零違例，CDC 與有效 XDC 逐項相同。此支路試驗停在量測，後續以 A[16] 的 31 個負載與受影響輸出共用段評估下一個物理方案，納入 A[1] 和 Q 路 A[6]／A[8] 的兩角守門。[全腳結果與三個負載](../results/ps_board_012_37_agc_a1_directed_003/QA.json)

### RXR 已退休封包計數

Routed 46 最差 cookie CE 代表路徑從 `observed_sent[0]` 經 `rf_quiet5` 和四個 CARRY8，再進入 129 負載的保留使能。局部候選在同一個 `producer_sent && observed_sent != MAX_GRIDS` 的 RF 邊緣更新 62 位封包四分量，quiet 直接比較 `{sent_quads,2'b00}`。四段以當前低位狀態判定進位。起始均為 0，每次接受增加一個 grid 和三個四封包單位，達上限後同時停止，因此及時可見的比較值維持原本 `observed_sent × 12`。原有 fault 輸入時序與 reset 行為沿用。[實際 carry chain](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/work/FAILURES.rpt) · [單檔候選 RTL](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_sent_packet_counter/rxs1_admission_capture_fence.sv)

10 個 XSim 案例逐拍比對 quiet、已發布回覆、fault 和狀態。長案例 21,864 個觀察邊緣涵蓋自然跨 16 位進位、空閒 reset 和 PREPARE 資料對齊。高位種入跨 48 位，另一路種入接近飽和門檻，兩條都逐拍驗證。受限環境的 XSim Tcl 啟動曾退出，Host 首次測試又在 STOP 回覆有效前提前一拍取樣。校正 fixture 後，候選 RTL SHA 相同且 10 案通過。原生 17 份實際來源只換 fence，58 個 BRAM primitive 與子 DCP 內嵌 XDC 相同。XPM 掛載兩格各 97,440 B，逐位元等於保存 027 的 Host decoder 輸入。24 個有效 UDP 封包、滿載排空 28,707 週期，實際 AXI 同拍取消仍 0 grant／0 封包。以相同輸入承接既有 Host CRC／JPEG 證據。[10 案等價](../results/ps_board_012_108_rxr_sent_packet_counter_xsim_003/QA.json) · [原生合成](../results/ps_board_012_108_rxr_sent_packet_counter_native_001/QA.json) · [027 掛載收據](../results/ps_board_012_108_rxr_sent_packet_counter_mount_001/QA.json)

另兩組 RXR 路徑仍獨立。Grant 到 capture／release 的代表路徑經 raw grant 驅動 payload mux，再進 `request_error7` 的 CARRY8，最後扇出至實寫與退休。可先驗證對 mux 兩側各自做相同 cookie 比較，再按原本 grant 選擇，需覆蓋碰撞與不合法命令，保留原邊緣的否決。FFT 到 `stopping` 由 `source_faults[28]` 經回覆 fault 判斷及停止控制，仍須保留同拍 fault 和 pending 退休。兩組尚無修改證據。[實際 grant 與 FFT 路徑](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/work/FAILURES.rpt)

子模組名目 STA 兩版同為 33 setup、0 hold／pulse，WNS／TNS 同為 −0.321／−9.060 ns。從 `observed_sent` 到 64 個 cookie CE 的 setup 最差 +1.964→+2.255 ns，代表邏輯層 13→8。全來源 setup 仍由 `start_count` 限制，+1.736→+1.724 ns，hold +0.323→+0.366 ns。新計數的 62 個 FDRE 均 INIT=0，D／CE 最差 +2.283／+0.074 ns。首輪 Tcl 選到同名組合元件，重開同一對子 DCP 時按 EDIF 核定的 FDRE 名稱與數量查詢。考量目標結構改善與 027 功能守門，啟動只換 RXR 的 117 子件整板 post-opt 對照，保留原 XDC、固定板級量測及原回覆路徑。[子模組同階段 STA](../results/ps_board_012_108_rxr_sent_packet_counter_nominal_002/QA.json) · [整板 post-opt 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_sent_packet_counter/BOARD_PLAN.json)

### AGC 與 CFO 架構界線

A[16] 的負路徑由 RFADC 硬核的 `DATA_ADC0[15]` 直接驅動，31 負載的慢角分段為 1.490 ns。到 I[14] 的 P[22]→LUT／LUT→接收 FF 估值分別為 0.217／0.059 ns。既有共同支路試驗把 A[16] 輸入增到 1.452 ns，單 P[22] 試驗走回原 PIP。若再做實體候選，需以已放置的 DSP 和實際負載分布評估共用區域的放置，量測 I 與 Q 兩側完整起迄點。硬核 RFADC 資料腳本身維持單一來源。[A[16] 完整路徑](../results/ps_board_012_37_agc_branch_pair_003/work/candidate_A_16__data_out_0_I_reg_14_max.rpt) · [先前共同支路實驗](../results/ps_board_012_agc_cohort_001/QA.json)

既有 AGC 同拍輸入暫存候選把一拍由輸出移到輸入，放置後 6,936 個固定 CFO setup 關係中有 6,764 個失敗。若實體方案不足，局部架構對照須保留 AGC 乘法與 CFO 間的輸出暫存，並把四個 I/Q lane、gain、bypass 的取樣與新增一拍對齊。須先確認 PSS／CFO 及 slot feedback 的時間關係，包含 reset 後第一筆有效資料。原 AGC wrapper 的兩組輸出 valid 為常數 1，既有輸入暫存結果無法替這個 warm-up 行為提供證據。[既有 placed 對帳](../results/ps_board_012_agc_input_register_placed_001/PAIRS.json) · [AGC wrapper](../../fpga/IP_REPO/automatic_gain_control/src/automatic_gain_control_v1_0.v)

### 獨立 grant 排序候選

Routed 46 的三條 grant→擷取／bank 退休負路徑穿過選出的命令 cookie 邏輯。獨立候選保留原命令 mux、XPM 握手及同拍 deny，只把 unsigned 64 位 cookie 排序改成四個 16 位平行比較，依最高有差異的一段決定結果。14 個 XSim 案逐拍核對請求錯誤、回覆及狀態，涵蓋任一段決定的遞增、相等、較小以及 raw grant 與 pending PREPARE 碰撞。與封包計數候選各自從同一 routed 46 的實際 fence 派生。子件時序驗收固定原 grant 起點、擷取與兩個退休 D，另量其全源 max／min。[14 案 XSim](../results/ps_board_012_109_rxr_cookie_order_xsim_001/QA.json)

名目對照的三條固定 grant setup 都退步 0.173 ns，雖然邏輯層由 11 降至 10。擷取路徑的 LUT 邏輯比原 carry 方案快 0.169 ns，估計連線增加 0.342 ns，最差段改經 `cookie_eq[1]`。三條 fixed hold 各改善 0.007 ns。全來源下三個資料控制 D 的最差 setup 相同，但 `stopping` 與 `response_send` 的 setup 各降 0.212／0.336 ns。名目整個子件仍 33 setup、0 hold／pulse。分段排序候選停在原生層級。下一個 grant 架構比較以避免 grant pulse 穿過寬 payload 選擇後才判定為條件，延續同拍 veto 及 raw grant 碰撞回歸。[固定與全源雙角](../results/ps_board_012_109_rxr_cookie_order_nominal_001/QA.json) · [擷取完整比較](../results/ps_board_012_109_rxr_cookie_order_nominal_001/work/candidate.PRODUCER_max.rpt)

### RXR 封包計數的整板 post-opt 終態

117 個實際載入子件與回覆暫存器比較版逐一對帳，只有 RXR DCP 改變，SHA-256 `27a1990abb10…`。第一輪在 Vivado 啟動前遇到比較目錄與複製種子路徑混用，新目錄按種子位置複製，再以實際比較版的 DCP 雜湊驗證載入結果。[修正前複製收據](../results/ps_board_012_108_rxr_sent_packet_counter_board_opt_001/RECEIPT.json) · [實際載入清單](../results/ps_board_012_108_rxr_sent_packet_counter_board_opt_002/LOADED_CHILDREN.json)

兩版同為 25 個 setup／recovery，WNS／TNS −1.095／−16.874 ns，pulse 零違例。64 個 cookie CE 的 `observed_sent` 來源最差 setup／hold 為 +1.803／+0.314→+2.094／+0.431 ns。全源最差 +0.547／+0.184→+0.552／+0.227 ns。新計數 D／CE setup 最差 +2.122 ns，62 個 D 的本地計數回授有負 hold，−0.065 ns 最差，整板此階段 hold 違例淨增 63。68 個回覆 CE 的最差 max/min 相同，68 個 D 無新增負檢查，四個控制腳最差 setup +0.635→+0.566 ns。六份固定守門逐位元相同，2,329 個 CDC 項目與 965 條有效 XDC 無逐項差異。[同階段終態](../results/ps_board_012_108_rxr_sent_packet_counter_board_opt_002/QA.json) · [CDC 比對](../results/ps_board_012_108_rxr_sent_packet_counter_board_opt_002/CDC_DELTA.json)

保留 012 routed 38 作採用版。計數候選以相同 routed donor 進入增量放置，先檢查同腳 max/min、62 個本地回授與舊 guard。全板繞線須待這輪 placed 結果才能決定。[增量放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_sent_packet_counter/PLACE_PLAN.json)

### Grant 的完整 payload 判定

前移 cookie 比較候選通過 19 案，但三個定向 setup 都退步。Mapped fan-in 證實三個 carry 的末級涵蓋兩路完整 nonce 和本地 bound_nonce。已改以每路驗證 cookie、nonce、opcode、ticket，再選擇一位 veto，原 reservation、容量與同拍 fault 仍用當前值。24 案逐拍通過，三個名目固定 setup 各改善 0.699 ns，最差 hold +0.434 ns，027 兩格與 AXI 同拍取消通過。獨立整板 post-opt 已啟動。 [原始 RTL、有效 XDC、完整路徑和候選 diff](RXR_GRANT_TIMING_REVIEW.md)

### 封包計數 placed 終態

同 routed donor 的網表匹配 cells／nets 為 99.36%／99.72%，實際 placed reuse cells／nets／pins 為 99.10%／98.20%／98.36%。全部 124 個計數 D／CE max/min 為正，最差 +1.523／+0.032 ns，post-opt 的 62 個本地負 hold 退出。64 個 cookie CE 的 observed_sent 定向 setup／hold 由 +0.444／+0.690 改善至 +1.002／+0.896 ns。全來源最差 setup／hold 由 +0.174／+0.414 變為 +0.156／+0.503 ns。固定 99 個 CE 皆正，68 個回覆 D 有一筆 −0.040 ns hold。 [同階段 placed 量測](../results/ps_board_012_108_rxr_sent_packet_counter_placed_001/QA.json)

全板 setup／recovery 38→43，WNS −3.302 ns，TNS −51.836→−51.946 ns。Hold／removal 64→87，WHS −0.210→−0.206 ns，pulse 仍零。新增淨數分布在 RF 同域 setup +5、hold +21，及 txoutclk_out[0] 同域 hold +2。固定 2,394／2,389 個 ADC→DAC 腳、95／95 個 TX 腳及 66 個 BRAM 接點通過。2,329 筆 CDC 與有效 XDC 無差異。已啟動逐腳對帳兩份置放 DCP，據此決定完整繞線。 [固定路徑與重用](../results/ps_board_012_108_rxr_sent_packet_counter_placed_001/QA.json) · [placed 逐腳計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_sent_packet_counter/CENSUS_PLAN.json)

計數 placed 的逐腳終態顯示 38 個原 setup／recovery 終點全部保留，新增五筆 setup 均由 FFT expected_symbol[2] 引起，為兩個私有資料 CE、兩個 bank release D、一個 capture_first D，最差 −0.053 ns。Hold 25 個共用、62 個新增、39 個移除。新增暫存終點全在 RXR，最大組為 reserved_epoch 的 26 腳，最差新增為回覆 bank 的 D、−0.206 ns。兩個 TX 輸出時脈同域的新增淨數也落在 RXR 路徑。62 個 post-opt 計數回授已另核對全正。這一版停在 placed，優先減少 FFT 同拍裁決的資料負載。 [逐腳、時脈與檢查分類](../results/ps_board_012_108_rxr_sent_packet_counter_placed_census_001/QA.json)

私有 RXR 寫入資料候選在同一 RF 邊緣取樣資料，保留原有已接受寫入旗標、地址、bank 裁決及 BRAM 寫入時點。私有 word 在原 ram_write_pending 為真時才可被 BRAM 取用。以同版實際編譯 RTL 跑兩個獨立 XSim library，十案擷取共比對 85,264 次 BRAM 寫入，八案排空與原 outcome 簽名一致。已啟動單檔原生合成，量測 64 個 CE driver、實際 pending D 及五個擷取／停止相關控制腳。 [同版寫入逐筆回歸](../results/ps_board_012_112_rxr_write_data_staging_xsim_001/QA.json)

完整 payload 整板 post-opt 的 25 個 setup／recovery 和 WNS／TNS −1.095／−16.874 ns 相同，保有三條固定 grant setup 各 +0.699 ns 和最差 hold +0.295 ns。三個 CLR 代表來源換列經實際圖及兩角核對均相同。已啟動完整 payload 單件增量放置。 [整板和 CLR 審查](RXR_GRANT_TIMING_REVIEW.md)

資料 staging 的原生只換 producer，58 個 BRAM primitive 及內嵌 XDC 相同。64 資料 CE 從 LUT1 改接 VCC，35 個 late 來源到這些 CE 的 max/min 計時路徑消除。六個真實控制腳的最差 setup／hold 維持 late +1.822／+0.083 ns、全源 +0.887／+0.083 ns。64 個資料腳在人工零輸入延遲的名目 D hold 為兩版相同的 −0.075 ns，整板另用實際來源衡量。XPM 掛載 027 的兩格仍逐位元等於原 Host 輸入，AXI 同拍取消零 grant、零封包。已啟動同一計數版比較基準的單子件整板 post-opt，固定查 FFT expected_symbol[2] 到 64 個 CE 及六個真實控制腳。 [原生映射](../results/ps_board_012_112_rxr_write_data_staging_nominal_001/QA.json) · [027 掛載](../results/ps_board_012_112_rxr_write_data_staging_mount_001/QA.json) · [整板計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_write_data_staging/BOARD_PLAN.json)

### AGC 保留 CFO 前輸出暫存器的候選

以實際載入的 024 AGC 子 DCP 作來源基準，SHA-256 開頭 cad1899b95742052。整板 BD 顯示兩組 AGC I/Q 輸出直連 CFO 的雙輸入，SSB 的 slot_detected 與 slot_finished 回餵 AGC。此候選保留 AGC 原輸出暫存器，在輸入端共同延遲四 lane、AXI control 與 estimator 取樣一拍。實際乘法、gain 與 bypass 均以同一個樣本時序運作。輸出在重置及暖機首拍維持零，原 wrapper AXI 控制交易逐拍相同。局部 XSim 的 feedback 明確延遲一拍，133,697 個觀察緣與原先一拍結果相同，包含兩種模式各 65,536 個有號測值、37 次 gain 變動及三次寫入。實際 CFO／SSB 的 feedback 延遲仍須用整合資料核對。 [候選 diff](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/CANDIDATE.diff) · [局部等價驗證](../results/ps_board_012_agc_registered_boundaries_xsim_001/QA.json)

原生 OOC 回讀同時確認四 lane 的 64 個獨立取樣和 64 個獨立輸出暫存器。候選取樣 D setup +4.019 ns，理想零輸入延遲的 hold −0.075 ns。實際 DSP 計時到輸出 D 最差 +1.873／+0.425 ns，所有來源到輸出 D 最差 +1.873／+0.084 ns。輸出 Q 到介面最差 +3.929／+0.050 ns，原觀測值取至三位小數相同。每個 DSP B 輸入實際有 12 個不同的 gain 發起端，Vivado 採用乘法器的映射名稱。第一次查詢依 RTL gain 暫存名稱退出，第二次完整回讀後因追加到受保護複本未通過封存檢查。以獨立只讀彙整重用已完成輸出，未再合成或重開 DCP。 [原生回讀與起迄針腳](../results/ps_board_012_agc_registered_boundaries_native_verified_001/QA.json)

同批 027 的實際 AGC→CFO→SSB→FFT→MAC 目前用固定保存的 ADC 刺激重播，只換 AGC 來源，沒有補償注入或改變 stimulus 時間。須比對兩格有效 raw 與 PSS 事件，才可判定一拍延遲是否可用。 [整合重播計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/REPLAY_PLAN.json)

### 私有寫入資料在整板 post-opt 的結果

116 個其他子 DCP 的 SHA-256 與計數基準相同。FFT expected_symbol[2] 到 64 個資料 CE 原有 64 max、64 min，候選全部移除。六個真正的 pending、擷取、退休及 stopping 控制腳仍有 max/min，定向 setup／hold 最差 +0.276／+0.689→+0.322／+0.689 ns，全源 +0.128／−0.014→+0.174／−0.014 ns，原兩筆 bank release 負 hold 仍在未放置階段。兩版維持 25 個 setup／recovery，WNS／TNS −1.095／−16.874 ns，333,507 個 hold 違例，pulse 零違例。六份固定守門、2,329 筆 CDC 與有效 XDC 相同。已用相同 routed donor 啟動增量放置，並以本候選的實際 FFT 起點與先前計數 placed 對帳。 [整板終態](../results/ps_board_012_112_rxr_write_data_staging_board_opt_001/QA.json) · [增量放置](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_write_data_staging/PLACE_PLAN.json)

### 111 完整 payload 裁決的增量放置

相同 donor、同階段 107→111 放置回讀。三個 grant 定向 setup 由 +0.412／+0.466／+0.480 改善為 +1.471／+1.530／+1.553 ns，均由 11 降為 6 個邏輯級，對應 hold 為 +0.546／+0.529／+0.516 ns。全源查詢中，FFT `expected_symbol[2]` 到 `capturing_reg/D` 成為最差 setup，為 −0.029 ns；68 個回覆 D 有三個本地計數來源的負 hold，最差 −0.018 ns。候選暫停在放置，使用保存的 107 精確端點清單，僅回讀 111 做逐腳對帳。[放置收據](../results/ps_board_012_111_rxr_payload_verdict_placed_001/QA.json) · [固定 grant 的三個目的腳](../results/ps_board_012_111_rxr_payload_verdict_placed_001/work/candidate.PAYLOAD_GRANT.tsv)

全板 setup／recovery 為 38→40，WNS／TNS −3.302／−51.836→−3.302／−51.815 ns。hold／removal 為 64→105，WHS／THS −0.210／−4.505→−0.168／−7.231 ns，pulse 均零。同階段淨增集中在 ADC 同域。4,783 項固定 ADC→DAC 檢查與 190 項 TX 檢查均無負裕量，66 個 BRAM 分流位置一致。網表匹配 cells／nets 為 99.38%／99.69%，實際放置的元件／網路／接腳重用為 99.08%／98.22%／98.26%。有效 XDC 正規化後相同。CDC 仍為 2,329 筆、26 筆 critical，三筆 CDC-12 的同目的 CLR 改列來源，放置報告保留明細。原 UDP 與 RF／manager 的四份局部守門表相同。[放置後實體重用](../results/ps_board_012_111_rxr_payload_verdict_placed_001/work/placed_REUSE.rpt) · [CDC 逐列](../results/ps_board_012_111_rxr_payload_verdict_placed_001/CDC_DELTA.json) · [逐腳對帳計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_payload_verdict/CENSUS_PLAN.json)

逐腳對帳已收據化。Max 共有 37 個保留、一個移除、三個新增。新增皆是 ADC 同域 `expected_symbol[2]` 到寫入資料 CE[18／19]（各 −0.040 ns）及 bank 1 首字擷取 D（−0.013 ns）。擷取狀態 D 為保留端點，−0.011→−0.029 ns。Min 共有 27 個保留、37 個移除、78 個新增，其中 ADC 同域增加 77、移除 36，較多新增在 reserved epoch（26）、RF bank 握手來源資料（22）及回覆 D（14）。UDP 同域有一個新增及一個移除。112 使用 108 計數版作同階段比較，已完成 place 並寫出 DCP，正回讀 64 個資料 CE 與六控制腳。[全數違例交集與來源分群](../results/ps_board_012_111_rxr_payload_verdict_placed_census_001/QA.json)

### 私有寫入資料的 112 放置回讀

同 donor 的 108→112 正式 placed 回讀，setup／recovery 為 43→41，WNS／TNS −3.302／−51.946→−3.302／−51.870 ns，hold／removal 為 87→89，WHS／THS −0.206／−6.662→−0.168／−7.362 ns，pulse 均零。FFT→64 個私有資料 CE 的 128 個 max/min 路徑維持消除，原兩個 setup 負 CE 退出。六個真實控制腳仍各有 max/min，三個 setup 負腳的終點相同，為 bank 1 捕獲首字及兩個 bank release。最差定向 setup −0.040→−0.051 ns、hold +1.249→+1.199 ns，全來源 hold +0.106→+0.088 ns。四份 UDP 與 reset 守門、66 個 BRAM 接點、2,329 筆 CDC 及有效 XDC 保持。固定 ADC→DAC 及 TX 共 4,973 個檢查均為正。112 先保留在放置，啟動候選的精確端點對帳並沿用封存的 108 清單。[112 正式放置收據](../results/ps_board_012_112_rxr_write_data_staging_placed_001/QA.json) · [定向六腳](../results/ps_board_012_112_rxr_write_data_staging_placed_001/work/candidate.WRITE_DATA_SCOPE.tsv)

逐腳封存結果顯示 max 保留 41、移除兩個原 FFT→資料 CE[18／19]、新增零個。Min 保留 55、移除 32、新增 34，皆為 hold。主要新增目的含 publication 保持身分七個、回覆 D 六個、三組 XPM 來源資料共十個，以及 serializer BRAM 三個。既有三個 FFT 控制 setup 仍待縮短共同裁決路徑，保留原同拍停止／寫入語意。[112 全板端點交集](../results/ps_board_012_112_rxr_write_data_staging_placed_census_001/QA.json)

### SID1 兩個 ADC CLR 的實際解除

以採用版 012 routed 回讀四個 INIT0 FDCE，兩個時脈域各保留兩級，四個 CLR 共用 `LUT2 INIT=4'h7`。PFS UDP release 及 UDP peripheral reset 都由 6.400 ns 的 UDP 時脈驅動。兩來源任一路在另一路為高時上升，均可造成共同 CLR 下降。到 ADC 兩腳的 recovery／removal 分別為 −1.969／+0.076 和 −1.922／+0.030 ns。以這份固定 STA 的要求和偏斜換算，兩源的資料上下限分別是 recovery ≤2.364、removal ≥2.761 ns，以及 recovery ≤2.369、removal ≥2.775 ns。單線調整無共同窗口。兩條 ADC／UDP 級間 max/min 最差 +3.744／+0.066 ns，24 條本地 CLR 的 recovery／removal 最差 +3.149／+0.242 ns。原 timing 與例外保留。[四個實際 CLR、八種解除及展開報告](../results/ps_board_012_38_sid1_raw_release_census_001/QA.json)

第一個 SID1 候選沿用 stream manager 的來源保持／ACK 機制。UDP 停止保持延續至 ADC 確認本地封鎖，ADC 由本地停鐘鏈的末級驅動八拍清除計數，UDP 端也保留原本的八拍。局部 XSim 在 10,020 次觀察、114 次重置中，各得到 91 次 ADC／UDP 解除，兩端時脈都先累積足夠邊緣。包含兩種先後復鐘、停鐘窄脈衝及交接途中再次 reset。第一輪的測台取樣早於 Unisim FDPE 的 100 ps 名目 Q 延遲，補測在 101 ps 取樣，原 RTL SHA 相同。[局部功能收據](../results/ps_board_012_38_sid1_guarded_release_xsim_002/QA.json) · [首輪收據](../results/ps_board_012_38_sid1_guarded_release_xsim_001/RECEIPT.json)

精確原生子件已核對採用版 DCP 的 587 個介面腳與封存內含 XDC，全部相同。第一次原生探查用了兩份較早的聚合 RTL，且獨立工程帶入不同 XPM 內含 XDC。更正後用採用版 DCP 對應的九份來源，僅換 SID1 reset，並沿用原生 module-reference XCI 讀取方式。配套測台的 16 個 datagram、實際 UDP 資料／TLAST 與完成 credit 在 12,292 行中逐列相同。精確原生時序下，本地 PRE +3.556／+0.201 ns，本地 12 個 CLR 最差 +3.592／+0.181 ns，遠端到兩 PRE 仍有 −0.547 ns recovery 及一筆 CDC-10。已啟動單換 SID1 的 117 子件整板 post-opt 查詢。[精確子件與 CDC](../results/ps_board_012_38_sid1_guarded_release_native_002/QA.json) · [16 封包與 credit](../results/ps_board_012_38_sid1_guarded_release_joined_001/QA.json) · [整板計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/sid1_raw_release/BOARD_PLAN.json)

### AGC 重播中的取樣差異

正在執行的 027 重播與原版在同一時間、同一週期送出第一個輸入 token。已封存的 `ADC_SSB.tsv` 前 1,024 行，索引、週期、時間及端點旗標逐列相同，I/Q 字逐列有差異。此實際資料差異支持以候選 MAC 重新組出的完整 raw 做 Host 解碼。已在封存原版用新抽取程序重建兩格，與原 MAC raw 相同。候選若有兩格完整輸出，將沿用同一公開 PHY／PTRS、FFT→MAC 逐位元組核對及 CB／TB／JPEG 身分驗收，另存實際 PSS、FFT 與 raw 差異。[當前重播的固定前綴](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/EARLY_ADC_SSB_COMPARISON.json)

### 107 同功能基準的 RXR 合併候選

107 routed46 為整合比較基準，含 28 setup、18 recovery、零 hold／removal／pulse。012 routed38 保存為既有採用與回退參考。實際編譯的 17 份來源和子 DCP 已對帳。108 從 107 改 fence 封包計數，111 從 107 改 fence、session 和 status port 的 payload 驗證，112 從 108 改 producer 私有資料取樣。113 從 107 三方合併 fence，保留 108 在同一退休邊緣的封包計數以維持原 routed `observed_sent`→cookie CE 改善，再加入 111 的 session、transport 和 112 的 producer。其餘 13 份來源 SHA 相同。[四版來源與 DCP 清單](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_combined/LINEAGE.json) · [107 到 113 完整 diff](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_combined/107_to_combined.diff)

113 同一套 RTL 的 24 個 payload 案、10 個計數案，以及實際 session 的 10 個擷取和 8 個排空案均與封存對照一致，含 85,264 次 BRAM 寫入的逐拍見證。工具已正常結束，首輪 Python review 缺少專案模組路徑，後續只讀補驗所有已保存日誌。原生合成讀入同一套來源，實際子 DCP 為 `5b1340e7…`，58 個 BRAM primitives 與嵌入 XDC 保持。實際 AXI、XPM、FIFO 及 serializer 掛載的同批 027 兩格各 97,440 B，與原 Host 輸入逐位元相同，沿用 6／6 CB、2／2 TB CRC 和兩張 JPEG 的原收據。AXI 同拍取消為零 grant、零封包、零排空目標。滿載正常批次 24 個封包，背壓排空 28,707 個 UDP 週期。[逐拍補驗](../results/ps_board_012_113_rxr_combined_xsim_readback_001/QA.json) · [原生合成輸入](../results/ps_board_012_113_rxr_combined_native_001/QA.json) · [同批封包及 AXI](../results/ps_board_012_113_rxr_combined_mount_001/QA.json)

112 保存的 placed DCP 已唯讀補查。64 個 CE 全部由 VCC 驅動，指定 FFT 的 max/min 路徑為 0／0。64 個資料 D 在原板時脈與真實來源下全數計時，最差 setup／hold +2.221／+0.137 ns。99 CE 全來源 max/min 均正，68 個回覆 D 有一個本地計數來源 hold 負裕量。寫址 +0.502／+0.058 ns、寫入 pending +0.110／+0.541 ns、serializer +0.457／−0.094 ns。112 放置資料和 113 的實際 WEA、地址、bank、收回 99 CE／68 D 守門會各自保存。[實際 D 與 CE driver](../results/ps_board_012_112_rxr_write_data_staging_placed_data_readback_001/QA.json) · [112 控制與 serializer](../results/ps_board_012_112_rxr_write_data_staging_placed_001/QA.json)

113 已啟動單換子件的整板 post-opt，使用 107 相同時脈及有效約束。後續放置、繞線沿用 107 使用的 routed donor，先保持策略可歸因。107 的 log 顯示 `RuntimeOptimized` 覆寫命令指定的 `NoTimingRelaxation`，實際 Target WNS 為 donor 的 −3.302 ns。113 完成單次同條件比較後，才依結果決定是否需要另試 directive。[113 整板計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_combined/BOARD_PLAN.json) · [107 實際繞線設定](../results/ps_board_012_107_rxr_reply_bank_draft_routed_001/work/routed_REUSE.rpt)

### SID1 獨立整板分支終態

Vivado 已保存 post-opt DCP 和全板報表，原監督程序的終態收據缺失。以獨立 Python 補驗讀取 117 個實際載入項目、固定報表與保存 DCP，只有 SID1 SHA 改變。全板 setup／recovery 230→232，WNS 同為 −1.095 ns。原本兩個 ADC raw CLR 由本地鏈解除，新增遠端 PRE 的 recovery／removal 仍為 −0.742／−0.625 ns。兩個本地 PRE +3.395／+0.062 ns，本地網最差 +3.431／+0.042 ns。CDC 移除原一筆 CDC-10，新增一筆 CDC-10 和兩筆 CDC-3，critical 仍 26，既有有效 XDC 與固定 UDP、RF、ADC→DAC、TX 守門相同。此分支留在 post-opt。PFS 的四個 recovery／四個 CDC-12 移除仍屬原獨立候選，兩個 PRE 的窄範圍試算維持診斷證據。[SID1 完整保存報表](../results/ps_board_012_38_sid1_guarded_release_board_readback_001/QA.json) · [PFS 原正式繞線](../results/ps_board_012_38_pfs_udp_terminal_routed_001/QA.json) · [兩個 PRE 限定試算](../results/ps_board_012_37_pfs_surviving_pre_scope_trial_001/QA.json)

AGC 候選前端已完成 463,094 個 ADC 週期的原刺激重播，六筆 PSS 與原 027 逐位元相同。兩次 `slot_detected` 在第 207,342／331,118 拍，有效資料的 `slot_finished` 在第 454,902 拍，皆與原版同拍。首筆 SSB 有效資料維持第 207,342 拍，I/Q 已由 `1a55050b 4d2937e4` 變成 `1e87fd15 5ac21e57`。候選的完整 MAC 批次仍待原模擬收尾，局部延遲回授的功能證據不延伸到本次閉環解碼。[前端封閉取樣軌跡與 SHA](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/CLOSED_FRONTEND_FEEDBACK.json)

### 113 post-opt 比較與增量放置

實際 117 個子 DCP 中 116 個 SHA 與 107 相同。全板 setup／recovery 同為 25，WNS／TNS 同為 −1.095／−16.874 ns。三條原 grant 定向 setup 各改善 0.685 ns，候選最差 +2.172 ns，最差定向 hold +0.264 ns。相同目的腳的全來源 setup 最差 +0.128→+0.174 ns，兩個 release D 仍有與原版相同的 pre-place 本地 min 估值 −0.014／−0.006 ns。64 個資料 CE 仍接 VCC，指定 FFT→CE 路徑為零。固定 ADC→DAC、TX、UDP、RF 及 reset 表相同。有效 XDC 的文字差是同一組 39 個 `ASYNC_REG` 的展開格式，時脈與例外無差。三個 CLR 的 CDC-12 代表來源差異與 111 相同，111 的逐腳圖已證明同一 fan-in，113 仍保留正式繞線逐項審查。原 Tcl 附加測量漏載 helper，完整 post-opt DCP 已保存，補驗只重開檔。113 已以 107 的同一 routed49 donor 啟動本輪唯一整板放置。[實際 post-opt 收據](../results/ps_board_012_113_rxr_combined_board_readback_001/QA.json) · [CDC 與有效 XDC 對帳](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_combined/POST_OPT_CDC_XDC_REVIEW.json) · [增量放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_combined/PLACE_PLAN.json)

### AGC 027 閉環終態

原 XSim 的 `run all` 回傳正常，三個驗收 marker、`$finish` 和正常工具退出都已關檔保存。原監督程序的工具終態收據未寫出。從同主機確認原程序群組已退出，對帳 1,514 個輸入 pin，並核對保存的原始 log 及設計輸出後，使用同一次模擬的 MAC 重組兩格。ADC 刺激、時間和順序的回讀 SHA 與 027 完全相同。兩格各 97,440 B，分別有 12,179／12,169 個 64-bit 字與原 raw 不同，第一個字即有差異。兩格分別有 12 個連續 RXR 封包，全部 29 個 Ethernet FCS、FFT→MAC 位元組和封包排空身分均通過。用候選自己的兩格獨立解碼，取得 6／6 CB CRC、2／2 TB CRC、JPEG 影格 1 與 11 逐 byte 相同。刺激時刻、PSS 事件、slot feedback 以及下游資料完整性均獲同次重播證據。接著準備單換 AGC 的原生子 DCP，保留實際輸入與 CFO 前輸出 FF，等待 113 完成整板 APR 再做板級對照。[正常關檔與原始輸入證據](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/REPLAY_CLOSED_EVIDENCE.json) · [同次 raw、Host CRC 與 JPEG](../results/ps_board_012_agc_registered_boundaries_027_decode_001/QA.json)

用同一份通過閉環的 AGC RTL，沿原 Vivado 產生子件流程完成精確 board-link DCP。369 個介面腳及內含 in-context XDC 與原子件逐位元組相同。單換 AGC 的整板計畫已備妥，從原 012 同階段量測 64 個 RFDC 輸入、DSP 到保留的輸出 FF、輸出 FF 到固定 CFO 接點及兩角 STA。113 的唯一整板工作完成後才執行。[原生 board-link 收據](../results/ps_board_012_agc_registered_boundaries_child_001/QA.json) · [AGC 單換整板計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/BOARD_PLAN.json)

113 正式重開 placed DCP 為 22 setup、18 recovery、91 hold、0 removal、0 pulse。107 同階段為 20 setup、18 recovery、64 hold、0 removal、0 pulse。WNS 均 −3.302 ns，TNS −51.836→−51.775 ns，WHS −0.210→−0.189 ns，THS −4.505→−6.022 ns。逐腳 max 保留 38、移除零、新增兩個，均為 `expected_symbol[0]` 到 fence `stopping_reg/D`（−0.026 ns）和 `response_send_reg/D`（−0.007 ns）。Min 保留 20、移除 44、新增 71，皆為同域 hold。候選 88 筆在 ADC、3 筆在 UDP，最差是 bank context→publication 及 held identity→同域 XPM source data，未出現新的跨域首級或 reset min。直接 place 程序的 raw summary 與重開讀回的 min 分配和最差值略有不同，前後比較採相同重開方式。[113 placed 結果與全數差集](../results/ps_board_012_113_rxr_combined_placed_001/QA.json) · [逐腳精確檢查種類](../results/ps_board_012_113_rxr_combined_placed_001/work/candidate.FAILURES.tsv)

三條 grant 定向 setup 從 +0.412／+0.466／+0.480 到 +1.409／+1.455／+1.484 ns，hold 最差 +0.546 ns。相同三腳的全源 setup 最差為 FFT→`capturing_reg/D` −0.032 ns，另兩腳為 +0.013／+0.042 ns。64 個私有資料 D 全通過，最差 +2.221／+0.182 ns，指定 FFT→資料 CE 維持全消除。固定 ADC→DAC 的 2,394 max／2,389 min、TX 各 95 及四條 RXR 握手的 457 資料 max 均正，66 個 BRAM 分流、UDP／RF／reset 與有效 XDC 保留。網表 cells／nets 99.34%／99.69% 匹配，正式放置 cells／nets／pins 99.01%／98.19%／97.43% 實際重用。依上述同功能驗收，以 107 同 donor 與同約束啟動本輪唯一一次全板完整繞線，保留本版 min、raw 資料和有效 CDC／例外審查。[三條定向與全源](../results/ps_board_012_113_rxr_combined_placed_001/work/candidate.PAYLOAD_GRANT.tsv) · [放置實際重用](../results/ps_board_012_113_rxr_combined_placed_001/work/placed_REUSE.rpt) · [完整繞線准入](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_combined/ROUTE_ADMISSION.json)

### 113 與 107 的同功能 routed 比較

兩版使用同一 routed49 donor、117 子 DCP 的相同板級結構與有效 XDC，只有 RXR 的原生子 DCP 改變。113 的 routed DCP SHA-256 為 `e7b7a69d0c568ca1179ed8d59b3a097325f0a01f5f0d7153b13acb637afbf1cf`，278,341／278,341 條可繞網路全通，routing errors 為零。實際用 `RuntimeOptimized` 覆寫命令中的 `NoTimingRelaxation`，donor 目標 WNS −3.302 ns。匹配率 cells／nets 為 99.34%／99.69%，實際 routed 重用 cells／nets／pins 為 99.01%／97.83%／96.49%。[107→113 正式完整結果](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_combined/ROUTED_COMPARISON_107_TO_113.json) · [113 正式收據](../results/ps_board_012_113_rxr_combined_routed_001/RECEIPT.json)

| Routed | Setup | Recovery | Hold | Removal | Pulse | WNS／TNS（ns） | WHS／THS（ns） |
|---|---:|---:|---:|---:|---:|---:|---:|
| 107 | 28 | 18 | 0 | 0 | 0 | −3.302／−51.086 | 0.000／0.000 |
| 113 | 25 | 18 | 0 | 0 | 0 | −3.302／−51.468 | 0.000／0.000 |

全部 max 端點交集為保留 36、移除 10、新增 7。移除三個原 START grant→擷取／兩 bank release、六個 `observed_sent[0]`→reservation cookie CE，以及一個 RFDC→AGC。新增六個 RFDC→AGC 第一 I lane 端點，最差 −0.075 ns，及 `expected_symbol[0]`→bank 1 首字擷取 −0.002 ns。共用路徑與同版時脈已存檔。整板 WNS 仍由 `stream_manager/rx_fifo_restart/write_epoch_ready` 到 UDP `ready_sync[0]` 限制。TNS 雖只有 43 筆仍退步 0.382 ns，18 個保留 recovery 中 PFS 約退 0.309 ns、HPM1 約退 0.064 ns。正式採用與回退參考仍為 012 routed38，113 作完整 RXR 的後續比較版本。[全部負端點的完整路徑](../results/ps_board_012_113_rxr_combined_routed_001/work/FAILURES.rpt) · [逐腳差集](../results/ps_board_012_113_rxr_combined_routed_001/FAILURE_DELTA_routed_107.json)

原 grant 三條定向 setup 在 113 成為 +0.777／+0.955／+0.988 ns，hold +0.723／+0.691／+0.675 ns。相同三腳的全來源 setup +0.014／+0.192／+0.225 ns，最差起點皆為 FFT，hold +0.096／+0.193／+0.176 ns。指定 FFT→64 私有 CE 兩角由 64／64 降至零，實際 64 個 CE 接 VCC，資料 D 最差 +1.610／+0.191 ns。固定 99 CE 和 68 個回覆 D 兩角全部計時且非負。實際 RAMB 的 504 個寫址及 1,200 個資料腳全數兩角計時，最差 +0.828／+0.062 及 +1.155／+0.040 ns。132 個 WEA 腳有路徑，最差 +0.485／+0.192 ns。其餘 24 個無 STA 路徑均在 `WRITE_WIDTH_A=18` 的 `WEA[2]`，實際腳位與配置另存。Serializer 最差 +0.016／+0.057 ns。[三腳定向與全來源](../results/ps_board_012_113_rxr_combined_routed_001/work/routed.PAYLOAD_GRANT.tsv) · [RAMB 配置及實際腳位](../results/ps_board_012_113_rxr_combined_routed_001/QA.json)

固定 ADC→DAC 的 4,783 個兩角配對全部保留，最差 +0.006／+0.123 ns。固定 TX 各 95 筆逐列相同。66 個 BRAM 分流、UDP／RF／reset 固定表保持，兩字 skew 0.791／0.630 ns，RXR 四條握手的 457 資料 max 皆通過。有效 XDC 逐項無差。CDC 六列差異涉及同樣三個 CDC-12 CLR，規則、目的、時脈及 critical 數量維持；實際 routed fan-in 和兩角另作定向唯讀核對。對取消路徑，本版第一段 4,369／2,976 ps、第二段 381／150 ps。在兩個復鐘相位的 12 案都有兩段實際延遲見證，五次最後一字完成後仍拒絕發布，全部零 grant、零封包，沿用同一份已合成的 113 RTL。[固定範圍與 XDC 對帳](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_combined/ROUTED_COMPARISON_107_TO_113.json) · [同版復鐘取消回歸](../results/ps_board_012_113_rxr_combined_routed_cancel_phase_001/QA.json)

### AGC 單換子件的整板 post-opt 終態

只換實際閉環版本的 AGC DCP，117 個實載子件中其餘 116 個 SHA 相同。四個 I/Q lane 共 64 個獨立輸入 FF 和 64 個 CFO 前輸出 FF 都已實際映射，輸出腳由相應的 FF Q 驅動。固定 64 條 RFDC→擷取 setup 最差從 +0.988 改善為 +3.051 ns，min 從 +0.008 為 +0.002 ns。DSP→原輸出 FF 的 64 條 setup／hold 最差 +1.712／+0.268 ns。輸出 FF→CFO 的 6,936 個 setup 及 6,936 個 min 完全逐列相同，最差 +2.137／−0.041 ns，既有 64 個未放置 min 仍在。與曾把輸出 FF 移除的候選不同，本版保有全部原 CFO 起迄關係。[實載 117 子件及兩角收據](../results/ps_board_012_agc_registered_boundaries_board_opt_001/QA.json) · [候選 64 路實際暫存器綁定](../results/ps_board_012_agc_registered_boundaries_board_opt_001/work/candidate/BINDINGS.tsv)

整板 post-opt setup／recovery 皆為 230，WNS／TNS 同為 −1.095／−53.103 ns，pulse 零。全板 pre-place hold 332,446→332,497，WHS 同為 −0.762 ns。ADC→DAC 及 UDP／RF／reset 固定表保持，CDC 逐列無差。有效 XDC 的原 39 行與候選合併一行僅改 `ASYNC_REG` 序列化形式，都作用於同 39 個 cell，時脈及例外無差。此 AGC 版保留並優先做同 donor 的單換放置驗收，確認新 RFDC min 與原 CFO min 在實體階段的結果，再評估併入 113。[XDC 實際目標對帳](../results/ps_board_012_agc_registered_boundaries_board_opt_001/XDC_TARGET_COMPARISON.json) · [閉環獨立 CRC／JPEG](../results/ps_board_012_agc_registered_boundaries_027_decode_001/QA.json)

107→113 的三個 routed CDC-12 CLR 拓撲亦已直接查兩份 DCP，三圖各為 158／188／187 列，全數相同，前後 CDC 代表均出現在兩版。原約束保持。Ordinary／UDP 的 recovery 各退步 0.069 ns，分別至 −0.428／−0.647 ns。這兩條仍為真實待處理的 recovery；PFS 獨立四個 recovery／CDC-12 移除的成果留待後續受控整合。[107／113 routed 真實扇入與雙角](../results/ps_board_012_113_rxr_combined_routed_cdc_001/QA.json)

### AGC 放置的同 donor 對照

原 AGC 與雙暫存邊界候選依序使用同一份 routed `3a347785…` 實體參考、相同的 66 個 BRAM 分流和相同放置指令。兩邊的 post-opt 維持同一整板功能，只替換 AGC 子件。此 donor 屬於原 AGC 可直接對照的 012 功能版本，正式採用版為另存的 012 routed38。兩邊都重開新 placed DCP 再量測 64 條 RFDC、6,936 條 CFO setup／min、固定 ADC→DAC／TX、reset、CDC 與精確違例端點。舊 012 placed 使用不同 donor，仍保留其原結果。此批僅一個整板工作，兩個放置串行執行。[配對放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/MATCHED_PLACE_PLAN.json)

### 113 manager 的實測線路延遲與復鐘證據

針對 `write_epoch_ready` 的 WNS 限制，沿用與 113 link ledger 對上的 manager 原生功能網表，從保存 routed DCP 的展開時序抽取四個同步器的首級和級間 Q→D net 延遲。功能 Unisim 仍負責產生 Q。用八組 slow／fast 組合、兩個 RF 相位、八個短 reset 切點和兩類填充狀態執行 256 案。每案 6.400 ns 的 UDP reset 與原停鐘語意保持。兩端分別需到 write-ready 與 read-ready 才能接受新字和交付輸出。全部案例只接受及實寫三個新字，舊字輸出為零，並取得一個 TLAST、一次完成及對應 side-credit。[實際線路延遲、相位與 256 案](../results/ps_board_012_113_manager_routed_restart_stable_offer_002/QA.json)

第一輪在復鐘切點 3 遇到新格輸出逾時。A/B 觀察顯示兩端 ready 最後恢復，原測台固定 80 個 RF 拍便撤回資料。修正為資料保持到握手後，原逾時案例於第 81 拍接受完成，整組有 64 案超過 80 拍，最慢第 85 拍。首個修正測台的觀察線宣告順序導致編譯退出，已以來源相同的新工作目錄修正。結果涵蓋功能模型和本版實際 net 延遲，CLR 延遲與類比亞穩態仍屬獨立檢查。已啟動單一 `write_epoch_ready`→UDP 首級的記憶體 STA 試算，保留本地級間、其他握手與全部 reset 的有效檢查。[逾時 A/B](../results/ps_board_012_113_manager_routed_restart_diagnostic_001/QA.json) · [原執行紀錄](../results/ps_board_012_113_manager_routed_restart_001/RECEIPT.json)

113 manager 的單一 ready 首級試算採 4.069 ns datapath-only 資料上限，實際 RF MMCM 與 UDP GT 時脈在保存的 routed 報表為 `No Common Clock`。起點為唯一來源 FF、終點為實際兩級同步器的首級 D，首級 Q 只接次級 D，兩級 ASYNC_REG 均在。指定 max −3.302→+3.857 ns，工具只移除同腳跨域 min 的分析，本地級間維持 +5.967／+0.132 ns。其餘 42 個負端點逐腳相同。診斷 WNS／TNS −3.302／−51.468→−3.286／−48.166 ns，下一限制源為同 manager 的 ACK。ADC→DAC、UDP、RF、reset 及其他例外保持。第一份完整報告因舊 helper 硬性要求遠端 min 而中止，第二份只允許經 Vivado 確認為同腳 user-ignored 的這一條。沒有產出改約束的 DCP，正式 XDC 維持原檢查。[單腳試算與逐腳守門](../results/ps_board_012_113_manager_ready_bound_trial_002/QA.json)

另以相同短 reset 與握手測台，只把 ready 首級 Q→D 飛行時間設為試算的 4.069 ns，八組速度配置和兩個相位仍全部 256 案通過，最慢第 86 個送入週期。此為有界模型對預算端點的直接觀測，配合原 113 實測導線延遲的 256 案保留兩者適用範圍。ACK、跨域 reset 及類比亞穩態沒有隨 ready 試算合併資格。[預算端點的獨立 256 案](../results/ps_board_012_113_manager_ready_budget_xsim_001/QA.json)

ACK 是 ready 試算後的下一個負 setup 起點，遠端 max −3.286 ns，本地級間 setup／hold +5.986／+0.113 ns。將 ready 和 ACK 的兩條首級 Q→D 同時設為 4.069 ns，其餘六段沿用實際 113 slow／fast 組合，全部 256 案只交付新格，最慢第 88 個送入週期。相較只改 ready，240 案的接受時間有變，範圍 −2.076 至 +17.658 ns。這是原生功能模型的邊界測量。ACK 的精確有效路徑、例外優先權、保持區間與收斂裕量仍須對實際網表資格化。[ready＋ACK 預算端點](../results/ps_board_012_113_manager_ready_ack_budget_xsim_001/QA.json)

113 routed DCP 的雙端點 STA 試算已完成。兩個來源 FF 與各自 ASYNC_REG 首級 D 一對一，首級 Q 只接各自第二級 D，實際 launch/capture 報告為 `No Common Clock`。只套兩筆 4.069 ns datapath-only，ready／ACK max 由 −3.302／−3.286 變為 +3.857／+3.866 ns。各自遠端 min 為 `user_ignored`，本地級間仍為 +5.967／+0.132 與 +5.986／+0.113 ns。四個同步器共 16 個第一段與級間時序項目，僅這兩個遠端首級的四列改變。其他 41 個負端點、全部 reset 與固定 ADC→DAC／UDP 守門相同。診斷 WNS／TNS 為 −2.650／−44.880 ns，下一限制是 SID1 `latched_fault_reg`→UDP `issue_fault_udp_reg[0]`。Effective XDC 增加上述兩筆，CDC 只有同兩個端點的備註變更。保留唯讀試算及 256 案行為證據，正式約束和 DCP 原樣。[雙端點 STA 收據](../results/ps_board_012_113_manager_ready_ack_bound_trial_001/QA.json)

### AGC 同 donor 放置終態與 113 聯合篩選

同 donor 放置回讀中，64 個 RFDC→AGC setup 由 6 個負腳降至 0，最差 −0.125→+1.901 ns，hold 最差 +0.788→+0.699 ns。CFO 的 6,936 組 setup／min 逐列相同，最差 +0.353／+0.483 ns。64 個 DSP 到原輸出暫存器最差 +1.248／+0.359 ns。固定 ADC→DAC 的 2,394 個 max 和 2,389 個 min 逐列相同，最差 +0.003／+0.084 ns。固定 TX 的每角 95 筆也逐列相同，保留原三個負 setup，最差 −0.066 ns。66 個 BRAM 分流比對、UDP／RF／reset、CDC 與有效 XDC 均相同。[同階段數值與範圍](../results/ps_board_012_agc_registered_boundaries_matched_placed_001/QA.json) · [相同 XDC](../results/ps_board_012_agc_registered_boundaries_matched_placed_001/XDC_DELTA.json)

| 重開的 placed DCP | Setup | Recovery | Hold | Removal | Pulse | WNS／TNS (ns) | WHS／THS (ns) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 012 原 AGC | 25 | 18 | 0 | 0 | 0 | −3.302／−52.435 | 0.000／0.000 |
| 012 新 AGC | 19 | 18 | 1 | 0 | 0 | −3.302／−52.129 | −0.002／−0.002 |

37 個負端點保留，移除的六腳皆為原 RFDC→AGC setup，新增一筆為 `sampled_i_reg[0]/C`→`abs_data_in_I_reg[0]/D`。該筆為同一 4.069 ns ADC 時脈的本地短路徑，hold −0.002 ns、setup +3.645 ns，兩角完整路徑已保存。最差 setup 仍是 manager ready 首級。兩次放置中 `RuntimeOptimized` 都覆寫 `ExtraTimingOpt`，實際採 donor 的 −3.302 ns 目標。新 AGC 的 cell／net 匹配率 99.97%／99.99%，當前重用率 99.96%／99.92%，後者為工具在 placed 階段的重用報表。原 AGC 兩個重用率皆為 100%。[本地 hold 雙角](../results/ps_board_012_agc_registered_boundaries_local_hold_001/QA.json) · [原 AGC 重用報表](../results/ps_board_012_agc_registered_boundaries_matched_placed_001/work/original/placed_REUSE.rpt) · [新 AGC 重用報表](../results/ps_board_012_agc_registered_boundaries_matched_placed_001/work/candidate/placed_REUSE.rpt)

採用原刺激與時間完成的新 AGC 閉環兩格，交給與 113 原生合成相同的 17 份 RXR 來源重播。12,180 字／格逐 byte 相同，正常傳輸和滿載排空各完成 24 個封包，拒絕案例零 grant、零封包。同一 fence 的 AXI 首字同拍取消重用既有原生證據。資料 SHA 對上新 AGC 的獨立 Host CRC／JPEG，範圍為 RXR 中間格重播。臨界路徑收益和數位資料結果支持只將新 AGC 子件併入 113，先做同配方 post-opt 守門，routing 仍待驗，正式採用仍為 012 routed38。[兩格與實際封包交付](../results/ps_board_012_113_rxr_with_registered_agc_grids_mount_001/QA.json) · [113 單換 AGC 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/JOINT_BOARD_PLAN.json)

113＋AGC 已保存 post-opt DCP `b63913c6…`。原執行讀入 117 個子件，其中只換 AGC `852ae77f…`，保留 113 RXR `5b1340e7…`。追加 AGC 報表缺少 `$work` 導致 Tcl 在存檔後退出，原 RXR 報表完整。從同 SHA DCP 唯讀補驗，合成、link 與 opt 均沿用原產物和收據。64 個 RFDC→新取樣 FF 最差 +3.051／+0.002 ns，DSP→保留輸出 FF 最差 +1.712／+0.268 ns。CFO 的 6,936 個 setup 和 min 都存在，最差 +2.137／−0.041 ns，64 個未放置 min 與單換 AGC 的 post-opt 相同。固定 ADC→DAC、TX、UDP、RF、reset、RXR grant／write／通道、CDC 及有效 XDC 皆相同。全板 setup／recovery 維持 25，WNS／TNS −1.095／−16.874 ns。未放置 hold 數增加 51，WHS 同為 −0.762 ns。已通過放置守門並啟動唯一整板增量程序，重用原 113 placed 的 `4e4316e3…` donor 及原指令，以便與原 113 同階段比較。[聯合 post-opt 補驗](../results/ps_board_012_113_with_registered_agc_board_readback_001/QA.json) · [同 donor 聯合放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/JOINT_PLACE_PLAN.json)

113＋AGC 置放 DCP `3df155a2…` 已重開，以原 113 的同 donor、同 `RuntimeOptimized` 及 −3.302 ns donor 目標執行。原 113 為 22 setup、18 recovery、91 hold，聯合版為 20、18、92。兩版 removal／pulse 都為 0，WNS 同為 −3.302 ns，TNS −51.775→−51.969 ns，WHS／THS −0.189／−6.022→−0.192／−7.171 ns。直出 placed 對聯合版報告 77 hold，兩版比較採同口徑重開 DCP 的完整逐腳結果。[同階段放置收據](../results/ps_board_012_113_with_registered_agc_placed_001/QA.json) · [逐腳差集](../results/ps_board_012_113_with_registered_agc_placed_001/FAILURE_DELTA.json)

五個 RFDC→原 AGC setup 退出，64 路新 RFDC 取樣最差 +1.834／+0.704 ns。6,936 組 CFO setup／hold 最差 +0.353／+0.483 ns。估測器在獨立 AGC 放置的負 hold 未出現在本版完整負端點。三個目標 grant 的定向 setup 皆正，兩個 bank release 的全來源 setup +0.013／+0.042→−0.124／−0.110 ns。13 個 LUT 層與不確定度相同，最差起點改由 `expected_symbol[2]` 競爭，估算連線各增 0.132／0.146 ns，skew 各退 0.009 ns。另兩個新負 setup 是同一起點至 capture advance 和 fault latch。新增 53 個 min 負端點都是同域 hold，定向量測另顯示同一個 serializer RAMB 的三個地址腳 min −0.044／−0.024／−0.017 ns。有效 XDC、CDC、66 個 BRAM、固定 TX 與 UDP／RF／reset 相同。ADC→DAC 的 4,783 組仍全正，21 個配對有差異但全域最差 +0.006／+0.123 ns 維持。通過單次完整繞線的入選條件，核對上述實體代價及 AGC 收益。[bank release 完整路徑](../results/ps_board_012_113_with_registered_agc_placed_001/work/WRITE_fft_bank_release_max.rpt) · [繞線入選依據](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/JOINT_ROUTE_ADMISSION.json)

另以保存 027 刺激直接聯合跑新 AGC 與 113 完整 RXR 來源。測台只改一個既有診斷訊號的階層綁定，17 份 RXR 編譯來源與原生合成一致。初輪 Verilog 編譯成功，監督器誤把 `work.rlx` 記為不可變更。轉用該庫時，工具先報 `--mt 1` 不支援，再報跨目錄的 work.glbl 無法還原。改用 `--mt off` 並在同一目錄重建 Verilog、相依 FFT 和 TX VHDL，一併沿用原 027 可更新 library 的清單後，已成功 elaboration 並進入模擬。驗收將核對原 ADC、同批兩格、實際 MAC frame 與原 Host 解碼身分。[聯合 XSim 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/JOINT_027_LIBRARIES_PLAN.json)

本輪同 donor 放置終態與 113 原版逐腳對帳後，於新結果目錄啟動唯一 113＋AGC 增量 route，配置和有效 XDC 延續原 113。聯合 027 模擬持續在同一已 elaborated snapshot 執行。[單次整板 route 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/JOINT_ROUTE_PLAN.json)

### SID1 packet fault 在實測延遲與復鐘下的行為

113 實載的 `packetizer_RT_0` 與 `sid1_udp_aggregate_0` 子 DCP 的 SHA 分別為 `ae843673…` 和 `e10ccc6d…`，與先前獨立 ADC／legacy UDP／PFS MAC reset 測試相同。113 routed 的 ADC→UDP fault 路徑資料延遲為 0.279 ns，其中 Q→D 連線為 0.201 ns。沿用原 packetizer、九份 SID1 RTL 及實際 wrapper，只在 `latched_fault` 的單一同步輸入前注入 0／201／4,069 ps，四種相位及四種獨立 reset 交叉共 48 案。ADC 單獨 reset 時 source fault 可消失，所有案例仍在第 1 個 UDP 復鐘緣看見來源中止、第 2 緣關閉視窗。UDP 單獨 reset 時 source fault 保持，第 14 緣看見同步故障。全部案例零新 UDP／ADC 描述器接受、零完成／payload，協調 reset 可恢復。範圍為功能模型及三個延遲取點。[48 案與實載子件](../results/ps_board_012_113_sid1_fault_flight_001/QA.json)

在同一份保存的 113 routed 增加 SID1 單一 `latched_fault` FF→`issue_fault_udp[0]/D` 的 4.069 ns 上限，與已完成的 ready／ACK 雙端點試算比較。SID1 max −2.650→+3.815 ns，只有該首級的跨域 min 變成 `user_ignored`。其本地級間 +6.167／+0.025 ns、其他 40 個負端點及 ADC→DAC、UDP、本地 RF、reset 的守門逐項保持。有效 XDC 只增一筆，CDC 只改同一 CDC-3 的例外註記。三端點試算 WNS／TNS 為 −2.362／−42.229 ns，剩餘最差由 TX mailbox `command_fault_reg` 到 `peer_sync_reg[0]` 限制，資料 5.210 ns。該取消仍需保有與已在途 XPM request 的相對順序。本次 STA 為記憶體內診斷，保存原 DCP 與正式約束。[三端點試算](../results/ps_board_012_113_sid1_and_manager_fault_bound_trial_001/QA.json)

### 聯合 routed 的 FFT 共用負載

113＋AGC 的五個新 RXR 負 setup 同起於 `expected_symbol[1]`，共用七個實際網段直到 `other_association_error`。其中 `fft_sc_1_sn_1` 扇出 78、代表段 0.347 ns。最差至 producer `faults_reg[1]` 為 −0.186 ns，14 個 LUT 層，3.870 ns 資料延遲含 0.888 ns 邏輯與 2.982 ns 連線。五條路徑在 `publish_window_and_input_fault` 後分成兩支，四條經 producer `source_faults[3]`，另一條經 fence `source_faults[28]`，改單一終點不足以處理共因。[五條完整起迄及共同網段](../results/ps_board_012_113_with_registered_agc_routed_001/FFT_COMMON_ROUTED_PATHS.json)

可驗證的 RTL 方向是先處理 association 在解除生命期時的 `output_active || all_source_sof`。在實際 wrapper，`output_active` 是 tap 的 `active`。只在 `active=0` 時需辨別同拍 SOF，而 SOF 為座標 `(1,1)`，此時 tap 的座標檢查使用 `!first`，與前一拍保存的 `expected_symbol` 無關。候選可計算保留全部非座標 veto 的 inactive SOF 等價項，先以原版逐拍比對 `current_error`、`other_association_error`、`window_pulse`、`paired_source_sof` 和 RXR WEA／完成／同拍 reset，然後量原五腳全來源及 `F_UPSTREAM` 的替代來源。實際 capture／WEA 邊緣與有效約束依原契約。[實際 tap RTL](../results/ps_board_033_fft_window_native_001/RTL/rx72_grid_tap.sv) · [實際 association RTL](../results/ps_board_033_fft_window_native_001/RTL/rx_window_context_admission.sv)

### 113＋AGC routed 終態與復鐘取消

本版 routed DCP `f3548686…` 的 278,412 條可繞網路全通，零 routing errors。同 donor、同約束的原 113 為 25 setup／18 recovery，新版為 19／18；兩版 hold、removal、pulse 都為零，WNS 同為 −3.302 ns，TNS −51.468→−51.435 ns。逐腳保留 32、移除 11、新增 5。移除十個 RFDC setup 及 bank 1 首字，新增皆為上節的 FFT 共用路徑。兩版皆由 `RuntimeOptimized` 採原 donor 的 setup 目標。新版的 cell／net 匹配率為 99.31%／99.68%，實際重用率為 98.98%／97.70%。[正式 routed 收據](../results/ps_board_012_113_with_registered_agc_routed_001/QA.json) · [全部負端點差集](../results/ps_board_012_113_with_registered_agc_routed_001/FAILURE_DELTA_ORIGINAL_TO_CANDIDATE.json)

64 個 RFDC setup／hold 最差 +1.860／+0.695 ns，保留的 6,936 組 CFO 最差 +0.353／+0.483 ns。估測器原短路徑雙角 +3.405／+0.153 ns。原 placed 的兩個 bank release 轉正至 +0.064／+0.073 ns，擷取全來源仍 −0.071 ns；三個 grant 定向 setup +0.868／+1.003／+1.012 ns。原 99 CE、68 個回覆 D 與 64 私有資料 D 雙角皆正。132 個實際 WEA、504 個寫址與 1,200 個資料腳最差 +1.113／+0.260、+0.644／+0.051、+0.577／+0.002 ns。固定 ADC→DAC 的 4,783 組端點全數保持，最差 +0.006／+0.104 ns，min 退 0.019 ns。TX 190 組、66 個 BRAM 分流、UDP 兩字 skew、RF／reset、逐項 CDC 與有效 XDC 均相同。RXR 四通道 457 個資料 max 最差 +1.853 ns，從 +1.982 ns 下降。這版保留為整合比較用，正式採用仍為 012 routed38。[固定端點與兩角](../results/ps_board_012_113_with_registered_agc_routed_001/FIXED_PAIRS.json) · [估測器 min 完整時脈](../results/ps_board_012_113_with_registered_agc_routed_001/work/PAIR_min.rpt)

37 個 routed 負端點中，19 個 setup 包含 ADC 同域 6 個（五個 FFT 與一個 reservation cookie）、UDP→DAC 5 個、UDP→ADC 4 個、DAC→UDP 2 個、UDP→PL0 及 ADC→UDP 各 1 個。18 個 recovery 為 manager 5、SID1 2、HPM1 5、PFS 6，PFS 內含四個 CLR 及兩個 PRE。PFS 合併版的 post-opt 收據與這份 routed 負端點分開保存。[37 個 routed 端點及 clock pairs](../results/ps_board_012_113_with_registered_agc_routed_001/work/FAILURES.tsv)

取消源到 RF stage 0 的 max／min 仍為 4.369／2.976 ns。級間改為 1.098／0.505 ns，已使用兩段本版實測延遲重跑同一 12 案。所有案例都有兩段延遲的觀測見證，五案寫到 LAST 仍拒絕發布，全部零 grant、零封包。聯合 027 在同一原刺激的程序中繼續，已見 PREPARE、START、首次 FFT token 與 TX MAC offer，兩格終態待收。[本版取消收據](../results/ps_board_012_113_with_registered_agc_routed_cancel_phase_001/QA.json)

### FFT 閒置 SOF 判斷候選

以 113＋AGC 實載 FFT 子件 `c6d75567…` 的八份來源為基準。候選在 `rx72_grid_tap` 將原座標錯誤與其他否決條件分開，只把閒置 tap 所需的首字判斷接到 association 的 `other_association_error`。活躍中的座標比對、原 event fire、sticky fault、lifecycle 診斷與接受邊緣沿用原邏輯，外部埠與時序約束相同。用保存的新 AGC 兩格和既有 reset、timeout、四態資料，比較 14 個輸出及內部控制共 165,496 次。另覆蓋 32,768 個閒置 SOF 二值狀態及 256 個含 X/Z 取樣。兩格共 24,360 字，token、SOF、TLAST 與原 fault 位都相符。[三檔候選 diff](../results/rx_time_tx_bram_preparation_001/BOARD_113_FFT_INACTIVE_SOF_001/CANDIDATE.diff) · [原生來源逐拍與 OOC](../results/ps_board_113_fft_inactive_sof_ooc_001/QA.json)

獨立 opt 下，expected-symbol 至最終 LUT `I5` 的 max/min 弧消失；`I4` 的 max 裕量為 +2.275→+2.257 ns，成為 `source_faults[28]` 的限制。全來源 max 裕量由 +2.168→+2.257 ns；`paired_source_sof` 全來源 min 由 +0.124→+0.035 ns，仍需用整板階段守門。四個正常或取消情境及兩個同拍 reset／SOF 情境各用實際 17 份 113 RXR 來源成對驗證。73,080 筆寫入的接受週期、分段、地址與資料逐筆相同。兩個完整兩格案例各 24 封包、背壓與排空一致；同拍 reset 的兩個情境均無寫入或發布。掛載使用保存的 metadata 測台，時序為實際 FFT event。[BRAM 寫入與封包逐拍回歸](../results/ps_board_113_fft_inactive_sof_mounted_001/QA.json)

原 module-reference 配方已重建 FFT 子 DCP，實際八份編譯來源的五份未改檔與原生基準 SHA 相同，嵌入的 `in_context.xdc` 逐 byte 相同。已進入 113＋AGC 的單換 FFT 子件 post-opt，使用保存的同階段 DCP 回讀原五個目標的 I5、I4、定向／全來源 max/min，並比較固定 ADC→DAC、CFO、RXR 和 CDC/XDC。[原生子件](../results/ps_board_113_fft_inactive_sof_native_001/QA.json) · [整板比較計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_FFT_INACTIVE_SOF_001/BOARD_PLAN.json)

整板 post-opt 已終收。117 個實載子件中只有 FFT SHA 改變。五個原 routed 目標經 I5 的 max/min 各從 5 變成 0，`expected_symbol` 定向 setup 各改善 0.140 ns。全來源則全部改由 ADC `b4_countOFDM_reg[1]` 限制，各退 0.069 ns，最差 +0.174→+0.105 ns。六個寫入控制腳的 FFT 定向 setup 改善 0.134 ns，全來源 setup 各退 0.069 ns，min 不變。原 grant 定向雙角同值。全板 25 setup／recovery、WNS／TNS −1.095／−16.874 ns、零 pulse 均維持，未放置 hold／removal 333,559→333,558。ADC→DAC、TX、AGC／CFO、UDP／RF／reset 及 RXR 四個握手固定表保持，CDC 逐項相同。有效 XDC 的 39 個 `ASYNC_REG` 目標已對帳相同，其他差異是工具重寫 waiver 時戳。此候選停在 post-opt。後續 RXR 修改須同時量測 OFDM counter、本地 reset、FFT 座標及原有保持路徑的全來源結果。[同階段兩角和子 DCP](../results/ps_board_113_fft_inactive_sof_board_opt_001/QA.json) · [放置決策與完整範圍](../results/ps_board_113_fft_inactive_sof_board_opt_001/PLACEMENT_GATE.json)

正在執行的 113＋AGC 聯合 027 已從同一次 XGMII 擷取到第一格。12 個連續 RXR 封包重組為 97,440 bytes，SHA-256 `89ffb17e…` 與先前完成 Host 解碼的新 AGC 同格相同。保存的 MAC 前綴共有 15 個完整 Ethernet frame，FCS 皆正確。第二格和模擬器完整終態以原程序收據為準。[第一格完整封包與封存前綴](../results/rx_time_tx_bram_preparation_001/BOARD_012_AGC_REGISTERED_BOUNDARIES_001/JOINT_027_GRID1_PREFIX.json)

113＋AGC 聯合 027 的原程序已正常退出，8／8 個步驟有終態。463,094 個保存 ADC 週期、六筆 PSS／CFO 事件、SSB 與 FFT trace 均逐位元等於先前完成閉環的 AGC 版。24 個 RXR 封包、29 個 Ethernet FCS 通過，兩份新產出的 MAC raw 各 97,440 bytes，SHA-256 `89ffb17e…`／`44586b7f…` 對上原 Host 解碼輸入，可沿用 6／6 CB、2／2 TB CRC 及 JPEG 影格 1、11 的逐位元結果。STOP 等候在第 587,579 個 MAC 週期，最後 RXR TERM 於 589,463，STOP bank 在 589,868 凍結，三個封包計數同為 24。這批使用 113＋AGC 的實編 RXR 與 AGC，PFS 沿用當時聯合 027 的模擬來源。[聯合 027 正式收據](../results/ps_board_012_113_with_registered_agc_027_006/RECEIPT.json) · [ADC、MAC 與 STOP 細節](../results/ps_board_012_113_with_registered_agc_027_006/RX_QA.json) · [與 Host 輸入身分對應](../results/ps_board_012_113_with_registered_agc_027_006/QA.json)

### 113＋AGC 上的 PFS 單子件比較

獨立 PFS 候選所替換的原 PFS DCP `5333c76a…` 與 113＋AGC 實載相同。獨立候選 `a2fcfb40…` 已在 012 消除四個原 CLR recovery 與四個 critical CDC-12。原 AGC 與 RXR 是兩套板級來源唯一不同的其他子件。現以 113＋AGC 為基線，只替換 PFS，保留 FFT 原版。已啟動本輪接續的唯一整板 post-opt。比較需核對舊四個 CLR 的結構、受計時及例外路徑皆消失，保留兩個 PRE 原窄範圍與真正 removal、CTRL recovery、UDP release 和本地級間，並核對 RXR／AGC／CFO 與固定資料、CDC、有效 XDC。PFS 的實體收益仍須在合併版後續階段量測。[合併比較計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/BOARD_PLAN.json) · [獨立 PFS routed 證據](../results/ps_board_012_38_pfs_udp_terminal_routed_001/QA.json)

整板 post-opt 已終收，117 個子件只換 PFS，保存 DCP `d8addf12…`。舊 RF owner 至四個 CLR 的結構、兩角 STA 與例外路徑皆為零。既有 RF Q 下降例外縮到兩個仍相連 PRE，實際 removal 維持 +0.129／+0.037 ns，CTRL→startup PRE recovery 仍 −0.113 ns。真實 UDP release 為 +5.699／+0.076 ns。兩組本地級間名目 hold 仍 −0.055 ns，為合併版放置後必查項。原 RXR grant／write／四個握手、固定 ADC→DAC／TX／UDP／RF 守門均相同，AGC 與 CFO 兩角保留。25 setup／recovery 與 WNS −1.095 ns 維持，TNS −16.874→−16.684 ns，未放置 hold／removal 333,559→333,556，pulse 零。有效 XDC 只有舊六腳命令收窄為兩腳及相同 `ASYNC_REG` 序列化差異。CDC 2,329→2,325，critical 26→22。四筆原 PFS CLR CDC-12 消失，另有同一個 DAC CLR 的 CDC-12 代表由 sticky bit 3 換為 4。以保存的兩份 post-opt 只讀這一腳的實際扇入及雙角，再判斷合併版放置範圍。[正式同階段收據](../results/ps_board_113_agc_pfs_udp_terminal_board_opt_001/QA.json) · [逐項 CDC](../results/ps_board_113_agc_pfs_udp_terminal_board_opt_001/CDC_DELTA.json) · [DAC CLR 唯讀計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/CDC_PLAN.json)

DAC CLR 唯讀結果顯示同一組 24 個 STA 起點，bit 3／4 都在兩版扇入內。實際映射 187→192 列，直接組合 LUT 14→15。由相同 26 個 Q／PS 輸出以映射後 INIT 核算全部 67,108,864 組二值狀態，CLR 布林值無差。最差 max 資料估值 1.733→1.543 ns，min 0.341→0.397 ns，min 起點也改變。這份報告沒有對該例外路徑提供 setup／hold 裕量。合併候選保留供同 donor 放置比較，須量測新局部 hold、PRE 真實解除、停鐘脈寬與取消順序。[兩份實際扇入和兩角](../results/ps_board_113_agc_pfs_udp_terminal_cdc_readback_001/QA.json) · [DAC CLR 完整二值比較](../results/ps_board_113_agc_pfs_udp_terminal_cdc_readback_001/DAC_CLR_LOGIC_COMPARISON.json)

已啟動 PFS 合併版的配對放置，沿用 113＋AGC 的 `4e4316e3…` routed donor、66 個 BRAM 分流及原放置指令。放置後以保存的兩份同階段 DCP 查兩個 PRE 的 CTRL 定向及全來源兩角、兩個 DAC CLR、UDP 級間、全板 pulse 及固定路徑。獨立 PFS 14 個停鐘／歸因案例與掛載 027 都綁到同一個新 PFS 子件。原 113＋AGC 聯合 027 的 PFS wrapper 較早，實際板級的 UDP reset 同時供給 MAC、TX 控制、AXM、HPM1 與 SID1。因此另在新目錄以七份實際編譯來源更換 PFS wrapper 與邏輯，保留原保存 ADC、AGC、RXR、其他聯測資料及計時，執行同一個完整數位 027。[配對放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/PLACE_PLAN.json) · [PFS 輸出綁定與既有證據](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/REPLAY_SCOPE.json) · [實際新 PFS 聯測計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/REPLAY_PLAN.json)

同 donor 放置已正式回讀，DCP `e28e7af7…`。原 113＋AGC 到 PFS 單換的 setup／recovery／hold 為 20／18／92→98／14／75，兩版 removal／pulse 均零。WNS 均 −3.302 ns，TNS −51.969→−55.061 ns，WHS／THS −0.192／−7.171→−0.172／−5.915 ns。移除原四個 PFS recovery，原 20 個 setup 皆保留。新增 78 筆全部從 ADC 同域 `expected_symbol[2]` 出發，集中在 reservation cookie 43、首序號 22、回覆字 D 10、其他控制 D 3。代表 cookie[10] CE 起訖與 13 層邏輯相同，估算資料延遲 3.443→3.727 ns，setup +0.096→−0.188 ns。固定 99 CE 的全來源負 setup 0→18。66 個 BRAM 分流、4,783 個 ADC→DAC、固定 TX 190 組與 CFO 6,936 組雙角仍全部通過。[正式同階段收據](../results/ps_board_113_agc_pfs_udp_terminal_placed_001/QA.json) · [完整端點差集及放置決定](../results/ps_board_113_agc_pfs_udp_terminal_placed_001/ROUTE_DISPOSITION.json)

兩組 UDP 本地級間 setup／hold 各為 +6.045／+0.086 及 +6.077／+0.071 ns，兩個真正 UDP release 腳 recovery／removal 為 +5.019／+0.479 ns。CTRL→startup PRE recovery／removal −1.122／+0.877→−0.317／+0.493 ns，CTRL→request PRE 維持 −0.174／+0.411 ns。兩個 DAC CLR 的例外路徑只有資料估算值，異步脈寬仍須使用本版 routed SDF 與停止順序驗證。Critical CDC 26→22，另有既知 DAC CLR 代表起點 bit 3→4。有效 XDC 差異只有已斷開四腳從原 RF 下降 setup 例外退出。原 `RuntimeOptimized` 保持，網表匹配 cells／nets 99.30%／99.68%，實際 placed 重用 cells／nets／pins 99.02%／98.12%／98.21%。此版停在放置，已用同一 PFS post-opt DCP 和同指令改用直接前版 113＋AGC routed `f3548686…` 作單變量 donor 比較。[實際重用](../results/ps_board_113_agc_pfs_udp_terminal_placed_001/work/placed_REUSE.rpt) · [直接 donor 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/DIRECT_DONOR_PLACE_PLAN.json)

直接 donor 002 完整 placed 回讀 `a5f436dc…`，19 setup、14 recovery、零 hold／removal／pulse，WNS／TNS −3.302／−48.579 ns。001 新增的 78 個 ADC setup 全數退出，99 固定 CE 及 140 個回覆／控制量測均無負 setup。相對較早的 113＋AGC placed，另有一個 bank 首字 −0.021 ns，已逐腳確認是直接 routed donor 原有同路徑。4,783 筆 ADC→DAC 目的端點與時脈完全一致，其中 350 筆 min 的競爭起點與較早 placed 不同，002 全表逐位元等同直接 routed donor，最差 +0.006／+0.104 ns。66 個 BRAM 分流、固定 TX 190 筆、64 RFDC 與 6,936 CFO 關係保持通過。放置實際重用 cells／nets／pins 99.99%／99.96%／99.98%。[直接 donor 正式 placed](../results/ps_board_113_agc_pfs_udp_terminal_placed_002/QA.json) · [端點與 donor 實際對帳](../results/ps_board_113_agc_pfs_udp_terminal_placed_002/DIRECT_DONOR_ROUTE_EVIDENCE.json)

002 保留四個 CLR recovery 的移除與 critical CDC 26→22，兩組級間 hold +0.086／+0.071 ns。CTRL 至兩個 PRE 的 recovery／removal 為 −0.389／+0.520 與 −0.297／+0.476 ns，原精確 XDC 保留其他適用檢查。002 為 PFS route 候選，等待同版 027 完整關檔。該重播已從同次 MAC 取得第一個 97,440 bytes 的格，12 個 UDP 封包、順序與 FCS 均吻合，raw 等同原 Host 解碼輸入。[第一格 MAC 證據](../results/ps_board_113_agc_pfs_udp_terminal_027_001/FIRST_MAC_GRID_PREFIX.json)

實編新 PFS 的 027 已正常結束，463,094 拍 ADC 回讀以及 PSS、SSB、FFT、RXR status 全部對上原 113＋AGC。兩格各 97,440 bytes、24 個 RXR 封包與 29 個 Ethernet FCS 均確認，兩格逐位元對上先前實際 Host 解碼的 6／6 CB、2／2 TB CRC 與 JPEG。STOP 排空凍結計數為 24／24／24，PFS 到 STOP 後保持健康。原彙整以路徑判定 17 份 RXR 來源，只有共用 `legacy_domain_reset_release.sv` 透過 byte 相同的 PFS 路徑編譯。以保存的日誌、編譯 argv、SHA 與兩個 raw 只做 Python 補驗。002 的整板 placed 與這份終態相符，已用保存的 `a5f436dc…` 啟動一次正式 route，維持實際同 donor 指令，保留實繞 PRE／CLR、兩角脈寬、固定 guard、CDC 和 RXR 取消延遲。[同版 027 補驗](../results/ps_board_113_agc_pfs_udp_terminal_027_readback_001/QA.json) · [電路與功能入選證據](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/ROUTE_ADMISSION.json) · [單次 route 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/ROUTE_PLAN.json)

### RXR reservation 私有槽

放置 001 的新增 78 個 setup 中，有 65 個落在 reservation cookie 或首序號的 CE。候選在 PREPARE pending 期間先寫入非現用槽，原有完整成功裁決在同一個 RF 邊緣只切換一個有效槽位元。拒絕回覆與後續命令仍讀上一次提交的身分。原 113 的擷取、排空、payload 與計數回歸一致。直接對照原 113 的 29 案包含重複 PREPARE、晚到 source fault、碰撞、peer fault 與 AXIS reset，同拍提交、回覆資料及保存身分逐拍一致。碰撞錯誤以同拍回覆記錄，孤立 transport delivery 不置 sticky 位。首輪 Python 彙整誤讀末態，已用原關檔日誌補驗。[雙槽候選 diff](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_reservation_slots/CANDIDATE.diff) · [XSim 終態補驗](../results/ps_board_113_rxr_reservation_slots_xsim_readback_001/QA.json)

17 個實際原生編譯來源只換 fence，嵌入 XDC 與 BRAM 映射相同。LUT 6,680→6,752、暫存器 15,227→15,356。名目 RF／UDP 時脈下，`source_faults` 到原 128 個 reservation CE 的 max/min 各 128 筆皆退出。新 256 個私有 CE 的全來源 setup／hold 由 +1.724／+0.290 變為 +3.025／+0.243 ns，提交位元為 +1.747／+0.117 ns。79 個其餘固定 CE、68 個回覆 D、7 個控制 D 均完整回讀且兩角為正，回覆 D 全來源最差 setup 由 +1.993 變為 +1.970 ns。追加查詢原先包含兩個已取代的舊首序號 CE，補讀時沿用已關閉的原 reservation 雙角資料，只查仍存在的 guard。此候選目前為子件證據，與 PFS donor 比較各自保留。[原生來源與映射](../results/ps_board_113_rxr_reservation_slots_native_001/QA.json) · [兩角與固定 guard](../results/ps_board_113_rxr_reservation_slots_nominal_readback_001/QA.json)

將新 fence 以實際原生來源掛載到原 AXI／XPM FIFO／serializer fixture，餵入先前 AGC 閉環回收的兩格。正常及既有排空各交付 24 個封包，資料逐位元對上先前實際 Host 解碼。新跑的合法 AXI 同拍取消保留零 grant、零封包及零排空目標。這份證據涵蓋 RXR 子件，PFS 直接 donor 比較照原網表續行。候選保留待比較整板實際來源及新槽位元後續扇出。[實編掛載與同拍取消](../results/ps_board_113_rxr_reservation_slots_agc_mount_001/QA.json)

PFS 放置 002 已終收，等待同版 027 期間，以保存的 113＋AGC＋PFS post-opt 來源作唯一整板量測，只替換 RXR 子 DCP。候選及原 checkpoint 在同一階段量測實際 FFT `expected_symbol`、OFDM counter、本地 peripheral reset 與全來源的 reservation CE／D、三個控制 D 及提交位元，並保留原固定資料及 XDC／CDC 量測。[整板單換計畫](../results/rx_time_tx_bram_preparation_001/BOARD_012_TX_BRAM_REGISTERED_READ_001/rxr_reservation_slots/BOARD_PLAN.json)

單換 RXR 的整板 post-opt 已終收，117 個實載子件中其餘 116 個 SHA 相同。FFT `expected_symbol`、OFDM counter 與本地 peripheral reset 至 reservation CE 的定向 max／min，由各 128／128 變為零。新 256 個私有 CE 的全來源最差 setup／hold +2.864／+0.104 ns，原 128 個為 +0.335／+0.151 ns。三個固定控制 D 的全來源 setup +0.342→+0.388 ns，min 仍 −0.067 ns。提交位元本身 +0.370／−0.022 ns。64 個私有資料、四條 RXR 握手、固定 ADC→DAC／TX／UDP／RF、有效 XDC 與逐項 CDC 保持。全板 25 setup／recovery 與 WNS／TNS −1.095／−16.684 ns 相同，尚未放置的 hold／removal 333,556→333,685。保留候選，待 PFS 原 RXR 版完成實繞後再用相同實體參考衡量新槽的 CE、D 與提交 hold。[正式板級收據與三組定向](../results/ps_board_113_agc_pfs_rxr_reservation_slots_opt_001/QA.json)

### PFS 合併版的增量繞線恢復

Vivado 2022.2 用 `RuntimeOptimized` 讀取直接 donor 的 placed 002，實際路由目標 WNS 為 donor 的 −3.302 ns。初始路由共有 278,305 完全、56 部分和 33 未重用網路。Phase 5 在 `HARTIncrLockMgr::setReuseCostOnHoldDetourNodes` 發生 signal 11，監督程序已收取終態，沒有產生 routed DCP。前一版 `113＋AGC` 的完整 routed 結果仍作同功能資料路徑的實體比較，工程採用與回退仍指向 012 routed38。[首輪終態](../results/ps_board_113_agc_pfs_udp_terminal_routed_001/RECEIPT.json) · [崩潰堆疊](../results/ps_board_113_agc_pfs_udp_terminal_routed_001/work/hs_err_pid2439115.log)

恢復流程從已保存且完成 66 腳分流的 `BRAM_MATCHED.dcp` 起步，沿用 `f3548686…` donor、117 子件、有效 XDC 和原 place／route 指令。單一策略變更為讀取增量參考時指定 `TimingClosure`。恢復後須對帳實際指令、固定資料路徑、原四個 PFS CLR、兩個 PRE 與本地解除、CDC、兩角 SDF 及兩段取消延遲。實際延遲改變才重跑有界復鐘取消。[恢復計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/ROUTE_TIMING_CLOSURE_PLAN.json) · [Vivado 2022.2 增量指令](https://docs.amd.com/r/2022.2-English/ug904-vivado-implementation/Incremental-Directives)

恢復版完成完整繞線，278,412／278,412 網路全通，routing errors 為零。實際 `TimingClosure` 將繞線指令映到 `Explore`、目標 0 ns。Routed DCP 為 `156d240e775d015c63e6c3bd1c472272fe24394f43d07ce32da8c666a01a6827`。匹配率 cells／nets 皆為 99.99%，實際重用為 99.84% cells、98.76% nets、95.67% pins。[完整繞線報表](../results/ps_board_113_agc_pfs_udp_terminal_routed_002/work/ROUTE.rpt) · [實際增量重用](../results/ps_board_113_agc_pfs_udp_terminal_routed_002/work/routed_REUSE.rpt)

| Routed | Setup | Recovery | Hold | Removal | Pulse | WNS／TNS（ns） | WHS／THS（ns） |
|---|---:|---:|---:|---:|---:|---:|---:|
| 113＋AGC | 19 | 18 | 0 | 0 | 0 | −3.302／−51.435 | 0.000／0.000 |
| 113＋AGC＋PFS，TimingClosure | 14 | 14 | 0 | 0 | 0 | −2.957／−47.214 | 0.000／0.000 |

同一 STA 口徑的負端點保留 28、移除 9、新增 0。五個退出的 setup 為 FFT→RXR 擷取、fault 及 stopping。ADC 同域剩 `expected_symbol[0]`→`producer/faults_reg[1]/D` 為 −0.062 ns，14 層的資料延遲為 3.748 ns，其中連線 2.799 ns。四個退出的 recovery 為 PFS 原 CLR。最差 setup 仍是 manager `write_epoch_ready`→UDP 首級 D（−2.957 ns），其次為 manager ACK→UDP 首級 D（−2.951 ns）。Ready 路徑資料延遲為 0.237 ns，主要限制是 −2.604 ns clock skew 和 0.003 ns 跨時脈邊緣要求。相較直接比較版，PFS 子件與增量指令均有變動，因此五個 RXR 改善只能歸於此版實體結果。66 腳 BRAM 分流與固定 4,783 個 ADC→DAC、190 個 TX 及十個 RF max/min 路徑逐列相同。Critical CDC 26→22，移除四筆原 PFS CDC-12。同一 DAC CLR 的代表由 sticky bit 3 換成 4。[正式 STA](../results/ps_board_113_agc_pfs_udp_terminal_routed_002/work/TIMING.rpt) · [逐腳與實際時脈](../results/ps_board_113_agc_pfs_udp_terminal_routed_002/work/FAILURES.tsv)

回讀實際 AGC 輸入及保留的 CFO 前輸出，各 64 腳。RFDC 最差 setup／hold +1.860／+0.695 ns，6,936 組固定 CFO 最差 +0.353／+0.483 ns。RXR 六個寫入控制腳的全來源最差 +0.152／+0.162 ns，64 個私有資料 D 為 +2.221／+0.216 ns，指定 FFT→私有 CE 仍為零。132 WEA、504 寫址、1,200 資料腳均通過，WEA 的 setup 由 +1.113 降至 +0.927 ns，資料腳最差 hold 為 +0.002 ns。[正式聯合 QA](../results/ps_board_113_agc_pfs_udp_terminal_routed_002/QA.json) · [固定路徑差異](../results/ps_board_113_agc_pfs_udp_terminal_routed_002/FIXED_PAIRS.json)

兩字 payload 仍有 64 個 19.200 ns datapath-only max 檢查，IP／gateway 最差 +17.784／+18.569 ns。IP skew 0.791→1.475 ns，gateway 仍 0.630 ns，均在各自 19.200 ns 預算內。現有 req／ack 級間最差 setup／hold +5.970／+0.068 ns；原目的端三同步級及取樣邊緣不變。四個 RXR 通道共 457 個資料 max 最差 +1.853 ns。取消路徑兩段的定位、時脈對與資料延遲保持，為 4.369／2.976、1.098／0.505 ns，沿用原 12 案。首段 STA hold +0.183→+0.064 ns，資料延遲不變，屬時脈到達／偏斜差異。[UDP 實測 skew](../results/ps_board_113_agc_pfs_udp_terminal_routed_002/work/skew_ip.rpt) · [取消重用收據](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/CANCEL_COMPARISON.json)

四個原 PFS CLR 的 RF owner 結構、計時與例外弧均為零。有效 XDC 唯一變更是原六腳 RF owner 下降 setup 例外縮為仍相連的兩個 PRE。UDP 本地級間最差 +6.045／+0.071 ns，真實解除 +4.865／+0.556 ns。兩個 CTRL→PRE recovery 為 −0.307／−0.332 ns，保有同來源 removal +0.488／+0.495 ns。新 PFS 兩角 SDF 對 11 個已鎖存來源及四個 CLR 暫存器共量測 88 條條件性傳播。最慢上界 2.5152 ns，PRE 驅動端最長足夠高脈寬 0.4788 ns。兩個仍負的 CTRL→PRE 邊緣由最新 routed DCP 作唯讀來源與約束核對。[局部解除與 PRE](../results/ps_board_113_agc_pfs_udp_terminal_routed_002/work/candidate.PFS_PATHS.tsv) · [實繞 SDF 傳播與脈寬](../results/ps_board_113_agc_pfs_udp_terminal_routed_002/STOP_FLIGHT_COMPARISON.json)

新 routed 的 25 個來源、400 條邊緣列已清點。實際 CTRL 來源是 INIT0 FDRE，R 接地、CE 接高，鎖成 1 後 D 保持 1。兩個 INIT0 FDPE 仍由 `clk_pl_1` 的 8 ns 時脈取樣，CE 接高、D 回授 Q。唯讀試算只改 CTRL Q 下降到這兩個 PRE 下降的兩筆 recovery，另外 398 列及全部 CDC 不變。全板試算為 14 setup、12 recovery，TNS −46.576 ns。其餘真實本地 recovery 為 +5.724／+6.188 ns，兩個 CTRL removal 仍受檢。保存的正式 routed 結果維持 14＋14。此結果支持提交精確兩腳約束供正式審查。[同版映射與唯讀試算](../results/ps_board_113_agc_pfs_udp_terminal_pre_scope_001/QA.json)

108 的同拍計數、111 的完整 payload verdict 和 112 的私有 staging 隨 113 保留。AGC 與 PFS 已進同一實體及 027 功能版本。獨立 RXR 私有 reservation 槽續留 post-opt 證據，最新唯一 ADC 同域負端點在 producer fault。HPM1 暖重置及 SID1 release 的獨立實驗待整合。用 `156d240e…` 作後續實體比較，正式採用與回退仍為 012 routed38。下一輪先按本版 `No Common Clock` 的 manager ready／ACK 和既有 4.069 ns 交付契約驗證兩個首級的精確 max/min 與下游級間行為。[有界 ready／ACK 功能證據](../results/ps_board_012_113_manager_ready_ack_budget_xsim_001/QA.json)

### 最新 routed 的 manager ready／ACK 約束覆核

現版實際 manager 子 DCP 與既有功能測台同為 `982ec6c5…`。兩版的四個同步器共八段，逐項核對了同名實際 Q／D 與兩角延遲。Ready 首級為 63／158 ps，ACK 首級為 57／149 ps，其餘六段也逐項相同。兩端實際為 4.069 ns RF MMCM 與 6.400 ns UDP GT，Vivado 判定 `No Common Clock`。同一原生功能模型的 256 案保持有效，涵蓋兩個首級同時取 4.069 ns 的有界復鐘測試。[已保存的功能與實體弧對應](../results/ps_board_113_agc_pfs_manager_ready_ack_scope_readback_001/QA.json)

唯讀試算只在兩個實際 launch FF 到各自的首級 D 加 `set_max_delay 4.069 -datapath_only`。兩個首級 Q 的唯一下游均為其 `ASYNC_REG` 次級 D。Ready／ACK max 分別由 −2.957／−2.951 變為 +3.857／+3.866 ns。本地級間 setup／hold 保持 +5.967／+0.132 及 +5.986／+0.113 ns。全板由 14 setup、14 recovery 試算為 12 setup、14 recovery，WNS／TNS 為 −2.650／−41.306 ns，其餘 26 個負端點逐列相同。兩條首級跨域 min 按設定轉為 `user_ignored`，全板 hold 受計時端點僅減二，原有零 hold／removal／pulse 保持。首輪 Python 把所有 hold 端點數要求相同，已用正常完成的 Vivado 報表補驗，保留第一次收據。[補驗收據](../results/ps_board_113_agc_pfs_manager_ready_ack_scope_readback_001/RECEIPT.json) · [AMD 2022.2 約束說明](https://docs.amd.com/r/2022.2-English/ug949-vivado-design-methodology/Constraints-on-Individual-CDC-Paths)

四條已逐項核對的約束已封存為一份 XDC，在新目錄載入同一 routed DCP 的副本，再開啟新保存的候選檔驗證約束持久化、四個指定負端點、BRAM 分流、固定資料路徑與有效 CDC。候選若完成，保留作收斂工作用比較。[四條約束封存](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/qualified_constraints.xdc)

候選 `c0256c46…` 已成功重開，Vivado 的 PlaceDB `bf3f2b2c`、ShapeSum `d45823ae` 和 RouteDB `92d0c31d` 與來源 `156d240e…` 一致。278,412 網全通，66 個 BRAM 分流、4,783 個 ADC→DAC、190 個 TX、UDP 與 RF 固定表逐列相同。有效 XDC 正好新增四條，沒有路徑切段警告。CDC 仍為 2,325 筆及 22 筆 critical，逐項差異限於 ready／ACK 的兩筆 CDC-3 約束註記。400 列 PFS 邊緣與原獨立試算一致，真實 removal 仍受檢。Python 首輪把 JSON 的 list 與 XDC parser 的 tuple 直接比較。已用正常完成的同一批報表將型別統一後補驗。[候選終態](../results/ps_board_113_agc_pfs_qualified_constraints_readback_001/QA.json) · [原 Vivado 收據](../results/ps_board_113_agc_pfs_qualified_constraints_001/RECEIPT.json)

同一版設計的原 routed 為 14 setup、14 recovery，帶四條約束的回讀為 **12 setup、12 recovery**。WNS／TNS −2.957／−47.214→−2.650／−40.668 ns，WHS／THS 保持 0.000／0.000 ns，hold、removal、pulse 違例均為零。只有驗證過的四個負端點退出，其餘 24 個逐列一致。新增兩條 datapath-only 只改兩個異步首級的 min 範圍，當地級間不變。候選供後續離線收斂使用，正式採用與回退仍為 `012 routed38`。[整板 STA](../results/ps_board_113_agc_pfs_qualified_constraints_001/work/TIMING.rpt) · [其餘負端點](../results/ps_board_113_agc_pfs_qualified_constraints_001/work/FAILURES.tsv)

候選 WNS 改由 SID1 `latched_fault`→`issue_fault_udp[0]/D` 限制。原生 packetizer 與 SID1 子 DCP 分別仍為 `ae843673…` 與 `e10ccc6d…`，實繞 max 資料 0.279 ns、Q→D 連線 0.201 ns，與原 48 案對上。下一步以候選 DCP 核對唯一下游與實際級間 min，以及現版 PFS 的重置邊界。TX 次差 `command_fault` 的實際資料 5.210 ns 需與在途 request 的順序一併處理。剩餘 recovery 分屬 manager 5、SID1 2、HPM1 5。[SID1 原 48 案](../results/ps_board_012_113_sid1_fault_flight_001/QA.json)

### 現版 PFS 與 SID1 fault 首級

以 `c0256c46…` 回讀，PFS 的 `run_udp_resetn` 和 SID1 `mac_udp_resetn` 共用唯一 `udp_release/release_pipe_reg[1]/Q` 驅動。SID1 兩個 `issue_fault_udp` 均為 INIT0 FDRE，同在 6.400 ns UDP 時脈、CE 接高、R 共用本地重置，首級 Q 只接第二級 D。ADC 來源時脈為 4.069 ns，與 UDP `No Common Clock`。單腳 4.069 ns datapath-only 試算使 SID1 max −2.650→+3.815 ns，局部級間 +6.167／+0.025 ns 保持。其他 23 個負端點、現有 reset 與 ADC→DAC／UDP／RF 守門逐列相同。唯一退出的跨域 min 是上述首級；CDC 只有這筆 CDC-3 的例外註記改變。[目前實繞範圍和雙角](../results/ps_board_113_agc_pfs_sid1_fault_scope_001/QA.json)

原 48 案的 packetizer 與 SID1 子 DCP 身分、三個代表 flight 點保持。另用現版七份 PFS 原生來源實際產生 SID1 的 MAC reset。新 48 案包含三種 raw reset 與 owner fault 各 12 案，交叉 0／201／4,069 ps fault flight 及四種相位。1 ns 短脈衝撤回後，UDP 停鐘期間兩個 PFS 輸出仍為低。復鐘後每案 96 拍，ADC／UDP 新接受、完成及 payload 都為零，保留正確首因與 snapshot。白盒測台的其他 sideband 原因維持低。首輪只啟用 EMIO 31／32，違反實際 owner-permit 的輸出方向契約，舊快照確認兩端已 ready、owner_permit 仍低。第二輪依 027 啟用 31／32／63／64，PFS／SID1 RTL 相同。[四種停鐘刺激與 48 案](../results/ps_board_113_agc_pfs_sid1_fault_stop_xsim_002/QA.json)

以通過的單腳約束和新版功能證據啟動同一已繞線 DCP 副本的持久化驗證。輸出候選將重開核對實體 checksum、原有 CDC、固定 ADC→DAC／TX／UDP／RF 資料與分流位置。保持既有四條約束和採用版。[候選計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/SID1_CANDIDATE_PLAN.json)

依 BD 實際 `zynq_ultra_ps_e_0/pl_clk0` 及 routed 時脈表，將 PFS PS 時脈從原測台共用的 packetizer 設定時脈分離，改為 100 MHz。原封不動的 48 案再驗通過，四組各 12 案，首因為 `0x1`、`0x2`、`0x4`、`0x10000`，復鐘 96 拍維持零接受、完成及 payload。原單腳候選仍指向相同 PFS 與 SID1 子件。這份回歸補齊現行 PFS PS 時脈身分。[100 MHz 定向驗證](../results/ps_board_113_agc_pfs_sid1_fault_stop_xsim_003/QA.json)

候選 `346d8349…` 已保存並重開。PlaceDB `bf3f2b2c`、ShapeSum `d45823ae`、RouteDB `92d0c31d` 與原 routed `c0256c46…` 相同。278,412 個可繞網路全通、66 個 BRAM 分流相同。有效 XDC 只多 SID1 首級單條，無路徑切段。其餘 23 個負端點、4,783 ADC→DAC、190 TX、RF／UDP 和既有 reset 表均逐列相同。重開結果為 **11 setup、12 recovery**，WNS／TNS **−2.239／−38.018 ns**，hold、removal、pulse 均零。CDC 仍 2,325 筆、22 筆 critical。100 MHz 補驗與保存候選收據指向同一實體來源、同七份 PFS 來源，48 條個案見證相同。後續以此候選比較，正式採用保持 012 routed38。[已重開的候選收據](../results/ps_board_113_agc_pfs_sid1_qualified_routed_001/QA.json)

### 現版 PFS 下 TX 在途 ARM 與取消

TX 原生子 DCP `7989d533…` 和當前 PFS `a2fcfb40…` 對上同版實際連結。用保存的 TX owner、mailbox、雙 bank 及 DAC reset fixture，將 PFS 改為現版七份原生來源，保持 command fault 模型 5.210 ns，使用 100 MHz PS、125 MHz monitor、6.400 ns UDP CTRL 及 4.069 ns RF。五種已採樣 request 深度乘三個復鐘相位，共 15 個取消案例。兩案在復鐘第 3 緣有 ARM pulse，前提均為停鐘前先取四個 RF 緣，復鐘在 fault Q 後 200 或 2,034 ps。15 案寫入、commit、receipt、release 與輸出全為零。正控制寫出 12,180 字，資料與 TLAST 一致，commit／receipt／release 各一次。功能模型的 DAC reset 在 fault Q 後 6.400 ns 關閉，只有 mailbox fault 的 5.210 ns 資料延遲注入。下一步須用實繞的 owner→PFS→DAC 停止延遲和當版在途 request 核對最早 ARM、實際寫入與停止之間的界線。[現版 TX 取消與正控制](../results/ps_board_113_agc_pfs_tx_owner_resume_001/QA.json)

### TX 實寫邊緣與同版停止路徑

從同一實繞 `346d8349…` 核對，mailbox fault 鏈為兩級 INIT0 ASYNC_REG，request XPM 為三級 INIT0 ASYNC_REG，三個級間點的直接下游均只接下一級。兩條首級的 Q→D 實繞 fast-min／slow-max 分別為 2,526／5,072 ps 與 86／173 ps。Fault 首級仍以 5.210 ns 資料路徑得到 −2.239 ns。Request 首級在既有例外範圍。平行的 command fault→CTRL owner sticky D 是同一個 6.400 ns CTRL 時脈，setup／hold +4.360／+0.544 ns。[兩條同步鏈與兩角](../results/ps_board_113_agc_pfs_tx_stop_flight_readback_001/QA.json)

對原兩個 ARM 案各增加五個 DAC 停止延遲取點。自 command fault Q 算，停止時點為 6.4／8.9／11.4／16.4／26.4 ns。十案都在復鐘第 3 緣出現 ARM，全部零 BRAM 寫入、commit、receipt、release 或輸出。200 ps 復鐘的最後兩案在第 5 緣見到 `data_active`，同緣 mailbox fault 到達，仍無寫入。2,034 ps 復鐘組於第 4 緣看見 fault，`data_active` 全為零。同取樣深度的正控制第 5 緣首次寫入，距第一個可能的復鐘緣 16.276 ns，共寫入及輸出 12,180 字。這是兩個相位、固定 fault 延遲與設計功能邊緣的證據。[十案逐拍見證](../results/ps_board_113_agc_pfs_tx_stop_sensitivity_001/QA.json)

以實際 LUT 真值和 CLR 極性做二值傳播，CTRL owner sticky 置 1，可經 PFS 關閉 permit，分別強制兩個 release CLR 為高及 DAC 最終 CLR 為低。即使把其餘未定狀態視為未知，該停止分支在二值模型不需 RF 復鐘。物理慢角有完整 SDF 的分支，從 CTRL owner 的 C 到兩個 release CLR 為 2.405–4.340 ns，到最終 CLR 為 2.626–4.679 ns。兩個反相 FDCE 的實際下降 CLR→Q 弧未由原 timesim SDF 提供，包含二值證明使用的 permit 分支，所有通往最終 Q 的結構路徑均有缺弧。這些數值只適用於各已完整列出的分支，末級停止上界與 BRAM 寫入孔徑仍待資格化。原 Vivado 匯出正常結束，首輪 Python 錯將三腳都當成高有效，已直接重用已關閉報表修正。[證明依賴、SDF 缺口與原工具收據](../results/ps_board_113_agc_pfs_tx_stop_flight_readback_001/QA.json)

另把 fault 模型延遲由 5,210 ps 依次增加一個與兩個 4,069 ps RF 週期，量測 mailbox 晚到的影響。兩相位乘兩種晚到量乘兩個 DAC 停止時點，合計八案。DAC 於 6.4 ns 停止的四案寫入均為零。DAC 延至 26.4 ns 停止時，200 ps 相位的兩案分別有一及兩筆私有 BRAM 寫入，2,034 ps 相位晚兩拍的案例有一筆。三案首次實寫皆為復鐘第 5 緣，分別在 command fault Q 後 16.476 或 18.310 ns。全八案的 commit、receipt、release 和輸出仍為零。這個受控結果確認，在模型的較晚取樣條件下，尚未停止的 DAC 確實容許私有寫入，指定接收器的實體停止上界有必要獨立驗證。附加延遲為測試量，對實體亞穩態機率與窗口不作推斷。[八案的接受、取消與停止見證](../results/ps_board_113_agc_pfs_tx_stop_capture_slip_001/QA.json)

現版 Vivado 的 scoped timesim Verilog 保留兩顆 FDCE 的 `IS_CLR_INVERTED=1`，CLR 前無反相器。Fast／slow 的 STA SDF 和先前 timesim SDF 都只列 CLR 上升→Q 下降。兩顆原生 `get_timing_arcs` 各回一筆 `rf`、`IS_DISABLED=1`、`IS_USER_DISABLED=0`，慢角 max fall 皆 0.174 ns。這些證據仍缺實際下降 CLR→Q 的可驗證上界。原 PFS 暫存器 Q 只接 release LUT6 I2，DAC 最終 Q 則有 14,011 個直接負載。後續只量接受鏈的 reset、寫入閘與實際 WEA，包含它們的 clock insertion 及 min/max 孔徑。若工具仍無法覆蓋反相 assertion 弧，評估可計時的本地寫入 veto，維持停鐘停止及資料隔離。TX 約束和本版採用決策沿用原狀態。[兩顆原生弧、匯出網表和實際下游](../results/ps_board_113_agc_pfs_tx_clr_model_001/QA.json)

### 獨立 TX 寫入禁止候選

同一 `346d8349…` 的 44 個私有 RAMB36E2 各 bank 22 個，616 個 WEA／WEBWE／EN 腳中有 220 個非定值腳。兩個 bank 的實際寫入均為 port A，port B 的 352 個 WEBWE 接地。把 DAC reset Q 固定為低並保留其他儲存值不定，映射真值表可一律強制 44 個 ENARDEN 為低。從局部 release Q 單獨做相同組合分析，44 個 A port 都仍待最終 DAC Q。這定位到 **port A 的 ENARDEN** 是停鐘後獨立阻寫的完整集合。132 個非定值 WEA 的全來源檢查有 104 個有 STA 路徑，另 28 個呈工具 ignored，為 8 個 WEA[1] 與 20 個 WEA[2]。每個 RAM 的 ENARDEN 都有兩角 STA。

44 個 `DAC reset Q→ENARDEN` 的 min/max 實測資料傳播區間分別為 0.422–0.869／2.548–3.533 ns，44 個腳在 4.069 ns 的 DAC 時脈捕獲。展開報表的 ENARDEN setup 檢查為 0.342 ns，hold 檢查的 required-time 增量為 −0.015 ns。DAC 來源定向最差 setup +0.056 ns，全來源最差 setup +0.051 ns，兩者同限制在 bank 0 的一個 BRAM；全來源在 192 個計時腳的最差 hold +0.232 ns。這些路徑起於現有 Q，兩個反相 CLR 的 assertion 弧仍無受支持的上界。原 Vivado 開檔和測量成功，已按實際 Tcl list 辨識含中括號的腳名重用報表，修正首輪 Python 解析。[44 個 ENARDEN、兩角與原收據](../results/ps_board_113_agc_pfs_tx_bram_aperture_readback_001/QA.json)

實編 mount 的 CTRL owner fault 在 bitstream 配置時初始化為 0，設為 1 後保持至重新配置。候選以該保持位驅動正極性非同步 PRE，局部 Q 只關閉 `buffer` 的入口 permit。兩個 bank 的接受條件、BRAM 實際寫入和交易收據沿用同一組事件。原 DAC stop、資料輸出與已提交 bank 的排空路徑沿用原 mount。候選只改 mount，實際原 native 子件的來源 SHA 與保存的編譯收據相符。[單檔差異](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/TX_LOCAL_WRITE_VETO.diff)

以同一組 DAC 晚停到 26.4 ns 的測台，交叉兩個復鐘相位、兩個 mailbox 晚到量與兩個新 PRE 延遲。新禁止訊號在 command fault Q 後 6.500 或 11.500 ns 生效，原先實寫的三個條件均涵蓋。八案全部零寫入、commit、receipt、release、輸出。健康案第 5 緣仍首次寫入，12,180 字、一次 commit／receipt／release 與基準相同。這次重放採用原 TX 核心、buffer 和 PFS 來源，veto 延遲為模型注入。已在原生子件流程另行核對實際映射。[八案與健康正控制](../results/ps_board_113_agc_pfs_tx_local_write_veto_001/QA.json)

原生子件 `62bf7aae…` 已保存。實編七份來源僅替換 mount，介面、內含 XDC、44 個 RAMB 的 lane／bank、寬度和 cascade 分群保持。兩 bank 各 65 個 read capture D 和 CE 的 min/max 分母與最差裕量相同。讀取計數 `reads_issued` 的實體複本是控制端點差異的唯一群組，每種 max/min 少兩個複本；全部結束路徑均為非負。新 guard 映為單顆 INIT0 FDPE，正極性 PRE 直接接原 CTRL owner fault Q，guard Q 在子件內只接 writer ready 的 LUT。原生 arc 記為 `rr`，工具仍標示 `IS_DISABLED=1`。原生合成成功，首輪 Python 把來源檔名當作 module 名稱，已以實際 `helix_tx_owner_mount_board` 和保存收據補驗。此版本可繼續板級 post-opt 保留性及 min/max 比較，實繞、有效 CDC 與停止上界仍待同版驗收。[原生映射與來源收據](../results/ps_board_113_agc_pfs_tx_local_write_veto_native_readback_001/QA.json)

另從候選 mount 擷取同一個 FDPE，使用同一份 buffer RTL 做停鐘、LAST 與排空的局部對照。PRE 在 DAC 停鐘時生效。若停在 LAST 接受前，12179 字保持私有，提交、收據、釋放、輸出均為零。若 LAST 已接受，單 bank 或滿載雙 bank 均正常排空，共 12,180 或 24,360 字，在背壓下資料與 TLAST 逐字一致，每格保有一次提交、收據及釋放。三案都在實際寫入停止後才復鐘，暖重置清除舊資料時維持 veto。測台在排空時保持共用 DAC reset 不動，用以單獨驗證 veto 的作用。含 PFS／mailbox 的八個壓力案例由前一份收據覆蓋。[LAST、排空及暖重置驗證](../results/ps_board_113_agc_pfs_tx_local_write_veto_drain_001/QA.json)

### Veto 的板級接線與時序取捨

以 113＋AGC＋PFS 的 post-opt 版本為基準，Vivado 實載 117 子 DCP，SHA 差異只在 TX `62bf7aae…`。965 個有效 XDC 指令逐項一致。ADC→DAC、UDP、RF、reset、RXR 寫入及裁決守門逐 byte 相同。固定 TX 的 190 個端點與時脈完全相同，90 個 max 小幅退步，最大 0.008 ns，min 保持。兩個版本 WNS 相同為 −1.095 ns，TNS −16.684→−17.317 ns，setup／recovery 25→26，未放置 hold／removal 333,556→333,568，pulse 同為零。新增 PRE 同一腳 recovery／removal −0.627／−0.679 ns，critical CDC 22→23，新增為同腳 CDC-7。另有一筆既有 PFS CDC-12 的報表代表來源變動，該 PFS 路徑與 reset 表維持。[post-opt 展開時序](../results/ps_board_113_agc_pfs_tx_local_write_veto_board_opt_001/work/candidate/TIMING.rpt) · [CDC](../results/ps_board_113_agc_pfs_tx_local_write_veto_board_opt_001/work/candidate/CDC.rpt)

新 FDPE 的 CE 與 D 原本已接地，veto 在配置生命期只靠正極性 PRE 設定。已把唯一仍接 DAC 時脈的 C 改接常數低。既有八個晚到壓力案例、健康案與三個 LAST／排空案例的逐案結果和事件時刻完全相同。原生子件 `c753455f…` 回讀證實 C 由 GND 驅動，PRE 直接接原 CTRL sticky Q，44 RAMB、介面及內含 XDC 均保持。兩個 bank 的 520 筆原生捕獲關係維持，資料最差 setup／hold 同為 +1.021／+0.178 ns。C 接地版留待同 post-opt 承接，原 C 接 DAC 的版本保留作比較。這次採用的是 RTL 接線變更，繼續檢查實際 PRE 到各寫入端的停止時間。[單行差異](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/TX_LOCAL_WRITE_VETO_CLOCKLESS.diff) · [逐案一致](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_001/QA.json) · [原生映射](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_native_001/QA.json)

接 DAC 時脈版已完成同階段兩份 DCP 的重開回讀。FDPE 未被最佳化移除，正極性 PRE、實際來源與寫入扇入均已核對。固定 veto Q 為高、讓其他邏輯與儲存值不定，可獨立把全部 **44／44 個 ENARDEN** 壓低。原 DAC Q 拉低也仍可獨立關閉 44 腳。全來源最差 max/min 相同為 +1.005／+0.101 ns。veto 的 C 發起路徑在 44 腳範圍最差 +2.533／+0.182 ns，Vivado 此處使用正常 C→Q 模型，實際非同步 PRE 停止傳播須另證。此版在 post-opt 停用，因相同腳額外產生一對 recovery／removal 和一筆 critical CDC-7。C 接地版的單子件重連已啟動，沿用封存基準及同樣 44 個寫入目的，不重跑基準。"完整繞線參考"仍為 `346d8349…`，未使用任一 veto 試驗版本。[完整 post-opt 對照](../results/ps_board_113_agc_pfs_tx_local_write_veto_board_opt_001/QA.json) · [C 接地版計畫與活躍結果位置](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/TX_LOCAL_WRITE_VETO_CLOCKLESS_BOARD_PLAN.json)

C 接地版 post-opt `0e2ddb6a…` 已正常結束並重開回讀。117 個子件只換 TX，此 FDPE 的 C 由 GND 實際驅動，正極性 PRE 仍直連 CTRL sticky fault Q。PRE 的定向 max/min 均為 0 timed、0 user-ignored。44 個 ENARDEN 的全來源最差 setup／hold 維持 +1.005／+0.101 ns，veto Q 高及舊 DAC reset Q 低仍各自足以阻寫。C 接地後原 C→Q 定向 STA 退出，實際 assertion 與下游捕獲孔徑仍須用實繞證據核對。[C 接地版 post-opt 終態](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_board_opt_001/QA.json)

965 個有效 XDC 指令相同，critical CDC 共 22 個，差集只剩原 PFS CDC-12 的代表起點替換。ADC→DAC、UDP、RF、reset 與 RXR 固定表逐列一致。190 個固定 TX 檢查端點和時脈全部保留，最差退步 0.008 ns，零新增負值。全板基準與新候選同為 25 個 setup／recovery，WNS 均 −1.095 ns，TNS −16.684→−16.690 ns；未放置的 hold／removal 333,556→333,567，pulse 均為零。沿用已通過的 `f3548686…` donor、原 66 個 BRAM 分流、`TimingClosure` 和原放置指令，比較同流程的兩個 placed DCP。[同階段時序與有效約束](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_board_opt_001/QA.json) · [增量放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/TX_CLOCKLESS_PLACE_PLAN.json)

用映射 LUT 對 44 個 ENARDEN 各取一組充分的阻寫條件。接 DAC C 與 C 接地兩版有相同的 89 條連線關係及 45 條 cell 弧。42 腳的 guard 相依路徑包含三層組合邏輯，另兩腳為兩層。這份證明將實繞取證範圍限於新正極性 PRE、此組阻寫支路及 44 個捕獲端，其他儲存值在證明中維持不定。[阻寫邏輯及目標線段](../results/ps_board_113_tx_veto_clockless_forcing_cone_001/QA.json)

### C 接地版增量放置與繞線取證

`place_design` 成功完成，兩份 placed DCP 均已重開。同 donor 的 66 個 BRAM 接腳、驅動、site 與 BEL 逐列一致。Setup 19→22、recovery 同為 14，WNS 同為 −3.302 ns，TNS −48.557→−48.678 ns。Hold 0→11，WHS／THS −0.244／−0.588 ns，removal 和 pulse 均為零。三個新增 setup 位在 TX 的故障序號 D、資料 FIFO ENARDEN 及 TX 私有 bank WEA，分別 −0.086／−0.020／−0.015 ns。逐腳確認新增的 3 個 setup 與 11 個 hold 都是同時脈路徑。最差 hold 是 mailbox 的目的資料暫存器至 `held_reg[252]/D`，零邏輯層。其餘 33 個原負端點均保留。[同階段重開比較](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_placed_001/QA.json) · [完整端點差集](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_placed_001/FAILURE_DELTA.json)

Veto 的正極性 PRE 及 C 接 GND 保留，44／44 個 ENARDEN 可被 veto 獨立關閉，全來源最差 setup／hold 為 +0.009／+0.270 ns。4,783 個 ADC→DAC 兩角、AGC／CFO、TX grid 讀出、UDP 與 RXR 私有資料固定檢查無新增負值。固定 TX 的 190 個腳僅保留一個新增負值，`wrote_bank_reg[1]`→`fault_sequence_select_reg[1]` 的同域 setup 為 +0.060→−0.086 ns，資料延遲 3.897→4.043 ns。有效 XDC 無差，critical CDC 同為 22，唯一 critical 差集為原 PFS CDC-12 改報代表起點。依此啟動本輪一次 `TimingClosure` 繞線，保留上述 14 個新增負端點和 44 個寫入端作實繞驗收。[已核對的放置來源與繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/TX_CLOCKLESS_ROUTE_PLAN.json)

繞線取證準備了同版 TX owner 範圍的 fast／slow SDF，沿 CTRL sticky Q、正極性 PRE、實際門級阻寫路徑至 44 個 ENARDEN 擷取延遲。接收孔徑以本版 BRAM 的 `CLKARDCLK`、falling ENARDEN setup 檢查及 RF synchronizer 參考時脈對照，另核對 command fault 到 sticky 的下一個 CTRL 捕獲邊緣。停鐘後的孔徑比較以已測試的復鐘相位為條件。正極性 PRE 解析已用封存的實繞 FDPE 模型驗證，端到端上界仍待新繞線資料。[Vivado 2022.2 SDF 匯出命令](https://docs.amd.com/r/2022.2-English/ug835-vivado-tcl-commands/write_sdf)

### C 接地版整板正式時序

同 donor 的 `TimingClosure` 實際採用 `Explore` 及 0 ns WNS 目標。DCP `f6c9874d152b35748b327b02cba427aa60b572424ea00f77a1d8db610d269909` 已寫出，278,428 條需繞線網路全部接通，routing errors 為零。[完整繞線狀態](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/ROUTE.rpt) · [實際增量重用](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/routed_REUSE.rpt)

| Routed | Setup | Recovery | Hold | Removal | Pulse | WNS／TNS（ns） | WHS／THS（ns） |
|---|---:|---:|---:|---:|---:|---:|---:|
| 原 113＋AGC＋PFS | 14 | 14 | 0 | 0 | 0 | −2.957／−47.214 | 0.000／0.000 |
| 同流程 C 接地 TX veto | 211 | 14 | 0 | 0 | 0 | −2.957／−75.538 | 0.000／0.000 |

以檢查種類、起迄時脈及目的腳配對，保留 27、移除 1、新增 198。原最差仍為 manager ready→UDP 首級。移除的是 FFT `expected_symbol[0]` 到 RXR producer fault 的 −0.062 ns。放置新增的 11 個 hold 全部退出負端點，另外三個 setup 中，stream manager FIFO ENARDEN 退出，TX RAM WEA 與故障序號 D routed 仍為 −0.071／−0.322 ns。[正式 STA](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/TIMING.rpt) · [全部負端點](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/FAILURES.tsv)

135 個新增 setup 全由 ADC 的 `ctrl_reg_synch_reg[32]` 走向 DAC 側 controlled buffer，涵蓋 36 個 ENARDEN 和各 33 個 WEA[0]／[1]／[2]。固定 2,394 個 max 最差 +0.006→−0.260 ns，2,389 個 min 仍全部通過，最差 +0.104 ns。最差的 21 號 BRAM ENARDEN 使用相同起終點、4.069 ns 要求和六層邏輯，資料延遲 3.540→3.815 ns。其餘 63 個新 setup 屬 TX 同域，分為 `rf_dac_clock_valid_reg` 到 OFDM 共 33、profile fault 到 grid RAM WEA 共 16、core 共 12、boundary D 共 2。固定 TX 的 95 個 max 有九個轉負，95 個 min 最差維持 +0.067 ns。[ADC→DAC 固定兩角](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/ADC_DAC.tsv) · [TX 固定兩角](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/FIXED_TX.tsv)

RXR 取消兩段共四筆定向資料完整逐列相同，max／min 分別維持 4.369／2.976 ns、1.098／0.505 ns。沿用原 12 個有界復鐘案例。C 接地版保留為 TX 停鐘阻寫候選。整板比較續用 113＋AGC＋PFS 的 `156d240e…` 同約束結果，已資格化收斂參考為 `346d8349…`，正式採用仍為 012 routed38。[本版取消四筆](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/RXR_CANCEL_FIXED.tsv) · [實測相同延遲的原 12 案](../results/ps_board_012_113_rxr_combined_cancel_baseline_delays_001/QA.json)

Routed 網表匹配為 cells 99.82%、nets 99.94%，實際重用 cells／nets／pins 為 99.51%／98.22%／92.71%。66 腳 BRAM 分流與 1,005 條正規化有效 XDC 相同。Critical CDC 維持 22，唯一逐項變動為同一 DAC CLR 的 CDC-12 代表來源從 watchdog bit 4 換成 `first_heartbeat_seen`。UDP 兩組 skew 仍為 1.475／0.630 ns，64 路新 AGC 輸入最差 +1.860／+0.695 ns，6,936 組 CFO max/min 最差 +0.353／+0.483 ns，保留原輸出暫存器。64 個 RXR 私有資料 D 保持通過，指定 FFT 到私有 CE 仍無路徑。[原生 CDC 報表](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/CDC.rpt) · [AGC 與 CFO 固定組](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/AGC_CFO.tsv)

PFS 先前移除的四個 CLR recovery 仍無對應弧。兩個尚受檢的 CTRL→PRE recovery 由 −0.307／−0.332 變為 −0.424／−0.432 ns，對應 removal 為 +0.537／+0.538 ns。新候選沿用原始同約束比較，現有五條已資格化約束保留在 `346d8349…` 參考。[本版 PRE 定向回讀](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/candidate.PFS_PATHS.tsv)

補驗 44 個阻寫端及各腳的 setup／hold，共 88 個實測孔徑。CTRL 黏滯故障 Q 至 ENARDEN 的 SDF 最慢上界 fast 1.876 ns、slow 2.8732 ns。command fault 至 CTRL 黏滯暫存器的單週期 6.400 ns setup／hold 為 +4.360／+0.544 ns。原彙整將 hold report 未列印的 uncertainty 當成缺證。另取實測 setup 的 0.046 ns allowance 作同一捕獲上界並保存原報表。200／2,034 ps 兩個既有復鐘相位均保住 44 腳，最小孔徑裕量為 +5.9585 ns。資格涵蓋既有有界情境。[整板終態](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/RECEIPT.json) · [雙角停止窗口補驗](../results/ps_board_113_clockless_tx_capture_readback_001/QA.json)

同源 027 補驗沿用原保存刺激、時刻及 AGC／RXR／PFS，將 TX 原生合成的 12 份 RTL 與生成 wrapper 綁入原測台。編譯及 elaboration 完成，實際載入 `unisims_ver.FDPE_default`，正沿同一程序核對 TX 交易、兩格 raw 及原 Host 來源。舊彙整器比對字串 `FDPE`，已準備只以保存資料補驗實際 module 名稱。[同批驗收計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/TX_CLOCKLESS_JOINT_027_PLAN.json)

同源 027 已終收。XSim 三個整合 PASS marker 與後續 RX 審查均通過。原彙整器在 `FDPE_default` 名稱判定退出，另用保存的 compile、elaboration、模擬與 RX 產物補驗。五份 ADC／PSS／SSB／FFT／RXR trace 全等，兩個 97,440 B raw SHA 為 `89ffb17e…`／`44586b7f…`，對應原 Host 6／6 CB、2／2 TB CRC 與兩張 JPEG。TX grid／OFDM／DAC payload、KEEP、LAST、trigger 各 24,360／30,944／247,552 筆完全相同，TCC END 和退休計數通過。相同 463,094 拍、29 個 FCS，STOP 凍結計數 24／24／24，PFS 保持無 fault。並行 FFT witness 計數 16,538→16,537，保留兩版原始記錄。單 net ADC FIXED_ROUTE 版沿用這一份 RTL 功能驗收。[同源終態與 Host 身分](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_027_readback_001/QA.json)

### ADC→DAC 共用 valid 路由

兩版 4.069 ns ADC／DAC 時脈均由同一 MMCM 的 CLKOUT1／CLKOUT0 生成，波形同為 0.000／2.034 ns。從 135 個負端點選 ENARDEN 及三組 WEA 各兩腳，逐腳保留同源 max/min 展開報表。八組 max 的邏輯和時脈偏斜逐列相同，共同 `s00_axis_tvalid` 三負載段由 0.047 增為 0.322 ns。其餘具名資料段的差異在報表精度內為零。代表 ENARDEN 的完整 min 為 +1.045→+1.186 ns。[同源時脈、分段與逐腳對照](../results/ps_board_113_clockless_adc_dac_regression_readback_001/QA.json)

在相同 256 個實體 BRAM 控制腳，decoder 0 經 I0／I1 的 max 負數為 74／0，decoder 5 為 20／11。四群 min 仍全正。這些是有指定起點和 combiner 輸入的組合，彼此與 135 個全來源目的腳有重疊。八個代表路徑的完整時脈展開以直接指定起迄腳產生。共用 combiner 的摘要仍沿用既有探針，Vivado 對其 `-of_objects` 的額外 detail 選項發出提示，數值取獨立 TSV。[兩版四群定向矩陣](../results/ps_board_113_clockless_adc_dac_regression_readback_001/QA.json)

同一驅動與三個負載的 site、BEL、實體腳位都相同。舊路由共 21 個 PIP、新路由共 28 個、共有 19 個。A6LUT 到同 slice C6LUT 的 BRAM 控制支路以九個 PIP 取代原兩個 PIP。該腳 interconnect fast min／slow max 為 28／47→168／322 ps，另兩個負載的 slow max 各增 5 ps。[實繞 PIP、腳位及延遲](../results/ps_board_113_clockless_adc_dac_valid_physical_001/QA.json)

在 C 接地版新副本只復原這條網路至原 21 個 PIP，保存 routed DCP `e98b79bbf3e4ccecc3036c5f04a04501d197d182152206c191ae212123c766f8`。278,428 條需繞線網路全部接通，新增一條物理 FIXED_ROUTE，routing errors 與六條實體 DRC 的違例均為零。13 組原 setup、63 組 TX 新 setup 與 14 組 recovery 的全部 90 列維持原值。135 個 ADC→DAC setup 全數移除，固定 2,394 個 setup／2,389 個 hold 最差回到 +0.006／+0.104 ns。WNS／TNS 為 −2.957／−58.995 ns，WHS／THS 0.000／0.000 ns。固定 TX／grid-read、66 BRAM、UDP skew 與逐項 CDC 維持原值。原彙整讀取本次未產生的明細 `FAILURES.rpt`，已用完整端點 TSV 與正式 STA 補驗。[原操作終態](../results/ps_board_113_clockless_adc_valid_restore_001/RECEIPT.json) · [完整差集與補驗](../results/ps_board_113_clockless_adc_valid_restore_readback_001/QA.json)

剩下的最大新增 TX 群包含同一 14,013 負載的 OFDM reset 網。來源 `rf_dac_clock_valid_reg` 經此網到 19 個同步 R、14 個同步 S，最差資料延遲 4.243 ns 含連線 4.164 ns。其餘 30 個新增 TX 端點在 profile fault→寫入與 descriptor CE、`wrote_bank[1]`→交易裁決和 boundary D。下一個物理候選先配對共享 reset 網的起終腳與 max/min，再決定有界 post-place 扇出分流。66 個 BRAM 實體分流與新修復的 ADC valid 路由作固定驗收。[實際 TX 完整時脈報表](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/FAILURES.rpt)

同源兩角配對終收。33 條 setup 最差 +1.197→−0.455 ns，33 條 hold 最差 +1.022→+1.882 ns。原本至這些端點的扇出為 14,011，候選為 14,013，兩邊都是同一個 site／BEL 的 INIT0 FDCE，ASYNC_REG 屬性空白。兩版的 C、CE、D 與真正非同步 CLR 接線相同。33 條 max 的 cell 延遲及時脈偏斜均相同，連線增加 1.361／1.653／1.784 ns，分別影響 3／17／13 腳。已用保存的 C 接地 placed 副本試一個目標網的 post-place forced replication。篩選保留完整 leaf 負載、複本輸入、D／CLR、33 腳 setup／hold 和原 ADC→DAC／BRAM 守門。[正反角及驅動身分](../results/ps_board_113_clockless_ofdm_reset_pair_001/QA.json) · [Vivado 2022.2 post-place 功能表](https://docs.amd.com/r/2022.2-English/ug904-vivado-implementation/Available-Physical-Optimizations)

002 實際產生 45 個 FDCE 複本，14,013 個 leaf 分配至 46 個驅動，每枝最多 495 個。C、CE、D、CLR 網與 INIT0 維持，ASYNC_REG 屬性空白。33 腳在 placed 的全來源 setup／hold 最差 +1.197／+1.022→+3.016／+0.267 ns。44 個複本 D 有新增負 setup，全部由 `buffer/wrote_bank_reg[1]` 起算，最差 −1.535 ns。46 個 CLR 的 recovery／removal 最差 +2.140／+0.110 ns。全板 placed setup／recovery 36→80，WNS／TNS −3.302／−48.678→−3.302／−93.105 ns，hold 仍 11、pulse 仍零。ADC→DAC、66 BRAM、CDC 與 XDC 守門通過。此候選停在 placed。下一個方案先查實際寫入事件到 boundary D 的共同裁決，再用受影響逐拍案例篩選縮短 D cone 的局部方案。[placed 終態與負載分配](../results/ps_board_113_clockless_ofdm_reset_replication_placed_002/QA.json) · [46 個 D／CLR 兩角](../results/ps_board_113_clockless_ofdm_reset_replication_placed_002/work/after_DRIVERS.tsv)

### TX 實寫收據的原邊緣因式分解

實繞的 `wrote_bank_reg[1]`→`rf_dac_clock_valid_reg/D` 為 −0.151 ns。資料延遲 4.080 ns，14 層包含三個 CARRY8，連線為 2.803 ns。定向測試以實際兩個 BRAM write enables 取樣合法末字收據，保持原正緣、地址及發布時點。原 owner 仍在同一拍採用 receipt。[原實繞路徑](../results/ps_board_113_agc_pfs_tx_local_write_veto_clockless_routed_001/work/FAILURES.rpt)

收據與帳務預解碼一併修改的版本、只合併收據暫存的版本，都比對了 9 個同拍交易、4 個首故障優先級及 376 拍，實際 bank write、前一拍 receipt、當拍 fault 及退休事件一致。停鐘及 LAST／排空共 12 案維持原結果。兩份 native 的介面、嵌入 XDC、44 顆 BRAM 幾何及正極性 PRE 相符。[複合版本逐拍](../results/ps_board_113_tx_commit_predecode_directed_001/QA.json) · [僅收據版本逐拍](../results/ps_board_113_tx_commit_receipt_only_directed_001/QA.json)

在同一原生 4.069 ns 時基，複合版本將 receipt→reset D 由 14 降到 12 層，定向 setup +0.982→+1.019 ns。但 `rf_ever` 競爭路徑由 13 增到 16 層，全來源 setup +0.769→+0.114 ns。單改收據時，reset D／黏滯 fault／故障序號的 receipt 定向 setup 各增 0.255 ns，全來源 setup 各增 0.010 ns，三組全來源 hold 相同。僅收據版本進入整板 post-opt，複合版本停止。候選的原生 receipt D 最差 setup／hold +1.729／+0.231 ns，另保留相同原生結構的 12 案 XSim。[原生複合版本](../results/ps_board_113_tx_commit_predecode_native_001/QA.json) · [原生僅收據版本](../results/ps_board_113_tx_commit_receipt_only_native_001/QA.json)

只改收據的整板 post-opt 已終收，117 個實載 child 中只換 TX，DCP `e4120484…`。reset D 與黏滯 fault 的 receipt 定向 setup +0.821→+1.076 ns，故障序號 +1.044→+1.299 ns。三個全來源 setup 各增 0.013 ns。reset D 的全來源 hold 仍 −0.043 ns，同起點為 `ready_violation_reg`。receipt 定向 hold 三組仍全正。95 個固定 TX setup 均正，其中 90 改善、3 退步、2 相同，最差 +0.648→+0.661 ns。全板 25 setup／recovery、−1.095／−16.690 ns 不變。尚未放置的 hold／removal 由 333,567 降到 333,556，WHS −0.762 ns。ADC→DAC、UDP、RF reset 與 RXR 逐列相同。C 接地的 44 個阻寫端全部保住，整組全來源最差 +1.006／+0.101 ns。有效 XDC 相同，唯一 CDC 差集為同一 DAC CLR 的 CDC-12 從 `first_heartbeat_seen` 換報 `watchdog/armed`。[整板 post-opt 終態](../results/ps_board_113_tx_commit_receipt_only_board_opt_001/QA.json)

同 donor 配對 placed 已入選，只換 post-opt DCP，沿用既有 66 個實體 BRAM 分流及 190 個固定 TX 量測。附加同一 DAC CLR 的 fan-in 起點與兩條候選代表來源。另以 027 保存資料啟動同源 XSim，只替換此版本在整板實載的 `tx_continuous_grid_buffer.sv`，保留原 ADC 刺激、時刻與 PFS。兩個流程各用獨立結果目錄。[配對 placed 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/TX_COMMIT_RECEIPT_ONLY_PLACE_PLAN.json) · [同源 027 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/TX_COMMIT_RECEIPT_ONLY_027_PLAN.json)


### 僅收據候選的同 donor 放置終態

`19521b2f…` 已保存並回讀。C0→收據版由 22 setup／14 recovery／11 hold 變為 19／14／3，兩版 removal 與 pulse 皆為零。WNS／TNS 為 −3.302／−48.678→−3.302／−48.557 ns，WHS／THS 為 −0.244／−0.588→−0.004／−0.010 ns。逐腳移除 3 setup、8 hold，新增為零，剩餘 hold 為同域三個 nonce D 短路徑。全板最差 setup 仍為 stream manager 的 ready CDC 首級。工具採 `TimingClosure`，實際執行 `Explore`，目標 WNS 為 0 ns。網表 cells／nets 匹配率是 99.82%／99.94%，放置後 cells／nets／pins 實際重用是 99.74%／99.34%／98.38%。[同階段終態](../results/ps_board_113_tx_commit_receipt_only_placed_001/QA.json) · [端點差異](../results/ps_board_113_tx_commit_receipt_only_placed_001/FAILURE_DELTA.json)

定向 receipt→reset D 的 setup 由 +0.089→+0.423 ns。加入其他起點後最差為 +0.105 ns，由 `completed_reg[17]` 限制，hold 仍 +0.085 ns。故障序號 D 的全來源 setup −0.086→+0.126 ns。44 個實體 ENARDEN 的阻寫強制為零，最差全來源 max/min +0.028／+0.270 ns。66 個 BRAM 分流、固定 2,394／2,389 個 ADC→DAC max/min、AGC／CFO、RXR 與 UDP 固定表相同。Grid-read 最差 max +0.363→+0.298 ns，hold 仍 +0.029 ns。1,005 條正規化有效 XDC 完全一致。[TX 全來源與定向 max/min](../results/ps_board_113_tx_commit_receipt_only_placed_001/work/BOARD_RECEIPT.tsv)

唯一逐項 CDC 差異在同一 DAC 同步首級 CLR。代表從 `first_heartbeat_seen_reg` 換成 `watchdog/armed_reg`，實際 26 個 fan-in 起點相同，兩個代表在兩版都只有使用者例外弧、無受計時的直接 max/min。這次比對保留該 CDC 項的既有資格化需求。收據候選通過放置篩選，下一輪僅在同源 027 通過後進入同 donor 繞線。先以唯讀 placed 核對 ADC valid 的四個實際腳與 21 個 donor PIP，正式繞線與 `e98b79bb…` 比較時保持該物理修正。[逐項 CDC](../results/ps_board_113_tx_commit_receipt_only_placed_001/CDC_DELTA.json) · [候選 CLR 查詢](../results/ps_board_113_tx_commit_receipt_only_placed_001/work/candidate.DAC_CLR_SOURCES.tsv)

唯讀核對已終收。`19521b2f…` 的 ADC valid 一個驅動、三個接收腳，連同 LOC、BEL、BEL pin 與 21 個 PIP 都吻合原修復版。該網已繞通且尚無 `FIXED_ROUTE`，下一輪可保留現有連線，並用原始同功能參考核對有效約束。[ADC valid 放置腳與 PIP](../results/ps_board_113_tx_commit_receipt_adc_valid_placed_001/QA.json)

同源 027 八個工具均終收，讀入與整板相同 TX 子件來源。兩格 raw 各 97,440 B，SHA `89ffb17e742d…`／`44586b7f1f31…`，與同批保存的 Host 6／6 CB、2／2 TB CRC 和 JPEG 影格 1、11 的輸入逐 byte 一致。五個前端／RXR trace 一致，24,360 grid、30,944 OFDM、247,552 DAC words 全數對應 C0。放置與功能門檻達成後，已沿同 donor `f3548686…` 和同 `TimingClosure` 啟動唯一整板 route。ADC valid 四腳符合實體 reference，路由器啟動前鎖定已有的 21 個 PIP。正式讀回依原約束與相同 ADC 修正對比 `e98b79bb…`。[收據版同源 027 終態](../results/ps_board_113_tx_commit_receipt_only_027_001/QA.json) · [單輪繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/TX_COMMIT_RECEIPT_ONLY_ROUTE_PLAN.json)


### 收據候選的整板 routed 終態

`a42ab780…` 完整繞通 278,411 條網路，路由錯誤為零。實際使用 `TimingClosure`、`Explore` 與 0 ns WNS 目標。66 個 BRAM 分流及 ADC valid 的 21 個固定 PIP 均保存。和同樣具有此物理修正的 `e98b79bb…` 比較，1,006 條正規化有效 XDC 一致。網表 cells／nets 匹配 99.82%／99.94%，實繞 cells／nets／pins 重用 99.60%／98.36%／93.27%。[整板終態](../results/ps_board_113_tx_commit_receipt_only_routed_001/QA.json) · [同物理約束的端點差異](../results/ps_board_113_tx_commit_receipt_only_routed_001/REPAIRED_REFERENCE_DELTA.json)

| Routed 參考 | Setup | Recovery | Hold | Removal | Pulse | WNS／TNS（ns） | WHS／THS（ns） |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| C0＋ADC valid 修復 `e98b79bb…` | 76 | 14 | 0 | 0 | 0 | −2.957／−58.995 | 0.000／0.000 |
| 收據版 `a42ab780…` | 13 | 14 | 0 | 0 | 0 | −2.957／−47.104 | 0.000／0.000 |

63 個退出的 setup 分為 33 個 OFDM reset 同步 R／S 及 30 個 TX owner。27 個保留，無新增。原 33 個 reset 腳的實繞定向 setup 最差 −0.455→+0.301 ns，hold +1.882→+1.516 ns。新全來源量測同為 +0.301／+1.516 ns。最差舊共同 reset 連線段的延遲 4.164→3.407 ns。新 `committed_write`→`rf_dac_clock_valid` D 的 setup +0.309 ns，同腳全 DAC 起點最差 +0.101 ns、hold +0.085 ns，由 `rd_valid_2_reg` 限制 setup。故障序號同腳全來源 +0.075／+0.156 ns。固定 TX 95 setup 與 95 hold 全非負，最差 +0.004／+0.067 ns。[33 腳定向及全來源 132 筆](../results/ps_board_113_tx_commit_receipt_reset_loads_001/QA.json) · [收據三腳完整時脈報表](../results/ps_board_113_tx_commit_receipt_only_routed_001/work/BOARD_RECEIPT.tsv)

固定 ADC→DAC 的 2,394 setup、2,389 hold 全非負，最差 +0.006／+0.104 ns。322 筆路徑量測欄位有變動，固定起訖覆蓋不變。UDP skew 保持 1.475／0.630 ns，AGC 的 64 個 RFDC 輸入、6,936 個 CFO 及同源 027 資料身分通過。RXR 取消兩段 max／min 4.369／2.976 ns 與 1.098／0.505 ns 逐筆相同，重用原 12 案。逐項 CDC 唯一差異是同一 DAC CLR 改報 `watchdog/armed_reg`，routed 的 26 個起點相同。此 CLR 仍列入 CDC 資格化。PFS 的四個已移除 recovery 保持退出，兩個 CTRL→PRE recovery 仍 −0.307／−0.332 ns，仍有各自 removal 檢查。[路徑、取消與 CDC](../results/ps_board_113_tx_commit_receipt_only_routed_001/QA.json)

44 個阻寫腳在 fast／slow SDF 全部有弧，最慢界線為 1.8935／2.8869 ns。CTRL 黏滯故障的實測 setup／hold +4.360／+0.544 ns。Hold 報表無 `Clock Uncertainty` 欄位，把 setup 的實測 0.046 ns 用於分析模型中的保守 allowance，保留原始 STA。兩個已保存復鐘相位的最小裕量 +5.9691 ns。其餘相位與實際亞穩態尚待資格化。[同版 SDF 的兩相位補驗](../results/ps_board_113_tx_commit_receipt_capture_readback_001/QA.json)

整板最差仍是 DAC `write_epoch_ready_reg` 到 UDP `ready_sync_reg[0]/D` 的 −2.957 ns。13 個 setup 全屬跨時脈群，14 個 recovery 由 HPM1 五個、manager 五個、SID1 兩個、PFS 兩個構成。以 `a42ab780…` 作後續同功能、同約束的實體比較，正式採用與回退仍為 012 routed38。下一步先核對 manager ready／release 的精確首級、壓力狀態與本地解除，再對其他保留的 CTRL／RF 跨域檢查逐組資格化。[核對 27 個保留端點](../results/ps_board_113_tx_commit_receipt_only_routed_001/work/FAILURES.tsv)


### 收據 routed 的五條已審查約束與 manager 解除

由 raw `a42ab780…` 另存 `8b664c77…` 並重開。現版 manager 的四組同步器八段 Q→D 延遲均和既有 256 案相同。三個 No Common Clock 首級都有單一來源，首級 Q 各只接自己的次級 D。兩筆 manager ready／ACK 和一筆 SID1 的 4.069 ns datapath-only 分別得 +3.857／+3.866／+3.815 ns。只有這三個遠端 min 轉為 `user_ignored`。兩個 PFS CTRL→PRE 仍符合既有映射、INIT 與黏滯證明，只限定兩個不可達下降 recovery 弧。兩條真實 removal 及其他起點維持計時。新增有效時序命令共五條，CDC 差異只有三個首級的 CDC-3 約束註記。[約束及實體回讀](../results/ps_board_113_tx_receipt_qualified_constraints_readback_001/QA.json)

重開後的 XDC 文字匯出漏列單一 ADC `FIXED_ROUTE`。初版彙整因此停止。改用保存的候選與報表，重新確認 DCP 中固定屬性、原 21 PIP 與四個 LOC／BEL／BEL pin 全相同。PlaceDB／ShapeSum／RouteDB 不變，278,411 條路由及固定 ADC→DAC、TX、UDP、RF 量測和 66 個 BRAM 逐列相同。正式候選為 **10 setup、12 recovery、零 hold／removal／pulse**，WNS／TNS **−2.236／−37.908 ns**。其餘 22 個負腳逐列相同。最差改為 TX `command_fault`→`peer_sync[0]`，資料延遲 5.210 ns 中 5.131 ns 為連線。以 `8b664c77…` 作帶約束的離線比較，原 raw 與正式採用的 012 routed38 均保留。[保留的 22 個負腳](../results/ps_board_113_tx_receipt_qualified_constraints_readback_001/work/FAILURES.tsv)

5 個 manager CLR 各為 `source_hold` 與 `local_guard` 經同一個 OR LUT。80 個方向／角落查詢在套用五條約束前後一致。遠端下降 recovery 最差 −1.995 ns，遠端 removal 最差 +0.053 ns。本地 release recovery／removal 最差 +1.113／+1.341 ns。原 160 狀態模型可證數位遮蔽，遠端弧保留完整檢查。把兩級 reset pipe 加在既有資料 hold 同步鏈旁，原 12 案逐欄一致，五個 CLR 改由本地末級 Q 驅動，但原生 CDC 出現兩筆 CDC-11。Tcl 補讀使用第一次合成已保存的 DCP。[五個 CLR 的邊緣及根部](../results/ps_board_113_tx_receipt_qualified_constraints_readback_001/work/MANAGER_CLR_EDGES_AFTER.tsv) · [雙鏈對照](../results/ps_board_113_manager_local_release_native_readback_001/QA.json)

單鏈候選以同一 reset pipe 兼任 RF hold 觀察，發現一次受延遲取樣影響的 restart 計數差異。包含實際 ready 回授的 184 狀態、9,016 次有界數位轉移仍維持停鐘封鎖及正常復歸，原 12 個資料與完成案例逐欄相同。原生子件 `edd5c550…` 介面、RAM、黑盒和內含 XDC 一致。原兩筆 CDC-11 轉為一筆 CDC-9，五個本地 CLR 的 recovery／removal 最差 +3.606／+0.174 ns，兩個遠端 PRE recovery／removal −0.465／+0.146 ns。已啟動最新整板 117 子件只換 manager 的同階段 post-opt。[單鏈模型](../results/ps_board_113_manager_shared_hold_fence_001/QA.json) · [原生映射](../results/ps_board_113_manager_shared_hold_native_001/QA.json)

既有同源 027 的編譯和 elaboration 記錄顯示，TX 段仍掛載 `design_1_stream_manager_0_0` 舊 wrapper，RF RX 輸入的 valid 綁零，descriptor sideband 無實接。整板實際掛載 `stream_manager_sid1:1.1`，本次已封存 21 組 scalar net、5 組 AXI／串流接口。既有兩格身分證據涵蓋已測的 TX／RXR／AGC／PFS 路徑，manager 的現版 RX 重啟需掛載實測子件與真實 S01 RF／descriptor 接線另驗。[027 測台與整板接線核對](../results/ps_board_113_manager_027_binding_audit_001/QA.json)

單鏈版 `d74ab1e7…` 的 117 顆實載 DCP 只有 manager 改變。同階段 setup／recovery 為 25→21，WNS／TNS −1.095／−16.690→−1.095／−13.743 ns。固定 ADC→DAC、TX、UDP、RF、RXR 表、原 44 個 TX 阻寫腳與有效 XDC 相同。critical CDC 22→20，移除 FIFO 與 write-ready CLR 的兩個 CDC-7、三個 reset 計數器 CLR 的 CDC-15 及舊 hold 資料支路的 CDC-3，增加一個 CDC-9。五個本地 CLR 的 recovery／removal最差 +3.445／+0.035 ns。兩個遠端 PRE 的 recovery／removal 均為 −0.660／−0.662 ns，維持實際檢查，待放置和實繞確認。首次彙整缺兩條 reset alias，重開保存的 post-opt 只查這兩腳，結果與原版相同。既有 link、synthesis、opt 報表都沿用。[單鏈 manager post-opt 終態](../results/ps_board_113_manager_shared_hold_board_opt_readback_001/QA.json)

以 `a42ab780…` 同版 SDF 的兩相位、兩角 44 個 TX 阻寫腳先驗證 deadline 隨復鐘相位的線性關係。在已測的 CTRL 次緣捕獲和共時鐘模型內，取 RF 相位零，若首寫在第 3／4／5 緣，最差分別為 −2.3689／+1.7001／+5.7691 ns。這個計算把待證條件縮為能否在復鐘第 3 緣或更早實寫。下一輪需從實際 mailbox、首字 BRAM 接受、PFS 停鐘與 sticky fault 綁定判斷可達性，並保留現行的 TX CDC 時序檢查。[TX 首寫緣的 SDF 條件界線](../results/ps_board_113_tx_receipt_capture_edge_budget_001/QA.json)

### Manager 的兩格 UDP 回收與同 donor 放置

用原生功能網表 `15a97885…` 掛載 manager 子件 `edd5c550…`。保存 027 的兩格 raw 從實際 S01 RF 接口送入，分開啟動 RF、ADC、UDP、MAC 與 fragment reset，並在第 283 字時保持 offer 停鐘 11 個 UDP 週期。AXI descriptor 經真實 manager，S01 資料經原 AXI register slice、實際板級 switch 與 legacy observe 網表，最後進同來源的 SID1 aggregate／UDP formatter 測台。12＋12 個 raw datagram 重組各 97,440 B，同批 SHA 仍為 `89ffb17e742d…`／`44586b7f1f31…`，可對應原 Host CRC 與 JPEG。另收到兩個 tagged、一次 untagged legacy，確認錯 slot ACK 會保留已排隊 descriptor、舊 slot 會拒絕、原故障鎖存維持。驗收涵蓋 S01 至 UDP 的重播，ADC 至 S01 仍由前次閉環收據涵蓋。初版人工仲裁在 raw 末包中插入四個 legacy 字，已將測台換成板級 slice、switch 與 legacy observe 路徑，正式重組兩格通過。[原生掛載與封包終態](../results/ps_board_113_manager_shared_hold_sid1_027_003/QA.json) · [初版測台收據](../results/ps_board_113_manager_shared_hold_sid1_027_001/RECEIPT.json)

寫入單一整板放置結果根。候選沿用 `f3548686…` donor、`TimingClosure`、原 66 個 BRAM 分流與未套五條新例外的相同有效 XDC，配對同實體階段的 `19521b2f…`。保留 5 個本地 CLR 的全來源 max/min、兩個遠端 PRE 的定向與有效例外帳、既有 PFS、RXR、ADC→DAC、TX 和 UDP 固定檢查。[增量放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/manager_shared_hold_place/PLAN.json)

### TX 已 armed 與足量末字的復鐘取消

以收據版本實際編譯的 mailbox、owner、buffer 和 PFS 組成 RTL／原語測台。兩個 BRAM write enable 及實際地址以 RF 正緣取樣，FDPE 的 C 依實際 mount 接地。52 個無額外 reset 延遲且採用 2,887 ps 阻寫估值的案例中，23 個在復鐘後仍接受私有寫入，其中 20 個由第一緣開始、3 個由第二緣開始。這 52 案的私有前綴最多 17 字，沒有 commit、receipt、release 或輸出。另有刻意加 20 ns reset delay／多一拍 peer flight 的一案在第三緣首寫。無取消的對照完整交付 12,180 字，commit、receipt、release 各一次。[76 個取消案例與健康對照](../results/ps_board_113_tx_receipt_resume_edges_002/QA.json)

將停鐘前前綴換成 12,178／12,179 字後，原設計在四個無額外 reset 延遲案例中三個出現實際末字 write／commit／receipt，四個都無 grid release 或輸出。兩個加 20 ns 延遲的原設計案例分別已有四字及三字 grid 輸出。單將阻寫源從晚一個 CTRL 邊緣的 sticky fault 移到 `command_fault`，四個無額外延遲案例仍有一個末字 commit，0.2 ns 復鐘相位在加長 reset 的敏感性案例也仍輸出四字。這是保留原 BRAM 寫入與 receipt 的數位時間模型，尚無所有相位的 routed reset 傳播或 DAC 波形證據。提早一拍的診斷方向不足以獨立收案。[12 個末字案例及對照](../results/ps_board_113_tx_receipt_resume_last_001/QA.json)

用整板來源對上的 `tx_register_frontend` 送出完整 12 字 ARM，再由合法 AXI-Lite 全 strobe 的 `0x044=1` 取消。八案均有一次 AXI fire，與 `command_fault` 時刻相同。無外加 reset delay 的 0.2／3.8 ns 共四案重現三次末字 commit／receipt，grid release 及輸出均為零。等 12 ns 再復鐘的兩案均未接受寫入，兩個加 20 ns reset delay 的敏感性案例各有四／三字 grid 輸出。停鐘位置為可由實際暫存器契約到達的交易狀態。影響先確認於 BRAM 和 grid 控制；現有測台不含完整 OFDM／DAC 波形。[精確 TCR frontend 及八案](../results/ps_board_113_tx_receipt_resume_axi_001/QA.json)

先用二 bank、兩個 epoch、每 epoch 最多三格的離線模型探索 TX 發布裁決。把實際 LAST 凍結為私有交易，CTRL 依完整 epoch／sequence／bank 對保留的請求裁決，再由 RF 檢查同一交易才發布。746 個狀態、2,048 次轉移覆蓋同拍取消優先、舊 grant 跨 epoch、滿載背壓及退休同拍重用。模型另找到 36 個「CTRL 取消前已發 grant，RF 還沒收到停送」的轉移，因此此結構只能為尚未取得 grant 的格子建立順序。已發布／已獲 grant 的格子仍依本地停送門的實際傳播時間，且完整管線要驗證連續 DAC 和雙 bank 吞吐。這份模型用來決定交易邊界，尚未套入 RTL 或 XDC。[可達性與剩餘觀察窗口](../results/ps_board_113_tx_publication_order_model_001/QA.json)

CTRL 裁決子模組已在獨立 XSim 完成 14 筆請求／回覆。測項包含 nonce／epoch 高位差、錯 bank、重複 sequence、backpressure 下 reply 不變、同拍消費及替換、同拍取消優先、兩緣間的暖重置及停止後拒絕。新版 RTL 只保存於候選目錄，尚未接 RF 的 BRAM bank 或現有跨域通道。[獨立裁決收據](../results/ps_board_113_tx_publication_verdict_xsim_002/QA.json)

### Manager 改用有回授的本地解除

雙 PRE 單鏈的 placed summary 已保存為 `7ec017d5…`。兩個同 slice 的 PRE recovery 為 +1.356 ns，removal 各 −2.922 ns，由 UDP `source_hold_ff` 到 RF FDPE 的真實撤回邊緣限制。兩角連線都約 0.115 ns，removal 受 2.984 ns clock skew 主導。在固定時脈模型下，兩角共同增加資料延遲須至少 2.922 ns 才能補足 removal，但現有最差 recovery 只容許增加 1.356 ns。全板否決與固定量測仍以回讀收據為準。[保存的 placed 全時脈報表](../results/ps_board_113_manager_shared_hold_placed_001/work/placed_TIMING.rpt)

局部候選改用單一 `rf_stop_latch`，復用原 `rf_ack` 與兩級 `request_sync`。UDP 必須等 ACK 回來才撤回 `source_hold`。RF 要等後續 request 同步下降，才把 CE 打開一拍讓 D=0 解除。48 狀態／960 次轉移中 8 次可達 PRE 下降都在 CE 關閉時發生，所有狀態在模型時鐘恢復時可復歸。12 個原停鐘／epoch 逐案收據相同。原生 `7a314654…` 的 D 接 GND，PRE 唯一來源為 `source_hold_ff/Q`，CE 的 LUT2 INIT `4'h2` 對應 `rf_ack && !request_sync[1]`，Q 驅動五個真實 CLR。原生五個本地 CLR 最差 recovery／removal +3.606／+0.174 ns，CE 全來源定向 setup／hold 最差 +3.567／+0.168 ns。一個真實遠端 PRE 仍是 recovery −0.463 ns、removal +0.145 ns，工具列 CDC-15。尚待整板取證實際 PRE／CE 飛行、同步首級延遲及解除檢查，現行 XDC 保留。[邊緣模型](../results/ps_board_113_manager_local_clear_ce_model_001/QA.json) · [原生接點與 STA](../results/ps_board_113_manager_local_clear_ce_native_001/QA.json)

以同一板級 switch、legacy observe 與 SID1 掛載該單 PRE 原生網表。唯一替換 manager model，兩格各 97,440 B 與原 027 逐 byte 相同，descriptor／錯 slot ACK／停鐘持續 offer 等檢查均通過。新候選先取代雙 PRE 分支的後續局部評估順位，還需要在實體版樣本量測實際 PRE／CE 的時序。[單 PRE 的兩格回收](../results/ps_board_113_manager_local_clear_ce_sid1_027_001/QA.json)

### 雙 PRE manager 的配對放置終態

| Placed 參考 | Setup | Recovery | Hold | Removal | Pulse | WNS／TNS（ns） | WHS／THS（ns） |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| TX receipt `19521b2f…` | 19 | 14 | 3 | 0 | 0 | −3.302／−48.557 | −0.004／−0.010 |
| 雙 PRE manager `7ec017d5…` | 17 | 9 | 10 | 2 | 0 | −3.345／−34.016 | −2.922／−9.309 |

同 donor、有效 XDC 與 66 BRAM 分流一致。網表 cells／nets 匹配 99.81%／99.94%，放置後實際重用 cells／nets／pins 99.71%／99.31%／99.47%。全板保留 28、移除 8、新增 10 個負端點。原五個遠端 CLR 的 recovery 退出，現由 RF 本地解除，最差 recovery／removal +2.917／+0.118 ns。兩個遠端 PRE 新增 removal，各 −2.922 ns。八個新增 hold 中，`command_fault→peer_sync[0]/D` 從 −2.362 ns setup 改為 −2.843 ns hold，其餘為 RF FIFO restart、TX in-flight 與 nonce 短路徑。WNS 仍由 DAC `write_epoch_ready` 到 UDP ready 首級限制。CDC 逐項移除兩個 critical CDC-7、三個 CDC-15 及一個 CDC-3，新增一個 CDC-9，critical 22→20。[同階段收據及固定報表](../results/ps_board_113_manager_shared_hold_placed_review_001/QA.json) · [逐腳差異](../results/ps_board_113_manager_shared_hold_placed_review_001/FAILURE_DELTA.json) · [CDC 差異](../results/ps_board_113_manager_shared_hold_placed_review_001/CDC_DELTA.json)

ADC→DAC 固定 2,394 max／2,389 min 逐列一致，最差 +0.006／+0.104 ns。RXR 資料 D、UDP、RF、AGC 及 CFO 固定表保持。190 筆固定 TX 關係都保留，最差 +0.004／+0.067 ns 持平，部分實體延遲改變。基準回讀因 Python 路徑被清除停止，第一次補驗清單漏了一份固定端點輸入。恢復從相同 placed DCP 與已保存基準報表起步。Vivado 的完整補驗正常關檔，追加候選列後觸發 TSV 輸入身分檢查，離線逐一重驗 pins 及基準前綴，重用該次完整報表。兩個 reset alias 的附加查詢引用前一階段 post-opt，保留階段標記。[保存產物的補驗與身分](../results/ps_board_113_manager_shared_hold_placed_review_001/RECEIPT.json)

雙 PRE 版停止進入 routing，保留其局部可行與同版放置資料。後續實體候選為已通過 native 與同批兩格的單 PRE／本地 CE 結構。該候選需量測 UDP 的 `source_hold` 撤回、隨後 `stop_request` 下降、兩級 RF 同步及 CE 取樣的最早與最晚邊緣，再依實體 clock pair 審查單一 PRE 的可遮蔽區間。保留本地解除、非同步止動及原有效例外。TX 的獨立裁決須接實際末字交易、逐格核對回覆與連續吞吐。正式採用與回退仍為 012 routed38。

### 單 PRE manager 的同版 post-opt

只換 117 個實載子件中的 manager。DCP `e854da5c…` 保存並回讀後，全板 setup＋recovery 25→20，WNS 同為 −1.095 ns、TNS −16.690→−13.088 ns。固定 ADC→DAC、RXR、TX、UDP、RF、兩個 reset alias、原 44 個 TX 阻寫腳與有效 XDC 相同。CDC 移除兩個 critical CDC-7、三個原 CDC-15 與一個 CDC-3，新增一個單 PRE 的 CDC-15，critical 22→20。將 `source_hold → PRE`、`source_hold → stop_request/D、R`、request 的兩級同步及兩個 CE 來源逐一保留 max/min。此階段遠端 PRE 為 −0.658 ns recovery、−0.663 ns removal。五個本地 CLR 最差 +3.445／+0.035 ns，兩個 CE 定向最差 +3.406／+0.029 ns。第二同步級本地 hold 尚有 −0.055 ns，會在放置後辨別真實解除順序。沿用原 donor、原 66 BRAM 分流與原 XDC 啟動單一放置，重用精確同版基準報表。[同版 post-opt 與 14 條弧](../results/ps_board_113_manager_local_clear_ce_board_opt_001/QA.json) · [唯一放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/manager_local_clear_ce/PLACE_PLAN.json)

### TX 實寫末字與發布裁決

在實際兩個 bank 的 WEA 後記錄私有合法末字，保留原地址、資料、KEEP、TLAST 與停鐘阻寫。私有格占用 bank，完成格的 nonce、epoch、64-bit sequence 和 bank 由 XPM 送 CTRL。CTRL 同拍取消優先，RF 以完整回覆與即時本地 owner 狀態核對發布；只有發布才入 `committed` 及實際讀段。八個停止案例沿用原 AXI-Lite、PFS 及前綴。原有五次寫完末字均保留私有 seal，八案均無 commit／receipt／release／輸出，包含兩個人工延長 reset 的壓力案。健康三格實寫／讀回各 36,540 字，三次 seal、發布與完成，CP／DAC 握手 46,416／371,328 次。控制滿載後回壓 111,615 拍，第三格首字和第一格退休同拍，AXI END 生效。首跑的背壓使用 `$time` 卻無狀態觸發，鏡像 snapshot 核對確認首格已 grant、測台停在第八字。修成由 RF 週期計數後重跑通過。此為真實 AXI／owner／BRAM 與 XPM，後段 CP、DAC 先以完整尺寸握手驗證。[局部實體交易 XSim](../results/ps_board_113_tx_ordered_grid_xsim_002/QA.json)

原生 TX 子件 `e41bd7f1…` 保留頂層接腳、內含 XDC、44 顆 BRAM 幾何與接地 C 的 FDPE 阻寫。Vivado 將 token 資料映射至 RAM32M16，初版查詢假設 FD* 而停止。以同一已合成 DCP 補驗記錄 224 個 token RAM 資料／位址／使能 max/min，各最差 +0.720／+0.290 ns。RF 發布控制與 sealed-count 的共同限制仍為 `rf_ever`，14 層最差 setup +0.547 ns。193-bit request 與 194-bit reply 的來源與目的同位元腳均已對帳。原生預設 max-delay 為 1000 ns，板級需按三個捕獲週期的原始 19.200／12.207 ns 窗口，扣除相對時鐘到達、setup 與不確定度，並查兩總線 skew 和同步級 min。此階段保存假設及實際接點。原 027 的 ADC、AXM、OFDM／DAC 刺激計畫共用兩格，執行中。[原生 DCP 回讀](../results/ps_board_113_tx_ordered_grid_native_readback_001/QA.json) · [CDC 位元與捕獲窗口](../results/ps_board_113_tx_ordered_grid_cdc_contract_001/QA.json)

同一原生 TX 的兩個 XPM 通道另驗五個排序邊界。兩 bank 先後進入均獲完整回覆並照順序發布。在 CTRL 接收 request 同拍取消、兩緣間暖重置時各收到一個拒絕，RF 不發布。CTRL 已給 grant 之後，若 RF 本地否決在回覆到達前生效，或 RF 已換 epoch，兩案的原 grant 都不會安裝。這保留已發 grant 和 RF 觀察到本地停止之間的實際界線。[五個跨域順序案例](../results/ps_board_113_tx_ordered_grid_transport_cases_001/QA.json)

### 單 PRE 放置回讀與 CE 保留修正

| Placed 參考 | Setup | Recovery | Hold | Removal | Pulse | WNS／TNS（ns） | WHS／THS（ns） |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| TX 僅收據 `19521b2f…` | 19 | 14 | 3 | 0 | 0 | −3.302／−48.557 | −0.004／−0.010 |
| 單 PRE manager `9378c227…` | 18 | 9 | 16 | 1 | 0 | −3.345／−36.379 | −2.882／−4.241 |

原 66 個 BRAM 分流、有效 XDC、固定 ADC→DAC 2,394 max／2,389 min、RXR 私有資料 D、AGC／CFO、UDP 及兩個 reset alias 保持。190 個固定 TX max/min 最差仍為 +0.004／+0.067 ns，部分路徑的延遲有變。Donor 為 `f3548686…`，本次實際 `TimingClosure` 令放置採用 `Explore`、目標 0 ns。網表 cells／nets 匹配 99.81%／99.94%，放置後重用 cells／nets／pins 為 99.71%／99.32%／99.49%，正式路由覆蓋仍待 routing。[同階段收據](../results/ps_board_113_manager_local_clear_ce_placed_001/QA.json) · [本次實際 directive](../results/ps_board_113_manager_local_clear_ce_placed_001/placed/stdout) · [重用報表](../results/ps_board_113_manager_local_clear_ce_placed_001/work/placed_REUSE.rpt)

五個原遠端 CLR 退出違例，改由 `rf_stop_latch/Q` 本地解除，最差 recovery／removal +3.086／+0.026 ns。剩餘的一個遠端 PRE 精確量得 recovery／removal +1.317／−2.882 ns，後者以 2.994 ns clock skew 為主，資料延遲 0.224 ns。該下降邊緣可達，仍保留兩項 STA；既有 PRE 撤回與 CE 關閉的邊緣證據可供分析，物理時序仍待資格化。request 到 RF 同步首級是 −2.067／+0.077 ns，級間 +3.633／+0.102 ns，原 clocks 保留。新 16 個 hold 分屬 manager 六個和 TX 十個，保留 27、移除 9、新增 17 個負終點。CDC 由 2,325→2,320，critical 22→20，新增的是單 PRE 的 CDC-15 warning。這份 placed 停在比較階段。[解除逐弧與同步級](../results/ps_board_113_manager_local_clear_ce_placed_001/work/candidate/RELEASE_SEQUENCE.tsv) · [完整 removal](../results/ps_board_113_manager_local_clear_ce_placed_001/work/candidate/RELEASE_held_pre_min.rpt) · [負端點差異](../results/ps_board_113_manager_local_clear_ce_placed_001/FAILURE_DELTA.json) · [CDC 差異](../results/ps_board_113_manager_local_clear_ce_placed_001/CDC_DELTA.json)

`request_sync[1]→CE` 與 `rf_ack→CE` 的定向 hold 是 −0.067／−0.026 ns。一拍 CE 若漏取樣且 ACK 同時撤回，模型中等待 36 組復鐘邊緣仍無法解除。新候選以 RF 暫存器保留 CE，直到看到 latch 已清除或偵測下一個同步 stop request。模型覆蓋 66 個狀態、2,640 次轉移、128 次漏取樣壓力條件，16 次 PRE 撤回均保持 CE 關閉，正常取樣恢復後最晚 18 組邊緣復歸。原 12 個復鐘／epoch 案例逐案一致。Vivado 已保存 `cf66223b…`，離線回讀核對 16 組 LUT 輸入、原 PRE、五個 CLR 與直接 RF 暫存器驅動 CE。名目 register D 全來源 +3.734／+0.085 ns，register→CE +3.748／+0.097 ns。初次 Python 彙整將 timing startpoint 誤取為 Q 而停止，修正後沿用該次原生 DCP 與功能網表。漏取樣模型只檢查控制的恢復能力，仍需整板 max/min 及 PRE 物理簽核。[保留 CE 模型](../results/ps_board_113_manager_held_release_ce_model_001/QA.json) · [12 案回歸](../results/ps_board_113_manager_held_release_ce_xsim_001/QA.json) · [原生網表真值表及 STA](../results/ps_board_113_manager_held_release_ce_native_readback_001/QA.json)

保留式 CE 用同一實際 manager、AXI slice／switch 和 SID1／UDP 來源完成掛載。兩格各 97,440 B，SHA 仍為 `89ffb17e742d…`／`44586b7f1f31…`，短停鐘、持續 offer 與 descriptor／slot 判斷皆通過。這批是原 S01 資料經原生網表回收，TX 完整 027 聯測沿用獨立程序。已啟動單一同版 post-opt，只換 117 子件中的 manager，查遠端 PRE、保留式 CE 的三個來源與五個 CLR。[原生兩格與封包證據](../results/ps_board_113_manager_held_release_ce_sid1_027_001/QA.json) · [單子件比較計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/manager_held_release_ce/BOARD_PLAN.json)

保留式 CE 同版 post-opt 已收齊。DCP `d91c4db4…` 保留固定 ADC→DAC、RXR、TX、UDP、RF、reset alias、有效 XDC 與 44 個 TX veto 腳。相對一拍 CE，同為 20 setup＋recovery，WNS／TNS 同為 −1.095／−13.088 ns。CDC 變更集合相同，單 PRE 仍列 CDC-15 warning。新 CE 由 RF FDRE/Q 直接驅動。三個解除 D 來源與 CE 的 pre-place min 分別為 −0.053／−0.051／−0.054／−0.042 ns。五個本地 CLR 最差 +3.442／+0.036 ns，遠端 PRE −0.658／−0.663 ns，均保有原檢查。同 donor 放置使用原 66 BRAM 與 `TimingClosure`，驗收針對 CE 的短路徑、尚未資格化的 PRE 與固定各組。[完整 post-opt 回讀](../results/ps_board_113_manager_held_release_ce_board_opt_001/QA.json) · [同 donor 放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/manager_held_release_ce/PLACE_PLAN.json)

### 管理器 PRE 的實際解除來源

同步清空候選仍由 UDP FDPE 保持停鐘隔離，以 RF 同步清空回覆批准撤回，模型共 239 狀態與 19,120 次轉移，原 12 個復鐘結果逐案相同。原生 DCP `2c7732c3…` 去掉 RF PRE／CLR，但原生報告明確出現 15 個 CDC-1、14 個 CDC-13 及 1 個 CDC-10。來源係原 async hold 直接進 FIFO 寫入與 reset 資料路徑，RF FF 的 16 個新 D／CE 腳與 RAM primitive 目的腳均可見。這版停在子件，保留收據供取捨。[同步清空模型](../results/ps_board_113_manager_sync_flush_model_001/QA.json) · [原生扇入與 CDC](../results/ps_board_113_manager_sync_flush_native_001/QA.json)

本地 PRE 方案保留一個異步止動 FDPE 和五個本地 CLR。PRE 由同一 LUT2 的 `source_hold && !mask_pre` 驅動。RF 先升起本地 mask、下一拍才可送出 ACK，UDP 尚未撤回 source_hold 時 PRE 已由 RF 落下。RF local guard 保持到 CE 清除 latch 及 mask 復位後。二值模型覆蓋 56 狀態、4,480 次轉移，16 次 UDP 撤回均已遮蔽、64 次真實 PRE 下降均來自 RF、96 次遮蔽期間再斷言仍保持隔離。原 12 案逐欄相同，實際 UNISIM 兩個短重置案驗證復鐘後重入。本地 latch PRE 在解除 mask 時先上升，100 ps 後 Q 在模擬器中再度置高，這段 FIFO reset、write ready 和 read ready 都停用。原測台在 PRE 上升後 1 ps 即取 Q，且把冷啟動 PRE 邊緣混入暖重置計數。追加 trace 後修正測台，候選 RTL 相同。[可達邊緣模型](../results/ps_board_113_manager_pre_mask_model_001/QA.json) · [重入測試收據](../results/ps_board_113_manager_pre_mask_reassert_002/QA.json) · [原失敗 snapshot 的波形](../results/ps_board_113_manager_pre_mask_reassert_debug_001/WITNESS.vcd)

原生 DCP `3568cdfe…` 的 PRE LUT2 INIT 為 `4'h2`，I0 是原 UDP held Q，I1 是 RF mask Q。原生 CDC 無 critical，仍有一筆 source_hold 到 PRE 的 CDC-15 warning。本地真實 mask→PRE recovery／removal 為 +3.510／+0.218 ns，CE +3.742／+0.099 ns。遠端工具路徑 −0.538／+0.184 ns 繼續計時。初次彙整誤把 Vivado 的 `-rise_from`／`-fall_from` cell 選擇器當成 Q 資料邊緣，已沿用原完整 STA 對照兩者皆為 C 正緣、各自 Q 下降／上升並抵達 PRE 下降。正式約束需實證 mask 到 PRE 先於 ACK→UDP 撤回並持續跨過該訊號的最晚抵達，保留實際 RF recovery／removal、其他本地解除與非同步斷言。[原生 DCP、PRE 真值及兩角](../results/ps_board_113_manager_pre_mask_native_readback_001/QA.json)

| 映射的 Q 來源 | 邊緣與條件 | PRE 與隔離契約 |
| --- | --- | --- |
| UDP `source_hold_ff`，INIT1 | `permitn` 低時非同步置高 | mask 為低時立即斷言 PRE。mask 為高時本地 guard 已隔離資料。 |
| UDP `source_hold_ff` | UDP 正緣確認已送 request、收到同步 ACK 且舊 write ready 已撤回 | RF mask 已先置高，模型中這個 Q 下降全程維持 PRE 低。實體先後仍需物理證據。 |
| RF `mask_pre_reg`，INIT0 | RF 正緣見同步 request、latch 及 local guard 皆高 | 真實 PRE 下降，ACK 至早下一 RF 正緣。此本地 recovery／removal 保留。 |
| RF `mask_pre_reg` | RF 正緣見 request 與 latch 皆已低 | 本地 guard 仍維持隔離。若有新 source hold，PRE 重新上升。 |

將同一個本地 PRE 原生網表掛到 manager、實際 slice／switch、SID1 與 UDP 測試，兩格各 97,440 B，SHA 與原資料相同。板級單子件計畫已鎖定原 117 件清單與有效 XDC，保留全部 PRE 及 CE 檢查，核對 mask／ACK／兩級同步、UDP 退回至 RF 的 request、guard 及五個本地 CLR。等待目前唯一的保留式 CE 放置回讀結束。[掛載兩格](../results/ps_board_113_manager_pre_mask_sid1_027_001/QA.json) · [同版比較計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/manager_pre_mask/BOARD_PLAN.json)

### 保留式 CE 放置終態

| Placed 參考 | Setup | Recovery | Hold | Removal | Pulse | WNS／TNS（ns） | WHS／THS（ns） |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 一拍 CE `9378c227…` | 18 | 9 | 16 | 1 | 0 | −3.345／−36.379 | −2.882／−4.241 |
| 保留式 CE `f723d105…` | 18 | 9 | 8 | 1 | 0 | −3.345／−36.379 | −2.896／−3.201 |

實際相同 `f3548686…` donor、`TimingClosure`、有效 XDC 與 66 個 BRAM 分流。保留 33、移除 11、新增 3 個負端點。退出 3 個 manager hold 及 8 個 TX hold，新增 3 個 TX 同域 hold。新的 RF 暫存器→CE 為 +3.557／+0.167 ns，三個 RF 本地解除暫存器輸入為 +3.539 ns 以上，hold 分別 +0.060／+0.101／+0.116 ns。五個本地 CLR +2.882／+0.142 ns，保留原兩種檢查。單一活躍遠端 PRE 為 +1.329／−2.896 ns，removal 仍有實體違例。ADC→DAC、RXR、UDP、RF、AGC／CFO 固定表相同，CDC 違例差集相同。Cells／nets 網表匹配 99.81%／99.94%，實際 placed 重用 cells／nets／pins 99.69%／99.28%／99.47%。這版停在 placed，已啟動本地 PRE 方案的單子件整板 post-opt，全部遠端及本地 PRE 檢查保留。[保留式 CE 固定端點](../results/ps_board_113_manager_held_release_ce_placed_001/QA.json) · [解除逐弧](../results/ps_board_113_manager_held_release_ce_placed_001/work/candidate/RELEASE_SEQUENCE.tsv)

### TX 實寫後發布的完整 027

原 ADC 刺激與捕獲時刻維持，PSS、ADC SSB、FFT 與 RXR 追蹤逐列相同。原生 TX 子件 `e41bd7f1…` 對應的實際 RTL 完成 24,360 個 grid、30,944 個 OFDM 和 247,552 個 DAC 字，三階段 payload 與 KEEP／TLAST／trigger 均逐字相同。Grid 輸入時刻保持，OFDM／DAC 輸出固定晚 17 個 RF 週期。DAC 連續 247,551 個字間隔全為一拍，同時見 16,530 筆 FFT 事件。原兩格各 97,440 B、24 個 datagram、29 個 FCS，兩格 raw SHA 與既有 6 CB、2 TB CRC 及 JPEG 1／11 的解碼原始輸入完全相同。已核對 TB／JPEG 保存檔 SHA，沿用原 Host 成果。板級計畫只換 TX 子件，保留既有時序約束，查 387 個資料 max/min、8 個握手首級報告與 16 個級間 max/min。等待當前單一整板程序空出。[原 027 收據](../results/ps_board_113_tx_ordered_grid_027_001/QA.json) · [完整節拍比較](../results/ps_board_113_tx_ordered_grid_waveform_cadence_001/QA.json) · [Host 身分對帳](../results/ps_board_113_tx_ordered_grid_waveform_cadence_001/HOST_BINDING.json)

### 本地 PRE 板級 post-opt 終態與下一次放置

只換 117 件中的 manager，DCP `b6d403c6…`。經回讀有 20 個 setup＋recovery，WNS／TNS −1.095／−13.163 ns，同階段保留式 CE 為 −1.095／−13.088 ns。固定 ADC→DAC、RXR、TX、UDP、RF、兩個 reset alias、44 TX veto 與有效 XDC 保持。CDC 差集與保留式 CE 一致。真正本地 PRE recovery／removal +3.349／+0.079 ns，五個本地 CLR 最差 +3.439／+0.038 ns。遠端 PRE 兩種檢查保留，為 −0.733／−0.624 ns。mask→ACK min −0.062 ns 是 pre-place 估值。後續同 donor 放置將對帳與 ACK 及兩時脈同步的實際順序，也保留 CE、本地 CLR 與 PRE 的 setup／hold／recovery／removal。[本地 PRE 逐弧與固定路徑](../results/ps_board_113_manager_pre_mask_board_opt_001/QA.json) · [同 donor 放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/manager_pre_mask/PLACE_PLAN.json)

TX 板級查詢已用同一保存子 DCP 真實執行，387 位保留 max 與既有約束排除的 min 資料飛行，另有 8 個首級及 16 個級間 max/min。原生預檢只核對範圍與實際時序報表可取得。按已通過原 027 的同一 TX 子件啟動唯一整板 post-opt。保留原 XDC，量測實際板級 clocks 及握手、資料與 TX 寫入範圍。[原生查詢預檢](../results/ps_board_113_tx_ordered_grid_cdc_scope_precheck_002/QA.json) · [TX 單子件計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/BOARD_PLAN.json)

### TX 板級捕獲與 watchdog 的比較

只換實際通過原 027 的 TX 子件，完整 post-opt DCP `9a7cf619…`。板級原廠 XPM 兩個 max-delay 均為 **4.069 ns**，強於原生的 1000 ns 預設值及本地試算的 12.800／8.138 ns。兩組資料實接 193／194 位，max 最長均 0.262 ns、最差 slack +3.832 ns。原約束排除這 387 條 CDC min，最短實際飛行估值均 0.133 ns。原 XDC 只新增兩個原廠 max-delay、兩個 payload CDC-15 waiver 與四個首級限定 false path。CDC 新增四筆資訊級首級，critical 維持 22。同一 PFS 解除 CLR 有一列 CDC-12 來源換列，從 watchdog armed 換為 first heartbeat，保留既有檢查。[同版 CDC 與有效 XDC](../results/ps_board_113_tx_ordered_grid_board_opt_001/QA.json)

同一 DCP 補驗第三同步級至目的 CE、目的 req 至 CE 撤回及來源 req 至保留 CE。387 位的三組本地 max/min 共 2,322 筆均非負。兩組第三級至目的 CE 最差 setup／hold 分別為 +5.690／+0.076 ns 與 +3.345／+0.077 ns。記憶體試算保留 4.069 ns max-delay，只加入兩個精確 bus-skew 群組。193／194 位的未放置 skew 均 0.409 ns，實際繞線後仍須重查。[全位捕獲和 bus-skew](../results/ps_board_113_tx_ordered_grid_capture_board_opt_001/QA.json)

全板同階段 setup＋recovery 25→47，WNS 同為 −1.095 ns，TNS −16.690→−19.792 ns。新版本 34 setup、13 recovery，47 個負終點全部對帳。21 個新增的 watchdog `wait_cycles/R` 都是 −0.149 ns。代表起點為原本地 release 第二級，路徑經 profile、core permit、同拍發布脈衝等 15 個 LUT 層，3.940 ns 中 3.226 ns 為未放置連線估值。其餘固定 ADC→DAC、RXR、UDP、RF 和 reset 逐列一致。95 組固定 TX 腳及時脈相同，setup 最差 +0.661→+0.540 ns，min 最差均 −0.048 ns，負 min 12→15。[47 個負終點](../results/ps_board_113_tx_ordered_grid_capture_board_opt_001/work/TX_BOARD_MAX_ENDPOINTS.tsv)

將 watchdog 清零條件收斂為 `rf_reply`。逐項核對真實連接可知 grid commit 必有此回覆。若有回覆而未發布，原條件已同拍鎖存 sticky fault，之後計數器無法影響輸出。1152 個代表轉移中，22 個計數值差異都在同拍 fault 後；正常計數、超時與 fault 邊界保留。原 8 個停止及 3 格連續案例逐項相同。相同原生 wrapper 只變更此 RTL，子 DCP `ef8d3cf6…` 保留 44 BRAM、接地寫入阻擋與 XDC。初次查詢把 3 個實體暫存器複本算入 21 位邏輯計數，已唯讀重開原保存的兩份子 DCP 補驗。相同零延遲 RF config 入口到 R 的最差 setup +0.281→+1.936 ns，15→8 層；所有來源到 R +0.037→+1.692 ns，全部本地輸入的最差 hold 維持 +0.069 ns。已保存同階段板級比較計畫。[等價證明](../results/ps_board_113_tx_wait_receipt_equivalence_001/QA.json) · [原生配對](../results/ps_board_113_tx_wait_receipt_native_readback_001/QA.json) · [整板計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/BOARD_PLAN.json)

### 本地 PRE 已啟動同 donor 放置

先從保存的 post-opt 逐弧報告，按 mask→ACK→UDP 撤回與撤回→request→RF CE→mask 開啟的實際暫存器邊緣對帳。各本地週期扣除較不利的 clock-pin skew 與 uncertainty，再扣 PRE 全段飛行。兩個條件式窗為 15.713／20.909 ns。這份未放置估值仍有七段本地路徑的 min 為負，尚不能認定實際同拍行為。TX 板級補驗已終止，依原計畫啟動唯一的本地 PRE 同 donor 放置，保留所有有效檢查，放置後沿用同一彙整器。[post-opt 遮蔽順序](../results/ps_board_113_manager_pre_mask_board_opt_001/NORMAL_HANDOFF.json) · [放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/manager_pre_mask/PLACE_PLAN.json)

### 本地 PRE 的雙重短重置與 FIFO 資料驗證

用同一份 post-opt 的 PRE 下降路徑估值，分別把 `source_hold` 的 205／441 ps 與 RF mask 的 204／450 ps 套入功能模型。四組延遲各測第二次短 reset 相對 mask 開啟的 −3.000 至 +3.000 ns，間隔 0.500 ns。首個 reset 在 RF 停鐘期間發生。52 案均完成兩次來源撤回、兩次本地 PRE 下降及新 epoch 復歸，隔離期間沒有 FIFO resetn 或讀寫 ready 提前放行。再以同四組延遲重跑原 FIFO／AXI descriptor 12 案，48 案的寫入、讀出、末字、完成及 credit 與原逐案帳本相同。延遲是作用於模擬模型的離散取點，實際 assertion 的上升弧、繞線角落與實體取樣仍待量測。[52 案相位驗證](../results/ps_board_113_manager_pre_mask_phase_board_opt_001/QA.json) · [48 案 FIFO／descriptor](../results/ps_board_113_manager_pre_mask_phase_fifo_board_opt_001/QA.json)

### 本地 PRE 同 donor 放置終態

| 同 donor placed 回讀 | Setup | Recovery | Hold | Removal | Pulse | WNS／TNS（ns） | WHS／THS（ns） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 保留式 CE `f723d105…` | 18 | 9 | 8 | 1 | 0 | −3.345／−36.379 | −2.896／−3.201 |
| 本地 PRE mask `496ac269…` | 18 | 9 | 7 | 1 | 0 | −3.345／−36.385 | −2.852／−3.104 |

本次只換 manager，延用 `f3548686…` 與 66 個 BRAM 分流。放置實際為 `TimingClosure`／`Explore`、目標 0 ns，cell／net 網表匹配 99.81%／99.94%，放置後 cells／nets／pins 重用 99.69%／99.30%／99.48%。放置計畫的 `hypothesis` 文字沿用了舊 TX 範本，實載變更由 post-opt 子件清單、placed 輸入 SHA 與實際 PRE／CE 接腳對帳。有效 XDC 無逐項變更。ADC→DAC 固定 4,783 筆完全相同。RXR、AGC／CFO、UDP、本地 RF 與兩個 reset alias 固定表保持。190 筆固定 TX 仍為同腳位，最差 +0.004／+0.067 ns，部分延遲有變。相對原收據版 placed，CDC 移除兩筆 critical CDC-7、三筆 CDC-15 與一筆 CDC-3，新增一筆單 PRE CDC-15。[完整回讀](../results/ps_board_113_manager_pre_mask_placed_001/QA.json) · [實載子件](../results/ps_board_113_manager_pre_mask_board_opt_001/LOADED_CHILDREN.json) · [重用](../results/ps_board_113_manager_pre_mask_placed_001/work/placed_REUSE.rpt) · [CDC 差異](../results/ps_board_113_manager_pre_mask_placed_001/CDC_DELTA.json)

五個原遠端 CLR 在本地解除，最差 recovery／removal +2.913／+0.119 ns。RF mask→PRE +3.507／+0.179 ns，RF CE +3.600／+0.073 ns。與保留式 CE 比較，違例保留 33、移除 3、增加 2，變動均為同域 hold。最差 setup 仍為 manager `write_epoch_ready`→UDP 首級 −3.345 ns，最差一般 hold 為 RF FIFO→`write_epoch_ready` −0.159 ns。遠端 `source_hold`→PRE 同腳保留 +1.285 ns recovery、−2.852 ns removal。已量取的本地遮蔽交接弧均非負，扣掉 PRE 觀測延遲後兩段條件式間隔為 15.523／21.236 ns。[逐腳負端點](../results/ps_board_113_manager_pre_mask_placed_001/work/candidate.FAILURES.tsv) · [PRE／CE 全部弧](../results/ps_board_113_manager_pre_mask_placed_001/work/candidate/RELEASE_SEQUENCE.tsv) · [交接預算](../results/ps_board_113_manager_pre_mask_placed_001/NORMAL_HANDOFF.json)

用 placed 的實際報表取點，再完成 52／52 相位與 48／48 FIFO／descriptor。遠端兩個觀測為 fast recovery 240 ps 與 slow removal 244 ps，以資料延遲排序供模擬；本地兩點為 175／379 ps。這兩類取點都保留角落身分，且屬解除弧。維持 PRE 候選供後續實繞驗證，遠端撤回例外及真實 assertion 實繞時序仍待審。上一個整板回讀已終止，已啟動單行 TX watchdog 的同階段整板比較。[placed 相位回歸](../results/ps_board_113_manager_pre_mask_phase_placed_001/QA.json) · [placed FIFO 回歸](../results/ps_board_113_manager_pre_mask_phase_fifo_placed_001/QA.json) · [TX 比較計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/BOARD_PLAN.json)

局部 CE、保留式 CE、PRE mask 三份 placed 收據的 `reference_placed` 沿用了較早的 `6bb80c7e…` 欄位。重新核對每版各 23 份複製輸入的 SHA、原報表及流程收據，實際計算差集與 STA 比較的來源均為 **`19521b2f…`**。三版保留原收據，引用更正後的來源。共同實體 donor 仍為 `f3548686…`。[基準身分查核](../results/ps_board_113_manager_placed_reference_audit_001/QA.json)

### TX watchdog 到期邊緣的 XPM 雙版比對

兩份實際編譯 RTL 各用原廠 XPM，逐拍比對發布、bank、回覆及黏滯 fault。CTRL 停鐘且無回覆時，兩版在實際設定的第 1,048,576 拍同時觸發 timeout。另四案用 128 拍門檻及可停 CTRL 時脈，讓真實回覆落在目標 RF 緣。有效回覆於到期同拍發布一次。拒絕於同拍鎖 fault，只有此時兩版內部計數不同。晚一拍的 grant 無法發布，暖重置於到期同拍清除 pending。這是局部 XPM／watchdog 功能證據，整板捕獲由實體報表補收。[5 案逐拍帳本](../results/ps_board_113_tx_wait_receipt_deadline_001/QA.json)

### TX watchdog 整板 post-opt 終態

117 個實載子件僅更換 TX，保存 `a691b8fb…`。相對原實寫後發布的 `9a7cf619…`，全板 setup＋recovery **47→26**，WNS 同為 −1.095 ns，TNS −19.792→−16.665 ns。實際 21 個 `wait_cycles/R` 腳的定向與全來源 setup 最差均為 **+1.506 ns**，代表路徑 15→8 層。定向 hold 最差 +0.353 ns，全來源最差 +0.100 ns。此階段的整板 min 仍含未放置估值。[post-opt 終態](../results/ps_board_113_tx_wait_receipt_board_opt_001/QA.json)

387 位 payload、8 筆首級及 16 筆級間報表逐列相同，兩向 payload max 最差 +3.832 ns。固定 ADC→DAC、RXR、UDP、RF 及 reset 守門保持。95 組固定 TX max 最差 +0.540→+0.515 ns，min 95 組全等，仍有 15 個未放置負 min。8,245 行 XDC 的 165 行差異僅為 `create_waiver` timestamp。CDC 2,329 筆含 22 筆 critical；同一 DAC CLR 的一筆 CDC-12 由 first heartbeat 改報 armed。放置計畫保留這兩來源的真實扇入及兩角檢查。已從同一 DCP 啟動唯讀補驗，核對完整負端點、2,322 筆捕獲與試算 skew。[實載與固定表對帳](../results/ps_board_113_tx_wait_receipt_board_opt_001/PAIRED_GUARDS.json) · [CDC 差集](../results/ps_board_113_tx_wait_receipt_board_opt_001/PAIR_CDC_DELTA.json)

唯讀補驗終收。26 個保留端點逐列相同，為 13 setup、13 recovery。移除的 21 個全為 watchdog R，新增為零。2,322 筆捕獲、387 筆時脈綁定與試算資料路徑表逐列相同。本地捕獲最差 setup／hold +3.311／+0.076 ns，兩向 193／194 位試算 skew 仍各 0.409 ns。試算只在記憶體加兩組 skew 檢查。依功能及守門證據，選用單行修正版，啟動唯一的同 donor 放置。沿用 `f3548686…`、`TimingClosure` 及 66 個 BRAM 分流，保存 `19521b2f…` 的實體對照。放置將查同一等待腳與捕獲範圍、DAC CLR 的兩個實際來源及完整 STA，後續以實繞報表簽核。[端點差集與捕獲](../results/ps_board_113_tx_wait_receipt_board_compare_001/QA.json) · [放置計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/PLACE_PLAN.json)

### TX 放置初報與 UDP 同域序號路徑

`place_design` 與 DCP 儲存已完成，直接初報為 57 setup／recovery、137 個 min 負端點、0 pulse，WNS／TNS −3.302／−46.968 ns，WHS／THS −2.824／−17.258 ns。Raw 同域 min 分組為 RF 111、UDP 25，另有 UDP→RF 的 `ctrl_poison` 同步首級 −2.824 ns。RF 的代表同域路徑由 `rf_token` 起算至 XPM 來源資料 D，最差 −0.319 ns。UDP 新增 24 個同域 setup 中，報表的最差代表為 AXM `window_id[22]` 經 TCC 前端、同拍取消及 verdict，到 `next_sequence_reg[4]/CE`。−0.054 ns 路徑有 18 層，資料 6.054 ns 含 1.650 ns 邏輯及 4.404 ns 連線，時脈偏斜 −0.294 ns。正式端點數以同一 placed DCP 重開回讀結算。[放置初報](../results/ps_board_113_tx_wait_receipt_placed_001/work/placed_TIMING.rpt) · [實體重用報告](../results/ps_board_113_tx_wait_receipt_placed_001/work/placed_REUSE.rpt)

初報的 UDP 同域序號路徑有局部備案。把原 verdict 邊緣的 `request_accepted && grant` 鎖存成一位元事件，寬序號由前一拍的事件推進。緊鄰下一個請求仍可讀到已推進的序號。同拍 cancel、token、reply valid 均留在原裁決邊緣。實際編譯兩份 RTL 的局部逐拍對照共 78 筆回覆，包含連續 66 格、錯 nonce／epoch／seq／bank、回覆背壓接同拍 cancel、拍間暖重置及 64 位耗盡。此版保留為局部備案，待完整 placed 對帳判斷是否需要合成。[局部等價收據](../results/ps_board_113_tx_verdict_advance_module_001/QA.json)

繞線工具已準備從相同 TX 子件收齊 387 位 payload、2,322 筆本地捕獲、兩角同源時脈分支與同步拓撲，並扣除 SDF 的實際接收 setup／hold。輸出剩餘時間給時脈不確定度，保留有效 XDC 與類比取樣簽核界線。RXR 的既有 12 案會核對同一子件、兩段來源／目的／時脈及 max/min 傳播。相同時重用，改變時用新延遲重跑。比較流程已用先前保存的 raw routed 產物確認可走重用分支。[繞線量測](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/route.py) · [RXR 取消重用與回歸](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/rxr_replay.py)

放置保存 `a2eaec74…`。重開成功並完成原固定端點、44 個阻寫腳、全板時序與 CDC 報告。最後執行端點分群時，Vivado 清除 `PYTHONPATH`，子程序載入 `helix_isac` 失敗。補驗先從完整報表離線重建分群輸入，再重開同一 DCP 查缺少的端點、捕獲、watchdog 與 DAC CLR。此補驗已啟動，原放置不重跑。[原工作收據](../results/ps_board_113_tx_wait_receipt_placed_001/RECEIPT.json) · [唯讀補驗計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/PLACED_READBACK_PLAN.json)

### TX 放置正式回讀與單次繞線

| 同 donor placed 回讀 | Setup | Recovery | Hold | Removal | Pulse | WNS／TNS（ns） | WHS／THS（ns） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TX 僅收據 `19521b2f…` | 19 | 14 | 3 | 0 | 0 | −3.302／−48.557 | −0.004／−0.010 |
| TX 實寫後發布與 watchdog `a2eaec74…` | 43 | 14 | 137 | 0 | 0 | −3.302／−46.968 | −2.824／−17.258 |

補驗用 byte 相同的 placed DCP，沿用前次已完成的報表。全部負端點保留 32、移除 4、新增 162。25 個新增 setup 均為同域，含 24 個 AXM→序號 CE 與一個 RF `cp_completed[9]`→`owner_allows_commit/D` −0.001 ns。137 個新 hold 為 RF 同域 111、UDP 同域 25、UDP→RF 首級 1。同域含 53 個 `rf_token`→XPM source D、14 個 `reply_hold`→XPM source D、13 個 watchdog D 回授。跨域的 `ctrl_poison`→`ctrl_sync[0]` hold 為 −2.824 ns，原先限制同一腳的 setup 已退出。此路徑仍維持原時序檢查。[逐腳差集](../results/ps_board_113_tx_wait_receipt_placed_readback_001/FAILURE_DELTA.json) · [依路徑共因分組](../results/ps_board_113_tx_wait_receipt_placed_readback_001/PLACED_RESIDUAL_GROUPS.json)

21 個 watchdog R 腳的全來源 setup／hold 最差 +1.012／+0.188 ns。387 位 payload 的 4.069 ns max-delay 最差兩向 +3.500／+3.353 ns，2,322 筆本地捕獲／保留最差 +2.674／+0.078 ns，16 個同步級間最差 +3.742／+0.068 ns。固定 ADC→DAC 4,783 筆裕量保持，全數非負；固定 190 筆 TX 最差 +0.004／+0.054 ns。AGC、CFO、原 66 個 BRAM 分流及實際 DAC CLR fan-in 對帳通過。相對 TX 僅收據 placed，原廠兩個新 XPM 各攜帶 max-delay、waiver 及兩個首級例外，總計八條新增 XDC，CDC 增加四筆首級資訊。cells／nets 網表匹配 98.87%／99.68%，放置後實際 cells／nets／pins 重用 98.50%／97.97%／98.10%。[正式回讀](../results/ps_board_113_tx_wait_receipt_placed_readback_001/QA.json) · [CDC 差異](../results/ps_board_113_tx_wait_receipt_placed_readback_001/CDC_DELTA.json)

現有 capture／watchdog 守門及同版功能證據已支持一次完整繞線，目的為驗證 137 個 hold 和 25 個新 setup，並取得本版 payload、CDC、阻寫與取消實際傳播。已啟動唯一的 `TimingClosure` 路線，延用原實體 donor、66 個 BRAM 分流與 ADC valid 的 21 PIP。保留 UDP 序號推進的局部備案，待實繞確認 24 腳是否仍受同一邏輯限制才決定採用。比較參考為未另套五條窄範圍更新的 TX 僅收據 routed。正式採用維持 012 routed38。[單次繞線計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/ROUTE_PLAN.json)

### 停鐘前已獲 CTRL grant 的實際交易

本次以實際 AXI TCR、PFS、原生 TX publication watchdog 及兩個 XPM 通道，先寫完並私有封存一格，再讓 CTRL 在 RF 停鐘時授權。從回覆送出後前進 0、2、4 個 RF 緣，發出合法 AXI cancel，再於 0.2、3.8 或 12 ns 復鐘。取前版的 5.210 ns fault、2.887 ns 阻寫估值做敏感性量測。18 案均無新 BRAM 寫入。無額外 reset 延遲的 9 案中，2 案安裝先前的 grant，全部零 grid 輸出。加 20 ns reset 延遲時，9 案有 5 案交付 1 至 4 個 grid words，其中 2 案在既有寫入 veto 已生效後才安裝 grant。首跑因測台把 `grid_release` 當成整格完成而早停。實際 `grid_release` 是首字握手，修正檢查後在新目錄重跑，保留原收據。[18 案與完整時序](../results/ps_board_113_tx_wait_receipt_stopped_grant_002/QA.json) · [首跑收據](../results/ps_board_113_tx_wait_receipt_stopped_grant_001/RECEIPT.json)

在獨立候選的 `grid_commit` 加入既有 `permit`，讓本地阻寫 veto 也擋住新的發布。18 案配對中準確阻止兩個 veto 生效後才發布的案例。其餘三個先發布、後遇 veto 的人工延遲案例仍交出少量 grid words。無額外延遲的 9 案保持原結果。另回歸原 8 個取消案例及 3 格健康連續流，36,540 個 grid words、371,328 個 DAC 握手和滿載退休重用帳本逐項相同。此為局部功能候選，現存整板 APR 繼續使用原本 watchdog 版。觸發新發布的實際 veto 物理時序與現有 grid→OFDM／DAC 停止仍待查。[停鐘配對](../results/ps_board_113_tx_wait_receipt_publication_veto_stopped_001/QA.json) · [連續資料回歸](../results/ps_board_113_tx_wait_receipt_publication_veto_normal_001/QA.json)

已將同板 scoped SDF 的兩角阻寫窗腳本擴成復鐘第 1 至第 5 緣，保存 CTRL capture 的實際 setup／hold 與假設，舊 `a42ab780…` 的第 3／4／5 緣算式逐項核對一致。用第 1 緣至第 5 緣的實際裕量決定哪些見證還需要重播。新 TX 測台的路徑注入可直接讀實繞 `command_fault/Q`→`peer_sync[0]/D` 的 SDF 連線延遲及同一版本 44 腳阻寫界線。舊保存 SDF 已驗到快角 min 2,534.0 ps、慢角 max 5,131.5 ps，另保留 STA 含 C→Q 的值。新候選的 SDF 測量仍隨正在執行的整板繞線。[逐緣阻寫計算](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/stop_aperture.py) · [實繞延遲重播](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/stopped_grant/routed.py)

### TX 實寫後發布與 watchdog 的完整繞線

同一 run 已成功完成 `route_design`，保存 DCP `43356995ef57f1ac6db31815bc8da1765ddaedf39016168fd7e85854a65e0540`。280,078 條可繞網路全部完成，零 routing errors。實際用 `TimingClosure` 覆寫命令的 `NoTimingRelaxation`，採 `Explore` 及 0 ns 目標，與原始收據版一致。網表匹配 cells／nets 為 98.87%／99.68%，繞線後實體重用 cells／nets／pins 為 98.41%／97.75%／91.88%。117 個實載子 DCP 只換 TX owner，原 66 個 BRAM 分流及 ADC valid 的 21 個 PIP 均確認保留。[路由狀態](../results/ps_board_113_tx_wait_receipt_routed_001/work/ROUTE.rpt) · [實際重用](../results/ps_board_113_tx_wait_receipt_routed_001/work/routed_REUSE.rpt) · [工具記錄](../results/ps_board_113_tx_wait_receipt_routed_001/route/stdout)

| Routed 同 donor 與原有守門 | Setup | Recovery | Hold | Removal | Pulse | WNS／TNS（ns） | WHS／THS（ns） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TX 僅收據 `a42ab780…` | 13 | 14 | 0 | 0 | 0 | −2.957／−47.104 | 0.000／0.000 |
| TX 實寫後發布與 watchdog `43356995…` | 1,002 | 14 | 0 | 0 | 0 | −2.957／−269.943 | 0.000／0.000 |

新 DCP 的 1,016 個負端點按實際 clock pair 對帳，其中 DAC／ADC／UDP 同域 setup 分別為 868／6／115。最差全板仍是既有 manager ready 首級。DAC 的一個代表退步是 `rf_dac_clock_valid_reg`→OFDM FIFO 同步 set 腳，−1.088 ns，零 LUT 層，4.864 ns 資料延遲中 4.785 ns 為連線，實際共用網路扇出 13,977。固定 ADC→DAC 的 2,394 max 與 2,389 min 均保持非負，最差 +0.006／+0.104 ns。其餘端點差集及本版兩角取消依這份保存的 DCP 與報表繼續。正式採用維持 012 routed38，帶五條窄範圍約束的原收據版 `8b664c77…` 維持離線比較參考。[原始參考 QA](../results/ps_board_113_tx_commit_receipt_only_routed_001/QA.json) · [新實繞時序報表](../results/ps_board_113_tx_wait_receipt_routed_001/work/TIMING.rpt) · [時脈分組](../results/ps_board_113_tx_wait_receipt_routed_001/work/GROUPS.tsv)

有效 XDC 保留全部原有命令，新增兩個 payload max-delay、兩個 waiver 與四個 XPM 首級限定例外。CDC 只新增四個 handshake 首級的資訊級 CDC-3，其他報表列保持。[有效 XDC](../results/ps_board_113_tx_wait_receipt_routed_001/work/EFFECTIVE.xdc) · [CDC 報表](../results/ps_board_113_tx_wait_receipt_routed_001/work/CDC.rpt)

逐腳差集保留原 27 個負端點，新增的 989 個全部為同域 setup。DAC 的 868 個分成 profile guard `faults_reg[7]` 的 684 個、共用 `rf_dac_clock_valid_reg` 的 181 個、mailbox 回覆同步後的 3 個。Profile 最差到 RAMB `ENARDEN` 為 −0.624 ns、9 層、3.761 ns 資料延遲。UDP 的 115 個全部由 AXM `window_id_reg[22]` 發起，最差到 `context_nonce_reg[44]/CE` 為 −0.190 ns，原 placed 的 24 個序號 CE 皆仍為負。ADC 的 6 個包含 FFT→producer fault 及其相鄰控制的 5 個，最差 −0.186 ns，另 1 個為 reservation cookie→stopping，−0.011 ns。這些群組支持保留 watchdog 的局部證據，暫停此版整板採用。只改序號 CE 的備案覆蓋 24 個已知端點，AXM 裁決還須處理其餘 91 個 UDP 端點。[全數 1,016 筆時序](../results/ps_board_113_tx_wait_receipt_routed_001/work/FAILURES.tsv) · [完整展開路徑](../results/ps_board_113_tx_wait_receipt_routed_001/work/FAILURES.rpt)

整板繞線與後續完整測量合計 2／2 真正工具終態。原 95 個固定 TX max 有 80 個負裕量，最差 −0.546 ns，95 min 最差 +0.054 ns。AGC 的 64 組 RFDC 及 6,936 組 CFO 最差仍為 +1.860／+0.695 與 +0.353／+0.483 ns。UDP IP／gateway 的兩組 skew 保持 1.475／0.630 ns。RXR 子件 `5b1340e7…` 相同，四列取消兩段的起點、終點、時脈及延遲完整相同，沿用原 12 案零 grant／零封包。[完整 QA](../results/ps_board_113_tx_wait_receipt_routed_001/QA.json) · [同源取消證據](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/RXR_CANCEL_DECISION.json)

21 個 watchdog R 腳 setup／hold 最差 +0.389／+0.415 ns。新 XPM 的 193／194 位 4.069 ns max-delay 最差 +2.346／+2.888 ns，原 STA 的首級 min 依原廠範圍維持 ignored。2,322 筆 CE 與 16 筆同步級間按方向合併的最差 setup／hold 為 +1.748／+0.069 與 +0.826／+0.069 ns。原 XDC 以外的 bus-skew 試算量得 1.845／1.240 ns，各低於試算值 12.800／8.138 ns。首次 Python 把 Tcl 單元素外層大括號當成腳名，誤判八個同步級間的拓撲。重用原八筆確定每一個 Q 只接預期次級 D，兩級皆為 ASYNC_REG。數位條件與兩角時脈裕量已量出，全部相位的 CDC 尚待資格化。[兩角時脈與級間修正](../results/ps_board_113_tx_wait_receipt_routed_001/ORDERED_CAPTURE_ALLOCATION_READBACK.json) · [bus-skew 試算](../results/ps_board_113_tx_wait_receipt_routed_001/work/TRIAL_BUS_SKEW.rpt)

兩角 SDF 量到 44 個阻寫腳完整傳播，快／慢角上界 2.1009／3.2273 ns。對預定首次寫入在復鐘第 4／5 緣的情況，含時脈孔徑的最差相位零下限為 +1.2872／+5.3562 ns。前 3 緣仍沒有同樣保證。原下一個 CTRL 緣的 sticky 捕獲假設本版未滿足，因此保留條件式結果。以本版 Q→D 2.489／5.119 ns 以及兩角 veto 上界重跑 36 案，全部零新寫入。正常功能 reset 的 18 案零 grid 輸出，4 案可見發生在先的合法發布。人工延後 reset 20 ns 的 18 案有 9 案各交出 1 至 4 個 grid words，其中 3 案在本地 veto 生效後才發布。這是 grid→OFDM 的數位見證，實際 PFS／DAC 停止孔徑尚待資格化。[逐緣實繞界線](../results/ps_board_113_tx_wait_receipt_routed_001/TX_STOP_EDGE_BOUND.json) · [36 案回歸](../results/ps_board_113_tx_wait_receipt_stopped_grant_routed_001/QA.json)

以兩份保存 DCP 補收指定腳，137 個 placed 負 hold 的定向、同時脈對與全來源 min 全數有效且轉正，最差 +0.001 ns。原最差的 `ctrl_poison`→`ctrl_sync[0]` hold −2.824→+0.074 ns，同腳 setup 仍為 −2.357 ns。24 個 AXM→序號 CE 的定向與全來源 max 均為 −0.112 ns。原 RF `cp_completed[9]`→`owner_allows_commit` 轉正至 +0.164 ns，全來源已改由 `faults_reg[7]` 限制在 −0.189 ns。[兩份保存 DCP 的逐腳雙角](../results/ps_board_113_tx_wait_receipt_routed_placed_targets_001/QA.json)

| 共因代表腳 | 舊→新定向 setup（ns） | 舊→新全來源 setup／hold（ns） |
| --- | ---: | ---: |
| `F_READBACK`→RAMB `ENARDEN` | +0.383→−0.624 | +0.286／+0.494→−0.624／+0.655 |
| DAC clock-valid→OFDM FIFO set | +0.301→−1.088 | +0.301／+1.739→−1.088／+2.449 |
| AXM→`context_nonce[44]/CE` | 舊腳不存在；−0.190 | 舊腳不存在；−0.190／+0.587 |
| FFT expected-symbol→RXR producer fault | +0.055→−0.186 | +0.015／+0.101→−0.186／+0.101 |

Profile 代表路徑維持 9 層，邏輯／連線由 0.688／2.403 增至 0.913／2.848 ns，clock skew 由 −0.195 變成 −0.531 ns。DAC clock-valid 的邏輯維持 0.079 ns，連線 3.407→4.785 ns，clock skew 僅 −0.149→−0.160 ns。前者優先簡化封存狀態和資料入口控制，後者優先比較共同網路的實體分布與非同步停止契約。AXM 新結構應一併處理 nonce、序號及同拍裁決。[舊版展開](../results/ps_board_113_tx_wait_receipt_routed_placed_targets_001/work/reference.ROUTED_DETAILS.rpt) · [新版展開](../results/ps_board_113_tx_wait_receipt_routed_placed_targets_001/work/candidate.ROUTED_DETAILS.rpt)

### TX profile 回讀故障與封存資格

實編 `tx_profile_guard.sv` 的 bit 7 為 `F_READBACK`，唯一置位來源是首次 SEAL_R 的錯誤資料／回覆。進 SEAL_R 前已鎖住設定。狀態只能在乾淨讀回後完成封存，runtime reset 不清除 `locked`、`sealed` 或 bit 7。保留其它故障與重置事件的非確定性，在 7 個抽象可達狀態、22 次轉移和 28 個輸出比較中，`sealed` 與 bit 7 同時有效無可達狀態。一行 RTL 候選從 `profile_ready` 的縮減移除這一位，`retained`、診斷輸出與封存程序保持。六案比較成功封存、四個讀回索引各自出錯及從件錯誤，包含重複封存拒絕、停鐘短 reset 與原故障位。原試台因索引串接觸發 xelab Verific 異常。修正測台後，以同一候選與參考 RTL 完成 1,085 次 190 位元比較，全數相同。已備原生同配方整件量測，先核對 680 個 TX 子件內目標的保留與全來源 max/min。其他 4 腳須在整板階段核對。[來源、模型與單行差異](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/profile_readback_fault/QA.json) · [六案 XSim](../results/ps_board_113_tx_wait_receipt_profile_seal_miter_002/QA.json) · [原生整件計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/PROFILE_NATIVE_PLAN.json)

原生對照完整結束。14 份實編來源只換 profile guard，候選子 DCP `23b67cac…`，對外接口、封裝 XDC 與 44 個 RAMB36E2 計數保持。兩版均命中 680 個 TX 子件內的對應腳。bit 7 的定向 max/min 各由 639 條降至 14 條，殘留最差 +2.984／+0.297 ns。保留路徑含封存索引及部分 publication／buffer 狀態。全部 680 腳全來源 setup／hold 為 +0.522／+0.077→+0.692／+0.077 ns，全來源最差 setup 現由 `faults_reg[1]` 限制。保留此修改供同版聯合功能與實體篩選。共有 4 個 TX 子件外的目標，連同上層實體長線與 clock skew 待量。[正式原生對照](../results/ps_board_113_tx_wait_receipt_profile_native_001/QA.json)

AXM 的 115 個端點分成 56 個序號 CE、33 個 epoch CE、24 個 nonce CE 和兩個單控制腳。Nonce 代表真實路徑經 AXM window 解碼、TCC frontend cancel，最後驅動 128 位 context enable。局部候選在同一邊緣先私有取樣 context，由原 `ctrl_cancel` 裁決是否立刻提交 `context_valid`。28 組可達配對狀態與 2,016 次轉移在已有效時維持相同資料與 fault；8 組差異全位於 context 無效期間。252 個比對顯示 grant 面看到的 context 資格相同。此候選先進逐拍驗證，另與原序號推進備案核對同拍裁決後再考慮合併。[AXM context 來源與模型](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/context_bind_private/QA.json)

Profile 原生候選的 027 已完成編譯與 elaboration，保存刺激及同一 RXR／AGC／PFS 來源已綁定，原程序進入聯合模擬並啟用 shared AXM。相較前一輪完整的 ordered-grid 027，實際 RTL 只有 profile guard 與已驗的 watchdog 兩份有 byte 差。前段已進 TX setup 及 ADC reset qualifier，兩格 raw、DAC、Host CRC／JPEG 仍待該輪終態。[同源 027 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/PROFILE_NATIVE_027_PLAN.json) · [原程序](../results/ps_board_113_tx_wait_receipt_profile_native_027_001/simulate/PROCESS.json)

### AXM 私有 context 與序號控制

同時實例化原橋、僅改 context 和同時修改 context／序號的三份 RTL，使用同一 Vivado 原廠 XPM。八案覆蓋雙 bank 滿載後重用、bind 與 cancel 同拍、重複 bind、兩個 CTRL 緣間的暖重置、取消恰逢真實裁決、停 RF 鐘前的已核准回覆、錯 nonce 與錯 epoch。逐拍的裁決、有效身分、黏滯故障和發布相同。被拒的首個 bind 有兩個取樣點出現私有內容差異，這兩點皆無 context 資格。原先 elaboration 缺少 `glbl`，補入已有原廠模型後在新結果目錄通過。[八案收據](../results/ps_board_113_tx_context_bind_private_xsim_002/QA.json) · [首次工具終態](../results/ps_board_113_tx_context_bind_private_xsim_001/RECEIPT.json)

同配方只換兩份 RTL，從 profile 原生版本得到 TX 子 DCP `2dfcf0f7…`。117 個子件的整板整合尚待，這裡已確認原生接口、封裝 XDC 和 44 個 RAMB36E2。已實量保持的 33 epoch 與 24 nonce CE，全來源最差 setup／hold 由 +2.401／+0.238 提高到 +3.375／+0.249 ns。56 個舊序號 CE 隨結構更換退出。新的 `sequence_stored`、`sequence_following`、`sequence_advance` 全來源最差為 +5.977／+0.084、+5.575／+0.071、+3.618／+0.107 ns。原 grant 腳全來源 +2.441／+0.093→+3.618／+0.166 ns，仍按當拍裁決提交。原 `stopped` min 小幅回落至 +0.088 ns。這些是原生時序，整板 AXM window 解碼與實體放置尚待驗收。[兩次補讀與完整原生對照](../results/ps_board_113_tx_context_bind_private_native_readback_002/QA.json)

第一輪合成已寫出 DCP，唯讀查詢對取消網路的葉端驅動數做了不適用的假設。第一次補讀完整保存舊網表的取消網路資料，發現新網表重寫名稱。最終只重開新 DCP，固定舊報表的 `wd_reg[13]/C` max 與 `wa_reg[6]/C` min 發起腳並查同腳全來源。新 context 仍有這兩個相同來源的可計時路徑，最差為 +3.687／+0.620 ns。在新序號兩個寬狀態中查無這兩個發起腳的直達計時弧。保留舊、新覆蓋與命名差供整板逐頁對照。[已封存 DCP](../results/ps_board_113_tx_context_bind_private_native_001/RECEIPT.json) · [保存參考](../results/ps_board_113_tx_context_bind_private_native_readback_001/work/AXM_NATIVE.tsv) · [新網表量測](../results/ps_board_113_tx_context_bind_private_native_readback_002/work/AXM_NATIVE.tsv)

### DAC clock-valid 的 181 腳

從保存的整板展開報表逐列對帳，181 個負裕量全部由同一扇出 13,977 的來源發起。142 個為下降資料緣，全部直達 TX owner 或 OFDM 的同步 R／S。39 個為上升資料緣，含 OFDM 的 36 個 CE、TX owner 兩個 D 及 RFDC `DATA_DAC0[43]`。其中 143 條零 LUT、38 條一個 LUT。RTL 的同步本地 first-fault 條件可合法產生下降，非同步停止另可清除同一寄存器。依目前最差 OFDM 代表的實際 clock skew 與邏輯延遲，4.785 ns 的連線需降至 3.697 ns 才到零裕量。這是保持其他項固定的預算。上升和下降都需保留，不能僅調整一個脈寬條件。[181 腳時序與第一段網路](../results/ps_board_113_tx_wait_receipt_routed_001/DAC_CLOCK_VALID_GROUPS.json)

兩份保存的 routed DCP 已唯讀完成同一網路的實體核對。驅動皆為初值 0、反相 CLR 的 FDCE，位置同為 `SLICE_X62Y162/SLICEL.EFF`，未設 ASYNC_REG 或 DONT_TOUCH。C、D、CE 與 CLR 的實際驅動相同。181 個目的腳的 LOC、BEL、原語與直接連接身分均保持，其中 143 個直接負載。網路直接負載為 13,968→13,977，增加的九個都在 TX owner，OFDM 的 13,146、UPS 的 144 與 RFDC 的一個直接負載不變。既有量測的 OFDM 代表連線增加 1.378 ns，因此下一次局部實體候選應檢查同一條高扇出路由對各群的影響。保留 RFDC 單一狀態來源與兩種停止邊緣，並量測 DAC 資料及同次 setup／hold。已避免整網指紋與再次 APR。[實繞接腳與分群](../results/ps_board_113_tx_dac_clock_valid_binding_001/QA.json)

先前同網路的強制複製產生 45 個 FDCE，新增 44 個複本 D 端 setup 違例。本輪在同一份保存的放置參考只分流 62 個 OFDM 與 85 個 TX owner 第一跳負載，使用兩個鄰近 FDCE 並共用原 C／D／CE／CLR。原 RFDC 仍採唯一原始驅動。95 個 OFDM 目標的最差 setup／hold 為 +0.559／+0.276→+0.641／+0.276 ns，85 個 TX 與 RFDC 單腳最差值不變。複本 D 全來源最差 +0.073／+0.251 ns，CLR recovery／removal +3.325／+0.110 ns。保留 66 個 BRAM 綁定與抽查的 21 個 ADC-valid PIP，CDC 無差且原時序命令維持。[先前強制複製](../results/ps_board_113_clockless_ofdm_reset_replication_placed_002/QA.json) · [兩個 FDCE 的拓撲與兩角](../results/ps_board_113_tx_dac_clock_valid_split_placed_001/QA.json)

存檔前即時估算出現 UDP setup 和 hold 退步。配對的 UDP 資料延遲相同，差異落在時脈偏斜估算。第一次補查沿用存檔前的摘要，與回讀後的 DAC hold 分群差一腳。改用同一次回讀同步產生摘要和逐腳清單後，兩版 43 setup、14 recovery、137 hold 的 194 個違例端點全部相同，removal／pulse 為零。WNS／WHS −3.302／−2.824 ns，TNS −46.968→−46.978 ns，THS −17.258 ns 持平。固定 4,783 個 ADC→DAC 檢查無新增負裕量，局部 DRC 零違例。OFDM 放置階段改善 0.082 ns，原實繞需彌補的最差差距為 1.088 ns，兩個 FDCE 的 D 裕量也收窄。此候選保留作分流對照。[同次回讀的完整對帳](../results/ps_board_113_tx_dac_clock_valid_split_census_002/QA.json) · [局部 DRC](../results/ps_board_113_tx_dac_clock_valid_split_census_002/work/LOCAL_DRC.rpt)

同一放置參考的第二種分流以兩個 0→0、1→1 的 LUT1 放到相同 slice，仍只移 62／85 個第一跳負載，原 FDCE 與 CLR 拓撲維持。95 個 OFDM 最差 setup +0.559→+0.388 ns，hold +0.276 ns 持平，85 個 TX 與 RFDC 單腳的最差雙角不變。原 FDCE D 與 CLR 檢查同值，66 腳與 ADC-valid PIP 身分相同。CDC 無差，XDC 變更限兩個 LUT 的屬性。存檔前整板估算 setup＋recovery 57、hold＋removal 137→134、pulse 0，WNS／TNS 維持 −3.302／−46.968 ns。此版退步落在 OFDM 目標，兩種分流都留在放置作診斷，後續處理集中在 OFDM reset 結構。[兩個 LUT 的同檔前後量測](../results/ps_board_113_tx_dac_clock_valid_buffer_placed_001/QA.json)

直接負載的 12,957／13,977 是 OFDM 非同步 CLR／PRE。95 個 OFDM setup 負腳全在 `OFDM_MOD_0/U0/b2`，含 44 個同步 R、15 個同步 S、36 個經一層 LUT 的 CE。下降緣最差同步 R／S 是 `b6_prog_empty_thresh_negate` 的兩個位元，回到 3,000 是停止時的真實動作，最差 −1.088 ns。上升緣最差是 `b3_CP_length_reg[4]/CE`，−0.775 ns，連線需從 4.443 降至約 3.668 ns。實編頂層的同一 `aresetn` 同時控制 `b2: FFT_mod_top` 及 `OutFIFO`。局部審查範圍包含 b2 的輸入 FIFO 門檻、同步 CP 與生成 FFT reset，以及 OutFIFO 的交接。先證明停鐘仍能阻斷外部握手、復鐘首筆資料屬於新交易、真實本地解除仍計時。RFDC 單一取樣來源與現有安全停止維持為功能契約。[實際網表負載](../results/ps_board_113_tx_dac_clock_valid_binding_001/work/CLOCK_VALID_LOAD_GROUPS.tsv) · [b2 與 OutFIFO 的實編連接](../results/ps_tx_owner_bd_005/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ipshared/50b3/src/OFDM_mod_top_wrp.vhd) · [b2 的實編控制](../results/ps_tx_owner_bd_005/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ipshared/50b3/src/FFT_mod_top.vhd)

Profile 整板下一輪的准入已核對保存的 117 個子 DCP、前版 post-opt 基準和 680 個 TX 內腳加 4 個外部腳。候選仍只換 `23b67cac…`。必須收到目前同源 027 的完整收據，包含兩格 raw、既有 Host 身分及 TX 各流的 bitwise 比對，才建立實作計畫並啟動工具。[已核對的啟動條件](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/profile_post_opt.py)

Profile 027 原程序的 15 個完整 XGMII frame 已與參考逐 byte 相同，起止週期及 lane 相同，FCS 全數正確。首 12 個 RXR datagram 的身分一致，重組第一格 97,440 bytes，SHA-256 `89ffb17e…` 對上既有 Host 解碼輸入。第二格及原模擬終態待正常關檔。[首格完整封包及前綴身分](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/PROFILE_027_GRID1_PREFIX.json)

Profile 原程序已正常關檔，8／8 步完成。使用原 463,094 拍 ADC 刺激，五份前端與 RXR trace 相同。24 個 RXR datagram、29 個 FCS 通過，STOP 三方封包帳均為 24，PFS 維持健康。兩格 raw 各 97,440 bytes，SHA-256 `89ffb17e…`／`44586b7f…` 逐位元對上既有 Host 解碼輸入，可沿用 6／6 CB、2／2 TB CRC 及 JPEG 影格 1、11 的證據。24,360 個 TX grid、30,944 個 OFDM、247,552 個 DAC words 無任何 payload 差異。同源子 DCP `23b67cac…` 已准入本輪唯一整板 post-opt，117 子件只換 TX，原約束與全板守門沿用。684 個目標按定向及全來源的 setup、hold、時脈與競爭起點收據化。[027 完整收據](../results/ps_board_113_tx_wait_receipt_profile_native_027_001/RECEIPT.json) · [兩格與 TX 品質](../results/ps_board_113_tx_wait_receipt_profile_native_027_001/QA.json) · [板級計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/PROFILE_BOARD_PLAN.json)

## 控制架構整合決策

整合同一份 TX `cd3c002d…` 與 manager `3568cdfe…` 已通過 027。實載 117 件經 placed `e4b9a26c…` 產出 routed `eec53c13…`。正式 STA 由比較版 `43356995…` 的 1,002 setup／14 recovery 降至 20／10，兩版 hold、removal、pulse 均零。開發與回退為 012 routed38，`8b664c77…` 為舊收據版的 10 setup／12 recovery 參考。[整合 manifest](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/control_integration/BOARD_SOURCES.json) · [整合 027](../results/ps_board_113_control_integration_027_review_001/QA.json) · [完整 routed STA](../results/ps_board_113_control_integration_routed_001/work/TIMING.rpt)

| 問題群 | 必要修正與功能證據 | 階段與整合狀態 | 剩餘阻塞 |
| --- | --- | --- | --- |
| 原 13 跨時脈 setup | 逐首級資格化。UDP→PL／DAC／ADC 為 1／5／4，DAC→UDP 2，ADC→UDP 1 | `20656f34…` 保留原 9 條。舊 hold 首級已移除，manager ACK／ready 與 SID1 fault 三條首級已按現版契約核對及保存 | UDP request、fragment active、TX／RXR／FCG1 六條控制與 HPM1 啟動。保持實際停止及交易順序檢查 |
| HPM1 recovery 5 | 黏滯暖重置與本地解除有獨立證據 | post-opt 獨立通過局部門檻，現版仍有五條 | 啟動 CLR、實際 25 ms 與整合 STA |
| Manager recovery 5、PRE removal | RF 本地解除與遮蔽交接，936 個含首級時距的相位案例及 48 個 FIFO／descriptor 案，同源 027 驗活躍 TX 路徑 | 已納入。整合 routed 移除原五條，遠端 PRE removal +0.018 ns，本地 PRE 雙角 +0.900／+1.434 ns | 遠端 PRE recovery −1.974 ns、CDC-15 及新增的 stop-request 首級；維持計時，按本版時距回填 |
| SID1 recovery 2 | 源端保持及本地 guard 有 114 次 reset、16 封包證據 | 獨立 post-opt 還有遠端 PRE，現版兩條仍存在 | 解除與首級逐腳資格化 |
| PFS recovery 2 | 新 PFS 已移除原四條 CLR 及四筆 critical CDC-12 | 已在目前版本閉環原四條，剩兩個 PRE | 兩個 PRE 的邊緣證明須綁新實繞映射，真實 removal 繼續檢查 |
| ADC→DAC、AGC／CFO、RXR／UDP | 原實繞 4,783 ADC→DAC、64 AGC／6,936 CFO 雙角通過。確認整合 027 兩格完整 | 固定 ADC→DAC 的 2,394 max／2,389 min 中 BRAM 20 四個 setup 仍負，最差 −0.067 ns；BRAM 21 已恢復 +0.026 ns。全部固定 min 非負 | BRAM 20 的共同寫入使能分支與競爭輸入。RXR 已依實繞兩段延遲補驗 12 案 |
| TX 固定守門及合法 cancel | 實寫末字先私有 seal，CTRL 裁決後才可發布。整合測台以實際 AXI cancel 驗證本地 veto 後零新發布 | 已納入。原實繞 95 setup 有 80 負腳，整合 routed 190 個 max/min 全數非負，最差 +0.066／+0.056 ns | 按實繞分支時差回填，兩 bank 在本地停止後零新寫入與發布。晶片復鐘相位與硬核端實際取樣仍待驗 |
| Watchdog | `rf_reply` 清等待計數，同拍拒絕仍鎖 fault。同一整合 TX 的五案真實 XPM，停鐘無回覆在第 1,048,576 拍鎖 fault | 已納入，同版局部功能與 post-opt 成立 | 實繞最後取樣、變更時距復鐘回填 |
| Profile 684、AXM 115、publication veto | config `F_READBACK` 移出逐拍資格；AXM 私有 context、保持有效與單旗標序號推進；本地 veto 使未發布 bank 的 D 維持 0 | 全部納入同一 TX 子件，027 通過。整合 routed 的 Profile 684 腳、AXM 255 個有效原腳與替代腳均通過雙角 | 兩個 bank 的發布 D／R、44 個 RAM A 埠 enable 與 64 個 RFDC 動態腳均取得雙角。實際復鐘相位，以及私有寫入與可見發布的時間差，分項列於文末 |

決策採用凍結設定資格、真正寫入／seal、CTRL 許可、RF 本地發布四個邊界。TX 首次合併以已含 watchdog／profile 的 AXM 編譯來源為基底，加入既有 `grid_commit` 的本地 veto。Manager 採本地 PRE mask 架構，先完成 TX 局部關卡，再以實際 manager 子件加入同一 117 件候選，保留原遠端 PRE 的計時與 CDC 審查。FDCE 與 LUT 分流保留診斷。OFDM b2 保留既有介面與 FFT／FIFO reset，先釐清同步門檻／CP、外部停止與內部排空的邊界，已有 45／2 個 FDCE 與 LUT 結果支持暫停複製。第一個整合實驗用真實 XPM、AXI、兩 bank 做局部回歸。正常三格的精確交易帳、滿載同拍重用、合法取消及本地 veto 生效後零新發布須同時成立。若違反任一事件契約，先依第一個分歧修正 RTL。全板只在同一來源通過局部及原生守門後進 post-opt，當前 Profile 單換版的舊放置排程停用。

### 控制邊界與預算

- **設定資格。** `seen`、四個 `observed`、`locked`、`sealed` 在設定／封存流程建立。`F_READBACK` 只可在 `SEAL_R` 置位，與 `sealed` 互斥，留在診斷與 SEAL 裁決。已鎖定的 AXI 仍能接受錯 strobe、錯地址或從件錯誤並鎖 fault。`F_STROBE` 已實際成為同一群的競爭來源，保留其功能。相同 680 個腳的 post-opt 全來源 setup／hold +0.336／−0.062→+0.531／−0.062 ns，四個外腳 +0.527／+0.043→+0.773／+0.043 ns，`F_READBACK` 直達 680→14，外部 4→0。最差競爭來源為 `faults_reg[1]`，需要實體比較。全板 26 max 負腳、WNS／TNS −1.095／−16.665 ns，無有效 XDC 差異，CDC 差異限同一 PFS CLR 的報表代表換列。既有 reset、owner fault、背壓違例仍可即時阻寫或停止。[正式同階段 Profile 對照](../results/ps_board_113_tx_wait_receipt_profile_board_opt_001/QA.json) · [實際 guard RTL](../results/ps_board_113_tx_wait_receipt_profile_native_001/work/source/RTL/tx_profile_guard.sv)
- **Stop 與資料有效。** PFS 的 `owner_permit && !emergency` 經 `xpm_cdc_async_rst` 進 DAC，本地 guard 後的 `remote_axis_resetn` 以 CLR 停止 release FF，RFDC 管理同步只用一個 Q。OFDM 的 12,957 個 CLR／PRE 涉及實際生成 FFT／FIFO reset。b2 的 R／S／CE 和 TX owner 的 R／D 屬同步控制，AXI 接收、owner grant 與 bank 發布則各有自己的資格。保留非同步資料夾零和 BRAM 阻寫。已有資料只可在既有 epoch 與本地輸出許可期間可見。考慮先本地化 b2 的同步 CP／門檻資格，需證明實際 FIFO flush 完成與首筆重新放行的取樣關係。目前沒有證據支持替換生成 OFDM 或移除其非同步 CLR。[實際 boundary](../results/ps_board_113_tx_wait_receipt_profile_native_001/work/source/RTL/tx_dac_emergency_boundary_candidate_002.sv) · [實體分群](../results/ps_board_113_tx_dac_clock_valid_binding_001/QA.json)
- **取消與發布的觀察邊緣。** CTRL `fire` 接受合法 `0x044`、WSTRB=15、data=1 為取消時點。同一 CTRL 緣的 `request_valid && request_ready` 採既有 context、nonce/epoch/sequence/bank，cancel 優先。已鎖存回覆保持到 XPM 接收。RF 真實末字 WEA 只產生私有 seal。完整 grant 抵達後，RF 更新 bank 的 `grid_commit` 還需 `resetn`、本地 `permit && !write_blocked`、無 fault 和仍 sealed，故 veto 生效後零新發布。`grid_release` 為已發布首字握手，grid／OFDM 末動作各看其有效／就緒緣，DAC 最末有效看 `axis_resetn && producer_valid && dac_ready`。較早已發布的字只能在各域本地停止邊界前交付。CTRL 斷鐘前未接受的寫入沒有 cancel 邊緣。短 reset 以已驗的 sticky 保存，RF 無時脈時保留非同步隔離。私有 BRAM 不必清資料，舊格 pending、seal、published、descriptor 的可見資格須失效。現行 TX 的 `context_valid` 和 verdict `stopped` 鎖定配置生命期，尚無同一配置經 sticky stop 自主重綁新 epoch 的驗收。新生命期須重新建立有效 profile、合法 ARM／nonce／epoch、新 bank 資格，並等本地解除與舊傳輸排空。[實際 CTRL／RF 路徑](../results/ps_board_113_tx_context_bind_private_native_001/work/source/RTL/tx_grid_publication_bridge.sv) · [取消見證](../results/ps_board_113_tx_control_integration_stopped_001/QA.json)
- **傳播包絡。** 實繞 `43356995…` 的 `command_fault` 到首級資料為 2.489／5.119 ns，44 腳本地 veto 為 2.1009／3.2273 ns。`command_fault` 到 CTRL 黏滯捕獲 D 的 setup／hold +4.424／+0.675 ns，成立於下一個 CTRL 緣存在的時候。復鐘 1–5 緣的條件式下限為 −10.920、−6.851、−2.782、+1.287、+5.356 ns。已 armed 狀態第一緣即可嘗試末字，不套用第四緣的正值。測台以 `assign #(0,DAC_PAD_PS)` 在 TX 邊界的 `undelayed_resetn` 到受測 `axis_resetn` 額外增加 20 ns 的下降緣延遲。這個額外值超出已量傳播段數值。完整的 cancel 到 PFS watchdog／本地解除、grid→OFDM→DAC 最後交付仍缺同源兩角，端到端可達性暫為未知。合併局部測試中延遲未增加的九案零 grid 輸出。延遲 20 ns 的九案中兩次 veto 後新發布已阻止，另外三案在 veto 前已發布並交付至多四字。後續只量本版 CTRL 接受→veto、PFS reset→輸出夾零及首個復鐘取樣。[逐緣實繞](../results/ps_board_113_tx_wait_receipt_routed_001/TX_STOP_EDGE_BOUND.json) · [CTRL 黏滯取樣](../results/ps_board_113_tx_wait_receipt_routed_001/work/routedVeto/CTRL_STICKY_max.rpt) · [同一合併版的 18 案](../results/ps_board_113_tx_control_integration_stopped_001/QA.json)
- **AXM 與吞吐。** context 與 grant 保持 XPM 的 193／194 位 req/ack。私有取樣可先發生，只有有效 context 可以比對 grant；同拍取消使其無效。序號以已接受 grant 的一位事件推進，下一筆立即讀到 following，原 bank retirement 優先次序保持。18 個停鐘案和另 8 個取消、3 個連續格通過同一份 AXM＋publication veto RTL。三格為 36,540 個 grid、46,416 個 CP、371,328 個 DAC 握手及一次滿載同拍重用。保存 Profile 027 的一次性 setup 窗約 1.64476 ms，198 行記錄含設定與驗證，沒有每格重做。兩格的 12,180 個 grid 交付分別跨 61,049／61,216 拍，兩個 grid 交界相隔 26 拍。DAC 每格 123,776 拍，4.069 ns 下約 503.645 µs，兩格 247,552 拍全部連續。現有三同步級及往返握手不變，序號也沒有多一個可見週期。整合後須量真正 seal→grant→commit→retire 的最大與重疊，接受額外控制延遲以仍能在前一格 DAC 窗內預備下一格及零 underflow 為界。感測 sample/slot/epoch 及原刺激順序維持於同版 027 驗收。[三格局部結果](../results/ps_board_113_tx_control_integration_normal_001/QA.json) · [完整 027 的三段輸出](../results/ps_board_113_tx_wait_receipt_profile_native_027_001/QA.json)

ADC／DAC 仍為同一 MMCM CLKOUT1／0，4.069 ns、波形 0／2.034 ns，保留 setup 4.069、hold 0 ns 模型及報表 uncertainty。UDP 6.400 ns 來自 GT，對 RF 無共同時脈。現有 XPM 資料 4.069 ns datapath-only 對齊本地 CE，首級定向 false path、data max、級間與 waiver 各按真實對象驗收，兩組 bus-skew 試算仍維持診斷。有效 XDC 無 multicycle；唯一 case analysis 是 GT power-good，保留既有作用域。PFS PRE 原例外覆蓋與 ignored 報表尚留雙角。固定 ADC-valid route 與 66 個 BRAM 的實體綁定有逐腳證據。`TimingClosure`／`Explore` 已實行，保留實際利用率與配對線延遲、skew 作比較。下一步先看同源整合 post-opt 的 profile、AXM 及本地放行。如果新網表復現 TX／OFDM 由共同慢線限制，才對同一網表做以該區為範圍的物理 A/B。[時脈關係](../results/ps_board_113_tx_wait_receipt_routed_001/work/CLOCK_INTERACTION.rpt) · [有效 XDC](../results/ps_board_113_tx_wait_receipt_routed_001/work/EFFECTIVE.xdc) · [PFS 覆蓋](../results/ps_board_113_tx_wait_receipt_routed_001/work/PFS_EXCEPTION_COVERAGE.rpt) · [實際重用](../results/ps_board_113_tx_wait_receipt_routed_001/work/routed_REUSE.rpt)

原實繞有效 XDC 的十條 LOC 為一個 GT、LDPC FE、四個 ADC 及四個 DAC 硬資源，一條 `DONT_TOUCH` 作用於 PS8，單一 `FIXED_ROUTE` 是已驗的 ADC 21 PIP。66 個 BRAM 的 LOC／BEL 或實體腳以 DCP 回讀與 match 產物對帳。TX／OFDM 的共因目標此前保有相同 LOC／BEL 與網路來源，這項觀察來自 DCP；舊 APR 的 98.41%／97.75%／91.88% cells／nets／pins 重用則是工具結果。若需要 A/B，A 用同 `f3548686…` donor 與相同守門，B 只放開已證明卡住的 TX／OFDM 共用區域，保留硬資源、66 腳與 ADC 21 PIP。看同一路徑的線延遲、skew、擁塞與全板報表決定，現階段尚未觸發 B。[66 腳](../results/ps_board_113_tx_wait_receipt_routed_001/work/EXPECTED66.tsv) · [21 PIP](../results/ps_board_113_tx_wait_receipt_routed_001/work/ADC_VALID_ROUTED_PIPS.txt)

兩組合併 TX 的局部 XSim 皆正常關檔，實編同一組 AXM bridge／verdict 及 RF buffer veto，停鐘測台保留原延遲注入。原生已用完整 14 個來源重建 `cd3c002d…`，原接口、封裝 XDC、44 個 RAMB36E2 全部對帳。固定 33 epoch、24 nonce CE 對 AXM 原生對照的全來源 setup／hold 為 +3.375／+0.249→+3.238／+0.282 ns。實際序號推進為 +3.540／+0.151 ns，跟隨暫存器仍 +5.575／+0.071 ns。原 56 個序號 CE 保持退出，`exhausted` 對應腳有映射而查無有效弧，由板級查詢接續核對 driver 及有效性。建立單一 117 件輸入，選定 TX `cd3c002d…` 與 manager `3568cdfe…`，其餘 115 個沿用 Profile 單換版的實載 SHA。這是唯一整合 post-opt 的來源，已在主機啟動。檢查全數 115 個 AXM 舊腳與新 context／sequence 目的腳、684 個 profile、manager PRE、有效 CDC／XDC 及原資料守門。完整 027 與 routed 將共用同一組凍結來源。[TX 原生收據](../results/ps_board_113_tx_control_integration_native_001/QA.json) · [117 件凍結來源](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/control_integration/BOARD_SOURCES.json) · [唯一整合計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/control_integration/BOARD_PLAN.json)

原 027 的 TX 注入使用 `design_1_stream_manager_0_0`，原 S01 輸入固定 idle。整合的聯測 overlay 以實際 `3568cdfe…` 導出的 `design_1_sid1_replacement_0` 接原 TX 的 UDP 入口與 RF／CCD 出口，保留原兩個時脈與實際資料刺激。原參數階層探針改量同一實例的 TX 入口及出口握手，另核對實編及 elaboration、兩格 raw、原 Host identity、TX payload 及 247,552 個連續 DAC 緣。原 027 的 S01 保持 idle，因此此聯測對 manager 證明活躍 TX 路徑，S01 邊界另沿用同一 manager DCP 的 AXI／SID1／UDP 及具界限復鐘測試。無 RF、接線或部署動作。[原 fixture 身分稽核](../results/ps_board_113_manager_027_binding_audit_001/QA.json) · [同一 manager 的 S01 測試](../results/ps_board_113_manager_pre_mask_sid1_027_001/QA.json) · [整合聯測接點](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/control_integration/replay.py)

OFDM 局部決策再以實際生成來源核對。CP 與 postFFT FIFO 都是 `C_COMMON_CLOCK=1`、`C_HAS_SRST=1`，由 b1 本地同步 reset。忙碌輸出目前未接，延後重啟或拆分 reset 前要先證明可安全重新取樣。OutFIFO 為單時脈 AXIS，深度 2048，保留板級 `s_axis_aresetn`；生成 FFT 的 SDF 級明確使用 `(clk, reset)` 非同步斷言。CP 長度已可在無效狀態保留，b1／b3 回到 idle 時重新取樣 CP1，再進會讀該值的狀態。FIFO 門檻則有實際的 reset 預設 3,000，若後續拆分，首個 `waitNotEmpty` 必須仍看到相同預設與乘積更新順序。選擇先保留這些 IP reset。若新整合放置復現 b2 共同長線，只評估本地同步控制與有效資格的切分，同時追兩個 FIFO 的停止、復鐘與資料陳舊性。[CP FIFO](../results/ps_tx_owner_bd_005/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_OFDM_MOD_0_0/src/FIFO_CP/synth/FIFO_CP.vhd) · [postFFT FIFO](../results/ps_tx_owner_bd_005/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_OFDM_MOD_0_0/src/FIFO_postFFT/synth/FIFO_postFFT.vhd) · [OutFIFO](../results/ps_tx_owner_bd_005/INPUT/HELIX/HELIX.gen/sources_1/bd/design_1/ip/design_1_OFDM_MOD_0_0/src/OFDMmod_OutFIFO/synth/OFDMmod_OutFIFO.v)

整合 post-opt 已終收，`9e4d23fe…` 的 117 個實載 SHA 全數符合凍結輸入。與同階段單換 Profile 比較，setup／recovery 26→20、WNS／TNS −1.095／−16.665→−1.095／−13.143 ns，pre-place hold／removal 估算 335,007→335,063、WHS −0.762 ns 持平，THS −15091.617→−15089.891 ns，pulse 零。4,783 個 ADC→DAC 及 190 個固定 TX 的腳和時脈全數配對，均無新增負裕量。ADC→DAC 只有兩個 CLR 的同階段 slack 改變，setup 最差仍 +1.298 ns。固定 TX setup 最差 +0.794→+0.896 ns，min 最差仍 −0.048 ns。64 AGC、6,936 CFO、UDP 固定表、RF 與 RXR 四通道逐列相同。[整合 post-opt 與原始範圍](../results/ps_board_113_control_integration_board_opt_001/QA.json)

同版 684 個 profile 腳全數映射，TX 全來源 setup／hold +0.531／−0.062→+0.824／−0.065 ns，四外腳 +0.773／+0.043→+0.724／+0.043 ns。`F_READBACK` 的 14 個原有定向仍保留，外部零可計時路徑。AXM 57 個 context CE 全來源 +1.673／+0.099→+2.770／+0.143 ns，原 56 序號 CE 已退出，`stopped` setup +1.713→+3.113 ns，舊 `exhausted/CE` 接常數 1。新 stored／following 各有 64 條 pre-place 同 UDP 時脈本地 min，最差 −0.055／−0.068 ns，皆是一層 Q 回授。應與後續 placed min 判讀一併呈現。Manager 五本地 CLR 最差 +3.439／+0.038 ns，遮蔽的本地 PRE +3.349／+0.079 ns，遠端 PRE −0.733／−0.624 ns；兩項保持計時。逐項 CDC 移除兩筆 manager CDC-7，新增 manager PRE 的 CDC-15 warning，PFS 同一 CLR 的代表換列，critical 22→20。有效 XDC 無差。完整 027 原刺激回歸已啟動，加入首字寫入、seal、grant、commit、retire 的同交易 token 與間隔。本版 watchdog 五案另通過，停 CTRL 無回覆在第 1,048,576 拍鎖 fault。[AXM 及 manager 實際量測](../results/ps_board_113_control_integration_board_opt_001/QA.json) · [全部 CDC 差異](../results/ps_board_113_control_integration_board_opt_001/CDC_DELTA.json) · [聯合 watchdog](../results/ps_board_113_tx_control_integration_deadline_001/QA.json) · [同版 027 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/control_integration/REPLAY_PLAN.json)

同一 `9e4d23fe…` 只查兩個 `published` FDRE。以實際 LUT INIT 對 1,057 列錐形連接做部分指派：任一 bank 尚未發布（其 Q=0）且本地 `write_blocked=1` 時，D 固定 0、CE 固定 1，其它輸入任意。兩個 bank 均成立。實際計時的四個 D／R 腳全來源 setup／hold +0.921／−0.051 ns，DAC release 下降的同組 +0.968／+0.111 ns。非同步 veto latch Q 沒有合法同步起點，須以同版實繞 SDF 把源端接受、PRE→Q 與目的端取樣接起來。原 Vivado 已保存完整表，Python 初次未解 Tcl 的內層括號。以保存資料完成修正及證明，沿用原 DCP 與工具終態。[兩個實際發布暫存器](../results/ps_board_113_control_integration_publication_review_001/QA.json) · [原 Vivado 與彙整收據](../results/ps_board_113_control_integration_publication_readback_001/RECEIPT.json)

同源 027 在原時刻通過 TX 設定、RX START 與 TX MAC offer。已完成的首 12 封包重組第一格 97,440 bytes，SHA `89ffb17e…` 與既有 Host 解碼輸入相同，前 15 個 FCS 全正。第二格及完整交易間隔待原程序關檔。中間快照的 23,524 個 grid payload 與旗標均相同，571 個 grid 交付較原版晚一拍。14,009 個 OFDM 與 48,108 個連續 DAC events 仍在原週期，完整 cadence 以終態收據簽核。[第一格證據](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/control_integration/REPLAY_GRID1_PREFIX.json) · [TX 資料與時刻前綴](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/control_integration/REPLAY_PREFIX.json)

整合同源 027 正常關檔。實際 manager TX 兩端各 24,360 筆，兩格 raw 逐 byte 相同，24 個 RXR 封包、29 個 FCS、五份 ADC／FFT／RXR trace 通過。既有同 raw 的 Host 6／6 CB、2／2 TB CRC 與兩張 JPEG 仍有效。TX 24,360 grid、30,944 OFDM、247,552 DAC 資料及旗標全同，DAC 全段連續。首次彙整用已暫存的 `complete_event` 取當前 head，取到的是下一個 descriptor。以實編 `retire_frame` 的 nonblocking 更新、實際兩次 next-slot token 和 DAC 末筆時點補驗。原 XSim、source 與輸出均保留。兩格 preload 為 248.404／249.084 µs，seal→CTRL grant 38.570／39.341 ns，grant→RF commit 30.603／29.832 ns，兩組 seal→commit 均 69.173 ns。第二格 commit 早於第一格退休 292.455 µs。保留同一 117 件來源，啟動唯一同 donor 放置，量 684 profile、115 AXM、181 clock-valid 及 manager PRE 雙角。[補正終態](../results/ps_board_113_control_integration_027_review_001/RECEIPT.json) · [逐交易間隔與完整輸出](../results/ps_board_113_control_integration_027_review_001/QA.json) · [原始事件](../results/ps_board_113_control_integration_027_001/work/TX_CONTROL_EDGES.tsv)

全部週期欄位的差集為 23,769 個 grid 同拍、591 個 grid 晚一拍。30,944 個 OFDM 與 247,552 個 DAC 每筆均同拍，原刺激與首末有效輸出保持。以這份同版證據接到實體比較，採 `f3548686…` donor 與 `TimingClosure`，未觸發局部實體 B 或非增量對照。[放置准入與守門](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/control_integration/PLACEMENT_PLAN.json)

實體預檢已寫出 66 腳的 `BRAM_MATCHED.dcp` 與 `REUSE_READY.dcp`。與先前同 donor 流程相同，Vivado 因 donor WNS −3.302 ns 低於 −1.000 ns 的建議門檻發出警告，同一 `-force_incr` 設定繼續比較。這個已知 donor 條件需要和新網表的實際重用、延遲、skew 及端點差集一起解讀。候選的 `place_design` 已啟動。[實際增量預檢](../results/ps_board_113_control_integration_placed_001/incremental/stdout) · [預檢重用報表](../results/ps_board_113_control_integration_placed_001/work/REUSE.rpt)

完整 placed 回讀 `e4b9a26c…` 與 `a2eaec74…` 配對。Setup／recovery 43／14→17／9，hold／removal 137／0→165／1，pulse 零。WNS／TNS −3.302／−46.968→−3.345／−34.041 ns，WHS／THS −2.824／−17.258→−2.889／−25.758 ns。27 個 setup 退出，新增的一腳為 UDP `ctrl_poison`→DAC 首級 `ctrl_sync[0]`，−2.238 ns。五個舊 manager recovery 退出，單獨新增 `source_hold`→遠端 PRE removal −2.730 ns。138 個新增 hold 中 115 個 DAC 同域、22 個 UDP 同域，主要在 XPM source/held 及本地 token；另有 `command_fault`→`peer_sync[0]` 首級 −2.889 ns。保留其檢查並用實繞分辨可修本地 min、真正遠端與 CDC。684 個 profile 全來源 setup／hold 最差 −0.001／−0.002→+0.078／+0.056 ns。AXM 原 24 個違例退出，候選 255 個有路徑的 max/min 最差 +0.213／+0.053 ns。181 個 DAC 固定組 +0.292／+0.171→+0.292／+0.133 ns。ADC→DAC、TX、AGC／CFO 固定最差保持非負，66 腳及 DAC CLR fan-in 保持。正規化同一 placed 參考的有效 XDC 無差；早期回讀的八條差異來自另一個只含收據的舊參考作基底。Critical CDC 22→20，保留新增的 PRE warning。網表 cells／nets 98.32%／99.57% 匹配，放置後實際重用 cells／nets／pins 97.96%／96.58%／96.90%。已啟動本輪唯一完整 route，沿用原固定 21 PIP、66 BRAM 與有效 XDC。[正式同階段比較](../results/ps_board_113_control_integration_placed_001/SAME_REFERENCE_COMPARISON.json) · [增量放置重用](../results/ps_board_113_control_integration_placed_001/work/placed_REUSE.rpt) · [整合 route 計畫](../results/rx_time_tx_bram_preparation_001/BOARD_113_AGC_PFS_UDP_TERMINAL_001/tx_publication_order/grid/wait_receipt/control_integration/ROUTE_PLAN.json)

整合同版 routed `eec53c13…` 與 `43356995…` 對帳完畢。280,150 條可繞網路全通、路由錯誤零。保留 66 個 BRAM 綁定、21 個 ADC PIP 及有效 XDC。Setup／recovery 1,002／14→20／10，hold／removal／pulse 均為零。WNS／TNS −2.957／−269.943→−2.966／−36.712 ns，WHS／THS 0／0 ns。保留 23、移除 993、新增 7 個負端點。新增為 decoder 5 同源的五個 ADC→DAC 目的腳、TXbuildGrid 一個同域 setup −0.010 ns、manager 一個遠端 PRE recovery −1.974 ns。網表 cells／nets 匹配 98.32%／99.57%，實際重用 cells／nets／pins 97.82%／95.69%／90.38%。實際策略 `TimingClosure`／`Explore`，目標 WNS 0 ns。[整板正式收據](../results/ps_board_113_control_integration_routed_001/QA.json) · [負端點差集](../results/ps_board_113_control_integration_routed_001/FAILURE_DELTA_ORIGINAL_TO_CANDIDATE.json) · [實際重用](../results/ps_board_113_control_integration_routed_001/work/routed_REUSE.rpt)

Profile 684 個全來源 setup 最差 −0.624→+0.092 ns，hold +0.053 ns，bit 7 原定向 684→14。115 個原 AXM 負腳中 56 個 CE 隨改動退出，59 個保持映射。255 個已映射且可計時的原腳與替代腳最差 +0.302／+0.046 ns。DAC clock-valid 181 腳全來源 setup −1.088→+0.120 ns，hold +0.242 ns。固定 TX 的 190 筆全數非負。64 個 AGC 與 6,936 個 CFO 的 setup／hold 最差保持 +1.860／+0.695、+0.353／+0.483 ns。UDP 64 payload 仍採 19.200 ns，最差 +18.494 ns，兩字 skew 0.765／0.630 ns。ADC→DAC 2,394 max／2,389 min 中五個 setup 退步，最差 −0.067 ns，min 最差 +0.063 ns。相同 BRAM[20／21] 的全來源最差由原 `ctrl_reg_synch[32]` 換成 decoder 5 `state_reg[0]`。RXR 4 條權限通道的 457 資料 max 最差 +1.853 ns，需按本版兩段變動延遲重跑取消。[三個控制群全來源與定向](../results/ps_board_113_control_integration_routed_001/CONTROL_GROUPS.json) · [固定資料端點](../results/ps_board_113_control_integration_routed_001/FIXED_PAIRS.json)

逐項 CDC 移除兩筆 manager critical CDC-7，critical 22→20，新增遠端 PRE 的 CDC-15 warning。原 13 跨時脈 setup 保留 12。舊 `source_hold→hold_sync[0]` 退出，現行 `request_sync[0]` 仍為 −2.035 ns；最差為 `rf_ack→ack_sync[0]` −2.966 ns，clock interaction 為 No Common Clock。PRE LUT2 `4'h2` 為 `source_hold && !mask_pre`。遠端最大／最小報表的資料 Q 都是下降緣，PRE 也是下降緣，recovery／removal −1.974／+0.018 ns；本地 `mask_pre/Q` 上升驅動 PRE 下降，雙角 +0.900／+1.434 ns。遠端與本地兩類檢查均保留。尚餘 recovery 為 HPM1 五、SID1 二、PFS 二與 manager 一。更新採用參考須等這些有效檢查與 ADC／TX 其餘 setup 全數合格。[完整 CDC 差異](../results/ps_board_113_control_integration_routed_001/CDC_DELTA.json) · [遠端 PRE 雙角](../results/ps_board_113_control_integration_routed_001/work/RELEASE_SEQUENCE.tsv) · [時脈關係](../results/ps_board_113_control_integration_routed_001/work/CLOCK_INTERACTION.rpt)

44 個 BRAM veto 實體段的快／慢角上界為 2.7405／4.2238 ns。下一個 CTRL 緣仍存在時，`command_fault`→sticky D 為 +3.591／+1.154 ns。以已量 setup uncertainty 保守補進缺該欄位的 min 報表，復鐘第 1–5 緣的條件式裕量為 −11.654／−7.585／−3.516／+0.553／+4.622 ns。已 armed 可在第一緣嘗試寫入，後兩個正值只適用於對應緣的觀察。這個結果只涵蓋 BRAM 阻寫門，到兩個 bank 發布與 DAC 最後交付的其餘段另以同 DCP 輸出判讀。[逐復鐘緣界線](../results/ps_board_113_control_integration_routed_001/TX_STOP_EDGE_BOUND.json)

同版 TX 停鐘取消使用實繞的 `command_fault/Q→peer_sync[0]/D` 快／慢角 2.286／4.679 ns，44 腳 veto 注入 2.741／4.224 ns。36 案全部維持原 12,180 個私有寫入，零復鐘新增寫入，零 veto 後發布。正常 reset 18 案有四個 veto 前已發布，但零 grid-to-OFDM 輸出。人工延後 20 ns 的 18 案有六案在 veto 前發布並各交付 2–4 字。相同 RXR 子件的取消第一段 max／min 實繞為 4.399／2.946 ns，第二段 0.280／0.121 ns，已用同一刺激範圍重跑 12 案，零 grant、零封包。[TX 停鐘 36 案](../results/ps_board_113_control_integration_tx_cancel_001/QA.json) · [RXR 取消 12 案](../results/ps_board_113_control_integration_rxr_cancel_001/QA.json)

同一實繞的兩個 `published` D 在各自 Q=0 時，實際 LUT 強制值均為 0。由 sticky Q 斷言至兩個 D 的快／慢角上界分別 1.8562／2.7788 和 1.8899／2.8267 ns。兩個 bank 的同步 D／R 全來源最差 +0.334／+0.123 ns。DAC 只在兩角各解析到最終 clock-valid CLR 的 2／6 條完整路徑。慢角這兩條的範圍為 2.6965–4.8980 ns。FDCE 的反相 CLR 下降→Q 下降在兩處均缺同極性 SDF 弧，故 0／6 條能量到最終 Q。物理端到端包絡仍未知，20 ns 延遲保留為敏感度案例。[實際發布腳及 DAC 弧](../results/ps_board_113_control_integration_stop_readback_001/QA.json)

同次唯讀針對 ADC→DAC 的五個新負腳，加查原發起腳、目前發起腳與全來源各 max/min 共 30 筆。BRAM[20]/ENARDEN 在新版的舊 `ctrl_reg_synch[32]` 定向 setup 為 +0.180 ns，decoder 5 狀態源為 −0.067 ns，資料 3.606 ns 中連線 3.067 ns，clock skew −0.009 ns。此結果定位在同一來源及兩個 BRAM 的共用組合／路由交接，繼續使用 ADC／DAC 的 4.069 ns 同步 STA。後續若採物理對照，只變這個已定位群組並保留守門。[五腳與兩來源完整時脈](../results/ps_board_113_control_integration_stop_readback_001/work/ADC_FIXED_EXACT.tsv)

Manager 的初次同版回填在 case 0 提早終止。測台把 3.158–4.663 ns 的解除代表時距對稱套到主動斷言，並在 `permitn` 下降後固定 1.25 ns 判斷。沿用保存的同一 routed DCP，只匯出 Restart 階層的兩角 SDF。當本地 mask 開放，從 `source_hold_ff/PRE` 有效上升到五個本地 CLR 暫存器的 Q 下降，快角各路徑整體範圍 2.938–3.959 ns，慢角 3.976–6.039 ns。來源 PRE 在兩角的寬度欄為 275 ps。原 250 ps 案保留作診斷，補驗改用該本地模型的 276 ps 脈衝、2.407／4.757 ns 的斷言注入及 6.040 ns 的最晚五腳觀察點。原 RTL 與置放、繞線維持同一身分。52 個復鐘相位案及同兩支路條件下 48 個 FIFO／descriptor 案通過，原資料帳一致。正常遮蔽交接在乾淨取樣假設下的兩段餘量為 12.501／16.767 ns。上游到來源 PRE 的實際脈衝交付、亞穩態與遠端 PRE recovery 仍各自保留。[最初測台終態](../results/ps_board_113_control_integration_manager_phase_001/RECEIPT.json) · [同版 assertion SDF](../results/ps_board_113_control_integration_manager_assertion_001/QA.json) · [52 個相位](../results/ps_board_113_control_integration_manager_phase_002/QA.json) · [48 個 FIFO／descriptor](../results/ps_board_113_control_integration_manager_fifo_001/QA.json)

保留整合 `eec53c13…` 作為後續功能及實體比較，開發／回退指標維持 012 routed38。下一個離線工作以同一凍結來源查 manager ACK／request、SID1 狀態與 TX／RXR 有順序的 fault 首級，逐個對比 active edge、兩級延遲、同步扇入及 payload／cancel 契約。ADC→DAC 的五個新負腳另在兩個 BRAM 同源的限定範圍評估，保留 ADC／DAC 同步 STA 與其它資料守門。維持 manager、HPM1、SID1、PFS 全數有效 recovery 及 DAC 尾端缺弧記錄。整合版的板級時序與 RF 尚待資格。

### 同一整合網表的 CDC 首級與兩個 BRAM 分支

以 `eec53c13…` 的 12 個原跨時脈 setup 為母集合。PFS 的 UDP release 到 HPM1 startup 屬啟動控制，單獨保留。其餘 11 腳的首級皆為 FDRE、CE 高、ASYNC_REG，首級 Q 各只接同鏈下一級 D。11 條鏈共有 24 個級，所有本地級間 setup／hold 均有正裕量。九條鏈有兩級，TX profile 及 FCG1 reset 各三級。Manager 的 fragment active 首級 INIT 為 1，其餘十個為 0。SID1 的 R 接本地 reset 邏輯，其餘十個首級 R 接低。[實載首級與級間接點](../results/ps_board_113_integrated_cdc_adc_readback_001/work/raw_FLOPS.tsv) · [雙角與作用範圍](../results/ps_board_113_integrated_cdc_adc_readback_001/QA.json)

| 功能群 | 定向資料與事件證據 | 採用範圍 |
| --- | --- | --- |
| Manager RF ACK／ready → UDP | 完整首級 Q→D 分別為 61–153、62–155 ps，可程式化連線部分為 54–99、55–101 ps。ACK 在本地 mask 已高後註冊，UDP 見 ACK 且 ready 已低才容許撤回 source hold。兩條次級 setup／hold 分別 +5.986／+0.113、+6.088／+0.066 ns。 | 評估兩條各 4.069 ns 的首級資料上界。真實 PRE、ready 的非同步停止及兩個次級繼續計時。 |
| SID1 ADC fault → UDP | 完整 Q→D 為 66–178 ps，扣除 site 內延遲的連線部分為 57–117 ps。次級 +6.167／+0.025 ns。實載 packetizer、aggregate、PFS 三個 DCP 身分與先前測台一致。在兩個完整 Q→D 角、四種停止來源與四相位補驗 32 案，每案復鐘 96 拍，ADC／UDP 新接受、完成與 payload 均零。 | 評估同一個 4.069 ns 首級資料上界。本地 reset、故障保持與 recovery 仍需各自滿足。 |
| Manager UDP request、fragment active → RF | Request 在來源保持到 RF 回應，首級資料 max／min 4.796／3.314 ns，次級 +3.687／+0.076 ns。Fragment active 的第二級直接限定 S01 的 RF ready 與 valid。 | 兩條現行跨域 setup 留在實際檢查。Request 已驗實際資料延遲。Fragment 的啟動、退休與背壓須依其獨立契約。 |
| TX profile、TX mailbox、RXR mailbox、FCG1 reset、兩條 RXR UDP fault | 六個首級都是單一來源。完整 Q→D 慢角依序 4.752、4.678、4.321、4.265、4.181、4.020 ns。Mailbox／sticky fault 與已在途 request、發布或授權有先後關係，首級的唯一負載本身無法保證此順序。 | 保留這六條路徑及既有復鐘與取消驗證。TX／RXR 以同一筆停止事件追蹤遠端接收和本地 veto。 |

Manager 相位測台現在把 req、ACK、ready 的第一跳與本地級間共六段分別回填。18 組延遲配置涵蓋兩個 request 實繞角，以及 ACK／ready 各自獨立的快、慢與 4.069 ns 預算點。每組交叉 13 個 −3 至 +3 ns 的重啟偏移及四組 PRE 遮蔽分支，936 案均觀察到兩次正確撤回與新生命期重啟。另以 4.069 ns RF 時脈在真實 FIFO／descriptor 測台選四組時距，48 案逐列吻合原資料帳，包括滿 FIFO、背壓、停讀時脈、實際 BRAM 寫入與每筆完成。SID1 先測可程式化連線，再補測含 site 的完整 Q→D，保留 100 MHz PS、真實來源與原時刻。這些數位測試涵蓋所列取樣點，遠端 PRE 的 recovery 及類比亞穩態仍待資格化。[936 個相位案例](../results/ps_board_113_integrated_manager_cdc_phase_001/QA.json) · [48 個 FIFO 案例](../results/ps_board_113_integrated_manager_cdc_fifo_001/QA.json) · [SID1 連線部分](../results/ps_board_113_integrated_sid1_fault_corners_001/QA.json) · [SID1 完整 Q→D 的 32 案](../results/ps_board_113_integrated_sid1_total_pin_flight_001/QA.json)

ADC→DAC 對五個相同 BRAM 端點，在 `43356995…` 與 `eec53c13…` 各做 120 筆來源、combiner 輸入與 max／min 查詢，保留無路徑的組合。BRAM 20 的 ENARDEN 從相同 decoder 5 出發，邏輯 0.459→0.539 ns、路線 2.891→3.067 ns、skew 同為 −0.009 ns。經 combiner I0 的全來源限制改為 ctrl[33]，本版 −0.053 ns；I1 由 decoder 5 限制，−0.067 ns。兩支共用的 30 負載寫入使能網，至 BRAM 20／21 前級 LUT 各多 162／90 ps。[配對的每一段](../results/ps_board_113_integrated_cdc_adc_readback_001/ADC_SEGMENTS.json)

在 `eec53c13…` 副本只指定該網的兩個 LUT 接收腳各重繞一次。Vivado 指出 BRAM 20 的分支共用多個 site pin；實際仍為 405 ps。BRAM 21 慢角 310→274 ps，ENARDEN 的 setup −0.010→+0.026 ns。整板 20 setup／10 recovery 變為 19／10，WNS 不變，TNS −36.712→−36.703 ns，hold／removal／pulse 仍零。固定 ADC 範圍有 16 個原正 setup 退至最低 +0.131 ns、8 個原正 min 退至最低 +0.437 ns。固定最差 min 仍 +0.063 ns。66 個 BRAM 綁定、ADC 21 個固定 PIP、全板 2,324 項 CDC 各自相同。280,150 條路由全通、零路由錯誤。保留 BRAM 21 的局部成果；BRAM 20 四腳留在比較表，結束這個雙分支重繞試驗。若再改實體，需要比較歷史快路徑與現版的實際 LUT 接腳、路由樹及已占用資源。[雙分支 A/B](../results/ps_board_113_integrated_adc_bram_branch_001/QA.json) · [指定接腳路由的工具語意](https://docs.amd.com/r/2022.2-English/ug904-vivado-implementation/Using-Other-route_design-Options)


同一份 117 子件整合版保留 BRAM 21 的生效路由後，保存並重開 `20656f347d142431d7f695c360da0b26083eb7710e916c17e7183f93eecf5ac0`。僅納入 manager RF ACK、ready 與 SID1 ADC fault 到各自 UDP 首級 D 的三條 4.069 ns datapath-only。重開後三個 max 裕量分別為 +3.862、+3.859、+3.836 ns。三個遠端 min 轉為 user_ignored，hold 端點因此由 598,136 變為 598,133。全部 24 個同步級的映射及 48 個實際 max/min 記錄已對照，UDP 本地級間的實際 hold、兩個方向的 reset 及其他負端點維持原檢查。SID1 的 MAC reset 與 PFS 的 run reset 仍由同一個 UDP release 第二級 Q 驅動。[實際採用範圍](../results/ps_board_113_integrated_three_first_stages_001/work/qualified.xdc) · [重開後逐弧結果](../results/ps_board_113_integrated_three_first_stages_001/work/final_ARCS.tsv)

| 同一 RTL 的 routed 比較 | Setup | Recovery | Hold／removal／pulse | WNS／TNS，ns |
| --- | ---: | ---: | --- | ---: |
| 原整合 `eec53c13…` | 20 | 10 | 0／0／0 | −2.966／−36.712 |
| 兩個指定 BRAM 分支 `0520b769…` | 19 | 10 | 0／0／0 | −2.966／−36.703 |
| 保存三個首級預算 `20656f34…` | 16 | 10 | 0／0／0 | −2.052／−28.177 |

末兩列的 PlaceDB／ShapeSum／RouteDB 完全相同。差異是三筆 CDC-3 的約束欄位，CDC 均為 20 critical、1,231 warning、1,073 info。2,394／2,389 個 ADC→DAC max/min、66 個 BRAM 接腳與 21 個固定 PIP 均核對一致。剩餘 16 個 setup 為 9 個原跨時脈控制、4 個相關時脈的 BRAM 20 接腳、2 個 RXR 擷取／fault 及 1 個 TXbuildGrid。同域外的最差來源為 TX profile 的 `ctrl_poison→ctrl_sync[0]`。10 個 recovery 分屬 HPM1 五、SID1 二、PFS 二、manager 一。WHS／THS 均 0.000 ns，最差 pulse +0.129 ns。採 `20656f34…` 為下一輪整合比較版本，保留 012 routed38 作開發回退。數位資料沿用相同編譯來源的 027 兩格、6／6 CB、2／2 TB 與 JPEG；本輪新增的功能驗證針對受影響的停止及握手。[正式同功能比較](../results/ps_board_113_integrated_three_first_stages_001/QA.json) · [剩餘負腳清單](../results/ps_board_113_integrated_three_first_stages_001/work/BOARD_FAIL.tsv)

重開同一份 `20656f34…` 後，10 張固定資料表均逐列吻合整合原始 route。包括 190 筆 TX、64 個 AGC 取樣腳雙角、6,936 組 CFO 關係雙角與 64 個 DSP 輸出雙角、914 筆 RXR 控制通道、152 筆 UDP 字傳輸，以及 profile、AXM、DAC 三張表的 1,396／634／724 筆。UDP IP／gateway 的實繞 bus-skew 維持 0.765／0.630 ns。SID1 的完整 Q→D 四角分別為快角 66／103、慢角 82／178 ps。慢角 setup 展開另列 CLK→Q 0.080 ns 及 Q→D 0.178 ns。以快角最小及慢角最大重跑 32 案，各復鐘 96 拍，零新接受或輸出。Manager 的 936 案使用完整 C→D 與級間資料延遲。[固定對照與十一條完整 Q→D](../results/ps_board_113_integrated_final_fixed_guards_001/QA.json) · [SID1 停鐘兩角](../results/ps_board_113_integrated_sid1_total_pin_flight_001/QA.json)


### DAC 停止與 RFDC 取樣的實繞時間

先前 SDF 的兩個 FDCE 缺少外部 CLR 下降→Q 下降的同名弧。用本版 DCP 開啟診斷用 preset／clear timing arcs，兩個 FDCE 實載 `IS_CLR_INVERTED=1`。展開報告顯示上游 net 下降，CLR 腳顯示 `r (IS_INVERTED)`，Q 下降。逐條比對 17–25 個依序實體腳、每個資料邊緣、site 反相與起終點，從 CTRL sticky Q 上升到 DAC clock-valid Q 下降的六條路徑全部取得快角 min 和慢角 max。快角為 1.554–2.396 ns，慢角為 3.230–4.996 ns。當中四條走原本的 user-ignored 分支，另兩條在診斷設定下可計時。這項量測只在暫存的計時模型啟用弧，保存的 DCP 與 XDC 仍是原來三個首級預算的版本。[反相前的定向查詢](../results/ps_board_113_integrated_dac_assertion_arcs_001/QA.json) · [反相後逐腳對照](../results/ps_board_113_integrated_dac_physical_polarity_001/QA.json)

同一個 RFDAC 硬核的 1,024 個資料輸入，有 960 個接地、64 個為實際 `DATA_DAC0`。由 clock-valid Q 下降至 64 腳下降，快角 1.303–1.967 ns、慢角 2.512–3.908 ns。若來源資料本來保持高且停止使該位元歸零，以 sticky Q 上升為時間零、用硬核實際 FABRIC_CLK 取樣緣計，最早資料變化 2.857 ns，最晚穩定 8.904 ns。逐腳再計原生 hold／setup，早於 2.756 ns 的取樣可保持舊位元，晚於 8.950 ns 的取樣可見零。中間的緣可能見到改變中的資料。兩個最嚴格腳是 bit 40（hold 0.101 ns）和 bit 35（setup 0.046 ns）。這是單次停止造成的資料變化，實際復鐘相位、上游 CTRL 是否仍取樣、額外時脈誤差與類比 RF 輸出另有各自邊界。[實繞 64 腳與固定接地對照](../results/ps_board_113_integrated_dac_physical_polarity_001/QA.json)


沿用原 TX 的 AXI／XPM 與實際寫入、seal、發布帳，以量得的 1,554／2,396／3,230／4,996 ps 取代測台原來的附加延遲，交叉三種在途回覆深度與三個復鐘相位。36 案均觀察到真實 AXI cancel、下一個 6.400 ns CTRL 緣鎖住 sticky，理想 reset 在同一模擬時刻下降，物理延遲只注入一次。11 案在本地 veto 前已獲准發布一格。全部 36 案復鐘後新增 BRAM 寫入為零，veto 後新發布為零，交到 grid 輸出的字數為零。原人工 20 ns 附加在同一 reset 切點，超過六條實繞到 clock-valid Q 最長的 4.996 ns，保留為敏感度測試。CTRL 停鐘而尚未取樣 sticky 的狀態，以及實際 RFDC 復鐘第一緣落在哪個取樣區間，須分開判斷。[36 案逐筆帳與 64 腳條件式孔徑](../results/ps_board_113_integrated_tx_stop_at_measured_clamp_001/QA.json)

Manager 的 ready 還有非同步拉低。當本地 mask 開放，實際 source PRE 有效至 ready Q 下降的快角範圍為 3.0406–3.9591 ns，慢角 4.1175–6.0390 ns。加上到 UDP 首級 D 的同角下降連線，分別為 3.1030–4.0516 及 4.1883–6.1941 ns。已採用的 4.069 ns 約束量 RF 暫存器發起的第一跳。上述 PRE 斷言涵蓋上游組合段，仍須以來源脈寬、mask 維持及本地解除另外驗收。[來源 PRE 與 ready Q](../results/ps_board_113_control_integration_manager_assertion_001/QA.json) · [本版完整 Q→D](../results/ps_board_113_integrated_final_fixed_guards_001/QA.json)

### 共同 CTRL reset、已授權 bank 與第一個 RF 復鐘邊緣

整合版沿用 TX 設定封存、實際 WEA、CTRL grant、RF 發布 veto，以及 manager 本地解除。在相同的 117 子件和 routed `20656f34…` 上，這次回歸回答一個問題：來源端已停止、RF 尚有一筆先前合法 grant 時，資料可以走到哪個邊界。測台使用整合 027 的 TX mount、PFS、TGP／TCC AXI、原生設定時脈轉換器、原 OFDM／UPS AXI 暫存器與真實 XPM。每個 bank 有 12,180 words，逐筆檢查 BRAM 地址、WEA、資料、KEEP／TLAST、授權 nonce／epoch／sequence／bank 與實際 grid 輸出。RFDC 硬核的取樣界線另從實繞腳位計算。[凍結 RTL 與測台](../results/ps_board_113_integrated_profile_reset_order_sharded_002/INPUT.json)

60 案包含 24 個 PFS 原始 UDP reset、34 個診斷用的 mount CTRL 接腳 reset、兩個健康對照。兩個 tick 順序涵蓋 RF 先恢復、CTRL 之後才取樣 sticky。Profile 與 mailbox 的實際 Q→首級 D 快／慢角分別為 2.348／4.752、2.287／4.678 ns。單獨擾動 mount 時，34 案在 CTRL 接腳失效後、本地停止前合計 68 次私有寫入、25 次先前已授權的發布、52 次 grid 交付，每案寫入最多 5 字。兩角可使首級跨過一個 RF 取樣緣，改變在途 grant 是否趕得上發布。60 案均未見本地停止後新寫入、發布，或 DAC 封鎖後交出 grid 字。早期測台的巢狀 AXI 握手在 XSim 第一筆 AW 觸發核心錯誤，改成逐緣獨立追蹤 AW/W 後，十個 snapshot 皆正常結束。[60 案逐筆與配對](../results/ps_board_113_integrated_profile_reset_order_sharded_002/QA.json) · [原模擬失敗收據](../results/ps_board_113_integrated_profile_reset_order_sweep001/RECEIPT.json)

由同一顆已 armed 的 `udp_event_reg/Q↑` 起算，到 UDP release Q↓ 為 0.905／1.815 ns，到 RF release Q↓ 為 0.759／1.550 ns，到 DAC clock-valid Q↓ 為 1.910／3.896 ns（快角 min／慢角 max）。各段以同一展開路徑的 Q 時戳配對，前後的反相 CLR 均按實載極性核對。把兩個時脈域的分支分開回填後，72 案交叉兩個實繞角、兩個 bank、三個回覆深度、兩種停鐘次序及三個首緣時刻。CTRL 接腳後段與其餘 RTL 延遲沿用行為模型。[分支逐腳計時](../results/ps_board_113_integrated_raw_event_stop_branches_001/QA.json) · [72 案與各邊界時戳](../results/ps_board_113_integrated_raw_branch_phase_001/QA.json)

| 第一個 RF 緣的位置 | 案數 | 事件 Q 之後的私有寫入 | 已獲准後發布 | 已發布的 grid 交付 | 新 CTRL grant |
| --- | ---: | ---: | ---: | ---: | ---: |
| UDP release Q 停止前 | 24 | 12 | 8 | 12 | 0 |
| UDP release Q 已停，DAC clock-valid 尚有效 | 24 | 12 | 8 | 12 | 0 |
| DAC clock-valid 已封鎖 | 24 | 0 | 0 | 0 | 0 |

表內是各列合計，每個案例每種動作最多一次。72 案在實際本地停止後的 WEA 與發布均為零，DAC 封鎖後交付為零。例 64 的同一慢角從事件 Q 算起，UDP release 在 1.815 ns 下降，第一個 RF 緣在 2.855 ns，DAC 在 3.896 ns 封鎖。唯一發布使用原先已核准的 token。據此保留兩 bank 的本地發布 veto 和動態 fault；CTRL 端的 reset 時戳本身不能決定最後一筆合法發布。對 profile 與 mailbox 保留原有效 STA 和同步級間 setup／hold。[案例 64 與兩 bank 事件帳](../results/ps_board_113_integrated_raw_branch_phase_001/QA.json)

若原本為高的 RFDC 資料位元因本次停止變零，用該 raw UDP 事件 Q 起算，把同角 clock-valid Q 到每一硬核腳的延遲與該腳原生 setup／hold 合計，64 個動態輸入的共同舊資料界線為 3.112 ns（bit 40），全零穩定界線為 7.850 ns（bit 35）。兩者之間依位元與實際 FABRIC_CLK 取樣緣判斷。以 CTRL owner sticky Q 為起點的 2.756／8.950 ns 屬另一起因。本段保留原 960 個接地資料腳、源端 PRE 脈寬及真實復鐘相位的界線。[硬核逐腳雙角](../results/ps_board_113_integrated_dac_physical_polarity_001/QA.json) · [逐腳原生取樣檢查](../results/ps_board_113_integrated_tx_stop_at_measured_clamp_001/QA.json)

再以同一實繞資料查到 CTRL 內部的目的腳。從 UDP 事件 Q 上升，到 profile 的 ctrl_poison D 上升為 1.613–3.908 ns，到 mailbox 的 command_fault D 上升為 1.978–5.813 ns。Profile retained PRE 的實體下降為 1.723–3.437 ns，event Q 上升為 1.809–3.610 ns；命令前端相應值為 1.531–3.026 及 1.617–3.197 ns。FDPE 的兩個 PRE 皆實載反相。選定 retained 分支若在 mailbox D 形成下降，單列其報表；只有升緣可以作為 sticky 被置位的資料證據。這些是已形成來源 Q 到接腳的時距。CTRL 時脈當時可能停止，實際 Q 更新還取決於合法 CTRL 邊緣、setup、hold 與先前狀態。72 案回填共同分支到達，未把這兩個 D 的最晚時戳視為必然的 sticky 發起時刻。就已量的 raw UDP 原因，DAC Q 最慢 3.896 ns，小於正常 RF 週期 4.069 ns；在該分支、該週期且未再停鐘的條件下，來源事件到 DAC Q 封鎖之間至多容得一個正常 RF 升緣。實際寫入還須計本地 Q 到 RAM 腳的傳播。[兩個 CTRL 目的腳與正反緣](../results/ps_board_113_integrated_raw_event_ctrl_loads_001/QA.json)

兩個 TX bank 在本版映射為 44 個 RAMB36E2。616 個 port enable／write-enable 腳中，B 埠的 352 個 WEBWE 全部接地。每個 A 埠的 WEA[3] 接高，WEA[2:0] 與該顆的 ENARDEN 共用同一個 LUT driver。共 44 個 A 埠 enable，逐腳量 falling clock-valid Q 到 ENARDEN 的下降及 BRAM 取樣條件。在來源資料及其餘資格穩定、該停止邊緣使 enable 拉低的前提下，以 UDP 事件 Q 為零，最早舊使能的共同 hold 界線是 2.451 ns，最晚可確定全部 enable 滿足 setup 的界線是 7.581 ns。兩者之間需要看正在寫入的 bank、實際地址及當地 BRAM 取樣時刻。這把邏輯 WEA 與實體 RAM 寫入分開，也留下私有殘值可見性的可驗證案例。[44 顆 RAM 的 616 個實際接腳](../results/ps_board_113_integrated_warm_stop_origins_001/work/BANK_PINS.tsv) · [原生 setup](../results/ps_board_113_integrated_warm_stop_origins_001/work/bank_bram_fall_max.rpt) · [原生 hold](../results/ps_board_113_integrated_warm_stop_origins_001/work/bank_bram_fall_min.rpt)

兩個 published FDRE 的同步 R 實際反相，DAC Q 下降後外部 R 下降會在該 FF 內部斷言 reset。clock-valid Q 到兩個 R 的快角最小 0.160／0.161 ns；慢角加入兩顆各自 setup 後為 0.445／0.448 ns。對同一 raw UDP 事件，晚於 4.344 ns 的實際有效 FF 升緣可依同步 reset 清掉兩個發布位元；RF 時脈停止時仍須依外部隔離。D 另有正反兩種可計時轉移，六個 D／R／CE 查詢中只有 D 與 R 有該來源的路徑。[兩個發布位元慢角](../results/ps_board_113_integrated_warm_stop_origins_001/work/bank_publish_rise_max.rpt) · [兩個發布位元快角](../results/ps_board_113_integrated_warm_stop_origins_001/work/bank_publish_rise_min.rpt)

針對 7.581 ns RAM 窗口，另在慢角選 12 案，在 DAC 已封鎖後的第一個 RF 升緣（自 raw Q 起 3.996、5.784 或 6.924 ns）對兩個私有 bank 的四個資料 lane 各寫入不同圖樣，涵蓋地址 0、12,179 及當時的寫址。直接改動記憶體資料，維持原授權、WEA 收據與發布狀態。12 案都回讀到注入值。外部 reset 脈衝已解除，原生 PFS 仍鎖住該生命期。之後停止、恢復兩方時脈，各案在封鎖期間觀察 125–130 個 RF 緣，讀請求、擷取、寫入握手、發布、grid valid 或重新 ready 均為 0。這驗證了終止生命期內私有殘值的不可見性。矽上是否多寫一筆、下一次硬體重新配置後的行為，分別需要其自身證據。[私有內容注入與復鐘結果](../results/ps_board_113_integrated_terminal_private_residue_002/QA.json)

同一 PFS 的五種暖停止起點已在整合 routed DCP 按實際極性核對。下表從已形成的來源 Q 或 LUT 輸出起算，單位 ns，各格為快角 min／慢角 max。終止緊急訊號那一列，UDP 與 RF 的兩個 PRE 共用同一顆 watchdog LUT 的 O。一般故障的時基從 UDP 已鎖住 `tripped` 之後的 `reset_launch` 上升開始。外部 GPIO 變化或 ordinary cause 首次出現到該起點的時間另計。

| 已形成的停止來源 | UDP release Q↓ | RF release Q↓ | 經 RF release 到 DAC clock-valid Q↓ |
| --- | ---: | ---: | ---: |
| 原始 UDP reset 事件 Q↑ | 0.905／1.815 | 0.759／1.550 | 1.910／3.896 |
| 原始 MAC RX reset 事件 Q↑ | 0.845／1.706 | 0.672／1.342 | 1.823／3.689 |
| 原始 RF reset 事件 Q↑ | 0.957／1.908 | 0.747／1.508 | 1.899／3.854 |
| 一般故障 reset_launch Q↑ | 0.850／1.699 | 0.908／1.867 | 2.060／4.214 |
| 兩個 terminal PRE 的共同 LUT 輸出↑ | 0.887／1.824 | 0.664／1.392 | 1.816／3.739 |

MAC RX 與 terminal 的 RF／DAC 共四個原始 hold 報告選到 Slow min，另以同 DCP 在記憶體限定 Fast min 並核對逐腳邊緣。一般故障到 RF 的 XPM 斷言路徑來自診斷的 user-ignored 報告。表內描述所列分支；owner permit、其他獨立 fault 和本地時脈仍可能先行停止。正式 XDC、同步級及 recovery／removal 繼續沿用。[五類來源與 PRE driver](../results/ps_board_113_integrated_warm_stop_origins_001/QA.json) · [四個補齊的實繞 Fast min](../results/ps_board_113_integrated_warm_fast_corners_001/QA.json) · [原始 UDP 事件](../results/ps_board_113_integrated_raw_event_stop_branches_001/QA.json)

一般故障比一個 4.069 ns RF 週期多出 0.145 ns。用真實 PFS 的 ordinary cause→tripped→reset_launch 驅動同一個 TX mount 和原在途 grant，36 案中有 6 案的前兩個 RF 緣都早於 DAC 封鎖。當第一緣在來源 Q 後 45 ps，第二緣在 4.114 ns，亦早於慢角的 4.214 ns。空閒的下一個 bank 可再實寫兩字，先前已發布的 bank 可再交付兩字；有兩案在封鎖前以原 token 完成發布。其餘 18 案有一緣、12 案零緣。36 案的來源 Q 到達與測台基準一致，沒有重複計算模擬延遲，全組新 grant、本地停止後 WEA／發布、DAC 封鎖後 grid 交付皆零。復鐘契約採本地 veto、生效的實際接腳和原交易身分。一般故障與 raw UDP 各有自己的時間包絡。[36 案逐緣帳](../results/ps_board_113_integrated_ordinary_restart_window_001/QA.json)

本輪採用決策為保留同版 profile 封存、AXM 私有 context、實寫收據、RF 發布 veto 及 manager 本地 PRE mask。兩個 TX 首級的遠端 setup 仍有效，profile／mailbox 分別為 −2.052／−2.029 ns。PFS 共同停止所能保護的範圍已列清。下一個與選版有關的問題是 mailbox 自身的 error／cancel 能否在 PFS 仍允許串流時改變授權。將其與同一筆已封存的 request／reply 在 RF 的先後配對，核對兩 bank 的本地 veto、BRAM 及發布腳。若在途許可跨過有效本地停止，修正該裁決；若只改變停止前的合法動作，再以明確的可容許傳播上界評估首級。兩條同步級間的本地 min／max 及原有其他控制／資料守門繼續驗收。[實際兩個首級](../results/ps_board_113_integrated_final_fixed_guards_001/QA.json) · [整板負腳](../results/ps_board_113_integrated_three_first_stages_001/work/BOARD_FAIL.tsv)

## RTL 完整重建（rtl_rebuild_004）

> 註（2026-11-25）：「從 RTL 完整重建」實際上只重新綜合了 HPM1 子 DCP；其餘 116 個子 DCP 沿用 Codex 的既有產物（link／opt／BRAM match 照原流程重做），見 SUBDCP_PROVENANCE_001.md。

2026-11-24。本節以前的「20656f34…：16 setup／10 recovery，WNS／TNS −2.052／−28.177 ns」是重建前的參考狀態；整板違例數已被本節的 rtl_rebuild_004 候選取代，但 **20656f34 仍是正式參考版本**，final.dcp 目前只是候選、尚未升格。

做法：只把 HPM1 IP 子 DCP 換成 src 版（`startup_armed` 加兩級同步器），其餘 116 個子件、Codex 的 link／opt 與 BRAM `helix_we_memory_copy` 複製原樣重做；以 20656f34 為參考跑 incremental place／route（TimingClosure），再做 post-route phys_opt。沒有補埠、接 GND 等計畫外網表修補。沒有 bitstream、BOOT、板卡或 RF。[建置收據](../results/ps_board_113_integrated_rtl_rebuild_004/RECEIPT.json) · [只讀補量與審查](../results/ps_board_113_integrated_rtl_rebuild_004_review_002/REVIEW.json)

| 版本 | WNS | TNS | setup | recovery | hold／removal | WHS／THS | pulse |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 20656f34（參考） | −2.052 | −28.177 | 16 | 10 | 0 | 0／0 | +0.129 |
| 重建 place 後 | −0.053 | −0.180 | 6 | 0 | 1 | −0.063 | +0.129 |
| 重建 route 後 | +0.001 | 0 | 0 | 0 | 0 | 0／0 | +0.129 |
| **final（phys_opt 版）** | **+0.001** | **0** | **0** | **0** | **0** | **0／0** | **+0.129** |

route 初期的 WHS −1.738／THS −338.5 是 router 修 hold 前的中間值，route 完成時已清為 0；與新約束無關（datapath-only 只把 8 條首級的 hold 改為 ignored，false_path 只作用在 CLR／PRE）。280,153 條 net 全部繞通，六項 DRC 為 0。

### 26 筆違例的處理與結果

| 類別 | 20656f34 | 處理 | 結果 |
| --- | --- | --- | --- |
| 8 條 CDC-3 首級（TX profile／mailbox、manager ×2、RXR ×3、FCG1） | −2.052～−1.759 | 約束 A 段：datapath-only 4.069 ns | 全部轉正；最差 peer_sync +2.756、udp_fault_sync_outer +2.904 ns |
| HPM1 startup_armed/D（CDC-1） | −0.723 | RTL：兩級同步器 | 路徑與 CDC-1 消失 |
| HPM1 target_release CLR ×4、SID1 adc_raw_release CLR ×2 | −1.157／−1.929 | 約束 B 段：釋放鏈 false_path | 消失 |
| PFS startup_fault_event／request_event PRE | −0.307／−0.163 | 約束 C 段：方向限定 | 消失；fall 方向 2 條 ignored，經 LUT4 7FFF 反相分支的 2 條仍計時且為正 |
| manager rf_stop_latch/PRE | −1.974 | 約束 D 段；網表確認掛的是 pre_mask 版（`mask_pre_reg`） | 消失 |
| HPM1 ctrl_reset_event/PRE | −0.833 | 約束 E 段（RTL 修正後才啟用） | 消失；但改歸 CDC-7，見下 |
| BRAM 20 ENARDEN／WEA[2:0] | −0.067～−0.040 | 工具層：post-route phys_opt AggressiveExplore | +0.220～+0.247 |
| RXR capturing／faults[2] | −0.030／−0.023 | 同上 | +0.037／+0.126 |
| TXbuildGrid | −0.010 | 同上 | +0.168 |

流程中原本「8 條首級無條件重繞」讓兩條通過的首級變成 −0.393／−0.331 ns，已改為只重繞 route 後仍為負者。

### 固定表與實體 readback（和 20656f34 比較）

- 10 張固定表的列數全同。終點、時脈與 requirement 全同；變動只有重繞後的最差起點（FIXED_TX 14 列、PROFILE_TIMING 497 列）。每張表的最差 slack 相同或更好，例如 FIXED_TX max +0.066→+0.095、PROFILE max +0.092→+0.109、AXM max +0.302→+0.319 ns。
- ADC→DAC 2,309 列全部為正；BRAM66 映射與 ADC valid 的 21 個固定 PIP 相同；BANK_PINS 相同。
- 692 列 bank 紀錄身分逐列相同；`bound_from_dac_q` max 3.753→3.728 ns，逐列差 −0.136～+0.062 ns。
- UDP 位址字 skew 0.765／0.630 ns，和 20656f34 相同。

### veto→RAM 使能（`ctrl_owner_fault` C → `ctrl_write_veto_latch` PRE→Q → 使能腳）

單位 ps；量測時開啟 preset／clear arc。

| 角 | 目標 | min 模式 | max 模式 |
| --- | --- | ---: | ---: |
| Fast | 44 ENARDEN | 1596–1900 | 2144–2557 |
| Fast | 104 WEA | 1533–1899 | 2102–2554 |
| Slow | 44 ENARDEN | 2143–2540 | 3328–3922 |
| Slow | 104 WEA | 2075–2514 | 3240–3908 |
| Fast／Slow | published_reg D | 1295–1331／1736–1792 | 2176–2232／3311–3392 |

latch 的 C 接 GND、PRE 直接接 `ctrl_owner_fault_reg/Q`。176 個 RAM 使能腳中 28 個 WEA（8 個 WEA[1]、20 個 WEA[2]）沒有經過 latch 的路徑，原因待查；44 個 ENARDEN 全部有路徑。`published_reg` 的 CE／R 不在 latch 扇出內，只有 D。舊值 1.876／2.873 ns（clockless 早期版）已被 1.596／3.922 ns 取代。

### XSim 回填

用本版首級與 veto 飛行（PEER 630／1259、FLIGHT 84／243、VETO 1596／3922 ps，Fast min／Slow max，首級取 full pin-to-pin）重跑 mailbox_pfs_hold 816 案：**816／816 PASS**，本地 veto 後沒有 RAM 寫入或發布，最後一筆合法發布到停止緣仍為 4,069 ps。[收據](../results/ps_board_113_integrated_mailbox_pfs_hold_001/rebuild004_001/QA.json)

### CDC 變化

- CDC-1 由 2 筆降為 1 筆：HPM1 startup_armed 消失；剩下 `eth_dma_internal/axi_smc` LUTRAM，參考版本來就有，已是 False Path。
- 新增 CDC-9：`ctrl_startup_release/release_pipe_reg[0]/CLR`（新同步器，正確識別）。
- 新增 **CDC-7 Critical**：`helix_pfs1_0/.../udp_release/release_pipe_reg[1]/C → helix_hpm1_control_0/inst/bridge/ctrl_reset_event_reg/PRE`。參考版同一條是 CDC-15、無例外；套 E 段 false_path 後改歸「非同步 reset、未經同步」。
- 其餘端點與規則全同；2,313 筆段落標籤與端點實際時脈全部一致（之前懷疑的標籤不一致結案）。

### CDC-7 分析（待決）

- **時脈域**：來源 `udp_release/release_pipe_reg[1]` 在 CTRL 域（txoutclk_out[0]，6.4 ns），其 Q 即 HPM1 的 `ctrl_resetn`；目的 `ctrl_reset_event` 是 ps_clk（clk_pl_0，10 ns）的 FDPE，PRE＝`!ctrl_resetn`，D＝`startup_armed ? Q : 0`。
- **拉起（ctrl_resetn↓）**：非同步直接置 1，沒有 metastability 問題，也不會漏掉事件。
- **釋放（ctrl_resetn↑）在 ps_clk 緣附近**：
  - 已 armed：D＝Q＝1，釋放前後輸出都是 1，不會改變狀態。
  - 冷啟動（未 armed）：D＝0，輸出可能在釋放後那一拍短暫不定，下一拍一定被 D＝0 清除。同一個釋放也進入新的兩級 `ctrl_startup_release`，`startup_armed` 最早在第 2 拍才可能置位，屆時 `ctrl_reset_event` 已確定為 0，所以不會誤判已有暖重置，也不會阻止 armed。
    - 更正（2026-11-25）：「下一拍一定清除」「晚一拍解除」是確定性的說法，不準確。同步器只能降低 metastability 傳播的機率，不保證在特定拍內解除；解除時間是機率分布，『晚一拍』只是最可能的情形。數量級未量化：final.dcp 的 report_synchronizer_mtbf 只涵蓋 ASYNC_REG 資料同步鏈，`ctrl_reset_event` 這顆 PRE 捕捉 FF 與 `ctrl_startup_release` 這類 reset 型釋放鏈都不在報告中（freeze_check_001）。安全論證不受影響：不定值只出現在 startup_armed 置位之前，被遮蔽的範圍不依賴解除拍數。
- **遮蔽**：未 armed 時 `warm_reset = startup_armed && …` 恆為 0，`bridge_faults`、`irq_ps`、`combined_ps_causes[11]` 都不受影響。該事件往 CTRL 域另經 `reset_events_cdc`（3 級 XPM）；釋放期間 CTRL 側本來就看到 reset，不定值只會讓解除晚一拍。同時 `target_resetn` 由 `pair_resetn` 非同步拉低並需 4 個 ctrl_clk 才釋放，`m_*valid` 被 `target_resetn` 閘控，期間不會有 AXI 交易送到目標。
- **最壞後果**：在冷啟動中，CTRL 側的暖重置指示晚一個 ps_clk 週期解除；不會造成錯誤的 reset 釋放、錯誤的 CSR 授權或寫入，也不會造成錯誤的 RF 發布。HPM1 只管 CSR 存取，RF 發布路徑在 TX owner／PFS；唯一往 PFS 的 `combined_ps_causes[11]` 在未 armed 時被遮蔽，且只會往「多報故障」的安全方向。
  - 更正（2026-11-25）：「下一拍一定清除」「晚一拍解除」是確定性的說法，不準確。同步器只能降低 metastability 傳播的機率，不保證在特定拍內解除；解除時間是機率分布，『晚一拍』只是最可能的情形。數量級未量化：final.dcp 的 report_synchronizer_mtbf 只涵蓋 ASYNC_REG 資料同步鏈，`ctrl_reset_event` 這顆 PRE 捕捉 FF 與 `ctrl_startup_release` 這類 reset 型釋放鏈都不在報告中（freeze_check_001）。安全論證不受影響：不定值只出現在 startup_armed 置位之前，被遮蔽的範圍不依賴解除拍數。
- **建議**：採 **waiver**（`create_waiver -type CDC -id CDC-7`，從 `udp_release/release_pipe_reg[1]/C` 到 `ctrl_reset_event_reg/PRE`，理由寫上述遮蔽條件），保留 E 段 false_path。替代方案是改 RTL，讓這顆捕捉 FF 的 PRE 改用 `!ctrl_startup_ready`（非同步拉起、ps_clk 同步釋放），CDC-7 會變成 CDC-9；代價是要重跑 HPM1 XSim 回歸與一次完整重建，且捕捉時刻晚 2 拍，需要重新確認暖重置的語意。

### 升格狀態

final.dcp（sha256 `5f290515…`）是候選、尚未升格。readback 與 XSim 已通過；待 CDC-7 決定與 28 個 WEA 無 veto 路徑的原因確認後，再提出升格建議。

### 28 個 WEA 查證與 CDC-7 waiver（2026-11-24，唯讀開 final.dcp）

[收據](../results/ps_board_113_integrated_rtl_rebuild_004_wea_waiver_001/RECEIPT.json)；10 個 Tcl 步驟全部 OK，final.dcp 與參考版 SHA 前後不變，沒有寫回任何 DCP。

- **28 個 WEA 沒有 veto 時序路徑的原因：超出該 RAM 寫入寬度的未用 byte-enable 位元。** 28 腳全部與同一顆 RAM 的 ENARDEN 由同一顆 LUT 驅動，輸入錐裡都有 `ctrl_write_veto_latch`，結構上受 veto 控制。RAMB36E2 只檢查設定寬度內的 WEA，所以這些腳沒有 setup 檢查：寫入寬度 18 的 12 顆不用 WEA[2]（12 腳），寬度 9 的 6 顆不用 WEA[1:2]（12 腳），寬度 2 的 2 顆不用 WEA[1:2]（4 腳），合計 WEA[1] 8、WEA[2] 20。WEA[3] 一律接 VCC。**沒有不受 veto 控制的寫入路徑**，上一節「原因待查」一句已由本段取代。
- **CDC-7 waiver**：`tests/rtl/cdc_reset_closure/cdc7_waiver.xdc`（`create_waiver -type CDC -id CDC-7`，只限 `udp_release/release_pipe_reg[1]/C → ctrl_reset_event_reg/PRE`），同時保留 E 段 false_path。套用後 report_cdc 的 Critical 表不再含 CDC-7，`Waived Endpoints` 只有這一筆；`get_waivers` 只有 `CDC-7#1`。理由見上一節的 CDC-7 分析。
- **其餘 Critical**：CDC-1 1、CDC-10 12、CDC-11 4、CDC-12 2，共 19 筆，端點與 20656f34 相同，沒有新增。20656f34 的 20 筆 Critical 中，HPM1 startup_armed 的 CDC-1 已由 RTL 修正移除。這 19 筆尚未逐筆審查。
- 「升格狀態」一節的兩個前提（CDC-7 決定、WEA 原因）均已完成；升格建議另提，由使用者確認。

### 升格紀錄（2026-11-24）

使用者於 2026-11-24 確認：**rtl_rebuild_004 的 final.dcp 升格為現行參考版本**，20656f34 降為回退版本。本文件中所有「目前整合實繞參考為 20656f34…」的敘述，自本節起改以 final.dcp 為準；原文保留作為歷史紀錄。

| 項目 | 內容 |
| --- | --- |
| 現行參考 | `results/ps_board_113_integrated_rtl_rebuild_004/impl/work/final.dcp`，sha256 `5f29051512e6e29a0d17547aa63e28c9cd8212d36c8aeba7322e6811e1e5a4fb` |
| 回退版本 | `results/ps_board_113_integrated_three_first_stages_001/work/qualified.dcp`，sha256 `20656f347d142431d7f695c360da0b26083eb7710e916c17e7183f93eecf5ac0` |
| 搭配約束 | 20656f34 的 qualified.xdc，加上 closure.xdc（A–E 段、E2、CDC-7 waiver），兩者已在 final.dcp 中 |
| 對應 RTL | src/ 現版；與 20656f34 相比只換 HPM1 子 DCP（startup_armed 兩級同步器） |

通過的關卡：

1. 來源可追溯：原版 fabric 的對照件與 Codex IP run 同為 147 LUT／573 FF，其餘照 Codex 的 link／opt／BRAM match 重做，無計畫外網表修補。
2. timing：WNS +0.001 ns，setup／hold／recovery／removal 違例 0，pulse +0.129 ns；280,153 條 net 全繞通，六項 DRC 0。
3. readback：10 張固定表終點、時脈、requirement 與 20656f34 相同，最差 slack 相同或更好；BRAM66、ADC valid 21 PIP、BANK_PINS 相同；692 列 bank 身分相同；UDP skew 相同；ADC→DAC 2,309 列全正。
4. 行為：mailbox／PFS 順序 XSim 816／816，使用本版實測的首級與 veto 飛行。
5. veto 涵蓋：44 個 ENARDEN 全受 veto 控制；28 個無時序路徑的 WEA 為未用 byte-enable。
6. CDC：HPM1 CDC-1 消失，CDC-7 已 waiver，無新增 Critical；2,313 筆段落標籤與端點時脈一致。

剩下的風險：WNS 只有 +0.001 ns；既有 19 筆 CDC Critical 尚未逐筆審查；所有證據停在 DCP／XSim 層級（無 SDF、無 metastability 模型、無上板）；「只重繞仍為負的首級」新流程尚未實跑；新參考尚未產生 bitstream／BOOT。

下一步：19 筆既有 CDC Critical 逐筆審查（將建立 `docs/CDC_CRITICAL_REVIEW_001.md`）；之後才討論 bitstream、BOOT 與上板，均須當次授權。

### 19 筆既有 CDC Critical 審查（2026-11-24，只讀已存報告）

現行參考 final.dcp 剩下的 19 筆 CDC Critical（CDC-10 12、CDC-11 4、CDC-12 2、CDC-1 1）已逐筆審查，見 [CDC_CRITICAL_REVIEW_001.md](CDC_CRITICAL_REVIEW_001.md)。18 筆建議 waiver（reset 釋放鏈前的組合邏輯、多時脈停止條件、sticky 故障旗標、Xilinx／第三方 IP 內部、診斷狀態，最壞都是停止或多報故障的安全方向）；第 7 列 SID1 packetizer 觸發需要先查證觸發錐，必要時改 RTL。尚未套用任何 waiver，等待使用者確認。
- 2026-11-24 更新：18 筆 waiver 已寫入 `cdc_critical_waivers.xdc`，在唯讀開啟的 final.dcp 上連同 CDC-7 共 19 筆 Waived。Critical 剩 3 筆 CDC-10：第 7 列（觸發錐有 `slot_processed` 與 `descriptor_owned` 兩個起點，已提出 RTL 方案、未套用），以及第 2、3 列同一端點在 CDC-12 被 waive 後改報的 CDC-10（待決）。第 15 列 recovery／removal +2.467／+0.424 ns；第 16、19、20 列的 LUT 皆單調、來源皆 sticky；SD-FEC reset 保持 32 個 clk 週期，滿足 PG256 建議的 6 個週期。詳見 [CDC_CRITICAL_REVIEW_001.md](CDC_CRITICAL_REVIEW_001.md) 的「後續」一節。
- 2026-11-25 更新：第 2、3 列改報的 CDC-10 也加了 waiver，在唯讀開啟的 final.dcp 上 Waived 21 筆、Critical 只剩第 7 列；第 2、3 列「短暫解除會被同步器清除、下游還有 guard」的推理已在網表核對成立。report_methodology 的 TIMING-7 顯示 rxoutclk／txoutclk 沒有共同節點，第 15 列先前的 recovery 裕量因此沒有物理意義。凍結清單見 [REFERENCE_FREEZE_5f290515.md](REFERENCE_FREEZE_5f290515.md)，子件溯源見 [SUBDCP_PROVENANCE_001.md](SUBDCP_PROVENANCE_001.md)。

## 升格紀錄：重建 A（2026-11-25）

- 現行參考：`results/ps_board_113_integrated_rtl_rebuild_a_003/impl/work/final.dcp`（sha256 `c213540ad1737cffcf89255347884d56bac06f1eed46e58d56acb13fb643e4dc`），使用者 2026-11-25 同意。回退版本改為 5f290515（rtl_rebuild_004）。上面各節所寫的「現行參考 5f290515」已被本節取代，原文保留。
- 內容：PFS1 watchdog W-a（12,500,000 cycles）、S0-1 的 F2 修正（PFS1、HPM1）、veto B 關卡；F2 兩個同步器第一級加上 datapath-only 8.000／6.400 ns，`ps_qual_release` CLR 設為 false path。
- timing：WNS +0.003 ns、TNS 0、setup／hold 違例 0、WHS 0.000、WPWS +0.129。前一次 `rtl_rebuild_a_002` 未加 F2 約束，WNS −0.679 ns（`pre_qual_sync0_reg[1]`，requirement 0.400 ns），veto 4,015 ps，未採用。
- veto（ctrl_owner_fault → RAM 使能，Slow max）：3,912 ps；PEER／FLIGHT 630／84、1259／243 和 5f290515 相同。
- 凍結清單與全部 SHA：[REFERENCE_FREEZE_c213540a.md](REFERENCE_FREEZE_c213540a.md)。
