# RXM1 隔離 RTL producer

`transport/rtl/rxm1_producer.sv`提供單clock的accepted-token旁路擷取、兩個固定grid banks與RXM1 AXI-Stream packetizer。已完成component XSim／Host一致性及OOC resource synthesis；後續已接pinned reference OFDM完整FFT／wrapper的隔離模擬，詳見[RX72_BOUNDARY](RX72_BOUNDARY.md)；尚未接ADC、UDP stack、SDK或板卡，沒有physical／RF／phase qualification。wire格式與Host規則見[RX_METADATA.md](RX_METADATA.md)。

```mermaid
flowchart LR
  A[原來源已接受的事件] --> B[grid framing與context檢查]
  B --> C[Bank 0／Bank 1]
  C --> D[同步RAM讀取與預取]
  D --> E[RXM1 header＋原始payload]
  E --> F[AXI Stream consumer]
  B --> G[retained fault與身份狀態]
```

## 來源事件與bank ownership

`input_fire`必須由選定資料邊界的**原始valid && ready**或等價accepted-token事件提供，與64-bit data／keep／SOF／whole-grid LAST同clock。這個module不輸出上游ready，`capture_ready`只表示新grid的bank容量，capturing期間亦會為false；不可拿它當上游TREADY或丟掉合法body tokens。

SOF必須表示完整RX7.2x grid的第一筆，LAST必須表示第12180筆64-bit word；每筆keep為0xff。[reference邊界驗證](RX72_BOUNDARY.md)已在pinned wrapper與設定下核對SC1..870／symbol1..14、grid trigger及whole-grid LAST；paired I/Q marker bytes保留。Tap旁路模擬接線已完成，實際top／repacker／FIFO及deployed identity仍未完成。

Bank狀態為FREE → CAPTURE → READY → SEND → FREE。SOF被接受時從free bank寫第一筆並凍結context；只有12180筆、keep與LAST完全正確才轉READY。因此metadata header不會先於完整capture輸出，錯長度不會補零成完整grid。每bank12180×64 bits，共194880 payload bytes，另有兩份128-byte context與控制暫存。RAM不做array reset，也不以未寫入值補資料。

單一同步write port只對合法capture事件寫RAM；同步read port預取下一筆，輸出elastic register在stall時保持data／LAST／VALID，TREADY恢復才繼續。此規則依[Arm AXI4-Stream規範](https://documentation-service.arm.com/static/642583d7314e245d086bc8c9?token=)；BFM只覆蓋本單元的握手、stalls與reset，並非完整protocol compliance suite。

每個grid輸出12個datagrams，各16個header beats，接最多1024個payload beats、尾包916。TLAST只在該datagram最後payload beat；沒有legacy metadata的額外dummy terminal beat。最後beat尚stall時，bank不會提早free；同edge final handshake後允許新SOF重用該bank。context同一grid逐包一致，不讀live metadata補header。

input metadata只在SOF採樣，body期間可預備下一grid的值；這不監測實際CFO／NCO是否在當前grid內改變。實際phase-event observer尚未完成，未來整合必須為影響當前grid的reset／relock／correction／drop事件提供`source_faults`或相應資格證據，不能將凍結context當成phase恆定的證明。有效tick／phase案例目前全為明示TB assertions，缺失欄位仍為0／Host None。

## 身份、fault與reset

nonce只在rf_resetn低且未bound時接受非零bind；bound後保留，錯nonce或active時初次bind為fatal。這是component instance tag，不是BOOT identity、RF授權或TX token。RX epoch每個被clk觀察到的rf_resetn low interval加一，停鐘期間完整pulse仍可能不可見；sequence在該epoch內每個觀察到的SOF增一，包括被拒絕的start，64-bit耗盡不wrap。

新SOF在兩bank皆滿時拒絕並留F_OVERFLOW，沒有改變原資料路徑或默默覆寫舊bank。`input_lost`是外部已觀察的loss事件，不是把合法VALID stall猜成掉包。input_lost／source_faults在最後capture word同edge亦先abort，不能當成完整capture。

| Fault bit value | 原因 |
|---|---|
| 1 / 2 / 4 / 8 | capacity／input loss、framing、metadata schema、binding |
| 16 / 32 | sequence／epoch耗盡 |
| 64 | interface運作後再assert axis_resetn |
| 128 / 256 | 外部source_faults／rf reset中斷capture |

faults lifetime sticky；source fault原始mask另OR保存。last_fault_epoch、last_aborted_epoch／sequence與last_rejected_epoch／sequence保留，nested SOF能分別表示舊capture被abort與新start被拒絕。錯誤後不接受新capture、不auto reset／rearm／retry。header的fault欄位為0，因為只有完整且capture時無錯的bank可進READY；這不等於當前整個campaign無fault，controller仍必須檢查retained status。

已READY／SEND的舊grid可在之後的source fault或quiet RF reset下按原nonce／epoch／sequence完成輸出，不能改寫已發header或撤回被stall的合法beat。這是已commit capture的prefix；如unit15所示，transport COMPLETE可與後來的producer fatal同時存在。未來physical owner必須把同一campaign的retained status與wire資料共同判定，不能只憑geometry complete宣告session healthy或phase qualified；目前該硬體status frontend尚未接入。

RF reset若未中斷capture，完成的bank保留舊epoch，新epoch從sequence1開始；輸出以epoch／sequence排序。RF reset中斷capture會留F_RESET_CAPTURE與舊aborted identity。`axis_resetn`是本單clock interface reset，會取消output／清bank ownership；運作後再reset留F_AXIS_RESET，不可跨此reset恢復。已完成但未送完的bank不會自動重送；目前沒有其實板取消ledger／partial RAM readback資格，缺失保持UNKNOWN。RF與AXIS reset tree的實體對應仍需另行核對。

## 實際模擬與跨語言核對

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-rxm1-rtl \
  --root HELIX_REALTIME_SISO_ISAC/results/my_rxm1_rtl_001
HELIX_REALTIME_SISO_ISAC/scripts/synth-rxm1-component \
  --root HELIX_REALTIME_SISO_ISAC/results/my_rxm1_synth_001
```

現版`rxm1_rtl_004`為24個SV情境、19個fresh component instances；獨立input-event scoreboard確認完整grid前不輸出，另一個checker監測所有output stalls的VALID／data／LAST／keep穩定。覆蓋sparse-valid、連續兩grid、兩bank滿載、metadata凍結、quiet reset保留舊bank、中途reset／source fault／loss、wrong／missing LAST、partial keep、orphan／nested SOF、binding與constructed 32-bit carry／64-bit耗盡。seed不是實際數十億frames。

實際握手trace產生13個完整grids／156個datagrams；Host直接解析RTL headers，不在Python補造缺header。每份payload與對應input trace逐byte相同；Host assembler再以packet反序重組，13份raw SHA核對。12個grids為synthetic TB bytes，1個為歷史`_004`保存raw通過隔離RTL，原97440-byte SHA保持；new acquisition／CRC evaluation各0。tick／phase有效的那一份是TB assertion，不是實測RF。

`rxm1_rtl_stop_001`在首個完整grid／12包已保存、XSim PID仍live且simulation standby時呼叫真正`helix-isac stop`。matching terminal與STOPPED_BY_REQUEST保存；沒有整批PASS／CROSS_LANGUAGE。沒有把尚未執行的情境算fail，也不把此測量擴大成實板mid-capture或RF停止。

## Resource synthesis與版本

初版`synth_001`的Vivado returncode0且有DCP，但RAMB=0、工具改用LUTRAM，runner因此**FAILED**；功能XSim通過不能掩蓋此資源不符。修正獨立同步read/write ports與prefetch後，`rxm1_synth_002`為43 RAMB36E2、1646 LUT、2230 registers。這是xczu48dr-fsvg1517-2-e非專案OOC resource synthesis，clock未施timing constraint，沒有place／route或timing PASS。

Synthesis保留constant keep、移除temporary accumulator、parallel criteria等warnings及DCP floorplanning提示；沒有將warnings抹掉。BRAM數是工具實際映射，ram_style僅是hint。實際RF／UDP clock通常需跨域，當前單clockmodule沒有做該CDC；整合clock／reset、constraints、完整routed timing及memory時序仍待完成。

版本原位保存：RTL001為第一版；002增加獨立input scoreboard；003改同步RAM；004使用修正standby marker JSON的runner。各完整run皆24情境／13grids／156包，但執行source不同，沒有追溯升級。tools launcher／binary、compile inputs、simulation kernel前後SHA、source archives、saved raw與PID terminal身份均pin；dynamic libraries與完整Vivado環境未封存。原共用SDK／RTL／firmware、P3 guard、native binary與12TB／25ms閘維持。

後續reference full-FFT／vendor-FIFO邊界模擬見[RX72_BOUNDARY](RX72_BOUNDARY.md)。下一步補metadata-preserving clock／reset／transport候選、可綁定的RX status bootstrap與socket接收候選，再做整合CDC／timing；RF time／phase lineage及RD qualification仍獨立未完成。沒有新實板入口或RF命令。

現版`HOST_NETWORK_TESTS_044.json`為280/280 PASS；`RXM1_RTL_FINAL_AUDIT_001.json`核對5組執行archives、17個matching child witnesses、310 registry rows皆terminal、211目前source hashes與206個prior hashes未變。80 shared hashes、6歷史descriptors及原native binary保持；SHA與版本分母見[EXPERIMENT_INDEX](EXPERIMENT_INDEX.md)。

新增transport進度：參見[RXM1_TRANSPORT](RXM1_TRANSPORT.md)。保存的reference RTL packets通過新frame CDC與原UDP/IP/Ethernet serializers，16情境／144 frames的checksum與bytes核對、5 RAM blocks／兩個INIT0 FDPE OOC mapping通過；實際SDK4個loopback cases確認連續多grid仍需新datagram owner。這尚未接完整producer／實際top、RX status bootstrap或實體socket；MTU／CDC／routed timing／RF時間及phase資格維持未完成。

後續RXS1進度：見[RXS1_SESSION_RECEIVER](RXS1_SESSION_RECEIVER.md)。原producer／CDC已接fenced PREPARE／START／STOP、三clock frozen bank與out-of-band lifetime cancel；Host從實際banks建立first-sequence binding再接有界datagram owner。仍無實體register address／SDK control transport、完整FFT／serializer top、RF ticks／phase或integration CDC／routed timing資格；原native finite gates維持。
