# P3PDUA 以既有 ILA 區分 RX demod 忙碌與下游排空

**BOOT05 的零 RF 預演顯示，斷線並在重連後 refresh，會失去原本的 WAIT 與 compare。** Git `00a0d1c26` 的斷線取證程序已由同一私有 Tcl 連線取代。第 3 節已核准離線實作；普通 S4、boot_gate 與 demo 仍要求 HW Manager 斷線。現場照 [診斷 S4 runbook](../../runbooks/p3_p0/ILA_DIAGNOSTIC.md) 操作。[BOOT05 收據][result] · [普通問卷][auth]

要裁決的是 BOOT03 第一個 SENSE 的 16 筆 stamp、14 份 IQ 和板端 `sent=14`。事後 POP 的 seq 31、32 是 FIFO 尾端。tick 與 UDP 時序模型推估缺 seq 18、24，仍欠候選到達當拍的 FSM 證據。取證時要能辨認同一窗的輸入 marker、demod 接納以及輸出握手。[故障時間線](../demo_onboard_20261207_v22/drain.json) · [逐槽資料](../demo_onboard_20261207_v22/fault_slots.tsv)

## 1. BOOT05 已知條件與下次連線前檢查

| 2026-12-07 零 RF 預演 | 實際觀察 |
|---|---|
| 纜線及權限 | 23:16 學弟同意這次 JTAG／ILA。操作者回報 FTDI 的 if00 曾被 `ftdi_sio` 綁定。第一次私有 server 列不到 target。23:24 管理者只安裝 `52-xilinx-ftdi-usb.rules`。主機規則第 33 行為 `ACTION=="add", ATTR{idVendor}=="0403", ATTR{manufacturer}=="Xilinx", MODE:="666"`。這是符合條件的 USB 裝置節點權限，規則沒有依序號隔離使用者，也沒有解除介面驅動。當時 if00 綁定的依據是操作者觀察，兩份 Vivado log 只證明 target 的可見性前後不同。[協調紀錄][bootnote] · [初次列舉][firstlog] · [管理者紀錄][hostchange] · [已安裝規則][rule] |
| 板卡與 core | BOOT05 的 K1 為 P3PDUA、O_DIRECT 12/12。私有 `127.0.0.1:43121` 唯一 target 為 `127.0.0.1:43121/xilinx_tcf/Xilinx/582512176741A`。鏈上有 `xczu48dr_0` 和 `arm_dap_1`。輸入 core `u_ila_ofdm_input` 的 `CORE_UUID=DD8886AE9AB355ACBFAC2AFA1DE3C9DF`、深度 131072、21 個 logical probe；頻域 core `u_ila_rx72_s02s03` 為 `B4C0FE667DFC58F39538D3022463CEEF`、16384、18 個。兩顆都是 `BASIC_ONLY`、advanced trigger=0，狀態輪詢設定 500 ms。[K1][k1] · [鏈及屬性][cores] · [LTX 對照](PROBES.tsv) |
| 空閒電位 | enable-only 觸發後已取到一整窗。CSV 的 131072/131072 拍都是 p5 `enable_recv/sync_0_dest_out_1=1`、p4 `S02_AXIS_ARESETN=0`、p2 `s00_axis_tvalid=0`、p6=0。CSV SHA-256 為 `9748d77fb1314aa3467f401a73eab67b03ddb264dabdf56de3ead63c224f2f2a`。因此採 p4=1 作 reset 已解除的資格，p5 僅顯示。p4 單獨成立只適合作 WAIT 預演或觀察 reset release。[原始 CSV][csv] · [FULL 與匯出][full] |
| 斷線與重連 | 只有輸入 core 放入 p4=1 的 WAIT 測試。23:36:47 arm，直接讀得 `WAITING FOR TRIGGER`。接著 close target、disconnect；重連後 open、重設 `PROBES.FILE`、完整 refresh，才讀到 `IDLE`、compare=`eq1'bX`。重開至 refresh 之間沒有狀態讀值。操作者描述等待 30 s；server log 的末次 channel 斷開至首個新 channel 開始連線約 71.9 s，含人工操作，無法當成 ILA 的狀態轉移時間。另一次 `-update_hw_probes false` 後仍可上傳已 FULL 的空閒窗；稍後一次 arm 本身報 `Labtools 27-188`，其後的 IDLE 不能算作 WAIT 遺失。[WAIT 與斷線][waitlog] · [重連結果][reopenlog] · [先前的 FULL／arm error][full] · [server 通道時間](../p3_lab_20261207_P3PDUA_boot5/ILA/hw_server2.log#L838) |

下次由操作者先確認學弟同意的**時段與實體線**，以現場序號核對。存下 `ps -eo user,pid,ppid,args`、`ss -ltnp`、`ss -uanp` 的相關行。用 `lsusb -t`、USB 父節點的 `idVendor/manufacturer/serial`、該裝置 interface `bInterfaceNumber=00` 的 `driver` symlink，以及對應 `/dev/bus/usb/BBB/DDD` 的 mode 分開查驅動與權限。核對 `/dev/serial/by-id` 與 UART logger 仍在記錄。若權限已正確但 if00 仍被佔且 target 不可見，由管理者協調該介面；本程序不包含卸載全機模組、改 udev、拔他人的線或中斷 UART。另一位使用者的 GUI 可繼續執行。[BOOT05 主機紀錄][hostbefore] · [主機變更][hostchange]

以當次 BOOTSESSION、K1、UART 確認映像。P3PDUA BOOT SHA-256 為 `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`，原始 .bit 為 `1c26a078e43221b3dba59523e44e73cf044b6224136f991c92fdec8e1c2d814a`，LTX 為 `0648ec42653dd6fbde5bcd8b589f2685e7e3506552fda2bfd172c1808a30febe`。舊映像也可能使用相同的 ILA UUID。[BOOT manifest](../p3pduA_agc_fix_001/BOOT_MANIFEST.json) · [實際 LTX](../p3pduA_agc_fix_001/p3pdua.ltx)

已核准場次使用[現場 Tcl 入口與私有 server 指令](../../runbooks/p3_p0/ILA_DIAGNOSTIC.md)。`ila_discover.tcl` 只在 arm 前掛載 LTX 並探索 core。兩顆 core 按 `CELL_NAME`、`CORE_UUID` 與深度核對。input p0[0] 在 Vivado 是獨立 1-bit 物件，p8 的 bit6 也另列。只在操作者已協調的線上操作。[BOOT05 實際連線][target] · [探針屬性][cores] · [對照表](PROBES.tsv)

## 2. 零 RF 鑑別實驗與免 refresh 讀法

首場診斷 S4 的必要預演為 A、E，在同一開機、同一條線、同一個私有 server 及 Tcl interpreter 依序完成。A 用 p4=1、position 0，持續 WAIT 至少 180 s，每 20 s 記錄一次，兩次不得相隔超過 30 s。E 設 p4=0、position 257，自然觸發後在同一連線直接 upload。若 A 先自然觸發、失聯或 E 的證據不符，停在零 RF。B、C、D 是另約時段的選做鑑別，可沿用 30 s 的比較間隔。

| 次序 | 從已確認的 WAIT 起只改這一件事 | 第一個讀值在哪裡取 |
|---|---|---|
| A．持續連線 | 保持同一 client、target、core，不作 refresh。 | 原 core 上讀 status、有效 compare 與 position。若 A 自行變化，先查 reset、clock 或 client 行為。 |
| B．只做 refresh | 保持連線及 LTX 綁定，僅 `refresh_hw_device $dev`。 | refresh 前後各讀一次，後者按 UUID 重新尋址。必要時再分兩個獨立 arm 試次，分別**只**做 `refresh_hw_device -update_hw_probes false $dev`、**只**重新指定同一 `PROBES.FILE`。 |
| C．只關 target | `close_hw_target $target`，保持 hw_server **連線**與 client 存在。等待後按完整序號 `open_hw_target`。 | 重新取得 device，**在任何 set_property 或 refresh 前**查 core、probe、status。保存是否有隱含 discovery／refresh。 |
| D．加上 server 斷線 | 重做 C，這次在關 target 後 `disconnect_hw_server $srv`，等待後重連原 PID 的同一私有 server，再開同一 target。 | 先取與 C 相同的無 refresh 讀值。若可觀測，接著只重設 `PROBES.FILE` 再讀，最後才完整 refresh 再讀。若無 core 物件，先記下此事，再記 discovery 之後的結果。 |
| E．必做正對照 | 同一連線切換到 p4=0、position 257，預填後自然觸發。 | FULL 才直接 upload。CSV 應有 131072 列、唯一 TRIGGER 在 257 且 p4=0，核對 CSV 與原生 .ila 的 SHA。B/C/D 的額外對照另行安排。 |

依首次出現差異的觀察點判讀。B 單獨從 WAIT 變 IDLE，表示完整 refresh 在該試次已足以使觀察失效。若 B 保持 WAIT、C 在顯式 refresh 前已失效，範圍可縮至 close／reopen 或其隱含處理，無法在 target 關閉時再讀以單獨指認 close。C 保留、D 在相同讀點失效，才增加 server 斷線／client 或 cs_server 重建的嫌疑。若各自保留，但 D 在後續重掛／refresh 才失效，記下首次改變狀態的步驟。若重新開線後無法取得同 UUID 物件、probe 不全或只有 GUI 快取，記 **UNKNOWN（無法觀測）**。分開報告 `STATUS.*`、軟體 compare／position 與 E 的硬體資料；單憑 compare 變 X 不能推定 FPGA 被 reset。[BOOT05 的觀測缺口][reopenlog] · [裝置 refresh 語意][refreshman]

**免 refresh 讀取的優先路徑是同一條持續連線。** 可在 RF 以外用 E 驗證完整的「自然觸發 → 直接 upload」路徑。保留原 `$core`，用 `get_property STATUS.CORE_STATUS $core` 讀狀態；BOOT05 的 Tcl 日誌已在 arm 後直接讀到 WAIT。收尾時以同一物件在 FULL 才上傳，以下片段中 `csv_path` 與 `ila_path` 為本次的新路徑。已有檔案可用 `read_hw_ila_data` 完全離線開啟。[實板 WAIT][waitlog] · [2022.2 上傳說明][uploadman] · [2022.2 檔案寫入][writeman]

~~~tcl
set state [get_property STATUS.CORE_STATUS $core]
if {$state eq "FULL"} {
    set data [upload_hw_ila_data $core]
    write_hw_ila_data -csv_file $csv_path $data
    write_hw_ila_data $ila_path $data
}
~~~

在 C/D 重開後，先以 `get_hw_devices -of_objects $target` 找唯一 xczu48dr，再以 `get_hw_ilas -of_objects $dev -filter {CELL_NAME == u_ila_ofdm_input}` 要求唯一物件，核對 CORE_UUID，從它重取 probe。保留原始錯誤及空集合。2022.2 的這個查詢列出目前 device model 已定義的 core，沒有保證重連後能免 discovery 取得。記錄 GUI 是否自行 refresh，優先固定為 BOOT05 的 Tcl 模式。即使可免 refresh 取得資料，也不把這項結果當作普通 RF 場斷線取證的許可。`-update_hw_probes false` 僅控制是否重讀 LTX，依然是 device scan。提前 `upload_hw_ila_data` 可能停止等待或填充，不能拿來輪詢。[core 查詢][getilaman] · [device refresh][refreshman] · [upload 行為][uploadman]

## 3. ILA 診斷場的授權與執行

**普通場與診斷場使用不同入口與 schema。** 診斷的 `P3_ILA_DIAGNOSTIC_RF_V1` 由 `scripts/p3-session-ila` 產生。主機將 target、server PID、LTX SHA、兩顆 core UUID、compare、position、arm 時間與 A/E 收據寫入 `ILA_ARM.json`；授權以 `ila_arm_sha256` 綁定該檔。native 從獨立的 `--ila-diagnostic` 入口驗證 schema、run-id、BOOTSESSION、K1／BOOT、RF 預算、claim、deadline、STOP 及該檔的 SHA。probe 解讀與校準由 Host 負責。普通與診斷授權交叉使用時均於連板前拒絕。[普通問卷][auth] · [診斷入口](../../scripts/p3-session-ila) · [native 核驗與 claim][nativeauth]

診斷問卷中**只有「HW Manager 沒連」這個敘述改寫**。板卡獨占仍須成立，新增確認只限這次私有 ILA。以下文字逐項回答 yes，埠、序號、SHA、預算等由當次參數顯示實值。

| 問卷項目 | 操作者確認內容 |
|---|---|
| 取代原獨占題 | 「本時段板與 JTAG 線由我獨占，已與共用者協調。唯一連到該 target 的 HW Manager 是我本人啟動的診斷 client，只連到我自己的 loopback hw_server、所列 port 和線序號。其他 GUI、server、XSCT、控制程式均未連到本板？」 |
| 診斷動作邊界 | 「我已在 RF 前核對 K1、LTX、兩顆 UUID 及本次選定 core 的 compare／WAIT。從 arm 到 RF 清理結束保持同一條連線。JTAG 只操作指定 ILA 的 trigger／capture 與狀態。RF 中不重設、不重新 arm、不 refresh、不指定或刷新 PROGRAM.FILE、不燒錄、不使用 VIO／JTAG-to-AXI／DAP／MMIO。擷取完在 RF 停止後匯出？」 |
| 既有實體與記錄題 | 原樣逐題確認候選卡 K1、sudo umount 與本次冷開機未換卡，UART logger 正在記錄，enp2s0 完整 pcap 正在記錄，UDP 10000–10002 可用，操作者在場可 STOP 或斷電。保留原 Host NIC／MTU／埠預檢，板端控制封包由唯一 RF runner 發出。 |
| RF 條件與上限 | 「本場為 4.900 GHz、DAC → 總衰減 10 dB → ADC、無天線與放大器。我確認下列當場的 SENSE 數與 N、通訊 TB 數與每 TB 的 grids、合計 grids 以及最長秒數。額滿、deadline 或 STOP 即結束，等不到 ILA 事件不會加播？」 |

**第一場順序為冷開機、普通 boot_gate PASS、零 RF A 與 E、再單獨授權診斷 S4。** 固定 frame101、1 SENSE×16、0 COMM、16 grids、60 s，用正常 marker 校準 p6 與 p7/p8 相對拍位。長場的 RF 預算須另外授權，窄觸發須有已確認的正常窗校準。[執行指令與停止方式](../../runbooks/p3_p0/ILA_DIAGNOSTIC.md) · [普通 boot_gate](../../runbooks/p3_p0/BOOT_GATE.md)

RF 中，私有 client 只維持連線並可低頻觀察狀態，觸發交給片上 ILA。RF runner 與其現場 STOP 終端保持獨立。JTAG arm 實際會寫 ILA 控制暫存器，誤選 device、意外重新配置、兩個 client 爭線或失聯都會破壞取證條件。若出現這些情形，依現行 `STOP_REQUEST.json`／Ctrl-C 結束，緊急時由操作者斷電；保留事發時狀態，不在 RF 中重連排錯。`BURST_EXTRA_WINDOW_OR_LOSS` 照原終態停場。正常命中後保持已滿資料，讓原 RF 上限／終態收尾。

收回資料先查同場 native 終態、RX 關閉及 cleanup。FULL 才 upload；WAIT 存為 `NO_HIT`、其他未滿狀態存為 `INCOMPLETE`。保留能取得的原生 .ila、CSV、SHA、journal、私有 server log、授權／claim、UART、pcap、DONE32、drain 及 stamp。最後只關自己的連線與 server。[上傳語意][uploadman]

## 4. 跨一整場只 arm 一次，如何減少正常窗誤觸

**建議先用獨立授權的短場校準，長場守「末符號尾端撞入新 marker」。** ILA 在 WAIT 時循環保存 pretrigger，等待時間可跨多個 burst，實際保存的仍是第一個符合條件事件附近的一小段。完整的 S4 有 15 對 burst 內相鄰窗；30 輪長場最多有 450 對 SENSE 與 30 對 COMM 相鄰窗。場次提前結束時只計已播的部分。這說明長場能增加觀察機會，實際命中機率仍需實測。前提是同一 target、debug hub 和取樣時鐘全程有效，core 在閒置與 burst 邊界維持 arm。BOOT05 只量到空閒時有 clock；短場後先核對同一次 arm 的狀態／資料。若需驗證跨角色的留存，可先在獨立授權的短 TDM 場檢查，不以 120 s 長場兼做首次操作測試。

| 用途 | 在 `u_ila_ofdm_input` 設定的 BASIC AND 與預期結果 |
|---|---|
| 短場正常對照 | p4 ARESETN=1、p2 valid=1、p0[0] marker=1，p6 不參與 trigger。單窗、ALWAYS、深度 131072，例如 trigger position 1024，留下逾一個 slot 的後段。正常首 marker 的當拍 p6=IDLE，下一拍轉 PROCESS，計數從 0 到 1；下個正常有效 marker 約晚 123776 ticks。逐拍校正 p6 極性、p7/p8 相對 marker 的位置及末符號計數。用同次完整 S4／stamp 收據辨識正常樣本。 |
| 長場單次捕捉 | p4=1 **且** p2=1 **且** p0[0]=1 **且** p6=校準後的 PROCESS。為專查早約 32 ticks 的候選，再加 **p8 countOFDMsyms=13 且 p7 countSym=1088…1095**。LOW 模式 FFT=2048、SSR=2、末 CP=144，RTL 末拍的比較值為 2048/2＋144/2−1=1095。確定短場實值與 probe mapping 後，p8 低六位可用 `eq6'b001101`、分離的 bit6 用 `eq1'b0`，p7 的 12 位用 `eq12'b010001000xxx`。其他 compare 不限，p5 僅留在波形上。全部讀回後，RF 前對該 core **只 arm 一次**。 |
| 緩衝深度 | input 用單窗、ALWAYS、trigger position 124000，預填完成後才開始 RF。在名義 245.76 MHz 下，總長約 533.3 µs，事件前約 504.6 µs，後約 28.8 µs，足以回看上一個正常 slot 的起點和撞入後的 FSM。後段不足以看完下一個 grid。兩顆 ILA 都有一級輸入管線，應按同一 core 的同拍訊號判讀。[建置時的探針選項][inputcfg] · [頻域 core 選項][freqcfg] |

**誤觸與漏觸的實際界線。** p4=1 可在正常 reset release 命中；valid＋marker 每個正常窗都可能命中。加入 PROCESS 後，正常在 IDLE 接納的 marker 不會命中，但重複 marker、其他時段的 busy、SENSE／COMM 交界也可能符合。離線對歷史 C0、C1 各 131072 拍套入上述條件，C0 的 clock 778 在 IDLE 接納，寬／窄條件皆 0 次。C1 的寬條件有 16 次，首次在 clock 1034、symbol 0、count 32；clock 79818 在 symbol 8、count 984。加上末符號與末 8 拍後為 0 次。這兩份是歷史 16QAM capture，能檢查比較式，P3PDUA 的誤觸率與少送率仍未知。窄條件刻意漏掉末 8 拍以外的碰撞和純下游故障。這場若沒命中，記下 WAIT／失聯／時鐘異常等實際結局，不據此宣告整場沒有異常。[C0 原波形][c0] · [C1 原波形][c1] · [歷史已接納與忽略的兩個邊緣][historical] · [demod FSM][fsm]

**第二顆 ILA 用來查資料是否離開 demod。** 在短場可用 reset 已解除（p10）、I/Q valid（p4/5）、I word 的 bit0 與 bit16 都為 1（首 marker）觸發。要看一個完整已輸出 grid，position 0，frequency core 可用 storage qualifier 保留任一路 valid，離線逐 lane 數 valid∧ready、TKEEP=0xF、同一格 TLAST。每路 12180 次 32-bit 握手合為 97440 B；16384 列最多約 1.35 格連續的雙路有效資料。也可只存 marker／TLAST 邊界，但 idle 保持高的資料可能吃掉空間，且壓縮後的列號無法換算 RF ticks。兩顆 core 的 TRIG_IN、TRIG_OUT 均未啟用，無硬體交叉觸發。長場可只讓 input core 守候罕見事件；若 frequency core 也 arm 一次，其首格記錄可能早於事故數十個 burst，沒有唯一配對便不能拿來證明該次排空。[P3PDUA 實際呼叫的 ILA 建置腳本][build] · [input 設定][inputcfg] · [frequency 設定][freqcfg] · [probe 對照](PROBES.tsv)

舊 `configure.tcl` 的 profile 會把 p5／p11 enable 加進 trigger，且未設末符號遮罩。診斷場使用 `ila_arm.tcl` 的 profile，從同一 core 讀回；`long_narrow` 取用已校準的 p6 極性。BASIC_ONLY 無法跨 slot 做多階段硬體觸發或直接比較兩次 marker 的 RF 時戳。[現行 profile](../../runbooks/p3_p0/ila/ila_arm.tcl) · [現場 trigger 能力][cores]

## 5. 從一筆 capture 作判讀

| 同一事件需要的證據 | 裁決 |
|---|---|
| 可辨認前窗在 IDLE 接納；下一個有效 marker 與前者相隔 123744 而非名義 123776 ticks，提前 32 ticks（8 個 61.44 MS/s 樣點，即 4 個有效雙樣點拍）。當拍仍在 PROCESS，p7/p8 延續前窗末段，之後未啟新框。 | 直接支持該候選撞到 busy 而被忽略。PROCESS 分支直到最後一個 valid 才回 IDLE，落在最後一拍也仍走該分支。同步查 p3/11 的 CP FIFO 讀寫、p9 error、p12 reset。若缺前後文，只報「marker 在 PROCESS 出現」。[狀態轉移][fsm] · [入口 valid／marker 接線][wrapper] |
| 同窗在 IDLE 接納，後續可追到輸出 p13–15 的 marker／valid／last，且頻域兩路合計 97440 B 完整握手；板端 sent 或 UDP 隨後仍短少。 | 該格通過 demod，可將範圍縮至下游 packetizer／CDC／fragmenter 的 rearm 與排空。若只見 valid 未見 ready、或缺 TLAST，先記第一個中斷的介面。[頻域探針](PROBES.tsv) · [板端完成與重新觸發](../../firmware/p3pd/drain.c#L61) |
| SENSE／COMM 身分無法對應、兩 core 時窗不重疊、窗後樣本不夠、未觸發或連線／時鐘中斷。 | 事件身分或根因記 UNKNOWN。比對 run-id、role、burst、DONE32、drain 終態、stamp seq/tick/lost、UART、pcap 時間與 raw。Host 端稀疏狀態取樣只能縮小 burst 範圍；ILA 沒有 in-band seq、絕對 tick、ARM 的 bit31／bit1 或 PSS 門檻。同框 replay 可能有相同資料，不以最近時間或相同內容硬配。 |

若診斷場的 ILA 已 FULL 而 session 仍 COMPLETE，保留為「捕捉到候選、應用層成功」。若 session 少送但窄 trigger 未命中，保留為「少送已重現、機制未定」。這兩種收據都能約束後續 PL 決策。

[bootnote]: ../p3_lab_20261207_P3PDUA_boot5/BOOT_NOTES.txt
[k1]: ../p3_lab_20261207_P3PDUA_boot5/put_K1.json
[hostbefore]: ../p3_lab_20261207_P3PDUA_boot5/ILA/host_before.txt
[hostchange]: ../p3_lab_20261207_P3PDUA_boot5/ILA/host_changes.txt
[rule]: /etc/udev/rules.d/52-xilinx-ftdi-usb.rules#L33
[firstlog]: ../p3_lab_20261207_P3PDUA_boot5/ILA/vivado.log#L29
[target]: ../p3_lab_20261207_P3PDUA_boot5/ILA/vivado2.log#L28
[cores]: ../p3_lab_20261207_P3PDUA_boot5/ILA/vivado2.log#L57
[csv]: ../p3_lab_20261207_P3PDUA_boot5/ILA/rehearsal1.csv
[full]: ../p3_lab_20261207_P3PDUA_boot5/ILA/vivado2.log#L115
[waitlog]: ../p3_lab_20261207_P3PDUA_boot5/ILA/vivado2.log#L146
[reopenlog]: ../p3_lab_20261207_P3PDUA_boot5/ILA/vivado2.log#L184
[result]: ../p3_lab_20261207_P3PDUA_boot5/ILA/REHEARSAL_RESULT.txt
[refreshman]: /home/lab609/Xilinx/Vivado/2022.2/doc/eng/man/refresh_hw_device#L4
[uploadman]: /home/lab609/Xilinx/Vivado/2022.2/doc/eng/man/upload_hw_ila_data#L8
[writeman]: /home/lab609/Xilinx/Vivado/2022.2/doc/eng/man/write_hw_ila_data#L24
[getilaman]: /home/lab609/Xilinx/Vivado/2022.2/doc/eng/man/get_hw_ilas#L4
[auth]: ../../scripts/p3-session#L24
[tdmauth]: ../demo_prep_002/demo.py#L44
[nativeauth]: ../../src/helix_isac/capture/p3/p3_session_main.cpp#L215
[tdmrun]: ../demo_prep_002d/RUNBOOK.md#L14
[build]: ../../src/rtl/p3pdua/build.tcl#L23
[inputcfg]: ../../../research/HELIX_P3_INTEGRATED_BUILD_20261110_001/scripts/input_ila.tcl#L50
[freqcfg]: ../../../research/HELIX_P3_INTEGRATED_BUILD_20261110_001/scripts/frequency_ila.tcl#L59
[c0]: ../../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_UNCACHED_EACH_CHUNK_ILA_001/C0_ILA/OFDM_INPUT.csv
[c1]: ../../../results/operator_campaigns/HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/HELIX16QAM_UNCACHED_EACH_CHUNK_ILA_001/C1_ILA/OFDM_INPUT.csv
[historical]: ../../../research/HELIX_RX72_IDLE_VALID_UNCACHED_LIVE_PREP_001/U1_FIRST_PROCESS_CAUSAL_REVIEW.md#L43
[fsm]: ../../../research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/ooc_functional_repair_001/candidate/project/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/981b/src/OFDM_demod_TOP_v3.vhd#L197
[wrapper]: ../../../research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/ooc_functional_repair_001/candidate/project/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ipshared/981b/src/OFDM_demod_TOP_v3_wrp.vhd#L279
