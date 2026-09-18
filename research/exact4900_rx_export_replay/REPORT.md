# RX export 離線重播與 golden firmware 除錯

2026-09-08；承接 [RETEST_01 後的診斷](../exact4900_campaign_a_retest_01/postrun_audit/REPORT.md)。
本輪全程離線：沒有板端命令、socket／RF TX、synthesis、implementation、programming、ARM firmware build 或新 BOOT。沒有改 frozen RTL、SDK、ARM production source、舊 campaign／simulation evidence。所有新產物限本 research 目錄；複製的 golden ELF 是封存分析輸入，不是新建 firmware。

## Executive conclusion

1. **完整 grid → actual RX export 的 early／late-arm A/B 都 PASS。** 相同 fixture／candidate／10392 的既有 grid，經 actual vendor switch／combiner、production controlled buffer／CDC／fragmenter，兩組都逐 byte 輸出97440 bytes，12個正確 fragment TLAST。單一完整 frame 在到齊後才 arm，仍完整保存在 buffer；「TX後才arm必然丟失首個grid」不符合本次實測。
2. **軟體確實有具體缺陷，不是只靠 timeout 猜測。** Actual `loadSSB` 把 unsigned receive failure=1 當成功；另一層 `SendPacketsDMA` 在busy timeout後仍回SUCCESS，外層繼續啟動LBM。兩項都已做隔離錯誤注入／單條件 A/B，且核對golden反組譯。Host只等待ready ACK，沒有等內容loaded/completed ACK。這是acquisition-relevant的真實錯誤處理與可觀測性缺口，但尚未證明RETEST_01觸發其中任一失敗。
3. **Selected firmware 行為已閉合到封存 golden BOOT。** 找到原 FreeRTOS ELF，其426056-byte file-backed PT_LOAD 與 pinned BOOT 內唯一一段 bytes 完全相同；反組譯證實 loadSSB錯誤判斷及 parser越界掃描。這比 current-source inspection 強，但不等於本輪讀回 active SD、不代表整個 FPGA source／IP 與 golden 等價。
4. **BW_LOW packet_sync 缺陷仍獨立成立。** 本輪輸入是先前隔離 candidate＋10392＋single-PSS 所形成的完整 grid，不是 production packet_sync 已經正常。沒有用匯出段 PASS 解除前端 sparse-valid relock 風險，也沒有把 software defect 宣稱為七月 no-data／BW_HIGH RX6 CRC 或 STRICT_THIRD_ONLY 根因。

## 1. 固定 fixture 與重播邊界

[Fixture metadata](fixtures/grid_001/metadata.json)、[生成器](prepare_fixture.py)、[fixture notes](fixture_notes.md)。

| 輸入 | SHA-256／內容 |
| --- | --- |
| 原完整 grid binary | `c0a2f2fec16eb0f0db07a943f0bab9c47a338d914d31dd70abaa7da8935d35c0`；12180 SSR2 words＝14×1740 complex＝97440 bytes |
| 原 grid event trace | `8211640eea13574776f63439d9e85fcf530027fc2a120c95c5bbdc55a708c374` |
| 原 full-cycle lifecycle input | `ab5a25f3ce950613a270822a352697a23efe2284ad7d0ede0fe345458ef29e39`；653144 cycles |
| 新 replay TSV | `be46d212e538adf12eb1a128b5db7209fbd771a412ed816862e1123eaf94b700`；同653144 cycles、原phase／reset／有效事件 |

原 `grid_003/stages.csv` 是 event-only，不是全 clock payload dump。本輪用原完整 `packet_cycles.txt` 還原 cadence／phase／reset，保留 dirty prelude的4739＋12個nonreset valid及reset中的兩筆valid（100689、100690）。沒有compact valid；每個symbol仍870個連續有效clocks，symbol間7898個invalid clocks。

**未被舊logger保存的 invalid payload 填X，明標 unavailable。** 未保存的 startup unknown controls 不宣稱等價；不是原所有輸出ports的全週期bit-exact replay。原observer在rising edge、DUT delta update之前取值，所以重播在同編號consumer edge之前呈現，不加一拍。Target global cycles244655–359508，對應舊report target_cycles94813–209666。

```text
固定 OFDM grid lanes（32-bit I、32-bit Q）
  → actual axis_interconnect 12SI/10MI：S02/S03 → M08/M09
  → actual axis_combiner：64-bit I0 I1 Q0 Q1
  → production rx_controlled_buffer：2×32768-word actual vendor FIFO
  → production stream_manager rx_init gate／actual 16-word async FIFO
  → production packet_fragmentation／XCI-regenerated payload register-slice
  → M00_UDP_AXIS：本輪觀測終點
```

完整 [topology／generated-IP 核對](topology_provenance.md)。沒有用理想 FIFO、static route 或理想 UDP splitter 替換實際 DUT。CPU 由 simulation-only AXI-Lite master 代理，對 actual register banks 寫入／讀回 route、53356-word buffer threshold、MSS1024 words、IFG102 cycles、transfer12180 words。

名義同相ADC/DAC使用原fixture4069ps clock；UDP6400ps，CPU AXI代理10000ps。保留production stream-manager synchronizers，但reset由既有receiver/export boundary fixture施加，沒有模擬實際GPIO／reset-tree skew或metastability。Unused receiver branches valid0，MAC前sink ready固定1，兩臂一致。

### A/B 唯一功能變因

- **Early**：在phase10開始、global cycle149842，執行control0→1us→transfer-size→trigger write；比第一個grid word早。
- **Late**：在global cycle360508才執行相同sequence；已晚於grid最後一筆359508。沒有改grid、reset、delay、DUT、FIFO、MSS／IFG或ready pattern。
- 每臂一個獨立Vivado/XSim執行、獨立project／logs；不是同kernel兩個DUT，也不是每臂兩次repeatability資格測試。

## 2. 實測結果

[Early machine summary](runs/replay_003/early/analysis/summary.json)、[Late machine summary](runs/replay_003/late/analysis/summary.json)、[獨立二次抽取／驗證](runs/replay_003/final_verification/verification.json)。

| 指標 | Early arm | Late arm |
| --- | ---:| ---:|
| Actual XSim workflow | COMPLETE，Vivado PID621194 | COMPLETE，Vivado PID621196 |
| 全653144-cycle fixture／cadence／reset檢查 | PASS | PASS |
| 六stage accepted payload／各自TLAST contract | PASS | PASS |
| Output accepted words／bytes | 12180／97440 | 12180／97440 |
| Output TLAST／fragment lengths | 12；11×8192＋7328 | 完全相同 |
| 每stage與原grid逐byte比較 | 全相同 | 全相同 |
| First accepted-payload divergence | 無 | 無 |
| Target protocol／trace errors | 0 | 0 |
| Target observed最大buffer佔用 | 417 words | **12180 words（整份grid）** |
| 採樣到buffer full／write-disabled | 0／0 | 0／0 |
| 非target CDC／export accepted transfers | 0 | 0 |

兩臂 output SHA 都與原grid `c0a2…35c0` 相同。另由 [verify_replay.py](verify_replay.py) 獨立抽取／序列化，不只接受第一個checker的boolean：

- [early_export_sim.bin](runs/replay_003/final_verification/early_export_sim.bin)
- [late_export_sim.bin](runs/replay_003/final_verification/late_export_sim.bin)
- [early fragment boundaries](runs/replay_003/final_verification/early_fragments.json)、[late fragment boundaries](runs/replay_003/final_verification/late_fragments.json)

這些是 **simulation output bytes，不是 live Packet_N.bin／UDP capture**。

| Stage | Early first／last accepted cycle | Late first／last accepted cycle |
| --- | --- | --- |
| grid_in（RF） | 244655／359508 | 相同 |
| route_out（RF） | 244656／359509 | 相同 |
| buffer_out／cdc_in（RF） | 244662／360006 | **360774／381688** |
| cdc_out／export_out（UDP） | 155942／229280 | 229764／243065 |

Clock domains不同，不能直接相減RF和UDP cycle。共同simulation時基中，early export首／末為998025600／1467388800ps；late為1470486400／1555612800ps。資料序列完全相同，輸出時間按arm時點改變是預期行為，不是payload divergence。

判讀：本次兩個actual32768-word FIFO確實保住late-arm前已完成的grid；late的12180-word occupancy仍低於53356-word threshold。這降低「單一完整首grid只因TX後arm而全掉」假說的強度；**不排除多frame overflow、後續reset清FIFO、不同backpressure、實際UDP/IP/MAC／Host網路問題，也不證明 live曾形成grid。**

## 3. 軟體缺陷與 golden 證據

[完整software audit](software_audit/REPORT.md)、[SSB單條件A/B與actual Host回覆測試](software_audit/SUPPLEMENT_SSB_STATUS_002.md)、[actual DMA timeout與LBM啟動A/B](software_audit/SUPPLEMENT_SSB_DMA_003.md)。

| Finding | 已執行證據 | 解讀與界線 |
| --- | --- | --- |
| `loadSSB`只判`recvUDP()<0`，實際failure是unsigned1 | Actual driver，O0/O2；注入1仍return0、DMA1、FAILED0。只改條件為`!=XST_SUCCESS`後return1、DMA0、FAILED1；status0不變 | 真實錯誤處理缺陷，能把接收失敗當成功；不證明該失敗今天發生 |
| `SendPacketsDMA`在busy timeout後break，再return SUCCESS | Actual DMA＋loadSSB/loadLBM，固定clock／busy mock，O0/O2：timeout仍return0、START1／LOOPBACK1／FAILED0；單行break→return FAILURE後return1、START0／LOOPBACK0／FAILED1 | 第二個獨立false-success機制，golden反組譯也確認。Candidate仍留下LOAD_DATA1，未清DMA／loading state，不是完整recoverable修正 |
| Host只等ready ACK，沒有內容loaded/completed ACK | Actual `streamer.cpp`＋`cmd_manager.cpp`，memory-only transport mock；1次recv ACK後payload send即回true | LBM length readback不證明SSB bytes正確；沒有socket／RF |
| 未標記交易ID的delayed FAILED可被下次readReg當值3 | Actual Host mock兩次讀值3→393342 | 現行Campaign兩次stable read會在TX前擋下此特定序列；不能把這個序列誣稱為measured timeout。**原吞掉failure1的case根本不送FAILED，是另一條路徑** |
| Parser14-entry table缺sentinel，越界讀index14 | 合法enableRX1，ASan/UBSan O0/O2均重現；sentinel-only candidate通過 | Golden下一global `Packet=0x400000` 的首byte碰巧0，形成偶然終止；缺陷真實，但因此不能把它當作已確認intermittent原因 |

### Archived golden firmware correspondence

[lineage.json](software_audit/runs/golden_lineage_001/lineage.json) 證明：

- Pinned host golden BOOT：`0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c`。
- 原FreeRTOS ELF：`75bc63fc1965874aa740148d979590cd50e8f08ba7aa13c81b4c556ab75e721b`。
- 唯一file-backed PT_LOAD共426056 bytes，在BOOT offset **0x2112e80** 完整且唯一逐byte吻合。
- Archived/current cmd_parser相同；其餘受查關鍵firmware source僅CRLF/LF差異。ELF反組譯核對同樣的loadSSB非負成功分支、uint8 return及parser無界loop。
- 追加的 [SendPacketsDMA disassembly](software_audit/runs/probes_003/golden_SendPacketsDMA.disassembly.txt) 核對timeout log後跳到return0；此函數已包含在前述完整PT_LOAD匹配範圍，沒有另生成firmware或重跑BOOT。

因此「這些 selected firmware缺陷存在封存golden」已有強證據。**不擴張成『目前全部RTL等價於golden』或『本輪已讀出active SD hash』**；active board仍沿用owner先前attestation，今天沒有上板。

## 4. 對 BW_LOW 主線的影響

原packet_sync在合法BW_LOW空拍relock的source／單變因simulation證據不變。RX8、RX7.2x、RX6共用該段；本輪從**已經完整的candidate grid**開始，只測其下游能否送出，不能倒推production會產生同樣輸入。Live仍10447；10392只改善先前固定candidate alignment，不是 sparse-valid 的修正。

七月4.95GHz BW_LOW failure與7/30停用決策仍按當時證據解讀；沒有改寫成「當時已知根因」。5.25GHz BW_HIGH有過G03 5/5及後續0/5，G11 pre-arm仍0/5；不能用BW_LOW-only defect解釋全部歷史。Historical20-byte datagram仍不等於模擬一筆valid或兩筆reset crop output。

Exact4.900GHz／BW_LOW／SCS30kHz／n_re145／QPSK／490/1024／TX7.2x→RX7.2x→Host→P0/MP4主線不改。B1 live仍未成立，這是支援主線的offline除錯分支；今天不啟動新Campaign A，也不切carrier/BW規避問題。

## 5. Fidelity、保留的失敗與命令

使用Vivado/XSim2022.2，scratch part `xczu48dr-fsvg1517-2-e`。Three external IPs由原XCI regenerate：register-slice **C_REG_CONFIG=0**；FIFO count ports與原XCI一致。沒有選用repo中相互不一致的saved wrappers。這固定了本次source-level DUT，仍不閉合deployed FPGA IP lineage。

- `replay_001`：3個TB連線port在generated switch wrapper不存在，elaboration停止；沒有DUT功能結果。
- `replay_002`：TB watchdog使用32-bit unsized4000000000，XSim溢位成負delay並在time0停止；保留error／empty traces，不計receiver failure。
- `replay_003`：只修正simulation port匹配、AXI7-bit地址連接與64-bit watchdog後完成兩臂；functional A/B仍只有arm時間。各run保存當時TB／Tcl／source copies，未覆蓋舊attempt。
- BD的read-only／metadata width／inactive protocol-viewer warnings均保留並在topology audit解釋；不宣稱warning-free。
- CSV用`%0d`，time_ps正確（RF delta4069ps、UDP6400ps）。Console AXI_WRITE／MODEL_ACK採`%0t`，其文字標籤time_ps錯誤，實際為fs顯示值，須÷1000；不回寫logs掩蓋此標籤瑕疵。
- [analyze_export.py](analyze_export.py) 同時檢查source offered、六stage accepted payload／framing、全cycle coverage、reset、stall stability；positive及13個negative controls通過。兩次checker與獨立extractor均PASS。
- 17項protected source/evidence pins前後相同；所有production source copies可逐byte核對，raw campaign與舊simulation保持原SHA。没有整個worktree stage／commit／push。

工作目錄為repo root。以下是已執行命令；output path已存在，工具拒絕重用。原始Vivado argv／cwd／process receipts在各arm的manifest／receipts：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_rx_export_replay/prepare_fixture.py research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid/runs/grid_003 research/exact4900_rx_export_replay/fixtures/grid_001
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_rx_export_replay/run_export.py research/exact4900_rx_export_replay/runs/replay_003 --fixture research/exact4900_rx_export_replay/fixtures/grid_001
PYTHONDONTWRITEBYTECODE=1 python3 research/exact4900_rx_export_replay/verify_replay.py research/exact4900_rx_export_replay/runs/replay_003 research/exact4900_rx_export_replay/runs/replay_003/final_verification
bash research/exact4900_rx_export_replay/software_audit/run_probes.sh
bash research/exact4900_rx_export_replay/software_audit/collect_golden_lineage.sh
bash research/exact4900_rx_export_replay/software_audit/run_ssb_status_ab.sh
bash research/exact4900_rx_export_replay/software_audit/run_dma_timeout_ab.sh
```

Each arm的 [early checker command](runs/replay_003/early/analysis/command.json)／[late checker command](runs/replay_003/late/analysis/command.json) 記錄原grid binary、checker SHA、stdout path。

## 下一步：優先縮小 SSB loading，而非再改 arm／delay

高價值且仍可離線的焦點是 **SSB payload接收→DMA完成→LBM內容／啟動→Host完成確認** 的一致合約：每一層的失敗必須能被辨識，而不是只看到ready ACK或length register就成功。現有receive-status與DMA-timeout A/B已分別證明兩個錯誤處理修正的局部效果；下一步應固定相同SSB與mock，以「任一失敗都不能啟動LBM／宣告完成、且必須清理loading state」驗證整合交易。還需完成／內容證據，不能只加第二個generic ACK而讓現有Host把它吃成下一個register值。

不在此自動修改production／部署candidate；未來任何powered verification仍採既有bounded campaign批准方式。這輪找到的是可重現缺陷與縮小後的診斷範圍，不是許諾live已修好，也不是停止整個專案。
