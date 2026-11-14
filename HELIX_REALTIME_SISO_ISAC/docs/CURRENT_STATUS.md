# HELIX 目前狀態

更新：2026-11-14T09:38:31.697861+08:00；狀態：**ACTIVE**。
版本：`feature/20261113-realtime-siso-isac` / `3c73cca16ad1b8ff79aa27776419ad48e9a54d3a`。
Checkpoint：`20261114T093831_8a88c46b`；source pins：682。

Exact4.900GHz/30kHz continuous SISO ISAC持續開發：同次actual RX/HRE/HDS/AXM/HWE/MAC閉環已通；接續正式PS decode/clock bridge/ISQ1 target與realBSP/IRQ/韌體

## 已完成的驗收門檻

- SD-FEC/P3 boundary保持，原P3開檔額度0、兩MACaliases仍待離線追查。完整exact4.900GHz/30kHz continuous RF目標ACTIVE；BOOT/session UNKNOWN。
- 同次原RX/full lifetime assembly→actual96-byte HRE→RX owner/HDS/HCT→actual AXM→HRT/HWE→原MAC→retire/ACK已接；NATIVE_INPUT control_replay=null，無saved request／AXM responses。
- 五case共12fresh HRC／11actual HRE／10actual AXM／8正常control＋1實際SLVERR錯誤回覆＝9wire/FCS。正常8連續交易完成FCG CP/bins/seal/readback與RXR ID/version，原VHDL3writes/3reads跨cases。
- target B/R handshake記tag/window/offset/data/response，與HRC/HRE/HRA逐筆比對。多交易24readbacks均先於該筆DMA，MAC event先於fakeIOC，retire後ACK；錯誤回覆完成一次後service保持fault。
- 錯peer正確FCS但0HRE/target；actualHRE96而fakeDMA95在backend前拒絕。另一target CPwrite已完成但錯LAST payload被HWE擋下，0wire/無fakeIOC、pending failed一次且不重送write。
- C/A53 inputs保持無重編；原production RTL bytes不變、舊nonjoint checks AST相同。先前gate modelWNS+1.292/0FAIL/HWE300保持其原範圍；本次無synth／modelDCPopen／FFT datapath／NR CRC。
- Host111722/722／682source前後相同，1052registry終止、owned0。完整history prefix及80shared／6歷史／3protected／license/P3/native/14generatedposthash保持。
- RX/TX DMA/cache仍fake，file/BFM/modelclock非physical MMIO/IRQ/firmware或25ms。29CDCwarnings/KEEPcritical與physical/continuous RF video/真實camera-phone/相干fan RD未驗收；新板卡/部署/RF/接線0。

## 前五個 blockers

1. 同次control model閉環已通；正式PS-facing AXM/HWE decode／clock bridge與ISQ1(window3)實際target仍未接。先核對本機generated BD/XSA address/clock schema；不可把window3猜成stream-manager或實體位址。
2. RealBSP DMA/cache/MMIO、deferred IRQ含idle fault、CPU data-abort／stalled-MMIO、persistent static buffers與完整startup/main/linker未完成。Mapped bases須明確供應，CSR type ID不是BOOT證明。
3. Physical clocks/reset／IO／整板PNR、29CDCwarnings／KEEPcritical與兩P3 MACaliases待處理；舊gate正slack不授予新SoC fabric、實體同步或phase資格。
4. Production12TB長時容量／Host end-to-end25ms未qualified；本次12個Hostmodel attempts為25.186～1862.187ms（含reject/short），含fileIPC/fsync及停modelclock，不能替代production latency/quiescence。
5. Current BOOT/session UNKNOWN；continuous RF video／真實camera-phone／相干fan RD未驗收。新板卡／部署／RF／接線須當次明確授權。

## 下一個安全動作

唯讀核對本機generated BD/XSA address/clock schema（參考架構，非BOOT身份），建立AXM/HWE PS-facing decode與clock bridge並接正式ISQ1 target；整合明確mapped bases的realBSP singleactor入口、persistent buffers、deferred IRQ含idle fault、data-abort與startup/main/linker，再驗長時容量/Host25ms及整板PNR。原P3開檔額度0；新板卡/部署/RF/接線須當次明確授權。

Resume 先讀本文件，再執行 `scripts/helix-isac resume-check`。
完整狀態：[本世代 checkpoint](../state/generations/20261114T093831_8a88c46b/CHECKPOINT.json)。
追查特定實驗才讀 [實驗索引](EXPERIMENT_INDEX.md)、[完整交接](HANDOFF_CURRENT.md) 或 [PROGRESS](PROGRESS.md)。
新板卡／部署／RF／接線操作須當次明確授權；Host／XSim／DCP 證據不授予實板資格。
