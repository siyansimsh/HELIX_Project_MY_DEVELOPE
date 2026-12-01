# P3P 有限 replay 的 Host 契約

一個 session 配一份 97,440 B 的 TX grid。設定並讀回 requested／applied N，RX disable 時清掉舊 stamp，在 RX enable 後確認 FIFO 空，再上傳一次。這個模式略過歷史單框 priming。Guard 要求一次 commit，release、start、complete 的低四位符合 N，32-bit DONE32 差值等於 N，且最後 idle、無 fault。結束時關 RX 並核對 N 已恢復為 0。已 commit 的有限 burst 會自行播完。N=0 的 session 沿用單框 Guard，在 P3P 上先查 requested／applied 皆為 0。

每份完整 RX raw 都保存 SHA；Host 在同一個 FIFO head 讀 seq、64-bit tick 和累積 lost，再 POP。只接受連續 seq、遞增 tick、零 lost、N 份完整 grid 及末端無額外 stamp。中途失敗保留已取資料，整批不得作已配對 RD。P3P 的 UDP IQ 缺少 in-band window ID，實板結果為 `ORDERED_CANDIDATE`。補入獨立逐窗身分證據後，才能將候選用於經核對的實體配對。RX controlled buffer 的輸入 ready 固定為 1，壓力下可丟掉整窗；stamp FIFO 的 lost 只計 metadata。參見 [RX buffer RTL](../../fpga/IP_REPO/rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0.v)。

[最終測試](../results/p3p_burst_test_002/RECEIPT.json) SHA-256 `4b1b2c646fae09847d92428c0770b4af77b03c1e55ae364a6562402b32f395c6`。localhost shim 以每窗不同的合成 RX IQ 與事件帳本逐筆比對，3/3、100/100 配對相符，各只有一次上傳。刻意漏 metadata（lost=1）與僅漏 IQ（lost=0）都停在 FAULT_STOPPED。模擬的 IQ queue 能緩存完整 100 窗；實板 32,768-word RX buffer 的排空速度待量測。既有 [單框基本回歸](../results/p3p_burst_basic_002/P3_SESSION_TEST_RECEIPT.json) 通過 14/14。Host binary SHA-256 `b02f922ef851e523a1ff57de66f7e682e2edf8b99db3f3646972041617c8909a`。
