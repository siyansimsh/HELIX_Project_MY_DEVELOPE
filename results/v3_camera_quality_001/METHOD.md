# HELIX V3 相機畫質離線研究

日期為 2026-12-08，專案版本為 0acde1be9。計算使用本機 MATLAB R2025b Update 4、5G Toolbox、Python 3、NumPy 與 Pillow。本目錄保存原始研究的數值與重現腳本。重新執行要能讀到這台 Host 上留存的原始 IQ 與兩組 golden profile。

## 輸入與判定

- 取 fullgrid_rd_20261207_001/products/INPUTS.tsv 中屬於 COMM 的 64 列。tdm23_20261207_230634 提供 2 個 burst，tdm23_20261207_230824 提供 30 個，都是 P3PDUA BOOT04 的靜態 conducted。每窗從 session、RF reservation、JOB、encoder、native BURST、Grid.index 與容器 offset/length 核回 SHA。收據的配對類別為 ORDERED_CANDIDATE，每對窗均完成，stamp 無遺失、序號連續、tick 差 123776。
- 每窗用原 QPSK TX 與 RX，在相反奇偶組的 7 個 OFDM 符號與九個相鄰子載波上估計通道，交替估計頻率響應與各符號共同相位。每個留出符號只擬合一個全頻共同相位。將原量測與預測的差保留為複數殘差場。測試合成式為 Y16 = 10^(-L/20) H X16 + E。X16 使用 repository 版本化 encoder 的完整 gain 與定點 packing，Y16 重新量化為 RX7.2x int16。其他 QPSK 壓力點使用同一個 H、E。每個輸入都保留 SHA。
- 128 個 5379-byte 隨機 TB 採 NumPy default_rng，seed 20261207，每個原始 burst 分配 4 個 TB，同一組 TB 也用於 w0。衰減掃描每個 burst 取第一個 TB。原 QPSK 無額外衰減直接送真實 IQ 入 MATLAB。基準與壓力測試使用一份完整 TB 通過所有 CB、TB CRC 與事後 SHA 的判定。benchmark 重複次數僅供計時。每個壓力點是一組已取得完整 grid 的條件，未模擬新同步、移動通道、射頻非線性或 AGC 反應。
- verify_dsp.py 比對 helix_host_backend.m 與 12/08 V3 保存的 timed_worker。build_decoder 與 decode_received_grid 移除註解、白行、計時標記後，逐行相同。解碼 job 僅帶公共 PHY 與接收 grid，reference 在解碼後核對。
- timing.py 分別使用 12/07 長場與 12/08 實體手機零 RF 場的 HOST_TIMES.jsonl、PUBLICATIONS.json、events 及 encode_times，對上實際 burst。暖態從第三個 JPEG 發布與第二個發布之間的間隔開始。每個 COMM 的成本從 native handoff 起到該輪結束。推估採單次成功交付、來源持續供圖、相同 Host 持久化、額度可用、下一張編碼與前景服務重疊。兩窗異 TB 的假設是兩個 TB 仍各做產品處理和解碼，但只付一次現有 native handoff。第二份 waveform 上傳與新 PL 設計的成本未實測。
- sensing.py 用相同逐子載波的 Hann 權與有效 RE 遮罩，分別計算等權 Y/X 與能量加權 LS 對單位獨立複數白雜訊的方差。jpeg_sizes.py 使用 MATLAB 隨附照片中心裁切、Lanczos、libjpeg 4:2:0，測量不同固定像素與品質的實際 byte 數。模擬照片只用於估計畫質與容量。boundary.py 測試有合法 JPEG 註解段的邊界樣本，核對超出 1 byte 的分段、反序重組及 SHA。

## 重現

從 repository 根目錄執行下面的 Bash 命令。腳本以自身所在目錄存放輸出，因此先複製腳本到一個全新的暫存目錄，讓擷取的 IQ、合成 grid 與解碼中間檔都留在該處。腳本和歷史收據使用本機路徑 `/home/lab609/HELIX_Project_My_Develope`，需要該主機上的原始資料與有 5G Toolbox 授權的 MATLAB。部分報告連結指向只保存在該主機的收據。

```bash
study_dir="$PWD/results/v3_camera_quality_001"
scratch_dir=$(mktemp -d /tmp/helix-v3-quality-XXXXXXXX) || exit 1
cp "$study_dir"/{bind.py,prepare_study.m,models.py,decode_study.m,extra.py,extra_study.m,verify_dsp.py,timing.py,sensing.py,jpeg_sizes.py,boundary.py,evaluate.py} "$scratch_dir/" || exit 1
cd "$scratch_dir" || exit 1
python3 -B bind.py
MATLAB_PREFDIR="$PWD/prefs" /usr/local/bin/matlab -singleCompThread -sd "$PWD" -batch prepare_study
python3 -B models.py
MATLAB_PREFDIR="$PWD/prefs" /usr/local/bin/matlab -singleCompThread -sd "$PWD" -batch decode_study
python3 -B extra.py
MATLAB_PREFDIR="$PWD/prefs" /usr/local/bin/matlab -singleCompThread -sd "$PWD" -batch extra_study
python3 -B verify_dsp.py
python3 -B timing.py
python3 -B sensing.py
python3 -B jpeg_sizes.py
python3 -B boundary.py
python3 -B evaluate.py
```

SUMMARY.json 收錄 PHY、失敗分子、分母、SHA 符合數、時間模型與 full-grid 計算。outcomes.tsv 每列含場次、burst、窗、源收發 SHA、合成輸入 SHA、預期與解出 TB SHA、CB/TB CRC。jpeg_sizes.json 與 framing.json 另列 JPEG 編碼容量與邊界核對。

重現後可用 `cmp outcomes.tsv "$study_dir/outcomes.tsv"` 核對逐 TB 結果。SUMMARY.json 的實測執行時間會隨主機負載而異，capture_list_sha256 也包含當次暫存目錄的絕對路徑。
