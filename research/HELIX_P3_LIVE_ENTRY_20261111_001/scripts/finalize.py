from pathlib import Path
import json,hashlib,datetime,csv,difflib,subprocess
T=Path(__file__).resolve().parents[1];R=T.parents[1];P=R/'research/HELIX_P3_INTEGRATED_BUILD_20261110_001';E=R/'research/HELIX_E1_ATTENUATION_ENTRY_20261108_001'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def desc(p):return dict(path=str(p),size_bytes=p.stat().st_size,sha256=sha(p))
def load(p):return json.loads(p.read_text())
def put(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
for row in load(T/'INPUTS.json')['inputs']:assert sha(Path(row['path']))==row['sha256'],row['path']
for v in ('e81','p3'):
 for p,h in load(T/v/'acquisition_001/RUNTIME_PINS.json').items():assert sha(Path(p))==h,p
assert load(T/'receipts/BINARY_LINK.json')['binary']==desc(T/'p3/acquisition_001/build/mp4_runner')
assert load(T/'receipts/NATIVE_ENTRY_TESTS.json')['passed']==13
assert load(T/'receipts/LAUNCHER_TESTS_e81.json')['passed']==8
assert load(T/'receipts/LAUNCHER_TESTS_p3.json')['passed']==10
assert load(T/'receipts/VERSION_BOUNDARY_TEST.json')['cases']==2
for v in ('e81','p3'):assert load(T/'receipts'/('PROTOCOL_TEST_'+v+'.json'))['status']=='ENTRY_TO_PARENT_AUTHORITY_BINDING_PASS'
child=T/'p3/acquisition_001/offline_checks/layouts/P3_ENTRY_OFFLINE_C0'
assert load(child/'ACQUISITION_CONFIG.json')['status']=='MP4_RX72_CHUNK_CONFIG_DISPATCH_PASS_NO_NETWORK'
put(T/'receipts/CHILD_ENTRY_TEST.json',dict(status='ACTUAL_P3_CHILD_TO_NATIVE_BINARY_OFFLINE_LAYOUT_PASS',audit=desc(child/'ACQUISITION_CONFIG.json'),real_socket_guard='seccomp inherited by child',RF=0))
with (T/'RUN_SHEET.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['version','batch','chunk','acquisition_limit','TX_limit','RX_limit','retry','ILA','attenuation_dB','session_rule'])
 for v in ('e81','p3'):
  for batch in ('R1','R2'):
   for c in range(3):w.writerow([v,batch,'C'+str(c),1,2,1,0,0,10,'NEW_BOOT_SESSION_PER_VERSION'])
# Small diff set makes wrapper changes reviewable without mutating old evidence.
diffroot=T/'diffs';diffroot.mkdir(exist_ok=True)
for v in ('e81','p3'):
 for p in (T/v).glob('*.py'):
  old=E/p.name
  if old.is_file() and old.read_bytes()!=p.read_bytes():
   (diffroot/(v+'_'+p.name+'.patch')).write_text(''.join(difflib.unified_diff(old.read_text().splitlines(True),p.read_text().splitlines(True),fromfile=str(old),tofile=str(p))))
e81=load(T/'e81/VERSION.json');p3=load(T/'p3/VERSION.json')
text=f'''# P3 專用 live 入口交付

**P3_LIVE_ENTRY_READY_NOT_RUN**。入口：[helix-p3-live](helix-p3-live)。[完整操作命令](OPERATOR_COMMANDS.md) 清楚分開本機準備、SD 部署、現場聲明與 RF 收發。本輪只完成本機連結、封裝與離線測試；沒有 BOOT 重建、部署、板卡存取、狀態讀取、RF、ILA 或 decoder 重新執行。

## 兩版綁定

| 版本 | BOOT SHA-256 | 最終可執行 acquisition SHA-256 |
|---|---|---|
| 原 e81 | `{e81['boot_image']['sha256']}` | `{e81['binary']['sha256']}` |
| HELIX_P3_GRID_PRELOAD_E81_001 | `{p3['boot_image']['sha256']}` | `{p3['binary']['sha256']}` |

實際 binary：[原 e81](e81/acquisition_001/build/mp4_runner)、[P3](p3/acquisition_001/build/mp4_runner)。兩個 VERSION.json 與 BINDING.json 將 BOOT、binary、plans、payload、decoder 和來源 pins 分開；錯版 BOOT、binary、campaign 均拒絕。原 e81 binary 與封存版本逐 byte 相同。

P3 最終 binary 含實際 `main`。新 main 的 `p3_acquire_entry()` 有未解析參照，連結到**原封存 `p3_application_adapter.o` 中的 `campaign_a::acquire<p3_application::Hardware>`**。沒有把另一個測試版 acquire 當正式入口。證據：[link receipt](receipts/BINARY_LINK.json)、[實際 executable dispatch](receipts/EXECUTABLE_DISPATCH_PROOF.json)、[link map](build/link.map)。

由於舊 adapter 的型別定義包含在 `.cpp`，新 main TU 讀取相同定義並使用 `extern template`。只把新 main object 重複產生的強連結 helper functions 局部化，避免重複定義；封存 adapter object 沒有修改，共用 inline state 未局部化，acquire specialization 不在新 main object 中產生。compiler／link 指令與符號清單均保存在 receipts 與 build/localize_helpers.txt。

## 正式執行路徑

`helix-p3-live → 各版 entry.py → fast_cli.stage_run → fast_native.sh → fast_coordinator.py → child/run_chunk.py → child/live_capture.sh → 該版 build/mp4_runner`。

原 e81 進原 ApplicationHardware；P3 main 進封存 P3 Hardware。Host 的 waveform／SSB／12 分片／acquisition core／初始化／timeout／canonical decoder 不重設計。前輪 24/24、9/9、整板結果、S3 整合與 Guard 21 項結果直接引用：[整板交付](../HELIX_P3_INTEGRATED_BUILD_20261110_001/README.md)。

同一版本固定兩批 C0→C1→C2，每批擷取完才解碼；每版本 6 acquisition／12 TX／6 RX／0 retry／0 ILA acquisition，兩版本合計上限 12 acquisition／24 TX／12 RX。細表：[RUN_SHEET.csv](RUN_SHEET.csv)。沒有自動換版、重啟、reset、重試或播放。原 e81 六次未完成時，P3 receive 拒絕啟動；兩版 session 不同，campaign 也不同。

既有資料契約中的 `e1_setup.phase=A10` 和部份 E1 字樣保留作為原封存 binary 的 **TX10／RX0／總10 dB** 相容欄位。新 campaign contract 是 `HELIX_P3_COMPARISON_FIXED_SIX_V1`，僅兩批、六次，不是重跑原 E1 的十八次 campaign。

## 完成與停止向外傳遞

每筆使用封存 adapter 的 disarmed zero baseline／arm，priming qualified-complete 後才 enableRX；measured 正常、timeout 或 exception 路徑檢查完成與 fault。沒有新增固定 sleep，也沒有更改原 completion controller。

launcher 必須看到依序保存的 disarmed zero、armed zero、priming `D3011111`、measured `D3012222`，以及無 fault 的實際狀態回覆。這是入口的收據核對，沒有重定義 FPGA 完成事件。P3_ADAPTER_DISPATCH.json 同時保存實際 runner SHA 與封存 adapter SHA。

P3_STOP／E1_STOP、完成收據缺漏、控制或保存異常優先於普通 DATA timeout。每個 child 建立前檢查所有已規劃輸出中的 STOP；每批返回後再檢查，將第一個原因持久保存到 campaign STOP.json。RECEIVE_CLAIM 與每批 claim 在任何板卡工作之前消耗；成功、失敗、中斷均不能重入。版本結束後停在部署／現場確認邊界。

固定接線是 conducted、TX 10 dB、RX 0 dB、total 10 dB，三個值都檢查。confirm-board 是操作者聲明存檔，不會自動探測 BOOT 或衰減器，也不會讀板卡狀態。實際專網／UART／board lock／PCAP 的原生檢查在另獲 RF 授權的 receive 流程中才執行。

## 新入口的離線驗證

| 新增驗證 | 結果 |
|---|---|
| 實際 binary：身分、錯版 BOOT、六份 layout、無授權拒絕 | 13/13 |
| launcher：兩批六次、STOP、完成／fault、額度、重入、錯版、接線／session | e81 8/8、P3 10/10 |
| 兩版部署／session 邊界 | 2/2 |
| 實際 stage_run→proposal→parent authority 綁定 | 兩版各 1 次通過；native shell 被測試攔截 |
| 真正 child wrapper→P3 binary 的 offline layout | 1 次通過 |
| sealed object 與 main 的 executable 符號／跳轉核對 | 通過 |

所有執行測試繼承 Linux seccomp，socket／socketpair／connect／send／recv／io_uring 系統呼叫會在建立真實 socket 前終止測試。沒有真實 socket 或板卡操作。mock 收據均位於 tests；協定測試的合成授權檔已永久 consumed／STOP，不是實板授權。

測試收據：[native](receipts/NATIVE_ENTRY_TESTS.json)、[e81 launcher](receipts/LAUNCHER_TESTS_e81.json)、[P3 launcher](receipts/LAUNCHER_TESTS_p3.json)、[版本邊界](receipts/VERSION_BOUNDARY_TEST.json)、[e81 protocol](receipts/PROTOCOL_TEST_e81.json)、[P3 protocol](receipts/PROTOCOL_TEST_p3.json)、[child](receipts/CHILD_ENTRY_TEST.json)。既有 RFDC／PHY／波形測試沒有重跑。

## 最短本機命令

```bash
cd /home/lab609/HELIX_Project_My_Develope
entry=./research/HELIX_P3_LIVE_ENTRY_20261111_001/helix-p3-live
"$entry" check
"$entry" prepare --output ./results/p3_comparison_20261111_001
```

以上兩條不連板。部署、現場確認及真正收發命令在 [OPERATOR_COMMANDS.md](OPERATOR_COMMANDS.md)；本輪沒有執行這三類操作。原 e81 BOOT／adapter／先前證據均保留，最終狀態及所有必要 SHA 見 [FINAL_RESULT.json](FINAL_RESULT.json)、[OUTPUT_MANIFEST.json](OUTPUT_MANIFEST.json)。
'''
(T/'README.md').write_text(text)
paths=[p for folder in ['scripts','source','build','diffs','receipts','e81','p3'] for p in (T/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'offline_checks' not in p.parts]
paths += [T/'helix-p3-live',T/'README.md',T/'OPERATOR_COMMANDS.md',T/'RUN_SHEET.csv',T/'INPUTS.json']
paths += [p for p in (T/'tests').glob('*') if p.is_file()]
put(T/'OUTPUT_MANIFEST.json',dict(files=[desc(p) for p in sorted(set(paths))],scope='ISOLATED_ENTRY_NOT_RUN'))
put(T/'FINAL_RESULT.json',dict(status='P3_LIVE_ENTRY_READY_NOT_RUN',date='2026-11-11',timezone='Asia/Taipei',entry=desc(T/'helix-p3-live'),versions={v:load(T/v/'VERSION.json') for v in ('e81','p3')},budget_per_version=dict(acquisitions=6,TX=12,RX=6,retries=0,ILA_acquisitions=0),tests=dict(native=13,launcher_e81=8,launcher_p3=10,version_boundary=2,parent_protocol=2,child_wrapper=1),board_access=0,RF=0,deployment=False,BOOT_rebuilt=False,old_adapter_object_unchanged=True,control_contract_redesigned=False,manifest=desc(T/'OUTPUT_MANIFEST.json')))
print('P3_LIVE_ENTRY_READY_NOT_RUN')
print('P3 final binary SHA256',p3['binary']['sha256'])
