目前狀態（由 `HELIX_MP4_FRESH_DECODE_MANUAL_HOST_RECOVERY_001` 接續）：**MP4_RF_APPLICATION_BRIDGE_HOST_READY / LIVE_NOT_EXECUTED**。

兩塊 fresh MATLAB decode 均 CB 3/3、TB CRC PASS、chunk identity PASS；使用本次 fresh decoded TB 重組為 4,193 bytes、SHA 與輸入一致。R2025b／5G Toolbox 已在登入的 Ubuntu 主機確認可用。沒有重編 binary／application、修改 decoder math 或啟用 live 額度。首次 in-process Chrome FD 錯誤及後續原 assemble CLI 成功收尾均如實保留，見 [本次 recovery REPORT](../HELIX_MP4_FRESH_DECODE_MANUAL_HOST_RECOVERY_001/REPORT.md)。原始未完成報告如下保留，不以舊 decoder replay 冒充這次 fresh 結果。

---

# HELIX_MP4_RF_APPLICATION_BRIDGE_001

狀態：**MP4_RF_APPLICATION_BRIDGE_BLOCKED — LIVE_NOT_EXECUTED**。

唯一 blocker：本機 MATLAB 新啟動的 Host decode 未產生 backend 輸出；ServiceHost 記錄 `login::authwsclient::AuthenticationServiceError`。已請 operator 在本機確認登入／授權，但本輪未收到完成回覆。本任務專屬 MATLAB PID 998473 已終止（exit −15），不留下等待中的 decode。此為 Host 環境缺口，不是 transport／RF 失敗。詳見 [環境 receipt](receipts/MATLAB_ENVIRONMENT_BLOCKER.json)。

已完成 Host build、兩塊 acquisition 接線、完整檔案交接與既有 decoder receipts replay。**尚未把本輪新執行 decoder 的兩塊整合列為 PASS**；[OFFLINE_READINESS](OFFLINE_READINESS.json) 為 BLOCKED，live entry 會拒絕啟動，即使有人把授權模板的布林值改為 true。

本輪 acquisition processes／TX reservations／triggerTX／triggerRX／board commands 全為 **0**。未連板、未 bind HELIX UDP ports、未啟用 RF 額度、未取得實際 board lock、未執行 XSim／A01／A02／sweep／人工播放。

## 接線與來源

- 入口：[scripts/helix app rf-bridge](../../../../../scripts/helix_host/mp4_bridge.py)，保留既有 CLI 其他操作。
- 4193-byte／2-chunk MP4 取自既有 `results/host_integration/helix_operator_app_integration_001/final_roundtrips/mp4/prepared`。原檔 SHA：`e49d34e7953c3408549fc6c6ce914048c2a6d558da47513d32ba78d2e09d33e4`；file ID `e49d34e7953c3408549fc6c6ce914048`；payload 長度 2624／1569，TB 各 2688 bytes。
- [application plan](application_plan/plan.json) 明列原封存 plan、所有 fixture／public PHY／PTRS／waveform pins。未重生 framing、waveform 或 PHY allocation。原 backend 與目前檔案僅差檔尾空白行，計算文字相同；以 [BACKEND_REBIND](receipts/BACKEND_REBIND.json) 保存證據，另建 plan，原 plan 不變。
- successor BOOT `94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`；exact 4.900 GHz／BW_LOW／SCS30／QPSK／n145／490/1024／ssb_sync10392／20 dB conducted；TX7.2x → RX7.2x → Host。
- RX7.2x 是 97,440 bytes、12 個 RX data datagrams（11×8192＋7328）、1740×14 grid，SSR2 I0,I1,Q0,Q1，既有 RX scale 1024。沒有把 RX8 Q15 契約套入此 case。

| Chunk | TB SHA-256 | Measured waveform SHA-256 |
|---|---|---|
| 0 | `9d1bec41eb6a191d35e9eb625c554aefb835859745bf3be53df07dd61ad376b0` | `be322b6f4feab5e976c689127528d05a567f981f820021a4a2248f3955a6e7ee` |
| 1 | `3cfc0b4740fc81afcfb9ade43a0fe5644056478b78af31e5684a6cf6ef8a1c74` | `e019dfbdfa5230136990c0978f9174062797b14b272962a206c979b6e7e96572` |

Priming 使用既有 canonical waveform；每個 measured 使用自己封存的 application waveform。full UDP PCAP 同時核對 priming＋measured TX 的實際 bytes；不把 canonical golden TB 當每塊 expected。

## 行為與額度

每塊一個獨立 acquisition process，使用同一可重用 binary。原順序 A、RX-disabled priming、fragmentation completion 0→1、enableRX、measured TX、triggerRX／collect、cleanup 都沿用既有實作。沿用 A02 當時的 pre-priming runtime-status policy，未新增 reset／sleep／flush／side-info／timeout 變更。底層初始化／必要 readback 保留；這次只做 Host build，沒有真的發出上述命令。

每筆明確 context 綁定 run ID、output、chunk plan、identity、claim、PCAP、raw 與 session。board lock 沿用 `HELIX_A01_RX73_REUSABLE_ENTRY_AND_SINGLE_RECHECK_001/A01_BOARD_EXCLUSIVE.lock`，未來 batch 會跨兩塊、decode 與 assembly 持有；per-run claim＋ledger、batch claim＋authorization consumed marker 均保留，claim 在板卡操作前落盤。PCAP 未啟動時不能進 acquisition。runner 使用 operator 帳號，只有 tcpdump 使用 sudo。

第一塊 transport／control／decoder／CRC／chunk identity 任一失敗即停止，不啟動第二塊，不 retry。assembler 接收實際 Host decoder 輸出；decoder workdir 只有 public PHY／PTRS／raw，沒有 TX TB 或 TX model。逐塊 CRC 與 HLXAPPV1 身分驗證後才聚合，缺塊不發布 recovered 檔案。既有 decoder／assembler 的數值與 CRC／BER 語義未改；其 offline postprocessing receipts 與 bridge live accounting 分開保存。

未來提案上限：**2 acquisition processes／4 TX reservations／4 triggerTX／2 triggerRX，無 retry，第一筆失敗即停止**。[BATCH_PLAN](BATCH_PLAN.json) 仍 `execution_authorized=false`。A01／A02 的結果、claim、已消耗額度與共享 no-data UNKNOWN 都保持原樣。未確認或重新宣稱目前板卡 session／ownership；未來實作前由 operator 綁定有效 session，不要求 reboot。

Cleanup 仍為既有 `enableRX 0` 路徑。未來 classifier 以完整 PCAP 檢查命令送出；沒有新增獨立 RX-disabled readback，不能把送出命令宣稱為讀回確認。

## 離線結果

- [BUILD_RECEIPT](BUILD_RECEIPT.json)：compile／link PASS；沿用已封存 radio／UDP／runtime observer objects，只編新 Host adapter。
- [來源範圍](receipts/SOURCE_SCOPE_CHECK.json)：acquire／completion barrier 內容相同；preflight 只換 RX length；29 個保護檔案未改。
- [15 項檔案交接／負面測試](offline_checks/file_handoff_001/RESULTS.json)：兩個不同 chunk context 的 recorder → 實際 PCAP/raw → classifier 通過；第 13 個 RX data（故意放在 cleanup 後）被拒；Host TX／ACK／其他 UDP 未算成 RX data；no-data／partial／缺檔／identity mismatch 分類正確；缺塊、CB/TB CRC fail、TB hash／attempt mismatch 均無成功輸出。
- [保存 decoder receipts 的完整交接](offline_checks/saved_decoder_handoff_001/RESULTS.json)：每個 raw SHA 與封存實際 Host decode 相符，重用該次 decoded TB 經本輪聚合及既有 assembler，得到 **4193 bytes／2 chunks／原 SHA 一致**。這是 `PASS_SAVED_DECODER_REPLAY`，不是本輪新 MATLAB decode 或新 RF。既有 media validator 自動解碼通過，人工播放 NOT_RUN。
- [最終 binary guards](offline_checks/final_guards/RESULTS.json)：6 項 acquisition mock 順序／失敗 cleanup 檢查，LD_PRELOAD 攔截所有 socket/connect/bind/send/recv 呼叫；無網路呼叫。inactive／old authorization 拒絕；未完成 fresh decode 的 readiness gate 拒絕。
- [停止策略](offline_checks/stop_policy_001/RESULTS.json)：capture fail／CRC fail 的純 mock 各只進第一筆，第二筆與 assembler 未啟動。所有 mock documents 均在 offline 目錄、使用無效 session／BOOT，不具實際 live 權限。
- [新 decode 未完成紀錄](receipts/offline_integration_002.log)：不能以保存 receipt replay 取代這項未完成結果；sandbox 嘗試與 native 等待的輸出均保留。只有此環境 blocker 尚待處理。

Final binary SHA：`1b7bb41448c772178719aa1126bbfbea66d9f0eef104f84c5aab2769fb17fcd6`。Pending launcher SHA：`2d53a6cd21774605a785f62a5994bbeb0af031d17746280d9a89433df52bece7`。完整來源差異：[SOURCE_DIFF.patch](SOURCE_DIFF.patch)；最終執行來源與 hash：[RUNTIME_PINS](RUNTIME_PINS.json)。早期 build／未完成測試保留在 `receipts/build_v1`、`offline_checks/integration_001`／`integration_002`，不算本輪成功結果。

## 操作與承接

查看封存計畫（純讀檔）：

```bash
cd /home/lab609/HELIX_Project_My_Develope
scripts/helix app rf-bridge describe
```

本機 MATLAB 登入／授權就緒後，只補尚缺的兩塊 fresh decoder 整合；不需要重做已通過的 framing／generator 或其他離線資格化：

```bash
mp4_task=/home/lab609/HELIX_Project_My_Develope/research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001
PYTHONDONTWRITEBYTECODE=1 python3 "$mp4_task/offline_checks/check_fresh_decode.py" fresh_decode_001
```

此命令只用保存的 synthetic raw／合成 PCAP，呼叫實際 Host decoder 與既有 assembler；不連板。完成後需核對新 receipt、更新 readiness／runtime pins，才能提出 live 授權；不可直接把 BLOCKED 改成 PASS。

之後建立新的**未授權模板**：

```bash
scripts/helix app rf-bridge authorization-template \
  --batch-id MP4_RF_TWO_CHUNKS_001 \
  --output "$mp4_task/operator/MP4_RF_TWO_CHUNKS_001.json"
```

僅在上述 offline gate 通過、另獲該兩塊 live 授權並完成當前 BOOT/session、ownership、20 dB 接線、專用網路、UART、PCAP 權限確認後，於 operator Terminal 執行待授權命令：

```bash
bash "$mp4_task/PENDING_LIVE_COMMAND.sh" \
  MP4_RF_TWO_CHUNKS_001 "$mp4_task/operator/MP4_RF_TWO_CHUNKS_001.json"
```

模板的 task／context／hash／budget 不可自行替換；只由 operator 填當前 session、operator、有效期限與確認欄位，並依另次明確授權啟用。sudo 密碼只在本機 Terminal 輸入，整個 runner 不以 root 執行。新 batch ID 不授予 live 權限；現有 session 可延用，不做自動初始化補救。

本輪已停止。下一步先解除這一個 Host decoder 環境缺口；RF 傳輸、重組後 SHA 與播放仍須另行授權。
