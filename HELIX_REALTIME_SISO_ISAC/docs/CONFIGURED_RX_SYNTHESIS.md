# Configured RX OOC 與同 DCP 的限定 CDC review

目前 `rx72_configured_path_candidate` 已取得完整無黑盒 OOC DCP，納入 FCG1 vendor AXI Clock Converter、guard／data-reset adapter、原始81 VHDL FFT／兩個 vendor FIFO、tap、RXR1/RXS1、producer、frame CDC 與共用 UDP/IP/Ethernet serializers。沒有修改 RTL、執行新 XSim、重跑歷史 RF 或新增 CRC evaluation。這份 mapping 有自己的 source／DCP identity，與較早 full004 分開保存。

## 執行入口與輸入

```bash
# 僅用新的 results 根目錄；已完成的 roots 不重跑。
scripts/synth-full-rx-path --configured --root results/NEW_CONFIGURED_OOC_ROOT
scripts/synth-rxr1-control --review-configured-receipt results/NEW_CONFIGURED_OOC_ROOT/CONFIGURED_RX_SYNTH_RECEIPT.json --root results/NEW_CONFIGURED_REVIEW_ROOT
```

入口沿用 owned supervisor、持續 pause gate、preflight archive 與 matching wait；Vivado 自然完成目前 monolithic phase 後才依合作式 stop gate 停下，觀察 timeout 不等於程序已退出。沒有 BOOT／JTAG／板卡／SD／RF 命令。

OOC001 將原兩個 FIFO XCI 與 `fft_config_ip_001` 的 converter XCI 複製到 fresh root，只把工作副本 `gen_directory` 改為 `.`，再 `import_ip`／upgrade／generate synthesis targets；每個階段核對 imported output roots。原 XCI／vendor HDL 不修改，三個 IP 的 synthesis checkpoint 關閉，由 full top inline synthesis。Project 只載入單一 XPM_CDC library。

Converter 為 AXI4LITE、READ_WRITE、address12／data32、ACLK_ASYNC1、3-stage synchronization。生成的 converter／infrastructure HDL bytes 與先前 XSim 使用的 generation 相同；100份明示 compile files 包含81 VHDL及19 SV／Verilog，IP synthesis targets 另由 project 引入，generated files 全部 pinned。輸入、output、tool launcher／binary、Tcl、process identity 與 terminal 分別保存。

## 實際 mapping 與初始化

| 指標 | Configured OOC001 |
| --- | ---: |
| Total LUT | 13430 |
| Logic LUT | 12185 |
| LUTRAM／SRL | 1192／53 |
| FF | 29326 |
| RAMB36／RAMB18 | 59／12，即65 tiles |
| DSP | 36 |
| Blackbox | 0 |
| INIT0 retained FDPE events | 10 |

相較較早 full004，LUT增加205、FF增加436；這是不同 source revisions 的 mapping 觀察，不是 routed area／頻率／吞吐量比較。新增兩個 FCG1 reset events 與既有八個 full-path events 都保留為 INIT0 FDPE。三個 data reset release FF 是 INIT0 FDCE。

Vivado 對 guard 的 output variable declaration initialization 提出8筆 `Synth 8-11014` warnings；實際 netlist 的45個 mapped output FF（faults／locked／sealed／B-R response／read data）全部 INIT0。以 mapping 證據保留這些 warnings，沒有為消除警告而改 RTL。Fault bit6 沒有獨立 mapped FF；本紀錄不從 cell absence 單獨推論該 bit 的常數值。Compiler Critical Warnings 為0；其他原始 warnings 保留 stdout。

## 同 DCP review 的實際覆蓋

Review003 讀 OOC001 的同 SHA DCP，複製後核對 SHA；無 resynthesis／新 IP generation。`reset_timing` 後建立 model clocks：RF4.069010416ns、UDP6.4ns、control10ns。沒有 blanket asynchronous clock groups，也沒有新增 CDC waiver。

既有 common rules 以 `path/receiver/` prefix 套用；RF status bundle 的實際 source FF 已因新增 configuration fault 從621增為622。Vendor converter 使用 external destination ACK，因此 ACK false path 的 launch 是 channel 的 `dest_ack_reg`，不是 RXS1 internal handshake 的 `dest_req_ff_reg`。

| Timed bundle | Source FF | Destination FF | Timed destinations | Constant destinations |
| --- | ---: | ---: | ---: | ---: |
| Gray return | 12 | 12 | 12 | 0 |
| Frame pointer | 12 | 12 | 12 | 0 |
| Command | 200 | 200 | 200 | 0 |
| RF status | 622 | 1024 | 636 | 388 |
| UDP status | 1002 | 1024 | 1002 | 22 |
| Converter AW | 12 | 15 | 12 | 3 |
| Converter AR | 12 | 15 | 12 | 3 |
| Converter W | 36 | 36 | 36 | 0 |
| Converter B | 1 | 2 | 1 | 1 |
| Converter R | 33 | 34 | 33 | 1 |
| Total | 1942 | 2374 | 1956 | 418 |

每個實際 source FF 都至少有一個 timed endpoint；每個 timed destination 都核對 source Q 與 destination D 的實際 net segments 相同，並確認有效 max-delay requirement。RF bank 的14條 optimized aliases 允許同一 physical source FF fanout 到不同 destination bit；不強行要求合成前 bit index 一對一。其餘418 destinations 逐一記錄 leaf driver cell，全部為 GND／VCC。Timed 與 constant sets 互斥且完整覆蓋2374 destinations，沒有把沒有被列出的 bit 默認為已驗證。

所有 buses 都有 `set_max_delay -datapath_only` 及 `set_bus_skew`；保守 budget 為 RF4.069010416ns，只有 UDP status 為6.4ns。工具以1ps精度將RF budget取為4.069ns。26條 single-bit exceptions 只截到第一 receiving stage，後續 stages 保持 timed。Scoped receiving-cell property audit 共71個：原 FIFO33個、egress2個、converter30個、guard control-reset sync3個與data-reset release3個；這個數字不是所有 ASYNC_REG cell 的 census。

48,903筆 normalized cell／type／INIT rows 前後完全相同，logic mapping 未因 constraint review 改變。最終 CDC-3 Info26、CDC-6 Warning1、CDC-15 Warning12；Critical0。CDC報告不列出全部 XPM payload bits，完整 payload scope 來自上述獨立 timing／net-driver witnesses。

## 方法失敗與保留

| Root | 結果 |
| --- | --- |
| `configured_rx_synth_001` | RESOURCE_PASS_CDC_REVIEW_REQUIRED |
| `configured_rx_cdc_review_001` | FAILED：原 coverage checker 錯要求622 source 對622 timed destinations；實際為636。保存224筆先行 witnesses，未輸出 reviewed DCP |
| `configured_rx_cdc_review_002` | FAILED：已核對14個 aliases，保存860筆 witnesses；`all_fanin` 不列常數起點，第一個 constant destination 因缺 driver 證據而停止，未輸出 reviewed DCP |
| `configured_rx_cdc_review_003` | CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED：改查 leaf net drivers，完成1956 timed＋418 constant witnesses |

前兩次是 constraint-analysis method 的失敗，不是 RTL／RF FAIL，也沒有追改成 PASS。三個 review 都沿用原 DCP，只執行一次 synthesis。`MAPPING_AUDIT_001.json` 與 `RESOURCE_REVIEW_001.json` 整理實際內容，原工具 logs／收據／partial outputs 各自保留。

## 尚未取得的資格與下一步

Model WNS+0.324ns／WHS+0.033ns，仍有268 input／381 output ports 無 I/O delay，沒有 physical clock binding、HD.CLK_SRC、placement 或 routing。`report_cdc` 不涵蓋未給 I/O timing 的 ports。Reset／外部 `data_release_request`／ADC boundary 仍需 platform 設計；catalog clock annotations 不能證明目前 PS／RFDC／PHY clock identity。

後續 [Platform／MAC audit](PLATFORM_INTEGRATION.md) 已追 reference sources、SDK／MTU與原MAC尾端，並核對歷史P3 source/DCP lineage。下一步從該pinned P3 DCP查實際boundary，保留TX修補，再實作frame-owner arbitration與MAC drain及完整physical constraints／PNR。Source architecture 仍不能當 deployed BOOT identity。原 native12TB／25ms、BoardLease／本次 RF 授權、持續 Camera→RF→RX video 與相干 fan RD 的最終 gates 都維持；本輪不授予實板或 RF 資格。

完整收據路徑、SHA、bytes與 Host regression／final audit 見 [EXPERIMENT_INDEX.md](EXPERIMENT_INDEX.md)。FCG1 本身與上一輪20個 XSim cases 見 [FFT_CONFIG.md](FFT_CONFIG.md)，本輪沒有重跑那些已完成的模擬。
