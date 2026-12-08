# 方案 A 第一關 — 有限 TX replay 的首窗與尾窗

核准起點是台北時間 **2026-12-09 02:18:43**，96 小時截止為 **12-13 02:18:43**。本關以 P3PDUA 的 BOOT `af817d3b…`、routed DCP `8482b8f5…` 與 pre-opt DCP `b79cef0a…` 為基線。[授權與驗收修訂](APPROVAL.json) · [映像與分區身分](../p3pduA_agc_fix_001/BOOT_MANIFEST.json)

**第一關未通過，施工已停止。** 正常 frame101 的完整 N=1 尾窗通過。方案 A 的接收端只看同步後的 TX-valid 電位和 PSS 判決。對「每個 burst 最多 N 窗」這個要求，現有接線與規則容許一個反例。12/09 04:55 前已停止本次六個尚在執行的 XSim kernel。追蹤 RTL、候選單元／完整 XSim、OOC、整板 timing 與映像均未進入。[決策收據](REVIEW.json) · [機器檢查](review.py)

## 為什麼第 17／65 筆有機會進 FIFO

先用基線 TX 驗出有限 replay 的有效電位，再測跨域至 RX 的 XPM。當 RX 首次看見 gate 為高的那一拍恰有已對齊候選 `C`，方案 A 允許將這一拍作為 w0。往後每隔 T 開窗，確認範圍的結算則晚 32 拍。若 RX 看到的電位多維持一拍，第 N+1 個中心仍落在 gate 內，即使該中心完全沒有 PSS。下表中的 gate 是真實 XPM 模擬輸出，候選時刻是測台刺激，開窗決策由核准規則的 K=2 參考模型產生；輸出經基線 `p1_rx_records` 的 256×96 FIFO，逐筆 POP 核對 seq/tick 及 lost。測台採用正常 ILA 量到的上一框 TLAST 在下一中心前 8 拍。[XSim 測台](../../tests/rtl/rx_tracking/admission_edge_tb.sv) · [基線 FIFO](../../src/rtl/p3plus/telemetry.sv#L14) · [觀察值](admission_edges_003/xsim.stdout)

| 情境 | N | RX 看見的 gate 寬度，RF ticks | FIFO 實讀／lost |
|---|---:|---:|---:|
| 首個 C 位於量測範圍內，距 gate 開頭 83,271 拍 | 2 | 247,553 | 2／0 |
| 首拍有 C，跨域相位固定 | 2 | 247,552 | 2／0 |
| 同一組候選，只有脈寬增加一拍 | 2 | 247,553 | **3／0** |
| 首拍有 C，之後 N−1 次確認相隔 T，靜默槽無 C | 16 | 1,980,417 | **17／0** |
| 同樣條件 | 64 | 7,921,665 | **65／0** |

N=2 只需在正常候選之外插入一次首拍 C。N=16／64 的刺激還要求整串確認相對這個錨點等距。舊版完整 detector 的 N=16/64 各有 15/63 個完全相同的相鄰間隔；實驗把第一拍移到 gate 邊緣，這個**絕對相位是注入值**。既有存檔沒有同拍 TX-valid／RX C，也沒觀察到板上第 17 或 65 筆。兩個 MMCM 輸出在基線 timing 表中具有相同名義週期、相位；本測試的 ±1 ps 是數位敏感度刺激。Vivado 2022.2 的 XPM scoped Tcl 在時脈物件不同時會對目的首級設 `set_false_path`。基線 WNS 無法為未接上的新跨域電位提供固定脈寬保證。[五組實驗收據](admission_edges_003/RECEIPT.json) · [既有 RX16](../p3pduA_agc_fix_001/RX_normal16.json) · [既有 RX64](../p3pduA_agc_fix_001/RX_normal64.json) · [XPM scoped Tcl](/home/lab609/Xilinx/Vivado/2022.2/data/ip/xpm/xpm_cdc/tcl/xpm_cdc_single.tcl#L5)

若以 RX 拍將 gate 寫成半開區間 `[0,W)`，第一個中心為 `a`，相鄰 marker 間隔至少為 T，最多可容納 `1 + floor((W−1−a)/T)` 筆。取 `W=N×T+1, a=0` 就是 N+1。Host 的 `WINDOW_BEFORE_TX` 是上傳前的一次 FIFO 讀取，不能約束稍後第一個可收拍是否有候選。正常 frame101 的 PSS 在符號 8，已量得的中心離邊緣很遠；這支持標稱情境，仍不足以證明採用舊 cell-ID／threshold 判決的硬體一定會拒絕首拍 C。[Host 實際順序](../demo_prep_003/native_final/burst.hpp#L48) · [真實 TX 與 detector 的 N=1 對照](rx1_recorded/CAPTURE.json)

**建議只調整 ACQUIRE 對第一個 C 的資格**，要求同步 TX-valid 在此前已連續為高 32 個 RX 拍，錨點仍取實際 C。以本次兩端 2–5 拍的 CDC 預算，gate 最多展寬 3 拍。32 拍也涵蓋首窗左側確認區間。在「每次重擷取距前一 marker 至少 T」的原規則下，這足以消除上表的數量反例。仍須以完整接收鏈驗證真正尾窗的右側確認餘裕、最後 IQ、漏掉第一個 PSS、切換 burst，以及 RX enable／soft reset。此提議保留原定首窗與跨 burst range 原點的定義。只有新條件另獲核准才進行實作。

## 量哪兩條邊界

令 `T=123776` RF ticks、`c` 為 RX 端第一個合法開窗拍。要讓 N 框原樣接收，同步後的 TX-valid 必須覆蓋 `c+(N−1)T±32`，並在 `c+NT−32` 以前撤銷。檢查的是「還能不能開始新的一窗」。已經開始的最後一窗可能在 TX-valid 降下很久以後才產出最後一筆 FFT 資料，仍需湊滿 12,180 個 64-bit 字和一個 TLAST。對照測試故意讓 TX-valid 持續，檢查器應看到多出的第 N+1 窗。[開窗與 RAM](../rx_tracking_design_001/PLAN.md) · [尾端檢查器](../../tests/rtl/rx_tracking/check_boundary.py)

| 既有硬體或本次量測 | 核對結果 |
|---|---|
| TX-valid 的驅動與消費者 | pre-opt 的 `tx_blocks_m00_axis_TVALID` 由 UPS `U0/B2/validOut_INST_0/O` 驅動，和原本的 DONE32 monitor 共用。routed 基線外層未使用的 pin 已被修剪；同一 LUT 和內側 monitor net 仍在。整合位置是 pre-opt。[linked](linked_valid.tsv) · [routed](routed_valid.tsv) |
| 時脈與 RX enable | DAC 用 `clk_out1`，SSB、demod 用 `clk_out2`，兩者均為 245.76 MHz。12/08 實機 S4 既存 ILA 中，RX enable 在全部 131,072 拍為 1，樣本 1,024 與 124,800 都有 marker。[DCP 腳位](PARENT.tsv) · [ILA 身分](../p3_lab_20261208_P3PDUA_boot1/P3PDUA_20261208_BOOT01_ILA_S4_05/CALIBRATION.json) |
| 擬採同步器的行為 | XSim 的 XPM 為來源一級、目的三級。8 組靜態相位的上升與下降傳播各為 12,718–16,280 ps，同一相位的兩個延遲相同。邊界計算分別展開到 2–5 RF ticks；亞穩態的 MTBF 和繞線時序屬後續硬體檢查。[XSim 收據](cdc_host/RECEIPT.json) |
| TX 連續拍 | 實際 TX buffer → OFDM → UPS XSim 的 N=1/2/16/64 都由第 21,729 拍開始，各連續輸出 N×123,776 拍。新補的 N=2 為 247,552 拍、無洞、DONE32=2；DAC 向量逐字核對 golden，四種長度的首框與穩態框各有獨立 SHA。[N=1](../p3pdu_tx1_001/RECEIPT.json) · [N=2](tx2_host/RECEIPT.json) · [N=16](../p3pduA_agc_fix_001/tx16_host/RECEIPT.json) · [N=64](../p3pduA_agc_fix_001/tx64_host/RECEIPT.json) |

## 實機存檔如何限制時間差

12/08 兩場的 226 個 SENSE 與 225 個 COMM，均以實際上傳的 SHA 和順序排列的全部 RX raw SHA 配對到 pcap。每份上傳在第 8 個符號（從 0 起算）、子載波 806–932，都含同一條完整 PSS0。12/07 的 S5 獨立以全部 64 份 raw 配對。這些都是原 P3PDUA 的既有接收資料。[逐 burst 界限](CAPTURE_BOUNDS.tsv) · [PSS 與 S5 配對](FIELD_REFERENCE.json)

Host 發出最後一個上傳封包時，TX buffer 還要收齊全 grid 才能放行。第 i 份完整 raw 的末封包抵達 Host 時，demod 至少已從對應 marker 走過 123,480 拍，才能取到最後一個符號的 FFT 輸入。保守地捨去最後半個短 CP 加一個雙樣點有效拍；另為 pcap 的微秒時間量化加上 1 µs。對單一 burst，以每一份 raw 都能成立的不等式取最小上界。若只有少量 IQ，採用最早可能的 stamp 序位。這個計算用因果順序限制同一交易，pcap 的時間戳並非 FPGA 的 TX 邊緣。[計算程式](pcap_bounds.py) · [整框後才放行的 TX buffer](../../src/rtl/p3plus/tx_buffer_top.v#L45)

| 存檔 | 首 stamp 相對 TX 起點的最寬上界 | 距一個 slot 的差 |
|---|---:|---:|
| 12/08 SENSE，226 個 N=16 | 121,384 ticks | 2,392 ticks |
| 12/08 COMM，225 個 N=2 | 122,772 ticks | 1,004 ticks |
| 12/07 S5，一個 N=64 | 113,095 ticks | 10,681 ticks |

上述差值尚須計入 ±32 確認窗與 CDC。這組資料能限制該兩次開機的接收時刻；預測器開啟後的效果須由新映像取得。AMD 說明 ADC 與 DAC 各有跨時脈 gearbox FIFO，延遲可隨初始化而異。現有 ILA 記錄 RX marker；兩個時脈域的 TX-valid 與 RX marker 沒有同拍的實機探點。[PG269](https://docs.amd.com/r/en-US/pg269-rf-data-converter/Detailed-Description) · [實機探點](../ila_demod_busy_plan_001/PROBES.tsv)

令 `d` 為首個被正確取得的 PSS 中心相對其所屬 TX 槽起點的偏移，並令 CDC 的升緣與降緣獨立落在 2–5 拍。保持首末中心的整個 ±32 區間、同時排除下一個區間，等價於整數條件 `37 ≤ d ≤ 123745`。若漏了前幾個 PSS，第一個真的 C 重新起算，只剩原 burst 中尚未播完的槽數。此式只描述可用的時間範圍；實際 `d` 由 RX detector 的量測決定。將既存存檔的各組最寬上界帶入，距上限分別還有 2,361、973、10,650 拍。[計算與反例](../../tests/rtl/rx_tracking/check_boundary.py)

另依 routed clock 表的 **4,069 ps** 週期，以真正的 XPM 跨過 N=1、2、16、64 的全部有效拍。32 組固定相位的脈寬都恰為 N×123,776。另 8 組在兩個邊緣間將目的端相位由 +1 ps 換到 −1 ps 或反向，分別量到 **多一拍／少一拍**。例如 N=16 時為 1,980,417／1,980,415 拍。這是 XSim 的相位擾動試驗；邊界計算保留兩端獨立的餘裕。實機的相對抖動尚未量測。[routed clock 表](../p3pduA_agc_fix_001/route_timing.rpt#L165) · [40 組 XPM 收據](cdc_bursts/RECEIPT.json)

數位測台保留真正 TX 的首框啟動暫態，每框的 123,776 個 DAC 字以其個別 SHA 對照。RX 路徑使用 P3PDUA AGC、LOW 降採樣、PSS、基線 `packet_sync` 與 FFT demod，延遲設定取實機 R0=10392；nominal 類比通道以配對的複數基頻、RMS 500、雜訊 15 與原 AGC 測台的帶外項建模。時間表一律以 RF 拍計數。另一個案例採樣 TX 無效拍的實際 TDATA，並納入實機設定中 CFO bypass 的一級暫存；DAC 的 TVALID 降下時仍可能取樣非零 TDATA。兩種閒置輸入條件分列。[輸入與來源 SHA 檢查](../../tests/rtl/rx_tracking/boundary_capture.py) · [接收測台](../../tests/rtl/rx_tracking/boundary_tb.sv) · [先前 idle IQ 對照](../../../research/helix_tx_idle_rx_shadow/REPORT.md)

N=1 的實際 TX XSim 在第 145,504 拍送最後一個有效字 `ff0e15eefaef11c9`。第 145,505 拍起 `TVALID=0`，但匯流排保持另一個值 `12fc047a15860553`，涵蓋要求的後續 247,552 拍。這能區分「停止開新窗」與「送進接收器的 IQ 全是 0」。兩次 12/08 場次另重播全部 4,066 筆實機 stamp 的相對節拍，涵蓋原本的 20 份缺 IQ，推算時只使用各 burst 的實測時戳差及 pcap 所容許的偏移區間。[逐拍 TX 轉態](tx1_allbus/idle_bus.rle) · [TX 收據](tx1_allbus/RECEIPT.json) · [存檔重播](ARCHIVED_REPLAY.json)

同一組 N=1 改以 TX 離開 reset 的第 99 拍為時間零點，TX-valid 區間是 `[21630,145406)`，實際 marker 在 **104901**，下一個預測中心是 **228677**。在兩份相同的基線 `packet_sync` 中，只對其中一份的新開窗要求加上有限區間，並在第一個靜默槽額外送一次要求。兩份輸出的 15,472 個雙樣點字逐字相同，其中 10,408 個在 gate 下降之後，最後 FFT grid 的第 12,180 字於 **231264** 拍完成。靜默槽沒有多出 marker。以保守的 2–5 拍 CDC 分別掃兩條邊緣，首窗、尾窗、靜默窗的最小餘裕依次為 **83,234／40,474／83,234** 拍。[RX 時序](rx1_recorded/rx_events.tsv) · [逐字及靜默反例](rx1_recorded/xsim.stdout) · [同拍輸入身分](rx1_recorded/CAPTURE.json)

另選用 12/08 檔案場第 120 個 burst 的兩份 COMM，兩筆登記的同一份相機 TX grid SHA 為 `e92ba82875a6dcfd18a4e011505a4f2dc1046e794c8412781fe853f585536ac3`。原定以 COMM 自己的 DAC 字、閒置 TDATA 與額外 39,424 拍的模型延遲測最晚邊界。停損時此例只跑到 TX 前段，沒有 COMM RX 結果。AMD 對 RFDC 類比實數模型列出的支援工具為 Questa。本次 XSim 的通道為已知的複數基頻模型。[12/08 COMM 輸入](../tdm3_20261208_195713/p3_run/Burst_120/Grid.index.json) · [停止收據](tx_comm2_allbus/STOPPED.json) · [PG269 模擬範圍](https://docs.amd.com/r/en-US/pg269-rf-data-converter/Simulation)

封存時，採實際閒置 TDATA 的 RX N=2／16／64 分別已寫出 1／1／6 份完整 grid，這三個測試只保留前綴。另有零閒置模型的完整 N=1／2 參考、實際 TX N=1／2 收據；各自的適用範圍分列。更早兩次測台編譯分別遇到保留字與未指定預設 timescale，已保留原 log，最後有效的介面實驗為 `admission_edges_003`。[RX2 前綴](rx2_allbus/STOPPED.json) · [RX16 前綴](rx16_allbus/STOPPED.json) · [RX64 前綴](rx64_allbus/STOPPED.json) · [TX2](tx2_allbus/RECEIPT.json) · [初次編譯](admission_edges/xvlog.stdout) · [初次 elaboration](admission_edges_002/xelab.stdout)

## 驗收分母

正式上板條件為同一場 ON **連續至少 300 個 SENSE、0 DEGRADED、0 PARTIAL、0 FAULT**。以 300 個 burst 計是 4,800 份 raw、4,800 筆 stamp 和 4,500 個恰為 123,776 ticks 的 burst 內相鄰間隔。OFF 的比較基準先用 12/08 的 226 個 SENSE、6 次降級與 20 份缺 IQ，另跑 300 個 OFF 為選做。burst 內對齊是首窗之後的 RF 取樣節拍；跨 burst 會重新取得首窗，其 range 原點另作統計，只報告。這一輪沒有實板驗收。[12/08 原始分析](../../../results/analysis_20261208_001/DEGRADED.json)
