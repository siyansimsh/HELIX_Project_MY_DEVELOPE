# 128-bit PS 轉換與完整位址 guard

`ps_axi128_entry.sv`把vendor AXI128 downsizer、完整AXI4→AXI-Lite converter、40-bit aperture guard與既有PS/control CDC fabric串接。`ps_axi128_001`六個XSim案例使用實際vendor precompiled models與AXM／HWE CSR通過；完整同次RX/HDS/MAC模型的後續驗證另見[PS_AXI128_INTEGRATED](PS_AXI128_INTEGRATED.md)，正式SoC仍未完成。

## 參考介面與產生方式

本機PS XCI記錄AXI4、128-bit data、40-bit address、16-bit ID、AWUSER／ARUSER各16 bits、reference clock 99,999,001Hz。XCI含raw control characters，以JSON strict=False唯讀解析並保留原雜湊，未修改檔案。BD／XCI不是目前BOOT／部署證明。

新results project `ps_axi128_ip_002`產生`helix_ps128_dw`（AXI4、128→32、ADDR40、SI_ID16、FIFO0、同PS clock）與`helix_ps128_pc`（AXI4→AXI4LITE、DATA32、ADDR40、ID0、TRANSLATION_MODE2）。Downsizer移除內部ID並保存／還原上游16-bit ID；AXI-Lite本身沒有ID。此配置依[Xilinx PG059 2022-05-17，第95／110頁](https://www.xilinx.com/support/documents/ip_documentation/axi_interconnect/v2_1/pg059-axi-interconnect.pdf)的完整burst轉換模式，沒有採用僅限single-beat的Unprotected模式。

生成後的core為`axi_dwidth_converter_v2_1_27`與`axi_protocol_converter_v2_1_27`。本次compile使用生成的sim wrappers與SDK precompiled libraries；library檔案、xsim.ini、kernel與實際tool commands均有雜湊／matching wait證據。列入link search的依賴不全部等同已執行的instance，實際elaboration紀錄另存。

PS AWUSER／ARUSER不在這兩個CSR converter的實體ports；wrapper未接完整PS sidebands或安全資格。PROT／CACHE／QOS／REGION沿vendor ports處理，沒有把它們當認證或BOOT身分。未驗exclusive、WRAP、unaligned或多actor交錯；本次是aligned DWORD／128-bit INCR與單一控制actor。

## 位址與 reset

`axi_aperture_guard.sv`先比較完整40-bit address，再轉成aperture-relative16-bit offset。8KiB包含page0 AXM／page1 HWE；越界回DECERR，不把高bits截掉後別名到CSR。`BASE_VALID`預設false，未明確提供8KiB-aligned base即拒絕elaboration。

Fixture明確設定**test-only `0x00B0020000`**。其8KiB與參考BD的25個segments沒有重疊，但沒有建立實板映射或修改原BD；production仍須獨立供應已核對的map。高位址alias注入是synthetic guard測試，不代表目前PS實際能路由那些位址。

Vendor converters僅用PS clock；PS短reset會被保留並延後16個PS edges釋放，使停鐘時reset不會漏掉。Guard與converters共用這個reset；fabric仍直接捕捉原始PS/control reset。Control warm reset不清掉上游converter，pending request經既有fabric回SLVERR；PS warm reset則中止舊upstream transaction，下一筆只有fault回覆，不重新接收舊交易。這些是數位行為，未證明physical最短脈寬／clock tree或全PS interconnect有界；guard不提供額外watchdog，startup與CPU data-abort仍待完成。

## 實際證據與分母

六案例共**33個source requests：32完成、1個明確PS reset中止**。12個source writes收到12個B；20個完成read requests收到24個R beats，burst末尾與16-bit BID／RID逐筆相符。內部AXI-Lite target關聯依單一actor／job與beat順序，沒有把軟體job當device echo或用近鄰timestamp配對。

- 四個DWORD byte lanes讀寫及B／R backpressure保持；HWE nonce low／high readback為`89abcdef/12345678`，AXM tag staging mask12、bound nonce101，沒有相鄰CSR非預期寫入。
- 兩beat128-bit read被拆成8個Lite reads；四beat DWORD窄burst保持4個source R／正確lane。128-bit masked write產生4個Lite writes，其中2個zero-WSTRB no-op，接續BIND成功。
- 高bit alias、base之前及base+8KiB不觸target；完整40-bit address仍出現在guard前trace，合法後續ID read正常。
- Partial WSTRB5由實際HWE回SLVERR並保持fatal2；AXM仍可讀，bridge沒有假造健康target完成。
- Control停鐘warm reset回matching RID/SLVERR；PS停鐘短reset丟棄舊RID9333，後續RID9444只有fault回覆。兩者target writes／reads均0。

獨立`saved-trace`分析另存`ps_axi128_analysis_001`，不重跑實驗也不修改原receipt。P128→Lite40→target12三層的address、active write bytes、strobe、read data、response、BID／RID與RLAST逐筆核對。Target共14個write transactions（含2個zero-strobe no-op、1個partial-strobe SLVERR）、24個reads；12個nonzero-strobe write attempts不等於12個成功side effects。Narrow read未使用的RDATA bytes不列為有效比較。

## 局部 synthesis 與限制

`ps_axi128_synth_001`只在新results root複製這批新IP，未碰原P3 DCP。1550 LUT／2088 FF／0BRAM／0DSP／0blackbox，CDC8Info／0Critical／0Warning，原始model STA WNS+4.981ns／0failing endpoints；未新增自訂timing cut。原生成IP的所有檔案雜湊保持。AXM／HWE只在simulation中掛接，未包含在此entry OOC synthesis中；physical IO delays／clock source/skew／reset／bus-skew／整板PNR仍未qualified。

IP generation001因尚未建立新輸出directory而tool returncode1，原FAIL保留；002補齊目錄後另存PASS。沒有將setup錯誤歸類為授權不足。舊32-bit PS鏈的2348callbacks/9FCS收據保持原範圍，不能追補成128-bit入口也已通過完整HRC/HRE/HDS/MAC鏈。

本次無實體PS/A53 firmware、DMA/cache、GIC／CPU data-abort、正式SoC mount、Host25ms或長時容量證據，亦無新RF／板卡／部署／原P3開檔／FFT datapath／NR CRC。後續接回同次控制鏈、正式address/reset與三target island，再完成realBSP／startup/main/linker及實體驗證準備。完整continuous ISAC目標ACTIVE；恢復先讀[CURRENT_STATUS](CURRENT_STATUS.md)。
