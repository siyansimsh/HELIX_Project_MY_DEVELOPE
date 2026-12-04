# A/B Host 映像修正

新版入口為 `results/p3_session_ab_002/host/p3-session-ab`。P3PD、P3PDU 及 P3PDUA 依已登錄完整 SHA 配對；native 的 A/B 入場、drain 模式和結束清理皆使用同一判斷。原有 K1、輸入波形、DSA、AGC、N=16 與逐輪授權檢查沿用。舊版二進位與證據保存在原本的 001 目錄。[原始碼差異](NATIVE.diff) · [白名單與建置](build.py)

Host SHA-256　`b5f23d208ec97d2a7f2aeb735e9a5b1071e9d9b31cd9f79017445dbfef2d431d`。編譯後測試 36 個名稱／SHA 組合。另以 localhost shim 跑 A、B、Vref 512、bypass，各回收 16/16；注入 DSA staging 錯誤時在 trigger 前停止並還原。shim 路徑本身跳過實體授權，因此名稱／SHA 的結果與資料面結果分別記錄。明確指定 run-id suffix，不從輸出路徑截取字串。本次只做離線驗證。[收據](REVIEW.json) · [新版操作指令](../../runbooks/p3_p0/AGC_AB.md)
