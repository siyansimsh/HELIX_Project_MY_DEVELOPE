# Explicit peer 控制回覆與共用 MAC boundary 候選

本輪沿用已封存的6份actual HRE1及其對應C HRA1回覆，新增HRT1 native packer、完整frame TX parser、HRC/legacy整框仲裁，以及可重用`control_reply_mac_candidate`。候選把HRC、legacy ARP/control與RXM1 Ethernet合流至**一個既有MAC的輸入**；MAC留在外部，沒有新增第二個MAC、DMA、PS或PHY。

目前驗證是**保存資料的新TX路徑**。沒有重新執行RX capture、原22-case dispatcher、HRC24 cases或register backend；沒有同一筆fresh Host request→firmware→reply的live往返證據，沒有原SDK/firmware/實板或25ms資格。Ethernet FCS與CB/TB CRC分開計數。

```mermaid
flowchart LR
    HRT[HRT1候選DMA AXIS] --> P[完整frame與peer核對]
    P --> U[共用UDP/IP/Ethernet serializers]
    U --> A[HRC與legacy整框仲裁]
    L[legacy ARP/control] --> A
    A --> B[既有RXM1與non-RXM1 owner boundary]
    R[RXM1 Ethernet] --> B
    B --> M[外部既有MAC]
    M -->|XGMII TERM與error feedback| B
```

## Native HRT1 與完整frame驗證

`control_reply.c::hrt_pack`只序列化已存在的`hrd_reply`。輸出96bytes，layout與HRE1相同，magic改為`HRT1`：version1/flags1、capture sequence、explicit numeric peer IPv4/source-destination ports、payload length64/reserved0及原64-byte HRA1。header ports分別表示回覆的peer destination及本地source。packer拒絕零sequence/peer/port與缺少HRA1 layout/lifetime/transaction的輸入；沒有執行register、send、retry或DMA ACK，實際send失敗仍須由caller呼叫`hrd_send_failed`。

`control_reply_stream`收齊12個full-KEEP beats、確認正確LAST且無USER error後，才對下游發布8個HRA1 beats。它核對HRT1 layout、strict下一capture sequence、固定綁定peer/local port、payload length及HRA1 layout/非零身份。此候選每lifetime只支援一個明確peer；錯tuple不會被轉成最近RX header的目的地。完整accepted frame才消耗capture sequence，MAX64可送完最後一筆但不wrap。trusted TX輸入格式錯誤或missing-LAST frame deadline會停用control admission，保留已完成prefix；沒有自動reset/rearm。

輸出backpressure保留frame與tuple，不從reference補payload。`control_submitted`表示payload被serializer接受，並非MAC wire completion。public candidate的DMA輸入沒有USER欄位；stream單元的USER負向驗證不等於已接DMA IRQ/error。`control_faults`仍需由外層接入session fault/cancel。

## Serializer與三來源仲裁

共用UDP/IP/Ethernet engines保持原source pins；不另寫checksum或MAC。build helper `stage_reply_egress`從封存的`rxm1_eth_egress.sv`只變更module名與source/destination port parameters及兩個connections，共4個唯一anchors，可逐byte反轉為原glue。generated glue寫入fresh results root，原檔不改。這個helper可獨立產生candidate所需glue，不需要重新產生C回覆。

本次綁定model `198.51.100.2:10000 → 192.0.2.1:42000`及明示MAC參數；這是TEST-NET模型，尚未選擇實體endpoint。C tuple、HRT1核對與wire上的IP/UDP tuple一致，沒有last-RX-header輸入。

新增`control_legacy_arbiter`在首次offer保存grant，直到該frame LAST被接受才輪替。legacy與HRC合成non-RXM1 lane，既有`rxm1_mac_boundary`繼續區分RXM1/non-RXM1並依XGMII TERM退休owner。C/legacy分別完成數是本輪passive trace觀察，product boundary只保留原RXM1/non-RXM1計數。arbiter的ingress idle不能代替MAC drain；wire TERM/error feedback必須與整條候選共用同一clock/reset lifetime，實體P3 binding仍UNKNOWN。

## 實際執行與保存分析

`control_reply_003`驗證可重用candidate hierarchy，17個情境PASS：4個wire fixtures及13個parser負向情境。primary fixture同時競爭HRC、兩份constructed ARP及一份保存的synthetic RXM1 packet，實際source order為RXM1→ARP→HRC→ARP→HRC，first-offer/backpressure穩定。另有constructed32-bit carry、MAX64及一份保存C backend-error payload的wire fixture。

每次wire run輸出10個實際XGMII frames：7 HRC replies、2 constructed ARP、1保存RXM1 packet。10個FCS、IPv4/UDP checksum及explicit reply tuple通過，HRA1 bytes與相應pinned C record完全相同；7份actual payload再透過literal localhost bounded relay逐byte核對。6份normal C replies綁原HRE1與request/reply identity；error fixture的tuple明示為constructed，保存的C error payload不是新backend invocation。其中error HRA1的service status6保留，不能把7個完整reply改稱7次成功register operation。

新`control_reply_analysis_001`只讀同次MAC input與XGMII trace：frame內source tag不變，每份wire等於實際選中MAC input加FCS，所有wire TERM晚於對應ingress LAST。沒有以接近timestamp配對，沒有重跑simulation、native packing或network relay。primary selected tags `[2,0,1,0,1]`分別為RXM1、ARP、HRC、ARP、HRC。

版本原位保留：001是direct-instance fixture的完整PASS；整理wrapper時002因fixture `payload_last_fire`宣告順序造成compile FAILED，未啟動elaboration/XSim；003修正後以實際candidate hierarchy完整PASS。原RX14/dispatcher22/HRC24/FFT/DSP都沒有重跑。每個新wire root重新執行7次native packing及5個invalid-input拒絕，但沒有任何register backend call或新RF acquisition。

## OOC mapping 與範圍

`control_reply_synth_001`只合成可重用boundary與共用serializers，MAC維持外接。resource table為：

| Vivado utilization項目 | Used |
|---|---:|
| CLB LUTs | 1874 |
| LUT as Logic / Memory | 1792 / 82 |
| CLB Registers | 2618 |
| Block RAM tiles | 4.5：4 RAMB36E2 +1 RAMB18E2 |
| DSP / Blackbox | 0 / 0 |

原QA的`lut=2037`是LUT primitive數，與utilization表的CLB LUT計帳不同。原QA/收據不改，`control_reply_mapping_analysis_001`另保存corrected labels與相同DCP/inventory/report pins；新analysis helper分開保存`lut_primitive_count`與表列LUT，零新synthesis。不能把2037直接當成CLB總數。

model clock為6.4ns；38 warnings、既有boundary的6個output initializer warnings、173input/551output bits無I/O delay及HD.CLK_SRC未設定均保留，沒有waive、place/route或physical timing/powerup/reset資格。動態libraries未全面封存，不宣稱完全工具重現。

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-control-reply \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_CONTROL_REPLY_ROOT

HELIX_REALTIME_SISO_ISAC/scripts/test-control-reply --synth-only \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_CONTROL_REPLY_SYNTH_ROOT
```

入口沿用owned runner、persistent pause/source archive/matching parent wait；synthesis在自然phase邊界檢查stop。本輪沒有新增live CLI stop或mid-frame板卡取消資格。完整Host回歸、來源封存與收據SHA見[EXPERIMENT_INDEX](EXPERIMENT_INDEX.md)。

接續須把candidate接到實際RXM1 serializer、既有legacy/MAC cut，完成DMA actual length/cache/error、firmware explicit-destination TX與可回報真實R/B/uncertain-write的deadline backend，再驗證同一fresh request的完整往返。P3 actual clock/reset/address allocation、firmware/build identity、BoardLease與RF/deployment授權仍未完成；額外一次P3 query待明確授權。完整continuous RF video、single-RX visualization及相干fan RD仍未驗收。
