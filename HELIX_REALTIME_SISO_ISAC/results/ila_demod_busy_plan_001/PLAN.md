# P3PDUA 以既有 ILA 區分 RX demod 忙碌與下游排空

本程序供下次實驗使用。本次只對已保存的 LTX、RTL 和收據做離線核對。BOOT03 的直接觀察是 16 筆時戳、14 份 IQ、板端 sent=14。依 tick 與 UDP 到達模型，最可能缺 seq 18、24。事後 POP 的 31、32 是佇列尾端。ILA 的目標是在**同一個有效 IQ 拍**看見新 marker、當時的 FSM 與其後的接納行為。[故障時間線](../demo_onboard_20261207_v22/drain.json) · [逐槽資料](../demo_onboard_20261207_v22/fault_slots.tsv)

## 1. 確認身分與共用主機

1. 兩位操作者先核對實體板卡、纜線標籤／序號、預約時段。由另一位使用者自行確認其 GUI、伺服器、串流程式未使用這條鏈；有衝突就改時段。保留當時的 `ps -eo user,pid,ppid,args | rg 'hw_server|cs_server|[v]ivado|run_rf_stream'`、`ss -ltnp`、`ss -uanp`。另一位使用者的 GUI 可以保持運行；不得接入、斷開、重啟、改 port 或終止其程序。若還有其他線材，先確定 2022.2 對本纜線的精確 selector，以伺服器的 `jtag-port-filter` 限制到本線。無法隔離就停在主機檢查。
2. 以該次開機的 BOOTSESSION、K1 及 UART 識別板卡。BOOT `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`；原始 .bit `1c26a078e43221b3dba59523e44e73cf044b6224136f991c92fdec8e1c2d814a`；本次 LTX `0648ec42653dd6fbde5bcd8b589f2685e7e3506552fda2bfd172c1808a30febe`。兩顆 UUID 舊映像也可能相同。LTX 只用來標探針。[BOOT manifest](../p3pduA_agc_fix_001/BOOT_MANIFEST.json) · [實際 LTX](../p3pduA_agc_fix_001/p3pdua.ltx)
3. 得到**本次 JTAG／ILA 觀察**的同意後，在自己的終端前景開獨立 hw_server。以現場未用的 loopback port 代入，記錄 PID、命令、開始時間和日誌。 `-p0` 關閉預設四個 GDB listener。若只有協調好的唯一 USB JTAG，可用下例。若有多條線，另加經現場核實的 `-e "set jtag-port-filter $P3_CABLE_FILTER"`。不要用未過濾的探測去猜哪一條屬於自己。以 `ss -ltnp` 確認 listener 的 PID、位址與埠；若任何元件會重用他人的服務就停下來。

```bash
# 新目錄 ILA_OUT 由操作者指定；例示的 43121 必須先確認可用
P3_ILA_PORT=43121
export P3_ILA_PORT
/home/lab609/Xilinx/Vivado/2022.2/bin/hw_server -p0 -s "tcp:127.0.0.1:${P3_ILA_PORT}" -L"${ILA_OUT:?}/hw_server.log"
```

4. 在**自己的** Vivado 2022.2 Hardware Manager，明確連到這個 port。以下 Tcl 片段中 `P3_TARGET_NAME` 為當班已核對的完整 target 名稱（含序號），第二個終端也要設定相同的 port。選錯、重名、線被占用或屬性不符就關閉自己的連線。勿使用 Auto Connect、預設 3121、任選第一個 target、program device 或 refresh programming file。

```tcl
open_hw_manager
connect_hw_server -url 127.0.0.1:$::env(P3_ILA_PORT)
set srv [current_hw_server]
set matches {}
foreach t [get_hw_targets -of_objects $srv] {
    if {[get_property NAME $t] eq $::env(P3_TARGET_NAME)} {lappend matches $t}
}
if {[llength $matches] != 1} {error "cable identity mismatch"}
set target [lindex $matches 0]
open_hw_target $target
set devs [get_hw_devices -of_objects $target -filter {PART == xczu48dr}]
if {[llength $devs] != 1} {error "unexpected FPGA chain"}
set dev [lindex $devs 0]
current_hw_device $dev
set ltx [file normalize results/p3pduA_agc_fix_001/p3pdua.ltx]
set_property PROBES.FILE $ltx $dev
if {"FULL_PROBES.FILE" in [list_property $dev]} {set_property FULL_PROBES.FILE $ltx $dev}
refresh_hw_device $dev
foreach c [get_hw_ilas -of_objects $dev] {report_property $c}
```

只在專案子目錄執行以上相對路徑。保存 CELL_NAME、UUID、時鐘、CONTROL.DATA_DEPTH、TRIGGER_MODE、TRIGGER/CAPTURE_CONDITION 與每個 logical probe 的名稱、映射、寬度及 comparator。輸入 core `dd8886ae9ab355acbfac2afa1de3c9df` 歷史深度 131072；頻域 core `b4c0fe667dfc58f39538d3022463ceef` 為 16384。以本次 readback 核對。有些 physical port 被拆成多個 logical probe，例如 input p0 的 bit0 單獨成 1 bit、p8 的 bit6 獨立。若 GUI 合併為 bus，對照實際 MAP/WIDTH 設遮罩，勿憑名稱尾碼猜對象。[逐片 LTX 對照](PROBES.tsv) · [2022.2 歷史屬性核對](../../../research/HELIX_RX72_IDLE_VALID_UNCACHED_LIVE_PREP_001/hw_chunk_manager.tcl#L313)

## 2. 在一次 16-grid 授權內觀察

**原 RF 問卷明列「HW Manager 沒連」。** 先以零 RF 的 JTAG 預演驗證這版工具的斷線留存行為。在兩顆 core arm 並讀回 WAITING 後，只關自己 target、disconnect 自己 server；用同一私有 server、同一條線、同一 LTX 重新接上，只讀現有狀態。確認兩顆均維持 WAITING、深度與觸發位置不變，再關自己的 target 並中斷 manager 連線。伺服器可留在自己的終端。若開關 target／必要的 refresh 會讓 ILA 回到 IDLE、重新 arm、無法證明保留，這個採集程序不可用；停在 RF 前，另議明文允許同時連線的診斷場。不可用先答 yes 後在 RF 中偷偷連線的方式解決。[現有問卷](../../scripts/p3-session#L24)

| core | 建議觸發與擷取 | 波形與尺寸 |
|---|---|---|
| `u_ila_ofdm_input` | BASIC、AND。清掉所有舊 compare。p4 rstn=1、p5 rx_enable=1、p2 valid=1、p0[0] marker=1、p6 processing=1 同拍。拆開的 bit0 用 `eq1'b1`；整 bus 只指定低位 1，其餘 x。ALWAYS 逐 RF clock，131072 深，pretrigger 建議 124000、post 約 7071，arm 後留足預填。讀回實際設定。 | p7 countSym、p8 countOFDM、p3/p11 CP FIFO 讀寫、p9 error、p10 empty、p12 reset、p16 FFT valid、p13/14/15 grid marker/valid/last、p17 計數、p18 CP valid。可以往前找上一個被接受的 marker、以 RF clock 重算間距，再往後看是否進入新框。若 synthesis state 位極性不明，先用 reset、計數及正常 marker→開始計數校正。 |
| `u_ila_rx72_s02s03` | BASIC AND。p10 rstn=1、p11 rx_enable=1、p4/p5 valid=1、p0 I[16] 與 I[0] 同為 1（marker），trigger position 0。優先用 BASIC storage qualifier OR，保留 I marker pattern 或任一路 TLAST 的列，核實該 core 接受 compare。離線只取兩路有效握手的首／尾。 | p0/1 為兩路 TDATA，p2/3 TKEEP，p4/5 TVALID，p6/7 TREADY，p8/9 TLAST。邊界稀疏可涵蓋多窗，保存實際有效行數；invalid 上保持 marker 時可能塞滿。另一種 profile 用兩路 valid 的 OR 作 qualifier，可從一個 marker 擷取到同一格的 TLAST，逐 lane 數 12,180 個握手、TKEEP=0xF，可與一份 raw 比對。該 profile 的 16,384 格容量只容約 1.35 張完整 grid。變更 profile 若需另發射必須重新授權。 |

如需正常對照，將輸入 p6 觸發改 IDLE（先以正常計數確定編碼）；同一份失敗捕捉若已含前一個正常窗，可直接用它。兩顆各 arm 一次，同時使用同一個 N=16。第二顆的觸發時刻通常早於第一顆的 busy 命中。壓縮儲存資料的 row index 不能換算 RF tick；若頻域 core 只保存首張 grid，也不能指認第 7 張是否送出。

- UART、完整 pcap、10 dB conducted、無天線／放大器、現場 STOP、卡片和埠檢查依原規則。開機 gate 若尚未執行，可讓它的單一 S4 同時供 ILA 觀察；使用現有 `boot_gate.py run`。已通過 gate 的同一開機，如需獨立診斷 S4，以全新 run-id、輸出目錄、P3PDUA 對應 host `results/p3pduA_agc_fix_001/host`、frame101、`authorize --max-seconds 60 --max-grids 16 --replay-copies 16`，`run --max-seconds 60 --grids 16 --replay-copies 16`，傳入同一 K1／BOOTSESSION／授權檔。一次 upload、一次 drain、無 priming。全程 Hardware Manager 已斷線。任一當次確認失敗就取消。Ctrl-C 或本段 STOP_REQUEST.json，緊急停機由操作者執行。[S4 命令及開機關卡](../../runbooks/p3_p0/BOOT_GATE.md) · [映像流程](../../runbooks/p3_p0/P3PDUA.md)
- RF session 終止並核對清理後才重連自己的 server/target。讀 STATUS、actual trigger position、有效樣本數；**勿再按 Run Trigger**。即使空、未觸發或半滿也保留狀態。於原授權範圍內收集自己的 core，等待上限 5 秒，`upload_hw_ila_data $core` 可終止尚在等待的 capture；對每顆物件立刻 `write_hw_ila_data -csv_file $csv $data` 和 `write_hw_ila_data $ilaFile $data`，各用新檔。另存 native receipt、授權、DRARM、seq/tick/lost 表、完整 pcap、UART、輸出檔 SHA。診斷不得自行多播一輪或用另一控制 socket POP。關自己 target，`disconnect_hw_server $srv`，退出自己的 manager，最後只在自己前景的 hw_server 終端 Ctrl-C。[2022.2 上傳語意](/home/lab609/Xilinx/Vivado/2022.2/doc/eng/man/upload_hw_ila_data)

## 3. 依同一事件裁決

| 現象 | 可以下的結論 |
|---|---|
| reset 解除、RX enabled，前一窗在 IDLE 接納。當拍 marker ∧ valid 時仍 processing，末符號計數延續、沒有重新進入首符號。數出間隔 123744 RF ticks、早 32 ticks＝4 個有效雙樣點 beat；數滿才回 IDLE。後續無相應的新完整 grid。 | 直接支持 demod 忽略該候選。另查 p9/12 是否有 CP FIFO reset。若只見 busy 而未見事件前後，僅能記「碰到 busy」。 |
| 新 marker 在 IDLE，首符號計數重啟，出現該格完整 grid marker；兩路各自 valid∧ready、12,180 beat、同步 TLAST／完整有效 bytes，板端仍逾時或未出 UDP。 | 此格已越過 demod，調查 packetizer、CDC、fragmenter rearm／排空。ready 拉低且 valid/資料繼續走，應記首個失去握手的位置。若有 accepted grid 但 S02/S03 缺 TLAST，先查輸出路徑。 |
| p0[0] 沒出現；第二顆僅保存其他 grid；頻域有 valid 但 ready 未取得；斷線留存失敗；兩段 trace 缺唯一對應。 | 分別列上游候選缺失、視窗外或 UNKNOWN。不能憑 «沒有觸發» 認定整個 N=16 無異常。 |

優先用 input core 同時可見的 p13–15 邊界序列、各窗接受順序與兩份 trace、完整 8 B/beat 的 I/Q 重排及 pcap/raw SHA 交叉確認；同框 replay 可能有重複內容，只剩多種合法配對就保留歧義。stamp 是 SSB 開窗；DONE32 計 TX；DRARM 是 ARM 讀到完成後到下次軟體寫 bit31 的時間。兩顆 ILA 都沒有直接探到 ARM 的 bit31/bit1、PSS 門檻、絕對 RF tick 或在帶 seq。ILA 不能單獨判定未觀測的下游元件。[原 FSM 與實板證據](../demo_onboard_20261207_v22/REPORT.md)

**設定輔助。** 在自己的已核對 target 上，`source results/ila_demod_busy_plan_001/configure.tcl` 只定義程序。將 GUI / `get_hw_probes -of_objects $core` 查得的唯一 probe 物件放入 Tcl dict `signals`。鍵 `imarker ival rst enable busy` 對應 input p0[0]、2、4、5、6；鍵 `fdata fival fqval frst fenable filast fqlast` 對應 frequency p0、4、5、10、11、8、9。執行 `p3ila::configure $input $freq $signals boundaries`（完整單格選 `grid`）。逐項讀回通過才 `run_hw_ila $input`、`run_hw_ila $freq`。確認兩者均已 WAITING，再 `close_hw_target $target`、`disconnect_hw_server $srv`。未重新連線驗證留存前只做零 RF 預演。檔案經本機 Tcl 模擬物件核對 compare 與寬度，實體探針／斷線留存須由現場驗證。[設定程序](configure.tcl)
