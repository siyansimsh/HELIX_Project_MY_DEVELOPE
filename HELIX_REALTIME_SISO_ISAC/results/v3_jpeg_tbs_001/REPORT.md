# V3 手機 JPEG 每張最多兩個 QPSK TB

V3 與一鍵入口 `scripts/demo-day` 都接受 `--jpeg-tbs 2`。手機在 READY 後讀取該場的取景尺寸與 JPEG 預算。配對方式、`POST /api/camera` 的格式、授權與 native 執行檔均沿用已驗證的流程。上一份畫質研究建議用 224×126 測試雙 TB，這次將該選項接入實際的相機與解碼流程。[畫質研究](../../../results/v3_camera_quality_001/REPORT.md) · [一鍵操作](../../runbooks/p3_p0/DEMO_DAY_ONE_PAGE.md)

| 場次選項 | 手機取景 | 接受的 JPEG 長度 | 每張實際使用的 COMM TB／grids |
|---|---|---|---|
| 預設，或 `--jpeg-tbs 1` | 160×90 | 至多 2,544 B | 1／2 |
| `--jpeg-tbs 2` | 224×126 | 至多 5,088 B | ≤2,544 B 用 1／2，2,545–5,088 B 用 2／4 |

QPSK 每 TB 有 2,624 B 的 P0 payload，分片標頭使用 80 B。入列與送編碼前均檢查整張照片所需的 COMM TB 和 grids。一個 TB 由一次 COMM burst 重播兩窗，同一張照片的第二個 TB 使用另一個 COMM burst。發佈器等全部分片通過 CRC、重組 SHA 相符才更新 JPEG。舊手機的 160×90 圖片也可送入雙 TB 場次。[分片與重組](../../../tools/helix_isac_demo/framing.py) · [入列與排程](../demo_prep_003/demo.py) · [角色額度](../demo_prep_003/role_budget.py)

## 離線驗收

| 測項 | 結果 |
|---|---|
| V3 native、MATLAB、localhost 手機 API | 依序送入 2,544、5,088、2,540 B。三張與原始 JPEG 逐 byte 相同，4/4 TB CRC 與 TX/RX TB SHA 相符，每個 COMM 的 DONE32 都增加 2，實扣 4 TB／8 grids。5,088 B 第一片為 `ASSEMBLING`，第二片才為 `FRAME_COMPLETE`。[逐張、逐 TB 收據](shim_003/REVIEW.json) |
| 容量與額度 | 單 TB 場拒絕 2,545 B，雙 TB 場拒絕 5,089 B。只剩 1 TB 或只剩 3 grids 時，雙片請求被拒絕，既有待送 JPEG 完整保留。只剩 1 TB 時，2,544 B 仍能入列。手機拒絕 320×180 的請求。[邊界收據](limits_002/REVIEW.json) · [HTTP 收據](shim_003/REVIEW.json) |
| 既有授權與相機行為 | 手機 HTTP 已核對 READY 前及額度不足為 409、到期為 410、跨場 token 為 401。既有角色額度測試另涵蓋已送預留、續期、deadline 和 STOP。[手機 API 收據](PHONE_POLICY.json) · [角色額度測試](../demo_prep_003/test_role_budget.py) |
| 一鍵入口及顯示 | Headless Chrome 以本機 HTTPS 用假相機取景，經 QR 配對、MATLAB 解碼、dashboard 載入 JPEG，再由 dashboard STOP 結束。預設場送 3 張，雙 TB 場送 4 張；每場均驗證 JPEG 尺寸及實際分片數。授權問卷由離線測試代答，硬體存取為零。[場次、組態與收據 SHA](REVIEW.json) |

本次為 Host／localhost 驗收。雙片模式上板後的更新率與實際手機畫質待量測。下次已授權的 conducted 場可在原啟動指令加上 `--jpeg-tbs 2`，核對 `TDM_CONFIG.json.camera_profile`、每個 COMM 的 `RF_RESERVATIONS.tsv`、各分片 CRC 與 `FRAME_COMPLETE` 的 JPEG SHA。[手機步驟](../v3_phone_https_001/RUNBOOK.md)

## 離線重現

在子專案根目錄執行，驗收目錄使用新名稱。

```bash
/home/lab609/.venv/bin/python3 -B results/v3_jpeg_tbs_001/verify.py limits results/v3_jpeg_tbs_001/limits_repeat
/home/lab609/.venv/bin/python3 -B results/v3_jpeg_tbs_001/verify.py shim results/v3_jpeg_tbs_001/shim_repeat
scripts/test-demo-day --case normal --frames 3
scripts/test-demo-day --case normal --frames 4 --jpeg-tbs 2
```
