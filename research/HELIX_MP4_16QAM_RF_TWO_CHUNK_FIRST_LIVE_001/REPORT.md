# HELIX_MP4_16QAM_RF_TWO_CHUNK_FIRST_LIVE_001

2026-10-19（Asia/Taipei）。**LIVE_NOT_EXECUTED；本批停止於RF之前。**未連接板卡、未取得live raw／PCAP、未發RF，也沒有建立有效授權或consumed claim。operator回覆本輪詢問的現場條件「都沒改變」；但新增的live positive-job gate沒有完整到ACCEPT，依任務停止條件不進RF。

## 正向job smoke結果

前輪沒有candidate_003新MATLAB封套的有效job正向證據，只有mock及invalid-hash拒絕，所以本輪用前輪封存的synthetic Chunk 0 RX raw做一筆隔離smoke。原raw SHA `ad6966b345b360ba2d15b50fb49f65e6b659b64f7a5f4d29cdbeaf065b2fd162`（97,440 bytes），來源為既有16QAM synthetic archive，沒有生成waveform或修改raw。使用profile `HELIX_RX72X_16QAM_GRID_GAIN_V1`、profile contract SHA `8790a260fcefe33d717b7ce7e744d506a10ab942c32a0501eb50a29af230a60a`，新worker adapter identity SHA `ff3833ef7b6399d6768b90a8613452c54fe8430edf0130edb09743703833e4a3`。MATLAB為R2025b Update 4；candidate_003 binary SHA `707f1673c4b81b7a4b9936676e13b21ac3af200753a7a55abc3457184ebada1f`未執行，因這是Host-only smoke。

最後一次smoke（[完整結果目錄](synthetic_positive_006/)）確實完成動態COMMIT／JOB提交，candidate worker新啟一次、初始化16QAM設定一次並執行一次fresh decode。MATLAB `DONE_000`為`JOB_DECODE_PASS`；Python post-decode驗證得到CB 6/6、TB CRC PASS、Chunk 0 identity PASS，decoded TB 5,379 bytes，SHA `72b1b324707fe3f3183fa3b3fa80b730178e8925b93733f9d8f6cb45e2296e41`，與Chunk 0 reference相同。Reference只用於解碼後比較。新JOB_RECEIPT已保存。

正向交接**沒有完成**：Python要在隔離smoke job root發布DATA_READY時，`put(...,'x')`拒絕覆寫從前輪archive複製進來的舊`DATA_READY.json`（SHA `75bd8e4940b9e38071d6a1e5eebe3705f857211e75310c35ca4f206d4a37c869`，其receipt指向前輪JOB，非本次job）。因此本次DATA_READY未發布、ACK_ACCEPT未送出；MATLAB worker以`STOP_FAILED`結束，`attempt_count=1`、`accepted_count=0`、process exit 1。沒有把舊DATA_READY冒充成本次成果。

此前的smoke啟動紀錄及runner路徑錯配均留在`synthetic_positive_001`至`005`，未改寫。合計5次MATLAB啟動呼叫、3次到達READY／初始化；其中僅上述一筆執行數值decode，沒有任何job被ACCEPT。錯誤集中在smoke fixture準備／輸出路徑及舊receipt碰撞；candidate的唯一有效job結果通過CRC與identity，但整個必要交接未通過。依使用者明定的stop gate，本輪不再重跑smoke或RF。

## Live gate與用量

operator表示successor BOOT/session、lab609板卡獨占、標示20 dB conducted接線、專用網路、UART與全UDP PCAP條件均未改變。候選proposal所pin的successor BOOT SHA為`94f36a5a2841d911beb41ef7e97997624141bd61d2c8c33bcf7e1c4b3b44f906`；本輪沒有板端readback或新UART／PCAP證據。新增live authority未建立，batch claim、板卡lock及live output namespace均未建立；Chunk 0與Chunk 1 acquisition都沒有啟動。

| 用量／結果 | 實際值 |
|---|---:|
| MATLAB process啟動呼叫／到READY | 5／3 |
| Fresh numerical jobs／CB／TB | 1／6 of 6 pass／1 pass |
| 本次job receipt／DATA_READY／ACCEPT | 已保存／未發布／未送出 |
| Acquisition process／board command／RF TX | 0／0／0 |
| TX reservation／triggerTX／triggerRX／retry | 0／0／0／0 |
| 新live authorization／claim | 0／0 |
| Postprocess／media decode／preview | N/A，未進入 |

最後成功初始化smoke的monotonic量測：process spawn至MATLAB READY約4.586 s；job submit至DONE觀測約0.761 s；整個worker process約8.426 s後以exit 1結束。MATLAB DSP stage及Python必要驗證／receipt各自時間沒有完整保存在本筆外層計時，標N/A。acquisition、DATA_READY與postprocess均N/A。這些是單筆saved synthetic raw Host smoke，不代表live goodput或steady-state。

兩塊live計畫仍固定[Chunk 0, Chunk 1]，原profile／waveform／TB未更動；但這輪沒有開始本批、沒有新PCAP／raw、沒有7708-byte新重建或媒體解碼結果，亦沒有Totem命令。不能記為`MP4_16QAM_RF_TWO_CHUNK_PASS_ONCE`或任何transport/content PASS。

## 交接

具體修正點是：positive-smoke fixture複製archive時需排除舊`DATA_READY.json`／`JOB_RECEIPT.json`等job控制收據，並讓新DATA_READY位於空白的本次job root。此缺陷不代表RF／PHY失敗；但本輪只允許的正向交接沒有完整通過，因此到此停止。要再驗證須另行開始新工作並使用新的隔離output；現存失敗attempt與原證據保持不動。

候選與前置契約見[上一輪live adapter準備報告](../HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/REPORT.md)及[待授權命令](../HELIX_MP4_16QAM_BWLOW_LIVE_ADAPTER_PREP_001/PENDING_LIVE_COMMANDS.md)。此報告的[RESULT](RESULT.json)、[來源索引](SOURCE_IDENTITY.json)、[smoke收據](SMOKE_GATE_RESULT.json)只描述本輪實際完成階段。
