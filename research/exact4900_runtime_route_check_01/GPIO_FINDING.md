# GPIO 初始值停點：已觀察、未歸因

## 已執行

2026-09-09 20:15:35 Asia/Taipei，原config-only run_001在**第一筆readReg**停止：`0xFF0A004C→0xFFFFFFFF`。没有發送initPlatform、enableRX、writeReg、split、RFDC配置或TX/RX命令。原script、OPS、RESULT與trace均保留，沒有移除guard後重試。

Owner接著說「請繼續」，因此另做**唯讀診斷**gpio_readback_001，不續跑配置。20:20:35完成固定16筆readReg，正常／逆序加PL/RFDC末尾讀回，全部正確peer與4-byte reply，重複值一致。沒有寫入、reset、SSB load、trigger或payload。

| 觀察點 | 位址 | 讀回 | 次數 | 可解讀範圍 |
| --- | --- | --- | ---: | --- |
| TX OFDM R0 | B000B000 | 00000000 | 3 | 此時仍未套runtime OFDM配置；不是歷史Campaign漏配置證據 |
| RFDC tiles | B00C00A0 | 00000014 | 3 | 可取得預期tile sentinel，不代表NCO／RF完整通過 |
| GPIO DATA0 | FF0A0040 | 03B02000 | 2 | 與全1不同，上6個保留bits為0，支持並非所有MMIO／UDP回覆一律FFFFFFFF |
| GPIO DATA3 | FF0A004C | FFFFFFFF | 2，加原run1筆 | 未符合預设停用條件；讀回值已重現 |
| GPIO DIRM3 | FF0A02C4 | FFFFFFFF | 2 | 寄存器意義為32bit均設output；與app逐pin設direction相容 |
| GPIO OEN3 | FF0A02C8 | FFFFFFFF | 2 | 寄存器意義為output enable；不是TX資料事件 |
| GPIO DATA3_RO | FF0A006C | FFFFFFFF | 2 | 獨立input資料；不能當成output loopback或FIFO/DAC完成事件 |

現有protocol没有transaction ID，不能做絕對response-origin證明；但隔離socket、無pending舊reply、正確peer/length、不同位址不同值與換序重讀均有原始記錄。沒有觀察到錯包或read timeout。

## 排除與未排除

1. **不是有文件支持的write-only全1回值。** AMD UG1087將[DATA_3](https://docs.amd.com/r/en-US/ug1087-zynq-ultrascale-registers/DATA_3-GPIO-Register)列為RW、reset0；其語意沿用[DATA_0](https://docs.amd.com/r/en-US/ug1087-zynq-ultrascale-registers/DATA_0-GPIO-Register)：讀的是先前DATA／MASK_DATA設定的輸出資料，而非外部pin。Installed gpiops_v3_10/src/xgpiops_hw.h:51同樣標示RW。實際silicon、access path、active-image對應仍應以本案證據釐清，不能只用文件倒推實體RF。
2. **沒有找到地址截斷證據。** Archived cmd_parser.c使用`strtoull(...,0)`解析`l`，保存u64；golden app ELF的readReg在0x1d8c載入x0後呼叫Xil_In32，回值w0再傳sendUDPcmd。未發現這段有PS位址白名單拒絕或固定FFFFFFFF回覆。反組譯與來源原件hash在[offline audit](gpio_offline_audit/AUDIT.json)。這是archived binary證據，不是active SD byte attestation。
3. **DIRM/OEN全1不單獨是錯誤。** Archived config_gpio依序對78..172號pin設定direction與output enable，故bank3的DIRM/OEN全1和該程序相容；不能因為四個word相同就宣稱GPIO全壞。
4. **但DATA3全1來源仍未閉合。** config_gpio沒有寫明先將DATA3清零。選取的archived generated PS-PL reset sequence操作的是bank5 DATA5/EMIO95，不是bank3低7bits；尚未找到足以解釋本次DATA3全1的完整boot寫入序列。這個局部查核不能宣稱整個boot完全沒有其他GPIO writer。

## 必須更正的檢查前提

`runtime_check.py`要求**初始化前**low7bits全0，是本次新增的保守safety precondition，**不是已證實的golden application-ready契約**。本次STOP不能被算成HELIX配置功能FAIL，更不能當成高RF頻段歷史no-data根因。

若目前DATA3值確實代表golden pin latch，原API從FFFFFFFF出發的靜態bit作用如下（**僅source推導，未在板端執行**）：

| 階段 | Source推導DATA3 | low7bits | 含義 |
| --- | --- | --- | --- |
| 已觀察初值 | FFFFFFFF | 7F | 尚未執行Host初始化 |
| initPlatform後 | FFFFFFF8 | 78 | 清LBM_START與TX/RX reset，沒有清RX_ENABLE、LBM load/loop/reset |
| 再enableRX0後 | FFFFFFB8 | 38 | mask47的reset/start/RX-enable均0；LBM load/loop/reset三bits仍1 |

因此不應假装原API保證清掉全部low7bits，也不能把guard改寬就稱所有控制狀態乾淨。即使後續有mask47讀回PASS，bits3/4/5仍須另處理與解讀；不得為了清它們偷偷呼叫會start LBM的loadSSB或直接整bank寫0。

## 下一個最高資訊量的單一驗證（未執行）

針對這份已固定初始fixture，**只做既有`enableRX0 → initPlatform → enableRX0`與每階段DATA3/DIRM3/OEN3讀回**：第一個disable先抑制RX，initPlatform抑制LBM並脈衝reset，最後disable重申RX-off。不上新BOOT、不寫raw GPIO、不寫RFDC／route、不載SSB／payload、不trigger。它能分開「初始狀態尚未整理」和「既有API對GPIO沒有預期效果」；兩者現在均未確診。

這會改runtime/reset，而且原先的初始guard已失敗，故**需要針對此新停點明確批准後才執行**，不是自動續跑run_001。預期每階段依source計算，任何transport失敗或非預期bit改變就停，沒有補寫／retry。完成這一步也不自動授權RF或恢復完整Campaign。

另一個後續TX觀測候選是既有`prog_empty→EMIO`回授，但本次DATA3_RO全1尚不能定義它的有效bit、threshold或觀測窗口，不能冒稱DAC已送完。RX7.2x仍共用SSB／packet_sync路徑，既有BW_LOW sparse-valid與TX demux候選機制繼續維持open。
