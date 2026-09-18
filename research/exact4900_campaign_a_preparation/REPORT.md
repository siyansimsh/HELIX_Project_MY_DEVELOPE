# Exact-4.900 GHz Campaign A — preparation only

2026-09-08。**完成 Host／離線準備，停在板子上電驗證前。**
本輪沒有連板、ARP/ping probe、control command、RFDC readback、waveform load 或 RF；
未修改 frozen RTL／既有 Host engine／SDK／profile／policy／decoder、BOOT、XSA 或 bitstream。
未做 FPGA synthesis／implementation。新 code/build/tests 都在隔離 research 目錄。

## 已完成與證據邊界

| 項目 | 結果 | Evidence |
| --- | --- | --- |
| 固定 simulation grid→Host decoder | **CRC 1/1 PASS；BER 0/21504** | [離線 decode receipt](../helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/host_decode/runs/decode_002/receipt.json) |
| TX fixture/MAT 對應 | BW_LOW_2P4 與 BW_LOW_4P9 的 Carrier/PDSCH/PDSCHExtension/trBlk 相同；SCS30；重編碼 coded bits/PDSCH/grid 及全部48720個 TX int16 與 canonical artifact 相同 | [reference check](../helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/host_decode/runs/decode_002/reference_check.json) |
| Isolated acquisition implementation | 新 Campaign A binary 編譯成功；只有固定的一條 1+5 acquisition 路徑，非 generic runner 的 loop/CLI | [build receipt](builds/build_003/build_receipt.json)、[source](campaign_a.cpp) |
| Host／mock／admission tests | **45 cases PASS，含22種 sequence mock；strace 記錄無 network syscalls** | [test summary](tests/suite_002/TEST_SUMMARY.json)，同目錄逐 case command/log/trace |
| Ledger core | 10 checks PASS：額度上限、順序、RX狀態、terminal／signal、O_EXCL 禁止重用 | [core result](tests/core_001/PASS.json)、[same core](campaign_a_core.hpp) |
| Offline analysis integration | 無grid→`NOT_RUN_INPUT_INCOMPLETE`，BER unavailable；在原樣 dry manifest 下放同一 simulation grid，CRC仍PASS但 strict=false、B1=false | [無grid](tests/matlab_integration_001/no_grid_analysis/receipt.json)、[有simulation grid](tests/matlab_integration_001/simulation_grid_analysis/receipt.json) |
| 真正 live authority／board proof | **未簽發／未執行** | 只有 [UNISSUED template](APPROVAL_TEMPLATE_UNISSUED.json)；`LIVE_APPROVAL.json` 不存在 |

Grid仍為 **14×1740 complex samples／97440 bytes**，SHA
`c0a2f2fec16eb0f0db07a943f0bab9c47a338d914d31dd70abaa7da8935d35c0`。
未改 sample、delay、scale、decoder 或迭代數來取得解碼成功。
MATLAB為 **R2025b Update 4，25.2.0.3150157**。
這是同一份 **gap-hold candidate／10392／single-PSS counterfactual fixture** 的 Host 解碼，
不是新的 XSim repeatability campaign，也不是 deployed/live BW_LOW PASS。
Additional schema integration calls只是重播同一份grid，不增加獨立樣本數。

Integration 的 metrics 結果為 **NO_VALID_METRICS／B1 acceptance=false**：
刻意沒有補造 transport receipts 或live身份。這證明這種輸入不能被升格為B1 acceptance，
**不是 EVM／DMRS／tail 品質通過，也不是已驗證 live manifest 可取得最終B1 PASS**。

## 固定的 Campaign A

[完整 machine spec](builds/build_003/campaign_a_spec.json)，由 [contract](contract.json) 及 source pins 建立。
它仍明記 preparation-only，本身不授權任何 hardware。主線不變：
**exact4900／BW_LOW／SCS30／n145／QPSK／490/1024／TX7.2x→RX7.2x→Host**。
沿用 XM655 HFB-4TO5 DAC01→ADC01／native DC block／既有20 dB/DC–8 GHz/50Ω owner attestation；
未變更時不重問接線或衰減器規格。

| Artifact | SHA-256 |
| --- | --- |
| Current isolated binary `builds/build_003/campaign_a` | `9ed2f9cd55615a8adaa407bf00154128a17b5a36469d337f97a7fd3033ea91ca` |
| Compiled-in immutable spec | `73dbf9f22f2dbd0a31fba1df7b54aac5e3735c2a023004c3dc94538aeff51334` |
| Required V2 Host receipt | `96e23081909af8fee5a6ffb759ee2e4a7d9b2cd0bba5000e79d4fbbb83fe2685` |
| Required V2 Host-gate binary | `8c38be47b711cf29ba38080e4b261fd2757c43904ac2f2f7e5a8c87125bebe4d` |
| Golden/fallback host BOOT | `0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c` |

Spec hash編入binary；未來獨立approval同時綁spec及binary，避免hash循環。
Admission先驗證spec/source pins、canonical V2 receipt的hash與`implementation_version=2`／trust anchor，
再重算其所有provenance artifacts，最後才驗證**一份campaign-level approval**。
V1、修改過的V2、wrong spec/runner/profile/host、增加packet/process/TX、改attenuation均拒絕。
沒有允許RF／PHY覆寫的CLI；`--preflight-only`亦不提供繞過approval的入口。

**沒有approval issuer，也沒有實際approval。** Template明記false；test receipt均位於
`tests/suite_002/MOCK_*`且`test_only=true`，只能測`--check-approval`，live入口拒絕這個標記。
JSON parser能驗證scope與hash，不可能認證人類對話；產生真正receipt仍必須源自project owner
對完整Campaign A的明確批准，不能因格式自洽就自行簽發。

Live root固定為 `results/operator_campaigns/exact4900_campaign_a_v1`，本輪不存在。
首次成功建立exclusive目錄＋`budget.jsonl`即消耗唯一process lease；crash也不重用。
每次TX**之前**append＋fsync reservation；trigger/ACK/data failure仍消耗該額度。
最多1 priming（RX disabled）＋5 measured＝6 attempts；不新增retry或重新開process。
共享core的mock與hardware adapter執行相同sequence／stop判斷，但**mock不是硬體行為證明**。

### 相對 generic engine 的必要差異

Frozen `experiments/experiment_runner.cpp` 的 `run_loopback` 在部分`receive_ok=false`後會`continue`；
不能直接用它落實本次first-failure stop。本版本只include並重用既有configuration/readback、
waveform/hash、transport及schema-10 writer helpers；**不呼叫generic main、parser或run_loopback**。
SDK／舊runner file与舊binary未修改，其歷史SHA tripwire繼續有效。

Hardware adapter保持既定 TX-before-receive／continuous RX、不pre-arm、不per-packet rearm；
RFDC一個program pass，Nyquist和NCO stages各100ms；SSB額外guard及initial RX settle仍0；
inter-packet100us，tx_ifs0，metadata／realtime off。Route MTU必須能容納8192-byte UDP payload
（IPv4 minimum8220），否則TX前停止；沒有自動改Host NIC/sysctl。

必須保留的 SDK限制：

- 原 `lib/helix.cpp` constructor 在TX前最多5次`initPlatform`嘗試，已明列spec；不是5次live process，
  也不是本輪單次reset qualification。未偷偷更改startup順序或SDK重試行為。
- 原 `lib/streamer.cpp` 在failed receive清掉partial buffer；可取得的received bytes／datagram
  length/source/timestamp/status保存在transport receipt，**partial raw payload unavailable**。
  不補零、不把partial命名成合法`Packet_N.bin`。此限制尚未經board驗證。
- 現有無sequence-tag transport不能完全辨識byte-identical stale／duplicate payload。
  有限的queue/source/counter證據不是cryptographic freshness。
- Emergency process kill不能保證最後RX-disable已到板；ledger仍阻止續跑，之後需人工處理狀態。

## 最早外部判別点與未閉合風險

第一個measured grid正好 **97440 bytes／12 datagrams=`11×8192+7328`** 才能繼續。
No-data、20-byte或其他短包、partial、錯fragment、truncation/desync、missing／dirty counters
立刻停後續TX；保存可取得evidence，內部失敗stage仍`undetermined`。
完整但quality/CRC失敗於停止TX後離線分類，不重發。
五包全部成功時共487200 bytes／60 data datagrams，仍需pinned CRC/BER與approved
DMRS/EVM/tail/headroom/provenance全部通過才是**candidate smoke PASS，不是baseline**。

PSS detection、packet_sync valid/sync/TLAST、actual ADC/valid cadence目前仍`unavailable`；
RX7.2x沒有繞過共用同步成框入口。七月no-data/incomplete-slot停用歷史保留；
candidate模擬及本次decode不證明其歷史live根因、current-source與golden內部FSM相同，
也不等同20-byte datagram由幾拍valid造成。
Production sparse-valid及OFDM reset retained-valid仍OPEN，不宣稱BW_HIGH CRC/BER或
STRICT_THIRD_ONLY已找到根因。所有previous simulation失敗和原aggregate=false均保留。

## 重現與保留失敗

完整命令在各build/test/launch的`*_command.json`／`command.json`，輸出不可覆寫。

```sh
# Host compilation only; requires a NEW build name.
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_campaign_a_preparation/prepare.py <NEW_BUILD>
# Host/mock tests only; requires a NEW suite name. strace needs ptrace permission.
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_campaign_a_preparation/test_preparation.py build_003 <NEW_SUITE>
```

`core_selftest.cpp` 以 `g++ -std=c++17 -O2 -Wall -Wextra` 編譯至
`builds/build_003/core_selftest`，執行於 `tests/core_001`。
Offline grid decode命令與版本在 [MATLAB launch](../helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/host_decode/launches/decode_002/process.json)。
後續capture只需離線呼叫 [finish_analysis](finish_analysis.m)，缺完整grid不解碼，
有完整grid便使用原pinned decoder及metrics/policy；分析重做須新output，不重做RF。

保留的非功能／setup歷史：decode首次沙箱MATLAB launch exit1／無stdout，未進入function；
`build_001` iterator型別編譯錯誤；`build_002`編譯成功後因加上mock receipt live拒絕檢查而被
`build_003`取代；`suite_001`因sandbox拒絕ptrace，**不算DUT測試**。
`suite_002`才是完整45cases；所有logs、source snapshots、failed/superseded spec保留。

## 停點／下一步

**STOP_BEFORE_BOARD_POWER_ON_VERIFICATION。** 未建立`LIVE_APPROVAL.json`，不啟動live命令。
下一個hardware動作需project owner對固定Campaign A整體明確批准，然後處理上電／fresh-session
physical checkpoint與current runtime preflight；沿用既有接線衰減，不逐包重新請示。
最高資訊量的第一個RF驗證是該campaign內既有第一個measured grid的成框／完整匯出，
不加TX、不換carrier/BW/split；失敗即停。這是在驗證受影響主線，不是重開production RTL。
