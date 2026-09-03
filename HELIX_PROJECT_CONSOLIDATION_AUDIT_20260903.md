# HELIX Project Consolidation Audit — 2026-09-03

> 狀態：Phase 1 evidence-driven、唯讀盤點完成；本文件是本次唯一預定新增的 repository 檔案。  
> 範圍：Host、Vivado/Vitis/BOOT、`HELIX_Project_My_Develope` repository、文件、實驗與 evidence。  
> 明確未做：未連線 RFSoC、未 TX、未碰 SD card、未修改 FPGA RTL/BD/constraints、未啟動 Vivado、未 synthesis/implementation、未建立 XSA/BOOT、未搬動環境、未刪除任何既有資料。

> **2026-09-03 後續狀態註記：** 本文件保留盤點時間點的事實與分類，但其
> RX6 主線描述及 xinstall「仍在增長」快照，已分別由
> [`HELIX-ADR-20260903-EXACT4900-RX72X`](docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md)
> 與 [`xinstall writer containment receipt`](results/host_validation_20260903/xinstall_writer_containment/README.md)
> 更新。現行 active candidate 是 exact-4900 RX7.2x + Host；RX6 為
> `FROZEN_UNRESOLVED`，FPGA debug 為保存完整歷史的 `DORMANT_REOPENABLE` track。

## Audit basis、信心與分類規則

本文件以檔案內容、hash、Git object、Vivado/Vitis log、manifest、timing report、BOOT receipt 與既有研究文件交叉核對；mtime 只用來定位事件，不用來判定 canonical。

分類語意：

- **CANONICAL**：目前明確的資料／流程權威；不代表已完成硬體驗證。
- **ACTIVE**：現行工作會依賴；不必然 canonical 或 clean。
- **REFERENCE**：仍有重現、診斷或研究價值，但不應成為一般操作入口。
- **ARCHIVE**：應保存，但退出每日主要視野。
- **GENERATED / REBUILDABLE**：原則上可由已保存 source 與流程再生；仍須先證明 byte/source provenance。
- **OBSOLETE CANDIDATE**：用途已結束，待人工批准後才可處理。
- **UNKNOWN — NEED REVIEW**：血統、唯一性或目前用途不足以安全判斷。
- **REJECTED**：已有 evidence 證明不可 package、deploy 或當 baseline；仍可能要保存負面 evidence。

限制與透明度：

- Audit 未驗證板上「此刻」實際執行的 BOOT；host 無法對正在執行的 FPGA image 做 cryptographic attestation。
- Shell history 沒有留下 2026-09-03 精確的 `source settings64.sh` 命令；成功 log 能證明實際載入的 vendor IP/tool tree，但「建議的 canonical source 命令」是治理建議，不是假裝成歷史事實。
- 未重跑 test。CMake 目前註冊 44 tests，但現有 `LastTest.log` 只留下部分最近測試；過去文件中的 37/37、41/41 屬較早 runner identity，不能外推成目前 working tree 的 44/44。
- `results/split7_2x_matlab_decoder/` 是可被分析流程覆寫的 working-output path，不是 immutable canonical evidence。此 checkpoint 保存的現存內容為 5 packets 中 Packet 0 BER `10690/21504`、其餘 4 packets BER 0；它與先前 commit 的 5/5 BER 0 內容不同，只代表歷史 dirty-worktree 狀態。正式 claim 必須引用 timestamped run directory 與 manifest。
- 稽核子程序曾因 stderr redirect 意外建立 `/tmp/helix_find_errors`（0 bytes）；依本階段 no-delete 原則未移除。它不是 HELIX artifact。
- `~/.Xilinx/xinstall` 的異常 log 在盤點時仍由 host-side、目前 PID namespace 不可見的 writer 持續增長；本文件記錄的是時間點快照。

---

## 1. Executive Summary

### 結論先行

1. **目前不存在單一、乾淨、可重現且同時涵蓋 host、FPGA、Vitis 與 deployed BOOT 的 canonical checkout。** Git 的 clean historical tree、dirty current work、golden BOOT 與 exact-4900 profile 是四個不同角色，必須分開治理。
2. **Golden / fallback BOOT 已由本機 bytes 驗證：**
   - `sdimage/BOOT_directrf_with_pmufw.bin`
   - size `35,106,504` bytes
   - SHA-256 `0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c`
3. **Golden BOOT 的 Vitis packaging lineage 已在兩個 ZIP archive 中找到，已足以保存 FSBL、PMUFW、FreeRTOS ELF、XSA、bit 與 BIF；但對應的原始 Direct-RF Vivado source commit/BD 仍缺失。** 所以 binary 是 golden，current `fpga/` 不能被宣稱為它的 byte-reproducible source。
4. **HELIX implementation 的 active toolchain 是 `/home/lab609/Xilinx/.../2022.2`，不是新裝的 `Xilinx_2022.2_clean` WebPACK tree。** 後者沒有 `xczu48dr-fsvg1517-2-e` part data，不可作 HELIX implementation baseline。
5. **2026-09-03 的實際 Vivado 主流程是 Tcl recreate project，再 batch synth/implementation；不是以既有 XPR 作 source of truth。** v1 產生了 bit 但 timing fail；v2 在 routed timing gate 停止，沒有 bit/XSA/BOOT。兩者均為 **REJECTED / NEVER DEPLOY**。
6. **Current host-only 主線應定義成：**
   - 新實驗的 policy/profile authority：exact `4900 MHz`、BW_MODE_LOW、QPSK、N_RE=145、R=490/1024、TX7.2x、RX6 的 host-only profile。
   - debugging authority：G0 control/provenance、host evidence patch 與 S01 source-faithful fixture。
   - S01 的 2.4 GHz live result只作 frozen diagnostic reference，不升格成新 carrier baseline。
   - 目前沒有可宣稱 canonical 的 exact-4900 live launcher，也沒有 live authorization。
7. Repository 在 audit 前是嚴重 dirty：37 tracked files changed（`+4315/-259`）、28,712 untracked files。Host 與 rejected FPGA work 混在同一 working tree；**必須先不可變地保存，再談切分或 cleanup。**
8. Repository 本體約 14 GiB，其中 `results/` 約 9.2 GiB；三個大型 Vivado result roots 約 8.9 GiB。這些目錄同時混有獨特 evidence 與 generated project，不能整包刪除。
9. Host 上另有一份與 HELIX source 無關的 runaway installer log：盤點快照為 `489,754,241,325` bytes（`du` 約 456 GiB），約以 28 MB/s 增長。這是最高優先 generated delete candidate，但正確順序是 **先找出／停止 writer，再經明確批准刪除**；本階段未處理。

### 目前可安全宣告的四種 authority

| Role | Authority | 判定 |
| --- | --- | --- |
| Golden / fallback runtime binary | known-good BOOT SHA `0da7…2793c` | **CANONICAL / KEEP** |
| Clean committed history baseline | HEAD `0e869000…` 與 `origin/main` `150e9590…` 的相同 tree `aa1dd891…` | **REFERENCE**；不含 8/31–9/3 工作 |
| FPGA source mechanism | `fpga/HELIX.tcl` + `fpga/src/` + `fpga/IP_REPO/` | **CANONICAL MECHANISM / DIRTY CONTENT**；不是 golden BOOT 的已證明 source |
| Current host-only semantics | exact-4900 profile + validation + carrier policy + G0 stage gates | **CANONICAL HOST-ONLY**；hardware `NOT_RUN` |

---

## 2. 2026-09-03 Vivado 正確操作流程

### 2.1 工具版本與環境

成功 log 顯示：

- Vivado `v2022.2 (64-bit)`
- SW Build `3671981`
- IP Build `3669848`
- Target part `xczu48dr-fsvg1517-2-e`
- Board `xilinx.com:zcu208:part0:2.0`
- Vendor IP 實際由 `/home/lab609/Xilinx/Vivado/2022.2/data/ip` 載入

完整 2022.2 toolchain wrapper 可用：

```bash
source /home/lab609/Xilinx/Vivado/2022.2/settings64.sh
```

或：

```bash
source /home/lab609/Xilinx/Vitis/2022.2/settings64.sh
```

兩者都會載入 Vivado/Vitis/Vitis_HLS；治理上應選一個並固定在未來 runbook。建議以第一個作 FPGA/Vivado canonical entrypoint。這是後續 SOP 建議；現有 shell history 沒有足夠 evidence 證明當天鍵入的是哪一個 wrapper。

不要改用：

- `/home/lab609/Xilinx_2022.2_clean/...`：登記為 WebPACK，probe 找不到 xczu48dr。
- `/home/lab609/Xilinx/2025.2/...`：只在 2026-07-30 historical host simulation evidence 中出現，不是 implementation baseline。

另有 reproducibility warning：Vivado 曾回報 `/home/lab609/.Xilinx/Vivado/2022.2/XilinxTclStore` 不可寫並 fallback 到 install area。未來正式 build receipt 應記錄此狀態。

### 2.2 當天實際路徑

當天不是從 checkpoint 開始，也不是把 `HELIX/HELIX.xpr` 當 source of truth。主要流程是：

1. **Part/toolchain probe**
   - CWD：repository root
   - evidence：`vivado.jou`、`vivado.log`
   - batch source：`/tmp/helix_vivado_2022_2_original_part_probe.tcl`
   - 結果：original 2022.2 install 成功匹配 part；clean WebPACK probe 無匹配。
2. **v1 recreate**
   - `create_project.tcl` 設定 `repo`、`out`、`project_root`。
   - 設 `::origin_dir_loc` 為 repository 的 `fpga`。
   - source `fpga/HELIX.tcl`，建立 `project_r3/...xpr`。
3. **v1 synth/implementation**
   - `run_synth_impl.tcl` open recreated XPR、reset `synth_1`/`impl_1`、執行到 `write_bitstream`。
   - 產生 routed DCP、reports 與一個 copied bit。
   - 後驗 timing：WNS `-3.944 ns`、TNS `-122.786 ns`、32 setup endpoints。
   - **流程缺陷：bitgen 在 timing acceptance gate 前發生。bit 必須標為 REJECTED。**
4. **v2 recreate + fail-closed route**
   - 重新由 Tcl 建 project。
   - synth、place、route、timing report。
   - narrow CDC what-if 移除新 observability CDC path 後仍有 WNS `-0.100 ns`、TNS `-1.193 ns`、25 endpoints，落在既有 RFADC→AGC path。
   - timing gate 故意停止；沒有 bit、BIF、manifest、XSA 或 BOOT。
5. **當天沒有**
   - export XSA
   - 啟動 Vitis workspace
   - bootgen/package BOOT
   - SD write、board program、UART、runner、RF path 或 TX

### 2.3 當天 project/source/output map

| Item | v1 | v2 |
| --- | --- | --- |
| Source repo | `/home/lab609/HELIX_Project_My_Develope` | 同左 |
| Source-of-truth mechanism | `fpga/HELIX.tcl` + `fpga/src` + `fpga/IP_REPO` | 同左，但 source 已有 CDC revision |
| Project | `results/host_validation_20260903/rx6_ldpc_observability_v1/project_r3/HELIX_rx6_ldpc_observability_v1/HELIX_rx6_ldpc_observability_v1.xpr` | `results/host_validation_20260903/rx6_ldpc_observability_v2_cdc/project/HELIX_rx6_ldpc_observability_v2_cdc/HELIX_rx6_ldpc_observability_v2_cdc.xpr` |
| Synth run | XPR 下 `.runs/synth_1/` | 同類路徑 |
| Impl run | XPR 下 `.runs/impl_1/` | 同類路徑 |
| Routed DCP | `design_1_wrapper_routed.dcp`, 130,561,486 B, SHA `58e60f93d1f5452628fb243a1307d2cd4c14dbd4862a27ba0298c3f85071adcc` | 130,932,129 B, SHA `00663eab0102df2c5a4f1fd143344c7b244a863429e016c79405f4a7d274dc65` |
| Bit | `BOOT_rx6_ldpc_observability_v1.bit`, SHA `57018f2fd277b35d98d4b89a9c13b348c3f5b9e7485b24ee94d3ad8fa0585f35`；**REJECTED** | 無，by design |
| XSA | 無 | 無 |
| BOOT | 無 | 無 |
| Reports | `reports/{ip_status,synth_*,route_*}.rpt` | `reports/`、`BUILD_STATUS.md`、CDC/timing what-if reports |
| Generated | project、project_r1、project_r2、project_r3、`.cache/.gen/.runs/.sim/.ip_user_files`、journals/logs | project、同類 generated dirs、journals/logs |

### 2.4 幾個月後重現時應知道的 caveat

- `HELIX/HELIX.xpr` 是 2026-09-01 `recreate_project4.tcl` 在 repo cwd 產生的 default project，後來以 GUI 開啟檢視；它是 **GENERATED / REFERENCE**，不是 source authority。
- v2 build log 結束時間早於現存 `run_synth_impl.tcl` 與 `constraints.xdc` 的修改時間。因此目前 script/source 不是當時 build 的 byte-exact inputs；在建立 source snapshot/hashes 前，不可整批清掉 `.gen`。
- 未來正式 build SOP 應先 hash clean source snapshot，再 recreate，再 timing gate，最後才允許 bit/XSA。這次報告不執行該流程。

---

## 3. Host 上 Vivado / Vitis / BOOT inventory

### 3.1 Tool installation inventory

| Directory | Version / content | Origin / purpose | Current status | Recommended action |
| --- | --- | --- | --- | --- |
| `/home/lab609/Xilinx/{Vivado,Vitis,Vitis_HLS}/2022.2` | Full 2022.2; xczu48dr 可用 | 當天成功 implementation toolchain | **ACTIVE / CANONICAL TOOLCHAIN** | KEEP；不要搬動 |
| `/home/lab609/Xilinx_2022.2_clean/{Vivado,Vitis_HLS,Model_Composer}/2022.2` | 2022.2 WebPACK；無 xczu48dr | 新安裝／probe | **REFERENCE / NOT HELIX-CAPABLE** | UNKNOWN—NEED REVIEW；不是 active |
| `/home/lab609/Xilinx/2025.2` | Vivado/Vitis/Model Composer/PDM | 7/30 simulation | **REFERENCE** | KEEP 或日後獨立工具治理；不得混入 2022.2 implementation |
| `/home/lab609/.Xilinx/xinstall/xinstall-2026-09-02_22-07-35.log` | runaway installer error log | 重複 invalid-choice error | **GENERATED / ACTIVE GROWTH** | P0 stop-writer investigation；明確批准後 DELETE |

Runaway log 快照（2026-09-03 02:58:42 +0800）：

- apparent size `489,754,241,325` B
- allocated `du` 約 `456 GiB`
- 24 秒樣本約增加 678 MB（約 28 MB/s）
- filesystem 尚餘約 2.8 TiB
- sandbox PID namespace 內 `lsof/fuser/ps` 未看到 writer；這不等於 host 沒有 writer

### 3.2 Vivado project / checkpoint inventory

| Project / directory | Vivado | Purpose / lineage | Unique work / outputs | Status | Recommended action |
| --- | --- | --- | --- | --- | --- |
| `fpga/HELIX.tcl` + `fpga/src/` + `fpga/IP_REPO/` | generated by 2022.2 | Nominal full-design recreation mechanism | source/IP/prebuilt IP DCP；audit-time Tcl SHA `3c8c814ec24e88117b00589aac932975608ad1ca0b7e993a435d89447ada3a7a`；current files dirty | **CANONICAL MECHANISM / ACTIVE / NEEDS SNAPSHOT** | KEEP；不得 cleanup |
| `HELIX/HELIX.xpr` (~48 MiB) | 2022.2 | 9/1 accidental/default Tcl output；GUI inspection shell | BD/generated source，無 accepted bit/XSA | **GENERATED / REFERENCE** | source snapshot 後 cleanup candidate |
| `HELIX_2022_license_run{,2}/` (~100 KiB each) | 2022.2 | license probe attempts | 無 unique accepted output | **GENERATED / OBSOLETE CANDIDATE** | 待批准 cleanup |
| `ZCU111_fs3966_4x4_5G_NR_2022_2{,_v2}/` (62 MiB + 6.8 MiB) | 2025.2-era generated IP context despite name | 7/30 SSB/Tx IP temporary generation | only `*.tmp/...project.gen` content | **GENERATED / REBUILDABLE** | 保留相關 source/evidence 後 cleanup candidate |
| `fpga/IP_REPO/tx_buffer/project/tx_buffer.xpr` | 2022.2 | Packaged-IP development reference | source-tree project；generated subdirs | **REFERENCE** | KEEP project intent；cache/gen/runs conditional cleanup |
| 7/30 `results/host_validation_20260730/*/project/*.xpr` (~21 projects) | 2025.2 xsim | SSB/packet-sync/RTL simulation experiments | simulation evidence mixed with caches | **HISTORICAL REFERENCE** | archive evidence；generated project trees conditional cleanup |
| 9/1 `rx6_atomic_fork_build_v1` (~3.3 GiB) | 2022.2 | Atomic-fork candidate recreated from dirty repo | timing-closed routed DCP, bit, packaged BOOT, reports/manifests | **REFERENCE / NOT GOLDEN** | archive core evidence；generated subtrees conditional cleanup |
| 9/3 observability v1 (~1.9 GiB) | 2022.2 | Direct CDC observability attempt | routed DCP + timing-invalid bit | **REJECTED REFERENCE** | NEVER DEPLOY；distill/archive then cleanup generated portions |
| 9/3 observability v2 CDC (~1.9 GiB) | 2022.2 | CDC revised attempt | routed DCP + reports；no bit | **REJECTED REFERENCE** | NEVER DEPLOY；retain BUILD_STATUS/reports/DCP/snapshot |

Repository-level artifact count快照：

| Type | Count | Note |
| --- | ---: | --- |
| XPR | 36 | 32 under `results/`、1 under `fpga/`、3 root generated |
| persistent XSA | 0 | Golden XSA exists inside archive, not as a repo file |
| BIT | 4 | includes duplicates/generated candidates；none accepted as new baseline |
| DCP | 1,053 | 約 1.62 GB；1,031 under results；source IP DCP exceptions must be kept |
| BIF | 1 | Atomic-fork candidate |
| BOOT-like BIN | 3 | golden, older tracked BOOT, atomic candidate |

### 3.3 Vitis / firmware / golden archive inventory

| Artifact | Evidence | Status / action |
| --- | --- | --- |
| `/home/lab609/下載/HELIX_directrf_build_backup-20260819T214920Z-1-001.zip` | 12,145,739 B; SHA `1ca836102c6cc0e3db89100a1a062e420a627fcbb4e398cf5e930c81e24f7bb2`; BIF、DirectRF bit、兩份 golden BOOT | **CRITICAL KEEP / ARCHIVE** |
| `/home/lab609/下載/HELIX_vitis_directrf_ws_noboot-20260819T214942Z-1-001.zip` | 88,043,098 B; SHA `9092f3f3310885dcf32b18b2d9fdb2879fc665abf289e1e7f3786e407d5a0d4d`; Vitis 2022.2 workspace、platform、XSA、FSBL、PMUFW、FreeRTOS/baremetal source | **CRITICAL KEEP / ARCHIVE** |
| `/tmp/helix_directrf_import_20260820_S0kU4K` (~428 MiB) | existing extraction of Vitis archive；later scripts use absolute paths | **GENERATED but temporarily referenced**；先消除 absolute dependency，後續才可清 |
| Persistent unpacked Vitis workspace | 未找到 | Reproduction currently depends on archive；NEEDS REVIEW |

Golden archive 內已核對的 members：

| Member | Size | SHA-256 |
| --- | ---: | --- |
| DirectRF bit | 34,437,478 B | `422217dd12ca4c3c99167739d6c5f2e2f6e73af7d0f81425b580196f65b178dc` |
| XSA | 5,508,264 B | `1ce399dea88d8f6232eb24b52e80020cf0afc907406b61910c1cfcf7b8985c5b` |
| FreeRTOS ELF | 2,001,080 B | `75bc63fc1965874aa740148d979590cd50e8f08ba7aa13c81b4c556ab75e721b` |
| FSBL ELF | 502,680 B | `7e4b7197732847052a8075e9524d96c5e3dd245d4064bae703603c5574ac02c5` |
| PMUFW ELF | 495,696 B | `c12ef52a8aeaa6fea4ff64d295f9ab7adcdbb9facfae244ac3f0cedb9d70f562` |
| Packaged BOOT | 35,106,504 B | `0da7ec42…2793c` |

XSA metadata是 Vivado 2022.2、ZCU208/xczu48dr、含 bit；另有 `BoardId/uniqueName=zcu111` 與 ZCU208 board/part 不一致的 anomaly。這是 historical metadata，要記錄，不應未經分析就「修正」。

### 3.4 BOOT inventory

| Path | Size | SHA-256 | Role |
| --- | ---: | --- | --- |
| `sdimage/BOOT_directrf_with_pmufw.bin` | 35,106,504 | `0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c` | **GOLDEN / FALLBACK / KEEP** |
| `/home/lab609/桌面/BOOT_directrf_with_pmufw.bin` | same | same | byte duplicate；**ARCHIVE COPY**，確保至少兩份後再治理 |
| `sdimage/BOOT.bin` | 35,038,188 | `cc7f87e96073045bfe8693a1d9cfbdafdea11d859a77bc5e9dd0e30e23aa455c` | older/public reference；**UNKNOWN—NEED REVIEW** |
| `results/host_validation_20260901/rx6_atomic_fork_build_v1/artifacts/BOOT_atomic_fork_v1.bin` | 35,106,504 | `224b0e86aeb00867edbbeb028ebc571d53c133f1a4c10659933a40a97ae63df9` | experimental candidate；**NOT GOLDEN** |

Golden SD receipt：

- `results/host_validation_20260901/20260901_224518_sd_boot_known_good_receipt/boot_hash_receipt.json`
- 記錄 mount `/media/lab609/HELIX_DIREC/BOOT.bin` 的同 size/hash。
- B01 profile 另記錄同一 SD 插入與 UART application-ready 的 operator observation。
- 限制：這是 host-side SD identity + operator chain，不是 runtime cryptographic attestation；因此本文件不宣稱現在板上仍必然是該 image。

### 3.5 Lineage

已知 golden chain：

```text
UNKNOWN source commit / UNKNOWN exact Direct-RF Vivado BD in /home/tron-rd
  -> HELIX_directrf.xsa (1ce399de…5c5b, Vivado 2022.2)
  -> DirectRF bit (422217dd…b178dc)
  + FSBL (7e4b7197…02c5)
  + PMUFW (c12ef52a…f562)
  + FreeRTOS ELF (75bc63fc…e721b)
  -> BIF / bootgen package
  -> BOOT (0da7ec42…2793c)
  -> archive ZIPs
  -> repo golden copy / SD hash receipt
  -> same-SD insertion + UART-ready operator observation
```

缺口：既有文件指出 Direct-RF GUI/source modification 曾只存在 `/home/tron-rd` build tree，且 ARM source 中 `NCO_init()` 狀態也與 public/current source 不完全一致。因此：

- **Golden binary lineage：足以保存與辨識。**
- **Golden source reproducibility：尚未閉合。**
- **Current `fpga/HELIX.tcl`：不能被推論為 golden BOOT source。**

9/1 atomic-fork chain：

```text
dirty repo FPGA source
  -> Tcl recreated license_project5
  -> routed DCP a273b00971db66335404dbf0d9743660c5adaea6a58b1a17ff8bf6dd6fb500f0
     (WNS +0.004 ns)
  -> bit 1461bcdbc9611c7efce12d8b2a4c058e709822d563e05b0eff44aff1113d69dd
  + /tmp archive-derived FSBL/PMUFW/application
  -> BOOT 224b0e86aeb00867edbbeb028ebc571d53c133f1a4c10659933a40a97ae63df9
  -> candidate manifest / reports
  -> later operator-attested deployment record
```

它曾被部署的 evidence 不會使它成為 accepted baseline；它仍是 experimental/reference，且不是 user 指定的 known-good hash。

---

## 4. Canonical version / Golden fallback 判定

### 4.1 Canonical 不能只是一個「最新目錄」

Audit 前 Git state：

- branch `checkpoint/2026-08-03-pre-p0`
- HEAD `0e869000bbe794ccd3f1654e63429919a3776761`
- `origin/main` `150e959055cdd72bae19cc39e5ffbfa6e47c17ec`
- 兩者 commit 不同，但 tree 都是 `aa1dd891d3440e82ec49acc5b49e05570a32b731`，內容相同
- 37 modified tracked files，`+4315/-259`
- 28,712 untracked files
- HEAD 自 2026-08-03 後未移動

所以：

- Clean Git tree 是可識別的 historical source baseline，但沒有目前 host-only/governance work。
- Dirty working tree 含有有價值的新 host code、profiles、docs，也混有 rejected FPGA observability RTL。
- 任何「以 mtime 最新」或「build/ 現在能執行」的 canonical 判定都不成立。

### 4.2 今日角色判定

| Role | 判定 | 不應誤解為 |
| --- | --- | --- |
| Golden / fallback | `BOOT_directrf_with_pmufw.bin` + hash + SD receipt + ZIP lineage | 不等於 current repo 可 byte-rebuild |
| Current FPGA development source | **尚未正式建立**；nominal mechanism 是 dirty `fpga/` | 不等於 v1/v2 generated XPR |
| Current host-only policy | exact-4900 policy/profile/validation | 不等於 hardware baseline |
| Current host-only debug reference | G0 + host-evidence patch + S01 fixture/result | 不等於 2.4 GHz 新實驗 policy |
| Historical validated/diagnostic | B01/R01/S01、140-packet corpus、過去 2.4/4.95/5.25 campaigns | 不應留在一般 operator 主入口 |
| Rejected FPGA work | 9/3 v1/v2 | 絕不可 package/deploy |

### 4.3 Host-only mainline 的明確邊界

**主線現在停在 host/control/evidence：**

1. `docs/HELIX_EVIDENCE_DRIVEN_STAGE_GATES_20260902.md`：仍在 G0；G1 未重新開啟或通過。
2. `docs/HELIX_HOST_ONLY_EVIDENCE_PATCH_20260902.md`：LDPC twice-read receipt、stale UDP fail-close、effective scheduler receipt；沒有 RTL/firmware/BOOT/PHY change。
3. S01 source-faithful fixture：凍結 control/order 作 discriminator。
4. S01 separately authorized historical result：20/20 received；Packet 0 約 BER 0.495/CRC fail，Packets 1–19 exact/CRC pass。它支持 startup/acquisition phenotype，但不是 root-cause proof，也不支持 RTL/BOOT change。
5. `docs/RX6_C3_*` offline analysis：lastIn/CB2 timing hypothesis 是 model-based evidence，不是 board root cause。
6. 9/3 passive observability：timing rejected，停止於 offline evidence。

新實驗定義的 authority 是：

- `experiments/waveform_profiles/4p9_qpsk_n145_r490_bw_low_tx7_2x_rx6.json`
- SHA `ccb5784d4ee7580ca3e6b2cb63e31f5805ef83bdcf7429709d1af38d2b8feb59`
- MATLAB validation SHA `20e4d7c0ffd00db16009742f86d5a03046e010329a7afc74fb0ac7a1f14702a3`
- Catalog SHA `2ce3e7ca5944324d1a3d18ec68896ef24f5cbde4a6324416d8d458442c09b4c2`
- Hardware status `NOT_RUN`
- Live status `HOST_ONLY_NOT_HARDWARE_AUTHORIZED`
- Physical HFB-4TO5 port mapping `UNRESOLVED`

因此目前 **沒有 exact-4900 live mainline**；這是正確的 fail-closed 狀態，不應用新 wrapper 繞過。

---

## 5. Repository architecture audit

### 5.1 規模與風險

| Area | Approx. size / count | Observation |
| --- | ---: | --- |
| Repository total | 14 GiB | source、evidence、generated build 混放 |
| `results/` | 9.2 GiB | 科學 evidence 與 Vivado projects 混放 |
| `.git/` | 2.8 GiB | history；不列一般 cleanup |
| `fpga/IP_REPO/` | 910 MiB | runtime/build-critical IP；不能因為大就刪 |
| `build/` | 43 MiB | generated，但含目前唯一 current runner binary |
| 9/1 atomic build | 3.3 GiB | unique candidate + generated tree |
| 9/3 v1 | 1.9 GiB | rejected evidence + generated tree |
| 9/3 v2 | 1.9 GiB | rejected evidence + generated tree |
| 7/30 host validation | 1.8 GiB | historical simulations |
| Top-level results dirs | 約 133 | naming/root conventions fragmented |

目前 `build/experiment_runner`：

- SHA `a45e882b4c6dab784ee1458fc06f0af267222f5bac8575152d11c979c1bc5896`
- 沒有在已檢查 profile、manifest 或 doc 中成為已記錄 release identity
- B01 pin `5f295092…f5e5b`
- host-evidence patch pin `047925fb…1e63`
- S01 pin `c698cdfa…812a`
- 因此 current binary 會使 B01/S01 frozen wrapper hash check 失敗；它是未發布 generated state，不是 canonical executable

### 5.2 A–H classification

| Class | Paths / examples | Governance |
| --- | --- | --- |
| A. Runtime-critical | `CMakeLists.txt`、`include/`、`lib/`、`experiments/experiment_runner.cpp`、`arm_baremetal_app/`、`fpga/HELIX.tcl`、`fpga/src/`、`fpga/IP_REPO/`、waveforms、golden BOOT | KEEP；先 snapshot current dirty state |
| B. Canonical experiment definitions | carrier policy、exact-4900 profile/validation/catalog、stage gates；S01 profile僅 debug reference | 把「new experiment」與「historical discriminator」分開 |
| C. Analysis/post-processing | `matlab/analyze_runner_split6.m`、`analyze_runner_split7_2x.m`、`matlab/decoding_functions/`、P0 decoder、`post_processing/`、offline failure-model tools | MATLAB NR decode仍是 authority；Python supplementary |
| D. Evidence | manifests、raw packets、transport records、run logs、accepted plots、hash receipts、140-packet corpus、S01/B-series、timing reports/DCP | 不可 blanket-delete `results/`；bundle 必須整體保存 |
| E. Documentation | carrier policy、stage gates、G0 audit、host patch、historical index、observability matrix/status | 17 份目前重要新 doc 尚 untracked，治理風險高 |
| F. Historical/superseded | July P02–P07、4.95/5.25、old Direct-RF campaigns、weekly/progress/task notes、legacy commands | ARCHIVE + index；不放 main workflow |
| G. Generated/temporary | `build/`、`.Xil/.gen/.srcs`、`__pycache__`、Vivado `.cache/.gen/.runs/.sim/ip_user_files`、journals/logs、generated XPR copies | 先 provenance extraction，再 cleanup approval |
| H. Unknown | `sdimage/BOOT.bin`、部分 unindexed results、current runner、root misc logs、source-exact build snapshots、active xinstall writer | 不確定不刪 |

### 5.3 現況資料流

```text
dated shell wrapper / conducted_campaign.py / legacy run_experiment.sh
  -> duplicated profile fields, CLI flags and hashes
  -> experiment_runner
  -> dry-run OR no-TX preflight OR separately authorized live capture
  -> result bundle:
       executed_command.txt
       manifest.json
       receive_manifest.json
       run.log
       raw/ metadata/ transport/
  -> manually selected MATLAB split6 or split7.2x decoder
  -> analysis summaries / plots / PASS-FAIL interpretation
```

好的部分是 result-before-hardware receipt、collision avoidance、manifest、exact transport checks 與部分 atomic semantics；主要問題是入口、parameter authority、decoder selection 與 output root 不唯一。

---

## 6. Active vs Historical vs Generated 分類與 segregation strategy

### 6.1 每日主要視野應只留下的 logical surface

**ACTIVE / CANONICAL VIEW**

- 一個 root `README.md` gateway
- 一份 current runbook
- 一份 canonical profiles index
- exact-4900 current profile及其 pinned artifacts
- runner source與一個有 release identity 的 binary/build recipe
- manifest-aware decoder entrypoint
- G0/current debug status
- golden BOOT manifest（不是把所有 binary lineage塞入 README）

**REFERENCE VIEW**

- S01、B01、140-packet corpus與 RX6 offline analysis
- golden Vitis/DirectRF archive lineage
- Sep1 atomic candidate與 Sep3 rejected timing evidence
- IP-development projects與 critical DCP

**HISTORICAL / ARCHIVE VIEW**

- 2.4/4.95/5.25 old campaigns
- July P02–P07、P0、progress/weekly reports
- dated one-off Codex reports
- 2025.2 simulation projects

**GENERATED VIEW**

- build tree、Vivado work tree、caches、journals、temporary extraction
- 不應出現在一般操作文件或 Git status 的主視野

### 6.2 Segregation 原則

1. **先做 logical index，後做 physical moves。** 本階段禁止搬 active environment；下一階段也不應一開始大搬家。
2. Evidence bundle 最小單位是 `manifest + raw + transport + command + log + analysis + hashes`；不能只留圖或只留 raw。
3. Historical doc 不刪；在 canonical docs 中只保留一行結論與 history link。
4. Generated project 不因為可重建就立即刪；先證明 source snapshot與 toolchain recipe足以再生。
5. Rejected bit/BOOT 必須以命名與 manifest 明顯標示 `REJECTED_NEVER_DEPLOY`，不能和 golden artifact 共用目錄視覺。
6. Current workflow 不應要求 operator 先理解 B01/R01/S01/P02/P06 編號。

---

## 7. 文件重複與 superseded 關係

### 7.1 現況

- `docs/` 共有 45 份 Markdown（含 nested sensing doc）。
- 28 份 tracked，17 份 untracked。
- 現行 carrier policy、stage gates、G0 audit、host-only patch、historical index、R1/RX6 observability等重要治理文件都在 untracked set；這表示目前的「操作真相」尚未進入可重現 history。
- Root 只有 `Readme.md`，是較舊 upstream/public artifact 說明，不足以作 current operator gateway；case-sensitive `README.md` 不存在。

### 7.2 建議的 current source documents

| Current role | Existing source to distill | Note |
| --- | --- | --- |
| Policy | `HELIX_CARRIER_FREQUENCY_POLICY_20260831.md` | ACTIVE；exact 4900 authority |
| Stage status | `HELIX_EVIDENCE_DRIVEN_STAGE_GATES_20260902.md` | ACTIVE working roadmap；G0 |
| Host/control audit | `HELIX_G0_CONTROL_AND_SEQUENCE_AUDIT_20260902.md` | Current debug entry |
| Host evidence contract | `HELIX_HOST_ONLY_EVIDENCE_PATCH_20260902.md` | Necessary host guardrails |
| Evidence map | `HISTORICAL_EVIDENCE_INDEX.md` | 應成唯一 history index，不承擔 SOP |
| Debug matrix | `RX_OBSERVABILITY_MATRIX.md` + latest RX6 status | Research/debug reference |
| BOOT lineage | `HELIX_directrf_boot_progress.md` + external archive progress doc | Artifact lineage，不是 experiment runbook |

### 7.3 重複／superseded map

| Older / duplicate cluster | Superseding authority | Action |
| --- | --- | --- |
| `HELIX_experiment_commands.md` 的 2.4 GHz/current claims | 4.9 carrier policy + stage gates | ARCHIVE；不可作 current command source |
| `20260806_DIRECTION_PIVOT.md` | `CODEX_HELIX_CONDUCTED_REPRODUCIBILITY_PIVOT_20260806.md`，再由 stage gates細化 | 合併摘要到 history index；原檔 archive |
| 8/6 pivot內 frequency assumptions | `HELIX_CARRIER_FREQUENCY_POLICY_20260831.md` | 保留歷史，其 carrier 部分標 superseded |
| `HELIX_P0_IMPLEMENTATION_AND_PREFLIGHT_20260803.md` | `HELIX_P0_PORT_MAPPING_CORRECTION_20260804.md`；之後整體 priority 又由 pivot/stage gates改寫 | ARCHIVE；只在 history index列結論 |
| `HELIX_5p25GHz_OTA_Codex_Task.md` | 5P25 profile docs，之後又由 exact-4900 policy取代 current role | ARCHIVE |
| `BW_MODE_LOW_CAMPAIGN_DECISION_20260730.md` | 8/31 exact-4900 host-only semantics | 歷史研究結論保留，不作 current policy |
| `HELIX_OTA_decision_and_next_steps.md` | 文件自身已標 historical/superseded；後續 pivot/stage gates | ARCHIVE |
| P02/P04/P05/P06/P07 dated audits | `HISTORICAL_EVIDENCE_INDEX.md` + current RX6 debug guide | Bundle by campaign/month；退出主 docs list |
| Weekly/progress/review reports | HISTORY_INDEX / CHANGELOG | Archive；不複製全文到 README |
| RX6 C3 root-cause/timing chain | latest passive-observability status + BUILD_STATUS | 保留完整 chain作 evidence；只在 DEBUGGING_GUIDE顯示 current conclusion |

原則：canonical doc 只回答「現在怎麼做、現在知道什麼、何時 STOP」；dated evidence doc回答「當時做了什麼、證據在哪」。

---

## 8. Cleanup candidates（proposal only）

### 8.1 P0 host-level candidate

| Candidate | Estimated impact | Why candidate | Before deletion |
| --- | ---: | --- | --- |
| `~/.Xilinx/xinstall/xinstall-2026-09-02_22-07-35.log` | 456 GiB at snapshot and growing | installer error spam；不是 source/tool install | 找到並停止 host writer；確認不是 active installer；留少量 head/tail摘要與 metadata；取得 explicit approval |

不能在 writer 仍活躍時只刪 pathname；open inode 仍可能持續吃空間，也會丟失診斷線索。

### 8.2 High-confidence generated candidates

以下仍須列清單並取得批准，但技術風險最低：

- Python `__pycache__/`、`*.pyc`。
- Root `.Xil/`、probe-only `.gen/`、`.srcs/`。
- 明確 transient 的 `xelab/xvhdl/xvlog *.pb`、stale `vivado*.jou/log`、`*_run.log`、`unwrapped.stdout`；但 9/3 root Vivado log先留下本文件所列 evidence或 archive copy。
- `build/Testing/Temporary/` stale logs。
- `/tmp/helix_find_errors` 0-byte audit artifact。
- 確認為空且無 parent manifest關聯的 July placeholder result directories。

### 8.3 Conditional large candidates

| Candidate | Size | Keep first | Conditional cleanup |
| --- | ---: | --- | --- |
| 9/1 atomic build tree | 3.3 GiB | manifests、SHA256SUMS、BIF、bit/BOOT、final routed DCP、timing/util/DRC reports、Tcl/log、exact source snapshot | failed `license_project3`、duplicated OOC DCP、cache/gen/runs after rebuild proof |
| 9/3 v1 | 1.9 GiB | rejected bit hash、routed DCP、route reports、logs、Tcl、source/build snapshot、status conclusion | project/project_r1/project_r2；duplicated caches/runs |
| 9/3 v2 | 1.9 GiB | `BUILD_STATUS.md`、routed DCP、timing/CDC what-if reports、logs、source snapshot | bulk cache/gen/runs only after resolving post-build source mtime mismatch |
| 7/30 host-validation Vivado projects | 1.8 GiB | accepted sim inputs/results/reports and source hashes | recreated XPR/cache/sim workdirs |
| Root `HELIX/` | 48 MiB | provenance note that it came from recreate_project4 | whole generated inspection shell after source snapshot |
| `ZCU111_fs3966...` roots | 69 MiB | confirm corresponding IP source/evidence exists | generated `*.tmp/*project.gen` |
| `build/` | 43 MiB | current runner hash/binary until replacement release captured | rebuildable objects/testing after verified clean build recipe |
| `/tmp/helix_directrf_import_20260820_S0kU4K` | ~428 MiB | both ZIP archives + member hashes；remove scripts’ absolute dependency | extracted duplicate workspace |

Repo generated-directory aggregate約 7.75 GB：

- 10 `*.gen`：4,480,354,374 B
- 5 `*.runs`：1,861,821,496 B
- 36 `*.cache`：969,785,938 B
- 22 `*.sim`：438,236,477 B
- `*.ip_user_files`：2,206,388 B

這些數字顯示 cleanup opportunity，不等於可立即刪除清單。

### 8.4 每個 delete candidate 的批准 gate

必須全部回答 YES：

1. Source commit或immutable source snapshot已保存？
2. Toolchain version/part/IP location已記錄？
3. Final artifact、hash、manifest、timing/DRC report已保存？
4. 是否沒有唯一 raw/scientific evidence？
5. 是否實際由 preserved recipe重建過，或至少有足夠 provenance？
6. 是否不被 script以 absolute path依賴？
7. 是否有 reviewer與預估釋放空間？
8. 使用者是否明確批准 exact path？

---

## 9. Archive candidates

### 必須 archive、不可直接 delete

- Golden DirectRF build ZIP、Vitis workspace ZIP、desktop duplicate BOOT與 hash receipt。
- `HELIX_directrf_boot_progress.md` 和 external build progress evidence。
- 9/1 atomic-fork candidate：保留成明確標籤的 experimental lineage。
- 9/3 v1/v2：保留 negative timing evidence、DCP、reports與不可部署結論。
- 2026-07-30 Vivado 2025.2 simulations：保留研究輸入／輸出，generated project可在後續分離。
- 所有 conducted/OTA campaigns，尤其 B01/R01/S01與 140-packet corpus。
- 2.4/4.95/5.25 historical profiles、commands、plots與 reports。
- P0、P02–P07、weekly/progress/direction-pivot docs。
- Legacy `run_experiment.sh`：保留作 history，從 current README移除。它呼叫 `./build/loopback` 與 legacy `matlab/RX_data` 流程，不是 current manifest-first path。

### 建議 archive metadata

每個 archive bundle至少有：

- `ARCHIVE_MANIFEST.json` 或等價 manifest
- role：golden/reference/rejected/historical
- source commit + dirty snapshot hash（若適用）
- tool versions
- artifact path/size/SHA-256
- input/output關係
- validation scope
- rejection/supersession reason
- original result path
- 「可否刪 generated subtree」欄位

不要為每次實驗建立新的文件層；以單一 history index指向 immutable bundle。

---

## 10. 不應刪除的 critical artifacts

1. `sdimage/BOOT_directrf_with_pmufw.bin` 與 SHA `0da7…2793c`。
2. Golden SD receipt、B01 same-SD/UART-ready chain。
3. 兩個 golden DirectRF/Vitis ZIP archives與其中 XSA/bit/FSBL/PMUFW/FreeRTOS ELF/BIF。
4. Git history與所有 current uncommitted/untracked工作，在 immutable snapshot完成前。
5. `fpga/HELIX.tcl`、`fpga/src/`、`fpga/IP_REPO/`，含 source-tree packaged IP DCP；不得 blanket-delete `IP_REPO`。
6. Exact-4900 profile、validation、catalog、SSB/TX waveform與 MAT reference。
7. `matlab/analyze_runner_split6.m`、`analyze_runner_split7_2x.m`、`decoding_functions/`及 decoder所依賴的 reference。
8. B01/R01/S01 raw、manifest、transport、command、log、analysis與 interpretation。
9. 140-packet corpus與 canonical raw hash `f30f82d7…11877` 所在 evidence bundle。
10. Sep1/Sep3 final routed DCP、timing/DRC/CDC reports與 build scripts，至少到 source lineage固化完成。
11. v1 lone timing-invalid bit：保存為 rejected evidence，絕不可用作 BOOT。
12. Current與historical runner binaries，只要仍被 manifest/profile hash引用或尚未有正式 artifact registry。
13. 所有 17 份目前 untracked governance/debug docs，在 review/commit/archive前。
14. `sdimage/BOOT.bin` 在 lineage釐清前。
15. `.git/`；任何 Git GC/LFS/history rewrite都需要獨立方案。

---

## 11. Proposed canonical directory / document structure

這是 **logical target**，不是本階段 move plan：

```text
README.md                         # 唯一入口：角色、STOP 條件、5-minute map

docs/
  SYSTEM_ARCHITECTURE.md
  EXPERIMENT_RUNBOOK.md
  CANONICAL_PROFILES.md
  DEBUGGING_GUIDE.md
  SENSING_PIPELINE.md
  HARDWARE_RF_PATH.md
  BUILD_AND_BOOT_LINEAGE.md
  HISTORY_INDEX.md
  history/
    2026-07/
    2026-08/
    2026-09/

experiments/
  experiment_runner.cpp
  profiles/
    current/
      4p9_qpsk_n145_r490_bw_low_tx7_2x_rx6.json
    reference/
      2p4_*.json
      4p95_*.json
      5p25_*.json
  campaigns/
    reference/
    history/

include/
lib/
fpga/
  HELIX.tcl
  src/
  IP_REPO/

analysis/
  matlab/
  python/

artifacts/
  golden/
    BOOT_MANIFEST.json
    checksums.txt
  reference/

evidence/
  runs/
  reference/
  archive/

generated/                       # ignored or outside repo
  build/
  vivado_work/
  tmp/
```

治理注意：

- 不必為了符合 tree 立即搬 `matlab/`、`results/` 或 `fpga/`；先以 index/README建立 logical roles。
- 大 binary若無法適合 Git，應有 checksum + controlled storage/location；不能只在某人桌面或 `/tmp`。
- Golden、current、reference、rejected四種角色必須從 path與manifest同時看得出來。
- Current docs最多維持約 7–8 個入口；日期報告全部由 HISTORY_INDEX查找。

---

## 12. Human-operable HELIX workflow

### 12.1 目標 workflow

```text
Operator reads README
  -> verifies training, cabling diagram and STOP conditions
  -> selects one profile_id from CANONICAL_PROFILES
  -> runs host-only validate/dry-run
  -> obtains immutable command + artifact-hash receipt
  -> [STOP unless hardware gate and explicit authorization are satisfied]
  -> verifies active BOOT receipt and physical RF path
  -> runs no-TX preflight
  -> [STOP unless separate live authorization is satisfied]
  -> executes experiment
  -> runner atomically captures raw + manifest + transport
  -> one decoder entrypoint reads manifest and selects split/reference
  -> analysis produces machine-readable PASS/FAIL + plots + limitations
  -> result bundle is indexed automatically
```

### 12.2 Operator 應可改與不可改

由 profile schema明列：

- 可改：experiment name、packet count（在 policy range內）、approved result root、explicitly allowed host timing knobs。
- 不可默默改：carrier、RF path、split、N_RE、code rate、expected bytes、waveform/MAT/hash、BOOT identity、attenuation claim、安全 authorization。
- 任一 immutable field drift：建立新 reviewed profile，不在 command line臨時覆寫。

### 12.3 現況 gap

| Goal | Current gap | Required convergence |
| --- | --- | --- |
| 一個入口 | `Readme.md` old；三種 orchestration | 新 `README.md` 指向一個 runner/profile path |
| 一個 profile authority | C++、JSON、catalog、shell、MAT、manifest重複 | JSON/schema作 data authority；runner驗證，不重複 hardcode全部值 |
| 一個 executable identity | mutable `build/experiment_runner`；launchers pin old hashes | release manifest把 source/test/binary hash綁在一起 |
| 一個 result root | root results、operator_campaigns、host_validation、manual、`matlab/RX_data` | one indexed evidence root + type/status metadata |
| 自動 decoder | manual split6/split7.2x選擇 | decoder從 manifest的 split/profile/MAT hash選擇 |
| Current exact-4900 run | physical ports unresolved，hardware NOT_RUN，無 live launcher | 保持 STOP；之後另行授權 mapping/readback/validation |
| Test receipt | current 44/44 未證明 | clean host-only snapshot後產生完整 test receipt |
| BOOT reproducibility | golden source commit/BD缺失 | 從 archives與original source補 lineage；本階段不 rebuild |

今天可安全的 operator state只有 host-only inspection/validation；不可因為已有 profile 就進入 hardware或 live。

---

## 13. Over-engineering / accidental complexity findings

### 13.1 Necessary guardrails — 應保留

- Dry-run 不開 hardware socket。
- no-TX preflight與 live run分離。
- Physical path、attenuation、carrier、operator authorization gates。
- BOOT、runner、waveform、MAT、catalog、decoder hashes。
- Hardware access前先落地 exact command/manifest receipt。
- UDP exact source/length/truncation/overflow與 stale-queue fail-close。
- Scheduler requested/effective state receipt。
- LDPC counters twice-read equality與 capability magic。
- Decoder檢查 manifest/MAT semantics。
- Exact-4900 live fail-closed。
- Vivado timing acceptance必須早於 bit/XSA/package。
- Non-overwrite與 atomic result semantics。

### 13.2 Accidental complexity — 應移除或壓平

| Finding | Evidence / impact | Simplification |
| --- | --- | --- |
| 三種 orchestration | legacy `run_experiment.sh`、`conducted_campaign.py`、dated shell+JSON | 留一個 profile-consuming entrypoint |
| JSON 不驅動 shell | campaign JSON描述一份，shell再複製 flags/hashes | shell只傳 `profile_id` 與少量 run-scoped fields |
| Runner 過大 | `experiment_runner.cpp` 約 6,665 lines、約 74 CLI flags | 不加 wrapper layer；把 profile data移出硬編碼，淘汰歷史 flags |
| Parameter多重 authority | policy/C++/JSON/catalog/shell/MAT/manifest | 明定 input authority與derived receipt |
| Frozen wrapper指向 mutable binary | B01/S01 hashes與 current binary不符 | versioned/released runner artifact |
| 28 shell launchers / 25 profiles | operator需理解日期與 campaign ID | current只顯示少數 approved profiles |
| 44 tests混合 current/history | 完整 current receipt不清楚 | 分 smoke/current/historical suites，保留一個 release receipt |
| Results約133 top-level dirs | evidence查找與 retention困難 | central index；不必立刻搬 raw |
| Absolute paths | repo path與 `/tmp` packaging dependency | manifest-relative path或controlled artifact store |
| Manual decoder split | magic numbers與錯用reference風險 | manifest-driven decoder dispatcher |
| 文件爆炸 | 45 Markdown、current governance untracked | 7–8 canonical docs + history index |
| Preflight語意混淆 | 某些 preflight仍連線/配置 RFDC | 明分 `dry-run`、`hardware no-TX preflight`、`live` |
| Source-text contract tests | 可防 drift，但不是 behavioral proof | 保留必要 contract；不要用更多文字匹配代替 simulation/integration |

判準：新的 check只有在「消除 hidden state、阻止不可逆風險、或形成 durable evidence」時才加入；若只是又包一層既有 wrapper，不加入。

---

## 14. 建議下一步

### P0 — 立即、但仍需個別授權

1. **處理 runaway xinstall writer。**
   - 在 host namespace辨識 writer/process。
   - 確認不是必要安裝後停止 writer。
   - 保存小型診斷摘要。
   - 使用者明確批准後刪除 456+ GiB log。
2. **凍結目前 evidence surface。**
   - 不新增 debugging branch、不改 RTL、不 build。
   - 產生 reviewed inventory manifest，列出 dirty source、untracked docs/results、runner、DCP、BOOT、ZIP hashes。
   - 本 audit 只提出此步，尚未建立額外 manifest。
3. **建立 current-source decision。**
   - 把 host-only changes與 rejected FPGA observability diff做 review-level分類。
   - 先保存完整 current snapshot，再選擇哪些 host changes成為 canonical。
   - 不將 rejected FPGA diff混入 host-only mainline。

### P1 — Canonical path

4. 建立一個 immutable host-only source snapshot/commit，納入 exact-4900 profile、carrier policy、G0/host-evidence docs、必要 tests；先不納入 live authorization。
5. 定義 runner release manifest：source commit、compiler/tool versions、full test receipt、binary hash。
6. 將 exact-4900 JSON設為唯一 primary input；catalog與manifest是 derived outputs；減少 shell/C++ duplicated values。
7. 建立 root `README.md`、`EXPERIMENT_RUNBOOK.md`、`CANONICAL_PROFILES.md`、`DEBUGGING_GUIDE.md`、`HISTORY_INDEX.md`；舊 docs只索引不複製。
8. 建立 evidence index，先索引原路徑，不做大規模 move。

### P2 — FPGA/Vitis lineage（仍不 deploy）

9. 從兩個 archive核對 golden XSA/bit/ELF/BIF的完整 manifest。
10. 尋回 `/home/tron-rd` 的 exact Direct-RF Vivado source/BD/commit或等價 export；找不到則永久標記 golden source `UNKNOWN`。
11. 定義正式 2022.2 recreate recipe與 timing-before-bit gate；不要把 v1/v2 scripts直接升格，因為它們 rejected且存在 post-build mtime mismatch。
12. 在使用者另行批准前，不執行 synthesis、XSA export、BOOT package、SD write或board test。

### P3 — Cleanup dry run與批准

13. 產生 exact-path cleanup manifest，含 size、role、preserve set、rebuild proof、expected reclaim、reviewer。
14. 優先順序：
    - runaway installer log
    - Python/cache/journal等明確 temporary
    - failed/partial project copies
    - 大型 Vivado generated subtrees
15. 每一批由使用者明確批准；不使用 broad glob刪整個 `results`、`fpga/IP_REPO` 或 workspace root。

### P4 — 未來 hardware gate

16. 只有在 exact-4900 physical port mapping獨立確認、active BOOT receipt完成、host-only release/test receipt完成後，才提出 no-TX preflight。
17. no-TX preflight與 live TX必須各有獨立授權；本 audit不授權任何一項。

---

## 最簡 summary

### KEEP

- Golden BOOT `0da7…2793c`、SD receipt、兩個 DirectRF/Vitis ZIP。
- Current dirty source與所有 untracked work，直到 immutable snapshot。
- `fpga/HELIX.tcl` / `fpga/src` / `fpga/IP_REPO`。
- Exact-4900 profile、waveform、MAT、validation。
- B01/R01/S01、140-packet corpus、manifest/raw/transport。
- Sep1/Sep3 final DCP、timing reports與 rejected status。

### ARCHIVE

- 2.4/4.95/5.25 historical campaigns與 dated docs。
- P0、P02–P07、weekly/progress/pivot reports。
- Atomic-fork candidate、9/3 rejected observability、7/30 2025.2 simulations。
- Generated XPR inspection shells在 distill/source snapshot 後退出主視野。

### DELETE CANDIDATE

- **先停止 writer後**的 456+ GiB `xinstall` runaway log。
- `__pycache__`、`*.pyc`、`.Xil`、transient journals/`*.pb`、stale test logs。
- Failed/partial XPR copies、duplicated cache/gen/runs/sim。
- `/tmp` extracted duplicates與空 placeholder dirs，在 dependency/evidence check後。

### NEEDS REVIEW

- Golden BOOT對應的 exact Direct-RF source commit/BD。
- `sdimage/BOOT.bin` 的角色。
- Current dirty host changes應納入哪個 canonical snapshot。
- Current runner `a45e…5896` 的 source/test/release identity。
- v1/v2 byte-exact build inputs與 `.gen` unique provenance。
- `Xilinx_2022.2_clean`、unindexed results、active xinstall writer。
