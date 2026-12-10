# RX tracking A2 交接　2026-12-09 23:16 台北

**檢查點 1 與 SSB OOC 已通過。整板 link 已交給獨立背景程序，PID `1056255`。** 交接時尚無 routed 時序結果或候選 BOOT。（12/10 00:40 註：背景程序已結束，route_001 收斂但 CDC 定時無法證明，方案 A 停在檢查點 2；以文末「12/10 接手：route_001 後段報告」為準。）基線是 P3PDUA，BOOT SHA-256 `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`。[啟動收據](implementation_background_001/LAUNCH.json) · [功能報告](REPORT.md)

## 已通過的階段

| 階段 | 可核對結果 |
|---|---|
| 功能檢查點 1，`afd8bcf96` | 11/11。實際 RTL 130 例、1,039 筆 FIFO POP；121 例全同，9 例各只少指定真尾窗。保留的 15,982,591 個 IQ／marker／TLAST 字差異為 0，靜默、重複、超額均為 0。三種 PSS 位置合計 COMM 6/6 CRC 與獨立 TX TB 相符。[機器收據](CHECKPOINT1_REVISED.json) |
| AGC 與 FIR，`b4f262930` | OFF/ON 的兩窗階躍都在零起算 symbol 9。扣除已知 +4 字後殘差是 −1、0 字；OFF 143→144 為 +0.061 dB，ON 158→157→155 合計 −0.167 dB。RF 105,051 拍的濾波差異獨立定位至外部測台回授邊緣，以實際 Q8/IQ 重播相符。[資料端](DATA_END_ASSESSMENT.json) · [FIR 收據](filter_105051/RECEIPT.json) |
| SENSE 閉迴路 | 同一 ADC 輸入下 OFF/ON 各 16 個完整 grid，各 15 個間距均 123,776 拍，每個 ON stamp 晚 32 拍。兩張 RD 都在 bin 5、0 Hz；Doppler 底各為 −52.845、−51.784 dBc。[每窗與 RD](sense16_rd/RECEIPT.json) |
| SSB OOC，`8074f7001` | 子 DCP SHA-256 `3e16caa395700e95513303d34df8e2ee637b395eb96ddb168e199ac0d3f60480`；九份功能來源核對、三個輸入埠、零 black box。10,704 LUT、14,265 FF、29 RAMB36、2 RAMB18、228 DSP。[OOC 收據](board/OOC_RECEIPT.json) |

功能收據 SHA-256 `6613343ec44d5987d8274b762006005050f9e9b8edf851f6b13b6b3d7ae2e4ae`。保守尾界要求同步下降沿延遲最多 32 個 RX 拍，數位相位掃描為 3–4 拍；12/08 留存的最小推算右側餘裕是 COMM 973、SENSE 2,361 拍。OFF 的 RAM 延遲為 10,392 字，ON 為 10,396 字。ON 的 timestamp 保留晚 32 拍的物理座標。[尾界](TAIL_COMPARISON.json) · [歷史分母與 RAM 限制](BASELINE.json)

## 背景工作與固定輸出

工作目錄是 `/home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC`。2026-12-09 23:16:19 +08:00 由 Python 以新 OS session 啟動以下命令，stdin 為 `/dev/null`，stdout、stderr 都在同一檔案。命令已執行一次。啟動前學弟的 Vivado 位於核心 2、7，原有兩個 XSim 位於 6、8。整板工作使用核心 10–13、nice 10、Vivado 最多四執行緒，一次只啟動一個 Vivado。控制程式自行保存階段、錯誤及終態。[完整啟動參數及程序快照](implementation_background_001/LAUNCH.json) · [背景程式](../../src/rtl/rx_tracking/a2_implement.py)

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
nohup nice -n 10 taskset -c 10,11,12,13 /home/lab609/.venv/bin/python3 -B /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC/src/rtl/rx_tracking/a2_implement.py \
  </dev/null >results/rx_tracking_a2_impl_001/implementation_background_001/driver.log 2>&1 &
```

下列路徑相對於本交接檔所在目錄。各階段完成後才會有對應產物。

| 用途 | 固定路徑 |
|---|---|
| 驅動、各段命令、最後結果 | `implementation_background_001/driver.log`、`STAGES.jsonl`、`IMPLEMENTATION_RESULT.json`（三檔均位於同目錄） |
| 本次 link | `link_002/a2_link.log`、`LINK_INPUTS.tsv`、`TAPS.tsv`、`PARENT_BOUNDARY.tsv`、`a2_linked.dcp` |
| 每輪實作 | `route_001/`，必要時 `route_002/`、`route_003/`。各自保存 `a2_route.log`、`a2_routed.dcp`、`route_timing.rpt`、`worst_setup.rpt`、`worst_hold.rpt`、`route_status.rpt`、`util.rpt`、`ssb_util.rpt`、`reuse.rpt`、`ROUTE.json` |
| CDC | 基線 `parent_cdc/cdc_compare.rpt`。收斂輪保存 `cdc.rpt`、`tx_to_rx_cdc.rpt`、`cdc_compare.rpt`、`CDC_PATHS.tsv`、`COMMAND_RF_PATHS.tsv`、`ENVELOPE_CHAIN.tsv`、`CDC_REVIEW.json` |

**預估時間**：第一輪若順利，link、place/route 與兩份 CDC 比對估計在 12/10 00:00–01:30 台北完成。若需要第二、三輪，估計到 02:00–04:30。依據是 P3PDUA 成功場次的完整 Vivado 經過 22 分 37 秒，另計本次獨立 link、CDC 與共享主機負載。工具出錯會較早結束，以終態收據為準。[原版時間紀錄](../p3pduA_agc_fix_001/route3.log)

首次 link 在 23:14 停於 `new sink net count=0`。Vivado 替換子 DCP 後使先前的 net 物件失效。第二次 link 只保留名稱，在新設計中重取 net 並驗證同一驅動端與原有接腳；第一次的 log、空接線表和 OOC 收據均已保留。首次未進入 place/route。[首次 log](board/a2_link.log) · [接線 Tcl](../../src/rtl/rx_tracking/a2_link.tcl)

## 檢查點 2 與接手順序

1. 先讀 `IMPLEMENTATION_RESULT.json` 指定的實際輪次。整板須完整佈線且 routing errors=0，**WNS/WHS ≥0、TNS/THS=0**。同時核對最差路徑與時脈、資源差及 cell/net 重用率。比較基線 routed DCP SHA-256 為 `8482b8f5a6d29fe92a503cf83c4ceac746dba737d428e4e609a9aced93c34cfb`。
2. 同設定比較原版與候選的無 waiver CDC。**新增跨域只有 TX-valid 一條**，預期為單位元 `CDC-3 Info`、三個 ASYNC_REG 接收級、無新 Critical 或原路徑惡化；確認同步後兩級 setup/hold，以及既有 20 條控制線的定時。若 CDC 無法證明即停止。
3. 完整 route 的純時序失敗才自動換策略。三輪依序為 place/route 的 `ExtraTimingOpt/NoTimingRelaxation`、`ExtraTimingOpt/Explore`、`Explore/AggressiveExplore`。工具、接線或 CDC 錯誤直接寫 STOPPED；三輪時序均不過即保留失敗路徑、停止方案 A、列 future work。其他模組與約束沒有放寬授權。
4. N=1、2 的完整 AXI/SSB/AGC 已有 [N=1](sense1_on/RECEIPT.json)、[N=2](sense2_on/RECEIPT.json)。原先就已啟動的 N=64 ON XSim（PID 982857）及 16 窗原版 wrapper 對照（PID 1016152）各自寫入 `sense64_on_002/RECEIPT.json` 與 `wrapper_sense_parent/RECEIPT.json`。交接時兩者為執行中；接手時讀實際收據後再評分。（12/10 00:40 仍執行中、尚無收據，見文末。）本次收尾沒有另開模擬。
5. **尚待產生** `a2.bit`、`a2.ltx`、`BOOT_P3PDUA_A2.bin`、BOOT SHA-256 與 `BOOT_MANIFEST.json`。背景工作終點是 route/CDC。接手者核對前四項後，用 [有限長度彙整](../../tests/rtl/rx_tracking/a2_nominal.py)、[位元流 Tcl](../../src/rtl/rx_tracking/a2_bit.tcl) 與 [封裝程式](../../src/rtl/rx_tracking/a2_package.py)；封裝參數 `--link-dir` 指向本次的 `link_002`。核對抽出之 PL 與 bitstream、FSBL／PMUFW／APP 與基線逐 byte 一致後，才能把檢查點 2 記為通過。檢查點 2 截止 **12/12 18:00 台北**，最終停損 **12/13 02:18:43 台北**。

實板另候授權。一場連續 ≥300 個 ON SENSE、0 DEGRADED 與全部 burst 內間隔 123,776 拍是實板驗收；跨 burst 的 range 原點另作報告。OFF 的 300 段選做，已存基線為 226 段、6 次 DEGRADED、20 份缺 IQ。

## 12/10 接手：route_001 後段報告（00:40 台北）

**結論：佈線時序收斂；CDC 分類與基線相同，但定時無法證明，依規則停止。**（01:40 註：判準已由使用者改為選項 2，CDC 依新判準 PASS，見下一節。） 沒有重跑 place/route，沒有改 RTL、約束或 waiver，沒有產生 bitstream／BOOT。

- **原失敗**：`a2_route.tcl` 的 `first_stages` 與第二級檢查會對 cell 物件執行 `regexp`，物件因此變成名稱字串，接著 `get_property ASYNC_REG` 報 Common 17-161。現已修正 `a2_route.tcl` 末段，同樣的問題也修正在 `a2_cdc.tcl` 的 `stages`／候選迴圈（若未修，候選 CDC 會在同類 `get_property` 失敗）。
- **後段報告**：`a2_route_post.py` 依序跑了三次 Vivado，每次只有一個：`a2_route_post.tcl`（重開 `route_001/a2_routed.dcp`），以及 `a2_cdc.tcl` 的 parent、candidate 各一次。接著跑 `a2_cdc_review.py`（新增 `--routed-dcp`）。重開後的時序摘要與 `route_timing.rpt` 逐欄相同，可見約束已存在 DCP 內。輸出：[ROUTE.json](route_001/ROUTE.json)、[post_001/](route_001/post_001/POST_RESULT.json)、[parent_cdc/](parent_cdc/)。
- **檢查點 2 佈線**：routing errors 0（214,686/214,686）。WNS +0.045、TNS 0、WHS +0.008、THS 0，基線為 +0.004／+0.009。最差 setup 是 clk_out2→clk_out1，axis_interconnect→rx_controlled_buffer FIFO ENARDEN，6 級；最差 hold 是 clk_out2 內部的 SSB records/losses word_id→hold_reg。整板 LUT +367、FF +427，BRAM／URAM／DSP 不變；SSB 本身 LUT +364、FF +427。增量重用率：cells 99.50%、nets 99.23%。候選 routed DCP SHA-256 `042bd937b4a8827c840ef09e350263105d4151bb63af60515d95244a9343cbad`。
- **CDC（無 waiver）**：新增的跨域只有 TX-valid 一條，為 CDC-3 Info、三級 ASYNC_REG。沒有新的 Critical，既有端點的嚴重度也沒有上升。第 1、2 級 setup／hold 為 3.728／0.071、3.652／0.109 ns。移除 11 個 parent 端點，都是 A2 不再使用的 SSB 命令線（CDC-3 Info）。[CDC_REVIEW.json](route_001/post_001/CDC_REVIEW.json) 判為 REVIEW_REQUIRED。
- **無法證明的原因**：`report_exceptions -ignored` 顯示，`a2_route.tcl` 在佈線前加入的 max delay 都被既有 false path 覆蓋：第 743 項（命令束 3.869 ns DPO）被 FP 67 覆蓋，第 745–765 項（20 條線的 1→2 級與 2 級→RF consumer）被 FP 68 覆蓋。FP 67／68 是 `set_false_path -to/-from [get_cells -hier -filter {NAME =~ *vt_single_sync*/dff*}]`，P3PDUA 本來就有。第 766 項（TX-valid 第 0 級）被 FP 594 覆蓋，即 xpm_cdc_single 內建的 `set_false_path -to syncstages_ff_reg[0]`。因此 20 條控制線的三段路徑與 TX-valid 第 0 級都沒有 slack；基線的 31 條同樣是 False Path。唯一生效的是命令束 bus skew（第 744 項，需求 3.869、實際 0.783、slack +3.086 ns，MET）。[收據](route_001/post_001/CDC_TIMING_COVERAGE.json) · [探針](route_001/post_001/exception_probe/)
- **待決定**（不在本次授權內）：要讓這 20 條線真的被定時，必須限縮或移除 parent 的 FP 67／68（屬於約束修改），再重新 place/route；或者依 XPM 慣例，接受 TX-valid 第 0 級為 false path、只以 bus skew 加上後兩級定時作為判準，並據此修改 `a2_cdc_review.py` 的閘門。
- **XSim**：`sense64_on_002`（N=64 ON）到 00:30 時完成 17/64 grid，`wrapper_sense_parent`（N=16 原版）完成 6/16 grid，兩者都還沒有 RECEIPT.json。以速度推算，約 12/10 10:00 與 04:30 完成。

## 12/10 01:40：判準變更、CDC 通過、bitstream 完成，BOOT 待 N=64

**使用者在 12/10 01:10 決定採選項 2**：接受 XPM 慣例，CDC 改以「bus skew 加 TX-valid 後兩級定時」為判準；不改約束、不重跑 place/route。舊判準保留在 `a2_cdc_review.py` 中當作預設，並記錄在收據的 `original_checkpoint2_gates`（結果仍是 REVIEW_REQUIRED）。新判準必須以 `--criteria xpm_bus_skew_20261210` 明確指定，收據內 `criteria_record` 記下決定者、時間、理由與被取代的三個閘門。[CDC_REVIEW（新判準，PASS）](route_001/post_002/CDC_REVIEW.json)

| 閘門 | 結果 |
|---|---|
| 新增跨域只有 TX-valid；CDC-3 Info；端點一致 | PASS |
| TX-valid 三級 ASYNC_REG | PASS |
| TX-valid 第 0 級：xpm_cdc_single 的 False Path（第 766 項被 FP 594 覆蓋，594 = False Path，To 1 cells） | PASS（依 XPM 慣例接受） |
| TX-valid 第 1、2 級 setup／hold | 3.728／0.071、3.652／0.109 ns，PASS |
| 20 條既有命令線的 CDC 分類與例外和基線逐條相同（CDC-3 Info／False Path） | PASS |
| bus skew | 69/69 MET；命令束 3.869 → 0.783（+3.086），loss snapshot 30 → 1.978（+28.022） |
| 無新 Critical、既有端點嚴重度沒有上升 | PASS |

**移除的 11 條命令線**：`b1_sync[6..16].vt_single_sync_inst_2`，在 P3PDUA 中是 slv_reg1[6..16] → R1_s → slotLength[5..15]。A2 改以 20 位元 carrier（payload 17、tag 2、request 1）分時傳送所有 CSR 寫入，接收端 `a2_config_sink` 重建 profile_rf = slv_reg1[16:0]，因此 R1[6..16] 變成常數 0，同步器被合成移除。OFF 行為的證據是 [wrapper_comm_parent](wrapper_comm_parent/RECEIPT.json)：原版與 A2 OFF 的 SSB/AXI wrapper 吃同一份 ADC，R1=30945（其中 6 條被移除的線位元值為 1），兩個 grid 共 194,880 byte 差異為 0，事件相同。檢查點 1 收據 `off_vs_original.comm_same_axi_wrapper_*` 有同樣結果。[說明收據](route_001/post_002/REMOVED_COMMAND_LANES.json)

**Bitstream**：`a2_bit.tcl` 從 `route_001/a2_routed.dcp`（`042bd937…`，執行前後 SHA 相同）產生 `route_001/a2.bit`（SHA-256 `137a9254ff8587b390a64c19a25e5271611b84066246054e1eec20207a0e137c`）與 `a2.ltx`（`53ba730143924d49da0b16567194c5e865c3b3ab428af89990db48f0c6ba53f2`）。DRC 為 0 errors、161 warnings，類別與數量和 P3PDUA 完全相同。ILA 核心名稱相同，但 probe 分組不同（20／16 對 21／18），因為 A2 link 是在新網表上以原始網名重新掛上 ILA，所以必須用 a2.ltx。[封裝前檢查](route_001/post_002/PACKAGE_PRECHECK.json)

**BOOT 尚未產生**：`a2_package.py` 要求 `REPLAY_LENGTHS.json`（`tests/rtl/rx_tracking/a2_nominal.py`，N=1/2/16/64 全 PASS），而 N=64 依賴仍在執行的 `sense64_on_002`（PID 982857，預估 12/10 10:00 左右）。除此之外，封裝前的身分、CDC、OOC、link／route 輸入、route closed 都已核對通過。這個閘門沒有被繞過。N=64 收據出來後，接手順序為：

```bash
cd /home/lab609/HELIX_Project_My_Develope/HELIX_REALTIME_SISO_ISAC
/home/lab609/.venv/bin/python3 -B tests/rtl/rx_tracking/a2_nominal.py results/rx_tracking_a2_impl_001
/home/lab609/.venv/bin/python3 -B src/rtl/rx_tracking/a2_package.py results/rx_tracking_a2_impl_001/route_001 \
  results/rx_tracking_a2_impl_001/CHECKPOINT1_REVISED.json results/rx_tracking_a2_impl_001/route_001/post_002/CDC_REVIEW.json \
  --link-dir results/rx_tracking_a2_impl_001/link_002
```

封裝程式會自行核對抽出的 PL 與 a2.bit 一致，以及 FSBL／PMUFW／APP 與 `af817d3b…` 逐 byte 一致，結果寫入 `route_001/BOOT_MANIFEST.json`。


## 12/10 14:50：N=64 通過、BOOT 產生，檢查點 2 完成

**XSim 收據**
- [sense64_on_002](sense64_on_002/RECEIPT.json)（SHA `55cc1df9…6dee`）：PASS，ON／SENSE／N=64。64 個 stamp、AGC open 與 finish 各 64 個。間隔固定 123,776 RF ticks，open 在 stamp 後 1 tick，finish 在 open 後 123,768 tick（SLOT−8）。64 幀 raw 各 97,440 byte，前 16 幀與 sense16_on_002 逐幀 SHA 相同。
- [wrapper_sense_parent](wrapper_sense_parent/RECEIPT.json)（SHA `abd47afd…eda4`）：PASS，SENSE／N=16。原版 wrapper 與 A2 OFF wrapper 吃同一份 ADC（`a94171fe…`），R0=10392、R1=30945。16 grid 共 1,559,040 byte，差異為 0；80 個事件相同。這份收據把 wrapper_comm_parent 的 OFF 等價證據從 COMM 2 grid 延伸到 SENSE 16 grid。
- [REPLAY_LENGTHS.json](REPLAY_LENGTHS.json)：PASS。N=1、2、16、64 的 DAC beats 為 123,776、247,552、1,980,416、7,921,664；TX 身分、AXI pop、間隔、AGC 邊界與 raw 都通過。

**BOOT**（`a2_package.py --link-dir link_002`，bootgen，nice 10、taskset 10–13；沒有開 Vivado）
- `route_001/BOOT_P3PDUA_A2.bin`：SHA-256 `9a90142c7508421fd3fbf2b5a42f2da285143cf96422ce1e0c4b382a0fdd9334`，35,110,664 byte。
- [BOOT_MANIFEST.json](route_001/BOOT_MANIFEST.json)：PACKAGED_OFFLINE，physical_validation 為 PENDING。PMUFW `6f844425…`、FSBL `76fcda54…`、APP `2dfb3d34…` 都與基線 `af817d3b…` 逐 byte 相同。PL 是 `6ebd03d3…`，基線為 `da2733ab…`。抽出的 PL 與 a2.bit payload 逐 word 一致（程式內檢查，不一致會中止）。route closed。兩個 ILA 核心的 UUID 與 pin map 都和 P3PDUA 不同，上板必須用 a2.ltx。

**wrapper_comm_off_002 的 FAIL_CROSS_HARNESS_RAW_COMPARISON（grid 1 差 113 byte）**
- 這個比較是拿 A2 OFF 的完整 SSB/AXI wrapper，去對直接元件測試台的 P3PDUA 存檔。兩者的 RF reset 前導與模組邊界不同：元件版多一個 C_IN 階段，所有事件都晚 1 tick，例如 AGC_START 104933 對 104932、FIFO 104932 對 104931、GRID 231296 對 231295。
- 閉迴路 AGC 的量測窗因此錯開 1 個取樣，第二個 grid 套用的增益跟著不同。grid 0 用的是初始增益，所以兩邊相同；grid 1 只有 OFDM 符號 9 差 113 byte，其餘 13 個符號為 0。
- 不影響 OFF 等價結論，理由有三：
  1. 同一個 wrapper 測試台下，原版 P3PDUA wrapper 的 grid 1 也是 `3475e5ca…`，與 A2 OFF 完全相同（wrapper_comm_parent，0 差異、事件相同）。所以 113 byte 是測試台差異，原版自己對元件存檔也會差這 113 byte。
  2. 檢查點 1 的固定增益反事實（q8=128）下，COMM 與 SENSE 兩個 grid 都是 0 差異，差異只來自閉迴路增益對 1 tick 相位的敏感度。
  3. wrapper_sense_parent 在同一測試台下又做了 N=16，結果 0 差異。

**檢查點 2 判定：PASS（離線）**。實板與 RF 資格仍是 UNKNOWN。沒有改 RTL、約束或 waiver，沒有寫 SD、沒有開機、沒有發射 RF。

## 12/10 16:10：上板驗收準備（離線，未連板）

- **Runbook**：[A2_ONBOARD.md](../../runbooks/p3_p0/A2_ONBOARD.md)。流程是寫卡 → 開機 A：OFF（與 12/09 P3PDUA 比對）→ 開機 B：在 V3 授權前切 ON，連續 ≥300 SENSE。每一步都附指令與 PASS 判準。
- **阻礙**：映像身分有多處白名單，native 主程式還在編譯時寫死映像登錄（`build.py` 產生 `p3_boot_profiles.hpp`），所以 A2 BOOT 目前無法通過 K1／開機關卡／V3。runbook 第 0 節列出 9 項最小改動，包括重建 S4 與 TDM 兩份 native。**這些改動都沒有套用**，需另行授權。
- **新工具**：[a2_track.py](../../runbooks/p3_p0/a2_track.py)（SHA `63711b5e…`），用來讀寫 TRACK_CFG 0xB0009028 並讀回 0x2C／0x30／0x34。ON 寫入 3（K=2），與 XSim 相同。必須在 V3 四題作答前執行，因為此時 native 尚未占用 UDP 10000。離線測試照 csr_002 的順序跑 18 項，全部 PASS：[TRACK_CLI_TEST.json](../a2_onboard_prep_001/TRACK_CLI_TEST.json)。
- **判定腳本**：[a2_session_judge.py](../../runbooks/p3_p0/a2_session_judge.py)。用 12/09 兩場 P3PDUA 試跑（[收據](../a2_onboard_prep_001/JUDGE_DRYRUN_20261209_P3PDUA.json)），讀出的數字與當天 SUMMARY.md 一致：boot1 為 SENSE 145／DEGRADED 0，間隔 2,175／2,175 精確；boot2 為 SENSE 59／DEGRADED 2，間隔 869／885，16 個偏 ±32 tick，全部在那 2 個 DEGRADED burst。兩場都通過 OFF 判準；套 ON 判準則都 FAIL，因為 SENSE 不足 300，boot2 另有 DEGRADED 與間隔抖動。Doppler 底的中位數為 −48.1／−46.9 dB，只用於報告，各只保留 8 張圖。

## 12/10 17:00：Host 改動 #1–8 套用、A2 native 建置、shim 乾跑（離線，未連板）

- **使用者決定**：套用 runbook 第 0 節的 #1–8，#9（ILA）不做。P3PDUA 路徑完全不變，新 native 建在新目錄，只有映像名稱為 `P3PDUA_A2` 時才選用。
- **新 native**：用 [a2_native.py](../../src/helix_isac/capture/p3/a2_native.py) 建置，以原有 build 的來源與建置命令為基礎，只加入 A2 的修改。
  - S4（開機關卡用）：`results/a2_host_001/host`，binary `8a8ddce0…da8c`；
  - TDM（V3 用）：`results/a2_host_001/tdm`，binary `74912e4d…f1d8`；
  - 加 `--control` 重建時，產出與原 binary 逐 byte 相同（S4 `36e03ef1…`、TDM `103d0ded…`）。
- **測試**（全部在 localhost／shim）：
  - A2 S4 Host 測試 PASS；
  - 原 P3PDUA S4 Host 在新程式碼下 PASS，且仍拒絕 A2 的 SHA；
  - P3PDUA 的 `test-demo-day --case expiry` PASS；
  - V3 `test_leases` PASS；
  - V3 `test_native_wait`：負載 8.9 時第一次 FAIL（SECONDS_LIMIT，45 秒內只跑完 19 個 burst），負載下降後重跑 `v3_native_wait_002` PASS，使用 `native_final`；
  - 全套 Host 單元測試 1131 項，1 項 FAIL、8 項 ERROR，都是既有問題：test_runner 的 cli.py 釘選 2 項；python3.10 在 12/08 經 apt 升級，造成 6 項身分不符；as 身分不符 1 項。
- **A2 shim 乾跑**：[A2_SHIM_DRYRUN.json](../a2_host_001/A2_SHIM_DRYRUN.json) PASS，15 項檢查。驗證的順序是：開機關卡 → V3 作答前（此時沒有 native、UDP 10000 沒有人 listen）→ `a2_track.py` 讀 OFF、設 ON → V3（使用 A2 TDM native）→ 讀回 ON → judge。
- **判定腳本**：DEGRADED 依成因分為 `PL_TRACKING`（burst 內至少有一個間隔偏離 123,776）與 `HOST_SHORT`（間隔全部是 123,776）。ON 閘門改成 PL_TRACKING＝0，HOST_SHORT 只報告。12/09 兩場重跑的結果（[收據 _002](../a2_onboard_prep_001/JUDGE_DRYRUN_20261209_P3PDUA_002.json)）：boot1 為 0／0；boot2 為 PL_TRACKING 2（SENSE_0132、SENSE_0173）、HOST_SHORT 0。
- **Runbook**：新增第 2A 節「單次開機」：冷開機 → 開機關卡（OFF，視為實板 OFF 檢查）→ 讀 OFF、設 ON 並讀回 → V3 `--seconds 900 --sense-every 1`。原本兩次開機的流程保留為完整版。
- 實板 conducted 行為仍是 UNKNOWN。沒有寫 SD、沒有開機、沒有發射 RF。

## 12/10 17:40：上板前補項（離線，未連板）

- **judge 的計數差**：`a2_session_judge.py --track-pre/--track-post` 讀兩份 a2_track 收據的 `after`，報告 misses／losses／early／late 的差值，只報告、不作閘門。RTL（`a2_tracker.vhd`）的計數器是 16-bit，`+1` 時自然回繞，只在 ADC epoch reset（RFDC `m2_axis_aresetn`，`link.tcl:66`）時歸零，所以差值按 2^16 取模；`post < pre` 標記 `wrapped_or_reset`。用 shim 讀回測試的收據：[JUDGE_TRACK_SHIM.json](../a2_host_001/JUDGE_TRACK_SHIM.json)，四項差值都是 0。用合成值驗證回繞：65530→5 得到 11。
- **卡片現況與還原**：卡片從 12/07 起就是 P3PDUA（`results/p3_lab_20261207_P3PDUA_boot1`，有 put.json 與原卡備份，沒有 restore 收據），12/08、12/09 都沿用。`card.py put` 只接受原卡 867e2b05，所以今晚的順序是：從 12/07 還原 → 放 A2 → 驗收 → 從 A2 的目錄還原 → 放回 P3PDUA。整條鏈在 Host 副本上用真的 `card.py` 演練，全部 PASS（[CARD_CHAIN_OFFLINE.json](../a2_onboard_prep_001/CARD_CHAIN_OFFLINE.json)）。驗證內容包括：直接在 P3PDUA 卡上放 A2 會被拒絕且卡片不變；兩個 K1 都通過 demo-day 的 `check_k1`；最後卡片與 12/07 的狀態 12 檔完全相同。P3PDUA BOOT 為 `results/p3pduA_agc_fix_001/BOOT_P3PDUA.bin`，`af817d3b…f4cb`，已核對。
- **Runbook**：第 2、2A、5 節改寫為上述換卡鏈，寫卡目錄改用變數 `C`，並提供嚴格版與互動版指令。
- **docs**：DECISIONS 新增 12/09 的 1 TB 預設，以及 12/10 的 CDC 判準、DEGRADED 分類、≥300 SENSE、單次開機與停損原則；EXPERIMENT_INDEX 新增 12/10 的總表。

## 12/10 晚：實板結果（conducted A2 驗收、換卡鏈、OTA 風扇）

收據統一在 `a824251da` 進 git（只收文字收據，raw 與 pcap 未收）。

- **A2 單次開機驗收：PASS**。
  - 開機目錄：[p3_lab_20261210_P3PDUA_A2_boot1](../p3_lab_20261210_P3PDUA_A2_boot1/SUMMARY.md)。UART 18:58:36 起有完整 FSBL banner；開機關卡 PASS（A2 S4 native `8a8ddce0…`，16 次 pop）。
  - 計數讀回：`A2_TRACK_OFF_pre` 為 DISABLED，計數全 0；`A2_TRACK_ON_set` 為 enable、K=2。
  - V3：`tdm3_phone_day_p3_lab_20261210_P3PDUA_A2_boot1_1796900310746324879`，PHYSICAL_CONDUCTED，852.8 s 後由 DASHBOARD_STOP 結束，RX 結束後關閉。
  - [A2_JUDGE.json](../p3_lab_20261210_P3PDUA_A2_boot1/A2_JUDGE.json)：
    - SENSE 318／318 COMPLETE；
    - DEGRADED 0（PL_TRACKING 0、HOST_SHORT 0），faults 0；
    - 間隔 4,770／4,770 全部是 123,776 tick；
    - JPEG 313。
  - 追蹤計數差（只報告）：early 11、late 22、miss 0、loss 0，沒有回繞。
  - Doppler 底中位數 −54.1 dB，12/09 P3PDUA boot1 為 −48.1 dB。兩者都只保留 8 張圖，只報告。
  - 結束後讀回 `tracker_state` 為 SEARCH，沒有 loss。這是預期行為：RTL 的 `live` 含 `rx_enable`，RX 關閉時 `tracking` 直接清零，不計 loss（`a2_tracker.vhd:34`、`:80`）。
  - 依 three rule，0／318 的 95% 上限約 0.94%，低於 12/08 基線 2.65%。
- **換卡鏈**：與 runbook 第 2、5 節相同，全部 K1 PASS（O_DIRECT，12 檔）。
  - 18:55 從 12/07 目錄還原原卡：`p3_lab_20261207_P3PDUA_boot1/restore{,_K1}.json`，867e2b05。
  - 18:56 放入 A2：[p3_card_a2_20261210_001](../p3_card_a2_20261210_001/put_K1.json)，9a90142c。
  - 19:16 還原原卡：867e2b05。
  - 19:17 放入 P3PDUA：[p3_card_p3pdua_20261210_001](../p3_card_p3pdua_20261210_001/put_K1.json)，af817d3b。
  - **卡片目前是 P3PDUA**。之後跑 P3PDUA demo-day 時，請加 `--k1 results/p3_card_p3pdua_20261210_001/put_K1.json`。
- **OTA 風扇**（A2 之前，17:42–18:46，P3PDUA 卡，BOOTSESSION P3PDUA_20261210_BOOT01）：未偵測到塑膠扇葉。
  - 16 窗 OFF→ON：全 range −0.08 dB，bin 6 +0.85 dB；OFF→OFF2 漂移對照：+0.18／+0.41 dB。
  - 64 窗：bin 9 −7.87 dB，來自 OFF64 在 0 Hz 附近的漂移洩漏。
  - 全 range 由與風扇無關的 +840～+870 Hz 單邊 spur 主導。
  - UART 在開機後才開始記錄；轉速未量測。
  - 詳見 [ota_fan_20261210_001/REPORT.md](../ota_fan_20261210_001/REPORT.md)，含 `scripts/ota-fan-rd` 的修正、回歸測試與改進選項。

## 12/10 晚：第二輪 OTA（BOOT02）整理（離線）

本節只整理收據與離線分析，沒有連板、寫 SD 或發射 RF。
- **場次：** BOOTSESSION P3PDUA_20261210_BOOT02，共 13 場；狀態與用途見 [REPORT §1](../ota_boot02_rd2_20261210_001/REPORT.md)。幾何以 [GEOMETRY_NOTE.md](../p3_lab_P3PDUA_20261210_BOOT02/GEOMETRY_NOTE.md) 為準：走動與風扇都是 RX 直接接板、TX–RX 13 cm。
- **人走動：偵測成立，OTA 感測鏈驗證通過**（DECISIONS 已記錄）。
  - 原方法直達 tap ±31 Hz：+10.7／+10.5 dB，95% 區間下限 +4.6／+4.8。
  - 全 range：+2.9／+2.8 dB。
  - OFF 對照都在 ±1.3 dB 內。
  - 第一輪的 new 方法會消去同 bin 的短暫目標，主因是跨 burst 中位數，加上同 tap 相位扣除約 −7 dB、Hann 約 −3 dB。
  - 逐 slot 只扣振幅＋平均（amp_mean）可讓 ±31 Hz 的 WALK−OFF 達 +22 dB。
- **風扇遮擋：初步證據。** amp_slot ±155～186 Hz 四格合計：
  - ON +8.6 dB；
  - 書 +9.4 dB（擋氣流，不降）；
  - 鍋子 +1.5 dB（擋 RF，降回對照；只用鍋子移動前的 burst 1–71）。
  - 尚未確認：量轉速、確認 BPF = 5×RPM/60、換檔位。
- **系統改進項（未實作）：**
  - 同步依賴直達路徑；
  - 一個空 burst 即整場 FAULT（`demo_prep_003/native_ota/window_census.inc:24`）在 OTA 下過嚴；
  - ~~SMA 延長線疑似不導通，天線端是否 RP-SMA 待確認，下次先量導通~~（已更正：延長線是標準 SMA、可導通；遠距失敗歸因直達路徑減弱、PSS 同步失敗）；
  - `scripts/p3-session:80` 授權題寫死「約 13 cm」，應改為參數。
- **ota-fan-rd2 升到 V2：**
  - FAULT 場次預設拒收，加 `--allow-fault` 才讀；
  - 新增 `--burst-range`（必須附理由）、`--cells`／`--pairs` 逐格 bootstrap、單步拆解方法、逐 burst 記錄與 S_b 變點檢定。
- **卡片：** 仍是 P3PDUA（af817d3b）。

## 12/10 深夜：OTA 下一步（離線）與 A2 OTA 準備

全程沒有連板、沒有寫 SD、沒有發射 RF。總報告：[ota_next_20261210_001/REPORT.md](../ota_next_20261210_001/REPORT.md)。

- **A2 OTA native**：`results/a2_host_001/ota/p3_continuous_session`，`decdd573…`，由 `a2_native.py tdm --ota` 建置。
  - `demo.py --ota --image P3PDUA_A2` 會選用它；
  - P3PDUA 的 OTA 路徑重建後逐 byte 相同（`0cc781f7…`）。
- **Runbook**：[A2_ONBOARD.md](../../runbooks/p3_p0/A2_ONBOARD.md) 第 2B 節，順序是：寫卡 → conducted 開機關卡 → a2_track ON → 換天線（13 cm 直接接板）→ OFF／WALK／OFF 三場 64 窗 → 讀回 → 斷電並還原卡。
  - 卡片起點是 `p3_card_p3pdua_20261210_001`；
  - 新目錄 `C=p3_card_a2_ota_<日期>_001`、`CR=p3_card_p3pdua_<日期>_002`。
- **乾跑**：[A2_OTA_SHIM_DRYRUN.json](../a2_host_001/ota_dryrun_002/A2_OTA_SHIM_DRYRUN.json) PASS。
- **對 A2 OTA 的預期**：
  - A2 不會補回 PSS 漏檢的窗；
  - 預期消除 ±32 tick 與缺 IQ 這類 burst；
  - OTA 缺窗主因是外部窄頻干擾，同步餘裕約 3–4 dB；
  - K=2 時，連續缺 3 窗會觸發 loss。報告列了 K=4 選項，runbook 仍用 K=2。
- **AGC**：沒有凍結或固定增益模式，增益不可讀。推論 OTA 下增益頂在 ×8 上限，最有效的 PL 改動是放寬上限（REPORT §5 P-1，未授權）。
- **ota-fan-rd2 升到 V3**：amp_mean 列為正式方法，BOOT02 數值不變。
- **風扇錄音**：167.72 Hz，與雷達 ±155–186 Hz 相符。
