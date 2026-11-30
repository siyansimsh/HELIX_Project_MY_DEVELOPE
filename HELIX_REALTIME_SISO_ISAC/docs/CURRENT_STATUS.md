# HELIX 目前狀態

更新：2026-12-01T04:07:20.098873+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `5f788f8ff0eb1b20e8d7b0f643ad2a47eca33303`。
Checkpoint：`20261201T040720_6e92c3ea`；source pins：1037。

同一整合 routed 20656f34… 保有 117 子件與 027 兩格。已量五個暖停止起點、44 個 RAM 寫入使能及兩個發布位元。一般故障可在 DAC 封鎖前再出現兩個 RF 緣。

## 已完成的驗收門檻

- SD-FEC checkout 與 P3 唯讀查詢已成功。已核對 TX／RX、config clock/reset 及部分 MAC 接點。
- A53 v8、AXM v1.1 與 NET1 已部分連結，已核對四個 HPM1 位址區間、IRQ 136、ATB／EMIO 與五份控制 RTL。
- 027 的 16／16 步完成，原生 UDP 與八份 FFT 從保存的 ADC 刺激回收兩格各 97,440 B、24 個 RXR datagram、29 個 FCS 及 247,552 個 DAC words。同批 Host 驗得 6／6 CB、2／2 TB CRC，JPEG 影格 1、11 逐 byte 相同。
- 191 版載入 117 個子 DCP，其餘 116 個 SHA 相同。UDP 64 資料 max 最差 +18.494 ns，兩字 skew 0.791／0.630 ns，分別低於 3 個目的時脈週期的 19.200 ns 預算。
- rtl_rebuild_004：只換 HPM1 子 DCP（原版對照件與 Codex IP run 同為 147 LUT／573 FF），incremental 參考 20656f34，Cells／Nets 重用 99.99％；280,153 條 net 全繞通、六項 DRC 0、WNS +0.001 ns、違例 0。
- rtl_rebuild_004 readback：10 張固定表的終點、時脈與 requirement 和 20656f34 相同，最差 slack 相同或更好；BRAM66 與 ADC valid 21 PIP 相同；692 列 bank 紀錄身分相同；UDP skew 0.765／0.630 ns 相同。
- mailbox／PFS 順序 XSim：campaign001、bounded001、regress_init0_001 與以 rtl_rebuild_004 實測飛行重跑的 rebuild004_001 各 816 案全部通過；本地 veto 後無 RAM 寫入或發布。
- 重建 A（c213540a）升格：子件綜合 2,941／594 FF；網表常數 W-a 12,500,003.85 週期；回歸 7 項逐行相同；impl WNS +0.003、違例 0；veto 3,912 ps；CDC 只剩第 7 列；readback、watchdog_windows 相同。

## 前五個 blockers

1. CDC Critical 只剩第 7 列（現行參考 A）。重建 B 的候選 B002 已以 RTL（legacy_slot_recv 改在 UDP clk 暫存一拍）消除：B 的 packetizer 同步器 D 唯一 driver 為該 FF，CDC-3 Info，套三份 signoff waiver 後 Critical A1→B0；row7 差動 XSim、32 相位、027 兩格回歸皆 PASS。B002 未升格，A 仍保留第 …（詳見 checkpoint）
2. Stage 0b 上板未通過 B3（2026-11-30）。2026-12-01：B4 撤回（DMA 緩衝區覆蓋程式碼）；B4.1（97083f92）改用專用 DMA 緩衝區、cache 維護、共用 FreeRTOS GIC、121/122 level-high、錯誤 fail-stop，經獨立複審有條件可上板，待使用者安排上板並當次授權。B4.1 只做控制讀取；DAC 仍被 owner gate 擋（watchdog 不武裝）。Sta…（詳見 checkpoint）
3. TIMING-7（rxoutclk／txoutclk 無共同節點）在現行參考 A 仍在。候選 B002 以 set_clock_groups（rx｜tx＋txoutclkpcs）、兩條 12-bit gray bus skew、43 個同步 FF 的 ASYNC_REG 處理，TIMING-7／TIMING-18 皆 2→0；新增 PDRC-190×2、TIMING-28×3 方法學警示待處置。B002 未升格。
4. 沒有可開機的 v8 韌體：現有的只是 AArch64 部分連結物件（ld -r），缺平台 bring-up 層、config_009 租約實作與 25 ms 實測，以及和 final.dcp 對應的 XSA／BSP／BOOT；韌體原始碼大多不在 git（FIRMWARE_GAP_AUDIT_001.md）。P3 MAC 握手、BOOT 與 BD↔P3 完整等價仍待證。
5. 重建 A 的 bitstream B 已上板（2026-11-30），但只有 B2／B2d／B2d2 v2／B3 診斷映像的觀察；沒有 RX／TX 資料面證據。上板、部署、接線及新 RF 仍須當次授權。

## 下一個安全動作

等待使用者安排 B4.1 上板（依 LAB_B41_KIT_SUPPLEMENT.md 含 K1）；重建 C 以 B002 為起點

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261201T040720_6e92c3ea/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
