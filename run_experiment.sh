#!/bin/bash

# 1. 執行 C++ 編譯後的 loopback 程式
echo "[STEP 1] 啟動 C++ Loopback 擷取資料..."
./build/loopback

# 2. 檢查資料是否產生 (以 SPLIT6 為例)
if [ -d "matlab/RX_data/SPLIT6" ]; then
    echo "[STEP 2] 資料擷取成功，啟動 MATLAB 自動解碼與可視化..."

    # 使用 -nosplash -nodesktop 讓畫面專注在圖形結果
    matlab -sd "./matlab" -r "Main_Auto_Processor; pause(5); "
else
    echo "[ERROR] 未偵測到接收資料，請檢查硬體連線。"
fi
