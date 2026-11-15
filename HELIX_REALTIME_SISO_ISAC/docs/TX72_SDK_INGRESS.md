# TX7.2x 同 SDK 控制與完整 grid 入口

本階段驗證同一個 Host 模型 actor 經 HSC／SDK、原始 C handlers、SM AXI 與同一個 MAC，輸入兩份不同的完整 TX7.2x grid。`tx72_ingress_005` 已通過；尚未與 [P3／IFFT／CP／FIR 完整模型](TX_REFERENCE_CHAIN.md) 接成同一次執行，也沒有實體 firmware、板卡或 RF 資格。

## 實際執行的控制與資料

`tests/native/tx72_binding_host.c` 包含未修改的舊 SDK/DMA fixture，另提供 `hjt_attach`。此入口在 HSC 啟動前安裝受控 ASCII dispatcher；以定義簽名後緊接 `{` 的方式擷取原 `cmd_parser.c` 的 `readReg`／`writeReg` 及 `tx_driver.c` 的 `triggerTX` 完整 function bodies。三段內容須在各自原始檔唯一且逐 byte 相同。

受控 I/O callback 將原函式的存取導向當次 XSim SM AXI transaction，不解參考實體位址。模型使用歷史 xparameters 的 SM base `0xb000a000`，不宣稱它是目前部署版本的實體地址。原 `sendUDPcmd` 先保存回覆，handler 成功返回後才經 SDK／MAC 傳送；故不授予原 firmware 的 ACK 時序資格。callback 錯誤會丟棄暫存 ACK、抑制後續寫入；active fixture 不接受重綁。

Native004 通過原 12 項 SDK/HSC 與新增 9 項 handler 測試。當次 ingress 載入的實際 SDK library、SDK1 loader、PID／inode／mappings 及原函式內容，見 [同次執行身份核對](../results/tx72_sdk_validation_001/INGRESS_PROVENANCE_001.json)。不以 Git HEAD 或同名 library 判斷執行身份。

同一個 actor 執行：

1. SDK1 載入 4032 bytes SSB，完成既有 formatter 前置檢查；此 SSB 路徑是輔助檢查，不替代主線完整 grid。
2. 原 `readReg` 讀 SM R0；原 `writeReg` 設 MSS=12180 words、IFG=8，再以原 `readReg` 讀回。
3. 原 `triggerTX(194880)` 執行 ACK capture、clear、1us model delay、TS=24360、START，再讀回 TS。
4. 兩份各 97440 bytes 的不同 saved canonical grids，分別經 11×8192＋7328 bytes UDP payload，即每份 12 包，共 24 包進入同一 MAC。
5. 入口共輸出 24360 個 64-bit words，每份 12180 words；LE I0/I1/Q0/Q1 與 saved grids 逐 byte 相同。LAST 位於 ordinal 12179、24359，admitted=delivered=24、dropped=0，最後 R0=`0x40000001`。

同次共執行 8 個 handler commands、5 reads、5 writes、1 delay。`writeReg` 無回覆，既有 API 正確返回值為 2，且不產生 TX sequence；不是用虛構回覆完成 transaction。[入口 QA](../results/tx72_ingress_005/QA.json) 保存回覆值與輸出 pin。

使用的兩份資料與 `tx_chain_020` 相同，沒有重新編碼、解碼或新增 CRC evaluation。ingress 的 RX FFT 輸入為 0，沒有執行完整 TX DSP。fixture 的 RF clock 隨 RPC 活動 gate，不能用此測試推論持續 goodput、25ms 或實體時鐘。

## 發現、修正與保留的失敗

- `tx72_native_001`～`003`：function extractor 先選到 prototype、I/O macro 與 ACK 定義衝突、誤認歷史 archive 含 UDP header；各失敗保持。004 才通過完整 native qualification。
- `tx72_ingress_001`：fixture task anchor 不符，preflight 失敗；002：改寫已 pin 的 parent binding，preflight 失敗。最終 audit 確認兩個失敗 root 都留下 stale parent-input pin；各自的 mutated input 保持，另外保存與原 pin 的 SHA／size 完全相符的 preimages，見 [兩筆 preflight 證據核對](../results/tx72_sdk_validation_001/CONFIG_BINDING_FAILURE_002.json)。後續改用獨立 `TX72_LBM_INPUT.json`。
- `tx72_ingress_003`：原 handler 實際讀 SM R0 得到 `0000zzzZ`。候選 `control_i[15:2]` 沒有 producer，僅在 isolated `stream_manager_cdc_candidate.sv` 將該保留區定 0；原 shared IP 未改。
- `tx72_ingress_004`：實際讀回已正常，但 actor 將無回覆返回值誤判成 1。保留失敗，依原 API 的 2 修正 actor，005 才正式 PASS。
- Host146：1056 項中 6 項 current-source 檢查失敗。六項均為上述候選 RTL 與舊 compiled bytes 不符；不將它們改成 PASS，也不移除來源檢查。

## 新版來源資格與歷史證據

保留舊收據與每一個 archived input hash。針對改動後的候選 RTL，另在 [requalification 根目錄](../results/legacy_sm_requalification_001/QUALIFICATION_MATRIX_001.json) 完成六個新執行環境：duplex、C control、return、fault/cancel、canonical assembly behavior、assembly OOC mapping。

五組模擬均執行當次原模型與 C actor（適用時）；回傳包含 68 個 FCS frames／兩次 matching C TX completion，fault/cancel 有五種情境，組合頂層新執行三個 reset probes／9 個 frames。OOC 使用新版來源重新 synthesis，blackboxes=0、1043 個 link observations；模型 CDC warnings 仍保留，未執行 place/route 或取得 physical timing 資格。

`tests/legacy_current_inputs.py` 固定 matrix 的 SHA。每項來源檢查仍須驗證原 archive 的 hash，並要求對應流程的新 receipt、完整成功 tool waits、當次 oracle 與編譯輸入。所有 fresh compiled source 必須與目前檔案逐 byte 相同；舊至新版差異只允許已驗證的保留位元定零。不得用其他流程的 PASS 取代。另有四項拒絕測試，涵蓋缺少 SM input、失敗 command、錯用流程與未經驗證的新 DUT 修改。

新版全量 Host147 **1060／1060 PASS**，source915 在執行前後相同；見 [Host147 收據](../results/HOST_NETWORK_TESTS_147.json) 與 [受管執行收據](../results/tx72_sdk_validation_001/full147/RECEIPT.json)。舊 OOC／CDC／timing 與 reset-gap 結論仍按原版本保存，不因新的來源核對而升級。

## 下一步

2026-11-15：上述合流已由 [同 SDK 完整 TX DSP](TX72_SDK_DSP.md) 的 `tx72_dsp_005` 完成：兩份不同 grids、24 UDP 分包、247552 DAC words、原 handler 讀回 1111／2222，並通過同批數值及 Host148 1060／1060。此新執行有自己的來源封存，未改寫本文件的 ingress-only 收據。

下一步補無間隙 continuous owner。005 每框內 DAC valid 連續，框間仍有 77699 個無 valid 的模型 cycles；原 P3 monitor／admission 的單框語義保留，須以新 contract 實作 credit／epoch／完成事件，而不是放寬原 fault gate。

無間隙 continuous owner／epoch／credit、完整 SoC／BSP／firmware、實體 DMA/cache/MMU/GIC、physical reset/CDC/timing、真 camera/phone、RF 影片與相干 Range-Doppler 仍待完成。P3 原 routed DCP 開檔額度為 0；本階段沒有重新開啟、部署、板卡或 RF 操作。
