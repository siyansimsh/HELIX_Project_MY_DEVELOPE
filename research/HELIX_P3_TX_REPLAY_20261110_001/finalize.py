#!/usr/bin/env python3
"""Close P3 only after all fixed waveform and finite control checks pass."""
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
E2 = HERE.parent / 'HELIX_E1_RX_ATTENUATION_E2_TX_GAP_20261107_001/e2'
RF_PS = 4069
RF_FIRST_PS = 2034


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def read(p):
    return json.loads(p.read_text())


def save(p, obj):
    with p.open('x') as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write('\n')


def write_csv(p, rows):
    with p.open('x', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def s16(value):
    n = int(value, 16)
    return n - 65536 if n >= 32768 else n


def first_error_context(path, target=17792):
    """Use the fixed C2 slot and FIR input ordinal, never nearest-time pairing."""
    ordinal = 0
    context = []
    accepted_while_empty = 0
    first_empty_read = None
    first_fault = None
    with (path / 'upsample.csv').open() as f:
        for r in csv.DictReader(f):
            cycle = int(r['cycle'])
            time_ps = RF_FIRST_PS + cycle * RF_PS
            if time_ps < 750500 * 6400 or r['reset'] == '1':
                continue
            if r['input_fifo_rd'] == r['input_fifo_empty'] == '1' and first_empty_read is None:
                first_empty_read = cycle
            if r.get('starvation_fault') == '1' and first_fault is None:
                first_fault = cycle
            if r['fir_in_valid'] == r['fir_in_ready'] == '1':
                accepted_while_empty += int(r['input_fifo_empty'] == '1')
                if target - 4 <= ordinal <= target + 8:
                    context.append(dict(ordinal=ordinal, rf_cycle=cycle,
                        real=s16(r['fir_in_re16']), imag=s16(r['fir_in_im16']),
                        fifo_empty=int(r['input_fifo_empty']), read_request=int(r['input_fifo_rd']),
                        actual_read=r.get('actual_fifo_rd', r['input_fifo_rd']),
                        starvation_fault=r.get('starvation_fault', 'NOT_IN_ORIGINAL'),
                        state=int(r['serializer_state']), half=int(r['serializer_half'])))
                ordinal += 1
    return dict(accepted_count=ordinal, accepted_while_empty=accepted_while_empty,
                first_empty_read_cycle=first_empty_read, first_fault_cycle=first_fault, context=context)


def main():
    if (HERE / 'FINAL_RESULT.json').exists():
        raise FileExistsError('P3 already finalized; never overwrite receipts')
    names = ['original_S3', 'S0', 'S1', 'S2', 'S3']
    analyses = {n: read(HERE / 'analysis' / (n + '.json')) for n in names}
    assert analyses['original_S3']['passing_slots'] == 5
    assert all(analyses[n]['passing_slots'] == 6 for n in names[1:])
    assert all(analyses['original_S3']['exact_reproduction_by_trace_sha'].values())
    units = read(HERE / 'tests/UNIT_RESULTS.json')
    assert units['status'] == 'PASS' and units['reservation_cases'] + units['starvation_cases'] == 9
    latest_preservation = HERE / 'receipts/PRESERVATION_CHECK_002.json'
    preservation = read(latest_preservation if latest_preservation.exists() else HERE / 'receipts/PRESERVATION_CHECK_001.json')
    assert preservation['passed']
    original_same_case = {name: read(E2 / 'analysis' / (name + '.json')) for name in ('S0', 'S1', 'S2')}
    original_same_case['S3'] = analyses['original_S3']
    archived_summary = read(E2 / 'FINAL_RESULT.json')
    for name in ('S0', 'S1', 'S2'):
        assert len(original_same_case[name]['slots']) == 6
        assert all(row['pass_all'] for row in archived_summary['slot_checks'][name])
        row = next(row for row in archived_summary['results'] if row['case'] == name)
        assert row['passing_slots'] == row['total_slots'] == 6
    identity = read(HERE / 'CANDIDATE_IDENTITY.json')
    for d in identity['rtl'].values():
        assert sha(d['path']) == d['sha256']
    previous_root = HERE.parent / 'HELIX_P3_TX_FRAME_RESERVATION_20261109_001'
    previous_identity = read(previous_root / 'CANDIDATE_IDENTITY.json')
    for name in ('candidate/src/tx_buffer_top.v', 'candidate/rtl/TxUpsampleIFS_top.vhd'):
        assert identity['rtl'][name]['sha256'] == previous_identity['rtl'][name]['sha256']
    for path, pin in units['logs'].items():
        assert sha(HERE.parents[1] / path) == pin, path

    # Complete identities/cadence/guard gates, including unknown and all observed FIFOs.
    for name in names[1:]:
        a = analyses[name]
        assert all(all(s['tests'].values()) for s in a['slots'])
        assert all(g['pass'] for g in a['starvation_guard'])
        assert all(r['pass'] for r in a['reservation']['slots'])

    rows, timing = [], []
    for name in names:
        a = analyses[name]
        lifecycle = list(csv.DictReader((Path(a['path']) / 'lifecycle.csv').open()))
        for s in a['slots']:
            idx = s['slot']
            events = {r['event']: int(r['time_ps']) for r in lifecycle
                      if int(r['slot']) == idx and r['event'] in
                      ('SOURCE_LAST', 'FRAGMENTER_TLAST', 'SLOT_PROCESSED')}
            assert len(events) == 3, (name, idx, events)
            stage = s['stages']; clock = s['dac_wallclock']
            row = dict(case=name, slot=idx, role=('priming' if idx % 2 == 0 else 'measured'),
                payload=s['name'], result='PASS' if s['pass_all'] else 'FAIL_REPRODUCED',
                fir_input_complex=stage['fir_input']['complex_samples'],
                fir_output_complex=stage['fir_output']['complex_samples'],
                upsample_empty_reads=s['fifo_read_empty']['up_input']['events'],
                all_fifo_empty_reads=sum(v['events'] for v in s['fifo_read_empty'].values()),
                interior_invalid_clocks=clock['interior_invalid_clock_rows'],
                output_span_us=clock['valid_span_us'],
                input_golden=s['numerical']['serializer_content']['status'],
                output_same_as_original_S0=s['same_content_as_original_S0']['fir_output'])
            rows.append(row)
            lt = s['latency']
            prior_first = (original_same_case[name]['slots'][idx]['stages']['fir_output']['first_rf_cycle']
                           if name != 'original_S3' else None)
            t = dict(case=name, slot=idx, payload=s['name'],
                source_last_ps=events['SOURCE_LAST'], fragmenter_tlast_ps=events['FRAGMENTER_TLAST'],
                slot_processed_ps=events['SLOT_PROCESSED'],
                grid_last_accept_ps=lt.get('last_grid_accept_ps'),
                grid_first_release_ps=lt.get('first_grid_release_ps'),
                grid_last_release_ps=lt.get('last_grid_release_ps'),
                fir_first_input_ps=RF_FIRST_PS + stage['fir_input']['first_rf_cycle'] * RF_PS,
                first_output_ps=lt['first_output_ps'], last_output_ps=lt['last_output_ps'],
                output_span_us=clock['valid_span_us'],
                first_output_delay_vs_original_S0_us=lt['first_output_delta_vs_original_S0_us'],
                original_same_case_first_output_ps=(RF_FIRST_PS + prior_first * RF_PS) if prior_first is not None else None,
                added_startup_delay_vs_same_case_us=((stage['fir_output']['first_rf_cycle'] - prior_first) * RF_PS / 1e6) if prior_first is not None else None,
                serializer_tlast_rf_cycle=s['events']['up_last'][0],
                fir_tail_after_serializer_tlast_clocks=stage['fir_output']['last_rf_cycle'] - s['events']['up_last'][0],
                source_to_first_output_us=(lt['first_output_ps'] - lt['source_start_ps']) / 1e6)
            assert t['fir_tail_after_serializer_tlast_clocks'] == 37
            if name != 'original_S3':
                assert t['grid_first_release_ps'] > t['grid_last_accept_ps']
                assert t['slot_processed_ps'] < t['first_output_ps']
                assert t['output_span_us'] == 503.644544
            timing.append(t)

    original = first_error_context(Path(analyses['original_S3']['path']))
    fixed = first_error_context(Path(analyses['S3']['path']))
    assert original['accepted_count'] == 40116 and original['accepted_while_empty'] == 9172
    assert fixed['accepted_count'] == 30944 and fixed['accepted_while_empty'] == 0
    old_sample = next(r for r in original['context'] if r['ordinal'] == 17792)
    new_sample = next(r for r in fixed['context'] if r['ordinal'] == 17792)
    assert (old_sample['real'], old_sample['imag']) == (3448, -883)
    assert (new_sample['real'], new_sample['imag']) == (-5030, -2040)
    comparison = dict(scope='Same C2 measured ordinal; no waveform shift or changed expected samples',
        first_original_wrong_ordinal=17792, original=original, fixed=fixed,
        original_input_mismatch=analyses['original_S3']['slots'][5]['numerical']['serializer_content'],
        fixed_input_comparison=analyses['S3']['slots'][5]['numerical']['serializer_content'],
        fixed_all_stage_fingerprints=analyses['S3']['slots'][5]['same_content_as_original_S0'],
        source_gap_original=analyses['original_S3']['slots'][5]['udp']['datagram7_to_8'],
        source_gap_fixed=analyses['S3']['slots'][5]['udp']['datagram7_to_8'])
    assert comparison['source_gap_original'] == comparison['source_gap_fixed']
    save(HERE / 'S3_FIRST_EVENT_COMPARISON.json', comparison)
    write_csv(HERE / 'S3_ORIGINAL_CONTEXT.csv', original['context'])
    write_csv(HERE / 'S3_FIXED_CONTEXT.csv', fixed['context'])
    write_csv(HERE / 'RESULTS.csv', rows)
    write_csv(HERE / 'TIMING.csv', timing)

    archived = {n: dict(path=str(E2 / 'analysis' / (n + '.json')),
                sha256=sha(E2 / 'analysis' / (n + '.json')), passing_slots=6, total_slots=6,
                new_execution=False) for n in ('S0', 'S1', 'S2')}
    result = dict(status='P3_OFFLINE_FIX_VALIDATED_NOT_DEPLOYED', utc=datetime.now(timezone.utc).isoformat(),
        waveform_transactions=dict(candidate_pass=24, candidate_total=24,
            original_S3_pass=5, original_S3_total=6, original_known_failure_reproduced=True),
        control_tests=dict(passed=9, total=9), original_S0_S1_S2=archived,
        original_S3_trace_byte_identical_to_E2=True, fixed_source_identity=str(HERE / 'CANDIDATE_IDENTITY.json'),
        fixed_cases={n: dict(passing_slots=6, total_slots=6, path=analyses[n]['path'],
                            analysis_sha256=sha(HERE / 'analysis' / (n + '.json'))) for n in names[1:]},
        fixed_empty_reads=0, fixed_starvation_faults=0, fixed_interior_invalid_clocks=0,
        fixed_fir_input_complex_per_frame=30944, fixed_fir_output_complex_per_frame=247552,
        fixed_output_span_us=503.644544, frozen_input_files_verified=preservation['unique_files'],
        no_rf=True, no_board_commands=True, no_boot_build=True, no_production_rtl_changes=True,
        historical_live_crc_root_cause='NOT_ASSIGNED',
        scope='Fixed E2 e81-derived QPSK BW_LOW six-frame replay; no integrated implementation or live qualification')
    save(HERE / 'FINAL_RESULT.json', result)
    s3old = analyses['original_S3']['slots'][5]
    s3new = analyses['S3']['slots'][5]
    delayed_us = (s3new['latency']['first_output_ps'] - s3old['latency']['first_output_ps']) / 1e6
    s0delays = [s['latency']['first_output_delta_vs_original_S0_us'] for s in analyses['S0']['slots']]
    buffer_sha = identity['rtl']['candidate/src/tx_buffer_top.v']['sha256']
    up_sha = identity['rtl']['candidate/rtl/TxUpsampleIFS_top.vhd']['sha256']
    report = f'''# P3 完成：固定供料空檔的隔離修補

狀態：**P3_OFFLINE_FIX_VALIDATED_NOT_DEPLOYED**。原版 S3 的空讀／重播缺陷完整重現；同一 400 µs 刺激在修正版六筆全部正確，S0／S1／S2 各六筆亦全部通過。候選共 **24/24**，另有 **9/9** 有限控制測試。

## 固定回歸

| 刺激 | 原版 | 修正版 | 原版證據來源 |
|---|---:|---:|---|
| S0 原供料 | 6/6 | 6/6 | 已封存 E2；未另重跑 |
| S1 保存 C2 排程 | 6/6 | 6/6 | 已封存 E2；未另重跑 |
| S2 #7→8 的 213 µs | 6/6 | 6/6 | 已封存 E2；未另重跑 |
| S3 #7→8 的 400 µs | 5/6；C2 measured 失敗 | **6/6** | 本輪新重播；四份 trace SHA 與 E2 完全一致 |

每組保持 **priming → C0 → priming → C1 → priming → C2**。原 source starts、12 片 payload、指定空檔與原 golden 不變；逐 transaction、8 個 stage 的樣本順序／SHA 全部對照原 S0 同一筆。未使用內容搜尋位移或調整 expected。

修正版 24 筆每筆 FIR 輸入 **30,944**、輸出 **247,552** complex samples；FIR input 每 4 RF clocks 接受一個 complex，output 每 clock 兩個 complex。每框輸出跨度 **503.644544 µs**；內部無 valid 空洞，所有既有監測 FIFO 的原定義 `rd_en && empty && !reset` 為 0，full-write 與 unknown 亦為 0。新增 actual read 空讀及 sticky starvation fault 全為 0，沒有靠中止保護通過 S3。

逐列結果：[RESULTS.csv](RESULTS.csv)。全部事件時間：[TIMING.csv](TIMING.csv)。機器收據：[FINAL_RESULT.json](FINAL_RESULT.json)。

## 實際修改

**前級完整 grid 預載。** 在原 16,384-word TX buffer wrapper 收齊 12,180 words，且最後 accepted word 的 TLAST 正確，才將 valid／read 開放給後級。收集與釋放互斥，避免下一框混入。並未修改原 AXIS FIFO packet mode、容量或後級水位。

**非預期空讀保護。** upsample 加上 physical read gating 與 sticky fault，避免舊 FIFO output 被當成新樣本。遇到這條保護會中止且等 reset；它不算正常傳輸修復。固定 S3 是由上游預載取得完整連續輸出，沒有觸發這條中止路徑。

8,192-word upsample FIFO 保持原樣；完整時域 frame 需要 15,472 words，因此沒有在此放置無法達成的整框等待。真實生成 FIFO／IFFT／FIR 均沿 E2，所有 IP component/model parameters 保持一致；四種 FIFO 各 202 個生成 generic 在五個正式 build 逐項匹配。

| 候選檔案 | SHA-256 |
|---|---|
| [tx_buffer_top.v](candidate/src/tx_buffer_top.v) | `{buffer_sha}` |
| [TxUpsampleIFS_top.vhd](candidate/rtl/TxUpsampleIFS_top.vhd) | `{up_sha}` |

實際 patch：[buffer patch](patches/tx_buffer_top.v.patch)、[upsample patch](patches/TxUpsampleIFS_top.vhd.patch)。來源／生成設定／compiled snapshot 身分見 [CANDIDATE_IDENTITY.json](CANDIDATE_IDENTITY.json) 與各 arm 的 `SOURCE_IDENTITY.json`。

## S3 第一個異常的前後比較

| 項目：第六筆 C2 measured | 原版 | 修正版 |
|---|---:|---:|
| FIR input ordinal 17,792 | (3448, −883)，重播舊樣本 | **(−5030, −2040)，與原 golden 相同** |
| FIFO empty 時仍接受到 FIR 的樣本 | 9,172 | **0** |
| upsample 原定義空讀事件 | 4,586 | **0** |
| FIR input complex samples | 40,116 | **30,944** |
| FIR output complex samples | 320,928 | **247,552** |
| frame 內 invalid clocks | 0 | **0** |
| 輸出跨度 | 652.928016 µs | **503.644544 µs** |

原版首個錯誤樣本在 RF cycle **1,264,623**；首個 registered read-request／empty 事件在 **1,264,627**，相差四拍。保留兩者原定義，不以單一 empty-read 計數代替內容驗證。修正版比較同一 transaction 的同一樣本 ordinal；全部後續內容也與原 S0 同筆 SHA 相同。

原版與修正版第 7→8 片的 accepted 間隔均為 **400.0128 µs**（指定 idle 400 µs，另含原握手週期）。證據：[比較 JSON](S3_FIRST_EVENT_COMPARISON.json)、[原版局部樣本](S3_ORIGINAL_CONTEXT.csv)、[修正版局部樣本](S3_FIXED_CONTEXT.csv)。

## 時間與完成語義

S0 的六筆 first-output 延遲增加範圍為 **{min(s0delays):.6f}～{max(s0delays):.6f} µs**。S3 C2 measured 相對同刺激原版延後 **{delayed_us:.6f} µs** 開始輸出；完整輸出結束於模型時間 **{s3new['latency']['last_output_ps']/1e9:.9f} ms**。延遲發生在 frame 開始前，frame 內長度與步調不變。

每筆 source last、fragmenter TLAST／slot_processed、grid commit／release、FIR input／output 首尾均分別保存。`TIMING.csv` 的 `added_startup_delay_vs_same_case_us` 以**同一刺激、同一筆交易**的原版輸出起點作比較；S0／S1／S2 對照已封存 E2，S3 對照本次原版重播。原 fragmenter completion 仍只代表它的接受完成；serializer TLAST 仍早於最後 FIR output **37 clocks**，沒有把它當成 DAC 播放完成。六筆固定排程、完整 payload 身分與輸出次序均通過。

S1 的第五筆 priming 在第六筆來源開始後才完成輸出。交易歸屬以實際 serializer TLAST／輸出尾端及下一筆 grid 首次釋放事件界定，並驗證前一筆的尾端在下一筆 grid 釋放前結束；不搜尋樣本偏移，也不變更 golden。先前按來源開始時間截斷產生的快速檢查誤判及其更正，分別保留在 `receipts/FIFTH_FRAME_PROGRESS.json`、`receipts/FIFTH_S1_COMPLETION_AMENDMENT.json` 與 `receipts/FIFTH_S1_OWNERSHIP_CORRECTION.json`。

S3 正式 testbench 只把**最後觀測終點**由 UDP cycle 900,000 延至 1,000,000，讓新增預載延遲後的尾端能被量到。所有來源排程和 expected 不變。先前短尾窗 fixed S3 在完成前中斷，其 partial trace 與 `INTERRUPTED_FOR_TAIL_EXTENSION.json` 保留於前次隔離目錄；前一批五組主機模擬亦中斷，其[收據](../HELIX_P3_TX_FRAME_RESERVATION_20261109_001/receipts/P3_SIMULATION_INTERRUPTED_20261110_001.json)保留。兩者均不列作 PASS 或 DUT FAIL。正式 fixed S3 位於 `fixed_drain/runs/S3`。

## 有限錯誤／reset 測試

真實生成模型下的 9/9：完整容量及 backpressure、兩框不同內容、提早 fragment TLAST、缺最後 TLAST、截斷資料有限期限、收集中 reset、釋放中 reset、upsample 缺料中止、reset 後正常恢復。

收集期限為首 word 起 **1,048,576 RF clocks**，約 4.2666 ms；超時／格式錯誤不釋放 partial grid、不靜默重試，fault 保持至 reset。這是未齊資料的有限錯誤政策，不是用來跨過 400 µs 的播放等待參數。控制收據見 [UNIT_RESULTS.json](tests/UNIT_RESULTS.json)。

## 執行入口、證據保全與下一步

[README](README.md) 提供新目錄限定的離線重現命令。入口 fresh preparation 與拒絕既有目錄已實際測試，621 個複製輸入 SHA 通過。第一次受限環境 XSim 在 clock 開始前啟動失敗；相同 compiled snapshots 改在主機環境執行，失敗啟動 logs 保留，未改 DUT 或刺激繞過。

E1／E2／P1 及 production／綁定來源共 **3,044** 檔 SHA 檢查全部通過。所有新增 RTL／模型／trace／收據留在隔離 research 目錄。

下一步是候選整合與有界實板對照。最小訊號為 grid collect/commit/release/fault、upsample empty/request/actual-read/state/fault，以及 FIR input／DAC-bound 首尾與資料，詳見 [DESIGN.md](DESIGN.md)。目前未加入 Host 可讀 fault register 或硬體交易 ID，亦未做整板 synthesis、timing、bitstream、BOOT、RF 或板卡操作。

**本輪完成的是固定 S3 局部供料缺陷的正常傳輸修復與 S0～S2 回歸；E1 兩筆實板 CRC FAIL 的因果歸屬留待修正版實板對照。**
'''
    with (HERE / 'REPORT.md').open('x') as f:
        f.write(report)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
