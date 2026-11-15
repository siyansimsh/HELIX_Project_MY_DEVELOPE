# TCC1 coherent command/status 元件

2026-11-15：實際 TCC1 RF owner 加入獨立 CTRL clock 的命令與 frozen bank。`tx_continuous_cdc_004` 在原廠 XPM assertions 開啟下，20 個獨立實例／29 個匯出 banks 通過；`tx_continuous_cdc_ooc_002` 無 blackbox，RF 內部 WNS +0.014 ns、CTRL 內部 +8.439 ns。完整跨域約束仍待審查，raw all-clock WNS −0.281 ns；沒有 PNR／實板／RF 資格。

## 控制邊界與所有權

- [command port](../src/helix_isac/transport/rtl/tx_continuous_command_port.sv)：一次一個 360-bit immutable request，含 cookie／nonce／epoch／sequence／profile 各 64 bits、key32、opcode8。opcode 1 ARM／2 END／3 ordered CANCEL／4 SNAPSHOT。正值 cookie 單調遞增，busy／held bank 不得覆寫，只有 matching release 能釋放。
- [RF wrapper](../src/helix_isac/transport/rtl/tx_continuous_control.sv)：RF FSM 驗證命令、發送 registered pulse、確認實際效果，再建立同一 RF edge 的 44-word bank。ARM 效果／epoch／nonce／profile 驗證完成後才開啟 `data_active`，事先送達的資料不會提早准入。底層 optimized owner 逐 byte 未改。
- request 使用 360-bit XPM full handshake。回覆共 1408 bits，超過實際 vendor WIDTH1024 上限，因此拆為兩個 704-bit XPM lanes；兩者共用同一 frozen source vector／send，等兩個 ACK 都完成。CTRL 取得兩個完整 lanes 並核對 cookie／echo nonce／echo epoch／op 後才公布 bank，不公布半份資料。
- [Python consumer](../src/helix_isac/transport/tx_continuous_bank.py)要求明確 `transport_fault`，核對 header／identity／profile／stage order／command effect；caller 可傳已知 `context_epoch` 拒絕先前 held bank。epoch0 只供 SNAPSHOT bootstrap。保存快照無法自行偵測尚未觀察到的 RF reset，不能當目前 BOOT／實板身份證據。
- `profile_valid/version` 是 RF domain 中已凍結且由外部確認的 profile token 契約；本輪使用 constructed token，尚未綁定實際 PHY/profile register bank。沒有猜測 MMIO base 或新增 BSP 綁定。

## Frozen bank ABI

共 44 個 little-endian uint32 words；每個 64-bit 值以低 word 在前。header magic `0x31434354`、version `0x00010000`、word count44。

| words | 內容 |
| --- | --- |
| 0／1／2 | magic／version／word count |
| 3 | flags，僅 bits0..10 有效 |
| 4..5／6..7／8..9 | device nonce／core epoch／request cookie |
| 10..11／12..13／14..15 | begun／committed／released |
| 16..17／18..19／20..21 | CP completed／DAC started／DAC completed |
| 22／23 | current core faults／retained first fault |
| 24..25／26..27 | fault epoch／fault sequence |
| 28..29／30..31 | aborted nonce／aborted epoch |
| 32..33／34..35 | aborted first／last sequence |
| 36／37 | RF bridge faults／operation |
| 38..39／40..41／42..43 | echoed request nonce／sampled profile version／echoed request epoch |

flags bits0..10：RF resetn、raw armed、collecting、finished、busy、effective permit、aborted partial、current error、command applied、END issued、profile valid。`raw armed` 與有效准入分開，避免尚未確認 ARM 效果時看似可送資料。first-fault 歷史不因新 epoch 自動改寫為目前故障。

## Reset、取消與停止界線

RF soft reset 不清除 mailbox／held bank，因此舊回覆仍可完整讀取；consumer 必須按已知 session context 判斷舊 epoch。CTRL channel warm reset、busy overwrite、錯 release 或 out-of-band cancel 保留 transport fault，不自動收養舊 ownership。retained CTRL fault level 經兩級 RF synchronizer，早於三階段 queued request 被處理；停 RF clock 的負向案例有核對。

ordered CANCEL 與 out-of-band channel poison 分開：前者確認 ingress fenced，但保留 core fault／first fault／aborted context。consumer 回傳 `CANCEL_ACK_INGRESS_FENCED` 或 `CANCEL_ACK_WITH_CORE_FAULT`。`cancel_during_live_output` 的 ACK 到達時 `out_valid` 仍為1、completed0，直接證明 **ACK 不等於 RF_STOP**。沒有 wall-time watchdog 或 DAC 實體停止保證。

## 驗證與失敗歷史

主案例 [cdc004 QA](../results/tx_continuous_cdc_004/QA.json)／[receipt](../results/tx_continuous_cdc_004/RECEIPT.json)：RF period4069ps、CTRL10000ps／offset830ps；含相鄰兩框、64-bit cookie、held old epoch、reset during ARM、錯 key／epoch／profile、profile apply race、channel reset、停 RF／CTRL clock、cancel-before-ARM、busy／錯 release、不可變 request staging、core fault 後取消及 live output 時取消。雙 lane 延遲是明確 constructed vendor FF force，只證明不公布半份 bank，非 metastability／physical qualification。

- cdc001 FAILED：fixture 將 uint32 mask4 傳給 bit 參數造成錯誤判斷，另有 vendor assertions；失敗原文保留。
- cdc002 FAILED：functional RESULT PASS 與獨立 send／ACK checks 通，但仍有 52 個 vendor S-1/S-2 errors，整體仍判 FAILED。
- cdc003 PASS：僅將 packed-bit XPM port binding 改為獨立 scalar ACK／valid／data；25 banks、manifest、final 與 RF send／ACK trace 與002逐 byte 一致，vendor 未改、assertions 未關閉、錯誤降為零。[comparison](../results/tx_continuous_cdc_validation_001/SCALAR_BINDING_COMPARISON_003.json)限定為所觀察 XSim2022.2 binding 相容性，未宣稱通用工具根因。
- wrapper OOC001 mapping PASS、RF WNS −0.192 ns：profile64 比較直進 core ARM／准入熱路徑。加入 RF activation barrier、補足取消／提早資料情境後，cdc004 為20 instances／29 banks，OOC002 RF WNS +0.014 ns。

[OOC002 QA](../results/tx_continuous_cdc_ooc_002/QA.json)使用 `xczu48dr-fsvg1517-2-e`／Vivado2022.2，RF4.069ns／CTRL10ns。9529 個 mapped FF 的 INIT 均為0，工具 warnings 保留。CDC 報告為8筆 CDC-3 Info 與1768筆 CDC-15 Warning（360 request＋704＋704 response），無 Critical rows；尚未制定／審查 scoped async constraints，因此 mapping PASS 不表示 whole-wrapper timing PASS。沒有放寬 RF clock、加入 false path、重開原 P3 DCP 或部署。

## 下一個整合門檻

先審查實際 mailbox CDC 結構、held-data 時限與 scoped constraints；再接固定 profile 的 AXI frontend／Host backend 與同 SDK／HSC／MAC／原 IFFT／CP／FIR continuous 多框同批驗證。現有兩框 DSP 基準與本元件仍分開，grid identity／buffer ownership 也需實際合流。SoC／BSP／firmware、DMA/cache/IRQ、PNR／I/O／整板 timing、真 camera／phone、長時 RF 影片與相干 Range-Doppler 仍未合格。

後續[scoped模型審查](TX_CONTINUOUS_CDC_REVIEW.md)已完成全部1776跨域端點分類，1768資料bit及14級間路徑保持受檢，8條first-stage例外精確核對，模型整體WNS+.014ns。Warning原樣保留，非physical資格；新方法學發現reset_event的LUTAR-1非同步preset結構警告，先修此項再接frontend/backend。review001/002 FAILED與新保存資料analysis001 PASS分開，沒有重跑已完成Vivado。
