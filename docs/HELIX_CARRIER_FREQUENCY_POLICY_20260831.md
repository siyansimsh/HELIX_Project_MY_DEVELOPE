# HELIX Carrier Frequency Policy：未來 RF 實驗固定為 4.900 GHz

> 決策日期：2026-08-31  
> 決策者：HELIX project owner／operator  
> 狀態：`ACTIVE`、持續有效，只有 project owner 後續明確書面決策可以取代  
> 影響範圍：所有 2026-08-31 之後新執行的 HELIX live-RF 實驗

> **2026-09-03 authorization addendum：** Carrier與RF safety規則保持不變；授權粒度已由
> [`HELIX_SCOPE_PIVOT_DECISION_20260903.md` §4.4](HELIX_SCOPE_PIVOT_DECISION_20260903.md)
> 更新為「一次批准一個versioned bounded campaign」。本文件原本要求每個TX／run逐次
> 人工授權的語句已被取代；本addendum不批准任何live campaign。

---

## 1. 正式決策

從 2026-08-31 起，所有新的 HELIX RF 實驗，其 carrier frequency 固定為：

```text
4.900 GHz = 4900 MHz
```

本政策適用於：

- Direct-RF conducted communication；
- RX observability／validation；
- 未來解除凍結後的 OTA；
- 未來的 sensing、Range-Doppler 與 micro-Doppler；
- 其他任何會實際設定 RF carrier 的 HELIX 實驗。

Host-only analysis、simulation 與歷史資料重分析本身沒有 live carrier，因此不受「必須發射 4.9 GHz」約束；但不得把歷史 2.4、4.95 或 5.25 GHz 資料冒充為 4.9 GHz evidence。

任何 runner default、舊 profile、舊文件或舊流程都不得默默把新實驗切回 2.4、4.95、5.25 GHz 或其他頻率。若實作上無法使用 exact 4900 MHz，應停止並回報，不能自行以 4950 MHz 代替。只有 project owner 後續明確書面決策才能變更本政策。

## 2. 精確語意：4.9 GHz 不等於 4.95 GHz

本政策中的 4.9 GHz 嚴格表示 `4900 MHz`：

| 名稱 | 精確中心頻率 | 2026-08-31 後的新 live-RF 用途 |
|---|---:|---|
| 4.9 GHz | 4900 MHz | 唯一允許的預設與目標 carrier |
| 4.95 GHz | 4950 MHz | 僅保留既有歷史 evidence，不得改名成 4.9 GHz |
| 2.4 GHz | 2400 MHz | 僅保留既有歷史 evidence／host-only comparison |
| 5.25 GHz | 5250 MHz | 僅保留既有歷史 evidence／host-only comparison |

## 3. 對既有專案方向的影響

本文件只重設 carrier policy，不撤銷 2026-08-06 的核心研究方法：

- 最高優先目標仍是建立可重現、可解釋、可逐層除錯的 Direct-RF conducted baseline；
- conducted reproducibility 尚未建立前，OTA、P0／MP4 demo、sensing、Range-Doppler 與 micro-Doppler 仍凍結；
- 一次成功、一次 `5/5`、一次 `20/20` 或合計 `59/60` 都不是 reproducible baseline；
- 沒有 block-level evidence，不得把 `transient` 當成 root cause；
- 不刪除、覆寫或重新標示任何既有 code、BOOT、result 或報告。

本政策對「正式目標實驗」與「除錯診斷」作如下區分：

- 所有新的正式 HELIX 實驗仍以 exact 4.900 GHz 為目標載波；
- 在 4.9 GHz live profile 尚未完成前，允許暫時以既有、已凍結的 2.4 GHz conducted profile 做單一目的的 bug discriminator（例如確認 RX6 CRC／同步錯誤是否在不同 RF path 仍存在）；
- 2.4 GHz 診斷必須保持既有 waveform、BW、split、code-rate、attenuation 與 runner contract，不得順便改 RTL 或其他變因，也不得把診斷結果稱為新的 2.4 GHz reproducible baseline；
- 2.4 GHz 診斷只回答「錯誤是否隨 RF path／carrier 改變」，不能取代 4.9 GHz 正式實驗；
- 4.95 與 5.25 GHz 的既有結果與程式碼全部保留，但不因此開啟新的 live campaign。

因此，原文件中「2.4 → 4.9 必須作為正式 bridge」的安排已被這個較窄的除錯例外取代。所有舊結果仍保留為歷史 evidence，不得刪除、覆寫或重新標示。

## 4. 決策依據與限制

使用者提供的外部研究文件：

```text
/home/lab609/下載/629718140900868547_R1-2505214 Huawei ISAC.docx
SHA-256: 8f5a4051f2d0d60922289baffc8926b1c2d1c5987a92cc5bc8b5b598d26935c1
```

該文件的 UMa-AV evaluation parameters 將 carrier frequency 列為 6 GHz 與 4.9 GHz，並呈現兩個頻段的 initial evaluation results。這能支持 4.9 GHz 與目標研究場景具有直接關聯。

但這份引用不代表 HELIX 已驗證 4.9 GHz，也不會自動採用同表的其他設定。尤其是下列參數仍須依 HELIX hardware、waveform 與 experiment contract 分別驗證：

- 100 MHz bandwidth；
- 30 kHz subcarrier spacing；
- TRP monostatic sensing mode；
- antenna、topology、mobility 與 sensing-target model。

本政策也不聲稱 4.9 GHz 一定比 2.4 GHz 乾淨，或一定能消除 RX6 CRC error。Carrier policy 與 root-cause claim 是兩件事；後續仍須用 evidence-driven controlled experiments 判斷。

## 5. 目前 repo／evidence 狀態

截至 2026-08-31 的 host-only implementation 結果：

- repo 已建立獨立 exact `4900 MHz` 的 executable **host-only** RF profile；
- repo 尚未找到 exact `4900 MHz` 的 conducted result／manifest；
- 現有 `4p95-hfb-4to5` runner profile 設定為 `4950 MHz`，不能直接當成 4.9 GHz profile；
- 現有 `4p95_*` waveform profiles 與 2026-07-29 results 都屬於 4.95 GHz evidence；
- `experiments/experiment_runner.cpp` 的 BW_LOW allowlist 與 RF-profile parser 已加入 exact-4900 entry；該 entry 只允許經完整 profile/artifact 驗證的 `--preflight-only` no-TX readback，任何 live invocation 都會 fail closed；
- `experiments/conducted_campaign.py` 的現行 command construction仍明確指定 `2p4-mfb`；它只能在上述「既有 2.4 GHz conducted bug discriminator」範圍內使用，不得把該命令當成 4.9 GHz 實驗，也不得用它展開未經批准的 campaign；
- 因此目前的 4.9 GHz conducted baseline 狀態是 `NOT ESTABLISHED`，不是 PASS，也不是 reproducible。

Exact-4900 host-only evidence identities：

- profile SHA-256：`ccb5784d4ee7580ca3e6b2cb63e31f5805ef83bdcf7429709d1af38d2b8feb59`；
- MATLAB report SHA-256：`20e4d7c0ffd00db16009742f86d5a03046e010329a7afc74fb0ac7a1f14702a3`；
- waveform catalog SHA-256：`2ce3e7ca5944324d1a3d18ec68896ef24f5cbde4a6324416d8d458442c09b4c2`；
- pinned dry-run manifest：`results/host_validation_20260831/exact_4900_host_only_profile/20260831_205520_exact_4900_bw_low_rx6_host_validation_rf4900_rxSPLIT6_txSPLIT7_2x/manifest.json`，`transmitted_waveforms=0`。

### 5.1 4.9 GHz hardware facts：已知、推導與未知

| 項目 | 目前狀態 | 可安全使用的結論 |
|---|---|---|
| RFDC sample rate | repo／既有 bitstream 文件記錄為 3.93216 GSPS | exact 4900 MHz 位於實體 Nyquist zone 3 |
| Nyquist API／NCO | host-only MATLAB 與 runner 的獨立算法一致：physical zone 3、odd parity `1`、DAC `+4900 MHz`、ADC `-4900 MHz`、folded NCO `+967.84/-967.84 MHz`、48-bit words `0x3F02AAAAAAAA/0xC0FD55555556` | 只證明離線模型與 manifest；尚無 raw readback或analog量測 |
| XM655 band | 4900 MHz 位於 `HFB-4TO5` nominal 4–5 GHz path | 不可使用 MFB 或 `HFB-5TO6` |
| Exact SMA ports | repo 的 converter／絲印 crosswalk仍有歷史矛盾 | `UNKNOWN`；不得由 2.4 GHz 的 `P0_228/P0_226` 或 5.25 GHz labels 自行推定 |
| BW_LOW／n_re=145 | host-only profile已驗證 52.2 MHz，band edges為 4873.9–4926.1 MHz | 位於 HFB 4–5 GHz nominal bounds內，但 live end-to-end尚未證成 |
| BW_HIGH／n_re=145 | 417.6 MHz，band edges為 4691.2–5108.8 MHz | 跨越 5 GHz path boundary，不適合作為現行 exact-4900 single-path profile |
| Active BOOT／analog state | active image、mixer update、實際 carrier與power均未在本次確認 | `UNKNOWN`；需要 no-TX readback與外部儀器量測 |

因此，若保持 `n_re=145`，第一次 exact-4900 profile 的合理 host-only candidate 是 BW_LOW；但這不是「只改 carrier」：相對舊 2.4 GHz BW_HIGH，它也會改變 SCS、插值／抽取、timing 與 waveform semantics。未來結果不得把 carrier 與 BW-mode effect 混為同一個 causal claim。

## 6. 在第一次 4.9 GHz live TX 前必須完成的 transition audit

以下均是 host-only 或 no-TX 工作；完成前不得發射：

1. `HOST_ONLY_COMPLETE`：已建立明確命名為 `4p9`／`4900 MHz` 的 profile，未重用 `4p95` 名稱或 evidence。
2. `HOST_MODEL_COMPLETE / HARDWARE_READBACK_PENDING`：離線模型已固定 NCO sign、Nyquist parity、requested/effective values與expected words；本次已獲得一次 no-TX readback 授權，但尚未有硬體結果。
3. 確認 exact XM655 DAC port、ADC port與 4–5 GHz physical path；不得沿用其他 band 的 port assumption。
4. `HOST_ONLY_COMPLETE`：目前只 allowlist BW_MODE_LOW／SCS 30 kHz／QPSK／n145／490/1024／TX7.2x→RX6；其他組合 fail closed。
5. `HOST_ONLY_COMPLETE`：occupied edges為 4873.9–4926.1 MHz；BW_HIGH 4691.2–5108.8 MHz因跨越 5 GHz boundary而拒絕。
6. 固定並記錄 waveform、MAT、executable、source tree、BOOT／bitstream identities 與 SHA-256。
7. 保留 RX6 payload、MATLAB decode、CRC／BER、CE、energy、CFO 與現有可取得的 RX stage evidence；不可只看 packet count。
8. 使用全新、不覆寫的 result directory；每次 TX 前先檢查並清除上一輪遺留 UDP packets，再保存 pre/post socket／NIC counters。
9. 完成 boot-only／no-TX RFDC、PL status 與 effective-frequency readback。
10. 寫出單一變因、stop condition 與 falsifiable outcome；不得同一次同時改 frequency、BW、split、attenuation 或 detector parameters。

## 7. Bounded campaign entry與執行中安全確認

在每一個4.9 GHz bounded campaign批准／進場前，operator必須人工確認下列固定條件；runner／preflight則在campaign內每個預定run自動核對並寫入receipt。只要條件未變且仍在已批准campaign bounds內，不需在每個TX、packet或run重新向operator請示：

- 使用的是已核對的 XM655 exact 4–5 GHz DAC／ADC ports；
- path 是完整 50-ohm conducted chain，TX 與 RX 之間包含適用 4.9 GHz 的 DC block 與固定衰減器；
- 總衰減值、元件頻率範圍、功率額定與 ADC input safety margin 已核對；
- 沒有天線或未預期支路連在 active TX port，connector 已鎖緊，沒有 open／short；
- RF frequency、bandwidth、TX amplitude／gain、packet count 與 split 和待批准 manifest 完全一致；
- 實驗室與所在地對 4.9 GHz 操作的授權／頻譜安全要求已確認；conducted 連接不應被當成零洩漏保證；
- active BOOT／bitstream、RFDC configuration 與 application-ready status 正確；
- stale UDP packet 檢查已完成，result directory 是新的且不會覆寫；
- operator 已針對完整versioned bounded campaign給出明確授權，且目前動作在該receipt列明的sequence／repetitions／最大TX數內。

若需要operator手動開關板子、接線、更換衰減器或確認SMA／天線，這是physical-action checkpoint；動作完成且仍符合原campaign即可繼續，不等於重新批准campaign。Carrier、BW／PHY、conducted／OTA、SMA／接線、衰減下修、BOOT／bitstream／XSA／Vitis、RTL／Vivado、未列明retry／hypothesis、hazard或stop-condition越界，仍必須停止並重新詢問。

若未來另行批准attenuation sweep，campaign必須事先固定點位、順序與stop rule，並依2026-08-06主規格由最高衰減`30 dB`開始；在已批准點位內不逐點請示，但降低到campaign未列明的衰減仍必須重新詢問。本次carrier-policy與authorization-policy change都沒有授權sweep或降低衰減。

## 8. 後續驗收順序（使用可讀名稱）

```text
4.9 GHz policy / repository audit
  → exact-4900 host-only profile and artifact validation [COMPLETE]
  → boot-only / no-TX RFDC and path readback [A2 COMPLETE]
  → Campaign A: exact-4900 conducted smoke
  → Campaign B: exact-4900 reproducibility
  → Campaign C: P0 / MP4 conducted
  → Campaign D: exact-4900 OTA and sensing
```

若先執行 2.4 GHz discriminator，其結果只標記為 `DIAGNOSTIC_COMPARISON`：
它可以支持或削弱「錯誤與 2.4 GHz RF path／carrier 有關」的假設，但不能單獨證明任何 carrier 已達到 reproducibility。2.4 GHz run 完成後，仍須回到 exact 4.9 GHz profile，且不能把 2.4 GHz 的參數悄悄帶入 4.9 GHz。

每個campaign只在其預先寫明的acceptance criteria成立時前進。一次批准涵蓋manifest列明的preflight、runs／repetitions、capture、decode、analysis與report。失敗run必須保留；不得自動改參數或重跑到成功。只有所有strict criteria成立後，才可以使用`reproducible baseline`。

## 9. 本次變更實際做了什麼

本次先建立 project policy；後續同日完成 exact-4900 host-only implementation：

- 新增獨立 4p9 profile、SCS30 MAT reference、MATLAB validation report、runner parser／allowlist、catalog與負向測試；
- runner 對 exact-4900 的 live waveform transmission 仍拒絕；只有 `--preflight-only` 在完整 profile/artifact 驗證後可進行 no-TX RFDC/PL readback；
- fresh build完成；host CTest `37/37` PASS，包含 exact-profile tamper、cross-profile、wrong-parameter、BW_HIGH boundary 與 hardware-attempt rejection；
- MATLAB R2025b Update 4 重跑 exact report byte-identical；5.25 shared-validator default report亦 byte-identical，未造成 pinned report drift；
- 未修改 MATLAB decoder、RTL、Vivado design 或 active BOOT；
- 未合成、實作或打包新 BOOT；
- 未連線 RFSoC、未讀寫 RFDC；
- 未執行 live RF、attenuation sweep 或 packet experiment。

**STOP BEFORE LIVE RF TRANSMISSION**
