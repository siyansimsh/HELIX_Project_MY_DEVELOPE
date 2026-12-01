# HELIX 目前狀態

更新：2026-12-01T20:12:58.290813+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `809246b9da4bcc3ad72ced0e1574eff7e193c22e`。
Checkpoint：`20261201T201258_e97df285`；source pins：1037。

同一整合 routed 20656f34… 保有 117 子件與 027 兩格。已量五個暖停止起點、44 個 RAM 寫入使能及兩個發布位元。一般故障可在 DAC 封鎖前再出現兩個 RF 緣。

## 已完成的驗收門檻

- SD-FEC checkout 與 P3 唯讀查詢已成功。已核對 TX／RX、config clock/reset 及部分 MAC 接點。
- A53 v8、AXM v1.1 與 NET1 已部分連結，已核對四個 HPM1 位址區間、IRQ 136、ATB／EMIO 與五份控制 RTL。
- 027 的 16／16 步完成，原生 UDP 與八份 FFT 從保存的 ADC 刺激回收兩格各 97,440 B、24 個 RXR datagram、29 個 FCS 及 247,552 個 DAC words。同批 Host 驗得 6／6 CB、2／2 TB CRC，JPEG 影格 1、11 逐 byte 相同。
- 191 版載入 117 個子 DCP，其餘 116 個 SHA 相同。UDP 64 資料 max 最差 +18.494 ns，兩字 skew 0.791／0.630 ns，分別低於 3 個目的時脈週期的 19.200 ns 預算。
- rtl_rebuild_004：只換 HPM1 子 DCP（原版對照件與 Codex IP run 同為 147 LUT／573 FF），incremental 參考 20656f34，Cells／Nets 重用 99.99％；280,153 條 net 全繞通、六項 DRC 0、WNS +0.001 ns、違例 0。 rtl_rebuild_004 readback：10 張固定表的終點、時脈與 requirement 和 20656…（詳見 checkpoint）
- mailbox／PFS 順序 XSim：campaign001、bounded001、regress_init0_001 與以 rtl_rebuild_004 實測飛行重跑的 rebuild004_001 各 816 案全部通過；本地 veto 後無 RAM 寫入或發布。
- 重建 A（c213540a）升格：子件綜合 2,941／594 FF；網表常數 W-a 12,500,003.85 週期；回歸 7 項逐行相同；impl WNS +0.003、違例 0；veto 3,912 ps；CDC 只剩第 7 列；readback、watchdog_windows 相同。
- B4.1 實板（2026-12-01，b41_physical_UbKjA2C5）：寫卡 K1 O_DIRECT 讀回 97083f92；冷開機 su 0x53470101、st/flt/atb=0、B41IRQ 121/122 cfg=1、NET1 3/0/7f、LWE 21/0；B3／B4／B5a／B5b 18/18 控制讀取 PASS，四方一致，LWE n／IOC 1→18 連續，tick 100 Hz，carrier_chang…（詳見 checkpoint）

## 前五個 blockers

1. CDC Critical 只剩第 7 列（現行參考 A）。重建 B 的候選 B002 已以 RTL（legacy_slot_recv 改在 UDP clk 暫存一拍）消除：B 的 packetizer 同步器 D 唯一 driver 為該 FF，CDC-3 Info，套三份 signoff waiver 後 Critical A1→B0；row7 差動 XSim、32 相位、027 兩格回歸皆 PASS。B002 未升格，A 仍保留第 …（詳見 checkpoint）
2. Stage 0b：B4.1（97083f92）控制路徑實板 PASS（2026-12-01，18/18）。資料面未通：kit B61 RX8（範圍外、操作者決定）ACK=16 但 0 bytes，stream_manager_sid1 RX fragmenter 未完成（transfer_completed=0），legacy MSS／IFG＝0 為候選原因，上游有無資料仍 UNKNOWN，待 XSim。DAC 仍被 owner gat…（詳見 checkpoint）
3. TIMING-7（rxoutclk／txoutclk 無共同節點）在現行參考 A 仍在。候選 B002 以 set_clock_groups（rx｜tx＋txoutclkpcs）、兩條 12-bit gray bus skew、43 個同步 FF 的 ASYNC_REG 處理，TIMING-7／TIMING-18 皆 2→0；新增 PDRC-190×2、TIMING-28×3 方法學警示待處置。B002 未升格。
4. 沒有可開機的 v8 韌體：現有的只是 AArch64 部分連結物件（ld -r），缺平台 bring-up 層、config_009 租約實作與 25 ms 實測，以及和 final.dcp 對應的 XSA／BSP／BOOT；韌體原始碼大多不在 git（FIRMWARE_GAP_AUDIT_001.md）。P3 MAC 握手、BOOT 與 BD↔P3 完整等價仍待證。
5. 重建 A 的 bitstream B 已上板（11/30 診斷映像；12/01 B4.1 控制讀取 18/18 PASS）。RX8 資料面 0 bytes（見 Stage 0b），沒有 TX 資料面證據。上板、部署、接線及新 RF 仍須當次授權。

## 下一個安全動作

等待使用者安排 B4.1 上板（依 LAB_B41_KIT_SUPPLEMENT.md 含 K1）；重建 C 以 B002 為起點

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261201T201258_e97df285/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
