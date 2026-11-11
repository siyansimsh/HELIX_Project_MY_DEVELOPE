# 建置執行紀錄

舊證據、失敗 log、部分產物均保留。最終資格只取 `FINAL_RESULT.json` 指定的產物與成功 gates；下列早期 checkpoint 不可拿來部署。

| 階段 | 結果／處理 |
|---|---|
| synth_ooc | 缺少 XCI 相對路徑指向的 FIR coefficient；補入相同封存 coefficient |
| synth_ooc_002 / resume_003 | IP checkpoint 生成方式修正，產生功能 leaf OOC；此版缺原 BD U0 邊界，已被 004/005 版本取代 |
| XCI output path | 封存 XCI 的相對輸出路徑曾落到本次新建的 `research/generated`；已保存本地 snapshot 與 SHA，後續改為候選內 `generated`；功能參數未變。見 GENERATION_PATH_CORRECTION.json |
| synth_ooc_004 / resume_005 | 以個別 IP create_ip_run 後，完成兩個保留 U0 的 BD wrapper OOC synthesis；是整板實際使用的來源 |
| link_candidate 001/002 | flattened hierarchy 的 create_net/connect_net 路徑不合；檢查停止，未實作；改用 root net 與 `-hier` |
| link_candidate_003 | 換入兩個最終 OOC 後保存 checkpoint；驗證器保留的 Vivado pin object 在 read_checkpoint 後失效，停止於檢查 |
| link_candidate_004 | 從已保存 checkpoint 完成連線，以文字 pin/net 名稱比對原 e81 接線、確認 U0 與 zero blackboxes；保存 linked_p3_004.dcp |
| finalize_constraints 001/002 | 驗證器以介面寬度預期 CDC 暫存器數，未符合合成結果而停止；實際 netlist 顯示來源 25、目的 32（高位 signature 經共享／常數最佳化） |
| finalize_constraints_003 | 恢復原 e81 scoped synchronizer exceptions；依實際 clock 與 3-stage vendor handshake 公式建立新通道上限。有效結果見 CDC_REAL_CLOCK_BOUND.tsv、CONSTRAINT_COMPARISON.json |

沒有修改 clock 週期、增加 timing waiver、放寬原 false-path／multicycle。XPM OOC 產生的 3003 ns fallback 需收緊至實際目的時鐘所算上限，不能直接帶入最終實作。

既有離線 S0～S3 24/24 與原版 S3 失敗引用前輪封存結果。本輪只為新增 arm／事件／CDC／AXI 接入執行必要控制測試及一組固定 S3 六交易回歸，沒有 gap 掃描。
