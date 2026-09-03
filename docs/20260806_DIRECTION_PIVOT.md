# HELIX 方向重設與 G0 操作摘要

日期：2026-08-18（依 2026-08-06 方向重設執行）

> **2026-08-31 carrier-policy addendum：** 未來所有新的 HELIX live-RF 實驗固定為 exact **4.900 GHz（4900 MHz）**。下方原有 2.4 GHz live gate順序已由 [`HELIX_CARRIER_FREQUENCY_POLICY_20260831.md`](HELIX_CARRIER_FREQUENCY_POLICY_20260831.md) 取代；歷史 evidence 與 conducted reproducibility 方法仍保留。

權威規格：

- `docs/CODEX_HELIX_CONDUCTED_REPRODUCIBILITY_PIVOT_20260806.md`
- Evidence-Driven Debugging 工作規範（2026-08-18 指定）

## Project objective

目前唯一最高優先目標，是建立可重現、可解釋、可逐 RX stage 除錯的 Direct-RF conducted baseline。所有 baseline claim 必須由固定條件下的多個獨立 run 支持，並保存 raw capture、side-info、transport evidence、intermediate observables、logs、counters 與 manifest。

在 conducted reproducibility gate 通過前，OTA、P0、MP4、sensing、Range-Doppler 與 micro-Doppler 均暫停；既有程式碼與結果保留。

## Claim status reset

- 2.4 GHz 的 20/20、20/20、19/20 合計 59/60：`NON_REPRODUCIBLE`、`CLAIM_REVOKED`，不是 baseline。
- 5.25 GHz G03 的單次 5/5：`PASS_ONCE`、`DIAGNOSTIC_ONLY`，不是 baseline；後續 0/5 control 必須保留。
- 「host silent byte loss 已排除，因此已定位 RF transient」：撤回。現有 evidence 只能縮小特定 transport 假設，不能定位 root cause。
- `transient` 只描述現象；沒有 first divergence、raw/intermediate evidence、controlled contrast 與重現，不得作為 root cause。
- 4.9 GHz 是 primary high-band conducted target；5.25 GHz 只作 secondary diagnostic band。

## Gate order

```text
G0 Repository / evidence audit
 → G1 Function-block map / parameter ownership
 → G2 RX observability / host-only validation
 → G3 2.4 GHz conducted strict reproducibility
 → G4 4.9 GHz conducted fault localization
 → G5 4.9 GHz conducted strict reproducibility
```

本次只進行 G0。G0 不包含 code change、RFSoC connection、live TX 或 attenuation sweep。

## Evidence-driven debugging contract

每個後續 debugging task 先寫清楚：

```text
Goal
Known-good baseline
Failing condition
Current hypotheses
One minimal discriminative experiment
Required evidence
Stop condition
```

優先找 PASS／FAIL 的 first divergence；一次只改一個變因；沒有 subsystem evidence 不做 speculative fix。結論只使用 `SUPPORTED`、`CONTRADICTED`、`UNDETERMINED`。完成 stop condition 後即停止，不自動展開下一輪。

## Documentation and naming policy

- 每個實驗的主要證據放在不可覆寫的 result directory：manifest、exact command、raw、JSON／CSV、logs、plots 與 hashes。
- 預設不為單一實驗新增 Markdown；只維護少量 canonical documents。
- 對外使用完整條件命名，例如「2.4 GHz QPSK/490 TX7.2x→RX6 conducted reference」；P04、P06、G03 等只作為內部 trace ID。
- 文件的 progress metric 是消除多少 uncertainty、縮小多少 failure boundary，而不是檔案數、程式碼行數或執行指令數。

## G0 deliverables

1. `docs/20260806_DIRECTION_PIVOT.md`（本摘要）
2. `docs/HISTORICAL_EVIDENCE_INDEX.md`（歷史 evidence 與缺口索引）

G0 完成後先回報 evidence、conclusion、仍未知事項與下一個單一最高信息量測試；不得自行進入 G1 或 live RF。
