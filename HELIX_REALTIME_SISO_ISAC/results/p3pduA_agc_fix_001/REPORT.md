# P3PDUA RX AGC 極性修正

**指定離線關卡已通過，實板驗證待當次授權。** 實跑的長回歸與整板結果依 [REVIEW.json](REVIEW.json) 記錄。適用範圍是離線模擬和 FPGA 建置。

## 修改及對照

基準 BOOT 為 P3PDU `4b759bd182f5724ed9f1c83a04c1d7bb5f5cb8db5f5da38c2141e8f6894ec959`。AGC 的 24-bit 無號 Q8 商在寫入 gain_b0 前取 min(q, 2047)。0x7FF 代表 +7.99609375，0x800 代表恰好 8。回授採樣及生效點繼續分別由 slot_detected、slot_finished 控制。此次使用與父版相同的 AXI 控制模組及 divider。控制暫存器硬重置為 0，session 寫入的操作值為 0x80000320（enable，Vref=800）。商的下限保留 0，乘積縮至 16 bit 的原有行為另計。[兩行 RTL diff](AGC.diff) · [候選 RTL](../../src/rtl/p3pdua/automatic_gain_control_v1_0.v)

## 功能證據

- 定向輸入經實際 vendor divider。商 2048、2049、2176 在父版依序得到 −2048、−2047、−1920；候選三者皆得到 +2047。低端 0、1、2 原樣通過，另測 7.9 附近、2047、約 15.9、16 與更高。各段最後連續 70 拍核對兩級數值，另在 5,429 拍核對 gain_b0/b1 與兩 lane 複數輸出，2,550 拍比對新版 Python estimator。[單元 XSim](UNIT.json) · [模型](../../tests/rtl/p3pdua/model.py)
- 同一 frame101、seed 2、ADC RMS 85、雜訊 RMS 15、Vref 800、空檔 0.18 s 的 Python 回授重播。舊版 0/16，新版 16/16，每個新版 slot 的最低活動增益皆為正，乘積回繞比例為 0。此項使用已校驗的兩級濾波器脈衝響應近似；實際 RX RTL 另行核對。[每槽模型結果](CLOSED_MODEL.json)
- TX 重用原 P3PDU 測台與金向量。既存 N=16 和 N=64 完整 DAC 向量均已逐字重查，新 elaboration 的執行核心 SHA 相同，部分 XSim 序列化輔助檔 SHA 有差異。新 run 的完整狀態見 REVIEW 的 tx_fresh。[已存全量與新前綴](TX_IDENTITY.json)
- 原 RX CSR 與時間戳 FIFO 測台也重新執行，結果收據與基準逐 byte 相同，queued=257、lost=43、recovered_seq=301。[CSR XSim](rx_csr/RECEIPT.json)
- RX 測台使用實際 AGC、兩級 HBF、SSB/PSS、packet_sync、OFDM demod 與 FFT。正常輸入的兩版 AGC 每拍比較 I/Q，再以同一組資料進入共同的固定下游，核對每個窗和 12,180 個 64-bit raw words。使用含固定頻帶外分量的正常測試向量，讓 AGC 維持在非飽和區；弱訊號案例使用指定的 RMS 與雜訊。[RX 測台](../../tests/rtl/p3pdua/rx_tb.sv)
- RX 回歸沿用模擬 fixture 的 SSB delay=10447；BOOT08 的實際 P3PDU S4 程式值為 10392。兩版在共同輸入下逐拍比較 AGC；packet_sync 的 delayIn 只選資料 RAM 寫址，窗開關與 AGC 回授由 syncIn、valid 與 slotCounter 決定。相同 AGC 輸出餵入相同 delay 的確定性下游可比較版本；本測台的 raw SHA 僅適用 delay=10447。實板收據另列。[測台](../../tests/rtl/p3pdua/rx_tb.sv#L21) · [BOOT08 UART](../p3_lab_20261203_P3PDU_boot8/uart.tsv)
- 實板分析工具已在既有 P3PD BOOT02 的 RDGUI Burst 3 交叉驗證，對 w1 反相的窗為 3、5、6、7；窗內反相為 2、3、4、7、15。兩類名單不同，現場須分別核對。[實板歷史反例重播](POLARITY_COUNTEREXAMPLE.json) · [S4／S5／RDGUI 操作計畫](../../runbooks/p3_p0/P3PDUA.md)

## 建置

P3PDU 的 pre-opt linked DCP 只替換 rx_blocks/automatic_gain_contr_0，369 個邊界 pin 對 net 全數相同。OOC 完成。首次 opt 完成後歷史 ILA 腳本的同名變數改寫 incremental 檔案路徑，當次在 place 前停下；第二次保留既有收據，ILA 腳本的獨占建立規則在同一目錄擋下重試。第三次使用獨立 scope 與新的腳位收據目錄；三次均沿用同一份 AGC DCP 和約束。[建置 Tcl](../../src/rtl/p3pdua/build.tcl) · [OOC log](ooc.log) · [首次 log](route.log) · [第二次 log](route2.log) · [第三次 log](route3.log)

首次 Host localhost 的 S4、S5 通過，RD 測台缺少 LiveRD 產品端，首輪 16 框後在 60 秒上限停止。已用相同 Host 搭配實際 headless LiveRD 重驗。第二次因沙箱拒絕 UDP socket 而未執行收發。第三次在 localhost 完成並保留原收據。[首次輸出](host_test.stdout) · [三段回歸](host_tests/HOST.json)

## 最新收據

- TX N=16　新 XSim 全部 1,980,416 words 與父版相符。
- TX N=64　新 XSim 全部 7,921,664 words 與父版相符。
- RX legacy　XSim PASS，0 窗，0 個 OFDM 輸出 words。
- RX candidate　XSim PASS，16 窗，194,880 個 OFDM 輸出 words。
- RX normal16　XSim PASS，16 窗，194,880 個 OFDM 輸出 words。
- RX normal64　XSim PASS，64 窗，779,520 個 OFDM 輸出 words。
最差 setup 在 clk_out2_design_1_clk_wiz_0_0 的 OFDM ILA 記憶體；最差 hold 在 clk_out1_design_1_clk_wiz_0_0 的 TX UPS FIR。current reuse 為 cells 99.98%、nets 99.97%。

Routed WNS +0.004 ns，WHS +0.009 ns，TNS 0.000 ns。差額 CLB LUTs +6、CLB Registers -1、Block RAM Tile +0、URAM +0、DSPs +0。
[最差 setup](worst_setup.rpt) · [最差 hold](worst_hold.rpt) · [Cell／net reuse](reuse.rpt) · [整板資源](util.rpt) · [路由摘要](ROUTE.json)

BOOT_P3PDUA.bin SHA-256　`af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`。拆包逐 byte 核對 FSBL、PMUFW、APP 相同，PL 符合新 bitstream。[BOOT 與分區 manifest](BOOT_MANIFEST.json)

Host SHA-256　`36e03ef11640e7a9d3716ab3d2bb7fb4b5f1c79785ec8281ec3659e2dda7b22d`。P3PD、P3PDU、P3PDUA 及錯誤 name/SHA 組合經編譯後核對；localhost 分別回收 16、64、3×16 框。[Host 建置](host/BUILD_RECEIPT.json) · [身分與模擬](host_tests/HOST.json)
