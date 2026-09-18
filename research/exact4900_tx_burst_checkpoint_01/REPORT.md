# TX burst checkpoint：控制面可回應，RF觀測缺少設備

2026-09-09 19:48 Asia/Taipei。Owner表示板子已上電、application ready、既有4.9GHz conducted接線未改；另明確回覆目前沒有外部頻譜儀／適用示波器／獨立接收機。

## 已完成與停點

**完成18筆固定readReg、18筆有效回覆，兩輪值一致；沒有發送RF payload或改動radio configuration。** 原計畫的實際4.900GHz TX burst頻帶／包絡／功率觀測因沒有量測端而尚未執行。沒有把「重跑一次timeout」替代這項觀測，也沒有切carrier、BW或接線。

| 實際唯讀檢查 | 結果 |
| --- | --- |
| 本機enp2s0 |UP、LOWER_UP，192.168.5.1/24|
| 到192.168.5.128的route |enp2s0，source192.168.5.1|
| 本機UDP10000/10001/10002占用 |檢查時無listener；probe沒有使用reuse-port|
| Control UDP |固定Host192.168.5.1:10000→board192.168.5.128:10000，每次只一筆未完成request|
| request/reply |18/18；每筆回覆來源正確、長度4bytes、little-endian|
| Radio寫入／initPlatform／reset／enable／SSBload／arm／TXpayload |0|
| BOOT、production及4份既有tracked修改 |被pin內容前後相同|

普通readReg仍經過板上control command／reply DMA及UART print，不能說CPU完全沒有任何活動；此處「唯讀」意指只讀設定，不觸發radio reset/配置/發射。沒有開啟使用者正在使用的UART或JTAG。

## 設定讀回

以下每個地址各讀兩次，結果均0。這是**配置前cold-state snapshot**，不是Campaign設定驗證PASS。

| Register | Address | read1/read2 |
| --- | --- | --- |
|TX OFDM R0/R1|0xB000B000 /0xB000B004|0/0，各自穩定|
|TX IFS/BW|0xB000C000 /0xB000C004|0/0，各自穩定|
|RX filter BW|0xB0005000|0/0|
|RX SSB delay/BW-slot|0xB0009000 /0xB0009004|0/0，各自穩定|
|RX OFDM R0/R1|0xB0007000 /0xB0007004|0/0，各自穩定|

這組值與AXI-Lite reset defaults相容，表明目前所讀bank尚未呈現先前Campaign配置；不能從application ready推定已套exact4900/BW_LOW/SCS30/n_re145。也不能把目前全0回写成歷史timeout根因：corrected RETEST_01曾實際讀回BW=1、delay10447和正確OFDM配置。[歷史manifest](../../results/operator_campaigns/exact4900_campaign_a_retest_01/manifest.json)

同樣，這些全0回覆本身不證明所有address decode或整個radio正常；它們證明這次控制交換完成且觀測值穩定。RFDC NCO、clock、enable GPIO、stream完成狀態、switch routing、PSS／packet_sync/grid皆未在本輪讀取，不由其他欄位猜測。

## 為什麼沒有用一般HELIX連線測試

[lib/helix.cpp](../../lib/helix.cpp)的建構流程會呼叫init_platform；[cmd_parser.c:46](../../arm_baremetal_app/cmd_parser.c#L46)的initPlatform會先停止LBM並pulse TX/RX hard reset，之後才回版本。因此不能稱為唯讀version query。本輪直接採用[cmd_manager.cpp](../../lib/cmd_manager.cpp)的既有readReg wire格式，未建立HELIX高階物件。

`readReg 0xB000B000  \n`是21bytes，response固定4bytes。Control reply port在[udp_stack_64b_top.v:393](../../fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_top.v#L393)固定10000，因此不使用任意ephemeral host port。協定沒有transaction ID：一筆未完成時不送下一筆；錯peer、錯長度或500ms timeout就停止、不自動重試。兩輪是明確安排的重複讀回，不是失敗重試。

所選九個地址均來自既有Campaign的設定readback範圍，與current Tcl address map相符。TX OFDM、TX upsample、FILTER、SSB及RX OFDM的AXI-Lite讀路徑是普通slv_reg mux，不是clear-on-read事件頁。未讀尚未閉合archived-golden對應的switch MMIO，亦未讀reject-build才新增的observability registers。

## 缺少儀器後的下一步建議，未執行

本次被批准的「外部觀察實際RF burst」缺少必要量測端，不能宣稱已完成。沒有儀器不表示整個專案停止，但替代驗證需明確改目的。

可改為**不送RF payload的runtime配置與TX/RX路由讀回核對**：維持exact4900/BW_LOW/TX7.2x→RX7.2x，使用既有配置值，查明Host要求、firmware選路請求和實際可讀switch配置是否相符；先從archived golden HWH確認路由register地址／語義。這不是已量到DAC／RF packet，也不驗證LPF、功率或ADC waveform。

這個替代項目會變更板端runtime狀態，不是本輪read-only snapshot；在owner同意替代目的與固定邊界前，本輪停在18筆讀回後。不沿用舊Campaign批准而自行啟動另一輪TX，不把candidate10392或RTL修正悄悄部署。SSB load的已知假成功／cleanup問題仍須保留，不能直接用會載入SSB及啟動LBM的整套setup冒充無發射preflight。

## 產物與重現紀錄

- [CONTEXT.json](CONTEXT.json)：source/BOOT pins、owner陳述、18筆上限與禁止命令。
- [RESULT.json](RESULT.json)：每筆值、穩定性、錯誤及前後pins。
- [read_transactions.jsonl](read_transactions.jsonl)：每次request發送前記錄及所有reply raw bytes。
- [network.trace](network.trace)：strace完整network syscalls，僅18筆readReg；無RF data socket。
- [read_only_checkpoint.py](read_only_checkpoint.py)：固定9地址白名單、無任意命令入口；不覆寫既有JSON結果。

已執行一次offline wire-format／whitelist檢查，沒有socket；之後只啟動一次live read-only process751624，exit0。命令如下；不可重新使用本輸出目錄覆寫trace：

```text
python3 -B research/exact4900_tx_burst_checkpoint_01/read_only_checkpoint.py
strace -f -e trace=network -s 256 -xx -o research/exact4900_tx_burst_checkpoint_01/network.trace python3 -B research/exact4900_tx_burst_checkpoint_01/read_only_checkpoint.py --execute-read-only
```

前置`ip`和`lsusb`在預設sandbox分別因netlink/libusb權限失敗，之後唯讀權限提升成功；不是板卡故障。USB列到FT4232H UART等裝置，未辨識出量測儀器；「沒有儀器」以owner明確回覆為主要證據，不以USB列舉排除Ethernet儀器。

Owner截圖SHA256：`ebebedc97a4b2cbb6f3ea29b4cca7ae199cb039d0d0c9075c011bb2d702dbfbe`。其中ADC20/DAC00 boot status與SD初始化畫面是開機時的片段，不是本輪runtime RF／頻率／完整BOOT身分量測。
