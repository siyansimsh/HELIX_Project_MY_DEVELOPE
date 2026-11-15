# TCC1：連續 TX 的 RF-domain owner

此階段建立獨立 `helix_tx_continuous_owner.sv`，保留原 P3 monitor、原 IP、routed DCP 及所有歷史收據。這是新的控制契約，不以放寬 D3 的單框判定來宣告 continuous。完整同 SDK／MAC／DSP 的有限兩框基準另見 [TX72_SDK_DSP.md](TX72_SDK_DSP.md)。

## 資料與身分契約

輸入、輸出都是 64-bit AXIS。資料與 KEEP／LAST 直接傳遞；第一次真正的下游 handshake 才保留一個 context，部分接收也占用 credit。最多兩個未完成 context；前框的 DAC 在運行時，仍可收下一個完整 grid。正常完成與下一個 first word 可同 cycle 交接 credit，但同 cycle 的 fatal 不能藉候選 completion 接受第三個 context。

預設每框為 12180 grid words、15472 CP words、123776 DAC words。grid 必須具完整 KEEP 與正確 LAST，並與 buffer 的實際 commit witness 一致；release、CP、DAC 都依固定 FIFO 次序對應已接收的框。CP completion 要同時符合 accepted-word count 與 LAST；DAC completion 使用完整 accepted-word count 及 CP 資格，不依原未重定時的 DAC LAST。

`begun`、`committed`、`released`、`cp_completed`、`started`、`completed` 使用 64-bit 序號。身分是 `(nonce, reset epoch, sequence)`；不從相近 Host timestamps 配對。fault sequence 取同 edge 第一個出錯 stage 的已接收框，後續無關的 CP／DAC 活動不能覆寫。無法歸屬已接收框的全域／非法控制或額外輸出，sequence 為 0，保留 UNKNOWN 語義。

`arm_valid/key/nonce/epoch` 必須已屬 RF clock domain；新 key 為 `0x54434331`（TCC1），拒絕原 P3 key、零 nonce、過期 epoch 與 warm rearm。reset epoch 每次進入 soft reset 增加一次，持續 reset 不重複增加；序號及 epoch 飽和時拒絕溢回。跨 clock 的 command／ACK、coherent frozen status、AXI register map 尚待接上，這些 RF-domain 控制埠不能直接接非同步 AXI bits。

burst 第一個 DAC word 開始後，直到明確 END 的最後一框完成，任何 valid hole 都是 fatal；框間不插入原 P3 要求的 idle。END 須指定最後一個已開始接收的 sequence，最後一框後必須 idle；額外輸出仍為 fatal。空 END 可正常完成且不產生假資料。

fault／cancel 即時封住 ingress，保留 completed prefix、partial context 與 aborted nonce／epoch／sequence range。這個元件尚未接 DAC/RF 的實體停止控制，不能將 ingress fence 或 cancel 狀態稱為 RF_STOP。

## 驗證與保留的問題

目前版本的 35 個元件 RTL 情境包含單一 burst 的 20 框（跨過原四位元計數 16）、兩 credit（含 partial）、同 cycle 交接、wrong order／KEEP／LAST、CP／DAC lengths、valid holes、故障優先、cancel／reset、timeout 與 constructed MAX64／epoch 飽和。短尺寸單元刺激只驗控制；實際長度另用保存的原完整 DSP **模型 traces**。

保存模型驗證使用 `tx_chain_019` 的兩個不同 canonical grids、30944 CP words 及連續 247552 DAC words；加入缺 commit、release 提早、CP LAST 提早／缺失、DAC valid hole、END 後額外輸出六種變異。它只重新執行新 owner，不執行原 IFFT／CP／FIR／MAC／SDK，也不屬 Saved RF。原 `tx_chain_019` 的 FAILED 身分維持。

早期 owner 的錯誤序號曾被同 cycle DAC 活動覆寫，且缺 commit／CP LAST 仍增加 qualified stage counters；兩項均已增加明確斷言。額外輸出不能增加已接收框的 start counter。同時補上 fatal 與 credit 交接、epoch reset duration 的邊界。原 PASS receipts 保留當時範圍，不宣稱代表修正後來源。

保存模型第一個 root 的 testbench timeout 常數曾以 32 位元解讀，提前結束；原 FAILED 保留，之後改明確 64 位元 delay。

目前來源的 units003 為 35／35，saved004 的七個保存模型情境通過。具體執行身分以 [驗證根目錄](../results/tx_continuous_validation_001/) 的 `ACCEPTED_UNITS.json`、`ACCEPTED_SAVED.json`、`ACCEPTED_OOC.json` 及最終 audit 為準。

OOC001 synthesis mapping 成功，blackboxes=0、3094 LUTs／1063 registers；4.069 ns 模型 clock 的 WNS **−3.478 ns**，739 個 setup failing endpoints、TNS −2114.908 ns。最差路徑由 `completed_reg[4]/C` 到 `fault_sequence_reg[0]/R`，data path 7.430 ns。這是實際未通過的 synthesis timing gate；OOC receipt 的 PASS 僅表示映射與收據流程完成。沒有 place/route、I/O delays 或跨 domain 整合資格，不能據此宣告可部署。

工具的 23 項 `Synth 8-11014` output initializer 警告保留，未 waive；另依保存的 mapped cell inventory 核對，1063 個 FF 的實際 INIT 都為 0，含 epoch 的 64 bits。此項只證明該 OOC 網表，實板 startup／reset 仍未合格。Host149 **1067／1067** 通過，source924 在執行前後一致。

```bash
# 每次使用不存在的新 root；不可覆寫或重跑既有 PASS。
HELIX_REALTIME_SISO_ISAC/scripts/test-platform-fault \
  --mode tx-continuous-units --case 0 --root HELIX_REALTIME_SISO_ISAC/results/NEW_UNIT_ROOT
HELIX_REALTIME_SISO_ISAC/scripts/test-platform-fault \
  --mode tx-continuous-units --case 1 --root HELIX_REALTIME_SISO_ISAC/results/NEW_SAVED_MODEL_ROOT
HELIX_REALTIME_SISO_ISAC/scripts/test-platform-fault \
  --mode tx-continuous-ooc --root HELIX_REALTIME_SISO_ISAC/results/NEW_OOC_ROOT
```

後續 [timing 優化](TX_CONTINUOUS_TIMING.md) 已將即時判定改用小容量 stage ledger，完整 64-bit 身分保留；units004／saved005 及新舊 31-port lockstep 通過。同一 4.069 ns 條件下 OOC002 WNS +0.307 ns、setup failing endpoints 0。上文 OOC001 負 timing 保留為歷史；新版仍沒有 place/route、整板 timing 或 physical CDC 資格。

下一步補 coherent command／status CDC、固定 profile 的新版 ARM 與可審核 register backend，再把新 owner 接回同 SDK／MAC／原 IFFT／CP／FIR，驗多框資料與數值、Host 依實際 credit 送整 grid。原始 UDP datagram 已上 wire 後不能靠任意 backpressure 保證不丟失。完整 firmware／SoC／timing、實板與 RF 影片／相干 RD 仍待完成。
