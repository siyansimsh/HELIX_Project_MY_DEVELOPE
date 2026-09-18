# HELIX Debug Handoff — 2026-09-09

交接用途：讓另一個模型取得 second-opinion debugging 所需的設定、反例、來源與尚未閉合的 fault boundary。整理日期為 2026-09-09（Asia/Taipei）；最新已保存的板端證據為當日 20:48 的 route_check_02，最新正確接線 live failure 為 9 月 8 日 20:36 的 RETEST_01。本文件只讀取既有檔案／Git objects；本輪只新增此文件與 `WORKTREE.diff`，沒有執行板端命令、TX/RX、simulation、build、設定變更或部署。

證據標記：**[PROVEN]** 表示所述限定範圍有 log、bytes、readback 或 code/simulation 證據；**[LIKELY]** 表示有依據的推論但未建立 live 因果；**[UNKNOWN]** 表示沒有足夠直接證據。Simulation 的 PROVEN 不能升格成 deployed FPGA 的 PROVEN。下文所有命令都是歷史記錄，除 §13 的未執行提案外，不是重跑授權。

現行 scope 依 `docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md`；較早 9 月 2 日的「先完成 2.4 GHz RX6 G1」已被此 pivot 取代。一次 1+5 smoke、三個獨立 cold sessions 各 strict 1+5 的 baseline qualification、三個 sessions 各 20 measured 的 formal reproducibility 是不同門檻，均不得混稱。

## 1. Current Objective

目前真正主線是建立 **exact 4.900 GHz、BW_LOW、TX7.2x→RX7.2x→Host 的 conducted communication baseline**，先取得完整且可解碼的接收 grid，再談跨 session 重現；B1 smoke 尚未通過，P0／MP4 的 live delivery 仍未具備此前提。
**Exact 4.900 GHz** 是必須維持的 RF 工作點，但目前只有 programming/readback 證據，尚未量到物理 carrier／burst；2.4、4.95、5.25 GHz 成功或失敗只能提供歷史對照。
**BW_LOW** 是主線必要條件，涉及 SCS30 kHz、x8 TX 插值／RX downsampling 及 sparse-valid 成框相容性；不能把切 BW_HIGH 當成主線問題已解。
**RX7.2x＋Host** 是目前使用路徑，而 **RX6** 的 intermittent CRC／LDPC corruption 是 `FROZEN_UNRESOLVED` 的支線，RX6 修復、observability BOOT、OTA 與 sensing 都不是現在的 blocking 主線。
當前最直接症狀是 **Host `timeout_no_data`**；**packet_sync** 是已在 source-level A/B 證實的候選機制，TX ingress/arm 也有獨立候選機制，但尚不能把 timeout 等同 packet_sync failure 或 PSS 未出現。


## 2. Frozen Configuration

以下固定值以 **RETEST_01 實際 manifest／sealed contract** 為準，不把 9 月 9 日 TX-off checkpoint 的停用狀態冒充當時 acquisition 狀態。


|Fixed field | RETEST_01 value / evidence boundary|
| --- | --- |
|carrier frequency | 4900 MHz = exact 4.900 GHz；profile `4p9-hfb-4to5`；nominal occupied band 4873.9–4926.1 MHz；physical carrier尚未量測|
|BW mode / SCS | `BW_MODE_LOW=1`；SCS=30 kHz；NFFT=2048，14 OFDM symbols；CP1=400、CP2=144 scalar samples；LOW x8 interpolation/downsampling path|
|n_re | 145（repo命名）；1740 active subcarriers＝145×12；grid=14×1740 complex|
|modulation / code rate | QPSK，mod_order=2；490/1024＝0.478515625；transport block 21504 bits|
|TX split / RX split | SPLIT7_2x → SPLIT7_2x，firmware split value4；Host decode；RX6不參與data output|
|conducted / OTA | conducted cable；OTA=false；XM655 HFB4–5 DAC01→既有20dB→ADC01；owner confirmed corrected wiring|
|converter／physical crosswalk | DAC tile0/block0→DAC228_T0_CH0/JHC1→HFB DAC01；HFB ADC01→ADC226_T2_CH0/JHC7→ADC tile2/logical0；port名不是tile號|
|attenuation | 20 dB，`lab609_fixed_20dB_dc8GHz_50ohm_reused_owner_attested`；DC–8GHz/50Ω owner assertion；actual RF level/S21未量|
|RFDC/NCO | Fs=3932.16 MHz；DAC(0,0) request+4900/folded+967.84 MHz，ADC(2,logical0) request−4900/folded−967.84；Nyquist API1(odd)，physical4.9GHz為第三zone；DAC word3F02AAAAAAAA，ADC physical0/paired1皆C0FD55555556|
|RFDC initialization | 1 programming pass；Nyquist後100ms、NCO後100ms，合計200ms；rawreadback required；ADC Mode2；NCO event source tile|
|packet count | 計畫1 priming＋5 measured，上限6 TX attempts/1 process，首failure停止；實際1 priming＋1 measured（2 Host TX完成），0完整RX；後4筆沒有發|
|priming/reset | RX disabled傳1個相同97440-byte grid；接著enableRX1、立刻measured；兩者之間無reset/reinit/reconfigure、無人工FIR flush；SSB post-load settle0ms；initial RX settle0µs；rx-visible startup0；no per-packet rearm/prearm|
|reset API contract | constructor initPlatform：LBM_START0＋TX/RX hardreset各10µs；digital config兩次enableRX0各RX10µs，split commands各TX/RX2µs；API請求寬度不是livepulse量測。錯誤cleanup呼叫enableRX0|
|MSS / IFG | Host UDP RX MSS8192 bytes；IFG819 request→register102×8=816有效byte-times；radioTX MSS34359738367 request→registerFFFFFFFF words；radioTX IFG0；TX upsample IFS0；measured間100µs（本run首筆fail因此未進第二筆）|
|RX stream / framing | 97440 bytes/slot＝12180×64-bit words；little-endian int16 I0,I1,Q0,Q1；12 datagrams＝11×8192＋7328；RX8的123792bytes不適用本case|
|RX synchronization | SSB delay10447（0x28CF）；slot_len30944 scalar，packed BW/slot30945=0x78E1；packet_sync slotLength15472 SSR2 words／既有RX8contract15474words；10392未部署|
|Host/network | Host192.168.5.1→board192.168.5.128；enp2s0，MTU9000（runtime_host.json）；control10000/data10001/metadata10002；data SO_RCVTIMEO200000µs，effective receive buffer134217728 bytes；no realtime，SCHED_OTHER priority0，affinity0–19|
|其他RF固定值／未記錄值 | Archived design/source RFDC interpolation=8、decimation=8，另有BW_LOW的x8路徑；這不是本次對RFDC全部filter設定的runtime readback。DAC VOP、ADC DSA、inverse-sinc、PLL/clock實際狀態及校準RF power均 UNKNOWN，不能用預設值填入。|
|constructor retry上限 | Pinned contract允許constructor最多5次initPlatform嘗試；不等於5個live processes，也不允許measured重發；本run有version1.0成功receipt，無逐attempt獨立trace。|
|metadata | CE=false、energy=false、CFO=false、pre-CE=false；PSS/packet_sync內部observability unavailable|
|waveforms | SSB `matlab/TX_data_BW_LOW_4P9/QPSK/N_RE_145_RATE_490/slotFR2_CH1_SSB_TX1.txt`：2016int16/4032payloadbytes；TX同目錄`slotFR2_CH1_7.2x_TX1.txt`：48720int16/97440payloadbytes；reference同目錄`slotFR2_CH1_NRE145.mat`；profile為`experiments/waveform_profiles/4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x_b1_v1.json`|


### Boot、bitstream、firmware 與 Host identity


|Artifact / role | Identity|
| --- | --- |
|Git | 4439a768135ac33a480bd41ff81d130d798d99b2；checkpoint/2026-09-04-helix-state；含既有dirty docs/untrackedresearch|
|Host golden BOOT | `sdimage/BOOT_directrf_with_pmufw.bin`；35106504 bytes；SHA256 `0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c`|
|Active SD/BOOT | owner-attested existing golden cold boot；session `CAMPAIGN_A_RETEST01_20260908_COLD_BOOT_02`；沒有activeSD bytehash；version1.0不能唯一識別image|
|Archived bitstream | `HELIX_directrf.bit`；34437478 bytes；SHA256 `422217dd12ca4c3c99167739d6c5f2e2f6e73af7d0f81425b580196f65b178dc`|
|Archived XSA/HWH | `HELIX_directrf.xsa` SHA256 `1ce399dea88d8f6232eb24b52e80020cf0afc907406b61910c1cfcf7b8985c5b`；nested `design_1.hwh` SHA256 `5293bba4ca7d0c266ef7aa273cb066380e42ade12f55c4043dd3944bccabf31e`|
|Archived firmware | FreeRTOS `HELIX_freertos_directrf.elf`；2001080 bytes；SHA256 `75bc63fc1965874aa740148d979590cd50e8f08ba7aa13c81b4c556ab75e721b`；FSBL `7e4b7197732847052a8075e9524d96c5e3dd245d4064bae703603c5574ac02c5`；PMUFW `c12ef52a8aeaa6fea4ff64d295f9ab7adcdbb9facfae244ac3f0cedb9d70f562`|
|RETEST runner | `research/exact4900_campaign_a_retest_01/builds/build_001/campaign_a`；978096 bytes；SHA256 `477cba8cedfe0847670b0734c71756f793b29a453ad0e4ccb62cae989f14a054`|
|RETEST SDK/spec | SDK library SHA256 `2a507486b81822e1d1aa9b5f782851fc930ddfe824b82941d8cd2ccae8a21b3c`；spec SHA256 `a36a6446de06deccd609e7766201aec61fd7cb33603eec44d8f400bffd14b6f2`；完整snapshot在build_001/source_snapshot|


`BOOT` 的本機 SHA 與 RETEST runner SHA 已在此次交接重新計算。其餘 archived member identity 來自已保存的 route audit／golden lineage，不是本輪上板 attestation。Archived ELF 的全部 **426,056 initialized PT_LOAD bytes** 在 golden BOOT 的 `0x2112e80` 唯一逐 byte 匹配，能把特定 firmware instructions 連到該 archived BOOT；它不能證明 LKG 的 BOOT，也不能證明 current FPGA source 完整等價於 golden bitstream。

Source references：`research/exact4900_runtime_route_check_01/route_audit/{REPORT.md,AUDIT.json}`、`research/exact4900_rx_export_replay/software_audit/runs/golden_lineage_001/lineage.json`、`HELIX_PROJECT_CONSOLIDATION_AUDIT_20260903.md:204–245`。Rejected RX6 observability builds 不屬目前 BOOT；timing-open candidate 不應被拿來重建或替代此 frozen fixture。

### RETEST_01 實際可讀 PL 設定

下表全部 expected=actual，屬 register receipt；不是逐 stage data-plane PASS。所有數值完整保留，避免只寫「沿用之前設定」。


|Register | Address | Actual (=expected)|
| --- | --- | --- |
|stream UDP RX MSS | 0xB000A004 | 0x00000400|
|stream UDP RX IFG | 0xB000A008 | 0x00000066|
|stream radio TX MSS | 0xB000A010 | 0xFFFFFFFF|
|stream radio TX IFG | 0xB000A014 | 0x00000000|
|TX OFDM R0 | 0xB000B000 | 0x003890C8|
|TX OFDM R1 | 0xB000B004 | 0x00026B66|
|TX upsample IFS | 0xB000C000 | 0x00000000|
|TX upsample BW | 0xB000C004 | 0x00000001|
|TX grid DMRS first | 0xB000F010 | 0x00000002|
|TX grid DMRS repeat | 0xB000F018 | 0x00000002|
|TX grid SSB first symbol | 0xB000F020 | 0x00000007|
|TX grid SSB last symbol | 0xB000F028 | 0x0000000C|
|TX grid last active index | 0xB000F030 | 0x000006C8|
|TX grid last symbol | 0xB000F038 | 0x0000000D|
|TX grid DMRS stride | 0xB000F040 | 0x00000002|
|TX grid DMRS offset | 0xB000F048 | 0x00000000|
|TX grid PTRS offset | 0xB000F050 | 0x00000000|
|TX grid SSB lower edge | 0xB000F058 | 0x000002E6|
|TX grid SSB upper edge | 0xB000F060 | 0x000003E4|
|TX grid enable | 0xB000F068 | 0x00000001|
|RX CFO control | 0xB0003000 | 0x00000001|
|RX filter BW | 0xB0005000 | 0x00000001|
|RX SSB delay | 0xB0009000 | 0x000028CF|
|RX SSB BW/slot | 0xB0009004 | 0x000078E1|
|RX OFDM R0 | 0xB0007000 | 0x00392190|
|RX OFDM R1 | 0xB0007004 | 0x00766099|
|RX AGC | 0xB0016000 | 0x80000320|
|RX dynamic buffer | 0xB0014000 | 0x0000D06C|


額外 SSB LBM length=`0xB0012000:0x0006007E`，只證明 length register。11 個 LDPC words 地址從 `0xB000D000` 起每次加 4：


```text
0x71CE3994 0x0000038E 0x01ADE000 0xE00031E0 0x430001AD 0x54008001 0x8FD7821F 0x0003F47E 0xBBA00000 0x582D4001 0x012E0029
```


LDPC 每址兩讀一致，但 RX7.2x 不使用 RX6 LDPC output。Raw RFDC receipt：tile-enable=`0x14`、DAC datapath=`0x0`、DAC mixer=`0xC03`、ADC／paired mixer=`0x1C15`、DAC Nyquist=`0xA21D`、ADC／paired Nyquist=`0xD44B`、ADC calibration=`0x1`（Mode2），NCO event-source 三者皆 `0x2`（tile）；不等於量到 mixer latch 或 RF output。

### 最新已觀測停點（不是新的 live run）

9 月 9 日 GPIO test 是 `FFFFFFFF → FFFFFFBD → FFFFFFB8 → FFFFFFB8`；之後 route_check_02 在同一 **B8 lifecycle** 完成固定配置。最新保存 DATA3=`0xFFFFFFB8`，DIRM3/OEN3=`0xFFFFFFFF`；TX/RX hard-reset 末態 0、LBM_START=0、RX_ENABLE=0；LBM_LOAD/LOOPBACK/RST 仍全為 1，**沒有證明 LBM 全部乾淨**。這是最近的保存 readback，並非本輪讀取「此刻」板卡。

TX switch `0xB0011000` 的 M0…M5 shadow=`80000000 80000000 00000000 00000003 80000000 80000000`；RX switch `0xB0013000` 的 M0…M9 shadow=`00000000 00000001 80000000 80000000 80000000 80000000 80000000 80000000 00000002 00000003`；兩者 commit/busy bit1 clear。MI words 是 programmed shadow，未提供 active data-flow readback。

route_check_02 每個配置命令後 ≥10 ms＋GPIO read barrier，Nyquist/NCO 段末 100 ms；共 **513 operations=59 configuration commands＋451 reads＋3 local NCO checks**，49 unique source registers 最終各兩讀一致，67 次 DATA3 全為 B8。它沒有 loadSSB、enableRX1、transfer arm、trigger 或 payload，且 pacing 不等價於原 Campaign timing。

## 3. Last Known Good

**未找到 exact4900／BW_LOW 的成功 live experiment。** 此次唯讀掃描 `results/**/manifest.json` 的 313 份可解析 manifest，以 `dry_run=false`、`preflight_only=false`、`received_packets>0` 篩選，沒有 BW_LOW 或 center_frequency_mhz=4900 的匹配。這只涵蓋本 repo 已保存、符合 schema 的紀錄，不宣稱從未存在未保存的成功。

最接近當前資料契約的 **last-known-good reference** 是 **2026-07-31 17:19:01 的 G03 5.25 GHz BW_HIGH conducted TX7.2x→RX7.2x**：同 modulation/code rate/n_re、相同 TX/SSB text hashes、相同 97,440-byte grid、相同 Host analyzer。選它是因為同 functional split、payload 與 Host 解碼鏈；不是說 carrier/BW 相同，也不是可重現 baseline。


|Field | Value|
| --- | --- |
|完整目錄 | [results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order/20260731_171901_G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1_rf5250_rxSPLIT7_2x_txSPLIT7_2x](../../results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order/20260731_171901_G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1_rf5250_rxSPLIT7_2x_txSPLIT7_2x)|
|日期 | 2026-07-31 17:19:01；analysis UTC 09:20:14.636Z|
|Git commit | `6985cc0b270301fdb04e16ced30eca29d103911b`；manifest記錄dirtyworktree，不能只checkout此commit當當次binary|
|configuration | 5250MHz/HFB5TO6，BW_HIGH/SCS240kHz，Fs3932.16MHz，n_re145/QPSK/r490，TX7.2x→RX7.2x，conducted20dB，1prime+5measured，RFDC2passes×各100ms，SSBguard10ms，RXsettle0µs，TXIFS0，UDP8192/IFG819，gap100µs，direct-order，realtime request|
|received / CRC / BER | 5/5完整包；每包97440bytes、12datagrams；CRC5/5；BER=0/107520；每包21504bits。這次唯讀重新核對5raw檔大小與analysisSHA全部匹配|
|evidence | [manifest.json](../../results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order/20260731_171901_G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1_rf5250_rxSPLIT7_2x_txSPLIT7_2x/manifest.json), [executed_command.txt](../../results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order/20260731_171901_G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1_rf5250_rxSPLIT7_2x_txSPLIT7_2x/executed_command.txt), [run.log](../../results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order/20260731_171901_G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1_rf5250_rxSPLIT7_2x_txSPLIT7_2x/run.log), [analysis/split7_2x/summary.json](../../results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order/20260731_171901_G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1_rf5250_rxSPLIT7_2x_txSPLIT7_2x/analysis/split7_2x/summary.json), [analysis/split7_2x/report.txt](../../results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order/20260731_171901_G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1_rf5250_rxSPLIT7_2x_txSPLIT7_2x/analysis/split7_2x/report.txt)|


**packet_sync 狀態：[UNKNOWN] 直接 runtime valid/sync/TLAST 未保存；[LIKELY] 該次完整 grid＋CRC/BER 成功支持同步／成框功能曾足以服務端到端通訊。** 不能回填 PSS detection timestamp、packet_sync counter 或 ADC RMS。

完整歷史 command（從 `executed_command.txt` 原樣嵌入）：


```sh
# HELIX experiment command
# This file is written before any hardware operation.
# Working directory used by the runner:
cd '/home/lab609/HELIX_Project_My_Develope'
# Exact argv rendered as a shell-safe command:
'/home/lab609/HELIX_Project_My_Develope/build/experiment_runner' '--mode' 'loopback' '--name' 'G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1' '--rf-profile' '5p25-hfb-5to6' '--rf-environment' 'conducted' '--attenuation-db' '20' '--bandwidth' 'high' '--rx-split' '7.2x' '--tx-split' '7.2x' '--mod' 'QPSK' '--n-re' '145' '--code-rate' '490/1024' '--packets' '5' '--warmup-packets' '1' '--ssb-post-load-settle-ms' '10' '--initial-rx-settle-us' '0' '--inter-packet-us' '100' '--rfdc-program-passes' '2' '--rfdc-settle-ms' '100' '--realtime' '--direct-loopback-order' '--expected-rx-bytes' '97440' '--network-interface' 'enp2s0' '--run-note' 'operator confirmed conducted path: 5-6G HFB_DAC_02 -> SMA cable -> 20 dB inline attenuator -> SMA cable -> 5-6G SHFB_ADC_01; antennas disconnected; physical chain unchanged after PASS G03 zero-TX preflight; alternate RX physical port selected for G03; attenuator_id=operator-confirmed-20dB-unlabeled; G03 conducted alternate-RX-port direct-order pilot after PASS zero-TX preflight; operator SD initialization=successful' '--runner-sha256' 'a32b8ec2e66c3026362cb1c5ef7984267576eaed5b4cc5b197e16668e7841b20' '--ssb-sha256' '2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175' '--tx-sha256' 'fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c' '--mat-reference-sha256' '8a371386b7c9e1258d751aedeb7b5a25ce4e886653f219aebc9b653379737262' '--waveform-catalog-sha256' 'c566505e30b5939f1eb3638b685053a14f6ad843fd2bd15a804d3d39a672082e' '--post-decoder-sha256' '69e6a067c6d988cd1de6b4b1a27f8d08ddf1210160ccec742fdc7801fba1eb1d' '--decoder-self-test-sha256' '1760499412afdd2875771da519798c4322968802eef9ab53e15505852475d31f' '--result-root' '/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order' '--require-all-packets' '--boot-session-id' 'G03-20260731-conducted-rewire-operator-confirmed' '--rf-path-confirmed' '--hfb-5to6-path-confirmed'
```


重要反例：同日 **22:58:11** 的 G03 repeat 使用相同 runner、TX、SSB、MAT SHA，但 **0/5、5 receive failures**，六次 Host TX completion；是不同 recorded boot session。反例保存在 [results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order/20260731_225811_G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1_rf5250_rxSPLIT7_2x_txSPLIT7_2x](../../results/operator_campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order/20260731_225811_G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order_pilot1_rf5250_rxSPLIT7_2x_txSPLIT7_2x)。因此 17:19 的 5/5 只代表 pass-once/diagnostic feasibility。較早 2.4 GHz RX6 的 20/20、20/20、19/20（59/60）也只屬 historical reference，不能拿來替代本主線 baseline。

## 4. Current Failing Case

**代表性 case：2026-09-08 20:36:33–20:36:34，corrected-wiring Campaign A RETEST_01。** Owner checkpoint 原文為「接線已修正，已重新冷開機，仍是既有 golden BOOT」；保留既有 20 dB，source 是 owner attestation。


|Evidence | Path|
| --- | --- |
|manifest.json | [results/operator_campaigns/exact4900_campaign_a_retest_01/manifest.json](../../results/operator_campaigns/exact4900_campaign_a_retest_01/manifest.json)|
|run.log | [results/operator_campaigns/exact4900_campaign_a_retest_01/run.log](../../results/operator_campaigns/exact4900_campaign_a_retest_01/run.log)|
|executed_command.txt | [results/operator_campaigns/exact4900_campaign_a_retest_01/executed_command.txt](../../results/operator_campaigns/exact4900_campaign_a_retest_01/executed_command.txt)|
|transport/Packet_0_transport.json | [results/operator_campaigns/exact4900_campaign_a_retest_01/transport/Packet_0_transport.json](../../results/operator_campaigns/exact4900_campaign_a_retest_01/transport/Packet_0_transport.json)|
|stage_evidence.json | [results/operator_campaigns/exact4900_campaign_a_retest_01/stage_evidence.json](../../results/operator_campaigns/exact4900_campaign_a_retest_01/stage_evidence.json)|
|budget.jsonl | [results/operator_campaigns/exact4900_campaign_a_retest_01/budget.jsonl](../../results/operator_campaigns/exact4900_campaign_a_retest_01/budget.jsonl)|
|offline_analysis_001/receipt.json | [results/operator_campaigns/exact4900_campaign_a_retest_01/offline_analysis_001/receipt.json](../../results/operator_campaigns/exact4900_campaign_a_retest_01/offline_analysis_001/receipt.json)|
|owner physical checkpoint | [research/exact4900_campaign_a_retest_01/physical_checkpoint.json](../../research/exact4900_campaign_a_retest_01/physical_checkpoint.json)|
|merged stdout/stderr + exit2 | [research/exact4900_campaign_a_retest_01/live_process_initial.json](../../research/exact4900_campaign_a_retest_01/live_process_initial.json)|


Exact command，cwd=`/home/lab609/HELIX_Project_My_Develope`：


```sh
'research/exact4900_campaign_a_retest_01/builds/build_001/campaign_a' '--execute-approved' 'fd71ee100902d1b56fa8d0802ff7da1673e88c3bb4d86c619007d02b9d512343'
```


**stdout/stderr 保存方式：** outer tool receipt 只保存合併的 `result.output`，沒有可恢復的獨立 stdout/stderr stream；不能聲稱 stderr 為空。以下為 `live_process_initial.json` 的完整 merged output，process exit code **2**。`run.log` 不含最後一行 STREAMER_DEBUG，所以兩份證據都需保留。


```text
Connected to platform with version: 1.0
RFDC programming pass 1/1 completed.
RFDC raw readback passed: DAC NCO=0x3F02AAAAAAAA, ADC NCO=0xC0FD55555556, ADC paired NCO=0xC0FD55555556, ADC calibration=Mode2, NCO events DAC=tile, ADC pair=tile/tile.
PL configuration readback passed for 28 acquisition/streaming registers, including TX/RX BW_MODE, SSB timing, OFDM, grid insertion, AGC and packet buffer settings.
Requested RF profile 4p9-hfb-4to5: center=4900 MHz, Nyquist=1 (odd), XM655 path=HFB-4TO5 4-5 GHz; DAC(0,0) NCO=4900 MHz, ADC(2,0) NCO=-4900 MHz.
RFDC commands are fire-and-forget; raw register readback is the host-side verification boundary.
RX LDPC register receipt passed before TX: verification 0 (post_digital_and_rfdc_configuration), 11/11 addresses stable across two reads and equal to the host-computed image.
SSB LBM length readback passed before TX: 0x0006007E.
Stale UDP queue preflight passed: pre-bind queue was empty and newly bound data/metadata sockets contained zero datagrams.
Campaign TX completed index=-1
Campaign TX completed index=0
STREAMER_DEBUG: data receive failed: status=timeout_no_data bytes=0/97440
```



|Metric | Actual|
| --- | --- |
|RXpacket count | 0 complete；attempted1measured，requested5；後4未發；不能寫成5個獨立CRCfail|
|RXbytes/datagrams | 0/97440 bytes；0/12 datagrams；datagrams=[]|
|timeout | SO_RCVTIMEO200ms；receiveAPI含arm耗207327367ns=207.327367ms；errno11；desynchronized=false|
|TXtime | measured transmit()223655ns；TXreturn→receiveAPIstart16266ns；不是DAC latency|
|NIC measured delta | rx_packets2/rx_bytes120；tx_packets14/tx_bytes98072；rx_dropped/rx_errors/rx_missed_errors/rx_fifo_errors/tx_dropped/tx_errors全0；NIC packet包含控制流，不是2個data grid|
|socket overflow | SO_RXQ_OVFL enabled，start/end/delta0；沒有任何data datagram ancillary samples，不能據此證明整段零丟包|
|CRC/BER | unavailable；無完整grid進decoder，不是CRC FAIL，也不是BER0|


**timeout 發生層：** `Hardware::receive_and_preserve()` → `streamer::receive/arm_receive/collect_armed_receive()` → data socket `recv_exact_datagrams()` → Linux `recvmsg(MSG_TRUNC)` 回 EAGAIN/EWOULDBLOCK（errno11），在任何 data datagram 前超時，因此分類 `timeout_no_data`。這是 **Host data UDP socket 層** timeout，沒有 firmware timeout、PSS timeout、LDPC timeout 或 PL FSM FAIL 的直接記錄。

**RX enable／trigger：** Campaign core 在 priming 後呼叫 `enable_rx()`，再 measured transmit，之後才 `receive()` 發 `triggerRX`。`transmit` 與 `receive` 路徑走到 data syscall，配合 code path 可支持 trigger ACK 已被 Host 接受；`enableRX1` 是 no-ACK fire-and-forget，沒有當時 DATA3 readback。Firmware `triggerRX` 先清 stream control、等 1 µs、寫長度、送 ACK，再設 bit31；`triggerTX` 更是先 ACK 再清 control、等 1 µs、寫長度、設 bit30。ACK 不證明 arm 已跨 CDC，Host TX completion 也不證明 DAC 已完成。Transport 中 arm/enable timestamps=0 是 adapter 未記錄的 sentinel，**不是 arm=0 或未呼叫的證據**。

**GPIO／reset：** RETEST_01 只有 owner cold-boot＋constructor version1.0＋API/source reset 順序，沒有同時的 GPIO pulse 或 PL reset endpoint trace。9 月 9 日的 GPIO末態 PASS 與 paced route PASS 是另一次 lifecycle，不能追認 RETEST_01 當時的 reset、route active state 或 enable 生效。

**PSS／packet_sync：** `stage_evidence.json` 明列兩者 unavailable；CFO／energy／CE metadata 均未啟用，沒有 ADC raw-IQ。RX8 沒有執行，且 RX8 本身在 packet_sync 後，並非 pre-PSS ADC monitor。No-data 不能解讀為「確定 PSS 沒找到」。

其他失敗的用途：9 月 8 日 20:22 原 Campaign A 同樣 0 bytes/0 datagrams，但 owner 隨後回報錯接線，分類 **SETUP_CONFOUNDED**，不算正確接線第二個 replicate。7 月 29 日 4.95 GHz/BW_LOW/OTA RX6 0/5 與 RX8 0/1，以及 7 月 30 日 2.4 GHz/BW_LOW/conducted RX8 no complete slot／某次 20-byte datagram，支持 BW_LOW 歷史停用有實證；它們不是 exact4900 conducted 的同設定重跑，20 bytes 也不能換算成模擬的一個 packet_sync valid。

## 5. Delta From Last Known Good

**本節比較 G03 17:19 success → RETEST_01 failure。這不是單變因 A/B，不能直接推 root cause。** SAME 僅用於有欄位或 byte 證據的相同項；不以「沒有修改 source」推論 active image/state 相同。


|Category | LKG → source setting | Current failing setting | Classification / consequence|
| --- | --- | --- | --- |
|Software | Git6985cc0…且runner/streamer dirty | Git4439a768…＋isolated Campaign source snapshot | DIFFERENT；非clean-commit regression pair|
|Host configuration / scheduler | --realtime request；effective scheduler未保存 | realtime=false；SCHED_OTHER0／CPU0–19 | DIFFERENT request；LKG實際scheduler UNKNOWN|
|Host network | 192.168.5.128/enp2s0；control10000/data10001；MSS8192/IFG819 | 同明列endpoint/interface/ports/MSS/IFG | SAME 這些欄位；完整OS/NICstate UNKNOWN|
|PHY | BW_HIGH、SCS240kHz、nominal417.6MHz | BW_LOW、SCS30kHz、nominal52.2MHz | DIFFERENT；x8/filter及valid cadence有差|
|PHY modulation/n_re/rate/splits | QPSK、145、490/1024、TX7.2x→RX7.2x | QPSK、145、490/1024、TX7.2x→RX7.2x | SAME|
|PHY register delta | TXBW/RXfilter/RXCFO=0；RXSSBword0x78E0 | TXBW/RXfilter/RXCFO=1；RXSSBword0x78E1 | DIFFERENT 這4word；其他24PLword SAME（本輪manifest逐址比較）|
|PHY timing / grid config | delay10447、RXOFDM00392190/00766099、TXOFDM003890C8/00026B66 | delay10447、上述OFDM words相同 | SAME readback；不代表BW實際時域相同|
|RF configuration | 5250MHz、HFB5–6 DAC02→SHFB_ADC01（原run-note名稱） | 4900MHz、HFB4–5 DAC01→ADC01 | DIFFERENT carrier/balun routing；未量analog equivalence|
|RF NCO | DAC+5250/ADC−5250；folded±1317.84；actual55CBFFFFFFFF/AA3400000001 | DAC+4900/ADC−4900；folded±967.84；3F02AAAAAAAA/C0FD55555556 | DIFFERENT；RFDC Fs3932.16、tile/block、odd、Mode2 SAME|
|RF initialization | 2passes×Nyquist/NCO各100ms＝400ms | 1pass×各100ms＝200ms | DIFFERENT|
|conducted/attenuation | conducted、20dB owner nominal | conducted、20dB owner nominal | SAME名目条件；實物serial/S21是否相同 UNKNOWN|
|BOOT / firmware | boot_image_sha256空；note SD initialization=successful；fresh_boot_confirmed=false | owner golden/coldboot attestation；hostBOOT SHA已pin | UNKNOWN byteidentity相同性；不得標SAME|
|RTL / bitstream | deployed internal RTL/bit SHA未記錄 | golden archivedbit可追溯；active attested | UNKNOWN deployed equivalence；已核對相關current vs oldGit source SAME（見下）|
|decoder | analyze_runner_split7_2x.m SHA69e6…；selftest1760… | 相同analyzer/selftestSHA；F無完整grid所以未decode | SAME decoder bytes；MATreference不同；不是已比較兩次BER|
|runner | build/experiment_runner SHAa32b…，generic direct-loopback CLI，1＋5全執行 | isolatedcampaign_a SHA477c…，ledger/max1process/首fail停止，actual1＋1 | DIFFERENT binary/control wrapper/stop rule|
|packet framing | TX/RX97440；24360complex；14×1740；12frags；I0 I1 Q0 Q1 | 同明列shape/packing，11×8192＋7328 | SAME expectedcontract；actual LKG5grids，F0|
|TX/SSB payload | SSB262045…、TXfa1fe8…，freq-grid檔案 | 相同textSHA與載入bytes；path改到TX_data_BW_LOW_4P9 | SAME payload，不是time-domain waveform SAME|
|initialization order | digital→SSB→RFDC2pass/readback→10msguard→prime→enableRX→measured | digital→RFDC1pass/readback→11LDPCreceipt→SSB/lengthread→queuebarrier→prime→enableRX→measured | DIFFERENT；direct_loopback_order true→false|
|SSB / RX settling | SSB post-load10ms；initialRXsettle0µs | SSB post-load0ms；initialRXsettle0µs | DIFFERENT SSB guard；SAME RX addedsettle|
|priming / measured arm | 1 TX withRXdisabled；enableRX後立即TX，再triggerRX | 1 TX withRXdisabled；enableRX後立即TX，再triggerRX | SAME high-level acquisitionorder；實際PL/DAC gap UNKNOWN|
|reset behavior | no perpacketrearm/reinit/reconfig；armbeforeTX=false；reset時域未量 | 相同flags；owner coldboot，失敗cleanupdisableRX；9/9才有另次GPIO末態 | SAME API功能旗標/firmwaresource；dynamicstate/pulse UNKNOWN|
|MSS / IFG / IFS / gap | UDP8192/819；radio34359738367/0；TXIFS0；measuredgap100µs | 以上值全部相同；F在gap前已fail | SAME requested值；不假造measured間隔實現|
|metadata / startup | CE/energy/CFO false；0startupvisible | CE/energy/CFO/preCE false；0startupvisible | SAME共同欄位；F未用新preCE特性|
|readback / provenance | 28PL/RFDC；無SSBlength與LDPC11雙讀、BOOT SHA空 | 增加SSB length、LDPC双讀、stalequeue/approval/ledger | DIFFERENT可觀測性/控制時序；不等於PHY payload變動|


### 精確 artifact delta


|Artifact | LKG SHA256 | F SHA256 | Delta|
| --- | --- | --- | --- |
|runner_sha256 | `a32b8ec2e66c3026362cb1c5ef7984267576eaed5b4cc5b197e16668e7841b20` | `477cba8cedfe0847670b0734c71756f793b29a453ad0e4ccb62cae989f14a054` | DIFFERENT|
|ssb_sha256 | `2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175` | `2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175` | SAME|
|tx_sha256 | `fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c` | `fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c` | SAME|
|mat_reference_sha256 | `8a371386b7c9e1258d751aedeb7b5a25ce4e886653f219aebc9b653379737262` | `1c8d4efc12c51062ea94f7ceb9ba7ceee32eb0914c479ad931f41d43a1d65336` | DIFFERENT|
|waveform_catalog_sha256 | `c566505e30b5939f1eb3638b685053a14f6ad843fd2bd15a804d3d39a672082e` | `152f4b5b0643313b6ca7d6e25b387687b25a2472ad2cb2a4eb3a4a5195f323a2` | DIFFERENT|
|post_decoder_sha256 | `69e6a067c6d988cd1de6b4b1a27f8d08ddf1210160ccec742fdc7801fba1eb1d` | `69e6a067c6d988cd1de6b4b1a27f8d08ddf1210160ccec742fdc7801fba1eb1d` | SAME|
|decoder_self_test_sha256 | `1760499412afdd2875771da519798c4322968802eef9ab53e15505852475d31f` | `1760499412afdd2875771da519798c4322968802eef9ab53e15505852475d31f` | SAME|


原始 TX frequency-grid bytes 相同不代表 time-domain waveform 相同：BW 路徑、sample rate interpretation、插值、RFDC／NCO 會改變實際波形。MAT 不同是 SCS/reference semantics 的已知差異，不能只凭 hash 不同判定 encoder/decoder mismatch。

### Source 與 deployed image 必須分開

本輪直接把 LKG 記錄的 Git object `6985cc0…` 與 current worktree bytes 比較：`cmd_parser.c`、`tx_driver.c`、`rx_driver.c`、`rfdc_driver.c`、`lib/cmd_manager.cpp`、`packet_sync.vhd`、`udp_stack_64b_top.v`、`packet_fragmentation.v`、`stream_manager_top.v`、`rx_controlled_buffer_v1_0.v`、LOW filter wrapper、`OFDM_demod_TOP_v3.vhd` 及 Host analyzer **SAME**。`radio_control.cpp`、`streamer.cpp`、`udp_transport.cpp`、`ldpc_configuration.cpp`、generic runner 則有 commit-to-HEAD 差異。

但 LKG manifest 當時已標 `experiments/experiment_runner.cpp`、`lib/streamer.cpp`、`include/streamer.h` 等 dirty，所以 **Git commit diff 不等於 LKG runtime binary 的完整 source delta**；其已 pin 的 binary SHA 比 commit 更直接。Current Campaign build snapshot 是更完整的當次來源證據；本輪再確認 current `radio_control.cpp`、`streamer.cpp`、`udp_transport.cpp`、`cmd_manager.cpp`、generic runner、`campaign_a.cpp` 與 `campaign_a_core.hpp` 七項全部與該snapshot逐byte相同。`fpga/HELIX.tcl`、LDPC observability、packetizer 的 tracked historical changes 也確實存在於 HEAD，不可因本輪只見文件 dirty 就說歷史 RTL 從未改過；這些未證明部署到 frozen golden。

LKG→HEAD 已核對的 relevant source diff stat（供定位，不當成 LKG binary 精確重建）：


```text
 experiments/experiment_runner.cpp                  | 4720 +++++++++++++++++++-
 fpga/HELIX.tcl                                     |   12 +-
 .../5G_TESTBED/LDPC_DECODER_V2_5G_IP/component.xml |    8 +-
 .../src/LDPCdecoder_AXI_LITE.vhd                   |   91 +-
 .../src/LDPCdecoder_top_v2.vhd                     |  250 +-
 .../src/LDPCdecoder_top_v2_tb.vhd                  |   27 +-
 .../src/LDPCdecoder_top_v2_wrp.vhd                 |   95 +-
 .../LDPC_DECODER_V2_5G_IP/src/constraints.xdc      |    8 +
 .../packetizer_RT/src/CHAN_FIFO_2/CHAN_FIFO_2.xci  |    2 +-
 .../packetizer_RT/src/PACKETIZER_AXI_LITE.vhd      |    1 -
 lib/ldpc_configuration.cpp                         |   60 +-
 lib/radio_control.cpp                              |   64 +-
 lib/streamer.cpp                                   |  155 +-
 lib/udp_transport.cpp                              |   46 +
 14 files changed, 5142 insertions(+), 397 deletions(-)
```


9 月 4–9 日 research 的 gap-hold、delay10392、single-PSS、demux selected-ready、SSB cleanup／transaction candidates 皆是隔離研究產物，**不屬 RETEST_01 production 變更**。最新 actual-TX→RX idle replay 使用 demux candidate＋packet_sync candidate＋10392；它的 PASS 不能拿來消掉 production 的已知風險。

## 6. Evidence Already Established

每項只對其明示範圍成立；LIKELY/UNKNOWN 是對證據的邊界註記，不是補寫未量到的事件。

| ID / tag | 已建立的事實或證據界線 | 依據 |
| --- | --- | --- |
| E01 [PROVEN] | Corrected RETEST_01 首筆 data socket 0 bytes/0 datagrams；1 prime＋1 measured 後 fail-stop，CRC/BER unavailable。 | F manifest、transport、budget、merged process output |
| E02 [PROVEN] | 當次 RFDC／28PL／11LDPC/SSB length readback PASS。 | F manifest；只限 register bank |
| E03 [PROVEN] | 9/9 GPIO DATA3 依 disable/init/disable 變為 BD/B8/B8；route02 49 unique registers、MI shadows、NCO及B8 guards全部匹配。 | GPIO／route VERIFICATION.json＋transactions/network.trace |
| E04 [UNKNOWN] | RETEST_01 的 physical TX/RX samples、PSS、packet_sync、active switch data-flow、PL reset pulse未量到；9/9配置讀回不补足。 | stage_evidence.json；route02 limitations |
| E05 [PROVEN] | Source LOW HBF/repacker 合法輸出 1 word/8 clocks；production packet_sync 任一 invalid clock 走 else 將 lock置1。Unit／shadow fixture在 PSS 成立時只剩1 valid/1 sync/0 TLAST。 | packet_sync.vhd:168–204；FILTER wrapper:281–316；reset/shadow reports |
| E06 [PROVEN] | 同一 R4-host fixture 只改 invalid-cycle hold lock，11 upstream streams 不變；packet 1/1/0→15474/1/1，建立局部干預因果。 | gap_hold_ab/REPORT.md＋A/B artifacts |
| E07 [LIKELY] | BW_LOW packet_sync 是 live no-data 的高優先候選；RX7.2x仍走此 frontend。 | E05/E06＋archived HWH/source topology；缺 deployed internal RTL/live cadence對應 |
| E08 [PROVEN] | Candidate＋10447 的 fixture 有名義 −111 sample phase；僅 delay→10392 得 −1，CP越界改善但0 TLAST未解；遮後續PSS才完成15474-word counter。 | delay_10392/REPORT.md；frame_contract_ifs/REPORT.md；均非production修復 |
| E09 [PROVEN] | Packet TLAST不直接控制OFDM／UDP成框：OFDM看sync bit與counter，fragmenter看transfer-size/MSS。 | OFDM wrapper/core、packet_fragmentation.v；不能單由0 TLAST推論0 datagram |
| E10 [PROVEN] | 完整 candidate grid經actual RX switch/buffer/CDC/fragmenter，early與晚於grid結束才arm皆97440 bytes／12 fragment TLAST、payload exact。 | exact4900_rx_export_replay/REPORT.md、runs/replay_003；MAC前、固定fixture |
| E11 [PROVEN] | TX demux selected RF port下，另一PS port的no-match使upstream ready無條件為1；actual prefix late-arm丟66words/528bytes，剩96912bytes且0slotTLAST。 | udp_stack_64b_top.v:422；tx_path/PREFIX_SUPPLEMENT.md；非FIFO overflow |
| E12 [PROVEN] | 固定同一 late-arm fixture只改ready式中的OR→AND，恢復97440bytes/1slotTLAST，各stage bytes exact。 | demux_candidate/REPORT.md；selected_ready_001 |
| E13 [LIKELY] | TX ACK-before-arm＋demux條件可形成live ingress race候選；[UNKNOWN] RETEST_01是否真的payload先到。 | golden triggerTX disassembly；Host streamer；沒有live ready/arrival timestamp |
| E14 [PROVEN] | TX7.2x selected route繞過SSB_LBM/grid builder；pinned TX grid本身含127-bin nrPSS(0)，PSS與separate SSB bit-exact。 | tx_history/REPORT.md；grid_pss.json；route02 shadow吻合但不是sample trace |
| E15 [PROVEN] | Actual firmware source的unsigned recv failure=1被loadSSB `<0`吞掉；DMA busy timeout後仍success；parser無table sentinel/未以長度界定，合法命令也能越界掃描。隔離fault/sanitizer tests及archived golden instructions支持。 | software_audit/REPORT.md、SUPPLEMENT_SSB_*、golden PT_LOAD lineage |
| E16 [UNKNOWN] | 上述firmware faults是否在RETEST_01觸發；尤其TX7.2x bypass不支持直接把loadSSB fault當成「TX缺PSS」。隔離cleanup/transaction candidate未部署。 | E14/E15；SSB transaction audit |
| E17 [PROVEN] | Actual TX candidate兩slot replay第二slot完整；FIR history只改前0–182中的172 complex samples，index183起與cold相同；idle bus非零，TLAST比最後valid早37RFclocks。 | helix_tx_priming_measured_replay/REPORT.md；無RFDC/analog模型 |
| E18 [PROVEN] | 將同一兩slot全clock IQ的invalid payload歸零，RX shadow兩次PSS/CFO與packet control相同；首frame尾8words不同，但actual FFT/crop首97440-byte grid完全相同。 | helix_tx_idle_rx_shadow＋helix_idle_ofdm_grid_replay reports；使用未部署candidates/10392 |
| E19 [UNKNOWN] | Idle能量、AGC、analog path或RF image是否影響live；E18只降低該理想數位fixture首grid污染假說。第二frame觀測窗不足不能判frame failure。 | E17/E18的scope與截斷記錄 |
| E20 [PROVEN] | G03成功5/5 CRC/BER0與同hash G03晚間0/5並存；G11 BW_HIGH early-RX-arm1ms仍0/5。 | 歷史manifest／analysis／G11 receipt；不支持用BW_LOW-only或late-RX-arm-only解釋全部歷史 |
| E21 [PROVEN] | Archived golden文件身份可追溯，current source/generated IP存在XCI register-slice=0而saved wrapper=1差異；simulation已固定XCI0來源。 | topology_provenance.md；[UNKNOWN] golden内部实现参数等价尚未闭合 |
| E22 [UNKNOWN] | Analog level、ADC clipping、wanted 4.9GHz image、LPF/其他filter实际response及clock品质没有当次量测。名目20dB与register PASS不能排除这些。 | hardware_audit/REPORT.md；无可用外部量测端记录 |

## 7. Hypotheses Matrix

下表的 Next Discriminating Test 是各假說所需的判別證據，**不是排程或測試清單授權**；本次只在 §13 推薦一個下一步。

| Hypothesis | Supporting Evidence | Contradicting Evidence | Current Status | Next Discriminating Test |
| --- | --- | --- | --- | --- |
| Host UDP loss | Data socket收不到資料，無per-frame wire sequence ID可追蹤 | 六NIC error/drop deltas=0，receive buffer134217728，沒有partial/wrong-size/source/truncation；LKG同MSS可收 | [UNKNOWN] 證據不足以全排除；目前沒有drop正證 | 同一measured窗口的wire capture與socket receipt對照；wire有12完整fragments而socket無才支持Host邊界 |
| RF level / analog path | 無RF burst／ADC IQ，只有20dB nominal與owner接線；高zone/image/level未量 | 接線已修正；G03高頻成功及owner另平台同port成功降低永久硬體死路疑慮，條件不同 | [UNKNOWN] 仍是live大缺口 | §13 的ADC-input RF IQ/burst觀測 |
| NCO / RFDC | API fire-and-forget，未直接量actual latch/clock/RF image | RETEST與route02 48-bitNCO、Mode2、mixer/readback一致 | [PROVEN] programming值正確；[UNKNOWN] physical作用 | 在固定NCO下取得wanted-band RF波形及image資訊，而非再讀同一值 |
| GPIO reset | route01初值FFFFFFFF；LBM bits reset後仍0x38 | 9/9 disable/init使DATA3按預期BD/B8/B8，非固定全1 | [PROVEN] PS output末態作用；初值writer/live時序[UNKNOWN] | 同步看GPIO輸出與PL reset endpoint；只有PS值改不代表PL接收 |
| PL reset | RAM/valid部分未reset；reset-assert edge曾crop輸出2拍 | Controlled resets後部分離線fixture可repeat；沒有livepulse evidence | [UNKNOWN] live；[PROVEN] source retained-state風險 | 相同資料/reset stimulus下觀察既有reset endpoint及首accepted beat，不能把GPIO讀回代替此觀測 |
| stale FPGA state | 同static artifacts success/fail；FIR/RAM/valid有history；LBM仍有retained bits | Owner cold boot後仍fail，降低「只靠前次未coldboot」解释；12/12repeatable failure也可能是deterministic logic | [UNKNOWN] 不是已證root cause | 同一input/reset契約的cold-vs-dirty局部trace，區分state依賴與固定gap缺陷 |
| packet_sync | E05/E06合法gap→lock→frame截斷局部因果；RX7.2x共用 | Deployed内部未等價；BW_HIGH也有no-data；packet TLAST不是唯一frame criterion | [PROVEN] source mechanism；[LIKELY] live candidate | 取得deployed PSS入口valid/sync和packet輸出word count，對上1/8cadence及frame截斷 |
| PSS timing | Delay10447 candidate名義−111；history/threshold可受idle影響 | TXgrid含正確PSS；shadow實際accepted PSS；delay10392單獨不解gap | [UNKNOWN] live detector/alignment | 固定TX/config觀察pre-PSS IQ與acceptedPSS時間；首要確認輸入确实存在 |
| BW_LOW downsampling/filter path | HIGH→LOW是實際delta；LOW導出sparse-valid；7月多carrier LOW無完整slot | Vendor-filter/actual-TX數值reference有局部PASS；無live HBF IQ | [PROVEN]合法cadence；[UNKNOWN]实际ADC/HBF | 同一IQ逐層accepted stream/count核對，不能用filter output valid gap本身當錯誤 |
| RX stream length / packet size | 固定length若不匹配可能等待永遠未到齊資料 | SAME 97440、12frags/MSS8192，PLreceipt正確，RX export early/late皆PASS；本次不是partial timeout | [LIKELY] 靜態Host長度不匹配較低；live來源完整度[UNKNOWN] | 完整grid arrival與MAC前12fragment output對照 |
| RX split decoder mismatch | RX6與RX7.2x輸出格式不同，錯用會錯解 | 本case兩端都是7.2x，same analyzer SHA；0datagrams發生在decoder前 | [PROVEN] 不能以postdecoder解釋本次零資料；未收到grid則decode[UNKNOWN] | 有完整hash-linked grid後才作指定MAT/decoder離線回放 |
| state-machine / crossbar state | TX fragmenter未arm可丟word停SEND；shadow不代表active dataplane；sticky completed會誤導 | route02所有MI/commit吻合；完整gridRX export可行 | [PROVEN]設定receipt；[UNKNOWN]live handshake/FSM | TX ingress接受字數／slot_processed與stage完成觀測；不要只讀sticky completed |
| initialization order | LKG SSB→RFDC2passes→10ms；F RFDC1pass→SSB→readbarrier→0ms；scheduler也不同；no-ACK/early-ACK | 相同LKG順序也出現晚間0/5；pacedroute目前成功 | [LIKELY]需保留候選；非充分根因 | 固定其他条件只改变一个明确guard/arm相对时刻，并取得payload accepted证据 |
| TX ingress demux / late TX arm | E11/E12単变因prefix與ready修正式因果；golden firmwareACK早於arm | live arrival/ready沒量；early fixture與历史成功可通 | [PROVEN]條件性source bug；[UNKNOWN]本次触发 | 同一frozen image下量ACK、arm生效與TXaccepted資料的時序關係 |
| SSB transaction / parser | E15 fault injection、golden instructions有false-success与越界风险 | TX7.2x grid自己含PSS且bypassLBM；未保存live fault | [PROVEN]firmware缺陷；[UNKNOWN]主線副作用 | 固定合法命令/SSB数据核对completion/error/DDR/DMA状态，不能用length代payload |
| TX idle / FIR retained history | 非零idle bus、warm/cold前172samples差異 | actual idle A/B在ideal RX兩次PSS相同、第一grid相同 | [PROVEN]局部history；[UNKNOWN]RF/AGC影响 | §13觀測包含priming到measured的全clock RF IQ與idle，不能只量平均power |

## 8. Current Fault Boundary

**最後確定正常的是 Host artifact／命令執行與部分控制面 readback，不是 ADC、PSS 或 packet_sync。第一個沒有資料面正常證據的是實板 TX ingress 接受完整 payload／完成 TX slot。** 即使只畫 RX，RX_ENABLE 的命令送出也不能當作 ADC 開始輸出正確 IQ 的 PASS。

以下 PASS/FAIL 嚴格限定 **RETEST_01**；9/9的補充單獨列出：

```text
Host command / pinned TX grid                           PASS
  → ARM command parser（已回覆的version/readReg/trigger） PASS（不保證每個no-ACK命令）
  → AXI config register bank                            PASS（RFDC/28PL/11LDPC/SSB length）
  → TX trigger ACK / Host send                           PASS（API邊界）
  → FPGA TX ingress accepted full grid                   UNKNOWN ← 最早未閉合的資料面
  → TX fragmenter / buffer / actual switch / OFDM / FIR   UNKNOWN
  → DAC / actual 4.900 GHz conducted RF / ADC input       UNKNOWN
  → RX enable effective / ADC samples                    UNKNOWN
  → AGC / CFO correction / downsampling                   UNKNOWN
  → PSS / CP / CFO estimate                              UNKNOWN
  → packet_sync valid / sync / frame                     UNKNOWN
  → OFDM FFT/crop complete RX7.2x grid                    UNKNOWN
  → RX split switch / buffer / export / UDP generator     UNKNOWN
  → Ethernet delivery                                   UNKNOWN
  → Host data socket receives 97440 bytes/12datagrams     FAIL（timeout_no_data，0/0）
  → Host decode / CRC / BER                              UNKNOWN（未執行、無輸入）
```

9/9補充 pipeline：`Host command → ARM handled command → AXI config/readback → GPIO DATA latch／MI shadow+commit` **PASS_CONFIG_ROUTE_READBACK_ONLY**；`RX_ENABLE=0` 是該 checkpoint 的正確停用目標，不能畫成 live RX PASS。`GPIO output → reset/enable經PL CDC → consumer FSM → samples` 仍 UNKNOWN。9/9沒有payload，不能把沒有grid標FAIL。

另有兩條 **offline** 已定位局部 FAIL：`TX selected-ready demux → fragmenter`（late-arm fixture丟528B）；`LOW sparse-valid → production packet_sync`（gap relock只出1beat）。它們不是上面 live pipeline 的直接FAIL標記；圖中保留 UNKNOWN 才能防止 second opinion 被未證明的歸因誤導。

## 9. Files That Matter

短名 **F** 指 §4 RETEST_01 結果目錄，**L** 指 §3 G03 17:19 結果目錄。以下只保留影響本次定位的路徑；line numbers 是此次 worktree 的定位。Archive HWH/ELF 指向現存 audit 的定位／hash，不假造repo中不存在的unpacked workspace。


|path | purpose | relevant functions / signals / line numbers|
| --- | --- | --- |
|[docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md](../../docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md) | 現行主線與歷史sequencing優先權 | §1–4；RX6 frozen／RX7.2x主線；9/8更新|
|[docs/HELIX_A1_DELIVERY_AND_B1_RUNBOOK_20260903.md](../../docs/HELIX_A1_DELIVERY_AND_B1_RUNBOOK_20260903.md) | B1/BW_LOW風險與受控campaign契約 | §5.1、§8.1；最新RETEST更新|
|[research/exact4900_campaign_a_retest_01/contract.json](../../research/exact4900_campaign_a_retest_01/contract.json) | 固定RF/PHY/grid/reset/priming/count | rf / phy / sequence / grid / risk keys|
|[research/exact4900_campaign_a_retest_01/campaign_a.cpp](../../research/exact4900_campaign_a_retest_01/campaign_a.cpp) | 實際執行adapter；不等同generic runner main | 161–177 preflight；179–225 TX/enable/receive/cleanup；258 main|
|[research/exact4900_campaign_a_retest_01/campaign_a_core.hpp](../../research/exact4900_campaign_a_retest_01/campaign_a_core.hpp) | fail-stop、TX預留、priming/measured lifecycle | 90–110 reserve_tx；129起 acquire|
|[research/exact4900_campaign_a_retest_01/builds/build_001/source_snapshot](../../research/exact4900_campaign_a_retest_01/builds/build_001/source_snapshot) | 當次pin過的SDK/runner/header實體來源 | 對照current source避免dirty source追溯錯誤；build_receipt.json在上一層|
|[experiments/experiment_runner.cpp](../../experiments/experiment_runner.cpp) | 共享digital/RFDC/readback；歷史direct order | 5524 configure_digital_platform；5567 configure_rfdc_platform；5599 configure_platform；5750–5763 order；5826 prime|
|[lib/radio_control.cpp](../../lib/radio_control.cpp) | RX length、固定delay、BW/OFDM設定 | 244 enable_rx_radio；251–284 get_num_of_rx_bytes；287–315 update_config_parameters；429 initPlatform cmd|
|[lib/streamer.cpp](../../lib/streamer.cpp) | Host trigger ACK與payload/arm/receive邊界 | 100 triggerTX；112 triggerRX；135 load_SSB_data；155 transmit；175 arm_receive；218 recv_exact/失敗清payload|
|[lib/udp_transport.cpp](../../lib/udp_transport.cpp) | 精確datagram與timeout分類 | 76–80 SO_RCVTIMEO；291–309 recvmsg/timeout_no_data/partial；include/udp_transport.h:144 default200000µs|
|[arm_baremetal_app/cmd_parser.c](../../arm_baremetal_app/cmd_parser.c) | read/write/init与parser越界風險 | 25–40 cmdtab；46–57 initPlatform；60–75 AXIread/write；cmdParse後段|
|[arm_baremetal_app/gpio_driver.h](../../arm_baremetal_app/gpio_driver.h) | GPIO pin mapping；不得混DATA latch与input | 16–24 bankoffset78／TXreset0/RXreset1/LBM2–5/RXenable6|
|[arm_baremetal_app/tx_driver.c](../../arm_baremetal_app/tx_driver.c) | TX7.2x route、SSB load、ACK-before-arm | 38–44 route；67–73 2µsreset；133–175 loadSSB；179–190 triggerTX|
|[arm_baremetal_app/rx_driver.c](../../arm_baremetal_app/rx_driver.c) | RX enable/reset、split、RX trigger | 12–20 enableRX；23–86 changeRXsplit；138–166 triggerRX|
|[arm_baremetal_app/tx_dma_driver.c](../../arm_baremetal_app/tx_dma_driver.c) | SSB DMA timeout回success | 43–54 busy timeout/break/return|
|[arm_baremetal_app/rfdc_driver.c](../../arm_baremetal_app/rfdc_driver.c) | NCO/phase/update request路徑 | 42–71 setNCOfreq；78–93 setNyquistZone|
|[fpga/HELIX.tcl](../../fpga/HELIX.tcl) | canonical拓樸來源、RX共用前端、TX7.2x bypass | 797–813 TXroute；1181–1246 RXroute；1918–1944 RFDC；3037–3049 converters；3070 prog_empty/EMIO（未閉合可用性）|
|[fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_top.v](../../fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_top.v) | TX ingress ready錯誤條件 | 419–430 RF/PS demux，關鍵422|
|[fpga/IP_REPO/stream_manager_1_0/hdl/packet_fragmentation.v](../../fpga/IP_REPO/stream_manager_1_0/hdl/packet_fragmentation.v) | transfer-size/MSS成框、trigger/FSM | 76–104 trigger/reset；128–129 ready；189–199 completion|
|[fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_top.v](../../fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_top.v) | TX/RX arm與CDC/fragmenter接線 | 174–219 TX；273–296 RX init gating|
|[fpga/IP_REPO/rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0.v](../../fpga/IP_REPO/rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0.v) | RX full-slot buffer与ready/SEND/FULL | 123–173；source ready固定1；TLAST/state|
|[fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/packet_sync.vhd](../../fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/packet_sync.vhd) | BW_LOW gap-relock、RAM/reset/frame | 115–147 RAM；168–204 slotCounter/lock；175–176 I-lane syncbit|
|[fpga/IP_REPO/5G_TESTBED/FILTER_DS_x8_v3_1.0/hdl/FILTER_DS_x8_v3_v1_0.vhd](../../fpga/IP_REPO/5G_TESTBED/FILTER_DS_x8_v3_1.0/hdl/FILTER_DS_x8_v3_v1_0.vhd) | LOW HBF/repacker cadence | 281–316 LOW valid route|
|[fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/SSB_TOP_v2_wrp.vhd](../../fpga/IP_REPO/5G_TESTBED/SSB_v3_5G_IP/src/SSB_TOP_v2_wrp.vhd) | PSS→packet_sync的實際接線 | 394–407 packet_sync inputs|
|[fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_demod_TOP_v3_wrp.vhd](../../fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_demod_TOP_v3_wrp.vhd) | OFDM sync/trigger及grid組字 | 277–308；不以packet TLAST直接成框；actualcore同目錄OFDM_demod_TOP_v3.vhd|
|[fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/src/TxUpsampleIFS_top.vhd](../../fpga/IP_REPO/5G_TESTBED/TxUpsampleIFS_5G_IP/src/TxUpsampleIFS_top.vhd) | TXLOW FIR/IFS与RFDC-facing bus | LOW/HIGH selection、readyOut/TLAST；精確數值scope見priming replay source_audit|
|[matlab/analyze_runner_split7_2x.m](../../matlab/analyze_runner_split7_2x.m) | canonical grid/Host decode/CRC/BER | 入口analyze_runner_split7_2x；讀manifest+MAT、unpack I0 I1 Q0 Q1；SHA69e6…|
|[research/exact4900_runtime_route_check_02/REPORT.md](../../research/exact4900_runtime_route_check_02/REPORT.md) | 最新可讀配置/MI shadow/NCO停點 | VERIFICATION.json、run_001/RESULT.json、transactions.jsonl、network.trace；513operations/B8|
|[research/exact4900_gpio_reset_check_01/REPORT.md](../../research/exact4900_gpio_reset_check_01/REPORT.md) | GPIO末態證據及reset界線 | VERIFICATION.json／run_001；DATA3 BD/B8/B8|
|[research/exact4900_runtime_route_check_01/route_audit/REPORT.md](../../research/exact4900_runtime_route_check_01/route_audit/REPORT.md) | golden archived HWH/BSP/switch shadow語義 | AUDIT.json及SOURCE_EXCERPTS.md；source/image identity|
|[research/exact4900_rx_export_replay/REPORT.md](../../research/exact4900_rx_export_replay/REPORT.md) | complete-grid export early/late已通過 | runs/replay_003；topology_provenance.md；MAC前邊界|
|[research/exact4900_rx_export_replay/software_audit/REPORT.md](../../research/exact4900_rx_export_replay/software_audit/REPORT.md) | actual firmware defects與golden lineage | runs/probes_001；SUPPLEMENT_SSB_STATUS_002.md；SUPPLEMENT_SSB_DMA_003.md；golden_lineage_001/lineage.json|
|[research/helix_ssb_transaction_tx_audit/tx_history/REPORT.md](../../research/helix_ssb_transaction_tx_audit/tx_history/REPORT.md) | 歷史成功/失败反例及TX7.2x本含PSS修正 | §2–4；evidence.json；trigger_lineage/REPORT.md|
|[research/helix_ssb_transaction_tx_audit/tx_path/PREFIX_SUPPLEMENT.md](../../research/helix_ssb_transaction_tx_audit/tx_path/PREFIX_SUPPLEMENT.md) | actual TXprefix早/晚arm丟528B機制 | runs/prefix_002與prefix_verification_001|
|[research/helix_demux_ready_upstream_audit/demux_candidate/REPORT.md](../../research/helix_demux_ready_upstream_audit/demux_candidate/REPORT.md) | 只改ready equation的隔離A/B | runs/selected_ready_001/summary.json與candidate_only.patch|
|[research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/REPORT.md](../../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/REPORT.md) | production control→gap-hold候選因果 | 單變因R4-host；full_slot_alignment/delay_10392/、frame_contract_ifs/、ofdm_grid/子目錄|
|[research/helix_rx6_reset_matrix_20260904/REPORT.md](../../research/helix_rx6_reset_matrix_20260904/REPORT.md) | RAM/reset/bubble矩陣（不是RX6live修復） | §6 packet_sync unit matrix；production path/model限制|
|[research/helix_tx_priming_measured_replay/REPORT.md](../../research/helix_tx_priming_measured_replay/REPORT.md) | 實際TXcandidate兩slot/FIR history/idle | simulation/runs/priming_measured_001/{a,b}；actual-TX cold来源见helix_actual_tx_waveform_replay/REPORT.md|
|[research/helix_tx_idle_rx_shadow/REPORT.md](../../research/helix_tx_idle_rx_shadow/REPORT.md) | TX全clockIQ只改idle值→RXshadow | simulation/runs/idle_001；source_audit/grid_pss.json|
|[research/helix_idle_ofdm_grid_replay/REPORT.md](../../research/helix_idle_ofdm_grid_replay/REPORT.md) | idle尾8word差異不進首grid | simulation/runs/grid_002；reference/analysis_001；hardware_audit/REPORT.md保留RF未量限制|


短名對照：**F**＝§4 RETEST_01結果目錄；**L**＝§3 G03 17:19結果目錄。兩者完整path及log/manifest/command連結均在該節，不指向不可取得的外部服務。

## 10. Git State

以下是本輪唯讀檢查的實際輸出。新增交接前與完成後，tracked diff、index diff、HEAD不變；`research/` 原本已untracked，普通short status會折疊整個目錄，不能靠status沒新增一行就說沒有新文件。此次沒有stage、commit、checkout或push。

### `git branch --show-current`

```text
checkpoint/2026-09-04-helix-state
```

### `git rev-parse HEAD`

```text
4439a768135ac33a480bd41ff81d130d798d99b2
```

### `git status --short`

```text
 M docs/HELIX_A1_DELIVERY_AND_B1_RUNBOOK_20260903.md
 M docs/HELIX_RX6_NONDET_001_DEFECT_RECORD.md
 M docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md
 M experiments/campaigns/README.md
?? .vscode/
?? research/
?? results/hardware_validation_20260831/
?? results/hardware_validation_20260901/
?? results/host_analysis_20260723/20260723_095112_153_p06_p07_transient_cfr_comparison/
?? results/host_analysis_20260724/20260724_101218_692_p06_current_0of5_vs_historical_5of5_exact_chain/
?? results/host_analysis_20260901/
?? results/host_analysis_20260902/
?? results/host_validation_20260728/
?? results/host_validation_20260729/
?? results/host_validation_20260730/
?? results/host_validation_20260819/
?? results/host_validation_20260831/
?? results/host_validation_20260901/
?? results/host_validation_20260902/
?? results/host_validation_20260903/20260903_101328_601_rx7_2x_b1_metrics_host_validation/
?? results/host_validation_20260903/20260903_101548_654_rx7_2x_b1_metrics_host_validation/
?? results/host_validation_20260903/20260903_101632_070_rx7_2x_b1_metrics_host_validation/
?? results/host_validation_20260903/20260903_103254_331_rx7_2x_b1_metrics_host_validation/
?? results/host_validation_20260903/20260903_104457_597_rx7_2x_b1_metrics_host_validation/
?? results/host_validation_20260903/20260903_134143_808_b1_metrics_v2_host_validation/
?? results/host_validation_20260903/20260903_134217_721_b1_metrics_v2_host_validation/
?? results/host_validation_20260903/20260903_134316_742_b1_metrics_v2_host_validation/
?? results/host_validation_20260903/20260903_175311_573_exact4900_bw_low_rx7_2x_analyzer_replay/
?? results/host_validation_20260903/b1_host_gate_implementation_v1/prechange_snapshot/
?? results/host_validation_20260903/rx6_ldpc_observability_v1/
?? results/host_validation_20260903/rx6_ldpc_observability_v2_cdc/
?? results/live_validation_20260902/
?? results/manual_constellation_20260727_try1/
?? results/manual_ota/
?? results/operator_campaigns/
?? results/p0_host_validation_20260803/
?? results/p0_host_validation_20260804/
?? results/p0_live_conducted_20260804/
?? results/p0_live_decode_20260804/
?? results/phase1_2_conducted_joint_sweep_20260718/20260818_234804_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep1_rf2400_rxSPLIT6_txSPLIT7_2x/
?? results/phase1_2_conducted_joint_sweep_20260718/20260818_234820_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep1_rf2400_rxSPLIT6_txSPLIT7_2x/
?? results/phase1_2_conducted_joint_sweep_20260718/20260818_234946_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep2_rf2400_rxSPLIT6_txSPLIT7_2x/
?? results/phase1_2_conducted_joint_sweep_20260718/20260818_235007_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep3_rf2400_rxSPLIT6_txSPLIT7_2x/
?? results/phase3_controlled_indoor_ota_20260728/
?? results/phase3_controlled_indoor_ota_20260729/
?? results/phase3_controlled_indoor_ota_4p95_20260729/
?? results/phase3_ota_parameter_sweep_20260730/
?? results/quick_continuous_rx_2p4_qpsk490_20260729/
?? results/rx_observability_20260819/
```

### `git diff --stat`

```text
 docs/HELIX_A1_DELIVERY_AND_B1_RUNBOOK_20260903.md | 174 +++++++++++++++-------
 docs/HELIX_RX6_NONDET_001_DEFECT_RECORD.md        |   2 +-
 docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md       |  22 ++-
 experiments/campaigns/README.md                   |  10 ++
 4 files changed, 153 insertions(+), 55 deletions(-)
```

### `git diff`

完整原樣輸出另存 [WORKTREE.diff](WORKTREE.diff)，不是摘要，也沒有裁切。共 **60402 bytes / 325 lines**；SHA256=`e76581b2003c3238f183815c50d474ea1af64f6efb8c27060883cb71b95d7241`。

此 diff 只涵蓋 **tracked unstaged** 內容；大量既有 untracked research/results 的內容不會進入 `git diff`。`git diff --cached` 本輪另核對為空。上述四個dirty tracked文件是本輪開始前既有改動，未被回寫。Research evidence尚未commit，單獨checkout HEAD不會取得全部second-opinion所需資料；必須保留§9指定檔案及其相對引用。

## 11. Recent Commands

cwd除個別receipt明列外均為 `/home/lab609/HELIX_Project_My_Develope`。以下從已存在command/receipt/report原文摘錄，是已執行且影響結論的命令；不是本輪新執行，禁止複製後當成自動續跑。多個script固定輸出目錄、approval與ledger皆已用完；相同路徑不應覆寫。

**Live RETEST_01（9/8，已terminal）**：exact acquisition命令完整列於§4；其build/validation/analysis歷史命令如下。


```sh
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_campaign_a_retest_01/prepare.py build_001
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_campaign_a_retest_01/test_preparation.py build_001 suite_001
research/exact4900_campaign_a_retest_01/builds/build_001/campaign_a --check-approval research/exact4900_campaign_a_retest_01/LIVE_APPROVAL.json fd71ee100902d1b56fa8d0802ff7da1673e88c3bb4d86c619007d02b9d512343
research/exact4900_campaign_a_retest_01/builds/build_001/campaign_a --execute-approved fd71ee100902d1b56fa8d0802ff7da1673e88c3bb4d86c619007d02b9d512343
/usr/local/bin/matlab -batch "addpath('/home/lab609/HELIX_Project_My_Develope/research/exact4900_campaign_a_retest_01'); finish_analysis('/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/exact4900_campaign_a_retest_01','/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/exact4900_campaign_a_retest_01/offline_analysis_001');"
```


**TX／RX局部replay與idle→grid（9/7–9/9，皆offline）**：每段來源列於命令前；只保留真正执行的命令文字，不將歷史report中的「下一步」當成已完成。

[research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/REPORT.md](../../research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/REPORT.md):

```sh
python3 research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/run_ab.py research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/runs/ab_002
python3 research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/analyze_ab.py research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/runs/ab_002 research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/runs/ab_002/analysis
```


[research/helix_ssb_transaction_tx_audit/tx_path/PREFIX_SUPPLEMENT.md](../../research/helix_ssb_transaction_tx_audit/tx_path/PREFIX_SUPPLEMENT.md):

```sh
PYTHONDONTWRITEBYTECODE=1 python3 research/helix_ssb_transaction_tx_audit/tx_path/run_prefix.py research/helix_ssb_transaction_tx_audit/tx_path/runs/prefix_002
PYTHONDONTWRITEBYTECODE=1 python3 research/helix_ssb_transaction_tx_audit/tx_path/analyze_prefix.py research/helix_ssb_transaction_tx_audit/tx_path/runs/prefix_002 research/helix_ssb_transaction_tx_audit/tx_path/runs/prefix_analysis_001
PYTHONDONTWRITEBYTECODE=1 python3 research/helix_ssb_transaction_tx_audit/tx_path/verify_prefix.py research/helix_ssb_transaction_tx_audit/tx_path/runs/prefix_002 research/helix_ssb_transaction_tx_audit/tx_path/runs/prefix_verification_001
```


[research/helix_demux_ready_upstream_audit/demux_candidate/REPORT.md](../../research/helix_demux_ready_upstream_audit/demux_candidate/REPORT.md):

```sh
python3 research/helix_demux_ready_upstream_audit/demux_candidate/run_matrix.py research/helix_demux_ready_upstream_audit/demux_candidate/runs/selected_ready_001
```


[research/exact4900_rx_export_replay/REPORT.md](../../research/exact4900_rx_export_replay/REPORT.md):

```sh
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_rx_export_replay/prepare_fixture.py research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/runs/grid_003 research/exact4900_rx_export_replay/fixtures/grid_001
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_rx_export_replay/run_export.py research/exact4900_rx_export_replay/runs/replay_003 --fixture research/exact4900_rx_export_replay/fixtures/grid_001
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_rx_export_replay/verify_replay.py research/exact4900_rx_export_replay/runs/replay_003 research/exact4900_rx_export_replay/runs/replay_003/final_verification
bash research/exact4900_rx_export_replay/software_audit/run_probes.sh
bash research/exact4900_rx_export_replay/software_audit/collect_golden_lineage.sh
bash research/exact4900_rx_export_replay/software_audit/run_ssb_status_ab.sh
bash research/exact4900_rx_export_replay/software_audit/run_dma_timeout_ab.sh
```

[research/helix_tx_priming_measured_replay/REPORT.md](../../research/helix_tx_priming_measured_replay/REPORT.md):

```sh
python3 research/helix_tx_priming_measured_replay/simulation/run_waveform.py research/helix_tx_priming_measured_replay/simulation/runs/priming_measured_001 --arms a b
python3 research/helix_tx_priming_measured_replay/reference/validate_two_slot.py --run-dir research/helix_tx_priming_measured_replay/simulation/runs/priming_measured_001/a --output research/helix_tx_priming_measured_replay/reference/validation_a_001
python3 research/helix_tx_priming_measured_replay/reference/validate_two_slot.py --run-dir research/helix_tx_priming_measured_replay/simulation/runs/priming_measured_001/b --output research/helix_tx_priming_measured_replay/reference/validation_b_001
python3 research/helix_tx_priming_measured_replay/audit_two_slot.py research/helix_tx_priming_measured_replay/simulation/runs/priming_measured_001/a research/helix_tx_priming_measured_replay/simulation/runs/priming_measured_001/b
python3 -B research/helix_tx_priming_measured_replay/simulation/test_analyzer.py
```

[research/helix_tx_idle_rx_shadow/REPORT.md](../../research/helix_tx_idle_rx_shadow/REPORT.md):

```sh
python3 -B research/helix_tx_idle_rx_shadow/bridge/build_bridge.py --output research/helix_tx_idle_rx_shadow/bridge/fixture_001
python3 -B research/helix_tx_idle_rx_shadow/simulation/run_rx.py research/helix_tx_idle_rx_shadow/simulation/runs/idle_001
python3 -B research/helix_tx_idle_rx_shadow/independent_check.py research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/raw_idle/rx.csv research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/zero_idle/rx.csv --output research/helix_tx_idle_rx_shadow/INDEPENDENT_CHECK.json
python3 -B research/helix_tx_idle_rx_shadow/threshold_oracle.py research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/raw_idle/rx.csv --output research/helix_tx_idle_rx_shadow/ORACLE_RAW.json
python3 -B research/helix_tx_idle_rx_shadow/threshold_oracle.py research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/zero_idle/rx.csv --output research/helix_tx_idle_rx_shadow/ORACLE_ZERO.json
```

[research/helix_idle_ofdm_grid_replay/REPORT.md](../../research/helix_idle_ofdm_grid_replay/REPORT.md):

```sh
python3 research/helix_idle_ofdm_grid_replay/evidence.py capture
python3 -B research/helix_idle_ofdm_grid_replay/simulation/run_grid_v2.py research/helix_idle_ofdm_grid_replay/simulation/runs/grid_002
python3 -B research/helix_idle_ofdm_grid_replay/reference/analyze_ofdm.py --raw-run research/helix_idle_ofdm_grid_replay/simulation/runs/grid_002/raw_idle --zero-run research/helix_idle_ofdm_grid_replay/simulation/runs/grid_002/zero_idle --raw-source research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/raw_idle/rx.csv --zero-source research/helix_tx_idle_rx_shadow/simulation/runs/idle_001/zero_idle/rx.csv --output research/helix_idle_ofdm_grid_replay/reference/analysis_001
python3 research/helix_idle_ofdm_grid_replay/check_campaign_evidence.py
python3 -B research/helix_idle_ofdm_grid_replay/final_verify.py --analysis research/helix_idle_ofdm_grid_replay/reference/analysis_001/analysis.json --run research/helix_idle_ofdm_grid_replay/simulation/runs/grid_002
python3 research/helix_idle_ofdm_grid_replay/evidence.py verify
python3 research/helix_idle_ofdm_grid_replay/evidence.py seal
```


**9/9 GPIO reset與runtime route（歷史runtime mutations，非本輪執行）**：

[research/exact4900_gpio_reset_check_01/REPORT.md](../../research/exact4900_gpio_reset_check_01/REPORT.md):

```sh
python3 -B research/exact4900_gpio_reset_check_01/check_gpio_reset.py
test ! -e research/exact4900_gpio_reset_check_01/network.trace && strace -ttt -f -s 4096 -xx -e trace=network -o research/exact4900_gpio_reset_check_01/network.trace python3 -B research/exact4900_gpio_reset_check_01/check_gpio_reset.py --execute-approved-reset-only
python3 -B research/exact4900_gpio_reset_check_01/verify_and_seal.py
```

[research/exact4900_runtime_route_check_02/REPORT.md](../../research/exact4900_runtime_route_check_02/REPORT.md):

```sh
python3 -B research/exact4900_runtime_route_check_02/run_config_route.py
test ! -e research/exact4900_runtime_route_check_02/network.trace && strace -ttt -f -s 4096 -xx -e trace=network -o research/exact4900_runtime_route_check_02/network.trace python3 -B research/exact4900_runtime_route_check_02/run_config_route.py --execute-approved-config-route
python3 -B research/exact4900_runtime_route_check_02/verify_and_seal.py
```


**本輪交接實際執行的關鍵唯讀 Git 檢查**：

```sh
git branch --show-current
git rev-parse HEAD
git status --short
git diff --stat
git diff
git diff --cached
git cat-file -t 6985cc0b270301fdb04e16ced30eca29d103911b
git diff 6985cc0b270301fdb04e16ced30eca29d103911b HEAD --stat -- lib arm_baremetal_app fpga matlab/analyze_runner_split7_2x.m experiments/experiment_runner.cpp
```

另外以Python唯讀比對 313 份results manifests、5份LKG raw packet hash、current BOOT/runner/source hashes及run snapshots；沒有呼叫experiment runner、simulation runner、板端readReg或網路連線。文件格式／引用完整性核對不算新的通信實驗。

## 12. Open Questions

1. RETEST_01 的兩次Host TX completion究竟有沒有形成到達ADC入口的完整4.900GHz packet，還是更早在TX ingress/OFDM/FIR/DAC邊界已失敗？
2. Active SD/golden FPGA內部RTL/IP參數是否真的對應目前demux／packet_sync／register-slice source；LKG的BOOT又是哪些bytes？
3. 實板BW_LOW的PSS入口IQ/valid cadence、acceptedPSS、packet_sync輸出究竟是什麼；source-level sparse-valid缺陷是否在本次觸發？
4. 原Campaign的無ACK設定／ACK-before-arm／priming→measured timing，是否造成TX少字、reset/CDC或crossbar/FSM狀態不同；paced route PASS可代表到哪一段？
5. DATA3初始FFFFFFFF由哪個writer留下、B8保留的LBM bits是否影響shared setup，以及PS reset pulse是否被各PL domain按預期接收？
6. Nominal20dB路徑下actual wanted-image level、ADC overrange、AGC、clock/NCO實際作用與idle能量是否合適；目前沒有RF/IQ量測能回答？

## 13. Recommended Next Test

**唯一推薦：固定原exact4900／BW_LOW／golden／20dB／1 priming＋最多1 measured lifecycle，取得一份在ADC入口參考面的被動RF burst／complex-IQ capture，並與相同Host執行的transport receipt對時。此test本輪不執行。**

選它是因為目前最早未閉合的live邊界包含TX與RF，單憑再一次0-datagram timeout、相同register或帶candidate的simulation，無法判斷RX到底收到了什麼。**唯一新增因素是量測觀測；carrier、BW/SCS、payload、split、code rate、reset/initialization、priming、MSS/IFG、SSB delay10447、BOOT及production軟體/RTL均固定，沒有sweep或A/B設定切換。** 保留原失敗資料；未來若執行須使用新的獨立結果目錄及新的一次性執行receipt，不能重用已terminal的Campaign binary/ledger，也不能順便加入arm-delay或SSB-guard修正。

量測需使用可覆蓋4.8739–4.9261GHz至少52.2MHz occupied band的VSA／頻譜儀IQ或等效接收量測端；觀測窗包括priming前、priming、measured及尾段idle，不能只讀平均power。用已知coupling/reference-plane校正的被動取樣，保持既有conducted through-path及ADC入口level；保存儀器設定、gain／loss、時間基準、rawIQ及Host timestamps。分析是否存在與pinned TX grid/PSS相符的兩段slot waveform、其時間／頻帶／完整性；「有tone或能量」不是packet輸入PASS，也不需要先把接收端CRC通過當成RF觀測前提。

- **A：量到完整且時間／頻帶／PSS與pinned waveform相符的priming及measured訊號到達ADC入口，量測本身未clip且reference level可判讀。** 可排除這一測試窗口中「TX完全沒發、conducted路徑完全不通、ADC入口完全沒有對應packet」等粗粒度假說；將下一個尚無正常證據的邊界縮到RFDC/ADC取樣、AGC/downsampling/PSS/packet_sync及其後export。仍不能排除ADC自身clip、數位NCO或RX FSM問題，也不能追認9/8當時一定相同。
- **B：Host仍回報TX completed，但有效量測窗中沒有對應burst，或波形缺頭／缺尾／頻帶或內容不符。** 指向RX同步之前的TX ingress/arm、OFDM/FIR/DAC/NCO作用或conducted analog path；因此不能只靠packet_sync修正解释／解決當前失敗。若只是儀器trigger未捕到、頻寬不足或coupling不明，結果為**不可判讀**，不能假造B結論或自動再發。

**目前可行性限制：** 9/9現有紀錄明載沒有外部量測端，本test需先借用／取得上述量測能力；這是尚未滿足的執行前提，不要求現在新增硬體或發RF。最新route02另提到既有`TX prog_empty→PS EMIO`可能成為觀測點，但其golden bit／threshold／time-window尚未閉合，不能在此假造可用的TX-completion register，也不把它再列成第二個推薦test。若量測能力未到位，停在本交接文件；本輪到此停止。
