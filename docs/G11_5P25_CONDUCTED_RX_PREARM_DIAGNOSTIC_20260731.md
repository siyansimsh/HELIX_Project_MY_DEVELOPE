# G11：5.25 GHz conducted RX-prearm discriminator

## 目的

G11 用單一受控 cell 區分兩種會造成 host 在第一個 UDP datagram 前 timeout 的情況：

1. PSS／AGC／packet-sync 沒有產生 slot。
2. slot 已產生，但 stream manager 尚未被 host `triggerRX` arm，因此被丟棄。

它保留歷史 G03 成功 capture 的 direct-loopback 初始化順序、waveform、RF、PHY、
split、20 dB conducted chain 與五包規模。唯一刻意改變的是：每個 measured TX 前先
完成 `triggerRX`，等待 1 ms，再送 TX；接收階段只 collection，不會再次 trigger。

## 固定 profile

- `5.25 GHz`, XM655 `HFB_DAC_02 -> 20 dB -> SHFB_ADC_01`
- `BW_MODE_HIGH`, `QPSK`, `n_re=145`（1740 active subcarriers）
- `code_rate=490/1024`, `TX7.2x/RX7.2x`
- 1 priming TX + 5 measured grids
- 每格預期 97,440 bytes，12 個 UDP datagrams
- direct-loopback initialization order
- measured RX pre-arm guard：1,000 us

## Host-only 命令

```bash
cmake --build build -j
ctest --test-dir build --output-on-failure -R 'experiment_runner_direct_loopback_order_tests|operator_campaign_g11_tests'
experiments/campaigns/20260731/G11_5p25_conducted_rx7_2x_direct_order_prearm_discriminator.sh --dry-run
experiments/campaigns/20260731/G11_5p25_conducted_rx7_2x_direct_order_prearm_discriminator.sh --print-diagnostic
```

以上命令不連接 RFSoC、不發射 waveform。live command 必須等 operator 再次確認
HFB endpoints、20 dB attenuator、SD initialization 與 boot session 後才執行。

## 判讀

- 若恢復 5/5：目前最強證據支持 late stream-arm race；後續應把 production capture
  順序改為 RX arm 完成後才 TX。
- 若仍是 0/5：停止重跑。現有 bitstream 缺少 PSS event、correlation、threshold、
  AGC gain 與 packet-sync counters，需先補內部 observability 才能區分 acquisition
  failure。
- 若部分成功：標記 timing-sensitive acquisition/export，不可升格為穩定 baseline。

G11 不包含 +3 dB、OTA、full run 或自動 follow-on。

## Live 結果

結果目錄：

`results/operator_campaigns/20260731/G11_5p25_conducted_rx7_2x_direct_order_prearm_discriminator/20260731_234600_G11_5p25_conducted_rx7_2x_direct_order_prearm_discriminator_diagnostic1_rf5250_rxSPLIT7_2x_txSPLIT7_2x`

- RFDC raw readback：PASS
- 28 個 PL acquisition/streaming register readback：PASS
- transmitted waveforms：6（1 priming + 5 measured）
- received grids：0/5
- 五包皆為 `timeout_no_data`，第一個 datagram 前 timeout
- 五包皆確認 `rx_stream_prearm_applied=true`
- RX arm return 至 TX start：1.063--1.170 ms
- observed datagrams：每包 0
- socket overflow：每包 0
- transport desynchronization：0

因此 G11 排除「只因 host 太晚執行 `triggerRX`」作為目前 0/5 的充分原因。結果仍無法
區分 PSS 沒有觸發，或 PSS／packet-sync 與 stream export 之間沒有送出 slot；目前
bitstream 沒有提供這些 pre-gate event counters。依預先定義的停止點，不再重跑、不執行
+3 dB、OTA 或 full run。
