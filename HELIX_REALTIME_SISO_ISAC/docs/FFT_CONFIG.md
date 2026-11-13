# FCG1：FFT 設定跨時脈與 profile seal

本輪把 control→RF 的完整 AXI transaction conversion、原始設定讀回、profile seal 與資料 reset release 接入隔離 full RX candidate。原 reference FFT／wrapper／AXI VHDL 均未修改。這是 synthetic input 的 XSim 證據，沒有 physical ADC、BOOT、SDK base map、RF time 或 phase coherence 資格。

後續新增[FCG1 Host控制器](FCG1_HOST_CONTROL.md)，已把R1/R2／readback／SEAL交易交由真正Host callbacks驅動原converter／guard／VHDL，四情境及18項Host檢查完成；包含停鐘SEAL逾時後實際late B不採認。下文原14個guard及完整FFT模擬證據保持，沒有重跑或將兩輪合併成同次full-path驗證；目前尚未接實板SDK或Host→full FFT/RXR1/MAC同次控制。

## 實際組成

```mermaid
flowchart LR
  C[Control AXI / model 100 MHz] --> CC[Xilinx AXI Clock Converter 2.1]
  CC --> G[RF FCG1 guard / model 245.76 MHz]
  G --> A[Original OFDM_DEMOD_AXI_LITE]
  A --> F[Original full FFT]
  G --> S[Actual readback + SEAL]
  S --> R[Data reset release / 3 RF edges]
  R --> F
  F --> T[Passive tap / RXR1-RXS1]
  G -->|sticky configuration fault| T
  T --> E[Frame CDC / UDP-IP-Ethernet / model 156.25 MHz]
```

來源：`src/helix_isac/transport/rtl/{fft_config_guard,fft_config_bridge,rx72_configured_path_candidate}.sv`。Configured composition 重用 `rx72_full_path_candidate`；後者新增 `configuration_faults`，以 source fault bit29 直接傳給 session，即使沒有 ADC／tap event 也會留下 fault。既有直接 RF AXI fixture 明確 tie0，不能用舊 OOC DCP 宣稱新增配置路徑已合成合格。

原 reference wrapper 已用兩級逐 bit synchronizer 接 R1／R2／R3；本候選將原 AXI slave 與 FFT 都放在 RF clock，由 vendor IP 跨完整 transaction，之後 SEAL 實際讀回兩個原暫存器並再等4個 RF edges。沒有用一組逐 bit CDC 代替 AXI transaction handshake。

Vendor IP 在 fresh `results/fft_config_ip_001/project` 產生，part `xczu48dr-fsvg1517-2-e`；AXI4LITE／READ_WRITE／12-bit address／32-bit data／ACLK_ASYNC=1／3 synchronization stages。生成前檢查實際 XCI `gen_directory`，限定輸出在該 fresh root。測試重用已 guarded 的 `rx72_vendor_fifos_002`，沒有重產原 FIFO 或改原 XCI。

## Symbolic ABI 與生命期

此表只有 offsets，沒有實板 base address；FCG1 與 RXR1 是不同 control windows。

| Offset | 用途 |
| --- | --- |
| `0x000` | 原 R1：只允許 `176 | (144<<9) | (14<<18)`；read 轉送原 slave |
| `0x004` | 原 R2：只允許 `153 | (1894<<12)`；read 轉送原 slave |
| `0x008` | write1=SEAL；read=locked；不轉送原本未使用的 R3 |
| `0x00c` | bit0 ready、1 locked、2/3 seen R1/R2、4 sealed、5 FSM busy、6 fatal；read 序列化，只會在 idle 接受 AR，bit5 不是獨立進度監視器 |
| `0x010` | retained faults |
| `0x014` | `0x46434731`（FCG1） |
| `0x018` | version1 |

AW／W 可先後到達；guard 各自暫存，寫優先，整筆 B 或 R 消費後才開下一筆，避免原 VHDL slave 在 R stall 時接受另一個 AR。Control 端 vendor converter 可有獨立 channel buffering；BFM 仍檢查 B／R 全部 stall cycles 的有效位、內容穩定，不把 idle READY 視為 AXI 違規。

只有 full WSTRB15 可以改設定；zero WSTRB 是無副作用 OKAY，包括 seal 後或 invalid address。Partial strobe、錯值、非法 address、外部 data release request 已高時設定，皆留 sticky fault。SEAL 在收到時立即 locked；必須先看過兩筆實際 successful write B，再由 guard 自己讀回原 R1／R2；正確回應與數值後等4 edges 才 sealed／ready。Seal 後即使重寫同值也 fault；沒有 clear、unseal、自動 retry 或 reset 後復資格操作。

| Fault bit | 意義 |
| --- | --- |
| 0 | Address |
| 1 | Partial WSTRB |
| 2 | Value |
| 3 | Unsafe order／early seal |
| 4 | Locked write |
| 5 | Warm configuration reset |
| 6 | Original slave response error |
| 7 | SEAL actual readback failure |

`data_release_request` 是 RF-domain input；只有 ready 且 request 高才經3個 RF edges 同步釋放 data reset。Ordinary quiet data reset 不清除原設定 AXI、seal、metadata banks、CDC 或 UDP serializers。設定 fault 會 assert data reset，原 producer 的目前 epoch 因而前進；已完成 prefix 仍可區別於被中止 grid。

Control／RF config reset 各有 lifetime ever-up 與 async-preset retained event，保留整個短脈衝在停鐘期間發生的情況。Control event 經3級 RF sync 才成為 RF-domain fault；不能宣稱沒有 RF edge 時已完成 RF 觀測。RF local event 立即取消 ready；clock 恢復後 fault 不自癒。Clock stop 本身不造 ACK、readback completion 或 ready；原 in-flight transaction 在 reset 後是否有 completion 可能 UNKNOWN，Host 必須取消該 session，不能猜成功或重新 seal。

實板仍需決定 config reset 的來源／同步 deassert、`data_release_request` 上游 CDC、ADC reset／free-running input 邊界及 actual clock constraints。本 XSim clock periods 為10／4.069010416／6.4ns；生成 wrapper 的 clock interface annotation 仍有 catalog default10MHz（AXI annotation100MHz），不是實際 clock binding 或 timing proof。不能用這些 annotation、Git HEAD 或 fixture nonce 當 BOOT／實體 clock 身份。

## 保存的執行與修正分析

| Root | 實際範圍與結果 |
| --- | --- |
| `fft_config_ip_001` | IP generation PASS，simulation／synthesis wrappers 分別 SHA pinned |
| `fft_config_001` | FAILED：elaboration 缺 XPM library binding，沒有執行 simulation |
| `fft_config_002` | 14 guard cases＋4 full-path cases 全部 XSim PASS；outer FAILED 原因為 analyzer 錯把 fault bank current epoch 預期為2 |
| `fft_config_analysis_001` | 新 analyzer 讀保存002 trace PASS；0新 simulation，原 FAILED 收據保持 |
| `fft_config_idle_001` | 2 full-path idle cases XSim PASS；outer FAILED 原因為 analyzer 錯把 START_ACK flag 當 healthy-start success |
| `fft_config_idle_analysis_001` | 修正後讀保存 idle trace PASS；0新 simulation，原 FAILED 收據保持 |

14 guard cases涵蓋 AW-before-W／W-before-AW、B／R stalls、實際 readback／settling／quiet reset、zero／partial strobe、錯值／高位 address alias、early／postseal write、stopped control／RF clock 的0.3ns warm reset、readback corruption、原 slave SLVERR 及停鐘期間不回報完成。Fault cases 之後再寫合法 profile 仍拒絕。

Full path 執行完整81 VHDL FFT／vendor FIFO、tap、RXR1/RXS1、producer、frame CDC 與原 UDP/IP/Ethernet serializers。兩個 healthy windows（含 quiet data reset）各1 grid，實際24 frames與同次 CDC packet逐byte一致，checksum 核對通過；兩份 Host 逆序重組 raw 各97440 bytes，與同次 FFT tap bytes／SHA 相同。兩次 STOP 都等待實際最後 Ethernet LAST handshake。

第三個 reservation 由 PREPARE7／START8 實際 banks 綁到 epoch2／sequence2，capture 中同值設定寫入被拒絕；保留1018 source words 中止前綴、24個已完成 packets 不增加。Fault bank cookie9 的 current epoch 為3／issued_sequence0，producer observed aborted sequence2；`last_aborted_epoch` register 沒有匯出，不能把 current epoch3冒充 aborted grid epoch。總計 admitted-to-reference input33162、reference／selected words25378、wire stalls6919。這些是同次 synthetic path 分母，不是 ADC loss 或 RF throughput。

Idle 兩情境在 PREPARE 後、任何 ADC input 前注入 locked write／短 RF config reset。START bank flags705含 FATAL＋START_ACK，RUNNING=0；START_ACK 只表示該 START 的回應。`Binding.from_banks` 必須先拒絕 FATAL，不能只看 ACK。兩例 input／reference／selected／source_committed／Ethernet completed 都0，無 CRC evaluation。兩個 TB instances刻意使用同一常數 nonce，分由 case identity保存；不是現場唯一 session nonce 的驗證。

Saved analysis 先核對原收據、完整 PASS markers、tool PID／start-ticks／namespace matching terminal、kernel／vendor library／compile inputs SHA 與目前 DUT source，再只複製保存 trace到新 root。新 analysis 收據明示 `new_simulations=0`；沒有追改原收據、重跑 XSim 或把 saved analysis 計成新 acquisition。

收據／SHA／bytes 見 [EXPERIMENT_INDEX.md](EXPERIMENT_INDEX.md)。完整 Host regression與最終 source／process audit亦在該索引。後續 [Configured RX OOC／scoped review](CONFIGURED_RX_SYNTHESIS.md) 已取得這份 composition 的獨立 mapping 與同DCP timing／net-driver coverage。下一步追 actual platform clocks／reset／ADC wiring、SDK map／endpoint MTU，再建立隔離 platform candidate。先前 full004 DCP 與 model WNS 不授予本次新增 converter／guard 的 mapping、CDC 或 routed timing 資格。Native binary、12TB／25ms gates、reference P3／guard與歷史 RF inputs均保持。
