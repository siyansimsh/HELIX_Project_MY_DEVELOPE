# PS39、完整 FFT、RXR1 與單一 MAC 的同一個 top

後續 [原C同次閉環](PS_DATA_NATIVE.md)已接回C dispatcher/HDS/HWE，另以8個fresh HRC/HRE/C/HRT及完整FFT grid驗證；下文保留原PS BFM／constructed HRT階段的獨立執行身份，不將兩輪混成同次結果。

`ps_data_mac_island.sv`把既有 PS39／128-bit／三 target 控制入口、原完整 VHDL FFT、同一個 RXR1、HWE CSR／HRT serializer 與原 MAC 組成一個可執行模型。`ps_data_mac_model_002`完成 2,849 筆 PS callbacks、139 筆 AXM target 交易、15,360 個新 arithmetic input beats、12,180 個 FFT／selected words，以及 17 個完整 wire/FCS frames。

這輪由 SV PS BFM 驅動；HRC／HRT 為新建 fixture 封包。原 C dispatcher、實體 DMA/cache、完整 legacy ARP／SM 與 firmware 尚未接入這個新 top，不能把先前 C 閉環與本次資料面結果合併為同次 C 執行。

```mermaid
flowchart LR
  PS[PS39 / 128-bit BFM] --> Entry[原 vendor conversion / guard / PS CDC]
  Entry --> AXM[AXM: FCG1 / RXR1 / ISQ1]
  Entry --> Bridge[HWE ctrl-to-UDP converter]
  AXM --> FFT[原完整 FFT / passive tap]
  FFT --> RXR[同一 RXR1 / frame CDC / serializer]
  Bridge --> HWE[HWE CSR / HRT serializer]
  RXR --> Owner[單一三路 frame owner]
  HWE --> Owner
  Legacy[外部 legacy Ethernet seam] --> Owner
  Owner --> MAC[一個原 MAC]
  MAC --> TERM[實際 XGMII TERM]
  TERM --> Owner
  MAC --> HRE[同一 MAC RX / HRC guard / HRE]
```

## Completion 必須各自歸屬

原控制與 RX 模型各自擁有 MAC owner；直接疊接會讓同一個 TERM 被錯誤歸屬。新 `three_stream_mac_owner.sv`只有一個 frame queue，每個 descriptor 保存三種 owner 之一，接受 LAST 才入列、實際 TERM 才退休。Frame grant 在首次 offer 後鎖定，跨 READY stall／VALID hole 不交錯；round-robin 在 frame 完成後推進，queue 滿額回壓三路。

| Lane | 來源 | 同次完成數 | 消費此 completion 的模組 |
|---|---|---:|---|
| 0 | HRT control reply | 1 | HWE，只計 HRT |
| 1 | constructed legacy Ethernet | 4 | 獨立 legacy prefix |
| 2 | RXR1 Ethernet packets | 12 | RXR1 STOP bank，只計 RXR1 |

本次所有 MAC AXIS frames、wire bytes、FCS 及逐 cycle owner enqueue／completion prefix 均核對；RXR1 STOP bank 的 egress count 是 12，HWE snapshot completed 是 1，沒有誤用全部 17 個 TERM。Overflow／bad USER／非法 KEEP／reset／計數溢位／wire-state／frame與wire deadline 會保留已確認 prefix，停止三路新 admission；不藉 reset 重新採認舊 owner。

獨立 unit 以 queue depth2 驗證10種情境，包括三路競爭、滿額回壓、stall／hole、同 edge push/TERM、停鐘 reset、非法封包及兩種 deadline。這些是 constructed XGMII／fault stimuli；實際原 MAC 的17個 frames另由 full model 驗證，不能把 unit TERM 當作實際 MAC。

## Clock 與原資料來源

Model periods 分別為 PS10ns、control10ns、RF4.069010416ns、UDP6.4ns、MAC RX8.2ns、TX observer7.4ns。HWE 原本不能假定 control==UDP；此 top 重用已保存的 asynchronous AXI-Lite converter，讓 CSR 在 control→UDP 轉送，HWE stream／snapshot counters／owner 均在 UDP domain。IRQ另經同步器回 control，再走原 PS fabric；本輪沒有實體 GIC／IRQ handler 資格。

FCG1 透過原 FFT configuration slave 完成 readback／SEAL，selected data reset 之後才釋放。實際分母為81份原 FFT VHDL來源、15,360 admitted input beats、12,180 paired output words及一個97,440-byte grid。Metadata timing／phase 欄位維持0，不能當 calibrated RF tick 或相干 lineage。

從實際 XGMII closed frames檢查 FCS、IP checksum、UDP checksum與 tuple後，使用 RXM1 assembler 重組一個 grid；同批 raw 與 FFT tap 逐 byte 相同。沒有從 tap 填補 missing receive data；沒有 localhost relay、fresh MATLAB CB/TB CRC、JPEG、真實 camera 或新 RF。

MAC RX另接一個 fresh constructed HRC，實際收到96-byte HRE，其64-byte payload與同一個新 HRC一致。這項證據到 HRE為止；HRT事先由 fixture wire encoder建構，尚未形成 HRC→原 C dispatcher→HRT 的本次因果閉環。Legacy Ethernet ingress/egress ports保留，完整 ARP／PS四byte reply／SM return 仍待接線。

## 收據與保留的失敗

- Python pre-import 初版有 list括號語法錯誤，沒有 admission／工具執行，另存原方法與 failure。
- `three_stream_owner_001`的三個工具皆 rc0、10個 RTL assertions PASS；原分析預期 overflow只有4，實際最終保留 overflow4＋wire-state128＝132。原 FAILED不改，`three_stream_owner_analysis_001`用新方法分類同批保存資料。
- `ps_data_mac_model_001`在 fixture JSON字串 escaping處 compile FAILED，沒有 elaboration／simulation／FFT input。
- `ps_data_mac_model_002`四個工具皆 rc0且完整模型 RESULT PASS；Python後處理誤用不存在的 Event.kind 而FAILED。`ps_data_mac_analysis_001`改用公開 Event.status，在新root分析同批資料，沒有重跑FFT或模型；原 FAILED及partial artifacts保留。

一般入口為 `scripts/test-ps-data-mac --mode owner|full --root <新的 results root>`。每次有 source archive、工具/PID/terminal與收據；僅在階段結束後承認停止，不承諾中途搶先中斷 compiler／simulation。此 top 尚無自己的 OOC／mapped INIT／CDC／routed timing 證據，不能沿用舊 PS-only mount 的資源與時序數字。

下一步接回原 C/HDS/HWE backend，以同一次 actual HRC/HRE與原 C產生的HRT控制本top，同時維持完整FFT/RXR1 payload；再接legacy engines、aggregate faults/IRQ、正式SoC map/reset、realBSP與完整firmware。完整continuous RF video／長時／25ms／相干感測目標仍ACTIVE。

最新 legacy 整合：[完整 legacy streams 與原 C／full FFT／單 MAC 同次模型](PS_LEGACY_STREAM.md) 已通過 `ps_legacy_stream_004`，ARP1／PS1／SM return2取代任意背景封包，完成 prefix仍為8／4／12。正式 SoC／BSP／fault IRQ／physical／continuous RF目標尚未完成。
