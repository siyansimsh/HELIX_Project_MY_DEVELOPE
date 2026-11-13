# FCG1／完整 FFT → RXR1 → MAC 同次離線整合

完整接合的 XSim 六個情境與獨立 bytes／identity／checksum／FCS 分析通過。`configured_mac_001` 是新合成輸入的同次完整 FFT 與原 MAC simulation；沒有 RF、板卡、部署、NIC 變更或新 CB/TB CRC。整體 continuous SISO ISAC 目標仍 ACTIVE。

## 已驗證的完整路徑

新增隔離的 `rx72_mac_path_candidate.sv` 與 `rx72_configured_mac_candidate.sv`。前者保留原 `rx72_full_path_candidate` 的 VHDL FFT wrapper、AXI aliases 與 tap block，2,822 UTF-8 bytes 逐 byte 相同；後者沿用 FCG1 配置讀回／SEAL／reset release。tap 接到既有 `rxr1_mac_path_candidate`，再接原 `eth_mac_10g_fifo` 的完整 Ethernet input 與實際 XGMII output。未修改共享 RTL、P3 TX 修補或舊 full/configured tops。

實際執行原 81 份 VHDL、既有 generated vendor FIFO 與 AXI Clock Converter simulation wrappers、RXR1/RXS1、producer/frame CDC、UDP/IP/Ethernet、owner queue/deadlines 及原 64-bit MAC。沒有產生新 IP。control 100MHz、RF model 245.76MHz、UDP/MAC model 156.25MHz；MAC logic/TX/RX 同 clock，沒有模擬 PHY/PCS/PMA 或實際 ARP protocol。

測試固定非預設 TEST-NET tuple：source MAC `02:aa:bb:cc:dd:01`、destination `02:aa:bb:cc:dd:02`、IPv4 `192.0.2.10` → `198.51.100.20`、UDP source/destination port 10011。逐份檢查 Ethernet endpoint、IPv4 checksum 與 UDP pseudo-header checksum。這證明參數傳遞，實際 fronthaul endpoint 尚未選定。

## 同次資料與完成邊界

- 兩個 healthy windows 各有 15,360 admitted input beats、12,180 FFT/tap words、97,440 raw bytes與12份 RXM1 packets。quiet data reset 保留 sealed profile；bank 身分為 epoch1/sequence1、epoch2/sequence1。逆序送入 Host assembler 後，raw 仍與同次 tap 逐 byte 相同；也與先前封存的兩份 synthetic FFT vectors 完全相同。歷史結果不被升級為新 RF 證據。
- 24份 RX frames 與25份正常 constructed legacy frames 合計49份實際 wire frames，owner order、全 bytes 與 Ethernet FCS 一致。owner queue peak3/4；default64的完整排空時限未由此測試取得資格。
- fixture 在原 MAC input 前暫緩 final RX LAST admission，不 force MAC/FIFO internals。兩個 window 的 serializer completed 為12/24時，MAC completed 僅10/22且無bank；只有各自第12/24個 RX XGMII TERM 後 STOP bank 才回12/24。最後 RX input LAST → TERM 分別979/955個 model cycles，不能當RF airtime或Host wall time。
- 第三個 reservation 綁 epoch2/sequence2。same-value post-SEAL write 回 SLVERR，config fault16，在1,018個 selected words後中止；無partial packet。新trace直接匯出 `last_aborted_epoch=2`／sequence2，fault snapshot 的current epoch為3。這不補寫舊trace未匯出的aborted-epoch證據。
- RX-only configuration fault之後，第25份正常legacy frame仍完成；隨後第26份legacy的bad TUSER被原MAC丟棄。good49／bad1／overflow0／wire49分開；RX completed24／legacy completed25保留，MAC fault0x12，cookie10 FATAL bank的word27為0x00120000。雙來源fence，無自動heal/rearm。

六個XSim情境為SEAL、兩個healthy windows、partial abort、RX fault後legacy、actual bad-drop prefix。新輸入總33,162 beats，實際FFT/tap總25,378 words。完整Host／localhost regression066為463/463 PASS（含11項新證據／破壞檢查）；065的462/462亦保留。

## 收據與相容性

`results/configured_mac_001/CONFIGURED_MAC_RECEIPT.json` 保存實際tool inputs、source archive、commands、matching process/terminal與trace pins，`CONFIGURED_MAC_QA.json` 保存49份wire products、banks與raw identity。沒有重跑完成的MAC simulation。

收尾review修正新入口對舊saved-idle分析的oracle filename選擇：改於publication時依已解析scope決定。`configured_mac_compat_idle_001` 用原保留trace驗證兩個idle fault分析，0新simulation／0新輸入／0新RF。執行MAC時的入口與後續相容性改動分開封存於 `ENTRY_COMPATIBILITY_CHANGE_001.json`；DUT／fixture compile inputs未變。第一輪427sources／581terminal的audit001與Host065保留；最終audit002綁Host066、427sources／582terminal／6個新matching owned waits，owned0。

## 是否需要上板

需要。這次補齊同次離線整合，仍未驗證實際RFSoC clocks/reset、10GbE link／MTU、physical SDK/base map、sample供料連續性與RF時間／相位。原native binary、12TB／25ms gates保持，continuous RF video與實體手機／fan RD尚未完成。後續[完整MAC OOC／scoped review](FULL_MAC_XGMII_SYNTHESIS.md)已補上新XGMII wrapper的mapping；model clocks仍不授予physical／routed資格。

可審查的階段方案在 `results/configured_mac_validation_001/BOARD_VALIDATION_PLAN_001.json`：

1. 在具所需SD-FEC授權的context唯讀同一pinned P3 routed DCP，取得實際clock/reset/FFT/legacy/MAC/TX邊界。既有query受`sd_fec@2018.04`擋在open_checkpoint，`BLOCKED_IP_LICENSE_BEFORE_QUERY`；reference Tcl與較舊embedded HWH不替代netlist。
2. 完成保留P3 TX修補的physical整合／AXI windows／SDK、immutable endpoint與MTU、clock/reset／CDC constraints及full synthesis/PNR/routed timing。RXM1最大UDP payload8320B需IPv4 MTU8348；實際介面尚未配置。
3. 候選與操作方案可審查後，取得當次明確授權，先做不發RF的板卡clock/reset/register/transport驗證。
4. 另以明確時長、TX/RX分母與stop/recovery契約授權新的bounded conducted RF，再接persistent native、實體手機live video與RF tick/phase-qualified fan RD。此文件未設定RF budget，也不授予部署或發射權限。

恢復讀 [HANDOFF_CURRENT.md](HANDOFF_CURRENT.md)，證據pins見 [EXPERIMENT_INDEX.md](EXPERIMENT_INDEX.md)。後續已完成新增完整composition的OOC／scoped review，下一步準備MAC native-clock TERM/error CDC與physical SDK契約；P3實際邊界仍待可用license context，不能直接進入RF。
