# Legacy streams 接入完整 FFT／PS／單一 MAC

`results/ps_legacy_stream_004` 通過同次模型：原 HRC／HRE／HRT C 程式、完整 81 份 FFT VHDL、RXR1、完整 legacy engines，共用一個 MAC 與三路完成 owner。這是離線數位模型，完整 continuous RF video／相干 sensing 目標仍為 ACTIVE。

## 組合與介面

`ps_legacy_data_mac_island.sv` 包住原 `ps_data_mac_island.sv`，後者未修改。新增 `legacy_stream_engines.sv` 沿用：

- `legacy_udp_candidate`：原 Ethernet／ARP／IP／UDP stack 與 PS／RF demux。
- `stream_manager_cdc_candidate`：原有 ownership 修正、UDP↔RF CDC 與雙向 fragmenter。
- 原 four-byte PS serializer、SM return serializer，以及兩個 whole-frame arbiter。

新組合內沒有另一個 MAC 或 XGMII TERM owner。原核心 owner 的 lane0=HRT、lane1=ARP／PS／SM return、lane2=RXR，只有這個 owner 核對 wire TERM；serializer 完成數不能替代它。Wrapper 的 `legacy_*` Ethernet ports 是觀測輸出，不能再由外部注入。

PS payload／four-byte reply、RF upload／return AXIS 與 SM AXI-Lite 均保留為明確介面。SM AXI 仍是 **UDP clock domain 的 5-bit 局部地址**，模型以 BFM 驅動；沒有新增實體 base 或 AXM window。Peer tuple 仍固定 local `02:00:00:00:00:01`／`198.51.100.2`、peer `02:00:00:00:00:02`／`192.0.2.1`，control ports `10000→42000`，SM RF port `10001`，RXR port `10011`。

SM upload 保留完整 64-bit words 的原契約，沒有替部分 KEEP 猜補資料。SM return 的原 constant USER 在 serializer 邊界照原組合明確轉為0；這個 USER 不能當作 Ethernet error 或 phase lineage。

## 同次資料與軟體證據

- 8 個 fresh HRC 經實際 MAC RX／HRE，原 C／HDS／AXM／HWE 產生 HRT，再由同一 MAC TX 完成。11,437 PS callbacks、11,463 IPC、137 target 操作；其中129筆直呼同一 C AXM backend，8筆由 HRC dispatcher。
- 新 ARP request 由原 ARP engine 回覆；PS UDP `readReg 0x00000005\n` 的實際接收 bytes 送原 C parser。C 產生的 `0xcafe0005` 四 bytes 經 serializer 與同一 MAC 回傳。裝置讀取是 retained Host stub，沒有 physical MMIO。
- RF10001 upload 的256 bytes 以 `HRC1` 起頭，仍走 legacy RF route；32 words 經 SM 到 RF-domain output，MSS16 的 LAST 在15／31。
- RF-domain constructed return 為32 words，來源 LAST 每7 words；原 SM 按 owned MSS16 形成兩個128-byte UDP packets，輸出 bytes 與同次 accepted input 相同。
- legacy 四個 wire frames = ARP1＋PS1＋SM return2。legacy 完成時 FFT source 已接受457 inputs；selected words 尚為0。後續原 C job6／7與 FFT／RXR 重疊。
- 原完整 FFT 接受15,360 arithmetic inputs，產生12,180 selected words；同次接收 grid 97,440 bytes 與 tap 逐 byte 相同。
- 最終24個 wire frames／FCS，owner prefixes `[8,4,12]`；HWE退休8，RXR STOP只計12，沒有把 legacy／HRT計入RXR。

主控制 C library `955738b5…`、legacy parser library `31b374e9…` 與 capture executable `84176d9f…` 是不同角色，均保留原 SHA。本輪沒有 C／A53／IP generation／synthesis，也沒有新 CB／TB CRC。

## 可追溯方法與限制

入口：`scripts/test-ps-data-mac --mode legacy --root <新的 results root>`。

Runner 封存目前來源、retained vendor libraries、原 C inputs／binary 與所有工具身份，透過原 managed native group 執行並等待 matching terminals。Fixture 是原 native fixture 的精確 derivation，刪除四個任意 Ethernet fixtures，再插入完整 legacy engines 的實際 streams；差異保存為 `LEGACY_FIXTURE.diff`。

共用 C／FFT／MAC analyzer 也保存精確 derivation `LEGACY_ANALYSIS.diff`，唯一調整為承認 Ethernet minimum padding，供 four-byte PS reply 使用。C 身分、readback／ACK、FFT／RXR／TERM prefix 的原檢查均保留。`COMMON_QA.json` 保留共用部分的狹義判定，最終 `QA.json` 另核對實際 legacy payload／ARP／IP／UDP checksums 與 provenance；不能僅用 COMMON 的 flags 判斷 legacy 狀態。

`001` 在 fixture 移除順序失敗；`002` 在初始化 wire 宣告失敗；`003` 在 forward declaration 失敗。三者均未進入 XSim／C actor／FFT execution，原失敗收據保留。`004` 五個子程序均 rc0，沒有重跑已通過模型。

三 domain 的 raw reset 仍由原 lifetime guard 判定，新增部分使用 registered reset launch 與 UDP／RF local two-edge release。正常 cold reset 已執行；**新 wrapper 的 warm reset／stopped-clock／fault matrix、aggregate legacy faults／IRQ、新頂層 OOC／mapped INIT／CDC／PNR 尚未驗收**。不能將舊 wrapper 的資格套用到這個組合。

DMA／cache／MMIO／中斷仍為 Host models，SM AXI 為 BFM，沒有 target firmware／BOOT／實板證據。Model clocks 與 file IPC 不證明 physical25ms、連續吞吐、RF timing 或相干性。下一步先整合 fault／IRQ與完整 reset matrix，再進行正式 SoC／BSP／firmware 與新頂層 physical review。

後續 [platform fault fence與PS bank](PLATFORM_FAULT.md) 已以7個完整頂層案例核對 reset／停鐘後的pending HRT失敗與完成prefix保留，另10個guard units；PS-domain IRQ／bank可交給原C actor停止。仍非實體CSR/GIC/DMA/RF_STOP，PS/control reset與protocol fault矩陣、SoC/BSP/physical/continuous目標待完成。
