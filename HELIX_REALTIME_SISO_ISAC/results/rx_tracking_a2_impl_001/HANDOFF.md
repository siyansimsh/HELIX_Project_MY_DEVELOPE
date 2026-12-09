# RX tracking A2 交接　2026-12-09 23:16 台北

**檢查點 1 與 SSB OOC 已通過。整板 link 已交給獨立背景程序，PID `1056255`。** 交接時尚無 routed 時序結果或候選 BOOT。基線是 P3PDUA，BOOT SHA-256 `af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb`。[啟動收據](implementation_background_001/LAUNCH.json) · [功能報告](REPORT.md)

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
4. N=1、2 的完整 AXI/SSB/AGC 已有 [N=1](sense1_on/RECEIPT.json)、[N=2](sense2_on/RECEIPT.json)。原先就已啟動的 N=64 ON XSim（PID 982857）及 16 窗原版 wrapper 對照（PID 1016152）各自寫入 `sense64_on_002/RECEIPT.json` 與 `wrapper_sense_parent/RECEIPT.json`。交接時兩者為執行中；接手時讀實際收據後再評分。本次收尾沒有另開模擬。
5. **尚待產生** `a2.bit`、`a2.ltx`、`BOOT_P3PDUA_A2.bin`、BOOT SHA-256 與 `BOOT_MANIFEST.json`。背景工作終點是 route/CDC。接手者核對前四項後，用 [有限長度彙整](../../tests/rtl/rx_tracking/a2_nominal.py)、[位元流 Tcl](../../src/rtl/rx_tracking/a2_bit.tcl) 與 [封裝程式](../../src/rtl/rx_tracking/a2_package.py)；封裝參數 `--link-dir` 指向本次的 `link_002`。核對抽出之 PL 與 bitstream、FSBL／PMUFW／APP 與基線逐 byte 一致後，才能把檢查點 2 記為通過。檢查點 2 截止 **12/12 18:00 台北**，最終停損 **12/13 02:18:43 台北**。

實板另候授權。一場連續 ≥300 個 ON SENSE、0 DEGRADED 與全部 burst 內間隔 123,776 拍是實板驗收；跨 burst 的 range 原點另作報告。OFF 的 300 段選做，已存基線為 226 段、6 次 DEGRADED、20 份缺 IQ。
