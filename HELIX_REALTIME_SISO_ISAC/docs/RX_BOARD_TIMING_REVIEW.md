# UDP、RF reset 與整板資料路徑審查

時序參考仍採用 **68／0／0** 的整板，WNS −2.650 ns、TNS −34.987 ns，routed DCP 為 `84a5a4fcfe3e0cf23fa23d1b99e60dbc07b21a119da0d7beb516b061c0379109`。原生 UDP 與兩個 PFS RF release CLR 已完成離線驗收。新 TX 交易版為 164／0／0，停鐘後具資料隔離的 stream manager 版為 311／0／0。兩版各自在 68 的實體參考上只換一個原生子 DCP。68 版仍有停鐘 reset 後舊資料可能送到新格的缺陷。[四版同階段比較](../results/ps_board_068_transaction_portfolio_001/ROUTED.tsv) · [可攜審查包](../results/ps_board_068_transaction_portfolio_001/HELIX_BOARD_TIMING_REVIEW.zip)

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
