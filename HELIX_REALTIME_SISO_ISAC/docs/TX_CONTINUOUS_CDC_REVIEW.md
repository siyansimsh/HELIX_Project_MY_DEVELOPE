# TCC1 mapped CDC scoped model review

2026-11-15：原 OOC002 的新 TCC1 control DCP 已完成逐端點模型審查；[保存資料分析001](../results/tx_continuous_cdc_analysis_001/QA.json) PASS。1,776 個跨域接收端點全部分類，1,768 個資料 bit 保持受檢，只有8個同步器第一級例外。模型內部 RF／CTRL／整體 WNS 分別 +0.014／+8.439／+0.014 ns。仍無 physical CDC／PNR／I/O／整板 timing 資格，另有 reset 結構警告必須修正。

## 實際輸入與範圍

輸入唯一允許 `tx_continuous_cdc_ooc_002/candidate_synth.dcp`：SHA256 `422150bff172e85bed1bac621c3a6266c00d01ffb847625c28004aa38a4d1a39`，top `tx_continuous_control`、part `xczu48dr-fsvg1517-2-e`。三個 RTL 檔與已通20instances／29banks的版本一致。原 P3 DCP 不被接受為輸入，額度仍0。

[inventory001](../results/tx_continuous_cdc_inventory_001/QA.json) 顯示輸入只含 RF4.069ns／CTRL10ns 兩個模型 clock，沒有既有 false path／max delay／waiver。這一輪只開新候選的副本，沒有 synthesis／RTL simulation／IP generation／原 P3 query／board／RF。`candidate_scoped_review.dcp` 是新結果目錄中的衍生檔，未改輸入。

## 精確規則與完整覆蓋

| 類別 | 端點數 | 處理與證據 |
| --- | ---: | --- |
| CTRL→RF request | 360 | 實際來源 FF→destination FF，每 bit 4.069ns max delay，整組同值 bus skew |
| RF→CTRL response low | 704 | 同上，對應同一 frozen bank 的低半部 |
| RF→CTRL response high | 704 | 同上，對應同一 frozen bank 的高半部 |
| XPM request／ACK first stage | 6 | 僅該 launch FF→first-stage D 的 false path |
| retained fault／RF ready first stage | 2 | 同上；此 mapping 的 fault_level 合併至 command_fault FF |
| 接收 synchronizer 級間 | 14 | RF4.069ns 或 CTRL10ns 仍受檢，22個 receiving FF 的 ASYNC_REG 保留 |

[policy](../src/helix_isac/transport/constraints/tx_continuous_cdc_ooc.tcl)依實際 `all_fanin -startpoints_only` 找到的 launch FF 建立約束，而非只相信名稱 glob。1768個實際 driver 與來源時鐘、目的時鐘、每 bit timing path、raw crossing／reviewed crossing 集合獨立對照；缺一 bit、重複端點、替換來源、未知跨域路徑、fallback budget、漏掉級間路徑或把例外擴到第二級都拒絕。

資料 bit 最小模型 slack **3.832ns**，接收級間最小 **3.773ns**；三個 bus-skew groups 均為4.069ns且無違反。8條 first-stage path 以 `-user_ignored` 逐條確認來源／目的身份；其餘1768個跨域端點仍有有限的實際時序上限。沒有 `set_clock_groups` 或新 waiver。原廠2022.2 XPM policy 對本三組大於100-bit bus使用 min(source period,dest period)，本輪得到4.069ns，另加同值 bus skew。

AMD [UG903 2022.2](https://docs.amd.com/r/2022.2-English/ug903-vivado-using-constraints/Constraining-Asynchronous-Signals)說明跨域資料仍應限制延遲，bus skew不能取代延遲上限；安裝目錄的原廠handshake／single Tcl已封存。這是模型時鐘下的具體規則，不能直接套用不同層級或正式SoC clock map。

## 警告與尚未閉合項目

CDC報告仍有8筆 CDC-3 Info／1768筆 CDC-15 Warning、Critical0；所有1768個 warning endpoints 都逐一對上受 max-delay 保護的握手資料 FF，警告未消除。primitive／type／INIT／ASYNC_REG inventory 在約束前後逐 byte 相同。

[方法學報告](../results/tx_continuous_cdc_review_002/METHODOLOGY.rpt)另外列出：

- **LUTAR-1 一筆**：`mailbox/reset_event_i_1` 的多輸入 LUT 驅動 `reset_event_reg/PRE`，可能產生非預期非同步觸發。這是結構警告，目前沒有實體 glitch 證據；下一步先改 lifetime latch，保留 cold／warm reset、停CTRL clock、held bank與ownership poison契約。
- TIMING-18 列1000筆缺少I/O delay。OOC外部資料／profile／control介面沒有正式外部時序契約，不授予實板資格。
- `report_exceptions -ignored` 沒有被忽略的 timing exceptions；這與 `get_timing_paths -user_ignored` 選出已被有效 false-path 排除的路徑是不同查詢用途。

RF內部 +0.014ns 餘裕仍很小。Reset結構、實際clock/reset map、I/O、placement／routing／metastability與整板timing都須另驗，不能從本PASS推出physical CDC安全。

## 保留的失敗與修正

1. 結果目錄 helper不是註冊的RTL entry，工具啟動前即被拒絕，未建立實驗root。保留拒絕紀錄，新增正式 review CLI及白名單，原 guard未放寬。
2. `review001` FAILED／Vivado rc1：以「設定例外後 get_timing_paths 應回空集合」作過嚴判斷，第一條即停止。改以專用 `-user_ignored` 逐條核對；沒有改RTL或放寬資料約束。
3. `review002` Vivado rc0、完整報告及衍生DCP產生，但receipt保留 **FAILED**：後處理誤以為 `all_fanin -startpoints_only` 應回Q腳，實際1768筆皆回launch C腳；該版本對ignored-path SLACK的非空假設也不符合實際2022.2空值。修正為明確核對launch C／destination D，以及專用selector的單一路徑身份，不接受有限slack冒充ignored。
4. 封存所有review002輸出後，以目前來源在新 `analysis001` 重驗保存資料，**0次新Vivado／synthesis**，未改原FAILED receipt或原輸出。當前PASS指這份新分析；不回寫原結果為PASS。

`tests/test_tx_continuous_cdc_review.py`的12個離線案例覆蓋不完整／重複／換來源／大budget／負slack／錯例外／缺ASYNC_REG／漏級間／未知跨域與ignored witness缺失。初版focused10案例僅屬前一版validator；最終來源以Host152完整回歸為準。

## 入口與接續工作

`scripts/review-tx-continuous-cdc --root results/新root --apply-policy`會在新root開本輪候選副本並產生衍生檔；`--saved-review results/tx_continuous_cdc_review_002/RECEIPT.json`只分析已封存的已完成工具輸出。均由註冊runner負責source archive／PID／terminal／stop證據。

接續先修非同步reset latch的結構警告，重驗功能／OOC／scoped規則，再接固定profile AXI frontend／Host backend與同SDK完整continuous。SoC／BSP／firmware／DMA、真camera／phone、長時RF影片及相干Range-Doppler仍未完成；本輪無新RF／部署／接線授權。

最終Host152 **1091／1091**，935份來源執行前後一致；[final audit](../results/TX_CONTINUOUS_CDC_SCOPED_FINAL_AUDIT_001.json)核對5198pins、2481個registry均terminal／owned0，2973份preHost pins封存，原共享來源／歷史／license／BSP／原DCP未改。

後續[reset preset修正](TX_CONTINUOUS_RESET.md)已以cdc005的26instances／35banks／16reset probes與新OOC003／review003驗證：PRE僅LUT1反相ctrl_resetn，LUTAR-1消失；原29份bank逐byte一致，scoped模型整體WNS仍+.014ns。原警告／failed receipts不回寫，實體reset/I-O/PNR資格仍待；下一步profile frontend/backend及同SDK完整continuous。
