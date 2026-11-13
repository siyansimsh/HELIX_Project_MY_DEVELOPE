# Canonical assembly 行為與 reset lifetime 缺口

新 `test-legacy-assembly` 在實際 `legacy_return_assembly_candidate` 上完成正常／RX queue fault 兩個新MAC/C案例。Canonical top及其core RTL／C與前次OOC版本逐byte相同；不重做綜合。Fixture改以一份canonical top取代五個獨立instances，所有內部monitor只讀其actual wires；移除fixture TX／return admission gates，保留外部RF sink backpressure。

`legacy_assembly_behavior_002` 七個工具／C commands均return0。新同次結果：68個wire frames＝2HRT＋6PS＋58SM return＋2ARP，FCS／IP／UDP checksum／source bytes與frame owner核對；202新mailbox callbacks（176／26），兩次原VHDL register writes。正常C在兩個matching digital TERM後清pending，final fault0/pending0/seq2；RXqueuefault批無target transaction，fault後兩PS及其wire reply可續。兩批各1553upload／113constructed return、0hidden captures。

Cold release明確測兩組順序：case0 RF cycle16→RX24→UDP64；case1 UDP16→RX24→RF32。這是兩個有界模型profile，不是任意reset順序或實體reset qualification。兩批natural MAC input stall皆0，沒有宣稱新top背壓／持續容量已驗收；前次79stall與fault組合仍是另一個保存的fixture結果。

## 首次失敗與修正

`legacy_assembly_behavior_001` 在只收集兩個HRE words時出現held-word assertion，完整HRE尚未交C；只存在一筆PS事件，沒有HRT或完整native QA。原fixture的READY取決於在posedge以blocking更新的cycle counter，與DUT取樣有排程競爭。只把HRE／PS READY改為negedge鎖定後建立002，DUT不改。001原收據與部分資料保留，不把缺少完成marker說成沒有執行任何C。其26個mailbox bootstrap request可查，原VHDL finalcounter不可用；未將整個001升級為PASS。

Wire分析沿用archived `legacy_return.analyze` 的精確資料／C驗證，僅移除舊fixture有安排、canonical top卻沒有安排的人工MAC stall斷言；完整function diff與執行method pin保存。沒有放寬payload、checksum、word count、frame owner或C pending規則。

## 三個已完成的獨立 RTL reset probes

三個probe在FAILED001內各自完成，無C actor／firmware／DMA。以各一份canonical top，先配置SM RX transfer4 words／MSS1，等待第一個數位MAC completion，再施加reset：

| Probe | 觀察 | 結果與限制 |
|---|---|---|
| RX reset | 一筆constructed HRC XGMII frame到word4時assert RX reset，保持到frame結束 | 沒有RAW／HRE接受；return4words／4frames仍完成，owner與endpoint fault皆0。這筆HRC沒有進入C／target，不算NR CRC失敗 |
| RF reset | word1維持VALID時assert RF reset12個RF edges | reset中READY0且無接受；release後自動恢復到4words／4frames，owner／endpoint fault0 |
| UDP reset | 第一個return已完成後assert UDP reset12edges | owner fault1保持，後續offer不再接受；只有1word／1frame完成 |

Reset-only的9個wire frames另逐筆核FCS、IP／UDP checksum與source words；來源LAST只有第四word為1，MSS1輸出各packet皆LAST，與已觀察的fragmenter geometry語意一致。RX／RF reset沒有retained lifetime fault是**尚待修補的缺口**，不是warm reset或RF_STOP通過。

002以SHA綁定直接沿用這三個completed probes，沒有重跑它們。`RESET_PREFIX_QA.json`綁定FAILED001、原top／probe source及每份wire／input／event／counter。**新同次68frames與保留的9reset frames來自不同執行**，不可配成同次C／reset通知閉環。002沒有reset probe instance或新reset counter檔。

本輪Host099為636/636 PASS，606 source pins前後一致。原OOC的11148LUT／13368FF／26BRAM、41setup fails/WNS-.327、29CDCwarnings與KEEP屬性critical warning保持；沒有新synthesis、FFT／decoder／CB-TB CRC、P3開檔、板卡／部署／RF。所有C檔案IPC仍會暫停legacy clocks，非production25ms資格。

下一步為RX／RF domain reset建立retained lifetime fault／fence並接到C owner通知，避免在原session下自動恢復；同時保留已提交TX與late completion的精確記帳規則。新fault機制需重新驗證其行為與CDC／資源，現階段不宣稱已修復。Actual DMA/BSP/cache/IRQ/buffer ownership、peer／BOOT身分、持續RF／video／相干fan RD與RF_STOP仍待完成。

已完成root不重跑。新入口：`scripts/test-legacy-assembly --root results/legacy_assembly_behavior_NEW`；沿用既有reset probes時加 `--reset-probe-source results/legacy_assembly_behavior_validation_001/RESET_PREFIX_QA.json`。恢復先讀 [CURRENT_STATUS.md](CURRENT_STATUS.md)。
