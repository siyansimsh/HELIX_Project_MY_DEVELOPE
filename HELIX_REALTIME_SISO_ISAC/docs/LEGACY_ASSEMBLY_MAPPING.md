# 完整 legacy RX／return assembly 的資源與邊界

新增 `legacy_return_assembly_candidate.sv`，把原先分開的 shared RX router、legacy ARP/IP/UDP、雙向 SM、HRT/PS/RF return 與一份原 TX/RX MAC 放入同一個數位 top。五個 instance bodies從已執行的fixture機械衍生，移除兩個單次上升的fixture admission gates，改為明列RX／RF reset與session cancel／side-info輸入。原protocol／MAC／SM／C／firmware與P3不修改，兩份protocol glue逐byte與前次實際編譯相同。

這是**完整legacy網路／SM／return組合**，DSP／FFT／decoder、CPU／firmware、DMA及PHY在外部。Peer仍為fixture的TEST-NET位址，未綁實體endpoint。本文件OOC階段尚未行為模擬；後續[canonical assembly行為與reset觀察](LEGACY_ASSEMBLY_BEHAVIOR.md)補上兩個cold profiles及新MAC/C閉環，但RX／RF reset lifetime缺口仍未關閉。

## 已取得的證據

一次新OOC產生 `legacy_assembly_synth_001/legacy_return_assembly_candidate/candidate_synth.dcp`：11148 CLB LUT、13368 FF、26 BRAM tiles、0 DSP、0黑盒。只建立UDP6.4ns、RX6.4ns、RF4.069ns模型clock，未做placement／routing或套用新的timing exceptions。

原執行根收據仍為FAILED：資源DCP寫出後，嚴格query把最佳化掉的HRE固定KEEP alias當成必須存在的實體net而停止。沒有重新綜合；新的 `legacy_assembly_review_001` 只讀這份新DCP，不改constraints、不寫checkpoint，原P3不在輸入中。修正的query逐項保存而不把缺net一律當常數，另存分析 `legacy_assembly_saved_analysis_001`。

| 67組／1043位元的觀察分類 | 數量 | 證據與限制 |
|---|---:|---|
| 實體共網 | 968 | 兩端的actual net segment相同 |
| 最佳化別名 | 65 | PS DATA64與LAST1；來源parent alias已裁除，實際UDP register driver及demux恆等assign另核 |
| 常數 | 9 | HRE KEEP8的destination VCC、ARP USER1的destination GND；來源alias裁除，不能叫實體共網 |
| 未使用輸入 | 1 | RF upload LAST來源為UDP LAST register，SM input被裁為GND；fragmenter只有input宣告，未使用它 |

SM依owned transfer_size／MSS重建輸出LAST，**不是逐包保留輸入TLAST**。這一位不算connected path；其資料／有效／ready路徑另有實體證據。新分析對其他未解釋的missing path、錯常數或錯PS driver直接拒絕。

共列出13426個實際FF／BRAM clock pins：12796 UDP、470 RX、160 RF。Return／shared-RX／legacy全為UDP；SM為UDP/RF；MAC為UDP/RX。Reset fanout共8947 endpoints：UDP reset8808、RX113、RF26。這些是netlist枚舉，不是reset deassert同步、獨立reset順序或實際clock來源的資格證明。

## 保留的問題

- 初始模型時序WNS −0.327ns，41 setup failing endpoints。舊SM單獨OOC的scoped constraints不能直接套在新hierarchy或視為已解決本top。
- CDC報告Critical0，但有29 Warning與5 Info：CDC-2×7、CDC-5×2、CDC-6×8、CDC-15×12，另CDC-3×5 Info。新MAC RX FIFO與status synchronizers的ASYNC_REG／CE-controlled crossings仍需逐instance核對；沒有waive。
- Vivado另有一筆 `Netlist29-72` critical warning：guard的numeric localparam `KEEP=16`被當成KEEP屬性值。保留原log與來源，未更名或宣稱已修正；這與CDC Critical0是不同項目。
- 更廣泛的新top行為、warm／任意獨立reset、完整CDC／外部IO timing／PNR、實際peer／BSP／DMA／cache／IRQ／ownership未完成。Production12TB／25ms、continuous RF video／visualization／相干fan RD與RF_STOP仍未驗收。

本輪Host098為627/627 PASS；新7個checks核對完整分母、故障收據保存、pruned／unused分類、clock/reset清單、來源與matching wait，並測試錯常數／錯driver／不明missing path必須拒絕。沒有新XSim、FFT／decoder／CB-TB CRC、RF／板卡／部署操作。

另找到歷史P3 XSA的 `design_1.hwh`、本機Vitis2022.2 aarch64 cross compiler與AXI DMA v9.13／9.14／9.15來源；這只是下一步firmware綁定輸入，不代表generated BSP或目前BOOT身分。只讀XSA ZIP目錄，沒有讀取／部署其中bit。

下一步：在新fixture驗證此top的行為與reset邊界、逐endpoint處理SM與MAC的model CDC／timing，再核歷史XSA的DMA／IRQ與generated BSP，建立實收長度／buffer ownership／cache／IRQ契約及可交叉編譯的firmware候選。新實板／RF仍需當次授權；原P3開檔額度0。

入口：`scripts/synth-legacy-assembly --root results/legacy_assembly_synth_NEW`；新DCP唯讀觀察用 `scripts/review-legacy-assembly --root results/legacy_assembly_review_NEW --receipt results/legacy_assembly_validation_001/RESOURCE_PREFIX.json`。已完成的root不重跑；恢復先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)。

後續 [Reset lifetime／domain release](LEGACY_RESET_LIFETIME.md)已完成新110wire MAC/C行為：原core不改，初版外層CDC問題與分類FAIL另存，新外層各domain reset-release及handoff gating獨立驗證。新外層資源／CDC不得套用本文件11148LUT基線；目前門檻見CURRENT_STATUS。
