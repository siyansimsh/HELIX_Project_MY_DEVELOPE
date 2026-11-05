# MP4 分段操作 Demo：正常入口

這是**未經新 live 實驗驗證**的下一批操作入口，不授予 RF 權限。原 `scripts/helix app rf-bridge execute-live` 與封存的 `reverse_order_bridge.py execute` 仍會執行舊 inline assembly；**新批次勿使用它們**。改用 `helix_host.mp4_capture_decode`：原 Bridge 的 authorization、1+1 acquisition、fresh decode、claim、board lock、用量與 cleanup 不變；只把兩塊通過後的 inline assembly 延後。新批次的授權 JSON 必須由此入口產生並包含 `postprocess_dispatch` 與本 adapter SHA；舊授權不可重用。

下列命令是實際 `--help` 介面。於 operator Ubuntu Terminal、repository root 執行；以新的、安全的 `BATCH_ID` 和新授權路徑取代佔位值。`template` 只產生**未授權**草稿，須照既有 session／20 dB 接線／獨占／UART／專網／額度審核流程另行填妥並取得明確 live 授權；本文件不執行任何一步。

```bash
cd /home/lab609/HELIX_Project_My_Develope
export PYTHONDONTWRITEBYTECODE=1
BATCH_ID='NEW_APPROVED_BATCH_ID'
AUTH='/absolute/path/to/new_authorized_batch.json'
PYTHONPATH=scripts python3 -m helix_host.mp4_capture_decode template --batch-id "$BATCH_ID" --authorization "$AUTH"
# 停在此處，由 operator 審核並明確授權本批；不可把草稿直接執行。
```

授權就緒後，**第一步：RF acquisition＋fresh decode**。`check` 與 `preflight` 是原 Bridge 的資格／Host 檢查；Terminal 的 `sudo -v` 只供既有被動 PCAP，整個 runner 仍以一般使用者執行。這些命令不改動 waveform、decoder、原順序 A 或額度；下一批仍需專屬 live 計畫與授權。若任何命令失敗即停止，不進入下一步。

```bash
PYTHONPATH=scripts python3 -m helix_host.mp4_capture_decode check --batch-id "$BATCH_ID" --authorization "$AUTH"
PYTHONPATH=scripts python3 -m helix_host.mp4_capture_decode preflight --batch-id "$BATCH_ID" --authorization "$AUTH"
sudo -v
BATCH_ROOT=$(PYTHONPATH=scripts python3 -m helix_host.mp4_capture_decode execute --batch-id "$BATCH_ID" --authorization "$AUTH")
printf 'This batch: %s\n' "$BATCH_ROOT"
```

兩塊都完成時，該批 `BATCH_RESULT.json` 應為 `LIVE_TWO_CHUNK_DECODE_PASS_POSTPROCESS_PENDING`，child run contexts、fresh `CHUNK_RECEIPT.json`、原始 PCAP/raw 與用量仍留在本批目錄。Chunk 0/1 任一 transport、CRC 或 identity 失敗時，原 Bridge fail-stop，**不會**產生待後處理成功狀態，也不自動補跑。`BATCH_ROOT` 是第一步實際印出的本批路徑；不可換用上一批路徑。

**第二步：獨立 Host 後處理**。指定兩個尚不存在的新目錄；`--source-batch` 明確傳遞本批 context，CLI 逐項讀取並驗證兩份 fresh decoded receipts，不由檔名搜尋其他批次。失敗時讀 `POSTPROCESS_RESULT.json` 與 `ERROR_TRACEBACK.txt`；後處理不會發 RF 或重跑 MATLAB decoder。

```bash
POST_ROOT="/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/${BATCH_ID}_host_postprocess"
POST_RECEIPTS="/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_RF_APPLICATION_BRIDGE_001/${BATCH_ID}_host_postprocess_receipts"
PYTHONPATH=scripts python3 -m helix_host.mp4_postprocess --source-batch "$BATCH_ROOT" --output "$POST_ROOT" --receipt-dir "$POST_RECEIPTS"
```

**第三步：明確要求播放時才開 Totem。** 從本次 `POSTPROCESS_RESULT.json` 取得已驗證檔案路徑並再次檢查 SHA；不猜 `assembly_*` 名稱，也不從 TX 或歷史批次補檔。播放是否由人確認另行記錄，不能從 media PASS 推定。

```bash
RECOVERED=$(python3 - "$POST_RECEIPTS/POSTPROCESS_RESULT.json" <<'PY'
import hashlib, json, pathlib, sys
r = json.loads(pathlib.Path(sys.argv[1]).read_text())
assert r['status'] == 'HOST_POSTPROCESS_OFFLINE_PASS'
assert r['stages']['assembly'] == r['stages']['sha_verify'] == r['stages']['media'] == 'PASS'
p = pathlib.Path(r['recovered']['path'])
assert p.is_file() and p.stat().st_size == r['recovered']['size_bytes']
assert hashlib.sha256(p.read_bytes()).hexdigest() == r['recovered']['sha256']
print(p)
PY
)
totem --play "$RECOVERED"
```

原反序批次的兩塊 RF／fresh decode、獨立重組與先前 Chrome 人工可見畫面各有自己的證據；原 inline `BATCH_RESULT=STOP_FAILED_NO_RETRY` 不改寫。本次新 postprocess 是離線 PASS，新的整套三步 live 操作尚未驗證。原 EBADF 的確切檔案操作／子程序仍 UNKNOWN。現有 4,193-byte fixture 無音軌；後續有聲素材及多塊 live 範圍需另案，不由本入口自動擴張。
