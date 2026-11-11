#!/usr/bin/env python3
"""Read existing P1 tables + the same 12 LOW_TIME files; export exact endpoints."""
import csv
import hashlib
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
OUT = HERE / 'analysis_002'


def digest(path):
    p = Path(path)
    data = p.read_bytes()
    return dict(path=str(p.resolve()), size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def write(name, value):
    with (OUT / name).open('x') as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
        f.write('\n')


def main():
    src = OUT / 'CASE_AND_TIMING.json'
    doc = json.loads(src.read_text())
    pins = {d['path']: d for d in doc['source_pins']}
    fragments = list(csv.DictReader((OUT / 'TX_FRAGMENT_288_ROWS.csv').open()))
    pairs, startups = [], []
    for case in doc['cases']:
        trace = Path(case['capture']) / 'LOW_TIME_OBSERVER.csv'
        assert digest(trace) == pins[str(trace)]
        rows = list(csv.DictReader(trace.open()))
        controls = [r for r in rows if int(r['kind']) == 1 and int(r['destination_port']) == 10000]
        def command(r):
            return bytes.fromhex(r['prefix_hex']).decode('ascii').strip('\0 \r\n')
        init = [r for r in controls if command(r) == 'initPlatform']
        priming = [r for r in controls if command(r) == 'triggerTX 97440' and int(r['phase']) == -1]
        measured = [r for r in controls if command(r) == 'triggerTX 97440' and int(r['phase']) == 0]
        assert len(init) == len(priming) == len(measured) == 1
        t0, tp, tm = (int(x[0]['enter_mono_ns']) for x in (init, priming, measured))
        startups.append(dict(run_id=case['run_id'], phase=case['phase'], replicate=case['replicate'],
            chunk=case['wire_index'], classification=case['classification'], trace=pins[str(trace)],
            init_control_ordinal=int(init[0]['ordinal']), first_priming_control_ordinal=int(priming[0]['ordinal']),
            measured_control_ordinal=int(measured[0]['ordinal']),
            init_control_enter_mono_ns=t0, first_priming_control_enter_mono_ns=tp, measured_control_enter_mono_ns=tm,
            init_to_first_priming_control_us=(tp-t0)/1000,
            init_to_measured_control_us=(tm-t0)/1000))
        if case['classification'] != 'CRC_FAIL':
            continue
        gap = case['tx_transactions']['measured']
        first = gap['pcap_max_gap_after_fragment_1based']
        endpoint_rows = [r for r in fragments if r['run_id'] == case['run_id'] and r['role'] == 'measured'
                         and int(r['fragment_1based']) in (first, first + 1)]
        assert len(endpoint_rows) == 2
        a, b = endpoint_rows
        for row in endpoint_rows:
            for key in ('fragment_1based', 'low_ordinal', 'send_call_id', 'buffer_offset', 'bytes',
                        'pcap_packet_index', 'pcap_timestamp_ns', 'sendto_enter_mono_ns', 'sendto_return_mono_ns'):
                row[key] = int(row[key])
            for key in ('pcap_gap_to_next_us', 'sendto_duration_us', 'sendto_return_to_next_enter_us'):
                row[key] = float(row[key]) if row[key] else None
        assert (b['pcap_timestamp_ns'] - a['pcap_timestamp_ns']) / 1000 == gap['pcap_max_gap_us']
        binding = json.loads((Path(case['capture']) / 'RUN_BINDING.json').read_text())
        pcap = Path(binding['pcap_path'])
        assert digest(pcap) == pins[str(pcap)]
        pairs.append(dict(run_id=case['run_id'], waveform=case['measured_waveform'],
            pcap=pins[str(pcap)], low_trace=pins[str(trace)], fragment_numbering='1-based',
            pcap_packet_index_numbering='1-based including all saved PCAP records',
            endpoints=endpoint_rows, pcap_gap_us=gap['pcap_max_gap_us'],
            same_pair_sendto_return_to_next_enter_us=(b['sendto_enter_mono_ns'] - a['sendto_return_mono_ns'])/1000,
            same_pair_sendto_enter_to_enter_us=(b['sendto_enter_mono_ns'] - a['sendto_enter_mono_ns'])/1000,
            transaction_max_sendto_duration_us=gap['host_sendto_max_duration_us'],
            transaction_max_return_to_next_enter_us=gap['host_max_intercall_idle_us'],
            transaction_sendto_span_us=gap['host_send_span_us']))
    groups = {}
    for rep in (1, 2):
        selected = [s for s in startups if s['replicate'] == rep]
        groups['R' + str(rep)] = dict(n=len(selected), crc_fail=sum(s['classification']=='CRC_FAIL' for s in selected))
        for key in ('init_to_first_priming_control_us', 'init_to_measured_control_us'):
            values = [s[key] for s in selected]
            groups['R' + str(rep)][key] = dict(min=min(values), max=max(values), median=statistics.median(values))
    common = dict(scope='Offline exact endpoints in already analyzed 12 cases; no RF/board/socket/UART/decoder',
                  source_analysis=digest(src), script=digest(__file__), actual_rf_tx=0, decoder_jobs=0)
    write('FAIL_MAX_GAP_EXACT_PAIRS.json', dict(common, pairs=pairs))
    write('STARTUP_R1_R2.json', dict(common, cases=startups, groups=groups,
        boundary='Host control sendto entry. first TX means priming triggerTX request; not DAC or RF start.'))
    print(json.dumps(dict(pairs=pairs, startup_groups=groups), ensure_ascii=False))


if __name__ == '__main__':
    main()
