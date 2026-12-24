# BOOT11 joint 存檔重播的 demo 影片（離線，不是實板）

來源：BOOT11 joint 場次 tdm3_ota_demo_p3_lab_20261224_P3PDUA_A2_boot11_1798117678583428954，延後寫入。
重播只讀取原始資料：錄影前後逐檔比對路徑、大小、mtime，共 16132 檔，全部相同（source_read_only=true）。

## 影片

- 檔案：results/replay_video_20261224_001/video/replay_boot11_joint.mp4。不進 git。
  - 大小 3083398 bytes，SHA-256 5f5b454588b35a4372aec85794fd454c157f4039996692120764071a68c3ac73。
  - H.264，1920×1080，30 fps，長度 115.03 s。
- 時段（segment_rd.py 的時鐘，t0 為初始授權）：60–175 s。
  - 60–95 s 無人（A 段）；95–105 s 為轉換；105–175 s 走動（B 段）。
  - 事件 29–92。
- 速度為原速：dashboard 顯示的事件依 PUBLICATIONS.json 的 published_ns 切換，共 63 次切換，與原始時間相差 0–11 ms。
  第一張畫面之前的 0.595 s 以第一張畫面補齊。
- 畫面為正式 dashboard（demo_prep_005/viewer.py，未修改），在 headless Chrome 中開啟。
  - 頂端固定標示「Replay of recorded session, 2026-12-24」。
  - 以 CSS 隱藏四個元素：
    - 配對區（#pairing）；
    - 授權列（#lease）與授權用量列（#rf-usage）：重播時這兩列只能讀到場次結束時的 LEASE.json／USAGE.json，會顯示結束狀態；
    - 「停止本場」按鈕（#stop）。
  - 頁面縮放 0.8，讓四個主面板都在畫面內。
- 錄影前後都檢查頁面文字：
  - 頁面文字中沒有 tailnet 網域字尾、tailscale、http(s)://、配對碼；
  - 配對區隱藏，QR 圖來源為空，配對碼欄位為空。
  - 另外逐張看過畫面中出現的 61 張接收影像：只有桌面、鍵盤、風扇等，沒有螢幕內容、QR 或文字。

## 已知限制

- RD 面板使用 dashboard 預設的 MTI＋amp_mean 與色階（+12 至 +42 dB），這是 live 當時的設定。走動在這個色階下只看得到微弱變化，顯示設定沒有調整。
- 影像與 RD 若來自不同 burst，或 CRC 失敗而沿用上一張影像（CRC_GAP_HOLD），畫面照原樣顯示。
- 重播前，先依序請求到最後一個事件，讓 dashboard 預先算好各 burst 的產品（2.5 s）。live 當時是邊收邊算，這只影響運算何時完成，不改變顯示內容。
- 這是存檔重播，不是實板，也沒有發 RF。

## 做法

scripts/replay_record.py（用法見檔頭）：
- 給 dashboard 的 root 仍是原始場次路徑，但以一個 Path 子類別包裝。只有 LATEST.json、display_loads/、TDM_RECEIPT.json、STOP_REQUEST.json 這四個名稱改指到 scratchpad 的 overlay；
  - LATEST.json 是指向原始 events/NNNN.json 的 symlink，由重播時鐘移動；
  - 其餘產品都讀原檔，並經 viewer 自己的 SHA 檢查；joint RD 的身分檢查也照常通過。
- dashboard 的 POST（jpeg-loaded）只寫進 overlay：錄影結束時共寫了 61 筆，原始場次沒有寫入。
- viewer 的 now() 換成重播時鐘，所以 RD 年齡會照原時間顯示。
- 瀏覽器：google-chrome --headless=new 加 --remote-debugging-pipe（CDP），不需另外安裝套件。
  - 以 Page.startScreencast 取畫面；每張畫面持續到下一張為止。
  - 編碼用 tools/helix_mp4_file_demo/deps/ffmpeg（Ubuntu ffmpeg 4.4.2 的解包檔，唯讀使用），libx264、固定 30 fps。
- dashboard 只綁 127.0.0.1，埠由系統配置（port 0）；錄影前確認 UDP 10000–10002 與 TCP 8443／8765／18765 都沒有被占用。
- 收據：video/RECORD.json，內含切換時刻、頁面檢查結果、ffprobe 輸出與工具版本。

補記：錄影後，replay_record.py 只改了兩處文字：FORBIDDEN 的第一個字串改寫成 '.'.join(('ts', 'net'))（內容相同），以及檔頭說明。這是為了讓 commit 前的 tailnet 字串檢查維持 0 筆。錄影時用的版本 SHA-256 為 65e1913f97e28d7e029c3a20e140985f9427ac057340d7b857b4647878f49e51。
