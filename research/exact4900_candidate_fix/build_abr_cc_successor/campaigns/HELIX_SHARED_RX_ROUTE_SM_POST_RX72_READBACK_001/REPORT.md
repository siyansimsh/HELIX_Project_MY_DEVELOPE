# Shared RX route / Stream Manager readback

**CONFIGURATION_MATCH_DATAFLOW_UNKNOWN**。操作者確認 2026-10-15 16:07 純 RX7.2x cleanup 後未重新上電、切 split、初始化或改設定，且板卡仍由其獨占。此為同一 successor session 的 cleanup 後快照；觀察區間：2026-10-15T16:24:33.033766+08:00 至 2026-10-15T16:24:33.075055+08:00。

板端命令：readReg send attempts **13**，成功送出 **13**，有效 4-byte 回覆 **13**；TX **0**、triggerTX/triggerRX **0/0**、configuration writes **0**、retry **0**。

唯一 actual／expected／語義限制表：[READBACK.tsv](READBACK.tsv)。依封存 `HELIX_SHARED_RX_ROUTE_SM_READBACK_001/read_once.py` 的 13 地址、mask、expected 與 ASCII `readReg` 格式；封存 BD／recipe／RX firmware/header／ELF 5 個來源 SHA 已於本次讀取前相符。

13 項中可定義 expected 的配置／大小欄位均相符；這只關閉可見配置差異，沒有證明內部資料流動。

Stream control raw=`0x80000001`；bit31 RX trigger latch=1、bit30 TX trigger latch=0、bit1 RX completed=0、bit0 TX completed=1。completion 僅記 **OBSERVED**，cleanup 後不能歸屬前一筆 RX7.2x 交易。

RX switch 讀回的是 **configuration/shadow bank**，不是 CDC 後 active selector、M08/M09 的 TVALID/TREADY 或 accepted beats。Stream RX size 是設定字數，不是已接收字數。此次結果不能證明 RFDC 初始化、同步、OFDM、FIFO 或共享 export 正常；power-on 後恢復與 M08/M09 故障仍是未驗證候選，shared no-data 根因維持 **UNKNOWN**。

未呼叫 initPlatform／一般 preflight／初始化 constructor；未載入 waveform、切 split、enableRX、reset、reboot、writeReg 或發 RF。client 與共享鎖已關閉／釋放；本輪停止。
