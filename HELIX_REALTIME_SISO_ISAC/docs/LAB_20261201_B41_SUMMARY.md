> git 內的副本。原檔：`results/b41_physical_UbKjA2C5/SUMMARY.md`（results/ 不在 git 裡）。完整逐步紀錄：[LAB_20261201_B41_NOTES.txt](LAB_20261201_B41_NOTES.txt)。文中相對連結以原目錄為準。

# 2026-12-01 ZCU208 B4.1 上板總結（b41_physical_UbKjA2C5）

映像 BOOT_B41.bin `97083f926d833b6ddb7a535c61ee08c5ebc212f0e72654033b8d5da7a0b41f71`（F1 FSBL＋PMUFW、重建 A 的 PL c213540a、B4.1 app ELF a8644781）。依 [docs/LAB_B41_KIT_SUPPLEMENT.md](../../docs/LAB_B41_KIT_SUPPLEMENT.md)（含 K1）操作，每一步都由操作者當次授權。逐步紀錄見同目錄 NOTES.txt。

## 1. 結果

| 段 | 範圍 | 結果 |
|---|---|---|
| 寫卡 | put＋K1（O_DIRECT 讀回 97083f92） | PASS |
| §2 冷開機 | FSBL／F1D、PFS1C 0–12、B41 緩衝區、B41IRQ、NET1、LWE、command task | 全表 PASS |
| §3 B3／B4／B5a／B5b | 18 筆控制讀取 | **18/18 PASS**，四方一致 |
| B61 RX8（範圍外，操作者決定） | split 5、65536 B，一次 | **FAIL**：ACK=16、0 bytes，控制面不受影響 |
| 診斷讀取（範圍外，操作者決定） | stream_manager 5 筆＋PS GPIO 1 筆 | 6/6 wire PASS |
| §4 | restore＋sudo umount | 原卡已還原（867e2b05…，12/12） |

**§2 冷開機重點**：su 從 post_gpio 起為 0x53470101，全程 st／flt／atb=0、first_su4=none、沒有 bank；DAC 為 kit 允許的 `DAC deferred (owner gate)`。B41IRQ 121／122／68 cfg=1、en=1，prio a0／00。NET1 bound 3/0/7f、LWE bound 21/0，PFS1C 12 net_done 乾淨，command task 在 tick 186 啟動。

**§3 控制讀取**：每筆一個 22 B 請求、一個 4 B 回覆（.128:10000 → .1:10000）。result.json、UART Address/Value、LWE v、pcap 小端 payload 四方一致；LWE n 與 IOC tx/rx 1→18 連續；tick 全程 100 Hz。讀值：

- PFS1：ID 0x31534650、version 0x10000、status／faults／nonce lo/hi／masks 0、words 14、startup 0x53470101。
- udp：ip c0a80580、gw c0a805ff、ifg 512、pkt 1024。
- ADC2：state 0xF、status 0x0040DC6F。
- DAC0：state **0xE**、status 0x00C0FC4F。

**鏈路與抓包**：carrier_changes 556 全程不變，errors／dropped 0。tcpdump 96 captured／96 received／0 dropped。學弟的 41900→.128:6002 socket 全程沒有送出封包。

## 2. 新的實板證據

- **NET1／LWE 與 B4.1 的 DMA／IRQ／cache**：首次在實板跑通。IRQ 121／122 level 設定下 IOC 正常觸發，DMA 緩衝區收發內容正確，FreeRTOS tick 持續前進。C17 與阻塞 MMIO 沒有被觸發，仍為 UNKNOWN。
- **C6 DAC owner gate**：DAC0 state=14。依 PG269 的狀態編號，14 是「等待 AXI4-Stream reset 解除」，這個編號沒有在 repo 內查證。與 `DAC deferred (owner gate)`、不武裝（su bit1=0）一致，可作為 C6 的實板佐證；單次讀值，不排除其他原因。
- **SD dirty flag**：19:11 Host 正常卸載後，只經過板子這次開機與斷電，20:06 掛載時又出現 dirty 訊息，支持「板上 app 掛載 SD、斷電前不卸載」的判讀。

## 3. RX8（B61）與診斷

- **B61**：pre／post 都是 status 0、faults 0、startup 0x53470101。enableRX、changeRXsplit 不回覆，符合預期。triggerRX 經 LWE 回 ACK=16，之後 2 s 內 10001 沒有任何資料。板子除了控制回覆與 ARP reply 外沒有送出任何 frame，連對 192.168.5.1 的 ARP 也沒有。依 kit 判 FAIL。
- **診斷 6 筆**：
  - 0xB000A000＝0x80000000：bit31 觸發已寫，**RX fragmenter transfer_completed=0**。
  - +0x04 MSS＝**0**、+0x08 IFG＝**0**：B4.1 沿用原版 rx_driver，從未寫入。
  - +0x0C＝8192：長度已寫。
  - +0x1C＝0x53490000：descriptor mailbox 閒置。
  - GPIO DATA_3＝0x40：ENABLE_RECV=1、HARD_RESET_RX=0。
- **定位**：觸發、長度、RX 致能、soft reset 放開都已生效，descriptor 路徑閒置，但 fragmenter 沒有完成。可排除「fragmenter 已送完、資料在下游遺失」。
- **候選（待 XSim）**：sid1 版 legacy fragmenter 的 MSS／IFG 取自 +0x04／+0x08。mss=0 時 `mss-1`／`mss-2` wrap，MSS 切段不成立，tlast 只在 8192 words 結尾，等於嘗試送出約 64 KB 的單一 frame。若下游 sid1_commit_axis_fifo（預設 DEPTH 4096，實例參數未查）需整包暫存，可能頂住 fragmenter。另一可能是上游沒有資料（ADC→packetizer→CDC、rx_arst_in、s02_fabric_ready），仍未排除。

## 4. 範圍與偏離（皆由操作者決定）

- K1 與 §4 的 `umount` 改為 `sudo umount`：卡由 sudo 掛載，fstab 沒有 /mnt/sd。UART logger 以 `sudo -u lab609 -g dialout` 執行。
- 掛載時出現 FAT dirty 訊息，不做 fsck，由 put 的檢查與 K1 把關。
- B61 RX8 與診斷讀取都在兩份獨立審查與 B4.1 kit 的範圍外。診斷用的單筆讀取工具為新寫：`diag_tool/b41_diag_read.py`，sha256 7437fc37…，固定 6 個位址。這兩項結果只記錄、不升格。
- 沒有做 TX、wd-arm、寫 CSR，也沒有讀 0xB0030204、HPM1 頁、NET1、LWE。

## 5. 下一步建議

1. XSim：stream_manager_sid1 → legacy_s02 → sid1_udp_aggregate。比較 mss/ifg＝0 與非 0 時 fragmenter 是否完成、是否輸出 8×8192 B，並確認原版（P3）stream_manager 的 +0x04／+0x08 是否本來就不用。
2. 若假設成立，改 RX 韌體在 triggerRX 前寫入 MSS／IFG（例如 1024 words 與原版 IFG），另作 B4.2 經審查後再上板。
3. C6（DAC owner gate）與 TX 階段的順序方案，維持原待辦。
