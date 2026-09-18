# GPIO disable／reset 單次驗證：控制位元生效，非完整狀態清理

2026-09-09 20:35:13 Asia/Taipei。Owner明確批准針對[前次GPIO初始全1停點](../exact4900_runtime_route_check_01/GPIO_FINDING.md)，執行一次`enableRX0 → initPlatform → enableRX0`及逐階段讀回。

## 結論

**PASS_GPIO_EFFECT_ONLY。** 同一FFFFFFFF初始fixture下，DATA3完整32-bit變化全部符合預先固定的source推導；四階段各DATA3／DIRM3／OEN3均讀兩次並一致。initPlatform取得`31 2e 30 00`（`1.0\0`）回覆。

這直接降低本次「GPIO讀值固定全1」「disable/init控制命令完全沒有作用」的嫌疑。它不是原live Campaign的時間等價重播，不證明所有歷史命令都到達，也不證明reset脈衝通過PL內部CDC／FSM；仍不能把它當作exact4900／BW_LOW功能PASS或timeout根因閉合。

本輪明確改變了runtime GPIO控制值，並由既有API請求reset pulses；不是唯讀。未執行RFDC／PL／route配置、SSB load、LBM start、enableRX1、triggerTX/RX、payload／RF TX、synthesis、implementation、BOOT／RTL更動。

## 實際結果與位元解碼

DATA3=`0xFF0A004C`，DIRM3=`0xFF0A02C4`，OEN3=`0xFF0A02C8`。

| 階段 | DATA3預期 | DATA3實測兩次 | DIRM3／OEN3各兩次 | 檢查 |
| --- | --- | --- | --- | --- |
| 相同初始fixture | FFFFFFFF | FFFFFFFF／FFFFFFFF | 全部FFFFFFFF | PASS |
| 第一次enableRX0後 | FFFFFFBD | FFFFFFBD／FFFFFFBD | 全部FFFFFFFF | PASS |
| initPlatform後 | FFFFFFB8 | FFFFFFB8／FFFFFFB8 | 全部FFFFFFFF | PASS |
| 第二次enableRX0後 | FFFFFFB8 | FFFFFFB8／FFFFFFB8 | 全部FFFFFFFF | PASS |

| DATA3 bit／pin | 初始 | 最終 | 可確認的PS控制狀態 |
| --- | ---: | ---: | --- |
| bit0／78 TX hard reset | 1 | 0 | 最後讀回已解除 |
| bit1／79 RX hard reset | 1 | 0 | 最後讀回已解除 |
| bit2／80 LBM_START | 1 | 0 | 最後讀回停用 |
| bit3／81 LBM_LOAD_DATA | 1 | 1 | **沒有清除** |
| bit4／82 LBM_LOOPBACK | 1 | 1 | **沒有清除** |
| bit5／83 LBM_RST | 1 | 1 | **沒有清除，仍為reset請求值** |
| bit6／84 RX_ENABLE | 1 | 0 | 最後讀回停用 |

最終`DATA3 & 0x47 == 0`，但`DATA3 & 0x38 == 0x38`。所以「RX enable／LBM start與TX/RXreset已到預期末態」和「所有LBM控制都已乾淨」是兩件事。除了原API會改的bits，完整word沒有其他變化。DIRM/OEN全1與既有方向／output-enable設定一致，不把它單獨視為故障。

Source端預期的隱含reset操作為RX10µs、TX/RX10µs、RX10µs。本輪只能證實readback採樣時的末態與version receipt，**没有量到GPIO pulse寬度，也沒有觀察PL reset接收端**。

## 交易與證據品質

- 一個獨立process（PID758877），一個控制UDP socket；Host192.168.5.1:10000→board192.168.5.128:10000。執行前route為enp2s0；HELIX10000／10001／10002無既有listener。
- **27個send**＝24個readReg＋3個批准的disable/init命令；**25個4-byte replies**＝24個register值＋1個version receipt。兩個enableRX0依原protocol不帶專屬ACK；沒有把readReg barrier叫成enableRX執行ACK。
- 逐筆peer／length／expected fullword核對，固定命令後10ms settle；原protocol沒有transaction ID。送下一筆前檢查pending reply，最後也檢查pending queue。沒有timeout、錯peer／長度、非預期值或重試。
- 執行前驗證77個source／previous-evidence pins；執行後所有pins及原tracked git diff均未變。前次56-file封存未被回寫或改成PASS。
- 本次isolated runner預備測試25個正常回覆、75個錯peer／短包／錯值反例；不建立mock socket或把mock當成板端結果。
- 原始syscall trace與JSONL逐筆比對結果保存在VERIFICATION.json；新目錄以SHA256SUMS封存。

## 對原停點與歷史失敗的正確更新

1. 前次「初始化前low7bits必須全0」是新增保守guard，不是golden boot已驗證契約。本輪實測說明原API可把相同全1初值整理到B8，而非全0；**前次guard STOP不是已確診的HELIX功能故障**。
2. 初值FFFFFFFF最初由哪個boot／runtime writer留下，尚未閉合；本輪不將可寫性確認冒稱已解釋其來源。
3. 已取得當前板端對這三個API的GPIO末態證據，但active SD的完整byte identity與golden內部RTL等價仍未獨立證明。
4. 不能由此宣布高RF失敗是GPIO、LPF或接線問題。BW_LOW packet_sync sparse-valid與TX demux late-arm fixture機制仍是獨立open風險；本輪沒有測任何samples／PSS／CFO／TLAST／grid。
5. 原SSB交易audit已證明TX7.2x資料grid繞過LBM插入且自己含PSS，故LBM三bits仍1不能直接推出「主線沒有PSS」。但是setup／共享DMA／後續初始化副作用仍要核對，不能宣稱乾淨。沿用[既有SSB／TX audit](../helix_ssb_transaction_tx_audit/REPORT.md)，不重做其fault matrix或覆寫歷史結論。

## 停點與下一個單一驗證

本輪批准的三個命令與讀回已完成；**沒有自動接著配置或TX**。最後可觀察的GPIO值是FFFFFFB8，而不是全0。

下一個最高資訊量的單一操作是回到**尚未完成的固定exact4900／BW_LOW RFDC＋PL＋TX/RX route配置讀回**，仍不載SSB、不trigger、不送payload。若安排下一輪，應先以本次已實測的完整B8控制狀態建立明確stage expectations，要求`mask47=0`且`mask38=38`原樣保持；這是對特定lifecycle的精確比對，不能僅刪除原guard或把其他任意狀態放行，也不表示LBM已完成清理。

任何後續SSB載入或TX仍需其專屬完成／清理判準，不能把configuration PASS當成97,440-byte／12-datagram grid baseline。若要改變LBM三個殘留bits，需要另定目的與批准；不偷用loadSSB或raw GPIO全bank寫入。

## 重現命令與檔案

以下為本次已執行紀錄，不是自動重跑授權；固定run_001目錄拒絕覆寫，失敗不resume。

```sh
python3 -B research/exact4900_gpio_reset_check_01/check_gpio_reset.py
test ! -e research/exact4900_gpio_reset_check_01/network.trace && strace -ttt -f -s 4096 -xx -e trace=network -o research/exact4900_gpio_reset_check_01/network.trace python3 -B research/exact4900_gpio_reset_check_01/check_gpio_reset.py --execute-approved-reset-only
python3 -B research/exact4900_gpio_reset_check_01/verify_and_seal.py
```

- PLAN.json：全部27個prospective operations與逐階段expected values。
- PREPARATION.json：script SHA、plan SHA、offline正反例結果。
- run_001/CONTEXT.json：批准範圍、來源pins、endpoint、timeout與reset sideeffects。
- run_001/transactions.jsonl、network.trace：逐筆wire bytes、原始reply、timestamps。
- run_001/RESULT.json：實測讀值、completed／unexecuted operations（後者為空）、完整狀態。
- VERIFICATION.json、SHA256SUMS：獨立離線交叉檢查與封存。
