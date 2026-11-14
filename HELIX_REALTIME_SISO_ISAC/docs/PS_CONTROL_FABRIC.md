# PS 控制 aperture 與 clock bridge（初版紀錄）

目前版本與reset四edge釋放／十八case／局部OOC正slack／2,348筆同次PS握手，請讀[PS_CONTROL_INTEGRATED](PS_CONTROL_INTEGRATED.md)。下列保留初版十六case與舊負slack的歷史範圍，不能當現版介面契約。

`ps_control_fabric.sv`提供32-bit AXI4-Lite控制入口，跨PS／control兩個clock，把page0路由至AXM、page1路由至HWE。它位於上游AXI4 protocol／128→32-bit width conversion之後；尚未掛入正式BD或完整RX／MAC assembly，也沒有實體base address。

## 已核對的參考架構

[REFERENCE_SCHEMA](../results/ps_control_fabric_006/REFERENCE_SCHEMA.json)封存本機`design_1.bd`雜湊、25個PS Data segments與clock nets。PS使用128-bit `M_AXI_HPM1_FPD`，現有interconnect為25個MI，沒有新增AXM／HWE配置。PS PL0、PL1、DAC與RX core為不同nets；不能從名稱推定它們同clock或已具實體同步資格。

BD與XPR均指定`xczu48dr-fsvg1517-2-e`；本次新OOC使用相同part。先前部分OOC使用`ffvg1517`，其既有結果保持原模型範圍，不移植成這份SoC的資格。BD／XPR都只是參考架構，並非目前BOOT／部署身分。

## 介面契約

- `s_awaddr/s_araddr`是16-bit **aperture相對byte offset**。0x0000..0x0fff為AXM，0x1000..0x1fff為HWE，其餘回DECERR且不碰target；unaligned回SLVERR。正式上游必須先核對range與address translation，不能直接截掉未知實體位址的高bits。沒有預設實體base或free-space自動配置。
- AW與W獨立保存，可任一先到；partial write持有單一actor，不能被AR超車。全模組讀寫合計最多一筆outstanding。Target route／offset／data／strobe保持至完成；B／R在PS backpressure下保持內容。
- 53-bit request與35-bit response使用兩個XPM full handshakes；傳輸資料不靠逐bit synchronizer。HWE IRQ與bridge fault同步器有來源暫存器。CSR類型ID僅辨識ABI，不能作BOOT證明。
- PS等待完整request的上限預設4096個PS clocks；本次模擬128。它涵蓋CDC與target回覆等待；缺少AW或W其中一半、PS停止時脈及master不收B／R，均不能轉稱有界wall time。
- `bridge_faults` bit0=warm reset、bit1=PS timeout、bit2=response方向不符；配置INIT後sticky，不提供清除／重綁。`irq_ps`合併這些fault與跨clock的event IRQ，idle時不需先做MMIO才看見IRQ。尚未接GIC／deferred firmware handler。
- Timeout會回SLVERR並封鎖後續target工作，但不撤掉已active的target VALID；晚到的B／R只drain一次，不能覆蓋PS已持有的error。寫入可能已生效，不能以timeout推論未執行、重送或宣稱RF_STOP。
- `target_resetn`由PS／control reset共同非同步拉低、control clock兩edge後釋放，必須接兩個target的bus reset。PS channel亦獨立捕捉短reset並同步釋放，VALID在釋放前遮蔽。XPM握手／payload不由bus reset重建；warm reset永久使此bridge lifetime失格。它不重設AXT1 target engine，也不保證原資料流已停止。

## 實際驗證

[006 receipt](../results/ps_control_fabric_006/RECEIPT.json)使用PS10ns、control6.4ns、ISQ RF14ns三個model clocks，16案例全部通過。實際AXM／HWE CSR與AXT1→ISQ1 register candidate已連接於fixture；ISQ仍held RF reset，無TX events／I/Q／RF。Case0有21個PS writes／6 reads：AXM bind、單一tag1/window3/offset0 read取得ISQ register ID `0x49535152`、bank release與HWE nonce777 bind。不是stream-manager，也不是正式SoC target mount。

其他案例涵蓋reserved／unaligned decode不觸target、AW／W順序與AR不得超車、零／partial WSTRB、20組交錯lane讀寫與stall、兩側停鐘reset、held response在control reset後保持、PS停鐘reset遮蔽舊R、idle IRQ及實際target SLVERR。Timeout後的late write／late R分別只完成一次；另一寫入已生效但B因reset遺失，後續沒有重送。Constructed target與actual target分開，不把測試注入解釋成RF遺失。

[OOC002](../results/ps_control_fabric_synth_002/RECEIPT.json)成功產生137 LUT／572 FF／0 blackbox。CDC只列6個Info，0 Critical／Warning；這份局部報告不取代整板CDC資格。**Timing仍未通過**：`lifetime_started_reg/C → ctrl_warm_reset_reg/PRE` recovery WNS -0.153ns，未加例外。尚無physical IO delays、clock source/skew、bus-skew closure、reset pulse-width／recovery review或整板PNR。

失敗歷史保留：001抓到PS停鐘期間reset未清channel，修正版加入PS reset-release及VALID gating；002／003分別是TB在VALID同一delta讀data／fault的取樣race，改為後續negedge取樣並補逐clock held-response monitor。004為14案例PASS，005為16案例PASS；006增加IRQ／fault來源暫存後16案例PASS。Synthesis001的Vivado returncode0、DCP已產出，但外層`CLB LUTs*`解析失敗，且原CDC Critical1與warning1保留；002修正RTL與解析器後另存，不覆寫原收據。

## 後續整合

接回同次RX→HDS→AXM／HWE→原MAC閉環；建立上游128-bit AXI4轉換／正式address map與FCG1／RXR1／ISQ1 target island；處理新reset recovery路徑及舊29 CDC warnings／KEEP critical。再接real BSP DMA/cache/MMIO、persistent buffers、GIC/deferred IRQ含idle fault、CPU abort／stalled-MMIO與完整startup/main/linker。新fabric的有界AXI回覆仍未證明CPU data-abort或整條PS interconnect不會stall。

長時容量、Host25ms、current BOOT、continuous RF video／真實camera-phone／相干fan RD仍未驗收；本次未執行板卡、RF、部署、原P3 DCP開檔、FFT datapath或NR CRC。恢復先讀[CURRENT_STATUS](CURRENT_STATUS.md)。
