# TGP1 TX digital profile readback 與 TCC1 composition

2026-11-15：新增可重用 `tx_profiled_owner`，將原始 TX OFDM／upsample register slaves 的實際讀回／SEAL結果，直接供給 TCC1 的 RF-domain profile_valid/version。`tx_profile_002`通16情境／14份banks，原slaves合計28writes／53reads。這是配置與控制的模型整合，沒有執行完整IFFT／CP／FIR、SDK、RF或新的OOC synthesis。

## 來源稽核與選擇

既有FCG1保護 **RX** `OFDM_DEMOD_AXI_LITE`，其CP／bin值不等於TX。新[來源稽核](../results/tx_profile_validation_001/PROFILE_SOURCE_AUDIT_001.json)沿已通過的同SDK `tx72_dsp_005` recipe及實際compiled inputs，釘住未修改的 `OFDM_mod_AXI_LITE.vhd` 與P3 `TxUpsampleIFS_AXI_LITE.vhd`。

TX四個值為 OFDM reg0 `0x003890c8`、reg1 `0x00026b66`，upsample TIMER0、BW1。舊recipe的第五筆 `0x50330001`是P3 operational ARM，沒有加入profile seal，也不轉送至原UPS ARM暫存器。新TCC1 ARM仍使用自己的命令契約。

只重用FCG1已產生並封存的通用AXI Clock Converter（12-bit／32-bit／async clocks）；未採用RX profile值或改RX guard。converter receipt由成功的 `FCG1_REFERENCE_BINDING.json`精確定位，vendor compiled libraries與原始slaves均獨立SHA綁定。沒有開原P3 DCP。

## 可重用組成

`src/helix_isac/transport/rtl/tx_profiled_owner.sv`內含：

- `tx_profile_bridge`：CTRL AXI→原廠converter→RF TGP1 guard→兩個明確slave端點。
- `tx_profile_guard`：只接受四個exact TX profile words，成功B後才標seen，SEAL自己讀回四個原暫存器，再等4個RF edges。
- 既有 `tx_continuous_control`：profile_valid/version只從guard取得，外部沒有任意profile-ready/token輸入。guard fault或config reset會撤回valid，並觸發已armed owner的F_PROFILE/fence。

`f_*`必須接到上述兩個原slaves；模型以原VHDL實例掛接，沒有用自製register model代替。產品預設TCC1 dimensions仍為12180grid／15472CP／123776DAC words；本輪fixture為4／3／6的短尺寸控制測試，兩框完成不是完整TX waveform／DSP資格。

TCC1的360-bit抽象CTRL command輸入仍保留；coherent staging／submit／44-word frozen read／matching release的AXI frontend與Host backend尚待實作。同SDK/HSC/MAC→原IFFT/CP/FIR continuous也尚未接回本組成。

## TGP1 symbolic ABI

只有window offsets，未指定實板base address。

| offset | 內容 |
| --- | --- |
| 0x000／0x004 | 原OFDM reg0／reg1；只允許上述兩個exact值，read轉送原slave |
| 0x100／0x104 | 原UPS TIMER／BW；只允許0／1，read轉送原slave |
| 0x200 | write1=SEAL，read=locked；不轉送原slave |
| 0x204 | ready／locked／seen四bits／sealed／busy／fatal，依序bits0..8 |
| 0x208 | retained faults |
| 0x20c／0x210 | ID `0x31504754`（TGP1）／version1 |

僅full WSTRB15能改設定；WSTRB0不轉送，維持無副作用OKAY。Partial strobe、錯值、alias／未對齊位址、早SEAL、active時設定、postseal寫入都留下fatal。沒有clear／unseal／自動retry。SEAL一進入就locked；四個成功write B、四次正確實際readback及settling都完成，才sealed／ready。

Fault bits0..7依序為address、strobe、value、unsafe order、locked、warm config reset、slave response、seal readback。Guard序列化read/write；STATE read只會在idle接收，因此不是stopped-SEAL的獨立進度監視器。

RF profile_version是實際SEAL讀回的 `{OFDM reg1,OFDM reg0}`：`0x00026b66003890c8`。UPS0／1亦必須讀回成功才valid；ready失效時version為0。此token只表示本固定TX數位register內容，不是BOOT／instance／carrier／sample-time／phase或獨立configuration generation。

## Reset與失效界線

CTRL／RF的raw reset-event latch均直接由各自config resetn非同步preset，cold startup在第一個released clock edge清除；warm事件留下lifetime fault。CTRL事件須經CTRL edge留下registered poison，再經3個RF synchronizer stages才成為RF觀察，未宣稱停鐘期間立即RF_STOP。

資料／command reset與configuration reset在此組成為分開ports，實板來源與連結尚未qualified。Config reset不重新獲得seal資格，profile失效不清TCC1的已完成prefix／fault context。Timeout／reset時外部transaction是否已執行，仍需後續Host backend保留不確定狀態，不能由ready或callback timeout猜未生效再重送。

原P3 ARM位址0x108（含key50330001）被拒絕，全部16情境原UPS R3都維持0；因此本組成不是原legacy P3 ARM API的直接替代。完整TX資料路徑還需將legacy owner換成TCC1的實際事件與credit契約。

## 當次驗證與歷史

`tx_profile_001`：最初由fixture直接連profile bridge與TCC1元件，16cases／14banks PASS。之後將連接提升為真正可重用的product module，使用新 `tx_profile_002`重新驗證新組成；兩次CASE observations與14bank bytes完全一致，原PASS未重新標示為產品資格。[比較](../results/tx_profile_validation_001/COMPOSITION_COMPARISON_002.json)保留兩者身份。

16情境含正常readback／seal／TCC1 ARM／END／兩個短frame、錯RX值、partial strobe、early SEAL、舊ARM拒絕、constructed readback污染、constructed SLVERR、停RF／CTRL的warm reset、postseal寫入、停RF期間pending SEAL不造B／ready、high address alias、active時配置、未對齊read、錯BW、未sealed ARM拒絕。

正常原slave分母4writes／12reads；全部合計28writes／53reads。14個TCC1 banks由既有strict decoder核對；4個配置失效情境都在同一個已armed owner看到F_PROFILE，完成prefix仍保存。污染／SLVERR僅為明確的fixture wire injection，不當作實體register或RF故障。

原始 [product QA](../results/tx_profile_002/QA.json)／[receipt](../results/tx_profile_002/RECEIPT.json)保存同次banks與counters。八個新增Host evidence checks驗current compiled sources、exact recipe、bank identity／stage counts、transaction denominators及qualification limits。

## 下一步與資格限制

先補TCC1 register frontend／Host backend與同次控制驗證，再接同SDK完整continuous、實際DSP數值與cadence。此新composition沒有新的OOC／mapped CDC／PNR／I-O時序證據；先前裸TCC1的+.014ns不能套用到新增profile路徑。正式SoC／BSP／firmware／DMA、真camera/phone、長時RF影片與相干Range-Doppler仍待；本輪無板卡／部署／RF／原P3開檔。

Host154 **1105／1105**、source941前後一致；[final audit](../results/TX_PROFILE_FINAL_AUDIT_001.json)核對3932pins、2506registry全terminal／owned0，1674份preHost pins封存。Component001 source939、初版focused source940與product002／完整Host source941分開，沒有將舊測試當目前完整來源資格。
