# HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001

日期：2026-10-15（Asia/Taipei）。

**`BATCH_A_A02_RX8_HOST_READY`**  
**`LIVE_NOT_EXECUTED`**

已將封存 RX8 長度 source、parser／visibility 接入既有 reusable 1 priming＋1 measured acquisition。只做 Host build、離線 dispatch／synthetic handoff 與 mock；本輪 actual live processes／TX reservations／triggerTX／triggerRX／board commands 均為 **0**，未連板、未啟動 RF 或 XSim。沒有有效 A02 live 授權，沒有建立 live output、claim 或消耗 live 額度。

承接 [Current handoff](../../../../../docs/HELIX_BATCH_A_CURRENT_HANDOFF.md) 與其直接 receipts。A01 沿用 `A01_RX73_REBOOT_RECHECK_001` 的 **PASS_ONCE**，不是新 transaction。Shared RX no-data root cause 仍 **UNKNOWN**，本輪未調查。

## 最小整合與來源

- Acquisition／run context 來源：`HELIX_RX73_PRE_PRIMING_STATUS_READ_ISOLATION_001/candidate/`，即 A01 已成功 run 的 reusable 版本，包含既有 postprocessing binding 修正。新內容全部位於本任務目錄；原來源與成功 run 的 **113** 個受保護檔案逐 SHA 保持原樣。
- Qualified source：`reports/rx8_host_length_buffer_parser_contract_qualification_001/candidate/lib/radio_control_10392.cpp`（SHA `a8160b7ce2de1bbac80802fef534d4062d388eb042a7c843e2b36b85a68f195a`）與同處 UDP source 重新編譯後連結。sealed streamer／observer／helpers 重用；link map 確認未連入 archive 的 legacy radio／UDP object。binary 沒有 socket mock wrapper。
- `rx8_frame_contract.py` 與 `analyze_rx8_visibility.py` 為 qualified candidate 的 byte-exact 副本。classifier 直接呼叫既有 `load_frame`／`packet_metrics`，保留 I LSB marker 與 Q15 數值，記錄兩個 temporal lane 的 marker indices，不新增數值門檻。未呼叫舊 analyzer 的 report writer，避免其殘留舊 beat/sample 文字與 live 敘述混入 synthetic 結果；數值函式原樣。
- `candidate/a02_runner.cpp` 僅做 RX8 split／length、case 身分與路徑接入。原順序 A、RX-disabled priming、completion barrier 0→1、timeout、既有 queue preflight、cleanup 及前置 status skip 原樣保留。未新增 reset、sleep、flush、side-info、DSP math 或其他 split dispatch。
- `RUN_BINDING.json` 明列 run ID、output、claim、raw、transport、PCAP、identity 路徑；recorder、summary、parser/analyzer、classifier 共用。binary 可重用於不同 run；每個新 run 仍須新的逐 run session authorization、空白 output 與單次 claim。沿用 A01 共用的 `A01_BOARD_EXCLUSIVE.lock`；沒有取得實際 board lock。

[Source diff](SOURCE_DIFF.patch) · [Build receipt／實際 argv](BUILD_RECEIPT.json) · [Source／runner／fixture identity](SOURCE_AND_RUNNER_IDENTITY.json) · [範圍與 link 核對](offline_checks/SOURCE_SCOPE_RESULTS.json)

## 固定契約與身分

| 項目 | 綁定 |
|---|---|
| Successor BOOT SHA | `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`；本輪未確認 active board session |
| Profile | exact 4.900 GHz、20 dB conducted、BW_LOW／SCS30、QPSK／n145／490/1024、ssb_sync10392、TX7.2x → RX8 |
| RX8 bytes／datagrams | **123,776 B／16**：15×8192＋896 |
| Samples／layout | **15,472 paired SSR2 beats equivalent／30,944 complex samples**；LE signed int16 `I0,I1,Q0,Q1`、Q15 |
| Canonical packet_boundary fixture SHA | `5cf7b626b61a597f8cfc70a337f64dbd6514b6cda04f72402f3dd4a41425daf5`；沿用封存 SOURCE_IDENTITY／SNAPSHOT_IDENTITY，未重生 |
| TX grid SHA | `fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c` |
| SSB SHA | `2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175` |
| MAT SHA | `1c8d4efc12c51062ea94f7ceb9ba7ceee32eb0914c479ad931f41d43a1d65336` |
| Live-capable runner SHA | `3277dd63eebc16f894cae5c2ff4cf66fe9ca35747b32524d67006b30f49185e5` |
| Pending operator launcher SHA | `fc0282e765039fddc3a5d3d67a579899e45484367b1f6e28bc2c638f017c8fb1` |

Host manifest 保留 shared acquisition 的歷史 waveform／decoder provenance 欄位，僅用於既有檔案身分核對；A02 不執行該 decoder，沒有 TB CRC／BER 驗收。

## 完整 attempt 與分類

Passive all-UDP PCAP 在 acquisition 前啟動，經 receiver 返回、後置觀察與 cleanup 後才結束／封存。classifier 檢查**整份** PCAP 的 `192.168.5.128:10001 → 192.168.5.1:10001` data vector 與 raw bytes，不截取前 16 包。控制 ACK（10000）、Host TX、其他服務與其他目的地均不算成 RX8 data；非預期來源送入 Host data endpoint 則拒絕。

因此 receiver 即使已回報 complete，晚到第 17 包仍會得到 `TRANSPORT_FAIL / extra_rx_data_datagram`。封存完整性、PCAP checksum／drop、socket／NIC counters、原 barrier／控制／cleanup 證據均保留。`enableRX` 沿用 fire-and-forget；只記送出 cleanup，不捏造 ACK 或獨立 disabled-state readback。

缺 PCAP／raw／transport、raw 與 PCAP 身分不一致：`HARNESS_EVIDENCE_ERROR`；identity 不符：`HARNESS_IDENTITY_ERROR`；run binding 不符：`HARNESS_BINDING_ERROR`。可觀察的短／長／malformed／extra data 才是 transport failure。合法 no-data attempt 為 `TRANSPORT_FAIL / timeout_no_data`，`visibility=null`、`markers=null`、`SKIPPED_NO_RAW`。

## 離線確認

[完整 22 項結果](offline_checks/verification_002/OFFLINE_TEST_RESULTS.json)及其 `commands/` 保存實際 argv／exit。PCAP 使用已封存 A01 的 control/TX 作 synthetic 模板，RX data 替換為既有 qualified synthetic bytes，所有新 receipt 均標示 offline synthetic；**沒有當作 RX8 live waveform、RF golden 或新 A01**。

| 檢查 | 結果 |
|---|---|
| Qualified I/Q／Q15 對獨立逐值期望 | 30,944 samples、兩個 temporal lanes、首尾及 marker PASS |
| 原 11 個 finite parser cases | 正確長度通過；±8、±16、malformed tail、extra 8／16 B、odd byte、missing tail、oversized truncation 均按預期拒絕 |
| 實際 entry／兩個 contexts | `CONTEXT_ALPHA` 與 `CONTEXT_BETA` 各經 binary offline-layout → recorder → 不同實際 PCAP → parser／analyzer → classifier，均 `RX8_CAPTURE_CONTRACT_PASS` |
| receiver complete＋第 17 包 | 兩種 extra case 都把第 17 包放在 cleanup 後、PCAP 結束前，均拒絕；不截斷成 PASS |
| 缺檔、identity／run ID／raw parity | 六個案例均為對應 harness/evidence error |
| 無 raw／no-data | 未產生 I/Q 指標或虛構波形 |
| 已有 output／結果／sealed capture | 拒絕覆寫／重封；舊 A01 授權與 inactive A02 template 均不能取得新額度 |

[Sequence mock](offline_checks/MOCK_SEQUENCE_RESULTS.json)：沿用既有 mock，RX8 normal、partial、counter drop、preflight fail、stale completion=1、completion timeout **6/6**；保留 RX-disabled priming、額度先保留、barrier 與 cleanup。同 linked radio object 的 `get_num_of_rx_bytes(SPLIT_8)` 實測為 123,776。[授權／lock 離線檢查](offline_checks/AUTHORITY_LOCK_RESULTS.json)使用獨立測試 lock，沒有占用真實 board lock。

Buffer canary、copied prefix、unreceived tail、ASan／UBSan 的 11-case 結果重用已資格化 receipt，未重做資格化。來源／parser 相同且 raw 保存仍只在 exact complete 後執行；沒有接受補零、靜默截斷或額外 bytes。此輪額外做 integration／link 核對，沒有宣稱重新做 sanitizer。

測試環境不允許 ptrace，`strace` instrumentation 首次即在 mock 執行前被拒絕。改用僅限 offline test 的 `LD_PRELOAD` guard，遇到 socket／connect／bind／sendto／recvmsg／sendmsg 即終止；sequence mock、實際 binary offline-layout、inactive pending launcher 均完成預期結果，未觸發 network call。guard 不屬於 live launcher。

開發中的第一次 synthetic handoff 曾因新增了不適用的 enableRX ACK 判斷而 `CONTROL_FAIL`；已移除該錯誤假設，恢復原 cleanup 契約。正式驗收使用 `verification_002`；沒有改動硬體或歷史 evidence。

## 交給 operator 的待授權入口

[Inactive authorization template](SESSION_AUTHORIZATION.template.json) 的 `live_execution_authorized=false`，setup confirmation 全為 false；不編造 session／UART／owner。future 單筆提案僅 **1 process／2 TX reservations／2 triggerTX／1 triggerRX／無 retry**，本輪未啟用。新 run ID 不授權執行。

實板另行獲得明確授權、確認 successor session／owner、20 dB 接線、專用網路、現有 UART／passive PCAP 後，才建立獨立且逐 run 綁定的 authorization receipt。使用者需提供該 receipt 的實際絕對路徑給 `A02_AUTHORIZED_SESSION_JSON`，再使用下列已準備入口；腳本會先驗證身分與授權，再進入 sudo／native Host preflight：

```bash
bash /home/lab609/HELIX_Project_My_Develope/research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/PENDING_LIVE_COMMAND.sh \
  A02_RX8_LIVE_001 "${A02_AUTHORIZED_SESSION_JSON:?請先指定另行核准的逐run授權JSON絕對路徑}"
```

提案 output：`results/operator_campaigns/HELIX_BATCH_A_A02_RX8_HOST_INTEGRATION_001/A02_RX8_LIVE_001/`。不同 run 可重用相同 binary／launcher，必須有各自授權；不可刪除／重開既有 claim 或 ledger。模板直接交給 launcher 會在任何板端操作前被拒絕。

RX8 僅是同步後 pre-FFT capture contract／數位 visibility，沒有獨立 live golden waveform、任意 correlation 門檻、TB CRC／BER 或完整 RF／ADC 全鏈驗證聲明。Host integration 無剩餘 blocker；已停止，實板操作另行授權。
