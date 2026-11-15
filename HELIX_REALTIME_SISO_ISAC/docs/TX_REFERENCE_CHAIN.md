# Canonical SSB／HLS grid／原 IFFT／P3 upsampler 離線鏈

此階段把同一個 saved run 內兩份不同 canonical TX grids 的 PDSCH／SSB 元素送入候選 LBM formatter 與固定 profile frontend，使用原 HLS grid builder，再經 P3 whole-grid reservation buffer、原 OFDM IFFT／CP、P3 upsampler／FIR。資料與來源以 `results/tx_chain_validation_001` 及每次新 root 收據為準，文件存在不代表正式 PASS。

這是新的候選測試組合：HLS output 後接 reservation buffer，使用靜態連線，未表示實際 AXI switch 已採用此 routing。既有 Host 主線仍使用 SPLIT7.2x 完整 grid；原 P3 7.2x reservation 是另一個已保存資格，沒有重跑或改寫。新測試的 DMA／config 為 testbench stimulus，尚未與同次 SDK／HSC／MAC 串接。

## 同一批資料與輸入差異

輸入綁定 `rolling_runtime_https_001/encoder/ENCODE_JOB_000.json` 與 `ENCODE_JOB_001.json` 的兩份不同 `Waveform_0.bin`，共用相同 profile artifacts，每份1740×14、LE I0,I1,Q0,Q1、int16 scale16384。兩份 SSB 相同，但完整 grids 不同；沒有重新編碼或解碼。

唯讀 MATLAB 查詢讀取該 profile 的 `public_phy.mat`／`tx_model.mat`，按既有 canonical backend 使用的 nrPDSCHIndices／DMRSIndices／PTRSIndices 匯出 1-based column-major indices。PDSCH21867、DMRS580、PTRS905，加上 SSB1008，恰為24360個複數元素，四者不重疊。每框 PDSCH stream 最後補一個無效元素以形成10934個 SSR2 words；最後 word 的有效 I0/Q0 使用 KEEP／STRB `0x33`。

先前 `ssb_upload_validation_001/CANONICAL_SSB.bin` 與這次指定 grid 的 SSB 區域有576個複數元素不同；不能因為長度都是4032bytes就當作同一筆資料。`tx_chain_001` 在 preflight 拒絕，原檔保持。新 root 從指定 saved grid 的 symbols8..11／SC744..995（0-based）建立對應 SSB 容器，使用已固定的 reverse-vector8 lane 格式，並在模擬前逆轉回 SSR2 與原 grid 比對。差異成因與歷史 RF 根因仍 UNKNOWN。

## 來源與模型

- HLS：`txBuildGrid_wrp_v2_5G_IP/src/txBuildGrid_0/ip/hdl/vhdl`。候選 frontend 直接 instantiate 原 entity `txBuildGrid`，原 core 不改。隔離的 legacy wrapper 副本保留 `txBuildGrid_0` → `txBuildGrid` binding diff，該 wrapper 並非目前作用中的路徑。
- OFDM：沿用歷史 S3 保存的 compile order，乾淨原始 FFT sources；OFDM wrapper 的兩行 unused sendPacketIn binding 與歷史 S3 一致。原 entity 的 active code 未使用該輸入。
- P3 buffer／event bridge／upsampler／AXI／sync：讀取 `ACTUAL_FINAL_SYNTHESIS_SOURCE.json` 指定的 source，SHA 必須一致。不開啟 DCP。
- FIFO／FIR：唯讀使用歷史 S3 保存的2022.2 simulation wrappers與193-tap係數，配合已安裝的相同版本 compiled libraries。不從舊 IP_REPO wrapper 猜測版本，也不在原 `.gen` 或 IP 路徑執行生成。
- TX library `helix_txref` 與其他模組分開編譯，避免 RX／TX FFT 同名 entities 相互覆寫。FIR 使用相對路徑的被動 TEXTIO observer，輸入輸出只讀、不驅動 DUT；原 P3 檔保持，移除 observer／imports 後必須逐 byte 還原來源。

HLS AXI 的 AW／W 獨立完成，不能要求同一 cycle 同時 READY。P3 permit／commit／release／fault 由實際 buffer／event bridge 閉環產生，不以常數取代。

## 固定 profile frontend 與已知 HLS 問題

無 guard 的原 HLS 第一框前12179個 words 與目標完全一致，最後一個 word 的高 I/Q lanes 為 `X`；已接受的下一框 prefix 另觀察到錯位。`GRID_BOUNDARY_DIAGNOSIS_001.json` 保留輸入、輸出與失敗收據，唯一內部根因仍 UNKNOWN；這些模型結果不指認歷史 RF 故障成因。

`helix_tx_grid_frontend.sv` 僅接受固定1740×14／QPSK／DMRS symbol2／SSB symbols8..11／PTRS 間距24 profile。它將 START 綁到第一次實際 handshake，每框最多接受10934個 PDSCH words 與504個 SSB pairs，直到該框 grid LAST 被接受才開放下一框。最後有效 PDSCH 元素的實際 I0/Q0 保存在 tail cache，只用於最後 grid word 的高 I1/Q1；不從預期 grid 或檔案補值。原 HLS 輸出 STRB 固定0，本 profile 明確轉成 full-data STRB `0xff`。`profile_bound` 是模型 loop-domain attestation，尚非實體 CSR／CDC／設定讀回資格。

`PROFILE_CONTRACT_AUDIT_001.json` 核對完整不重疊 RE partition、最後兩個 PDSCH indices 24358／24359（0-based）、最後 KEEP `0x33`、SSB quota 與實際 tail 綁定，也核對被動 observer 移除後逐 byte 還原原來源。這是來源與保存輸入的 audit，不是 RTL formal proof。

目前已完成的獨立模型案例：

- `tx_chain_009`：兩個不同 canonical grids 共24360個 words 逐 byte exact，SSB1008pairs／2frames，fault0。
- `tx_chain_010`～`015`、`017`：7項 malformed KEEP／LAST、SSB metadata、運行中取消與持有輸出背壓時取消；fault 後不完成 grid、不 warm restart。這些案例沒有執行完整 DSP。
- `tx_chain_018`：兩框尾端使用不同 synthetic I/Q 值、無效 padding lanes 為 `X`，24360個 grid words exact，驗證尾端來自各框實際輸入。
- `tx_chain_016`：確認 XSim 存活後以 Tcl 分段檢查正常停止，tool rc0／owned0。停止點為 SSB 載入與 config 後、PDSCH admission 前；不授予 data-active 或 RF stop 資格。
- `tx_chain_019`：正式 FAILED；grid24360／OFDM30944／DAC247552 words 達預期總數，最後 P3 status 驗收失敗。第二框在前框 DAC 完成前 commit，違反原 P3 單框契約；當次 TB 未保存實際 AXI status 值。原 CP probe 又誤用外部 READY 而漏記內部 FIFO 寫入，均保存於 `P3_ADMISSION_DIAGNOSIS_001.json`。
- `tx_admission_units_001`：獨立 `helix_p3_grid_admission` 六項模型情境 PASS；busy 阻擋首 word，已接納框可繼續直到 LAST，下一框等待前框 DAC 完成／idle，permit 撤回後只能明確 reset 才開始新生命週期。原 P3 sources 不改。
- `tx_chain_020`：admission gate／修正 CP probe 的完整兩框正式 PASS；grid24360／OFDM30944／DAC247552 words、SSB1008pairs／2frames，fault0。保存的實際 AXI status 為 `0xd3012222`、response0。`tx_chain_analysis_001` 另以保存 traces 完成數值分析 PASS，沒有重跑 XSim。

較早的 `_001`～`008` 與 `_019` FAILED／STOPPED roots 均保留。不同 root 的整體 source archive 可能不同；grid frontend 與 `_018`／`_019` archive 的 hash 已在 profile audit 核對，新增 admission 與修正後 TB 需看 `_020` 自己的執行 archive。

## 單框 P3 基準與 continuous TX 的差距

`FAILED019_CADENCE_DIAGNOSTIC.json` 實測該失敗模擬的247552個 DAC words 逐 cycle 連續，框間 delta1；但這不會使原 P3 status 的 FAILED 成為 PASS。原 monitor 以每框123776個有效 words 加上一個 idle cycle 認定完成，並禁止前框完成前提交下一框；`helix_p3_grid_admission` 用於建立符合這個已存在契約的多框基準，不能將它宣告為無間隙 continuous streaming 的最終方案。

保存資料上的兩 credit ledger 可行性分析 `CONTINUOUS_CREDIT_FEASIBILITY_001.json`，按同一個有序模型流追蹤 commit／release／CP15472／DAC123776，允許最多兩框 outstanding；正向資料與六項定向破壞均已分析。它是 Python ledger 可行性證據，尚未實作 continuous RTL owner、CDC status 或 Host epoch／fault 契約。後續需以獨立候選完成這些工作與數值驗證，不能只移除原 P3 fault 檢查，也不能用未經 FIR latency 對齊的 source LAST 充當 DAC 完成。

`TX72_BOUNDARY_SOURCE_AUDIT_001.json` 核對既有 vector transmit 只觸發一次總 bytes，而 SM TX 依 radio MSS 或 total transfer 產生 LAST。兩框例應分別綁定 total24360words 與 radio MSS12180words；UDP10001每框為11×8192＋7328bytes，共12包。這是來源規則，當前實體 MSS／TS／IFG／routing 身份仍 UNKNOWN；原 handler 又先送 ACK 才寫 TS／trigger，ACK 不能作為設定完成或 DAC 完成。下一同 SDK/HSC/MAC 整合需觀察這些實際設定與資料邊界。

## 長度與數值分母

| 每個 slot | 複數元素／樣本 | SSR2 words |
| --- | ---: | ---: |
| grid | 24360 | 12180 |
| IFFT＋CP400、其餘13×144 | 30944 | 15472 |
| interpolation8 的 FIR output | 247552 | 123776 |

測試依序輸入兩個 slot、沒有 inter-slot reset；實際 DAC 是否每 cycle 有效、框間 gap 多大，仍需依輸出 cycle 欄位與事件計數驗證，不能由「沒有 reset」宣告 continuous RF。原 TX 首段 CP400 與先前 ideal OFDM probe 的 CP176 分開；不能拿兩者的時域長度或樣本位置當成同一份證據。

數值方法先保存於 `NUMERIC_CONTRACT_001.json`／`FIR_CONVOLUTION_CONTRACT_001.json`：固定2048-point bin placement、unscaled IFFT 相對 RMS 門檻0.1%、27→16 bits 的 shift7、完整 CP suffix／FIFO、SSR2→scalar order，以及 pinned MIF address 定義的193-tap interpolation8整數卷積、31-bit MAC bound／shift13／18-bit output／low16 cast。沒有 alignment search、gain 或 phase fit。原 fixed-point IFFT 對浮點 oracle 的誤差與其後 exact stages 分開報告。

完整 convolution 是否已通、各 stage 的實際分母與差異，須讀取正式 numerical analysis 收據；不能由 compiled model、前述公式或單一總數推論。模擬使用4069ps週期模型，不授予實板 sample tick、RF4.900GHz、相位或continuous RF資格。

目前正式數值結果為 `results/tx_chain_analysis_001/analysis/QA.json`：頻率輸入57344個複數元素 exact；IFFT57344個樣本相對RMS `4.7237052251129965e-05`，低於0.001門檻；shift7 的57344個樣本、CP／FIFO／FIR input各61888個樣本、FIR整數卷積／DAC cast各495104個樣本全部 exact。無 gain／phase／alignment fit，也沒有新的 encoder／decoder／CRC。

`TX_MODEL_CADENCE_001.json` 顯示兩框內各123776個 DAC words 逐 cycle 連續，但框間有效 word delta為22410cycles（模型91.18629µs，含22409個無效cycles）。這是保留原 P3 單框完成／idle 規則的多框基準，尚未完成無間隙 continuous owner。

## 執行與後續

本階段 Host／localhost 回歸為 `HOST_NETWORK_TESTS_145.json` 的1047/1047；`TX_CHAIN_FINAL_AUDIT_001.json` 核對908來源、8FAILED／2STOPPED roots、2251筆 terminal registry rows 與owned0。成功的 simulation、saved numeric、Host 與 source audit 均有獨立收據；本機恢復點另見 `TX_CHAIN_RECOVERY_001.json`，不能由文件存在推論實板資格。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-platform-fault \
  --mode tx-chain --case 0 --root HELIX_REALTIME_SISO_ISAC/results/NEW_TX_ROOT

# 完整 case0 正式 PASS 後，另建 root 分析保存的 traces；不重跑 XSim。
HELIX_REALTIME_SISO_ISAC/scripts/test-platform-fault \
  --mode tx-chain-analysis \
  --saved-tx-receipt HELIX_REALTIME_SISO_ISAC/results/COMPLETED_TX_ROOT/RECEIPT.json \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_ANALYSIS_ROOT
```

所有原失敗 root 保留。下一步的同 SDK/HSC/MAC TX 合流，優先使用既定 SPLIT7.2x 完整 grid→P3 buffer→原 IFFT／CP／FIR 路徑，另核對 routing 與 ownership；此 HLS／PDSCH 候選支線不取代使用者指定的 TX7.2x 主線。後續仍有更多 waveform／burst／fault phases、完整 SoC／firmware，以及 clock/reset／CDC／PNR；新板卡／部署／RF／接線仍需當次明確授權。原 P3 重開額度為0，BOOT身份UNKNOWN。

後續 [TX7.2x 同 SDK 入口](TX72_SDK_INGRESS.md)已完成原 handler 的實際 SM AXI 控制，以及同 MAC 的兩完整 saved grids 逐 byte 驗證。2026-11-15 的 [同 SDK 完整 TX DSP](TX72_SDK_DSP.md) 再以同樣兩份不同 canonical grids 完成同次 SDK/HSC/MAC→P3／IFFT／CP／FIR：005 完整模型、同批 numeric 與 Host148 1060／1060 通過。這是有限依序兩框；框間 77699 個無 DAC valid 的模型 cycles，無間隙 continuous 及 physical/RF 資格仍待完成。
