# 方案 A 第一關複驗｜32 拍 ACQUIRE 與最後一個真實 TX 槽

**第一關未通過。** 加入 32 拍條件後，五個舊案例從 FIFO 實際 POP 出 2、2、2、16、64 筆，全部 `lost=0`。但 N=16 和 64 各漏掉第一個 TX 槽，又在靜默的第 17 或 65 槽各開一窗，總數恰好抵銷。上一版建議解掉了筆數超額，這次逐筆核對發現它仍容許靜默槽入列。工程停在邊界驗證。T0 為 2026-12-09 02:18:43，原截止為 **2026-12-13 02:18:43（台北）**。[判定收據](REVIEW.json) · [核准設計 §2、§5](../rx_tracking_design_001/PLAN.md) · [原時限與資格](../rx_tracking_boundary_001/APPROVAL.json)

## 五個原始反例

將第一次看見同步後 TX-valid 為高的 RX 拍定為 0，`T=123776`。第 0–31 拍的 C 不接受，最早可接受第 32 拍的實際 C。接受後以該 C 為錨，維持 K=2、中心當拍開窗及兩側各 32 拍確認。舊測台只加列印以匯出原輸入，原判決與原收據逐項相同。新測台重播這五組 C，獨立比對每一筆 POP 所屬的 TX 槽。N 僅供產生刺激與核對結果。記錄來自實際 XPM 跨域與 `p1_rx_records` 的 256×96 FIFO。跨域邊緣相位擾動與貼邊 C 是介面刺激，沒有同拍的實板量測。[原刺激及 SHA](original/FIXTURES.json) · [修訂測台](../../tests/rtl/rx_tracking/guard32_tb.sv) · [完整逐筆結果](admission_edges/RECEIPT.json) · [FIFO 實作](../../src/rtl/p3plus/telemetry.sv#L14)

| 原案例 | TX 槽數 | 同步後高電位寬 | 舊 → 新 POP | 新結果中的真槽 | 最後 POP 的相對 tick |
|---|---:|---:|---:|---|---:|
| 首個正常 C 在第 83,271 拍 | 2 | 2T+1 | 2 → 2 | 1、2 | 207,047 |
| 首拍 C，第一槽內另有正常 C | 2 | 2T | 2 → 2 | 1、2 | 207,048 |
| 完全相同的 C，僅脈寬 +1 | 2 | 2T+1 | 3 → 2 | 1、2 | 207,048 |
| 每槽僅一個 C，第一個在第 0 拍 | 16 | 16T+1 | 17 → 16 | 2…16，另有靜默槽 17 | 1,980,416 |
| 同上 | 64 | 64T+1 | 65 → 64 | 2…64，另有靜默槽 65 | 7,921,664 |

在後兩例，最後一個真正的 C 在 `(N−1)T`。由於 `C(0)` 被拒，下一個可接受的 C 是 `T`。當計時器走到 `NT`，同步後的電位還高一拍。TRACK 依規則當拍開窗，沒有新的 C，之後也不能收回已寫入的 stamp。將同一串 C 的電位寬度改回恰好 `NT`，逐筆只留下第 2…N 槽，分別為 15、63 筆。N=2 若每槽也僅有一個 C，兩種寬度實讀 1、2 筆，展寬後多出的那一筆落在第 3 槽。原始 N=2 之所以通過，是因為第一槽稍後另有 `C(83272)` 可供擷取。[實際 POP 與確認](admission_edges/xsim.stdout) · [同刺激的靜態寬度對照](controls_002/RECEIPT.json)

`lost` 只在有寫入事件且 FIFO 正忙或已滿時遞增。在這幾例裡，FIFO 忠實保存了每一個送給它的 marker，包括靜默槽那一個。[lost 定義](../../src/rtl/p3plus/telemetry.sv#L21)

## 首窗、角色切換與本地 reset

| 補驗 | 結果 |
|---|---|
| C 在第 31、32、33 拍 | 依序 0、1、1 筆。後兩者的 stamp 就在第 32、33 拍，錨點無位移。 |
| 有邊界餘裕，刻意刪掉首個 PSS | N=2、16、64 分別留下 1、15、63 筆，全部是實際第 2…N 槽。第一槽缺測照實保留。 |
| 候選在真正末中心的 −32／+32 | COMM 和 SENSE 的各命中其確認端點，stamp 皆落在中心。 |
| SENSE 16 → COMM 2 → SENSE 16 | 12/08 V3 的 Burst 119–121 保存了連續的實板 seq 1079…1112、每窗 raw 與 TX SHA。用其相對 stamp 間距重播，介面測台依序 POP 16、2、16，lost=0。絕對起點由測台指定，三段之間的空檔已縮短。 |
| RX enable／soft reset | 禁收第一槽、或在第一個 C 前後保持 soft reset，兩例都只收到第二個合法窗。另用真實 packet RAM 在窗內收完 8 字後 assert soft reset，該窗的 stamp 留在原 epoch，沒有該窗的 TLAST。後續角色及序號正確接續。 |

封包補驗將角色標記和連號 IQ 送入實際 `packet_sync`、block RAM 和 timestamp FIFO。六段共 39 個 stamp，其中 38 個完整窗全部逐字核對，另一窗在刻意送入 reset 時截斷。每個完整窗有 15,472 個雙樣點字。BRAM 模型在 reset 案的位址 0 記了一次讀寫碰撞。所有有效 IQ 的未知值、順序和新窗 TLAST 檢查均通過。12/08 的 COMM 使用該場相機 TX `e92ba828…`，兩側 SENSE 使用 frame101 `1ad83112…`。歷史 IQ 用於驗來源和順序，這個封包補驗的 IQ 則是可逐字追查的標記向量。[角色與 FIFO 收據](controls_002/RECEIPT.json) · [真實封包路徑收據](packet_lifecycle/RECEIPT.json) · [reset 原始 log](packet_lifecycle/xsim.stdout)

長 burst 另有 P3PDUA 原始 RX XSim 的完整尾框存檔。本次重算第 16、64 框各 97,440 B 的 wire SHA，分別為 `5f68b72b…`、`a9c1d1a5…`，皆與原收據相符。它們是導入 tracking 前的基線。本輪 N=16／64 的逐拍新證據是上述有限 burst 的 admission 與 FIFO 對照。[N=16 基線](../p3pduA_agc_fix_001/normal16_WIRE.json) · [N=64 基線](../p3pduA_agc_fix_001/normal64_WIRE.json)

## frame101 的真正尾窗

用既有 TX XSim 實錄的兩份 DAC 向量與無效拍上的 TDATA，在同一條數位時間軸驅動 P3PDUA 的 AGC、LOW 降採樣、PSS、原版 packet RAM 和 OFDM demod。比對支路從第一個有效 C 開窗，之後每隔 T 開窗，兩條支路都比到 FFT 輸出的每一個有效字。採 19 拍的基頻通道模型延遲，gate 的 rise 取來源 +5 拍、fall 取來源 +2 拍。這是離線數位迴路，RFDC 類比鏈的傳播延遲仍待量測。[TX 來源收據](../rx_tracking_boundary_001/tx2_allbus/RECEIPT.json) · [雙支路比對測台](../../tests/rtl/rx_tracking/guard32_tail_tb.sv)

原始首個 PSS 脈衝在第 104,929 拍，按原管線對齊後在第 104,933 拍開窗。真正尾窗中心 M 是第 228,709 拍。確認區間為 [228,677, 228,741]。將觀察支路的末窗確認刻意延後 32 拍，與 M+32 同拍，距最早 gate 的最後有效拍仍有 **40,442 拍**。另外的介面測台驗證了 ±32 兩端的確認判決。這 32 拍偏移是測試注入值。[開窗與右邊界](frame101_tail/xsim.stdout) · [兩端判決](admission_edges/RECEIPT.json)

| frame101 離線 RX | 第一窗 | 真正尾窗 |
|---|---:|---:|
| packet 最後 IQ／TLAST 所在拍 | 228,701 | 352,477 |
| packet 最後 64-bit 字（I32、Q32） | `ff2efebeffa2008d` | `003a003a00f300f2` |
| FFT 最後 IQ／TLAST 所在拍 | 231,296 | 355,072 |
| FFT 最後 64-bit 字（I32、Q32） | `ff94ff9aff15ff12` | `ff9aff9eff14ff10` |
| Host wire 最後 8 bytes | `9aff94ff12ff15ff` | `9eff9aff10ff14ff` |
| 每窗 97,440 B 的 wire SHA-256 | `d7e8364f5a1a0847292709cfb2dcd88742e89724d23d482aa5f45955fb7d2ff1` | `decb1c6d1b9d7075f50abff8a337f7e7097d355d098b0d5a16017aa6eabc57ee` |

基線與開窗選擇支路的 30,944 個 packet 字、24,360 個 FFT 字逐字相符。其中 **10,412 個 packet 字在 gate 下降後才送出**，直至真正尾窗 TLAST 都完整。靜默槽左端確認邊界與最晚 gate 下降拍仍相隔 83,266 拍。兩份可重算 SHA 的 wire 檔保留在本機。[packet 尾字](frame101_tail/packet_tail.tsv) · [FFT 事件](frame101_tail/rx_events.tsv) · [分窗收據](frame101_tail/RECEIPT.json) · [第一窗](frame101_tail/Packet_0.bin) · [尾窗](frame101_tail/Packet_1.bin)

## 下一個設計決策

對核准規則可見的 gate、C、IQ-valid 與前框完成狀態，在 `M=NT` 可以有兩種相同的輸入歷史。短 burst 可以已經播完而電位多維持一拍，較長 burst 也可能在同一拍等候 M+32 才到的合法 C。規則要求前者禁止開窗、後者準時開窗。增加首端等待時間或僅限制「最多 N 筆」仍會遇到相同問題。靜默槽的定義取決於 TX 是否排定第 N+1 份資料。TVALID 降下後匯流排仍可保持非零 TDATA。

建議下一次驗證能否將 TX 在 commit 時採用的有效 replay 次數與該次 burst 起點成對傳給 RX，讓 RX 能算出最後**可開新窗**的槽界。範圍判斷須計入同步起點的不確定度，避免首 PSS 缺失、CDC +1 或靠近合法右端點時誤判。RX 仍用實際 C 作取樣與 range 錨點，已開尾窗可持續送到 TLAST。這是待核准的設計選擇，範例邏輯位於 TX 既有的 commit 取值處。[TX 實際取用 N](../../src/rtl/p3plus/tx_buffer_top.v#L98) · [commit 身分](../../src/rtl/p3plus/p3_event_bridge.sv#L42)

本輪使用 Vivado 2022.2 XSim，每個 kernel 單核、nice 10。追蹤 RTL、OOC、整板 timing、映像與上板驗收均待第一關通過。未來正式驗收仍為 ON 同一場連續至少 300 個 SENSE、零 DEGRADED，burst 內相鄰 stamp 都相隔 T。跨 burst 會重新取得 C，range 原點另行報告。OFF 先沿用 12/08 的 226 個 SENSE、6 次降級、20 份缺 IQ。收據可用 `review.py` 直接重讀並核對 SHA。[驗收基線](../rx_tracking_boundary_001/APPROVAL.json) · [唯讀核對程式](review.py)
