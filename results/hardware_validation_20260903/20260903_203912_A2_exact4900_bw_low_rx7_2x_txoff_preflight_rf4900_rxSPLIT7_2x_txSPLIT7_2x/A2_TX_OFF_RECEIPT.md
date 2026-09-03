# HELIX A2 TX-off preflight receipt — 2026-09-03

## 判定

| 項目 | 判定 |
| --- | --- |
| 執行次數 | `1`；未重跑 |
| A2 數位設定／讀回 | `TECHNICAL_TX_OFF_PASS` |
| TX safety | `0 transmitted waveforms`；未載入 SSB/TX waveform，未觸發 TX |
| 實體 RF path／DC block／20 dB | `OPERATOR_ATTESTED` |
| DAC output、ADC safe input、4.9 GHz link budget | `OPEN_NOT_MEASURED` |
| exact-4900 live baseline | `NOT_ESTABLISHED` |
| B1 | `NOT_AUTHORIZED / NOT_RUN` |

本 receipt 僅關閉 A2 的數位設定、register readback、stale-queue 與零 TX 檢查。它不構成 B1、live TX、RTL／Vivado／BOOT 變更或部署授權。

## 入口證據

- Project owner 確認 UART 正常開機；畫面可見 FSBL `Release 2022.2`、ADC20／DAC00 `DataPathClockStatus = 1`、FIFO flags asserted `0`、GPIO 與 SD 初始化成功。
- Host NIC：`enp2s0`，`192.168.5.1/24`，MTU 9000，`UP/LOWER_UP`。
- Route：`192.168.5.128 dev enp2s0 src 192.168.5.1`。
- HELIX 映像不回 ICMP；因此 ICMP 3/3 timeout **不列為失敗**。L2 `arping` 得到 3/3 replies，neighbor 為 `REACHABLE`；runner control channel 隨後成功連線並讀得 platform version `1.0`。
- Project owner 依實體照片確認 XM655 HFB-4TO5、DAC01-to-ADC01 conducted path、XM655 native DC block 與固定 20 dB inline attenuator。XM655 官方文件支持 HFB 4–5 GHz path 與 DC-block 元件存在；本次特定 cable／port／attenuator 接法仍屬 operator attestation，不是軟體量測。[AMD ZCU208/XM655 User Guide](https://docs.amd.com/v/u/en-US/ug1410-zcu208-eval-bd)
- 本次記錄的 BOOT SHA-256 為 `0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c`。它是已驗證 known-good 本機檔案 identity 加上 operator active-image assertion；Host 無法對正在 SD card 上執行的映像做 runtime hash。

## 唯一一次執行

- Start／finish：`20260903_203912` → `20260903_203913`
- Runner exit code：`0`
- Mode：`loopback --preflight-only`
- RF：exact 4900 MHz、BW_LOW、n_re 145、QPSK、490/1024、TX7.2x → RX7.2x
- Requested grid contract：97,440 bytes；`12` UDP fragments = `11 × 8192 + 7328`
- RFSoC target：`192.168.5.128` through `enp2s0`
- Executed command：[`executed_command.txt`](executed_command.txt)
- Runner log：[`run.log`](run.log)
- Machine-readable receipt：[`manifest.json`](manifest.json)

## 驗證結果

### 零傳輸與狀態恢復

- `preflight_only = true`、`capture.status = preflight_complete`、`capture.error = ""`。
- `transmitted_waveforms = 0`、`received_packets = 0`、`receive_failures = 0`、`transport_desynchronizations = 0`。
- Log 明確記錄未載入或傳送 SSB/TX waveform。
- RX control 曾在沒有 streamer／waveform 的情況下短暫 asserted，完成後明確回到 `disabled fail-safe state`。
- 結果目錄原始輸出只有 `executed_command.txt`、`run.log`、`manifest.json`；沒有 packet、grid、channel-estimation、metadata 或 transport payload 檔案。

### RFDC readback

- Raw RFDC readback：`performed = true`、`passed = true`。
- DAC tile 0/block 0：requested `+4900 MHz`，effective NCO `+967.84 MHz`；expected/actual `0x3F02AAAAAAAA`。
- ADC tile 2/logical block 0：requested `-4900 MHz`，effective NCO `-967.84 MHz`；expected/actual `0xC0FD55555556`；paired physical ADC readback亦為 `0xC0FD55555556`。
- Tiles enabled `0x00000014`；DAC datapath `0x00000000`；DAC mixer `0x00000C03`；ADC mixer／paired mixer `0x00001C15`。
- DAC/ADC Nyquist registers：`0x0000A21D`／`0x0000D44B`；ADC calibration `Mode2`；DAC 與 ADC pair NCO events 均為 tile event。

### PL／LDPC／queue

- PL：`28/28` acquisition/streaming registers actual == expected。
- BW_LOW：TX register `0xB000C004 = 1`、RX filter `0xB0005000 = 1`；RX CFO control `0xB0003000 = 1`。
- 97,440-byte contract 對應 dynamic buffer register `0xB0014000 = 0x0000D06C`。
- LDPC：`11/11` addresses；每個 address 兩次讀回皆 stable 且等於 Host-computed image。
- Stale UDP queue：pre-bind queued bytes `0`；新綁定 data/metadata sockets drained datagrams 均為 `0`。

`capture.rx_bytes_per_packet = 0` 是此 no-TX preflight code path 的預期結果。97,440 bytes 在這裡只由 pinned contract、12-fragment plan 與 `0xD06C` register readback 支持，**不是** live emitted/captured grid 證據。

## Provenance hashes

| Artifact | SHA-256 |
| --- | --- |
| runner | `d34d02b26268e2280127e03453cd56615109f8075e9253d48bf248b715ba143a` |
| exact-4900 profile | `711b4650e13a81dbb3f49f9f10bd9630e8a4b8d27a520cc577d6f48ef96bbba9` |
| SSB source | `2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175` |
| TX source | `fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c` |
| MAT reference | `1c8d4efc12c51062ea94f7ceb9ba7ceee32eb0914c479ad931f41d43a1d65336` |
| manifest | `441ec857f30d1df5c1c4b8ae52288f7d5327c07d1d798a212fc70a8026a84f0c` |
| run.log | `2d8eaa2619cf5b9c8d08ee1c107d4c73ab816b4263370f236f4606e7cf1c45ac` |
| executed command | `1f32cf914eea363023a22e2d2bb8f1491eb3ec24db1d3d7aeaa38c794ce12c94` |

上述 manifest、log 與 command hashes 是加入本 Markdown receipt 前計算；加入 receipt 不會改變三個原始 evidence files。

## 尚未閉合的 B1 前置項目

1. 尚未量測或正式計算 DAC output、ADC safe input level、exact 4.9 GHz conducted link budget 與 20 dB margin；固定 20 dB 已選定，但 attenuator ID 仍是描述性名稱，沒有 serial/asset identity。
2. 現行 profile 仍是 Host-only candidate；不得把本次 register readback 稱為 live exact-4900 RF evidence 或 established baseline。
3. 本次 `rfdc-settle-ms = 100`，既有 non-executable B1 template 為 `10`；B1 前必須以事前規則統一並 freeze，不能看到結果後調整。
4. Threshold policy、A2-closed live profile、authorized live runner、decoded-TB receipt hook與 project-owner B1 明確批准仍未完成。

因此目前正確停點為：`A2 TECHNICAL_TX_OFF_PASS / ANALOG_SAFETY_OPEN / HOLD_BEFORE_B1`。
