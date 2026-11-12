# HELIX Real-Time SISO ISAC

固定主線：exact 4.900 GHz、BW_LOW、30 kHz SCS、1740 subcarriers、QPSK 490/1024、TX7.2x → RX7.2x → Host。

恢復時先讀 [HANDOFF_CURRENT.md](docs/HANDOFF_CURRENT.md)、[CHECKPOINT.json](state/CHECKPOINT.json)、[PROGRESS.md](docs/PROGRESS.md)，再核對 Git 與最後收據。完整任務在 [TASK.md](docs/TASK.md)。後續對話只須要求「讀取 `HELIX_REALTIME_SISO_ISAC/docs/HANDOFF_CURRENT.md` 並繼續」。

本子專案優先重用 `tools/helix_isac_demo`。歷史 11/11 MP4、11/12 單 JPEG RF 結果保留原位；新輸出只寫本子專案 results 的新目錄。Saved RF Replay 是本次 Host 重播，不能計為本次 RF 驗證。當前新 RF、部署與接線授權均為無。

可執行的目前入口：

```bash
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac resume-check
HELIX_REALTIME_SISO_ISAC/scripts/test
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac status
HELIX_REALTIME_SISO_ISAC/scripts/helix-isac stop
```

啟動／HTTPS Camera／驗證見 [Host Demo Runbook](runbooks/HOST_DEMO.md)，證據見 [EXPERIMENT_INDEX](docs/EXPERIMENT_INDEX.md)。目前有 Saved RF Dashboard、HTTPS/token Camera ingress、canonical QPSK prepare、有限常駐 encoder／decoder、Synthetic RD 與 P3 guard 候選。真實手機、persistent RF／OTA／風扇 RD 尚未完成；不得將 Host PASS 當成這些項目的驗收。

環境：Python 3.10、NumPy、Pillow；新鮮 encode／decode 另需既有 MATLAB＋5G Toolbox，browser proof 需已安裝的 Chrome，native candidate test 需 g++；native session build 另用既有 Boost Property Tree 與 OpenSSL headers/library。沒有安裝全域套件、修改系統 trust 或 firewall。

已新增只接受 loopback 的 native Session owner，10 個真實 Host UDP／synthetic peer 情境通過；來源與限制見 [NATIVE_SOURCE_AUDIT.md](docs/NATIVE_SOURCE_AUDIT.md)。這仍不是實板 RF 入口。

有限 native capture → 新鮮常駐 MATLAB decode → CRC/TB/JPEG → Dashboard 已接通，並有同批次桌面／390px Chrome 顯示證據。來源與多 TB attribution／更正規則見 [CAPTURE_STREAM_CONTRACT.md](docs/CAPTURE_STREAM_CONTRACT.md)。尚未接上 runtime acquisition 或真實相機 RF。

多 TB 也已完成 Host 整合：兩張各3 TB的合成 JPEG，6/6 fresh CRC／2完整frame／桌面及390px同批次顯示通過，80項Host/network回歸通過。接續 runtime submit／acquisition-decode overlap；仍不是 continuous RF 資格。

常駐decoder已提供READY後逐筆publish/collect與最多2筆in-flight回壓，真實MATLAB及合作式／CLI停止通過。新synthetic stream plan已接通有限native acquisition/decode交錯：第一張JPEG完成時後續grid尚未產生，6/6CRC與雙actor stop通過。103項Host/network回歸通過；仍非dynamic camera／continuous RF。見 [STREAM_OVERLAP.md](docs/STREAM_OVERLAP.md) 與 [DECODER_SESSION.md](docs/DECODER_SESSION.md)。
