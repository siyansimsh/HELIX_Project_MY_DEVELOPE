# HELIX 研究進度報告：2026-07-10 至 2026-08-03

文件日期：2026-08-03
比較基準：`20260710_劉緯承_HELIX_Experiments.pdf`（42 頁）
平台：ZCU208 + XM655，HELIX Direct-RF single-TX/single-RX
用途：提供指導教授進度回報、後續簡報製作，以及交給 GPT 產生投影片初稿。

## 1. 一頁式摘要

2026-07-10 簡報完成的是原始 HELIX I/Q cable loopback baseline：SPLIT6 與
SPLIT7.2x 已可接收資料，調整 host MTU/socket buffer 後可得到 BER 0；當時
Direct-RF `BOOT.BIN` 雖已建立，但尚未完成上板 runtime validation，也尚未
證明單 DAC RF output、單 ADC RF input 的 conducted/OTA 路徑。

截至 2026-08-03，研究已推進到以下狀態：

1. **Direct-RF runtime 已完成。** 單一 DAC RF output 與單一 ADC RF input
   可透過 XM655 進行 conducted 與 OTA；7/16 的 20-cell split smoke matrix
   全部收到符合 split contract 的資料，RX6 四種 TX split 的總 BER 為
   `0/86,016`。
2. **2.4 GHz QPSK/490 的 conducted reference 已建立。** P01 三組 20-packet
   結果為 `20/20、20/20、19/20`，合計 `59/60`。這是可用 reference，但不應
   改寫為 literal 60/60。
3. **2.4 GHz OTA 已證明可行。** 7/18 split matrix 有 `11/20` cells strict
   PASS；7/30 的 primary TX7.2x/RX6 profile 曾取得一組 `20/20、CRC 20/20、
   BER 0`。其他相同或相近 runs 仍出現 startup/mid-run transient，因此目前
   是「可 strict 成功，但尚非無條件穩定」。
4. **高階 modulation 與 code-rate campaign 已有完整證據。** 16QAM/490
   曾完成一組 20/20 strict run；64QAM/490 最佳 4/5；256QAM/490 曾有一次
   5/5 strict，但不可穩定重現。16/64/256QAM 的 900/1024 cells 在本次量測
   operating points 均未取得 strict PASS。
5. **Host transport 問題已大幅排除。** RX7.2x 的 97,440-byte grid 固定由
   `11×8192 + 7328`、共 12 個 UDP datagrams 組成；已加入 truncation、
   overflow、source、fragment、timeout 與 stale-fragment instrumentation。
   已分析的 transient 在 raw grid/equalization 階段已可見，不是 host 偷少收
   幾個 bytes 後仍繼續拼包。
6. **5.25 GHz HFB path 不是完全不通。** G03 conducted
   `HFB_DAC_02 → 20 dB → SHFB_ADC_01` 曾取得 RX7.2x `5/5、CRC 5/5、BER 0`，
   SNR* 約 19.74–20.82 dB；但後續同類 conducted controls 又成為 0/5，
   5.25 GHz OTA 截至 7/31 仍沒有 payload，因此尚未建立可重現 baseline。
7. **目前故障範圍而非 root cause：** `PSS threshold / AGC / detector state →
   packet_sync → gated RX slot export`。G11 證明提前 1.06–1.17 ms arm RX 仍
   0/5，所以「host triggerRX 太晚」不是充分原因；現有 bitstream 缺少 pre-gate
   event counters，不能宣稱已證明是單一 PSS threshold 問題。
8. **Sensing 與 MP4 尚未正式完成。** 已確認 RX7.2x 可輸出 frequency grid、
   CFR、CPE、SNR* 與 constellation，適合 sensing audit；RX6 decoded bits
   只適合 communication correctness。下一個正式里程碑是 P0：先在穩定的
   2.4 GHz/20 dB conducted profile 傳送五個不同 application payload，證明
   arbitrary bytes 經 OFDM/RF/RX PHY 後可 exact reconstruction，再進 MP4。

## 2. 7/10 簡報的起點與現在的差異

7/10 可重現的 cable baseline 包含 TX7.3/RX6 五包總 BER `0/107,520`，以及
TX7.2x/RX7.2x 五包總 BER `0/107,520`。當時把天線接在既有 I/Q port 的嘗試
仍出現 `17,827/107,520` errors，而且不是後來採用的 single-ended Direct-RF
接法，因此本報告不把它列為正式 OTA evidence。

| 面向 | 2026-07-10 狀態 | 2026-08-03 狀態 |
|---|---|---|
| RF path | I/Q cable loopback 為主 | Direct-RF single-DAC/single-ADC conducted 與 OTA 已上板 |
| BOOT image | 已建立，runtime 待驗證 | RFDC/GPIO/SD/HELIX initialization 與 Direct-RF data path 已驗證 |
| Split evidence | SPLIT6、SPLIT7.2x I/Q loopback | 5 RX × 4 TX split transport contract；RX6 bit-exact；RX7.2x host decoder |
| RF frequency | 尚未建立 Direct-RF campaign | 2.4 GHz baseline 已建立；4.95/5.25 GHz feasibility/diagnostic 已做 |
| Packet scale | 單包/少量 correctness | 5/20-packet campaign、repeat、paired control、59/60 reference |
| Modulation/rate | 以 QPSK baseline 為主 | QPSK、16/64/256QAM；490/900 code-rate ladder |
| OTA | 尚未建立 | 2.4 GHz 曾 20/20 strict；5.25 GHz OTA 尚未取得 payload |
| Sensing | 架構與 side-info 討論 | CFR/CPE/SNR* products 已可保存；正式 slow-time acquisition 尚未開始 |
| Application data | 固定 reference waveform | P0 arbitrary-byte protocol 已凍結，尚待實作 |

### 術語固定

- `n_re=145` 是 HELIX grid unit，形成 `145×12=1740` active subcarriers；
  不是 145 個 literal resource elements。
- `490/1024`、`900/1024`、`921/1024` 是 LDPC `code_rate`，不是 sampling
  rate。
- RFDC sample rate 由目前 bitstream 固定為 3.93216 GSPS。
- `transport PASS` 只代表收到完整、符合 split byte contract 的 payload；
  communication strict PASS 還需要 CRC/BER 通過。
- SNR* 是由 DM-RS channel-estimator noise variance 推得的 normalized metric，
  不是 calibrated RF SNR 或 dBm。

## 3. 實驗與工程進度時間線

| 日期 | 實驗/工作 | 結果與可支持結論 |
|---|---|---|
| 7/10 | I/Q loopback 進度簡報 | SPLIT6、SPLIT7.2x cable baseline 可工作；Direct-RF runtime 尚待完成。 |
| 7/15 | Direct-RF bring-up | BOOT 可初始化 RFDC/GPIO/SD；修正 XM655 實體路徑與 unfragmented radio TX 後，conducted RX6/TX7.3 取得 5/5。 |
| 7/16 | 5 RX × 4 TX split smoke matrix | 20/20 cells transport 1/1 且 byte size 正確；RX6 四個 TX splits CRC 全過、總 BER 0/86,016。 |
| 7/17 | 2.4 GHz runner 與 `n_re` A/B/A | n145→n73→n145 得 5/5→1/5→5/5；n73 改 TX7.2 或 TX8 可 5/5，疑點靠近 TX7.3 nrPDSCH mapper/wrapper boundary，但未由 ILA 證實。主研究固定 n145。 |
| 7/18 | 2.4 GHz OTA split matrix | 20 cells 各 5 packets：19/20 cells transport 5/5，strict 11/20；證明 OTA 可行，但只是 snapshot。 |
| 7/22 | P01 與 RX7.2x analyzer | QPSK/490 RX6 三組 full runs 共 59/60；16QAM/490 RX7.2x pilot 首次 5/5 strict。 |
| 7/23–24 | P01–P07 conducted ladder | 完成 modulation × code-rate cells、same-session anchors、LLR/iteration、CFR/EVM/headroom 分析。 |
| 7/24 | UDP/packet-boundary instrumentation | 建立 exact 12-datagram contract、`recvmsg(MSG_TRUNC)`、`SO_RXQ_OVFL`、NIC counters、partial-timeout fail-stop 與 localhost tests。 |
| 7/29 | 2.4 GHz controlled OTA startup controls | E01–E04 顯示 transport/CRC 會受 startup/acquisition state 影響；未取得一致 strict baseline。 |
| 7/30 | 2.4 GHz 20-packet OTA | runs 依序包含 12/20、19/20 與一組 20/20 strict；證明 profile 可完成 full run，但 transient 仍存在。 |
| 7/29–30 | BW_MODE_LOW branch | Host semantic/build gates 通過，但 4.95/5.25/2.4 與 conducted controls 均未建立有效 payload；依決策停止，不重建 bitstream。 |
| 7/30 | 5.25 GHz BW_HIGH F02/F02T | generic order 與 direct-loopback order 都 0/5；readback PASS 不等於 analog RF/PSS acquisition 成功。 |
| 7/31 | G01–G03 | G01 2.4 direct-order 5/5 transport、CRC 4/5；G02 5.25 OTA RX7.2x 0/5；G03 5.25 conducted alternate RX port 5/5 strict。 |
| 7/31 | G04–G09 | 5.25 OTA split/orientation/host-Wi-Fi-off controls仍 0/5；G07 conducted RX8 曾 5/5，支持硬體路徑在特定 session 可工作。 |
| 7/31 | G10/G11 | 之後 conducted anchors 又 0/5；prearm 1.06–1.17 ms 仍無 first datagram，fault boundary 停在 acquisition/sync/gated export。 |
| 8/1–8/3 | MP4/P0 收斂 | 凍結 arbitrary application bytes 的 P0 wire protocol與停止點；8/3 先完成 repository checkpoint 與本進度報告，再開始實作。 |

## 4. 核心量化結果

### 4.1 Direct-RF split contract

7/16 fixed QPSK、`n_re=145`、`code_rate=490/1024`、20 dB conducted：

| RX split | 每包 expected/observed bytes | 4 種 TX split 結果 |
|---|---:|---|
| RX6 | 2,904 | 4/4 transport PASS；CRC 全過；總 BER 0/86,016 |
| RX7.3 | 91,088 | 4/4 transport PASS |
| RX7.2 | 91,088 | 4/4 transport PASS |
| RX7.2x | 97,440 | 4/4 transport PASS |
| RX8 | 123,792 | 4/4 transport PASS |

這個 matrix 驗證的是 split payload type/size 與 RX6 end-to-end correctness；
不能把所有 intermediate split 的 transport PASS 當成已完成 TB BER validation。

### 4.2 2.4 GHz OTA split matrix（7/18）

固定 QPSK、n145、490/1024、BW high、無 inline attenuator：

- Transport：19/20 cells 收到 5/5；另一 cell 收到 4/5。
- Strict PHY：11/20 cells PASS。
- Primary pair TX7.2x/RX6：5/5、CRC 5/5、BER 0。
- Symmetric TX7.2x/RX7.2x：5/5、BER 0；當時 analyzer 沒有獨立 CRC summary。
- RX7.3 搭配四種 TX split 均為 5/5、BER 0。
- 此矩陣每 cell 僅一組五包，失敗只描述當次狀態，不代表永久不支援。

### 4.3 P01–P07 conducted campaign（7/22–24）

固定 2.4 GHz、TX7.2x、n145、BW high、20 dB：

| Cell | Modulation / code_rate / RX | 主要結果 | 判定 |
|---|---|---|---|
| P01 | QPSK / 490 / RX6 | 20/20、20/20、19/20；59/60 | Conducted communication reference accepted |
| P02 | 16QAM / 490 / RX7.2x | pilot 5/5；full 18/20、19/20、20/20 | Feasible，曾 full strict；有 intermittent transient |
| P03 | 16QAM / 900 / RX7.2x | 3/5、2/5、0/5 | Strict FAIL at measured points |
| P04 | 64QAM / 490 / RX7.2x | best 4/5；final rearm 1/5 | Near-decodable；not reproducibly strict |
| P05 | 64QAM / 900 / RX7.2x | 0/5、0/5 | Transport stable / strict PHY reproducible fail |
| P06 | 256QAM / 490 / RX7.2x | historical 5/5；final 0/5、BER 11.5146% | Feasible historically；not reproducibly strict |
| P07 | 256QAM / 900 / RX7.2x | paired pilot 0/5 | Strict FAIL；未做 full run |

這些結果符合「高 code rate 冗餘較少、高 modulation 對 EVM/LLR 更敏感」的
方向，但不能只靠平均 SNR* 宣稱已量到理論 decoding threshold，也沒有證據
支持用錯 waveform、空 vector 或單純提高 LDPC iterations 就能修復所有失敗。

### 4.4 2.4 GHz controlled-indoor OTA（7/29–30）

primary profile 為 TX7.2x/RX6、QPSK/490、n145、BW high、VERT2450、無
inline attenuator。重要 captures 包含：

| Capture | Transport / CRC | 解讀 |
|---|---|---|
| 7/29 recovery anchor | 5/5、CRC 0/5 | 收到 bytes 不等於 PHY 正確 |
| E03 RX7.2x | 5/5、CRC 4/5 | Frequency grid/CFR path 可工作，但仍有 transient |
| E04 | 4/5；收到四包皆 BER 0 | 一包 acquisition/export no-data |
| 7/30 continuous exact repeat | 5/5 strict | 同 session 可恢復 |
| 20-packet Run 1 / repeat | 12/20、19/20 | mid-run/transient 尚在 |
| 20-packet Run 2 | 20/20、CRC 20/20、BER 0 | 2.4 GHz full strict feasibility 已證明 |

結論是：2.4 GHz OTA 可以作為未來 demo/communication baseline，但操作流程
仍需保留 priming、boot/session、幾何與完整 transport/PHY logging，不能只挑選
一次成功 run 就宣稱無條件穩定。

### 4.5 5.25 GHz HFB（7/30–31）

| Campaign | Path / split | 結果 | 可支持結論 |
|---|---|---|---|
| F02/F02T | 5.25 OTA，RX6 | 0/5 | generic/direct-order 都無 first datagram |
| G02 | 5.25 OTA，RX7.2x | 0/5 grid | 問題不是 RX6 decoder 專屬 |
| G03 | 5.25 conducted，TX7.2x/RX7.2x | 5/5、CRC 5/5、BER 0 | HFB_DAC_02→20 dB→SHFB_ADC_01 在該 session 可 strict 工作 |
| G06 | 5.25 OTA，RX8 | 0/5 | PSS-gated raw/energy slot 未輸出 |
| G07 | 同 session conducted，RX8 | 5/5；123,792 bytes/包 | RX8出口可工作；該次 OTA condition 未跨過 acquisition/export gate |
| G08/G09 | orientation / host Wi-Fi off | 0/5 | 天線轉向與關閉 host Wi-Fi 沒有恢復 slot |
| G10 | conducted nominal gate | 0/5 | 因 nominal gate FAIL，+3 dB cell 未傳 |
| G11 | conducted RX prearm | 0/5、0 datagrams | 排除「僅因 host arm 太晚」；root cause 仍未可觀測 |

G03 的 SNR* 範圍是 19.7425–20.8178 dB、平均 20.1301 dB，五包 BER
`0/107,520`。這項成功證據很重要，但後續同類 0/5 證明它不是穩定 regression
baseline；5.25 GHz OTA 截至本報告日期仍未成功輸出 payload。

## 5. 已完成的程式與實驗基礎設施

### 5.1 Operator-facing campaign

- 建立可 review 的 shell campaign/profile、`--print-*`、dry-run、zero-TX
  preflight 與 live authorization boundary。
- 每次 run 使用唯一 result directory，保存 exact command、manifest、raw、
  transport、analysis 與 hashes，拒絕覆寫正式結果。
- profile 釘選 modulation × n_re × code_rate × split × BW 的 canonical
  artifacts；不存在完全匹配 waveform 時 fail closed。
- runner 可保存 requested/actual RF、BOOT/session、git state、waveform/MAT/
  analyzer hashes 與 operator note。

### 5.2 Transport correctness

- RX7.2x 每包 97,440 bytes，固定 12 datagrams：`11×8192 + 7328`。
- 使用 `recvmsg(MSG_TRUNC)` 分開驗證 wire length 與 copied length。
- 記錄 fragment length、timestamp、offset、source endpoint、socket buffer、
  `SO_RXQ_OVFL` 與 NIC counters。
- no-data、partial、truncation、overflow、source mismatch 或 stale fragment
  時 fail-stop，不再繼續拼下一包。
- host reboot 後需確認 HELIX 10GbE interface MTU 9000 與 128 MiB socket buffers；
  現已建立持久化設定。

### 5.3 Decoder與 channel products

- RX6：適合 NR TB CRC/BER 與 application bytes correctness。
- RX7.2x：保存 1740×14 frequency grid，host MATLAB 可進行 DM-RS channel
  estimation、CFR、CPE、SNR*、equalization、constellation、LLR 與 LDPC decode。
- RX8：time-domain/raw-energy visibility，仍受 PSS-gated slot export 控制。
- 已完成 P02 transient、P05 LLR/iteration、P04/P06 headroom、P06/P07
  exact-chain 與 packet-level CFR comparisons。

## 6. 目前最重要的研究認知

### 6.1 通訊與 sensing 必須使用不同 evidence

RX6 BER 0 能證明 transport block correctness，但不能取代 channel sensing。
micro-Doppler 至少需要多 slot/packet 的 complex CFR 或 raw I/Q、可靠 timestamp、
phase alignment 與 slow-time sequence；不能拿 decoded bits 做 STFT。

建議 sensing acquisition 仍優先評估 RX7.2x CFR/grid 與 RX8 raw I/Q，RX6 只保留
作 communication reference。quasi-monostatic/colocated-bistatic 1Tx/1Rx 拓撲
需要先做 empty-scene、direct leakage、ADC headroom、static reflector 與
packet-to-packet phase stability，再進 rotating fan/UAV micro-Doppler。

### 6.2 星座圖位置與 CRC 的關係

目前 diagnostic constellation 是 channel estimation/MMSE equalization 與相位處理
附近的接收 symbols，不是「LDPC decode 後重新畫出的理想星座」。LDPC decoder
輸出 bits；CRC/BER 可以為 0，即使 pre-decoder point cloud 看起來較寬。高階 QAM
點距更小，相同 EVM 會更容易重疊，因此高階 constellation 比 QPSK 難看是合理
現象，但若 cloud 完全無法辨識仍應檢查 scaling、CPE/EVM、reference mapping 與
plot stage，而不能用 CRC PASS 自動合理化所有圖形。

### 6.3 目前 5.25 GHz fault boundary

目前證據可畫成：

```text
RFDC/PL configuration readback PASS
        ↓
analog TX / HFB / ADC energy（缺 calibrated direct observation）
        ↓
PSS threshold / AGC / detector state
        ↓
packet_sync
        ↓
gated RX slot export
        ↓
UDP first datagram
```

G03/G07 曾成功，表示 hardware path 與出口不是永久失效；G02/G06/G08/G09/G11
無 first datagram，表示錯誤發生在 host decoder之前。G11 又排除「只要更早
triggerRX 就會恢復」。因目前 BOOT/bitstream 沒有暴露 PSS/energy/packet_sync
事件 counters，不能再把 fault boundary 縮成唯一 RTL block，除非未來另行批准
ILA/RTL/bitstream work。

## 7. 尚未完成與決策

| 項目 | 現況 | 本階段決策 |
|---|---|---|
| 2.4 communication demo | 已有 conducted 59/60 與 OTA 20/20 single-run evidence | 作為 P0/P1 基線，不再先追高頻 |
| 5.25 OTA | 0 payload；conducted 成功不可重現 | 暫不作 MP4/P0 blocker |
| BW_MODE_LOW | Host gates pass、hardware payload 未建立 | 捨棄目前 branch，不重建 bitstream |
| n_re=73/TX7.3 | 疑點靠近 mapper boundary | 固定 n145，不再追 root cause |
| Sensing | channel products可取得；slow-time acquisition未完成 | 排在 application-byte P0 之後 |
| MP4 | 尚未傳送真實檔案 | 先完成 arbitrary-byte P0，再加入 MP4 container |
| RTL/Vivado/BOOT | 本階段不修改 | P0 strict PASS 前保持凍結 |

## 8. 下一個里程碑：P0 arbitrary application bytes

P0 的目的不是傳大檔案，而是先證明五個**不同** application chunks 真的改變
NR waveform，經 physical RF 與 RX PHY 後可重建原始 bytes：

```text
11,875-byte deterministic fixture
        ↓
HLXAPPV1 framing + CRC-32/ISO-HDLC
        ↓
5 × 2,688-byte transport blocks
        ↓
canonical MATLAB LDPC/QPSK/n145/rate490
        ↓
TX7.2x frequency-domain grid
        ↓
2.4 GHz conducted + 20 dB
        ↓
RX6 decoded transport blocks
        ↓
identity/CRC/invariant validation
        ↓
anti-copy assembly
        ↓
SHA-256 exact match
```

P0 固定一個 RX-visible priming 加五個 measured packets；priming 永不進
assembler。第一階段只做到 protocol/fixture、canonical TX bit-exact gate、
historical RX6 decode gate、existing runner sequence mode、minimal tests/dry-run
與 zero-TX preflight。完成 preflight 後停止，live RF transmission 必須另行授權。

P0 strict PASS 前不擴充 bulk transfer、MP4 integration、OTA、sensing、5.25 GHz、
新 C++ runner、RTL、Vivado、firmware、bitstream 或 BOOT.BIN。

## 9. 建議進度回報投影片（14 頁）

| 頁 | 標題 | 核心內容/建議圖 |
|---:|---|---|
| 1 | HELIX Direct-RF 通訊與感測平台進度 | 日期、系統照片、研究目標 |
| 2 | 7/10 起點與研究缺口 | I/Q loopback 已完成；Direct-RF/OTA/application bytes 待完成 |
| 3 | HELIX split 與資料型態 | TX7.2x→FPGA OFDM→RF→RX6/RX7.2x/RX8 小型 block diagram |
| 4 | Direct-RF runtime 與 20-cell split matrix | 7/16 20/20 transport、RX6 BER 0/86,016 |
| 5 | 為何固定 n_re=145 | 145→73→145 = 5/5→1/5→5/5；研究範圍決策 |
| 6 | 2.4 GHz OTA split matrix | 7/18 heatmap：strict 11/20、transport 19/20 cells 5/5 |
| 7 | Conducted communication baseline | P01 59/60 與 P02 20/20 strict evidence |
| 8 | Modulation/code-rate ladder | P01–P07 結果表；區分「可行」與「可重現穩定」 |
| 9 | Transient不是單純 UDP 拼包錯誤 | 12-datagram contract、Packet 2 per-symbol raw power/EVM 圖 |
| 10 | 2.4 GHz OTA full-run 結果 | 12/20→19/20→20/20；說明 startup/mid-run state |
| 11 | 5.25 GHz：成功與失敗都要保留 | G03 5/5 conducted vs OTA 0/5、後續 conducted 0/5 |
| 12 | 故障定位與可觀測性限制 | PSS/AGC→packet_sync→gated export fault tree；G11 prearm result |
| 13 | Sensing readiness與 direct leakage | RX7.2x CFR、RX8 raw I/Q、quasi-monostatic isolation workflow |
| 14 | 下一步 P0 與論文/demo 路線 | arbitrary bytes exact reconstruction→MP4→OTA→sensing |

簡報敘事應以「從 demo-like fixed waveform 走向可驗證 application data」為主線，
而不是逐條羅列所有失敗 run。失敗結果用來支持 observability、repeatability 與
scope decision，不要包裝成平台已完全穩定。

## 10. 可交給 GPT 的簡報生成指令

```text
請根據這份 HELIX 進度報告，產生一份 14 頁、繁體中文、研究所口頭進度
報告用的投影片大綱。聽眾是通訊/FPGA背景的指導教授。每頁提供：標題、
3–5個要點、建議圖表、30–60秒講稿。務必區分 transport PASS、CRC/BER
strict PASS、historical feasibility 與 reproducible stability；不得把單次
FAIL宣稱成永久不支援，也不得把 SNR* 稱為 calibrated RF SNR。主線依序為：
7/10 baseline → Direct-RF runtime → 2.4 conducted/OTA → modulation/code-rate
campaign → transient/transport audit → 5.25 fault boundary → sensing readiness
→ P0 arbitrary application bytes → MP4 demo roadmap。不要宣稱 sensing、MP4
或5.25 GHz OTA已完成。
```

## 11. 證據索引

- [7/16 Direct-RF all-split matrix](../results/20260716_directrf_all20_split_matrix_summary.md)
- [7/17 n_re A/B/A summary](../results/20260717_directrf_2p4_nre_ab_summary.md)
- [7/18 2.4 GHz OTA split matrix](../results/20260718_ota_2p4_nre145_split_matrix_no_attenuator/summary.md)
- [7/22–24 weekly conducted report](WEEKLY_EXPERIMENT_REPORT_20260720_20260724.md)
- [RX7.2x transport boundary audit](RX7_2X_HOST_STREAMER_BOUNDARY_AUDIT_20260724.md)
- [P02 packet transient comparison](P02_BOUNDARY_PACKET2_VS_CONTROLS_20260724.md)
- [7/30 OTA/BW/5.25 experiment report](HELIX_OTA_EXPERIMENT_REPORT_20260730.md)
- [5.25 RX7.2x visibility diagnostic](5P25_RX7_2X_GRID_VISIBILITY_DIAGNOSTIC_20260731.md)
- [G10 +3 dB conducted gate](G10_5P25_PLUS3DB_CONDUCTED_CONTROL_20260731.md)
- [G11 RX-prearm diagnostic](G11_5P25_CONDUCTED_RX_PREARM_DIAGNOSTIC_20260731.md)
- [Next sensing and MP4 plan](Next_sensing_and_MP4/MPEG4_demo_plan.md)
- [Current operator commands](HELIX_experiment_commands.md)

## 12. Claim boundary

本報告只使用已保存的 run manifest、raw/analysis summary 與日期文件。以下說法
刻意避免：

- 不把 59/60 寫成 60/60；
- 不把一次 20/20 或一次 G03 5/5 寫成無條件穩定；
- 不把 900/1024 FAIL 寫成 protocol 永久不支援；
- 不把 transport payload 當成 CRC/BER PASS；
- 不把 5.25 GHz 0/5 直接歸因於天線、Wi-Fi、TX power 或 PSS 單一因素；
- 不宣稱 MP4、micro-Doppler、range-Doppler 或 sensing baseline 已完成。
