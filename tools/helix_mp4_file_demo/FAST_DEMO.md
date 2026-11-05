# 兩分鐘內開始播放：QPSK 精簡展示候選

2026-11-05 的目標：30 秒、480p、有聲；完整收到影片，全部 CRC／SHA 通過後自動播放；從下指令到開始播放希望在 1～2 分鐘內。這是完整檔案傳輸展示。

精簡入口已完成 Host 檢查，**長片 OTA、無 ILA 的連續區塊收發及兩分鐘達標尚未實測**。它保留原本每塊初始化、一次 priming／一次 measured、timeout、PCAP、清理、CRC 與完整檔案 SHA。全部收發後才啟動一次 MATLAB 解碼。timeout 保存結果並繼續下一塊；控制／清理／計數異常就停止，沒有自動重傳。

此入口省去每塊 Vivado／ILA 啟動、等待與匯出，也不啟動硬體伺服器或變更 USB ACL。BOOT 身分依本次操作者聲明，UART 與專網仍檢查。47 塊之間的間隔會縮短，是否影響實板穩定性仍待觀察。沒有 ILA 波形時，診斷資訊仍包括 UART、PCAP、原始接收資料與原生程式的時間紀錄。

GitHub 發布只包含程式與文件；已準備的 package、媒體與實驗收據是本機資料，不會出現在 clone 目錄。以下 `pkg` 必須指向操作者另行核對的本機 package。文件不是 RF 授權；執行 `receive` 前須另有當次明確授權並核對實際開機 session。

## 已準備的影片

同一支 CC0 湖景的另一個壓縮版本：30.058 秒、854×480、12 fps、H.264 CRF 38、原環境聲 AAC 16 kbps mono。檔案 **121,772 bytes，共 47 塊**；原 CRF 34／63 塊版本保留。

47/47 合成理想 grid 的 fresh PHY decode、141/141 CB CRC、47/47 TB CRC、逐塊內容、完整檔案 SHA、影音解碼與 compiled offline layout 通過。這些是 Host 證據；沒有新的 RF 接收結果。較強壓縮會犧牲細節，畫質可先直接播放素材確認：

```bash
xdg-open /path/to/locally-available/demo_30s_480p.mp4
```

上面的播放只是**來源素材預覽**。

## 正式收發操作

板卡已用 e81 上電，VERT2450 OTA 天線、專網及 USB／UART 接好；不要同時執行其他板卡實驗。先在 Ubuntu 終端機設定：

```bash
cd /path/to/HELIX_Project_My_Develope
demo=./tools/helix_mp4_file_demo/helix-demo-fast
pkg=/path/to/locally-qualified-fast_47-package
"$demo" check --package "$pkg"
```

`check` 只核對檔案，不操作板卡。以下會真正收發一次：

```bash
"$demo" receive --package "$pkg" \
  --boot e81 --ota --session e81_demo_20261105_boot1
```

執行前將範例 session 換成當次唯一且經操作者確認的名稱。重新上電、重開機、換 SD 或重載 PL 後換新名稱；同一次開機可沿用。天線距離若已量測，可加 `--distance-m 實際公尺數`。

入口建立新批次及新結果資料夾，47 次 measured acquisition，合計 94 次 TX／47 次 RX 上限；不重傳。sudo 密碼只在本機終端機輸入。進度視窗顯示實際接收區塊數，全部 CRC／SHA 通過後只播放本批實際接收重組的影片；缺一塊就不播放，不會改播來源或舊影片。

## 查看是否達到兩分鐘

入口會印出本批操作紀錄路徑。播放已開始後，可在另一終端機執行印出的指令，或填入該路徑：

```bash
./tools/helix_mp4_file_demo/helix-demo-fast timing --run /本批操作紀錄完整路徑
```

- `command_to_playback_seconds`：CLI 啟動到播放器進入 PLAYING；含套件檢查、密碼輸入、收發、解碼與驗證。使用同一主機 UTC 時鐘，不是 FPGA 空中傳輸時間。
- `target_met`：上述時間是否 ≤120 秒；沒有合格接收結果與對應播放事件時保持未知，不憑預估宣告成功。
- `sudo_ready_to_playback_seconds`：另列密碼完成後的時間，方便定位人工等待。
- 各塊 `elapsed_seconds` 與 `decode.host_decode_and_assemble_seconds` 以 monotonic clock 記錄，供下一次改善使用。

觀察到 PLAYING 代表播放器開始執行；人眼畫面、喇叭輸出與影音同步仍須現場確認。

## 時間估算與限制

最近成功三塊每塊約 15.4 秒，其中 ILA 啟動到 ready 約 8.44 秒、child 結束到 ILA 收尾約 4.98 秒；完整 child 含初始化／收發／PCAP 分析約 1.85 秒。後兩者由原檔案時間推估，並非新長片測量。47 塊理想 grid 的 MATLAB 離線解碼約 14.36 秒。

以 47×1.85＋14.36 算，約 **101 秒**，再加前置檢查、較大套件核對、重組與播放。工程上先抓 **110～130 秒**；兩分鐘是驗收目標，還不能保證。所有塊成功才會播放；RF timeout 會增加等待或使整片失敗。

目前最有價值的下一筆實板資料是這個 47 塊新入口的完整結果與時間分解。若無 ILA 後失敗，保留失敗塊 UART／PCAP／原始資料，再選有資訊價值的診斷，不自動連續重跑。原含 ILA 的入口仍保留於 [README.md](README.md)。

## 換片

沿用原 `helix-demo media`／`prepare` 先完成新媒體及每塊離線資格，再綁定精簡入口：

```bash
./tools/helix_mp4_file_demo/helix-demo-fast prepare \
  --package /新片已完成的準備包 \
  --output /新的精簡入口包
```

新的 `pkg` 指向最後的精簡入口包。只有 `receive` 會開始 RF。兩分鐘預算取決於檔案大小與實際接收條件，不能把所有 30 秒影片視為相同塊數。
