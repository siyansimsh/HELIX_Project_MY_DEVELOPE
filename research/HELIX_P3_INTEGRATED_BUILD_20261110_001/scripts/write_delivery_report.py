#!/usr/bin/env python3
"""Write the delivery entry only after actual artifact qualification."""
from pathlib import Path
import hashlib
import json

t = Path(__file__).resolve().parents[1]
assert (t/'artifacts/BOOT_CANDIDATE_PASS').is_file()
assert (t/'artifacts/BOOT_PARTITION_PAYLOAD_VALIDATION.json').is_file()
q = json.loads((t/'receipts/BUILD_QUALIFICATION.json').read_text())
b = json.loads((t/'artifacts/BOOT_MANIFEST.json').read_text())
base = 'HELIX_P3_GRID_PRELOAD_E81_001'
files = [t/'artifacts'/f'BOOT_{base}.bin', t/'artifacts'/f'{base}.bit',
         t/'artifacts'/f'{base}.ltx', t/'artifacts'/f'{base}_include_bit.xsa',
         t/'build/candidate_routed.dcp', t/'host/p3_application_adapter.o']
rows = []
for p in files:
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    rel = p.relative_to(t)
    rows.append(f'| [{rel}]({rel}) | {p.stat().st_size:,} | `{sha}` |')
sha_table = '\n'.join(rows)
source = json.loads((t/'receipts/ACTUAL_FINAL_SYNTHESIS_SOURCE.json').read_text())
source_rows = '\n'.join(f'| [{Path(p).name}]({Path(p).relative_to(t)}) | `{sha}` |'
                        for p, sha in source.items() if Path(p).parent == t/'src')
readme = f'''# P3 隔離整板候選交付

候選 **{base}**。整板 synthesis／implementation、必要控制回歸、BIT／LTX／XSA 匯出及 BOOT 封裝已通過。完成狀態由 [FINAL_RESULT.json](FINAL_RESULT.json) 登錄為 **P3_INTEGRATED_BUILD_READY_NOT_DEPLOYED**。

本輪沒有板卡、JTAG、SD、重新上電或 RF 操作；正式 e81 與 production RTL 沒有修改。歷史實板 CRC 根因仍未由這次離線建置認領。

## 建置結果

| 項目 | 結果 |
|---|---|
| Vivado／Vitis | 2022.2；xczu48dr-fsvg1517-2-e |
| Setup WNS／TNS | +{q['timing']['wns_ns']:.3f} ns／0；0 failing endpoints |
| Hold WHS／THS | +{q['timing']['whs_ns']:.3f} ns／0；0 failing endpoints |
| Pulse-width WPWS | +{q['timing']['wpws_ns']:.3f} ns；0 failing endpoints |
| Routing | {q['route']['fully_routed']:,}/{q['route']['routable']:,} nets；0 routing errors |
| DRC | 0 Error／Critical Warning；既有 warning 各類計數與 e81 相同 |
| CDC | 新增 0 Critical／Warning；新增 3 項合法同步器 Info |
| 新狀態 CDC | 實際 max-delay 30 ns，最小 slack +29.387 ns；bus-skew 0.654 ns／30 ns |
| 全部 bus-skew | 63 項均通過；最小 slack +2.979 ns |
| 資源差異 | 相對 e81：+169 LUT、+174 FF；BRAM／URAM／DSP 不變 |
| 約束 | 582 個既有有效命令保留；未放寬 clock／false-path／multicycle |

既有項目明列：e81 的 3 項 CDC Critical（Ethernet／DMA 範圍）、既有 CDC warnings，以及 `GPIO_0_tri_o[0:1]` 的 2 個未設 output delay 輸出繼承保留。內部未約束 endpoints=0；沒有新增 waiver 或 CLOCK_DEDICATED_ROUTE override。資格結論是新增路徑與完整 routed timing 通過，並非整個舊設計 CDC Critical=0。

報告：[整板資格與 baseline 差異](receipts/BUILD_QUALIFICATION.json)、[時序](build/route_timing_summary.rpt)、[DRC](build/route_drc.rpt)、[CDC](build/route_cdc.rpt)、[新 CDC 實際約束](receipts/POST_ROUTE_CDC_CONSTRAINT.json)、[約束差異](receipts/CONSTRAINT_COMPARISON.json)。

## 必要產物與 SHA-256

| 產物 | bytes | SHA-256 |
|---|---:|---|
{sha_table}

[OUTPUT_MANIFEST.json](OUTPUT_MANIFEST.json) 收錄 RTL、patch、Host、IP、DCP、報告、收據與封裝產物的完整路徑／SHA。BIT 與 XSA 內的 PL payload 完全相同；LTX 與同一 routed design 的 ILA UUID／probe mapping 匹配。BOOT 的實際 PS partitions bytes 與原 e81 完全相同；新 PL partition 與候選 BIT payload 相符。證據：[匯出核對](artifacts/ARTIFACT_VALIDATION.json)、[BOOT manifest](artifacts/BOOT_MANIFEST.json)、[實際 partition 核對](artifacts/BOOT_PARTITION_PAYLOAD_VALIDATION.json)。

`p3_application_adapter.o` 是已編譯的控制接入物件，沒有 live main；不能拿它或舊 E1 CLI 直接開始新 BOOT 實驗。下一階段先完成候選 BOOT／Host binary／session／campaign 的封存入口綁定。

## 實際整合來源

使用原 e81 `HELIX_RX72_PSS_RESET_UNCACHED_BUILD_001/build/linked_fixed_ofdm.dcp`，SHA `989d7475f25a2f6188cb931c9266f7fb18e073df8863d3f1edd5254e91468471`。只替換兩個 TX leaf，重新合成這兩個 leaf，再執行整板 opt／place／route。其餘邏輯從固定 checkpoint 繼承；這不是整個 repository RTL 的重新合成。

沿用已通過 P3 的完整 grid 預載、pending trigger 與 starvation 保護，再加入最小 permit／事件／故障／完成讀回。實際合成入口是 `build/ooc_project_004/p3_ooc.xpr`；真正載入的兩份 DCP 是 `build/design_1_tx_buffer_top_0_0_004.dcp` 與 `build/design_1_TxUpsampleIFS_5G_IP_0_0_004.dcp`。整板輸入是 `build/linked_p3_final.dcp`。

| 實際 synthesis RTL | SHA-256 |
|---|---|
{source_rows}

[ACTUAL_FINAL_SYNTHESIS_SOURCE.json](receipts/ACTUAL_FINAL_SYNTHESIS_SOURCE.json) 另外列出三個實際生成 IP DCP，總計 11 個編譯來源。沒有以同名舊副本替代候選。所有 FIFO／FIR component parameters 與係數維持封存模型設定，深度仍為 16,384 與 8,192 words。

RFDC／clock／RX／PHY 邏輯由固定 e81 checkpoint 保留。PSS／OFDM 可讀 netlist 比對相同；vendor encrypted 區塊由 checkpoint 繼承，不將每次輸出會變動的 encrypted blob 宣告為逐 byte 等價證明。兩個原 RX ILA 的配置保留，沒有新增 ILA。

來源證據：[INPUTS.json](INPUTS.json)、[來源差異與 patches](src/)、[IP 設定](receipts/IP_CONFIGURATION_IDENTITY.json)、[RX 保留核對](receipts/RX_NETLIST_COMPARISON.json)、[實體接線](receipts/P3_PHYSICAL_BOUNDARY.tsv)、[建置步驟](BUILD_RECIPE.md)、[中間失敗與修正紀錄](BUILD_ATTEMPTS.md)。

## 有限回歸結果

| 驗證 | 結果與範圍 |
|---|---|
| 前輪封存 S0～S3 | 24/24；控制 9/9；原版 S3 缺陷證據保留，本輪不重跑 |
| 本輪新增整合 S3 | 6/6：priming、C0、priming、C1、priming、C2 |
| 逐週期比對 | 1,572,867 cycles；所有有效資料、順序、valid、TLAST、trigger 與封存 fixed S3 相同 |
| 每 frame 樣本 | FIR 輸入 30,944 complex；輸出 247,552 complex＝123,776 個 64-bit beats |
| frame 內連續性 | 6/6 無空洞；fault=0；本輪新增輸出起點延遲每筆均 0 clocks |
| 實際 AXI completion | 六筆回覆依序 D3011111～D3016666；response=0，fault=0 |
| 新控制 RTL | 10/10：含缺料／錯誤 TLAST／reset／錯誤模式／RFDC ready 失效／多出尾端樣本 |
| Host guard | 21/21：profile、讀回、保存、timeout／例外、完成截止與停止 |
| 原生 Host payload | 六次 TX、72 分片逐 byte 相同；真實 network calls=0 |
| Host adapter | 真實繼承介面與 acquire template 編譯通過 |

完整六列表：[INTEGRATED_RESULTS.csv](INTEGRATED_RESULTS.csv)。詳細收據：[整合回歸](receipts/INTEGRATION_REGRESSION.json)、[控制測試](receipts/CONTROL_SIMULATION_SUMMARY.txt)、[Host guard](receipts/HOST_GUARD_TEST_002.txt)、[原生 payload](receipts/HOST_PAYLOAD_TEST.json)。

唯一預期的 trace 差異是第一筆輸入之前 65 拍 ready 被 arm gate 保持為 0，當時 input/output valid 都為 0；資料時序沒有重新對齊。舊未使用 busy counter 改接真實 busy，因此不拿該舊欄位比較。XSim 的 `frame=x` 文字標籤保留 UNKNOWN；驗收依六個實際已知 32-bit AXI 回覆、順序與完整逐週期 trace，沒有以此未知標籤作證。判定規則見 [REGRESSION_COMPARISON_METHOD.json](receipts/REGRESSION_COMPARISON_METHOD.json)。

尾窗維持前輪 1,000,000 cycles，本輪未增加尾窗或修改 golden。原 upsample TLAST 比最後 FIR 輸出早 37 拍的位置也維持原樣；新完成事件另外核對完整輸出數量及尾端 idle。701 個既有封存輸入雜湊均未改變。

## 支援模式、完成與故障契約

固定 TX7.2x→RX7.2x、BW_LOW、QPSK、n_re145、490/1024、exact 4.900 GHz、12,180-word grid。Host 必須驗證 profile／波形身分與路由後才能 arm；RTL 檢查 LOW／timer0／長度／TLAST。其他模式沒有支援資格，必須拒絕。SSB load 經獨立 DMA→SSB_LBM；priming 與 measured 經本次完整 grid 路徑，均為 97,440 bytes。

新增 `0xB000C00C` coherent non-COR status：commit／release／output-start／qualified-output-complete 計數，以及 frame_fault／starvation／mode／protocol fault。原 `0xB000C008` 未使用 R3 作限定 arm key；沒有新增 DSA、RFDC reset 或旗標清除。

fragmenter completion 保持搬運接受完成的語義，封存量測距最後 DAC-bound 輸出約 0.542 ms。Host 在 priming 完成後等 qualified-output-complete 才 enableRX；measured receive 的正常、timeout、例外路徑均在 cleanup 前檢查完成。25 ms 是故障截止時間，100 µs 是狀態查詢 pacing；不以固定 sleep 代表播放完成，也不在 12 分片熱路徑插入操作。

P3 fault、讀回異常、保存異常、完成期限失效都停止整份 campaign，保存第一個原因與 `P3_STOP.json`，不當作普通 DATA timeout 後繼續下一塊。fault sticky 至協調 TX reset；當次不自動 reset／retry。復原需另一次授權、新 campaign／session、原 initPlatform 協調 reset 與 disarmed zero baseline。DAC-bound 完成指 FPGA→RFDC 數位介面，不等同 RF 類比靜音。

完整內容：[CONTROL_CONTRACT.md](CONTROL_CONTRACT.md)、[HOST_DIFFERENCES.md](HOST_DIFFERENCES.md)。

## 下一階段與 e81 回退

[NEXT_LIVE_PLAN.md](NEXT_LIVE_PLAN.md) 已固定兩版本各新 session／新 campaign、10 dB conducted、兩批 C0→C1→C2、原 decoder；每版本 6 acquisition／12 TX／6 RX／0 retry／0 ILA acquisition。本輪只準備，實際數量為 0。

原 e81 回退 BOOT：[{Path(b['parent_boot']['path']).name}]({b['parent_boot']['path']})，SHA `{b['parent_boot']['sha256']}`；匹配 LTX 位於同一 artifacts 目錄 `HELIX_RX72_PSS_RESET_UNCACHED_001.ltx`。回退使用原 e81 Host，需另行部署授權並建立新開機 session，不能沿用故障 campaign。
'''
(t/'README.md').write_text(readme)
print('README.md written from qualified artifacts')
