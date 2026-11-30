# 重建 B 整板驗收

2026-12-01。**B002 已完成 implementation，保留為候選，正式參考維持 A。** B 的 routed DCP 通過 A 的九項關卡及新增的 CDC、FIFO 到達時間與例外範圍檢查。19 個彙總關卡有 18 個 PASS。定稿要求 `no_output_delay=0`，Vivado 的實際 headline 為 2，這兩支均有已批准的 GPIO B1 例外。此次未升格、產生 bitstream／BOOT、連板或執行 RF。[定稿](../../docs/VIVADO_REBUILD_B_PLAN_001.md) · [全部關卡](GATES.json) · [唯讀量測收據](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/RECEIPT.json)

## 版本與經過

- B001 在 place 前因 ASYNC_REG 預期 67、實得 55 而停止。FRAME_FIFO 寫指標是由 update/ack 保護、目的端以 CE 取樣的 12-bit 資料；其第二級在這個配置未被使用。B002 修正了約束與斷言。107/107 個 pre-place 檢查通過，routed DCP 重開後再次通過，包含 3 個精確時脈、四組各 12 個 bus 端點、43 個逐名同步 FF、12 個未誤標 ASYNC_REG 的資料 FF、兩個 GPIO。B001 的紀錄保留。[B001](../ps_board_113_integrated_rtl_rebuild_b_001/RECEIPT.json) · [B002 約束](../../tests/rtl/rtl_rebuild/rebuild_b_closure.xdc) · [逐項 routed 斷言](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/REBUILD_B_XDC_CHECK.tsv)
- 比對 A/B 兩份 Vivado link log 實際讀入的 117 個 mount，逐檔重算 SHA。116 個沿用 A，29 個自家子件中僅 stream manager 改為 `0b64f6b9fde1642535ba6604b92da05930dc71bd702bc6c988892b1153488bb3`。OOC 實際綜合 ipshared/5796 的候選 RTL `ef6baa5a…`，1356 個 FF，較原子件多一個。整板 `closure.xdc` 是 A 的完整內容追加 B，SHA-256 `8e5bf2689ce1342bc2a11360a47fd6cd807659dfcc24f1b0c0b9b6ea45b4575a`。[117 個 SHA](LINK_A_B.tsv) · [OOC 身分](../ps_board_113_integrated_rebuild_b_children_001/stream_manager_0_RESULT.json) · [綜合日誌](../ps_board_113_integrated_rebuild_b_children_001/stream_manager_0/replay/stdout)
- 既有 row7 差動 XSim 與 027 兩份具身分的 97,440-byte grid 對照均 PASS。另以實際 packetizer 的兩級 VHDL 同步器和上升緣偵測、6.400/4.069 ns 兩鐘掃 32 個相位，涵蓋最短受測連續完成間距、descriptor 同拍清除、reset 與重新開始。每個相位均收到 32 筆連續合法完成及 reset 後第 33 筆，descriptor 與 reset 的抑制案例沒有額外 start。這是數位行為與交易次數驗證。[單元 XSim](../rebuild_b_row7_xsim_003/RECEIPT.json) · [32 相位](../rebuild_b_row7_phase_001/RECEIPT.json) · [027 數位對照](../rebuild_b_027_regress_001/RECEIPT.json)
- 02:23 開始 B002，03:15 完成固定 guard 量測。Vivado nice 10、CPU 8–11、最多 4 threads；共用主機的其他使用者程序列在 precheck。link/opt、BRAM match、以 A 作參考的 incremental implementation 與 guards 全部 rc=0。ref/opt/A impl 三棵指定輸入樹的前後 SHA 相同。第一版流程的 `12-13642` incremental 適用性警告在 A/B 都存在。B route 後 cells/nets/pins 的實際 current reuse 為 99.99% / 99.68% / 98.15%。[建置收據](../ps_board_113_integrated_rtl_rebuild_b_002/RECEIPT.json) · [執行階段與執行緒](../ps_board_113_integrated_rtl_rebuild_b_002/impl/work/STAGES.tsv) · [實際 reuse](../ps_board_113_integrated_rtl_rebuild_b_002/impl/work/REUSE_ROUTED.rpt)

## Routed DCP 與關卡

A 參考 SHA-256 為 `c213540ad1737cffcf89255347884d56bac06f1eed46e58d56acb13fb643e4dc`。B002 選中 physopt_routed.dcp，final SHA-256 為 `e45703227ee1a8c7676416f5a7053abdd7e48babbcb2273ed81f89f9c4b7e19c`。最差 setup 是 RX AXIS interconnect → RX controlled buffer FIFO BRAM 的 DINADIN[0]，4.069 ns 關係時脈，data 3.776 ns（走線 3.429 ns），餘裕 3 ps。[候選 DCP](../ps_board_113_integrated_rtl_rebuild_b_002/impl/work/final.dcp) · [選擇紀錄](../ps_board_113_integrated_rtl_rebuild_b_002/impl/work/CHOICE.tsv) · [詳細時序第 10,346 行](../ps_board_113_integrated_rtl_rebuild_b_002/impl/work/TIMING.rpt)

| 對象 | 判定及分母 |
|---|---|
| STA／route | WNS +0.003、WHS 0.000、WPWS +0.129 ns，TNS/THS/TPWS 都是 0。Setup/recovery、hold/removal、pulse-width 失敗端點分別 0/604,675、0/598,328、0/187,973。280,257/280,257 nets 完整繞線，0 routing errors。[STA](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/TIMING.rpt) · [route](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/ROUTE.rpt) |
| CDC 第 7 列 | A→B 完全忽略 waiver 的 Critical 20→19，DCP 內建 waiver 3→2，套相同三份 signoff waiver 後 1→0。三組差集均無新增 Critical。B 的 packetizer 同步器 D 腳唯一實體 driver 為 `rx_owner/legacy_slot_recv_reg/Q`，兩級、CDC-3 Info。A/B 內建 waiver 物件同為 20，同三檔後 23；effective XDC 的 185 筆定義逐 scope、命令、端點相同，時間戳另計。[逐 pin 驅動](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/ROW7.tsv) · [A 完全不採 waiver](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/survey/A_CDC_NO_WAIVER.rpt) · [B 完全不採 waiver](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/CDC_NO_WAIVER.rpt) · [B signoff CDC](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/CDC_WAIVED.rpt) |
| F2／watchdog | F2 123 筆具名 cell 與 A 相同；兩個 D 分別受 8.000/6.400 ns max_delay 約束，兩個 CLR 的例外判讀相同。age 32 FF，第 2/3 列兩端點存在。WD 32 筆唯一 edge key、timed/ignored、slack 與 A 整檔一致。[F2](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/F2_CONSTRAINTS.tsv) · [watchdog windows](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/WD_EDGES.tsv) |
| Readback／veto | 10 張指定 guard 表逐一同分母、同身分，有 slack 的表各自最差 max/min 與 A 相同。66 BRAM、ADC valid PIP 逐 byte 相同；692 個 bank 記錄身分相同。veto 的 148 個唯一有效 Slow/max start/target 與 A 一致（44 ENARDEN＋104 WEA），最慢 3912 ps，既有 3922 ps XSim 上界已涵蓋。[guard 收據](../ps_board_113_integrated_rtl_rebuild_b_002/measure/guards/RESULT.json) · [veto 原始量測](../ps_board_113_integrated_rtl_rebuild_b_002/impl/work/VETO_RAM.tsv) |
| GT 群組／第 15 列 | 兩個 6.400 ns GT 時脈、6.206 ns TX PCS 時脈及來源 pin 與 A 相同。A 的 37 timed 加 2 個原 ignored pin-pair 全保留，B 的 RX→TX 21、TX→RX 18 均是 Asynchronous Groups，包含四個 row15 CLR。以 min/max 展開有 78 個方向/launch/capture key，A、B 差集為空。PCS 四向皆無路徑；25 組目的域後級各有帶 slack 的 min/max，24 組 update→CE 也各有正常 min/max。Vivado 預設在無 timed path 時可傳回無 slack 的 exception path，同一路徑可依不同 transition 重複報出；表內依 pin、clock、min/max 和實際 exception 辨認。[時脈互動](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/survey/CLKINT.rpt) · [A 展開](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/survey/A_GT_ALL.tsv) · [B 展開](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/GT_ALL.tsv) · [CE](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/FRAME_FIFO_CE.tsv) |

### 寫指標到達與取樣

FRAME_FIFO 正常運作時，來源只在上一個 update 已獲 ACK 後同拍更新資料和 toggle。目的端 sync2 與 sync3 的 XOR 成立才鎖存整筆指標。即使第一級在最早可能的目的 edge 接收 toggle，資料取樣最早是第三個目的 edge，間隔 12.800 ns。reset 清除資料與握手由原 reset 契約管理。[來源第 329、404、425 行及目的第 480 行](../../board/bd/cwd/udp_stack_0/seed_package/hdl/axis_async_fifo.v)

| routed 量測（ns） | Slow | Fast |
|---|---:|---:|
| 12-bit 寫資料 C→D 各 bit 最大值的範圍 | 2.630–4.228 | 1.663–2.820 |
| 寫／讀兩條原生 6.400 ns bus skew 的 actual | 2.538 / 1.288 | 1.612 / 0.818 |
| 12 個寫資料 + 其 update 共 13 路，最大相對偏差 | 4.081 | 2.695 |
| 距最早有效取樣的保守餘裕 | 7.627 | 9.013 |

群組優先於一般跨鐘 max delay。逐 bit 的原始查詢使用 `-user_ignored`；兩角、兩模式，各有 12 個寫資料、12 個讀指標及 1 個 update 的有效資料延遲。另於已繞 DCP 的記憶體副本、完成原生量測後，將 13 路合併量測 bus skew。Vivado 的相對到達含 launch/capture 時脈樹、C→Q、routing、setup/hold 與相對 CRPR。表末以 12.800 ns 扣該角最壞相對偏差、兩個目的週期各 0.046 ns uncertainty，再保留 1.000 ns 分析裕量。這個界線適用於 STA 所建模的角落及時脈，未量測實體 metastability 或 MTBF。分析未寫回 DCP。[逐 bit 絕對量測](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/FIFO_PATHS.tsv) · [Slow 相對路徑](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/CONTROL_RELATIVE_SKEW_Slow.rpt) · [Fast 相對路徑](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/CONTROL_RELATIVE_SKEW_Fast.rpt)

## 升格前的決策

1. **GPIO 的字面關卡未過。** C11/B12 是已批准的靜態 SPI 讀回選擇線。Vivado 實報無 output delay 且無例外 0，有 user false path 2，headline 合計 2。TIMING-18 與 TIMING-7 均由 2 降為 0。若採納「有效取樣窗口穩定、無例外為 0、恰此兩支有例外」，應由使用者另行核定判準並保留原 FAIL；若仍要求 headline 0，須提供板外時序契約及實際可用的 min/max。[check_timing](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/CHECK_TIMING.rpt) · [GPIO 腳位](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/GPIO.tsv)
2. **新增 methodology warning。** PDRC-190 兩筆，bad_frame/good_frame 的 sync2→sync3 未同 SLICE；setup/hold 分別 +5.914/+0.062、+5.900/+0.136 ns。另有 TIMING-28 三筆，GT 自動派生鐘以名稱引用。後續可評估兩鏈同 slice 的可放置性與實際同步解析時間，GT 約束可改以已驗 pin 取得 clock。原 TIMING-9 仍 1 筆，其物件資料未提供具名端點，無法將此 aggregate 歸為 row7。[Methodology](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/METHODOLOGY.rpt) · [後級時序](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/SYNC_DOWNSTREAM.tsv) · [TIMING-9 物件](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/work/TIMING9_OBJECTS.txt)
3. **進 TX 前必須處理 DSP。** A 661 條逐例外調查在 B 為 662，唯一新增為精確選兩支 GPIO 的 false path。原 661 條的 scope、命令、物件數、endpoint 數及 clock-pair 分布相同。14 條 DSP 來源例外在兩版均涵蓋 5,194 筆同鐘紀錄，264 筆 data delay >4.069 ns；SSB_LBM 佔 232 筆，最大 5.249 ns。解除例外後的 setup slack 仍待求證，與 Q3 LBM 的因果為 UNKNOWN。MTS TIMING-2/4 與缺板外資料的 PL SYSREF 仍 deferred；TX/RX native cold qual 和 ready CSR 歸重建 C。[逐例外](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/survey/EXC_RECORD.tsv) · [逐路徑](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/survey/EXC_PATHS.tsv) · [MTS](../ps_board_113_integrated_rtl_rebuild_b_002_gates_001/survey/MTS_CLOCKS.tsv)

建置收據 SHA-256 `e6146d21302911082705e71c21479b971723533f1edf9b645f1a4ea9f51f7acf`，唯讀量測收據 `750227ad3db3b21b176e469323a52f353e268bee5402d69e0b6e895689e8856c`，完整判讀 `ea76c374c45d68df25f3e6a53a9009bf16387d45d40ab52c87c47c3989507c2e`。[驗收器](../../tests/rtl/rtl_rebuild/rebuild_b_signoff.py) · [routed 探針](../../tests/rtl/rtl_rebuild/rebuild_b_gate_probe.tcl)
