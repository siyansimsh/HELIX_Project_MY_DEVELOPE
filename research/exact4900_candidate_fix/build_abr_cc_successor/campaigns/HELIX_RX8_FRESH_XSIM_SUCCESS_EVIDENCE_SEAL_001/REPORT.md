# RX8 fresh XSim 成功證據封存

`RX8_FRESH_XSIM_EVIDENCE_SEALED_PASS`

Operator 在 Ubuntu Terminal 完成一次 fresh RX8 XSim，原始結果為 `RX8_XSIM_MANUAL_EXECUTION_PASS`。來源目錄：`/tmp/HELIX_RX8_XSIM_MANUAL_001.mXYVHd`。本輪依既定「成功後封存」安排唯讀核對原始結果，將 47 個 fresh-run 檔案 byte-exact 複製至此 campaign 的 `fresh_run/`。Codex 封存過程沒有啟動 XSim。

| 項目 | 已核對結果 |
|---|---|
| HDL execution | log 包含 HDL_STARTED、TB_PASS，正常 `$finish` |
| 完成 simulation time | 2,657,653,108 ps（2.657653108 ms） |
| XSim exit code | 0 |
| Target input sync | 1 個 canonical target event |
| Accepted target paired beats | 15,472 |
| Target complex samples | 30,944 |
| Target byte equivalent | 123,776 |
| Sync marker | 1 次，target beat 0 |
| Paired TLAST | 1 次，target beat 15,471 |
| Sample ordering | 原有 source-derived fixture comparison PASS；封存副本離線重核亦 PASS |
| Target 結束後額外 valid output | 0，依原 TB 到 fixture 結束及 drain 的 assertion receipt |

fixture 既有 prelude 產生 6,969 個 setup beats，另有上述 15,472 個 target beats，完整 trace 共 22,441 筆。setup 未混入 canonical target 驗收數量；原 fixture 的兩個 sync（prelude／target）均保留。

`fresh_run/SNAPSHOT_IDENTITY.json` 綁定本輪修正過名稱衝突的 testbench。xsimk、fixture、source identity 的 SHA-256 與 build pins 相符；log 也明確記錄 `HELIX_RX8_XSIM_TESTBENCH_ASSERTION_FIX_001` 的 testbench 路徑。保留的手動 launcher 會建立新目錄並只複製 snapshot／fixture／identity，simulation trace 與 assertion receipt 由該 fresh run 產生。

這次驗證範圍是固定 canonical fixture 下的 `packet_sync` producer boundary contract。sample comparison 使用輸入 fixture 與 source-derived ring-delay mapping，沒有獨立的 golden waveform。UDP 的 16 datagrams 不屬於此 producer 的 PASS 條件；本次也未驗證完整 RX chain 或 RF。使用既有 BMG behavioral model，其 memory collision 模型限制保留在 XSim log 中。

重要證據：

- `fresh_run/xsim.log`、`xsim_console.log`、`xsim_exit_code.txt`、`command.txt`
- `fresh_run/rx8_output_trace.csv`、`rx8_assertions.txt`、`rx8_contract_verification.json`
- `fresh_run/SOURCE_IDENTITY.json`、`SNAPSHOT_IDENTITY.json`、完整 snapshot 與 fixture
- `identity/`：修正後 TB、unchanged RTL／memory model、trace verifier、launcher、compile receipts、exact diffs 與 source pins
- `audit/SEAL_VERIFICATION.json`、`contract_recheck.json`：封存核對結果；離線 comparison JSON 與 operator 原始 receipt 完全相同
- `identity/FRESH_RUN_COPY_MANIFEST.json`、`SOURCE_COPY_MANIFEST.json`、`CHECKSUMS.sha256`

此為單次 fresh canonical producer boundary PASS 的永久證據。已完成封存並停止，未增加 testbench、split adapter、參數 sweep 或新的 simulation。
