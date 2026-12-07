# V2 → V2.1

| 邊界 | V2 | V2.1 |
|---|---|---|
| native | `c2ed4d66…` | `550d2de7…`。沿用 V2 已釘選的 linked objects、shim、Guard、註冊映像與 RF 協定。 |
| raw | 每個 Packet 一個 durable 檔 | 依到達順序 append。每 burst 一份 `raw/iq.bin`，含失敗時仍留下的已收資料。 |
| Grid | 每窗一個 `Grid_i.json` 並逐檔同步 | 一個已驗證的 `Grid.index.json`，記錄容器與 slice SHA、offset、長度及原 Grid 元資料。DONE32、stamp、lost 及額外窗驗證通過才發布 BURST。 |
| MATLAB／RD／品質分析 | 直接使用 Packet、Grid | decoder 對相同來源綁定並讀驗過的 w1。RD、dashboard 和舊 checker 可讀相容 view。boot_gate 的獨立 S4 身分條件沿用。 |
| 發布 | durable event ＋帶 path/SHA/size 的 durable LATEST JSON | durable event ＋原子更新指向該 event 的相對 symlink，最後同步父目錄。受配對與產品驗證約束的發布順序沿用。 |
| 計時 | 收據階段及 rolling slots 最後兩個 worker 時間 | 增加每輪與每 burst 單調 spans、當代 worker 細項、Python／native fsync trace，以及 1 Hz 的全機 CPU、磁碟 counters。 |
| 相機 | 正式入列可先於暖機與授權。兩格佇列 | 預覽先於授權，正式 READY 在 deadline 建立後。檔案 producer 可等待相符來源與 SHA 的 encoder 取件收據。消費端保留 bounded session。 |
| 上板／回退 | 原 V2 controller、viewer、runbook 與 binary | 使用 V2.1 新目錄。每場仍重新授權，原有 V2 資產保留。 |

[原 V2 controller](../demo_prep_002/demo.py) · [V2.1 入口](demo.py) · [產品／相機與階段計時](controller.py) · [C++ 逐行差異](native.patch) · [建置收據](native/BUILD_RECEIPT.json) · [格式 reader](../../src/helix_isac/capture/p3/packed_grid.py) · [共同 decoder binder 的格式分派](../../src/helix_isac/capture/p3/tdm_grid.py) · [上板步驟](RUNBOOK.md)
