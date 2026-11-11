# P3 Host 控制差異與編譯產物

原 E1 binary 保持原樣。新的 `host/p3_application_adapter.cpp` 以原 `ApplicationHardware` 為基底，重用其 waveform loading、streamer、RFDC baseline/first-read 保存、receive、cleanup、decoder receipt。它是 compile-only adapter，沒有 live main，也不接受舊 E1 campaign 授權來執行新 BOOT。

新增差異：

- preflight 前檢查固定 TX/RX split、BW、RF frequency、QPSK、n_re、code rate、priming/measured 長度。
- 原 preflight 後檢查 P3 介面、OFDM／switch／IFS 設定，disarm/arm readback 與 coherent zero baseline。
- 每次 transmit 前保留下一個預期 counter epoch；12 個資料分片的送出函式沒有修改。
- 原 priming fragmenter completion 後增加 qualified DAC-bound output-complete 條件；完成才 enableRX。
- receive 正常／timeout／例外之後、cleanup 前檢查 measured output-complete；P3／控制／保存錯誤寫 `P3_STOP.json` 並丟出 fatal error。後續 launcher 必須停止 campaign，不得依 ordinary timeout 規則繼續。
- 只新增 `radio_control_p3.h` 中固定地址、固定 key 的 `p3_write_arm()` inline 方法；不改物件 layout、不新增 RFDC/DSA/reset 寫入端點。`radio_control.patch` 是可審查差異；production header 未改。

已編譯 `host/p3_application_adapter.o`，並 explicit instantiate 原 `campaign_a::acquire<Hardware>`，檢查真實繼承介面與呼叫順序。此 object 不是獨立 RF 操作入口；新 BOOT 最終身分建立後，下階段 launcher 必須重新封存 BOOT/BIT/LTX/binary/session/payload/decoder 身分及有限預算，不能放寬原 gate。

離線測試：

- `receipts/HOST_GUARD_TEST_002.txt`：21 項，涵蓋固定 profile、錯誤路由、介面不符、各故障旗標、讀回遺失、保存失敗、timeout/exception、完成截止、跳號、TX 預算。
- `receipts/HOST_PAYLOAD_TEST.json`、`logs/host_payload_test.log`：原 `campaign_a::acquire` 與 `udp_socket::send` 的實際程式，OS sockets/send/receive 全以 link wrappers 攔截。C0/C1/C2 共 6 次邏輯 TX／72 個 datagrams 與原始資料逐 byte 相同；priming/measured 每次各 11×8192+7328 bytes，核心呼叫順序相同，新增完成條件的位置有 assert。真實 network calls=0。
- `receipts/HOST_ADAPTER_COMPILE_002.json`：實際 adapter 編譯命令與成功退出碼。原 embedded runner 的既有 unused/anonymous-namespace warnings 保留在 log，沒有新編譯 error。

失敗回覆第一次結果不重試。狀態查詢／保存都在發送整個 waveform 之前或之後，沒有進入資料分片熱路徑。
