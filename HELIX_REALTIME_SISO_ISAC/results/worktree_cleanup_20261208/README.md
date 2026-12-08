# P3PD live RD 的 GTK 繪圖停滯（2026-12-08）

**低優先，保留工作區差異。** 12/03 的 P3PD RDGUI 使用本機 Matplotlib 視窗。V3 使用網頁 dashboard，影像與 RD 的展示不經這個 GTK 繪圖迴圈。此次留下的 patch 以 `62aa695d4` 為基準，涵蓋 `src/helix_isac/capture/p3/rd_loop.py` 和 `scripts/test-p3pd-live-rd`。它將 RD 計算與存檔交給獨立程序，再由 GUI 讀取成品。[工作區 patch](p3pd_rd_gui_wip.patch)

| 邊界 | 12/08 零 RF 重測結果 |
|---|---|
| Headless，OFFLINE_SHIM | 5/5 PASS（完整、缺窗、繪圖阻塞、STOP、故障注入），五案 RF 操作均為 0。阻塞案第一張繪圖用時 10.042 s，最後一個 burst 比第一張顯示完成早 7.891 s。[測試收據](../p3pd_rd_cleanup_20261208_headless_001/RECEIPT.json) |
| GTK3Agg，私人 Xvfb | 第一案 native COMPLETE，272/272 grids，17 張 RD 均已存檔，僅 1 張留有顯示時間。326 s 無進展後結束 viewer。[native 收據](../p3pd_rd_cleanup_20261208_001/complete/p3_run/P3_SESSION_RECEIPT.json) |
| GTK3Agg，私人 Xvfb＋XFCE | 同一案 native COMPLETE，272/272 grids，17 張存檔、15 張留有顯示時間，155 s 逾時。主執行緒多次停在 `LiveRD.update → canvas.draw → _wait_cursor_for_draw_cm → set_cursor → GLib.MainContext.iteration(True)`。[native 收據](../p3pd_rd_cleanup_20261208_gtk_002/complete/p3_run/P3_SESSION_RECEIPT.json) · [觀測與堆疊](../p3pd_rd_cleanup_20261208_gtk_002/GTK_DIAGNOSTIC.txt) |

存檔與 native 擷取可在繪圖等待時完成。互動 GTK 回歸仍待通過，12/03 實機停滯當時的呼叫堆疊仍未知。
