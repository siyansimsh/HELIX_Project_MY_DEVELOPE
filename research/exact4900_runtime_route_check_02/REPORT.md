# exact 4.900 GHz／BW_LOW 配置與TX/RX路由讀回（B8 lifecycle）

2026-09-09 20:48:00 Asia/Taipei。Owner批准回到先前尚未完成的configuration／route checkpoint，並要求以前一輪實測`DATA3=0xFFFFFFB8`制定精確條件。本目錄是新lifecycle的隔離證據；沒有改寫已封存的route_check_01或gpio_reset_check_01。

## 結論

**PASS_CONFIG_ROUTE_READBACK_ONLY。** 513個固定operation全部完成：59個actual Host source配置命令、451筆readReg與3個本機48-bit NCO組字檢查；510個控制面send、451個4-byte reply。沒有timeout、錯peer／長度、register mismatch、source/evidence drift、未執行operation或重試。

這證明本輪paced sequence完成後，可讀PL／LDPC／RFDC與AXI Stream Switch shadow設定都符合exact4.900 GHz／BW_LOW／TX7.2x→RX7.2x要求。它**不證明資料通過switch、DAC有RF、ADC收到正確IQ、PSS／CFO成功、packet_sync成框、97,440-byte／12-datagram grid或Host decode**，也不是歷史`timeout_no_data`根因閉合。

## B8 lifecycle及操作邊界

- 本輪第一個板端操作前，DATA3完整32-bit連讀兩次均為`0xFFFFFFB8`；DIRM3／OEN3均`0xFFFFFFFF`。不把任意mask-only狀態當成相同fixture。
- 59個配置命令後的每個read barrier、digital完成及最終檢查，共67次DATA3讀回全部精確為`0xFFFFFFB8`。因此`mask47=0`且`mask38=0x38`原樣保持；沒有假稱LBM load／loop／reset已被清除。
- 上一輪已執行initPlatform，本輪沒有重送。配置source自身包含兩次`enableRX0`、一次changeRXsplit4與一次changeTXsplit4；對應請求RX10µs×2、RX2µs、TX2µs reset pulse。本輪只讀pulse後末態，沒有量測PL內部pulse／CDC。
- 固定source delay仍是10447；沒有把隔離simulation candidate 10392或packet_sync／demux candidate部署到板上。
- 沒有loadSSB／LBM_START、enableRX1、triggerTX/RX、transfer-size arm、data／metadata socket或payload。沒有synthesis、implementation、BOOT、XSA或production RTL更動。

## 實測配置receipt

Actual source plan由route_check_01離線直接編譯current `radio_control.cpp`／`cmd_manager.cpp`／LDPC code並截錄serializer bytes；本輪重新核對其sealed SHA及所有source pins後原樣送出。命令組成：50個writeReg、2個enableRX0、2個Nyquist、2個NCO、1個UDP server config、1個RX split與1個TX split。

| 類別 | 實測結果 | 證據界線 |
| --- | --- | --- |
| 歷史28 PL words | digital後與最終各連讀兩次，全部exact match | 可讀register receipt |
| 11 LDPC words | digital後與最終各連讀兩次，全部exact match | 可讀configuration，不是decode |
| 過去manifest未覆蓋的10 words | 最終各連讀兩次，全部exact match | CE／EQ／PTRS／demap／TX mapper等source確實寫入值 |
| 全部actual source unique registers | 49／49，每個最終兩讀一致 | 不證明下游consumer採用 |
| RX SSB delay／slot | 000028CF(10447)／000078E1(30945) | production設定，不是10392 candidate |
| RX OFDM | 00392190／00766099 | 設定receipt，不是FFT output |
| TX OFDM／BW | 003890C8／00026B66；TX BW=1 | 設定receipt，不是DAC samples |
| UDP RX MSS／IFG | 1024 words／102 words；Host request IFG819 | hardware除8後有效816，不改寫成Host816 |
| RX dynamic buffer | 0000D06C(53356) | 配置值，不是frame completion |

完整49-word expected／actual逐筆值在`run_001/RESULT.json`及`VERIFICATION.json`；未將offline in-memory model當作板端結果。

## TX／RX 7.2x route

初始時TX6個MI與RX10個MI全為disabled，commit/busy均clear。split命令後及最終再次逐字連讀，得到：

| Switch | 最終MI shadow words | Source-level路徑解讀 |
| --- | --- | --- |
| TX 0xB0011000 | `80000000 80000000 00000000 00000003 80000000 80000000` | M2←S0、M3←S3，其餘disable |
| RX 0xB0013000 | `00000000 00000001 80000000 80000000 80000000 80000000 80000000 80000000 00000002 00000003` | M0←S0、M1←S1、M8←S2、M9←S3 |

兩個control register的commit/busy bit1均兩讀為0。依archived HWH拓樸，RX7.2x仍由SSB I/Q經M0/M1進OFDM，grid由M8/M9匯出；所以**它沒有繞過共用同步／packet framing frontend**。

MI readback是programmed shadow，commit clear表示更新完成receipt，沒有active-control debug readback；不能以此宣稱sample實際通過或TLAST正確。Archived XSA／BSP／vendor driver和current split functions的詳細lineage沿用[route audit](../exact4900_runtime_route_check_01/route_audit/REPORT.md)。

## RFDC exact4900

所有相關word兩次讀回一致：tiles sentinel low byte14、DAC full-band datapath、mixer mode低nibble DAC3／ADC5／paired5、NCO event source均tile(2)、ADC paired calibration Mode2(code1)、Nyquist zone1 parity均符合。

| Converter | 48-bit NCO實測 | 期望 |
| --- | --- | --- |
| DAC0/block0 | `3F02AAAAAAAA` | match |
| ADC2/physical block0 | `C0FD55555556` | match |
| ADC2/paired physical block1 | `C0FD55555556` | match |

API request維持+4900／−4900 MHz；48-bit folded register只是readback表示。這些值不量測physical carrier、功率、filter response或實際RF burst。

## Timing與transport限制

本輪刻意在每個fire-and-forget configuration command後至少等待10ms並插入GPIO read barrier；Nyquist／NCO段末等待100ms。一個獨立process與一個綁定192.168.5.1:10000的control socket，reply只接受192.168.5.128:10000及exact4 bytes。送下一筆前拒絕pending reply，最後也檢查queue。

因此結果降低「在paced control sequence下配置或route完全沒有寫入」的嫌疑，但**不能排除原Campaign較密集、無transaction-ID／無command ACK流程中的delivery／ordering問題**。read barrier只證明控制面仍可回應，並非上一筆no-ACK命令的專屬ack。

## 對timeout與BW_LOW finding的影響

1. 配置值、RFDC NCO及TX/RX split shadow本輪都正確，故「這一次paced配置完全錯誤」不是下一步首要嫌疑；但歷史run的當下狀態仍依各自manifest判斷。
2. 這沒有驗證TX ingress late-arm是否在live發生，也沒有證明TX OFDM／upsample／DAC資料流；既有demux selected-ready隔離機制仍open。
3. RX7.2x沒有繞過同步frontend；既有BW_LOW sparse-valid下packet_sync relock／0 TLAST機制仍open，而且比單純重查register更接近`timeout_no_data`候選。但active golden RTL與simulation source等價、歷史live因果仍未閉合。
4. 沒有外部RF量測設備，不能由register PASS排除TX RF幅度／頻帶、conducted path、LPF或ADC input問題。也不能因學長平台同port成功就推定HELIX的TX控制與waveform正常。

## 停點與下一個最高資訊量驗證

本次批准範圍已完成，沒有自動load／arm／TX。板端目前是exact4900／BW_LOW／TX7.2x→RX7.2x配置、RX_ENABLE=0、LBM_START=0；DATA3仍B8，LBM load／loop／reset bits仍1。

下一個高資訊量步驟不是再讀一次同樣register，而是先**唯讀閉合golden既有`TX prog_empty → PS EMIO`的實際bit、所屬FIFO、極性、threshold與可觀測時間窗**。若證實可用，才設計一個bounded單slot direct-grid TX，用這條既有feedback區分「payload未進入／未排空TX path」與「TX已消耗但RX未成框」，並仍以首個97,440-byte／12-datagram measured grid作停止判準。若該feedback不可用，沒有外部儀器時再做0-datagram TX只會重現症狀而難以定位。

任何live TX仍需另外明確授權；本輪不把configuration PASS升格為baseline，也不宣稱BW_LOW問題已解決。

## 產物

- `PLAN.json`／`PREPARATION.json`：完整513-operation plan、B8 exact條件、source／prior seals。
- `run_001/CONTEXT.json`：執行授權、endpoint、lifecycle、timeout與pins。
- `run_001/transactions.jsonl`／`network.trace`：510筆actual send、451筆reply與raw syscall bytes。
- `run_001/RESULT.json`：逐筆actual／expected readback、59 commands、completed operations。
- `VERIFICATION.json`／`SHA256SUMS`：獨立離線bytes／scope／expected交叉核對及封存。

已執行命令如下；固定run_001與trace拒絕覆寫，這不是重跑或TX授權：

```sh
python3 -B research/exact4900_runtime_route_check_02/run_config_route.py
test ! -e research/exact4900_runtime_route_check_02/network.trace && strace -ttt -f -s 4096 -xx -e trace=network -o research/exact4900_runtime_route_check_02/network.trace python3 -B research/exact4900_runtime_route_check_02/run_config_route.py --execute-approved-config-route
python3 -B research/exact4900_runtime_route_check_02/verify_and_seal.py
```
