# 5.25 GHz RX7.2x Frequency-Grid Visibility Diagnostic

日期：2026-07-31
Campaign：`G02_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_grid_visibility_direct_order`
狀態：`COMPLETED_NO_GRID_VISIBILITY`。

## 2026-07-31 結果

G02 zero-TX preflight 通過：RFDC two-pass/readback、ADC Mode2、NCO tile event、
28 個 PL configuration registers 與 RX enable/disable control 都為 pass，且
`transmitted_waveforms=0`。

隨後在同一 boot/session 下執行唯一一次 `1 priming + 5 measured grids` pilot：

| Metric | Result |
|---|---|
| RX7.2x transport | 0/5 |
| Expected / observed bytes | 97440 / 0，每包相同 |
| Observed datagrams | 0/12，每包相同 |
| Transport status | `timeout_no_data`，每包相同 |
| Truncation / overflow / desynchronization | 0 / 0 / 0 |
| Raw grid / CFR / CPE / constellation | 無，因沒有 payload |
| Software CRC / BER | 無，因沒有 payload |

結果與前一日的 F02T RX6 `0/5` 相符，但 G01 已證明相同 direct-order branch 在
2.4 GHz/RX6 可取得 5/5 payload。因此本結果支持問題發生在 5.25 GHz 共用的
RF、SSB/PSS acquisition、synchronization 或 frequency-grid export gate 之前/之間；
它不是 RX6 decoder 獨有的問題。RFDC/PL readback 仍不能單獨證實類比 RF output
或 ADC input 正常。

G02 不重跑。後續任何新的 5.25 GHz diagnostic 均需另行設計與明確授權。

## 目的

F02T 在 5.25 GHz、TX7.2x/RX6、direct-loopback order 下為 0/5
`timeout_no_data`；G01 使用同一 direct-order branch，在 2.4 GHz/RX6
取得 5/5 完整 payload。G02 將 F02T 的 RX split 改成 RX7.2x，直接取得
decoder 前的 frequency grid，判斷資料是否已形成並到達 grid export。

G02 不是 modulation sweep、code-rate sweep、sensing CPI 或重新嘗試偶然
RX6 PASS。它只回答：

> 5.25 GHz direct-order transmission 是否能在 RX7.2x 產生至少一個完整且可解析
> 的 14-symbol frequency grid？

## 唯一受控差異

| 項目 | F02T | G02 |
|---|---|---|
| RF / path | 5.25 GHz / HFB 5--6 GHz | 相同 |
| BW / waveform | BW_MODE_HIGH / QPSK n145 rate490 | 相同 |
| TX split | SPLIT7_2x | 相同 |
| Control order | direct-loopback order | 相同 |
| RX split | SPLIT6 | SPLIT7_2x |
| Expected bytes | 2904 | 97440 |
| Post-processing | RX6 decoder | RX7.2x grid/CFR analyzer |

不得加入 RX-visible startup packet、RX rearm、post-enable settle、per-packet
reconfiguration 或 side-info metadata，避免再次改變被比較的 control order。

## Live packet contract

```text
1 pre-RX priming waveform
5 measured RX7.2x grids
97440 bytes per measured grid
12 UDP datagrams per grid:
  8192 bytes x 11
  7328 bytes x 1
```

任何 partial timeout、truncation、overflow 或 stale fragment 都必須停止 run；
不得把下一包 fragments 接到未完成的前一包。

## Host analysis

RX7.2x 本身輸出 frequency grid，因此 live capture 不開啟 `ce_enable`、
`energy_enable` 或 `cfo_enable`。完成 capture 後使用：

```bash
matlab -batch \
  "addpath('matlab'); analyze_runner_split7_2x('RESULT_DIR')"

matlab -batch \
  "addpath('matlab'); plot_runner_split7_2x_diagnostics('RESULT_DIR')"
```

分析至少保存 raw-grid power、per-symbol power、DM-RS correlation、complex CFR、
CPE、SNR*、noise variance、equalized constellation、EVM-equivalent error 與
software CRC/BER。SNR* 不是 calibrated RF SNR；五包資料也不是 sensing CPI。

## 判讀

- **至少一個完整且 DM-RS 非退化的 grid：** 證明訊號在該次 operating point
  到達 RX7.2x grid export。若 RX6 仍為 0/5，支持問題位於 grid formation
  之後的 RX6-specific processing/export 或兩 split 的 state difference。
- **grid 可輸出但 CFR/CPE/constellation 明顯異常：** 支持 RF、同步、channel
  estimation 或 grid quality 問題，不應先追 RX6 decoder。
- **0/5 timeout_no_data：** 仍未證明 grid 形成，檢查範圍留在 5.25 GHz
  HFB RF、SSB acquisition、synchronization 與 grid-export 之前/之間。
- **5/5、CRC/BER 全過：** 只證明本次 5.25 GHz RX7.2x operating point 可行，
  不自動觸發 repeat、RX6 follow-on、sweep 或 sensing。

## Operator-facing commands

Host-only review：

```bash
./experiments/campaigns/20260731/G02_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_grid_visibility_direct_order.sh \
  --print-dry-run

./experiments/campaigns/20260731/G02_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_grid_visibility_direct_order.sh \
  --dry-run
```

Hardware preflight 與 pilot commands 已由 wrapper 提供，但在新的 operator
明確授權、斷電切換至 HFB 5--6 GHz ports、重新上電及記錄 boot session 前
不得執行。
