# exact 4.900 GHz／BW_LOW：runtime configuration 與 TX/RX 路由 checkpoint

2026-09-09。Owner 在確認沒有外部 RF 量測儀器後，批准改做固定的 configuration／readback／routing 替代驗證。本目錄為獨立 research evidence；不是新的 live Campaign 或 baseline。

## 執行界線

- 固定 exact 4.900 GHz、BW_LOW、SCS30 kHz、n_re145、QPSK、490/1024、TX7.2x→RX7.2x。
- 使用 owner 已上電、application ready 的既有 golden；不重新確認未變更接線，不換 carrier／BW。Host golden hash 與 active SD byte identity 分開標示。
- 允許 runtime configuration 與原 API 的 reset/disable pulses；**這不是唯讀操作**。
- 不載入 SSB、不啟動 LBM、不 enableRX1、不 triggerTX/RX、不建立 data／metadata socket、不傳 waveform payload。不更動 production RTL、BOOT、XSA 或 implementation。
- delay 保持 current production／歷史 Campaign 的 **10447**；沒有部署 simulation-only packet_sync candidate 或10392。
- 單一控制 socket，Host192.168.5.1:10000→board192.168.5.128:10000；一筆需回覆的交易完成後才繼續。500ms timeout、45秒總限時、固定單次run_001，無重試／失敗後修設定／續跑。任何錯誤保留證據後停止送命令。

## 來源與預先核對

1. [Host command plan](host_plan/README.md)：直接編譯 current radio_control／cmd_manager／LDPC 實作，以無 socket transport 截錄實際 serializer bytes；不是手抄 register words。59個配置命令、50次writeReg／49個最終位址；28 PL＋11 LDPC expected values全部匹配 RETEST_01。這三個current .cpp也與RETEST_01 snapshot相同。
2. [Archived-golden route audit](route_audit/REPORT.md)：nested XSA/HWH、BSP xparameters、driver config共同核對TX0xB0011000與RX0xB0013000。當年與current split functions一致。MI是shadow設定；commit/busy clear不能替代資料實際通過證據。
3. [Configuration／GPIO safety audit](config_audit/REPORT.md)：read output DATA latch0xFF0A004C，不用接到其他訊號的DATA_RO。讀回低7bits須0，涵蓋TX/RXreset、LBMstart/load/loop/reset、RXenable；方向／output enable對應bits須為output enabled。這仍是PS輸出意圖，不是PL內部同步狀態或類比RF靜默量測。

完整 prospective operations：[OPS.json](OPS.json)；offline checks：[VALIDATION.json](VALIDATION.json)。上限60個配置命令（含一次initPlatform）＋431個readReg＋3個本機NCO比較；沒有任何RF waveform操作。

原source命令順序保留，但刻意加每個配置命令至少10ms pacing和GPIO read barrier；Nyquist／NCO段末保留100ms。**因此這不是原Campaign bursty控制交易timing的等價重播，也不排除原本無ACK命令遺失／時序問題。** GPIO barrier只是後續讀回與控制面可回應，不是前一個no-ACK命令的專屬完成確認。

隱含reset動作：initPlatform將LBM_START=0並TX/RX hardreset各10µs；兩次enableRX0各RXreset10µs；changeRXsplit／changeTXsplit各對應reset2µs。initPlatform本身不清RX_ENABLE，故在任何變更前先檢查初始停用狀態。

## Runtime 結果

**STOPPED，沒有進入runtime配置。** 20:15:35第一筆GPIO DATA3讀回FFFFFFFF，觸發原先保守初始guard；run_001只有1個readReg／1個reply，0個配置命令，沒有retry。後續在owner「請繼續」之後做獨立的16筆唯讀交叉檢查，全部回覆且重複值穩定；PL/RFDC/DATA0有不同值，bank3 DATA／DIRM／OEN／INPUT仍FFFFFFFF。完整解讀、原guard的證據界線與下一步在[GPIO_FINDING.md](GPIO_FINDING.md)。

| 本輪項目 | 狀態 |
| --- | --- |
| Actual Host command生成＋28PL／11LDPC歷史比對 | 離線PASS，不是板端readback |
| Golden archived TX／RX路由位址／拓樸 | 離線核對完成 |
| 配置後RFDC／28PL／11LDPC／MI route／commit | **未執行，不能報PASS或FAIL** |
| 初始控制面及GPIO交叉讀回 | 17個readReg／17個4-byte replies；全1停點仍待歸因 |
| 本輪板端配置／reset／SSB／TX/RX trigger／payload | **全部0** |

特別注意：low7bits在Host初始化前必須全0，是本次safety前提，不是已驗證的golden boot契約；不能把此新guard的STOP宣稱為HELIX功能故障。官方文件確認DATA3可讀寫，但全1的實際來源尚未證明。Source pins與原tracked diff在run_001執行前後未變；後續唯讀診斷也確認其所pin的前次證據與golden host檔未變。

## 可證明與仍不可證明

本checkpoint即使PASS，也僅證明本次受控配置後的可讀設定、預期路由設定與commit狀態。以下仍各自獨立：SSB實際內容與load/DMA完成、TX FIFO／demux／OFDM樣本通過、RF burst／功率／carrier、ADC raw-IQ、PSS／threshold／CP/CFO、packet_sync frame、97,440-byte／12-datagram完整grid、Host decode。

RX7.2x的archived HWH路徑仍從SSB I/Q進入OFDM，**不繞過共用同步／成框frontend**。BW_LOW sparse-valid成框失敗及TX demux selected-ready失敗已有各自隔離模擬fixture，但candidate未部署，current source到active golden內部RTL的完整等價尚未證明。本次設定通過不會關閉這些風險，也不會把它們升格為歷史live timeout的確診原因。

歷史第一次及重跑Campaign已存在正確PL/RFDC讀回；先前cold read-only checkpoint的零值僅是當時尚未runtime配置的狀態，不能回推歷史失敗是忘記設定。

## 命令與保存

```sh
python3 research/exact4900_runtime_route_check_01/runtime_check.py
strace -ttt -f -s 4096 -xx -e trace=network -o research/exact4900_runtime_route_check_01/network.trace python3 -B research/exact4900_runtime_route_check_01/runtime_check.py --execute-config-only
python3 -B research/exact4900_runtime_route_check_01/gpio_readback.py
strace -ttt -f -s 4096 -xx -e trace=network -o research/exact4900_runtime_route_check_01/gpio_network.trace python3 -B research/exact4900_runtime_route_check_01/gpio_readback.py --execute-read-only
python3 -B research/exact4900_runtime_route_check_01/offline_gpio_audit.py
```

以上是本次已執行命令，不是重跑授權；實際strace外層另以`test ! -e <trace>`拒絕覆寫。兩支執行script固定輸出目錄且exist_ok=False。run_001及gpio_readback_001保存CONTEXT／RESULT／raw transactions；兩份network trace可獨立核對只有readReg。結案checksum與驗證結果見SHA256SUMS、VERIFICATION.json。

原始命令bytes、source hashes、build／recorder logs位於host_plan/build_001；vendor／archive來源位於route_audit；所有新檔均在本目錄。既有live logs、simulation traces、frozen RTL／golden BOOT沒有被覆蓋。
