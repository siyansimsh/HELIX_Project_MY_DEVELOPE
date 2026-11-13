# 同次 Host 設定、RXR1、完整 FFT 與 MAC 控制

新增 `ConfiguredSessionController`，重用既有 `FftConfigOwner`、RXR1 `RegisterOwner` 與 `SessionController`。這個控制層負責設定證據、selected data reset、RX命令與失敗保存的順序；backend、physical lease／BOOT identity／位址／endpoint 仍由 caller 提供。目前只有 symbolic callbacks／離線 XSim，沒有實板 SDK backend 或 RF 操作入口。

後續[canonical理想OFDM／同批JPEG](FFT_NUMERIC_OFDM.md)重用此controller另完成1 grid／12 wire/FCS／3banks，實際received raw由新鮮MATLAB解碼3CB/TB CRC PASS並重組原JPEG。下文兩normal windows／partial fault仍是原synthetic arithmetic inputs，不將兩輪合併成同次結果；actual TX／RF與physical SDK尚未完成。

## 控制與資料順序

```mermaid
flowchart LR
  H[Host configured controller] --> C[FCG1 configure / readback / SEAL]
  C --> D[Durable configuration proof]
  D --> R[Observe selected data reset release]
  R --> B[RXR1 bootstrap / PREPARE]
  B --> S[Open receive socket / START bank]
  S --> F[Synthetic input / original full VHDL FFT]
  F --> P[Tap / RXR1-RXS1 / serializers / owner]
  P --> M[Original MAC / actual XGMII TERM]
  M --> W[Closed wire bytes / independent FCS-IP-UDP check]
  W --> U[Bounded localhost payload relay]
  U --> A[Host RXM1 assembly / durable received raw]
```

`initialize()` 先觀察 data hold，保存 FCG1 healthy proof，再釋放 selected data reset及bootstrap RXR1。每次 `start()` 都重新verify configuration，再取得新的PREPARE／START banks；socket在START前建立。正常 `stop()` 只代表source已達MAC completion fence，Host仍須drain、保存received events、finish。只有finish之後才允許 `quiet()` 保持data reset；下一次START重新釋放，原configuration與register cookie歷史不清除。

每個正常操作的共同absolute deadline預設25,000us；FCG1及RXR1 backend callbacks收到children deadline與outer deadline較早者。Callback／sink須自行遵守期限，本控制層不能搶先中斷blocking SDK。每個owner仍保留原有I/O／poll上限，不以Host時間推測source sequence。

第一個錯誤會poison整個controller。沿用原session的一次cancel及failure-evidence路徑，另外用獨立有界cleanup deadline嘗試保持selected data reset；兩者結果分別保存。`abort(error)` 讓caller的外部失敗走同一條收尾。Cancel frontend ACK與data-reset observation都不是RF停止確認，receipt保持`rf_stop_status=UNKNOWN`。後續START在任何新I/O前拒絕，沒有reset／unseal／cookie rearm或復用舊prefix。

`ReleaseObservation`只有requested、observed data_resetn、profile_ready及configuration faults，並非physical電氣量測。FCG1本身沒有nonce／frozen bank；本控制層不宣稱兩個symbolic windows自動對應同一實板instance。實際board lease、source／binary／BOOT與兩個register windows的binding，仍須在實板backend建立。

## 實際測試入口

```bash
HELIX_REALTIME_SISO_ISAC/scripts/test-fft-config \
  --host-full-mac \
  --root HELIX_REALTIME_SISO_ISAC/results/NEW_FRESH_ROOT
```

與原 full/MAC/saved/host-control-only modes互斥，沿用owned supervisor、preflight source archive、persistent pause、matching terminal。重用原81份VHDL、已guarded vendor FIFO、原AXI Clock Converter及MAC sources，沒有新IP generation、synthesis、DCP開檔或共享RTL修改。完整路徑使用model control/RF/UDP clocks與TEST-NET immutable endpoint。

新fixture不呼叫原SV `boot()` 的設定交易，也不由SV發PREPARE／START／STOP；兩個AXI windows均由同一Host控制。SV僅提供明示的cold resets、selected data release observation、synthetic source／legacy frame stimulus、人工final-LAST gate與trace。第一個正常視窗完成後quiet reset，再在新epoch完成第二個視窗；第三個reservation注入同值locked-config-write fault，檢查partial abort、保留prefix與failure cleanup。

接收來源只取actual XGMII START到TERM之間的closed bytes。先驗preamble、Ethernet FCS、immutable Ethernet/IP/UDP tuple與兩種checksum，再把同一grid的12個實測payload轉送literal localhost。這是有界fixture relay，不保留wire packet spacing，不證明實體NIC／MTU／RF transport。FFT tap／保存reference只用於後續逐byte核對，不能填補missing receive data。

實際Host file+fsync callbacks採simulation-only 10秒operation budget，marker wait採120秒wall budget；它們不授予production25ms、持續goodput或相干RF時間資格。原native binary、12TB／25ms、P3 TX修補及歷史RF資料保持。

## 已保留的失敗與狀態分類

`configured_host_001`在任何synthetic FFT input前被既有Receiver的TIMEOUT_LIMIT拒絕；只將新測試caller的2秒改回既有允許的1秒，沒有放寬Receiver。

`configured_host_002`在完整grid輸出之前碰到fixture 30秒wall deadline。原worker rc1及stop marker清楚記錄`deadline_or_child_failure`，但舊group loop重讀自身marker，把outer誤標為STOPPED_BY_REQUEST。原receipt不改；另存`results/configured_host_validation_001/CLASSIFICATION_CORRECTION_002.json`分類FAILED_FIXTURE_WALL_DEADLINE_NOT_OPERATOR_STOP。現版只在第一次trigger決定operator-stop分類，child failure／deadline保持failure；caller外部錯誤也經controller.abort保存並cancel/hold。

`configured_host_003`使用修正後的marker budget與收尾，actual Host整合及獨立same-run分析均PASS：兩個normal windows的epoch/first為(1,1)及(2,1)，9個actual banks、24 RX frames＋2 legacy frames／26 Ethernet FCS逐byte核對，兩份Host received raw各97440 bytes與同次FFT tap完全相同。兩次STOP均在最後RX MAC TERM之後發布bank；同時保存final-LAST held與serializer已完成但MAC尚未完成的負向觀察。

第三個reservation為epoch2/sequence2，在1045個partial selected words後被locked-config-write中止，24個已完成RX packets不增加；9號STOP bank保存RX_STATUS_FAULT，controller留下單次cancel ACK與data-reset hold observation，RF stop保持UNKNOWN，之後START沒有新增I/O。共33165個admitted input beats／25405個FFT及selected words，原MAC沒有fault。新18項檢查分為12個control models、2個使用實際Host children的runner分類檢查、4個actual artifact檢查；執行、完整回歸與來源／程序稽核列入[EXPERIMENT_INDEX](EXPERIMENT_INDEX.md)。未完成的情境不計CRC failure；任何Host／XSim PASS都不等於實板continuous RF video或相干fan RD驗收。P3額外一次唯讀query仍待使用者授權，不由本入口重試。
