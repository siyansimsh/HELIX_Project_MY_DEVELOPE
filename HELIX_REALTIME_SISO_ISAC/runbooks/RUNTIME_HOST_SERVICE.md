# 有限 Host Camera service 操作

本入口會建立localhost synthetic protocol peer，經真正Host UDP sockets及canonical MATLAB編碼／解碼。**沒有實板／RF adapter**；頁面會標示SYNTHETIC UDP LOOPBACK。每個root只用一次，profile／binary與既有成果維持pinned identity。

Decoder預設為rolling owned slots；`--decoder-mode finite`可明確選原finite入口。兩者的native容量均最多12 TB。Rolling保留每筆最多512KiB的有限compact proof，讓slot退休後仍可核對同批次raw／TB／DMRS／JPEG與原始握手；大型channel MAT只在hot slots保存。這不是無限串流或RF資格，詳見[保留契約](../docs/ROLLING_DECODER.md)。

先執行：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac resume-check
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac status
```

若有UNKNOWN／不明PID namespace／未完成session，先核對原root與terminal witness；不能因等待逾時或本地看不到Host PID就重新啟動。以下依本機既有profile及binary；Git不含這些大型產物，搬機須依證據索引取得實際檔案與SHA。

## Localhost

```bash
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac start-runtime \
  --root HELIX_REALTIME_SISO_ISAC/results/my_host_service_001 \
  --profile-plan HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/plan.json \
  --native-binary HELIX_REALTIME_SISO_ISAC/results/runtime_native_build_001/isac_native_loopback \
  --max-frames 6 --max-tbs 12 --duration 150 --idle 45 --wait-ready 90
```

READY時會回傳URL與`credentials_file`路徑，私密檔案含viewer／camera／control三種token。只把viewer／camera token交給需要配對的裝置；control保留Host。先配對Dashboard，再啟動Camera、選解析度／品質／fps及勾選upload。Camera Preview與CRC接收面板分開；只有實際received TB組裝成功才更新右側。

若回STARTING，繼續查同一個session：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac status
```

不要重跑start。`--wait-ready`只是觀察窗，不會取消或重建服務。SESSION中的啟動階段與PID identity比「等了多久」可靠。

## 手機／平板HTTPS方案

本輪觀測Host LAN IP為192.168.50.227，屬動態位址；使用前先核對當前Host LAN IP。不同IP要簽入對應SAN與allowed-host。以下output/root均須尚未存在：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/create-local-tls \
  --output HELIX_REALTIME_SISO_ISAC/state/tls/my_camera_service_001 \
  --host 192.168.50.227

HELIX_REALTIME_SISO_ISAC/scripts/helix-isac start-runtime \
  --root HELIX_REALTIME_SISO_ISAC/results/my_https_service_001 \
  --profile-plan HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/plan.json \
  --native-binary HELIX_REALTIME_SISO_ISAC/results/runtime_native_build_001/isac_native_loopback \
  --bind 0.0.0.0 --port 8767 --allowed-host 192.168.50.227 \
  --cert HELIX_REALTIME_SISO_ISAC/state/tls/my_camera_service_001/server.crt \
  --key HELIX_REALTIME_SISO_ISAC/state/tls/my_camera_service_001/server.key \
  --max-frames 6 --max-tbs 12 --duration 150 --idle 45 --wait-ready 90
```

手機使用`https://192.168.50.227:8767/`，不是手機自己的127.0.0.1。只有`ca.crt`可轉到裝置，private keys保留Host。裝置須將此CA視為可信secure context後才測getUserMedia；本工具沒有安裝任何系統或裝置trust。跨裝置可達性、手機憑證信任與實體鏡頭尚未現場驗收。本輪僅在Host本機及自身LAN位址驗證HTTPS，Chrome端另用明示假攝影機／指定leaf的QA SPKI allowlist。

未配對不能讀private status；camera token不能讀viewer資料，viewer不能stop。control endpoint還限制127.0.0.1；LAN即使有control token也會被拒絕。沒有RF start route。

## 結束、暫停與恢復

```bash
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac stop
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac pause
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac resume-check
```

stop保存operational結果，pause在確認收尾後保存PAUSED並持續阻止新admission。只要仍有未知process／cleanup，就保留INTERRUPTED_OR_UNKNOWN，不force-kill。恢復使用新root與新session，不續寫舊jobs、不繼承RF authority；核對resume-check與cleanup後，先明確執行 `HELIX_REALTIME_SISO_ISAC/scripts/helix-isac resume`；它只恢復Host admission、不啟動service或RF，再使用新root執行start-runtime。

frame／TB預算或idle到了會正常END，頁面進MONITORING；Camera upload顯示`PREVIEW UPLOAD / TX INPUT CLOSED`，RX轉STALE／WAITING。這不是又發下一批。duration到了或stop/pause會關閉服務；長期無限串流、session rollover與RF counter契約仍未完成。

## 同批次驗證與QA

在實際browser receipt已保存的run上：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/verify-runtime-display \
  --runtime HELIX_REALTIME_SISO_ISAC/results/coordinator_https_001/RUNTIME_RECEIPT.json \
  --browser HELIX_REALTIME_SISO_ISAC/results/coordinator_https_001/chrome/BROWSER_RECEIPT.json \
  --output HELIX_REALTIME_SISO_ISAC/results/my_service_trace_001.json
```

一般手動瀏覽不會自動建立QA screenshot receipt；server仍保存實際onload events與frame binding。不能用pipeline PASS代替全部影格onload，或把不同decode root的相同JPEG合併為同批次。

`scripts/test-runtime-service --root <NEW_ROOT> --profile-plan <PLAN> --native-binary <BINARY> --tls <TLS_DIR> --lan-address <CURRENT_HOST_LAN_IP>`可重現明示Chrome假裝置、實際頁面capture/upload、角色／TLS及同批次驗證；`scripts/test-runtime-lifecycle`提供啟動pause／fresh resume檢查。這些是Host QA，沒有新增RF資格。完整API／證據與限制見[Runtime service](../docs/RUNTIME_SERVICE.md)。
