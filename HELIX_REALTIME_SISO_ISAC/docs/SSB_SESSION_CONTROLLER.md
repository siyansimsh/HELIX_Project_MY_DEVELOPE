# PBM1 C backend 與單一 RX owner 的 SSB controller

本階段把普通命令、ACK16、bulk RX 與 HSU 放入同一個 C 控制流程。新增 `bulk_mode_backend.{c,h}`（HBM）與 `ssb_session_controller.{c,h}`（HSC），重用既有 HFS／HMS／HPR／HDRX／HDTX／HSU／HWE／LWE，未修改原 C／RTL、共用檔、BSP、license 或 routed P3。

正式證據入口：`results/ssb_session_validation_001/ACCEPTED_NATIVE.json`、`ACCEPTED_CASE_0.json`、`ACCEPTED_CASE_1.json`，總核對為 `results/SSB_SESSION_FINAL_AUDIT_001.json`。目前是 C＋完整 RTL **模型**整合，不是部署版本。

## 控制與所有權

HBM 只透過 caller 提供的 bounded read／write／clock 操作 PBM1 邏輯 offsets。首次 bind 必須是 pristine、未綁定的 hardware，不採用現存 life／upload／partial stage。ENTER 先核對 ID／version／8192 MAX／32768 FIFO、排空狀態與舊 identity，再一次寫五個 stage、commit、逐項 readback。LEAVE 必須同 identity、remaining_in／out 為 0、整路徑可離開；不會在 fault 後重試不明 write、reset、rearm 或自動 LEAVE。每次 API 有 clock／deadline／call bound，callback 仍須自行保證可返回。

HSC 於 pristine HMS／bound HFS 及 wire source 建立後、第一次 arm 前安裝，核心不配置 heap、不在 init 做 device I/O。普通命令仍由原 HPR／HMS 處理；只有 `loadSSB` 在 HPR 持有實際 RX lease 時轉入 HSU，使用該 RX ticket 與當前 global TX sequence。PBM1 ENTER 成功後，HPR 才提供 ACK16。

```mermaid
flowchart LR
  NORMAL[普通 HPR / HMS 命令] --> LOAD[loadSSB 實際 RX lease]
  LOAD --> ENTER[HSU prepare / HBM ENTER readback]
  ENTER --> ACK[HMS TX / LWE 同 frame 退休 ACK16]
  ACK --> RAW[同一 HDRX owner 接 bulk views]
  RAW --> CHECK[HSU 檢查票號 / 長度 / canonical 再 copy]
  CHECK --> LOADER[非阻塞 loader begin / poll]
  LOADER --> LEAVE[HBM LEAVE / HSU READY]
  LEAVE --> NORMAL
```

只有 HFS／HMS 已完成同-frame TX DMA＋LWE 退休與 source ACK，HSC 才呼叫 `hsu_ack_complete`；IOC 單獨成立不會啟動 bulk RX。bulk 使用 **原本同一個** HDRX owner，逐個 `start/poll/take/ingest/release`，保持全域 RX tickets；raw bytes 不經 ASCII／HRE 分類。loader 階段不再 arm 新 RX，直到 READY 才能接下一條命令。

HSC 成為唯一 run-time actor 入口：`hsc_arm`、`hsc_step`、`hsc_stop`／`hsc_poll_stop`。停止先經 HFS 關閉 RX／TX gates、要求雙 DMA stop，之後才呼叫 loader abort；不釋放不明 buffer。`ready` 是已完成一次 upload 的保留旗標，**健康狀態須看 phase／fault**。同 life 只有一次既定 canonical upload；第二次 `loadSSB` 不會隱含重新初始化。

## 本階段驗證

- Native：32 個測試通過，涵蓋 CSR bind／commit／readback／deadline／reentry、同 owner、IOC／wire barrier、multipart、錯誤／timeout／stop、loader 失敗與退休 prefix。CSR／DMA／cache／wire／loader callbacks 為明示替身；部分普通 control 測試重用 saved CSR tape，不能稱為新 RTL control transaction。
- A53：兩個新 C 模組編譯為 AArch64 ET_REL objects，沒有 startup／main／linker／firmware link 或部署。
- 完整 RTL：canonical4032 與 constructed16400 兩個 fresh runs 均先完成原完整 grid（15360 input beats、12180 selected words、97440 bytes、24 FCS），再由實際 HSC／HBM C 操作 fresh PBM1／LWE CSR。最終各 26 個 MAC FCS frames，ACK16 與下一個 `readReg` reply 均由實際 C-owned TX bytes 形成。
- Host137：**1000／1000 通過**；Native／完整 RTL 的已驗收 QA 與 runtime receipt 在一般回歸前後 SHA 不變。

| 完整案例 | bulk datagrams | command RX / ACK TX | bulk RX tickets | 下一命令 RX / TX | final RX packets |
|---|---|---|---|---|---:|
| canonical4032 | 4032 | 10 / 10 | 11 | 12 / 11 | 12 |
| constructed16400 | 8192／8192／16 | 10 / 10 | 11–13 | 14 / 11 | 14 |

兩案例的 HSU final buffer 與各自輸入逐 byte 相同，LWE 共退休三個 PS replies（原 prefix、ACK16、下一命令），final MAC lanes `[8,6,12]`。六個實際載入 library 的 PID／process identity／inode／maps／SHA 已保存。

Host fixture 由舊測試 fixture 衍生為新 `hbc_*` namespace：RX8192、TX512、互不重疊的 model DMA addresses。沒有改寫舊 fixture 或猜 private C layout。完整 RTL 的 S2MM ready 預設關閉，只有 actual owner=`HDRX_DMA`、ticket 等於下一個 frame、capacity8192 時，才可發出一次 permit；LAST 後關閉，逐包核對 `DMA_PERMITS.tsv`。這是 ownership 的 stream model，不是 vendor AXI DMA IP／DDR 行為。

## 來源版本與保留的失敗

Native `_001` 執行 source863；canonical full `_003` 執行 source865；multipart full `_004` 與 Host137 執行 該階段 source866。四個新 C／header 與 `hbc` fixture 均維持同 bytes／同 native binary。canonical 之後只修正 tail 的 inherited 診斷 kind／tx_started 欄位，以及一般回歸的 runtime receipt 目的地；AST／實驗來源差異保存在 `TAIL_DIAGNOSTIC_METADATA_REVIEW.json`。舊 tail 的 derived `control_completed` 欄位未用於資格判定；C diagnostics、tickets 與實際 LWE 才是證據。

full `_001` 因生成流程覆寫已 pinned 的準備檔而被 gate 擋下，尚無工具執行；舊 expected bytes 以 exact SHA 從獨立 run 找回封存，原 postimage 保留。後續使用獨立 overlay。full `_002` 的 Python wrapper 複用了父類 storage 名稱，提早釋放 HFS arena；UBSan 在資料輸入前抓到錯誤。修正為獨立 allocation，兩份 FAILED 收據不改寫。3 次 XSim invocation 中，只有 2 次完成 grid；不能把失敗 run 的 `new_fft_runs=1` 意圖欄位當成第三個完整 grid。

## 尚未完成

上述兩個 full-top 案例依 owner 節奏注入資料。後續已完成 [原 Host tight burst 與同一 HSC actor](SSB_HOST_BURST.md)：4032／16400 bytes 與下一條命令先抵 RTL，CPU 才開始 bulk 接收，Host138 回歸1004／1004。兩個新案例與兩份保留的測試失敗、KEEP 解碼修正及來源差異詳見該文件；資格限於上述長度與模型範圍。後續 [七個 bounded bulk faults](SSB_BULK_FAULTS.md) 已通過，涵蓋停鐘／reset／late USER／錯長／部分upload後的model DMA error；此結果不擴為所有phase／故障覆蓋或實體DMA資格。

真實 S2MM／MM2S IOC、cache、同一實體 DMA engine、reserved DDR／MMU／linker、DMA1／LBM loader、handler／trigger 的實體副作用仍待整合。PBM1 仍為 UDP-domain logical CSR，PS AXI converter／base／GIC／CPU stalled-MMIO abort 未配置；HPM1 既有25 targets／SM M03 保留，B0020000 不當作已配置地址。

新 full top 尚未 physical OOC／I/O／clock／reset／CDC／INIT／PNR／timing qualification；長時 multi-grid、實體25ms、fresh CB／TB CRC、手機 camera、continuous RF video 與相干 RD 仍待驗。原 P3 開檔額度0；current BOOT UNKNOWN，本輪沒有板卡、部署、接線或 RF 操作。
