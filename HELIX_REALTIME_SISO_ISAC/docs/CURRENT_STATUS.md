# HELIX 目前狀態

更新：2026-11-23T00:44:50.890447+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `c0757a414adbcf488e70dd2d79326e6946f0cfbd`。
Checkpoint：`20261123T004450_43ba8020`；source pins：1011。

同一整合 routed 20656f34… 保有 117 子件與 027 兩格。已量五個暖停止起點、44 個 RAM 寫入使能及兩個發布位元。一般故障可在 DAC 封鎖前再出現兩個 RF 緣。

## 已完成的驗收門檻

- 獨立版 975 完整繞線，43,891 條網路，setup／hold／pulse 違例為 0，最差 setup／hold +0.009／+0.010 ns。
- SD-FEC checkout 與 P3 唯讀查詢已成功。已核對 TX／RX、config clock/reset 及部分 MAC 接點。
- A53 v8、AXM v1.1 與 NET1 已部分連結，已核對四個 HPM1 位址區間、IRQ 136、ATB／EMIO 與五份控制 RTL。
- 027 的 16／16 步完成，原生 UDP 與八份 FFT 從保存的 ADC 刺激回收兩格各 97,440 B、24 個 RXR datagram、29 個 FCS 及 247,552 個 DAC words。同批 Host 驗得 6／6 CB、2／2 TB CRC，JPEG 影格 1、11 逐 byte 相同。
- 191 版載入 117 個子 DCP，其餘 116 個 SHA 相同。UDP 64 資料 max 最差 +18.494 ns，兩字 skew 0.791／0.630 ns，分別低於 3 個目的時脈週期的 19.200 ns 預算。
- 原生 RX 緩衝 XSim 交付 66,216 words，實際寫入 65,652、輸出 65,620，重置清除 32。DAC reset 的 108 個接點已分類，停鐘測試中復鐘後新增握手與完成均為 0。
- 同源 027 兩格、6／6 CB、2／2 TB CRC、兩張 JPEG 與 247,552 個連續 DAC words。共享 CTRL、raw UDP、一般故障三組 60／72／36 案均無本地停止後新寫入或發布；另 12 案兩 bank 殘值保持不可見。
- 同一批數位聯測回收的兩格已各驗 580 個 DMRS 頻率響應。先前合成的兩個 Range–Doppler 視窗峰值吻合，保存的 P3 一張、R0 兩張影格可在 Chrome 顯示。

## 前五個 blockers

1. 20656f34… 餘 16 setup／10 recovery，WNS／TNS −2.052／−28.177 ns。九個跨時脈控制、BRAM 20 四腳、RXR 兩腳與 TXbuildGrid 一腳仍負。HPM1／SID1／PFS／manager recovery 為 5／2／2／1，CDC critical 20。012 routed38 保留供回退。
2. A53 config_009 仍缺實際租約和 25 ms 實測。HPM1 黏滯暖重置 post-opt 已移除 CDC-7，前版兩個啟動 CLR 仍 −0.112／−0.260 ns。
3. P3 保存資料已核對 MAC 時脈與三組相關 net sets。兩個原 MAC 握手 scalar 等價、當前 BOOT、BD↔P3 完整等價仍待證。DCP 開檔額度 0。
4. 同批數位聯測的 Host CRC、兩張 JPEG 與每格 580 個 DMRS 頻率響應已驗。實際 ADC 取樣時間、跨格相位、距離校準、連續影像與風扇 RD 尚待實體量測。
5. 上板、部署、接線及新 RF 須當次授權。現有 BOOT／實板時脈、A53 IRQ／FPD 界線仍無新實體量測。

## 下一個安全動作

先驗 PFS 許可仍有效時 mailbox 獨立 error／cancel 與在途 grant 的順序。以實際 AXI／XPM、bank 身分、首級雙角和發布 R／RAM 使能取樣時距回填。出現本地 veto 後錯誤發布即修正第一個裁決邊緣；通過後再評估兩個 TX 首級各自的資料上限。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261123T004450_43ba8020/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
