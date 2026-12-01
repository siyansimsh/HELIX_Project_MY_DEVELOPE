# P3.1 韌體交付

對應接手指令第 1 項。父映像為 P3 867e2b05，app 為 75bc63fc。本版沿用原本的 BSP、FreeRTOS 啟動、命令表、RF 初始化及封包格式。修改集中在專用 DMA 配置、快取維護及 ETH DMA IRQ 註冊。來源逐檔 SHA 見 [inputs.json](inputs.json)，完整修改見 [p31.patch](p31.patch)。

以子專案為目前目錄，執行 `/home/lab609/.venv/bin/python3 firmware/p31/build.py results/<新目錄>`。本次 [BOOT_P31.bin](../../results/p31_build_001/build/BOOT_P31.bin) SHA-256 為 `41b34a93bce5edd433c085d367941c85281ee94ecb96266bc422f224b48ce2fc`；[ELF](../../results/p31_build_001/build/HELIX_freertos_directrf.elf) 為 `a5c1ee173f80dfc83de08c9a64bd94b3c8eb825f03762ce928cca0c7b2eae7ac`。含 debug 資訊的 ELF 與 map 會記錄建置路徑。

S2MM 完成後 invalidate 實際提交的範圍。MM2S 沿用原送出前 flush。命令 RX、回覆 TX 與 loadSSB 資料位在 linker 配置的獨立 DDR 範圍，各自完整佔用 cache lines；範圍終點為 exclusive。主 task 在 scheduler 啟動後向 FreeRTOS 的 xInterruptController 掛入 IRQ 121／122，採 level-high，沿用兩者的原優先序。命令 parser 保持原版本，包括原有錯誤回報行為。

[分區收據與 DMA 界線](BOOT_MANIFEST.json) 記錄 Bootgen 對原、新映像的直接比較。下一步上板基本回歸要保存開機、連續命令、已知 RX 與 tick 的可觀察結果。當前證據層級為離線編譯、ELF 配置及打包。
