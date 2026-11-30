# HELIX B4.1 A53 控制韌體

套用基底為 B4 的實際建置來源 `/home/lab609/HELIX_fw/b2_ws/b4/src`。在新目錄複製基底，使用 GNU patch 的 `-p1 --binary --fuzz=0` 套用 [B4.1 差異](b41_vs_b4.diff)，保留混合換行。已將全部 34 份還原檔與打包 manifest 逐 byte 雜湊核對。[基底 SHA 與還原結果](../../results/b41_codex_build_001/source_check/RESULT.json)

[Makefile](Makefile) 指向歷史 DirectRF FreeRTOS BSP 與 Vitis 2022.2 編譯器。交付的建置目錄為 [Release](../../results/b41_codex_build_001/Release/)，其工作目錄下執行 `make -f ../../../firmware/b41/Makefile -j2 SRC=../src OUT=.`。重新編譯請使用新的輸出樹。ELF 含 debug 路徑，完整 ELF SHA 取決於建置路徑；封裝身分以已交付的 ELF、map、partition payload 與 BOOT 核對。[打包 manifest](../../results/lab_20261130_001/boot/BOOT_B41_MANIFEST.json)

B4.1 使用 DMA 專屬區、共用 FreeRTOS GIC、level-high IRQ、實際 S2MM 長度與收發失敗上傳。原版 F1 與重建 A 的 PL 沿用。部署條件依[獨立審查](../../results/codex_b4_review_002/REVIEW.md)及[現場清單](../../docs/LAB_B41_KIT_SUPPLEMENT.md)。IRQ／tick 的模型測試、線上回覆封包與實體板卡分開驗證。
