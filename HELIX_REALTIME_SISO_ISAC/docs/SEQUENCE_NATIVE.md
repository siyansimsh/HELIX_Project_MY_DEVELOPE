# ISQ1 C++ reader／guard候選

`sequence/native/isq1.hpp`提供凍結bank reader、TX sequence guard與單一owner session；沒有MMIO地址、sockets、板卡library或RF entry。`Session::arm`只驗證已armed的zero snapshot，不寫P3 arm key；`reserve`只建立預期token。原native binary／12 TB／25ms P3 gate、reference RTL與BOOT不改。

來源與wire格式沿用[ISQ1 ABI](SEQUENCE_ABI.md)。本單元使用已保存的`sequence_abi_xsim_003` banks，沒有重新執行XSim或RF；不能將C++重讀20個monitor snapshots算成20個新acquisition。

## 呼叫邊界

| callback | 前置／成功語義 |
|---|---|
| `status(deadline)` | 一個coherent reply：latch_ready、bank_valid、command_fault；不是猜測的MMIO bit map |
| `request(cookie,deadline)` | 對同一metadata port完整提交一次遞增cookie與latch；64-bit staging與atomic strobe需由實際adapter實作 |
| `word(index,deadline)` | 同一frozen bank的第0..31個32-bit word；numeric word按ABI LE排列，不能讀另一generation補缺值 |
| `release(cookie,deadline)` | 只對已完整驗證的matching bank發一次release；返回不等於已讀到release ack |
| `now／pause／stop` | 同Host非負monotonic microseconds、有限pacing與合作式stop；不同RF／Host clocks不相減 |
| `flush(receipt)` | 成功返回前必須保存本次candidate／failure raw evidence並完成所需barriers；其後才允許guard commit |

上述是abstract callback contract；新增[symbolic register frontend／adapter](REGISTER_FRONTEND.md)已驗證offsets、staging、core ACK instance binding與retained-cookie context，實體base map與transport尚未實作／合格。每個I/O callback須在傳入absolute deadline內返回或失敗；reader可拒絕late reply，不能搶先中斷一個不遵守deadline的blocking callback。

Session只接受單一thread／actor的序列呼叫，不是thread-safe物件。禁止callback重入owner；即使callback捕捉內層fatal再返回，reader也會在下一個I/O前停止。Stop callback可讀外部thread-safe marker，不可從另一thread並行呼叫session mutators。析構不發release／reset或其他I/O。

Reader／Session可接受明確的`last_request_cookie`起點，下一次從其後一號開始；預設0只適用於已知fresh metadata port。RTL cookie不隨TX soft reset清除，新增symbolic frontend已提供frozen last-cookie／core ACK instance證據，實際部署仍須綁定該來源與transport，不能由Host時間或相近timestamp猜起點。cookie起點不恢復舊TX prefix；仍須建立disarmed zero baseline與新campaign權限。MAX64起點在任何port I/O之前拒絕，不wrap。

## 一次frozen read

1. 確認沒有orphan bank，等latch_ready。request只送一次，不重試落地不明的命令。
2. 等bank_valid，依數字順序每word讀一次。`word_mask`只標已成功返回的值；未讀區的零值不能當成實際硬體資料。
3. 32 words完整後先檢查schema與fault，再檢查cookie及guard的instance／epoch／事件次序。faulted或wrong-epoch bank不release、不提交。
4. 再確認bank未遺失，送matching release一次，等`bank_valid=0 && latch_ready=1`及無command fault，不能只相信write callback返回。
5. 保存candidate後才改變guard的baseline／armed／completed狀態。任何失敗都poison owner；後續呼叫回原first error且不發新I/O。

完整可信bank的TX fault優先於stale cookie或late final word；status command fault亦優先於late status。若在partial read時發生I/O error，保留原始prefix與mask，不把尚未完成驗證的fault bits擴大成已qualified的TX observation。

`request_attempted/returned`與`release_attempted/returned/confirmed`分開。命令可能已落地但callback丟exception；此時不重發、不多讀後冒充第一次成功。若release ack已被觀察但超時，`release_confirmed`可以為true，整筆`accepted`仍為false。失敗時`ended_us=null`表示沒有觀察到正常結束，不以0補時間。

## Deadline、資源與first error

每個session operation只有一個25,000us absolute deadline，涵蓋ready、request、bank、所有words、validation與release ack。partial snapshots的poll不重新計時；public reader也拒絕超過25ms的預算。開始I/O時`now>=deadline`即停止；已開始的reply在`now==deadline`可接受、`now>deadline`停止。pacing overshoot分類為deadline，不能因此推論control reply或NIC較慢。

此25ms從control operation開始，並非整個TX/RX acquisition或端到端latency；receive callback在此時窗外，仍須受自身的有界transport contract控制。

每bank最多512次status callback、每operation最多256個attempts；即使測試clock停住也不會產生無界loop／history。實際callbacks計數與未發出的bound拒絕分開。Host clock回退、deadline加法overflow、cookie耗盡亦停止。

`flush`在control qualification決定之後、guard commit之前執行；儲存耗時不被冒充control reply時間。callback保存的檔案刻意仍是candidate、`accepted=false`；返回成功後session才在記憶體提交。若儲存失敗，completed count不增加；如果先有read/control error，後有persist error，first error不被洗掉，secondary error另存。這不是跨process resume／power-loss資格，也不能由candidate檔案自動接續TX。

Failure flush為best effort；若保存本身失敗，只能回報記憶體中保留的raw／first error，不能聲稱失敗收據已落盤。

`receive_then_complete`在正常receive、一般DATA timeout或receive exception後都檢查output-complete；已知TX/control fatal優先，不能降級成DATA timeout／CRC failure。此類別本身沒有CRC解碼或RF-loss計算。

## 保存的測試

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-sequence-native \
  --root HELIX_REALTIME_SISO_ISAC/results/my_isq1_cpp_001
```

runner封存來源、GCC driver與binary SHA，複製並核對31個已保存XSim banks；使用`-Wall -Wextra -Werror -pedantic -fsanitize=undefined -fno-sanitize-recover=all`編譯與執行。compiler相關子工具／dynamic libraries未完整封存。每個managed child均有PID／namespace／start_ticks與terminal witness，root只用一次。

現版`isq1_cpp_004`為74/74 compiled cases、31-bank C++／Python欄位核對。真實filesystem路徑有23個immutable candidate檔案，每個file fsync與parent directory fsync後才返回：baseline、armed、20 complete snapshots及一個valid-hole fault；23 requests、22 releases、20 committed monitor snapshots。這一部分的Host clock為實際steady_clock，但register replies來自saved-bank callback model，仍不是實板或RF吞吐率。

其他故障案例是synthetic callback model，包括全部32個word read失敗、各status phase、request／release落地不明、timeout、late reply、fault priority、bounded clock故障、persist callback失敗、重入與cookie起點。其durable flag代表模擬hook成功；不能與上述23個實檔barrier混為相同證據。001的63 cases、002的68 cases與003的71 cases原位保留，未追溯補成74 cases。

`isq1_cpp_stop_003`實際CLI stop發生於已完成model tests、仍live的C++ standby process，沒有active reader operation；matching terminal／STOPPED_BY_REQUEST已保存。讀到word15後的stop是另一個deterministic synthetic callback案例，保留mask=0xFFFF、不release，不將standby-stop擴大成實板mid-read停止。

## 下一個整合單元

隔離[symbolic register frontend／adapter](REGISTER_FRONTEND.md)已完成：14個RTL情境／51個compiled cases、core ACK instance、retained-cookie context、scalar與transport-batch原始word核對。沒有AXI4-Lite burst，也未指派實體base address。[RX metadata來源稽核／RXM1 Host候選](RX_METADATA.md)已完成，另有[RXM1隔離RTL producer](RXM1_RTL.md)完成24情境／13grids／156包／43 BRAM resource synthesis，下一步核對真實RX export與clock/reset並建立隔離整合；實際SDK transport、top／reset tree、整合CDC／timing、source／binary／session治理仍待完成。現有SDK的逐word transport是否能滿足25ms及持續吞吐量尚未測試；本單元未放寬舊gate或提供RF命令。

現版`HOST_NETWORK_TESTS_038.json`為231/231 PASS；`ISQ1_CPP_FINAL_AUDIT_002.json`核對278 registry rows均terminal、14 matching child witnesses、7 source archives與191個目前source hashes。前版037／230項與audit001／274rows原位保留。80 shared hashes、6歷史descriptors、原reference／guard與native binary未變；執行版本差異另列，舊版本沒有的案例不追溯補成現版證據。
