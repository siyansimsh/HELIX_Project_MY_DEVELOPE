# Legacy parser error 觀測、header drop recovery 與 PS/control reset

`platform_protocol_case7..13` 完成7個新的有界完整頂層案例。新增組合沿用原 C／FFT／RXR／MAC 與 protocol engines，接出原來未連接的 parser error ports；正常 header drop 可恢復，可能留下 partial payload 的錯誤則封鎖本次 lifetime。完整 continuous RF video／sensing 目標仍為 ACTIVE。

## RTL 與錯誤分類

`legacy_udp_observed`、`legacy_stream_protocol`、`ps_legacy_protocol_island`、`ps_protocol_fault_island` 是可逐項核對的 port-observation derivations。原有候選、共用 IP 邏輯與單一 MAC core 未修改，也沒有在執行中增加第二套 MAC／owner。`RTL_DERIVATIONS.json` 保存原檔、產物與 diff；將10個 error connections 還原後，原 UDP 組合的文字完全相同。

新組合在 UDP clock 累積10個 sticky diagnostics：

| Bit | 原 error port |
|---|---|
| 0 | Ethernet header early termination |
| 1 | IP header early termination |
| 2 | IP payload early termination |
| 3 | IP invalid header |
| 4 | IP invalid checksum |
| 5 | UDP header early termination |
| 6 | UDP payload early termination |
| 7 | IP TX payload early termination |
| 8 | IP TX ARP failed |
| 9 | UDP TX payload early termination |

Header-only mask `0x03b` 作為診斷，不讓單一壞 header 停掉平台。Payload／TX mask `0x3c4` 會加上 `legacy_faults[31]`，接入原 platform category3，經原 registered fence／PS IRQ／一次性 bank 停止後續 handoff。Diagnostics 只由 configuration INIT 清除。

本輪實際注入 bits3／4／5 的 header errors、bits2／6 的 payload errors。其他5個 error producers 尚未逐一注入；不能將接線存在視為全部故障都已驗收。

`legacy_protocol_errors` 是 UDP-domain diagnostics，**不是已映射的 PS CSR**。原448-bit PS bank 只保存 aggregate first categories 與 owner prefixes，沒有加入詳細 protocol bitmask。Formal SoC 必須另處理 diagnostics 的 CDC／CSR 讀取與 lifetime identity。

## Header recovery 與實際 C 回覆

每個案例在同一次新模型內送入：

1. 正確 Ethernet FCS、錯誤 IPv4 checksum。
2. 正確 FCS／header checksum，但 IPv4 version field 不合法。
3. IP total length24，只提供4-byte UDP header。
4. 格式正常但 Ethernet FCS 被破壞的封包。
5. 有效 PS UDP：`readReg 0x00000006\n`。

前三個封包分別由實際 parser 產生 bit4／3／5，累積值為16→24→56；沒有 PS payload 交付，也沒有 fault IRQ。Bad FCS 另由實際 MAC 通知並丟棄，不混成 parser 或 CB／TB CRC 失敗。

接著的有效 PS payload 實收19 bytes，交給原 legacy C parser，Host device stub 回傳 `0xcafe0006`，再由同一個 MAC 發出4-byte PS reply。7個案例共21個 header-error drops、7個 bad-FCS drops、7個新的有效 ASCII recovery。這些不是 saved response replay；裝置讀取仍是 Host stub。

## 有界停止矩陣

| Case | 故障注入 |
|---|---|
| 7 | PS reset |
| 8 | control reset |
| 9 | PS clock 停止時給 PS reset，再恢復 clock |
| 10 | control clock 停止時給 control reset，再恢復 clock |
| 11 | 實際 UDP payload early termination |
| 12 | 實際 IP payload early termination |
| 13 | 完整 FFT／legacy 正常 prefix 後，實際 UDP payload early termination |

每個案例均由新的 HRC／實際 MAC HRE 讓原 C／HDS／AXM／HWE 建立 pending HRT，完成24-word readback，再接受1個 HRT DMA beat。PS/control reset 的實際 bridge fault 與同步後 category11 已觀測；首次 bank 可能先看到由 reset 傳播而來的 HWE category6，不能將 first categories 當作唯一根因排序。

Payload 錯誤由原 parser 自行產生，沒有 force 內部 fault net。Case11／13 的 diagnostics 為120（header56＋UDP64），case12為60（header56＋IP4）；category3確實進入 PS fault bank。原 C actor 經同次 file IPC 接收 IRQ／bank後呼叫既有 `hds_stop`，不新增 PS MMIO callbacks。C/HCT pending 失敗一次、正常 completed 保留，HWE source 仍保留 fault／pending，不可重用。

Case13的同次正常 prefix 保留完整81份 FFT VHDL、15,360 arithmetic inputs、12,180 selected words、97,440-byte grid 與同次 tap 一致；24個正常 wire/FCS 與 owner `[8,4,12]`。Header recovery 的額外 PS reply 完成後，故障保留 `[8,5,12]`，整次25個 TX frames，pending第9筆 HRT不加成功。其他6個案例各保留一個正常 HRT及一個 recovery PS reply。整批只有Case13執行一個新 FFT grid。

## 已觀測的 partial effects

UDP 與 IP payload 錯誤案例都觀測到 PS stream 接受7 words：有效命令3 words，加 malformed payload4 words，最後一拍帶 error。**封鎖後續使用不代表之前完全沒有 partial effects，也沒有 rollback 證據。**

本 fixture 只將有效 ASCII 命令交給原 C parser；malformed payload只量測 AXIS handshakes，沒有宣稱 real BSP／PS DMA 會正確拒絕它。後續需完成 whole-frame admission／USER／length/error 檢查，以及 SM partial effects 的軟硬體契約。不能因為已收到 platform IRQ 就將 partial payload 當作可執行命令或完整 RF upload。

## Reference SoC context

[唯讀 reference BD audit](../results/platform_protocol_validation_001/REFERENCE_SOC_AUDIT.json) 核對 repository 的 canonical BD，沒有開啟原 P3 DCP，也不是 deployed BOOT 證據。

- SM 已在 `axi_interconnect_7/M03_AXI`，reference base `0x00B000A000`，clock 為 UDP PHY TX clock；不應猜新增 AXM window4 或任意 SM physical base。
- PS HPM1 已接既有25-target interconnect。新 isolated mount 不能直接取代它而丟掉其他 targets。
- `0xB0020000`／64KiB 在這份 reference 的 overlap probe 為0，但仍未 allocation，也不證明 current BOOT map。

下一步應在保留既有 targets／SM 接點的 candidate SoC 中完成正式 control aperture、fault／protocol diagnostics CSR、CDC／IRQ／BSP 契約，並處理 partial-frame admission。新的完整頂層 OOC／mapped INIT／CDC／I/O／PNR與真實 firmware 仍未完成。

## 執行與限制

入口：`scripts/test-platform-fault --mode extra --case 7..13 --root <新的 results root>`，每次選一個case。既有 `--mode case` 仍限定0..6；原 unit／正常模型收據未重跑。

Case11的001在fixture宣告順序 compile失敗，未進XSim；002確實觀測payload error，但被沿用的正常-only assertion提前停止，C timeout為後續等待結果，不能解讀為RTL根因。修正fixture範圍後003通過，原失敗收據與 partial prefix 保留。

本輪沒有 C／A53／IP generation／synthesis、CB／TB CRC、板卡／RF／部署，也沒有改寫 `.lic`、原 P3 DCP或歷史收據。Physical IRQ／GIC、DMA halt／cache／MMIO、CPU abort、長時多grid／25ms、真實camera／RF video與相干感測仍未驗收。

後續 [FRAME_ADMISSION](FRAME_ADMISSION.md) 已在獨立新compositions加入整包驗證：16個units／6個full-top cases，bad PS／SM／RF handshakes0，PS127實收與RF8192逐byte核對。本文的partial payload觀測仍屬前一版實際證據；新候選也不能保證已驗證正常frame在reset時無partial delivery，realBSP ownership／DMA length／physical尚待完成。
