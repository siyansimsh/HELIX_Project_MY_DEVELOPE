# 網路控制路徑與 RX soft reset 的 XSim TB（bitstream B，2026-12-01）

這是 `results/net_contract_xsim_20261201_001/` 的存檔副本，方便從 git 重現。結果與說明見 `RESULT_README.md`。

- `scripts/gen_netlist.py`：從 B 的 hwh（`results/net_contract_xsim_20261201_001/gen/design_1_B.hwh`，sha256 153c6a0a…，2.3 MB，不收進 git）產生 `gen/`、`gen_rf/` 的 nets／insts／tb_driven。
- `scripts/run_net.py`、`scripts/run_rf.py`：以 `parents[1]` 為根目錄，讀 `gen/design_1_B.hwh` 與 `board/` 的 RTL。要在本目錄執行，需要先把 hwh 放到 `gen/`；目前正式的執行位置是 results 目錄。
- `tb/tb_net.sv`（51a74d38…）：模式 b4、nobind、early、rx8、rx8stall。`tb/tb_rf.sv`：PROFILE 0／1。
- `tb/frame_readreg.hex`、`tb/frame_arp_req.hex`：取自 11/30 B3 的 `b3_retry.pcap`（d4500c11…）。readReg 的 UDP checksum 已更正（0x8c01 → 0x6b14）。

最終收據：`XSIM_RECEIPT_final.json`（PASS_NET_CONTRACT_XSIM，5 個模式，77 項 PASS）、`XSIM_RF_RECEIPT.json`（PASS_RF_SOFT_RESET_XSIM），都在 results 目錄。
XSim PASS 不等於實板資格。
