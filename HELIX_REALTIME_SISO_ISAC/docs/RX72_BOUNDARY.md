# Reference RX72 export 與被動 grid tap

本單元使用 repository 內未修改的 `OFDM_demod_TOP_v3_wrp`、AXI-Lite 與完整 FFT HDL，將實際模擬輸出接到子專案的 `rx72_grid_tap.sv`／既有 RXM1 producer，再以 Host reader 核對封包。刺激是 synthetic SSR2 samples，沒有 ADC、RF acquisition、CRC evaluation、板卡或部署操作。Reference source identity 不等於 deployed BOOT identity。

後續[canonical理想OFDM數值probe與同批JPEG](FFT_NUMERIC_OFDM.md)另完成core／wrapper stage檢查及full FFT/MAC→Host→fresh canonical decoder的1 TB CRC／JPEG identity；本文件原先的arithmetic synthetic samples證據保持，不能追補成原run已做數值或CRC驗證。新數值probe亦不授予RF／原TX RTL／phase資格。

## 固定來源與事件

`src/helix_isac/transport/rx72_reference.py::REFERENCE_INPUTS` pin 97 份原檔；`REFERENCE_BINDING.json` 保存原路徑、SHA、不可覆寫副本及 compile order。81 份 flat VHDL 包含完整 MathWorks FFT HDL、wrapper、AXI-Lite、`vt_single_sync`，不以 FFT stub 取代計算。另 pin FIFO XCI、舊 cached synth wrappers、clock／routing／buffer／stream manager／firmware／canonical reader 來源。Checkpoint 亦追蹤這些外部依賴，避免只查子專案檔名。

| 來源／symbol | 已觀察的 reference 行為 |
|---|---|
| `fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_demod_TOP_v3.vhd`，b3／b4 | `nullFirst=153`／`nullLast=1894` 的高 bits 為76／947；保留 SC77..946，共870 SSR2 beats／symbol |
| 同檔 `countSCOut`／`countOFDMOut` | Export 為1..870、1..14；完整 grid 為12180×64-bit=97440 bytes，1740×14 complex samples |
| 同檔 `b4_triggerOut`／`b4_lastOut` | 有效且 SC1／symbol1 才 trigger；SC870／symbol14 才 whole-grid LAST。本結論僅屬 pinned source／該測試設定 |
| `OFDM_demod_TOP_v3_wrp.vhd` | Real 的兩個16-bit LSB均替換成 trigger；Im 保持；兩lane VALID／LAST共源，KEEP均0xf；input ready固定1，output ready未用於holding |
| `OFDM_DEMOD_AXI_LITE.vhd` | offset0：CP176／144／14 symbols；offset4：null153／1894。TB實際寫入並讀回原AXI RTL |
| `post_processing/helix_post_process.py::load_complex_samples`／`CanonicalReaders` | `{im_data,re_data}` 的 little-endian int16 順序為 I0,I1,Q0,Q1；SPLIT7_2x 的 `int16_quad` 保留 real marker bits，不套別的 view 的 valid-flag filter |

`fpga/HELIX.tcl` 將 OFDM real／im 接 RX crossbar S02／S03；SPLIT7_2x firmware routing 選 M08←S02、M09←S03，接 combiner S00／S01。Generated combiner XCI 的 NUM_SI=2、每lane4 bytes、TLAST存在，提供64-bit排列的架構來源。這些來源沒有宣告目前板上的實際 route。

## Clock、reset 與 preservation 邊界

| 邊界 | Pinned source 觀察 | 尚缺證據 |
|---|---|---|
| RX wrapper／FFT | `rx_blocks/s01_axis_aclk` ← MTS `adc_clk` ← clk_wiz out2 | full top timing、實際clock/reset identity |
| controlled buffer／stream manager RF側 | MTS `dac_clk` ← clk_wiz out1 | 與RX net之間的完整timing／CDC qualification |
| stream manager UDP側 | UDP PHY tx clock；RX `fifo_CCD` 為RF→UDP async FIFO，XCI depth16 | 整合時overflow／reset／metadata preservation |
| RX reset | RX processing與controlled buffer使用同一Res來源；stream manager RX reset同步到RF clock | 停鐘pulse、所有resets的session/status lineage |

clk_wiz out1／out2 requested 均245.76 MHz／22.5度，同MMCM；derived phase欄位均27度。**不同net名字不證明asynchronous，也不證明CDC violation**；相同設定亦不取代timing證據。TB以一個 nominal245.76 MHz model clock連接全部候選元件，因此沒有測到實際crossing。

`rx_controlled_buffer_v1_0.v` 對上游 ready 固定1，但 `fifo_valid=wr_en & s00_axis_tvalid`；`wr_en` 可在LAST後依occupancy停寫整個grid。上游握手不能證明該資料進入FIFO。`stream_manager_top.v` 另以 `rx_init_s` gate RF valid／ready，再進RX clock-crossing FIFO。Tap目前放在reference wrapper旁路，尚未跨過這些元件。不能將wrapper端完整grid當作UDP端零掉包。

## Tap 與 fault fence

`src/helix_isac/transport/rtl/rx72_grid_tap.sv` 沒有 upstream ready 輸出。它觀察原 paired lanes、ready、keep、SC／symbol、marker、LAST及FIFO error，只有同clock且完整符合契約的token才提供 `event_fire`，data直接為 `{im,re}`。同edge的 `current_error` 與 sticky faults 一起傳給RXM1 `source_faults`，錯誤末筆不能先commit成完整grid。

| Fault value | 意義 |
|---|---|
| 1／2／4／8 | profile不符、lane-valid不符、joint ready不成立、KEEP不完整 |
| 16／32／64／128 | SC／symbol不連續、marker含real LSB不符、LAST不符、外部FIFO error |
| 256／512 | active grid中reset／disable、64-bit starts／complete counter耗盡 |

READY fault表示這個保守邊界無法宣告joint acceptance，不是實測UDP loss數或已定位的RF故障。Fault lifetime sticky，沒有autoheal／rearm；quiet RF reset可開新producer epoch，但中途reset拒絕未完成grid。`profile_ok` 目前是TB在config readback後提供的assertion，尚無可防止實際運行中寄存器改寫的hardware frontend。Tick／sync／CFO／CPE／NCO metadata全未斷言有效，Host保持None。

## FIFO models 與版本

| 模式 | FIFO_SYM_OFFSET | FFT_SHIFT_FIFO | 用途 |
|---|---|---|---|
| 舊behavioral model | depth512，registered read，busy固定0 | depth1024，同左 | 明示的比較基線，不能視為XCI等價 |
| 本次vendor generation | 32-bit，depth256，FWFT | 32-bit，depth2048，FWFT | 原XCI副本經Vivado2022.2生成simulation wrapper |

原XCI ip_revision=7，舊nested synth wrapper引用v13_2_4；新生成的simulation wrapper使用v13_2_7。不能以同名cache推定當年的部署內容。Vendor run另外pin安裝目錄的39份 `fifo_generator_v13_2_7` files及xsim.ini，tool／library／compile input／kernel前後SHA均檢查；未封存完整動態執行環境。

所有結果保留原位：

- `rx72_boundary_001`：VHDL analysis order錯誤，FAILED，沒有功能測試；改依entity／package dependencies排序。
- `rx72_boundary_002`：behavioral comparison完整25個SV情境，24grids／288包。
- `rx72_boundary_003`：新增nested pins後flat HDL inventory篩選錯誤，preflight FAILED，0 tool children。
- `rx72_boundary_004`：guarded vendor models完整25個SV情境，24grids／288包，PASS；收據為該root的 `RX72_BOUNDARY_RECEIPT.json`。
- `rx72_vendor_fifos_001`：工具returncode0，但產物路徑偏移，runner FAILED；下節記錄例外。
- `rx72_vendor_fifos_002`：`import_ip`／輸出root guard通過，生成參數與原XCI核對。

每組完整測試含16個fault情境及AXI readback＋8種1-valid-per8-cycles相位。每相位連續3個input slots，中間不reset；8相位間才quiet RF reset。總input368640 SSR2 beats，reference292320 beats，24grids／288個實際RTL datagrams；producer output有stall，checker檢查VALID／data／LAST／KEEP穩定。

Host從實際 `WIRE.hex` 解析header，payload逐byte對 `REFERENCE_EVENTS.hex`；不在Host補header。Canonical reader獨立核對 I0,I1,Q0,Q1與marker。另用每相位單一Assembler把3grids／36包全部反序輸入，依sequence1..3輸出；window仍限4，不補缺資料。Fault cases包含same-edge bad-LAST造成producer abort，complete=0。沒有FFT對MATLAB數值等價、通道／CRC或RF測試。

兩種FIFO model在相同ordered input samples下比較輸出，忽略各run不同的input cycle欄位；每份output仍各自保存first／last simulation cycles。比較結果在 `results/rx72_boundary_validation_001/MODEL_COMPARISON.json`：24／24 grids內容不同，每個model共2,338,560 bytes中有2,258,446 bytes不同；24個grid的first export cycle相同。這是模擬差異，不能推導實際RF root cause或sample-loss／delay因果。

## 生成路徑偏移例外

首次generator將XCI副本交給 `read_ip`，但XCI內的 `gen_directory` 保留legacy位置。Vivado將14個檔案、共6,219,820 bytes生成到子專案外：

```text
ZCU111_fs3966_4x4_5G_NR_2022_2/
  ZCU111_fs3966_4x4_5G_NR_2022_2.tmp/
  OFDM_demod_TOP_v3_wrp_0_v1_0_project/
  OFDM_demod_TOP_v3_wrp_0_v1_0_project.gen/sources_1/ip/
  {FIFO_SYM_OFFSET,FFT_SHIFT_FIFO}/
```

`results/rx72_vendor_fifos_001/GENERATED_PATH_DEVIATION.json` 記錄每個完整路徑、生成後SHA／size／mtime。**生成前identity UNKNOWN，不能證明是否覆寫既有生成檔。** 檔案保留，未刪除或猜測還原；原reference XCI與pinned sources核對未變。故不得宣稱這次所有子專案外檔案未變。

修正版只改工作副本的 `gen_directory='.'`，用 `import_ip` 放入新project，生成前再讀import後XCI，normalize其實際generation target並確認在fresh result root內。002保存兩個 `VERIFIED_GENERATION_ROOT`，現版模擬只使用002的兩份wrapper，不使用legacy偏移產物。沒有生成BOOT／BIT、SD寫入或board command。

## 可恢復執行與下一步

以下只限隔離Host simulation，新root僅用一次；vendor generation／simulation須具備Vivado2022.2實際可用執行環境。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/generate-rx72-vendor-fifos \
  --root HELIX_REALTIME_SISO_ISAC/results/my_rx72_fifos_001
HELIX_REALTIME_SISO_ISAC/scripts/test-rx72-boundary \
  --root HELIX_REALTIME_SISO_ISAC/results/my_rx72_boundary_001 \
  --vendor-fifos HELIX_REALTIME_SISO_ISAC/results/my_rx72_fifos_001/VENDOR_FIFO_RECEIPT.json
```

省略 `--vendor-fifos` 明確選behavioral comparison。Runner追蹤tool PID／namespace／start ticks，保存matching terminal；XSim在100us simulation chunks之間觀察cooperative stop，不能將尚未執行情境列CRC fail。沒有新增實板stop資格。

下一步為metadata-preserving transport／RF→UDP clock與reset候選、可綁定的RX status bootstrap及physical socket adapter，再做整合CDC與routed timing。現有source trace只讓reference邊界具體化；實際top接線、source identity、physical transport、RF time／phase coherence、TX association與RD qualification仍未完成。Native12 TB／25ms gates及既有binary維持。

新增transport進度：參見[RXM1_TRANSPORT](RXM1_TRANSPORT.md)。保存的reference RTL packets通過新frame CDC與原UDP/IP/Ethernet serializers，16情境／144 frames的checksum與bytes核對、5 RAM blocks／兩個INIT0 FDPE OOC mapping通過；實際SDK4個loopback cases確認連續多grid仍需新datagram owner。這尚未接完整producer／實際top、RX status bootstrap或實體socket；MTU／CDC／routed timing／RF時間及phase資格維持未完成。
