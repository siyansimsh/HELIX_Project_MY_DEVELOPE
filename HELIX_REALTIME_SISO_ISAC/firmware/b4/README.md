# B4 app：NET1 bind 與 LWE1 逐筆登記（以 B2d2 v2 為基礎）

2026-12-01。依 [docs/HW_SW_CONTRACT.md](../../docs/HW_SW_CONTRACT.md) 實作，上板步驟與預期 UART 見
[docs/LAB_B4_KIT_SUPPLEMENT.md](../../docs/LAB_B4_KIT_SUPPLEMENT.md)。**尚未上板。**
二進位檔（ELF、BOOT.bin）與工作目錄都不在 git 裡，只在下表登記。

## 本目錄的檔案

| 檔案 | sha256 | 內容 |
|---|---|---|
| `b4_vs_b2d2v2.diff` | 13d7e0493773aaad039d1c648c5975ed1371f101079eb71d470b3b25a4ec0b0d | `diff -ruN b2d2v2/src b4/src`（不去掉 CR；`main.c`、`udp_driver.c` 的修改行是 CRLF，新檔是 LF） |
| `net1_lwe.c` | 3fcb32d293743546335edf32e277ba82029d307b60af0165cfe46f6230c1100a | 等待 (a)、PFS1 預檢、NET1 identity／stage／commit、ATB (c)、LWE bind、`b4_lwe_send_reply` |
| `net1_lwe.h` | 43f64ad021d0381a9353b485ca85328e48c832e1ea98a14ef16c67c4385907a1 | `B4_TARGET_WAIT_MS 20`、對端 192.168.5.1／90:e2:ba:ed:09:e8、port 10000／10002、本機 192.168.5.128 |

`ps_fpd_atb.c/.h` 和 repo 的 `src/helix_isac/transport/native/ps_fpd_atb.[ch]` 逐 byte 相同（bc5e17e0…／f6e91336…），所以不另外收錄。

## 對 B2d2 v2 的修改

- `main.c`：`clockCFG_init` 後呼叫 `b4_lmk_done()`；`init_drivers` 與 `pfs1_cp("init_done")` 之後呼叫 `b4_net_bringup()`，接著 `pfs1_cp("net_done")`，然後才 `create_udp_task`。
- `udp_driver.c`：`sendUDPcmd` 改成呼叫 `b4_lwe_send_reply(tx_buf, value)`。
- 反組譯確認 MMIO 順序與 XSim TB（`tests/rtl/net_contract_b4/tb/tb_net.sv` 的 `b4_bringup`／`lwe_reply`）相同；PFS1 預檢讀取與 ATB 啟動不在 TB 網表內。

## 建置

```bash
cd /home/lab609/HELIX_fw/b2_ws/b4/Debug
make -s -f ../../Makefile SRC=../src OUT=.
```

| 產物 | sha256 |
|---|---|
| HELIX_freertos_directrf.elf | a471487048d5f459fed2ab33b4626cbbe0313cc1b363d1caac0b02e414b55e6f（text 394132／data 31824／bss 110124，PT_LOAD 0x6a048） |
| BOOT_B4.bin | c806b2f71a22281b2c258652f71dc7fb8399c7549285f4b9ed9a337e232036a7（`results/lab_20261130_001/boot/`，manifest 同目錄） |

被取代：b46e337c…（第一版 ELF，沒有 PFS1 預檢，從未打包）。
警告和 B2d2 v2 相同，只差行號。
