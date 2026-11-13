# Reset lifetime 防護候選

`legacy_lifetime_fenced_assembly` 在既有 canonical assembly 外新增 retained fault 與 handoff fence。原 MAC、shared RX、legacy UDP、雙向 SM、return core 及 C transaction core 保持原始 bytes；這個新外層有獨立的行為與綜合資格。

## 行為與交易記帳

`legacy_reset_lifetime` 在 cold start 等待 UDP／RX／RF reset 全部解除、startup event 清除後才 armed。Armed 後任一 domain reset 都使原 lifetime 永久失效：UDP／RX／RF cause bits 分別為 1／2／4，並保留累積故障。暖 reset 解除不會重新啟用原 session；需建立新的 hardware lifetime。三個 event 各自以 async preset 保留短 pulse，七個有界單元案例包含 UDP clock 停止期間的 pulse；這不是實體 minimum-pulse、recovery／removal、metastability 或 reset distribution qualification。

外層在失效時阻擋新的 stream／SM AXI handoff，保持 core reset。這會中止部分 frame 或 AXI 交易，不是 graceful drain、實體 DMA quiescence 或 RF_STOP。Core 部分 serializer/config counters 會 reset；已完成的 MAC prefix 與 C 帳本另行保留，不能由 reset 後的零 counter 推論 target 沒有副作用。

新 `legacy_lifetime_001` 的七個 compile／simulation／C commands 均 return 0，五個同次案例如下：

| Case | 注入時點／條件 | 完整 wire frames | C 健康 HRT completion | 最終 C fault/pending/sequence |
|---|---|---:|---:|---|
| 0 | 正常，RF16→RX24→UDP64 cold release | 35 | 2 | 0/0/2 |
| 1 | RX queue fault，UDP16→RX24→RF32 cold release | 33 | 0 | 1/0/0 |
| 2 | 第一個 HRT DMA beat 接受後 RX reset | 13 | 0 | 1/0/1 |
| 3 | HRT MAC input LAST 接受後、wire TERM 前 RF reset | 14 | 0 | 1/0/1 |
| 4 | 實際 HRT XGMII TERM 同週期 UDP reset | 15 | 0 | 1/0/1 |

共 110 個完整 wire frames，逐 bytes／FCS／IP／UDP checksum／payload source／owner 核對；505 次新 mailbox callbacks＝176＋26＋101×3，5 次原 VHDL register writes＝2＋0＋1×3。Case 4 雖有完整且 FCS 正確的實際 HRT frame，因 lifetime 同週期失效，不授予成功 completion。

觀察到的 retained fault 透過同次 fixture event IPC 交給實際 native C actor。三個暖 reset 案例都先 poison owner，再以失敗 completion 清除 logical pending；late-success API probe 及下一筆有效 HRE 均被拒絕，沒有額外 mailbox I/O。這個 probe 是 API 拒絕證據，不是假造一筆實際 late wire callback。C pending 清除不表示 DMA 已停止，不能因此釋放或重用實體 buffer；實際 IRQ／cache／ownership 待整合。

故障 prefix 保留如下。三個暖 reset 案例各有 108 個 return words 已接受、96 個觀察到輸出、12 個失效或未觀察；另 5 個根本未接受。Upload 接受／輸出分別為 128/128、161/148、175/161，剩餘未接受分別為 1425／1392／1378。Case 2 另有一個 aborted wire prefix；Case 2／3 各有一個已完成 MAC input frame 未完整觀察到 wire。這些項目均不列為 NR CRC fail，亦不推論仍存在可恢復的 FIFO buffer。

## 收據與重現邊界

- [同次執行收據](../results/legacy_lifetime_001/LEGACY_RX_RECEIPT.json)
- [五案例／七單元／110 wire 分析](../results/legacy_lifetime_001/LEGACY_LIFETIME_QA.json)
- [Native C fault／completion／mailbox 帳本](../results/legacy_lifetime_001/LEGACY_LIFETIME_NATIVE_QA.json)
- [已接受來源綁定](../results/legacy_lifetime_validation_001/ACCEPTED_EXECUTIONS.json)
- [613 source 時的收據與既有身份核對](../results/legacy_lifetime_validation_001/STATUS_REVIEW_001.json)

舊 canonical behavior 的 68 wire／202 callbacks 與 FAILED001 中已完成的三個 reset probes／9 wire 保持為不同歷史結果，沒有重跑或拼成同次通知閉環。新行為入口為 `scripts/test-legacy-lifetime --root results/legacy_lifetime_NEW`；已完成 root 不重跑。

新外層綜合入口為 `scripts/synth-legacy-lifetime --root results/legacy_lifetime_synth_NEW`。它只綜合新 candidate，沿用原 core read list，新增 guard／wrapper；三個 model clocks 為 UDP/RX 6.4ns、RF 4.069ns。67 組 core 接點在 `core/` pins 核對；經外層邏輯封鎖的 handshake 不應被誤稱為與 top port 直接共網。保留全部 CDC／timing 報告、guard primitives、clock pins、raw reset fanout 與 setup endpoints，不新增 clock groups、false paths 或 waivers。原 P3 DCP 不開啟。

本候選仍缺 actual BSP／DMA／cache／IRQ／peer、完整 physical clock/reset/IO/PNR、production 12TB／25ms、持續 RF video、相干 fan RD 與實體 RF_STOP 驗收。模型 C IPC 會暫停 clocks，不能作為 production deadline 證據。恢復先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)。

## 綜合後發現的跨 domain 問題與修正版

初版 `legacy_lifetime_synth_001` 的 Vivado 正常 return 0，保存 11177 LUT／13372 FF／26 BRAM／0 DSP／0 黑盒的 resource DCP；外層把 UDP lifetime 訊號直接送進 RX／RF domain，新增 111 筆 Critical rule observations（CDC-1 70、CDC-7 3、CDC-10 15、CDC-11 13、CDC-13 10；並非 111 個互不重疊的缺陷）。WNS −2.010 ns、87 setup failing endpoints，不能當作可部署設計。

其外層 Python 分析另因八個 HRE_KEEP inner aliases 都被最佳化而失敗；舊判讀器要求目的 pin 仍可觀察到 VCC。原 FAIL 收據、DCP、報告與錯誤追蹤保持，未重綜合此版本，也沒有把「查不到 alias」判為斷線。詳見 [初版 resource／失敗 prefix](../results/legacy_lifetime_validation_001/OOC_PREFIX_001.json)。

新 `legacy_lifetime_cdc_assembly` 仍沿用原 core／guard，新增 `legacy_domain_reset_release`：lifetime 失效時各 domain 非同步保持 reset，解除則各自等待兩個目的 clock edges。UDP handshake 只用 UDP local release，RF upload／return handshake 只用 RF local release，MAC RX reset 用 RX local release。三個 release pipeline 均為 INIT0、ASYNC_REG，沒有自行增加 timing exceptions。這是 CDC 修正候選，仍須核對綜合與實體 reset timing。

第一次新 fixture `legacy_lifetime_cdc_001` 已完成五個 C 帳本與 34 項 domain unit checks，卻在整體收尾 FAILED：C_DONE 後 idle producer 繼續等待暖 reset 案例沒有安排的第二筆 PS reply，與 Host BRIDGE_EXIT／mailbox counter 收尾競爭。五份 final mailbox／原 VHDL counter 缺失，不能以完整 native QA 取代它們或升級整個執行為 PASS。來源、138 MB log 與原收據保留。

只修改新 fixture 的完成後 producer／monitor 收尾，`legacy_lifetime_cdc_002` 七 commands return 0、五個新 MAC／C 案例 PASS，同次 110 wire／505 callbacks／5 原 VHDL writes；三個暖 reset causes2/4/1、0 健康 HRT completions。原七 guard units 從 `legacy_lifetime_001`、34-check domain unit 從 FAILED `legacy_lifetime_cdc_001` SHA 綁定保留，002 沒有重新執行這些 unit，也沒有把它們說成與新五案例同次。34 checks 包含三個 domain 停鐘、十二組 pulse 相位與兩 edge 解除規則。

- [修正版五案例與保留 unit 來源](../results/legacy_lifetime_cdc_002/LEGACY_LIFETIME_QA.json)
- [修正版同次 C 帳本](../results/legacy_lifetime_cdc_002/LEGACY_LIFETIME_NATIVE_QA.json)
- [歷史 HWH DMA／IRQ 盤點](../results/legacy_lifetime_validation_001/HISTORICAL_HWH_DMA_BINDING_001.json)：只讀 XSA 中 `design_1.hwh`，Ethernet DMA base `0xB0001000`，waveform TX DMA base `0xB0010000`，皆 simple mode；ETH MM2S／S2MM 分別接 `pl_ps_irq0[0]`／`[1]`。Generated BSP device IDs／GIC vector IDs 與目前 BOOT 仍 UNKNOWN，沒有執行 MMIO 或讀取 bit／DCP member。

修正版入口為 `scripts/test-legacy-lifetime-cdc`／`scripts/synth-legacy-lifetime-cdc`，均需新的 results root；綜合另觀察 top HRE_KEEP 的實際 VCC driver，與最佳化後不可觀察的 inner aliases 分開。Host100 為 616 sources／646 tests PASS，Host101 為修正版 622 sources／646 tests PASS；各自 matching wait 與 source pre/post pins 保存。

## Registered reset launch：目前版本

第一個 domain-release 綜合結果為 11178 LUT／13378 FF／26 BRAM／0 黑盒，仍有兩筆 CDC-10：`lifetime/armed_reg` 經組合邏輯到 RX／RF release pipeline 的 CLR。該結果保留於 `legacy_lifetime_cdc_synth_001`，沒有宣稱完整 CDC 通過。

目前版本增加 `reset_launch`：source INIT1，任一 raw reset 以 async preset 保持失效，解除只在 UDP clock edge 且原 guard valid 時才允許；其註冊輸出驅動三個 destination reset-release pipelines。`legacy_lifetime_cdc_003` 對這份新 RTL 完成五個新案例／110 wire／505 callbacks／5 原 VHDL writes，同次三暖 reset 仍無健康 HRT completion。既有七 guard units 與 34-check domain unit只沿用保存證據，未重跑；沒有額外宣稱「整個新 wrapper 在 UDP 停鐘」已做完整 MAC／C 測試。

`legacy_lifetime_cdc_synth_002` 綜合與接點分析 PASS：11179 LUT／13379 FF／26 BRAM／0 DSP／0 黑盒，CDC Critical 0、Warning 29（CDC-2 7、CDC-5 2、CDC-6 8、CDC-15 12）；Info 為 CDC-3 6、CDC-9 2。不是 waiver 或 blanket false-path 的結果。實際 launch cell 名稱／型態為 `reset_launch_reg_inv`／`FDCE`，Vivado 最佳化了 polarity；兩條跨 domain reset 路徑都從此 register 出發，分類 CDC-9。這個 primitive 的實際 INIT property 尚未 query，不能把 source 的 INIT1 當成該反相 primitive 的實測 INIT1。

13437 個 primitive clock pins＝UDP 12803／RX 472／RF 162。Core 1043 bits＝968 共網、65 UDP 別名、8 內部 aliases pruned 但 top VCC driver 已觀察、1 ARP 常數、1 fragmenter unused LAST；經外層 gates 的 top handshake 與 inner core pin 分開。

**Timing 仍未關閉：44 failing endpoints、WNS −0.541 ns，KEEP 屬性 critical warning 亦保留。** 這是未套用新 hierarchy scoped policy 的 model OOC，沒有實體 IO／clock/reset／PNR 或 production 25ms 資格。下一步只讀此新 candidate 自己的 DCP，核對 launch／synchronizer INIT 與逐 endpoint timing，再將已驗證的 SM Gray／scalar 規則準確移植至 `core/sm`；不能 blanket waive 整個 clock pair。

- [目前五案例執行](../results/legacy_lifetime_cdc_003/LEGACY_RX_RECEIPT.json)
- [目前行為／retained unit 來源](../results/legacy_lifetime_cdc_003/LEGACY_LIFETIME_QA.json)
- [目前 OOC／CDC／timing 分母](../results/legacy_lifetime_cdc_synth_002/LEGACY_RX_SYNTH_QA.json)
- [Host102：目前 622 sources／646 tests](../results/HOST_NETWORK_TESTS_102.json)，source identity 與 Host101 不同，不能因 count 相同混用。

完整來源／收據／matching terminal audit 在 [FINAL_AUDIT_002](../results/LEGACY_LIFETIME_FINAL_AUDIT_002.json)。完整目標保持 ACTIVE；本階段沒有新增 FFT／NR CRC、P3 開檔、板卡、部署或 RF 操作。

後續 [限定model timing與歷史BSP](LEGACY_LIFETIME_TIMING.md)已對同一新candidate ownDCP完成launch實際INIT0、SM reset chain INIT1及每個負slack endpoint核對，套用限定約束後model44FAIL→0/WNS+2.633；原rawDCP仍保持-.541的歷史收據。Cold RF clock停止情境、physical/IO/PNR與實際firmware/DMA/IRQ仍未qualified。
