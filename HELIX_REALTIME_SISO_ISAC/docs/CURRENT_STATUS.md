# HELIX 目前狀態

更新：2026-11-13T22:54:40.128029+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `894e5f53d72290b31765ed7a1276f048d2d6edd3`。
Checkpoint：`20261113T225440_7b4bf8b4`；source pins：513。

Exact4.900GHz/30kHz continuous SISO ISAC：P3唯讀盤點與精簡Resume完成；接續共享RX routing／firmware整合，實板RF與相干驗收未完成

## 已完成的驗收門檻

- P3唯讀盤點完成：TX7,292筆前後相同、36,430 boundary pins、889 MAC C-pin clocks；2個原MAC aliases仍未直接對上。
- 原RX MAC/IP/UDP→HRE/HCT/C/AXM/target→TX完整離線控制鏈：21建構frames，8reply／13reject；不是NIC／RF實收。
- FCG1／原FFT／RXR1／MAC已完成XSim、OOC與scoped review；不授予整板timing、25ms或相干資格。
- Host084 565/565 PASS，含9項checkpoint檢查；CURRENT_STATUS受SHA／原子世代／recover-docs保護，完整歷史保留。

## 前五個 blockers

1. 共享RX router尚未實作；須保留RF10001／ARP／legacy，驗證控制佇列滿載、回壓與fault時整包行為。
2. 實際DMA／firmware／BSP／MMIO base、actual length、cache／IRQ／buffer ownership及peer endpoint尚未綁定。
3. MAC TX READY／RX LAST原aliases待保存TSV與source/.gen追查；新overlay的reset／CDC／整板PNR尚未完成。
4. Production 12TB／25ms、取消與RF_STOP資格未完成；既有Host fixture回覆105～939ms，不能當deadline PASS。
5. 目前BOOT/session UNKNOWN；continuous RF video／visualization／相干fan RD未驗收，實板／RF操作仍須當次授權。

## 下一個安全動作

先從已保存P3 TSV／pinned source／.gen追查MAC TX READY及RX LAST兩個aliases，接續共享RX router候選與整包／回壓／queue-full離線驗證，再補DMA/firmware/MMIO binding。P3額度剩餘0，不重開DCP；實板／部署／RF須當次授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261113T225440_7b4bf8b4/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
