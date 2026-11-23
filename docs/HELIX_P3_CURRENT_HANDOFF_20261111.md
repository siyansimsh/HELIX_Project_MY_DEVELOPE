# HELIX P3 目前交接（2026-11-11）

## 2026-11-11 最新主目標與正式影片入口

**主目標已切換為正式 30 秒 MP4 端到端傳輸。固定順序：conducted 驗證 → 同一影片 OTA 穩定傳輸 → 教授 demo → sensing。**

使用者已選定既有 47 塊湖景：30.058 秒、854×480、12 fps、有聲、121,772 bytes；SHA-256 `1929b0f358fbd05362425c64b69316e543b1b7490201462683941558b54ae19b`。不換片、不剪輯、不轉碼。

正式入口為 [helix-p3-mp4](../research/HELIX_P3_MP4_30S_CONDUCTED_PREP_20261111_001/helix-p3-mp4)，狀態 **P3_FORMAL_30S_CONDUCTED_ENTRY_READY_NOT_RUN**。已完成 47 塊離線封裝／重組 SHA、47 個實際 native 設定路徑、17 項新入口測試；本輪無板卡存取／RF／新正式 campaign 或 RF claim。一次完整影片 47 acquisition／94 TX／47 RX；兩次 94／188／94，皆 0 retry／0 ILA。見[操作命令](../research/HELIX_P3_MP4_30S_CONDUCTED_PREP_20261111_001/OPERATOR_COMMANDS.md)及[最終收據](../research/HELIX_P3_MP4_30S_CONDUCTED_PREP_20261111_001/FINAL_RESULT.json)。

已完成的短片與控制診斷封存於 `results/p3_diagnostic_20261111_001`：P3 真實 session `P3_20261111_2005`，6/6 完整接收與 CRC／TB SHA 通過。此成果只代表 7,708-byte 短片，不代表正式長片 conducted／OTA 通過。短片與 25 ms 診斷不再追加測試。既有 P3 BOOT 與 timestamp adapter 不變；`results/p3_comparison_20261111_003/p3_campaign` 永久保持 STOP，不補跑。

下一步為正式影片的現場確認與另一次 RF 授權；本文件不構成 RF 授權。正式影片通過後才進入同片 OTA，不因準備完成而宣告穩定傳輸。

## 以下為較早的歷史交接／規劃（狀態以上方最新紀錄為準）

## 目前狀態

- **P3 live entry：`P3_LIVE_ENTRY_READY_NOT_RUN`。** 11/11 完成兩版本入口連結、封裝與離線檢查；沒有 BOOT 重建、SD 部署、板卡存取、狀態讀取、RF、ILA 或 decoder 執行。
- **P3 整板候選：`P3_INTEGRATED_BUILD_READY_NOT_DEPLOYED`。** 11/10 的整合建置、有限控制回歸、routed timing 與 BOOT 封裝檢查完成；候選未部署。原設計既有 CDC 問題仍須與新增路徑結果分開看待。
- **隔離 TX 供料修補：`P3_OFFLINE_FIX_VALIDATED_NOT_DEPLOYED`。** 固定離線回歸 S0～S3 為 24/24、有限控制測試 9/9；原版 S3 的空讀／舊樣本重播可重現，修正版固定 S3 通過。這不是實板驗證。
- E1 曾有兩筆 CRC FAIL；P1 離線分析指出 Host 時序關聯，但**尚未證明實板 TX FIFO 根因，也未由 P3 候選宣告修復**。

## E1、P1 與 E2 脈絡

E1 固定 18 acquisition／36 TX／18 RX 已完成；10→20→10 dB 接收為 6/6→0/6→6/6，10 dB 下 10 PASS、2 CRC FAIL。P1 對照兩筆 FAIL 與同 payload PASS，涵蓋 12 筆 10 dB capture：兩筆 FAIL 的 measured Host-PCAP 最大 gap 為 287／300 µs，十筆 PASS 為 5～208 µs。觀察到 Host 時序關聯，沒有據此宣告實板 TX FIFO 根因。

E2 的 S0／S1／S2 通過；S3 的 400 µs 空檔重現 upsample FIFO 空讀後重播樣本，成為 P3 固定離線修補回歸的來源。E2 與 E1 的原始 PCAP、capture、逐列 metrics、機器收據與封存 SHA 清單留在本機，未上傳。

## 候選原始碼

以下均在隔離 research 路徑，尚非 production RTL：

- [TX grid buffer 候選](../research/HELIX_P3_INTEGRATED_BUILD_20261110_001/src/tx_buffer_top.v)
- [TX upsample 候選](../research/HELIX_P3_INTEGRATED_BUILD_20261110_001/src/TxUpsampleIFS_top.vhd)
- [AXI-Lite 狀態介面](../research/HELIX_P3_INTEGRATED_BUILD_20261110_001/src/TxUpsampleIFS_AXI_LITE.vhd)
- [Host P3 adapter](../research/HELIX_P3_INTEGRATED_BUILD_20261110_001/host/p3_application_adapter.cpp) 與 [控制契約](../research/HELIX_P3_INTEGRATED_BUILD_20261110_001/CONTROL_CONTRACT.md)
- [P3 live entry main](../research/HELIX_P3_LIVE_ENTRY_20261111_001/source/p3_main.cpp) 與 [runtime entry](../research/HELIX_P3_LIVE_ENTRY_20261111_001/source/runtime_entry.py)
- [固定離線回歸設計](../research/HELIX_P3_TX_REPLAY_20261110_001/DESIGN.md)、[候選 buffer patch](../research/HELIX_P3_TX_REPLAY_20261110_001/patches/tx_buffer_top.v.patch)

## Git 發布範圍

本次 Git 僅整理人工交接文件、必要原始碼、patch 與測試／建置腳本。Vivado 生成 netlist/IP、XCI JSON 設定、BIT、BOOT、LTX、XSA、DCP、執行檔／物件檔、CSV/JSON 機器收據、PCAP、raw capture、逐筆 trace、測試輸出與本機授權/session 資料均留在本機，未納入 Git。因此 GitHub 上的程式與摘要**不是可直接部署的完整包，也無法單靠這次推送重建上述證據**。

下一步須先做候選與封存輸入身分核對，再由使用者另行授權部署及有界實板對照；本文件不構成操作授權。
