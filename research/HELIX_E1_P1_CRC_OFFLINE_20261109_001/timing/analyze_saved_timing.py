#!/usr/bin/env python3
"""P1: read only E1's 12 conducted-10-dB captures; write only under timing/.

No project entry, decoder, network, UART, subprocess, or hardware API is used.
PCAP realtime and Host MONOTONIC intervals are computed independently.
"""
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CAMPAIGN = REPO / 'results/e1_attenuation_campaign_001'
SLOTS = (0, 1, 4, 5)
LENGTHS = [8192] * 11 + [7328]
HOST = bytes((192, 168, 5, 1))
BOARD = bytes((192, 168, 5, 128))
SOURCE_PINS = {}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source(path):
    p = Path(path).resolve()
    data = p.read_bytes()
    value = dict(path=str(p), size_bytes=len(data), sha256=sha(data))
    if str(p) in SOURCE_PINS:
        assert SOURCE_PINS[str(p)] == value, f'input changed during analysis: {p}'
    SOURCE_PINS[str(p)] = value
    return data


def load(path):
    return json.loads(source(path))


def checked(desc):
    p = Path(desc['path'])
    assert p.is_absolute() and not p.is_symlink(), desc
    data = source(p)
    assert len(data) == desc['size_bytes'] and sha(data) == desc['sha256'], p
    return p


def us(ns):
    return round(ns / 1000, 6)


def ms(ns):
    return round(ns / 1000000, 6)


def write_json(path, value):
    with Path(path).open('x') as f:
        json.dump(value, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write('\n')


def write_csv(path, rows):
    with Path(path).open('x', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def pcap_records(path):
    data = source(path)
    assert data[:4] == bytes.fromhex('d4c3b2a1'), 'expected little-endian microsecond PCAP'
    assert struct.unpack_from('<I', data, 20)[0] == 1, 'expected Ethernet linktype'
    out, pos, packet_index = [], 24, 0
    while pos < len(data):
        sec, usec, captured, original = struct.unpack_from('<IIII', data, pos)
        pos += 16
        frame = data[pos:pos + captured]
        pos += captured
        assert len(frame) == captured and captured == original
        packet_index += 1
        if len(frame) < 34:
            continue
        ether = struct.unpack_from('!H', frame, 12)[0]
        offset = 14
        if ether == 0x8100:
            ether = struct.unpack_from('!H', frame, 16)[0]
            offset = 18
        if ether != 0x0800:
            continue
        ip = frame[offset:]
        ihl = (ip[0] & 15) * 4
        if ip[9] != 17:
            continue
        assert (struct.unpack_from('!H', ip, 6)[0] & 0x3fff) == 0, 'IP fragments not supported'
        src, dst = ip[12:16], ip[16:20]
        sport, dport, size, _ = struct.unpack_from('!HHHH', ip, ihl)
        payload = ip[ihl + 8:ihl + size]
        assert len(payload) == size - 8
        out.append(dict(index=packet_index, timestamp_ns=sec * 1000000000 + usec * 1000,
                        src=src, dst=dst, sport=sport, dport=dport, payload=payload))
    assert pos == len(data)
    return out


def low_records(path):
    rows = list(csv.DictReader(source(path).decode().splitlines()))
    for r in rows:
        for key in r:
            if key != 'prefix_hex':
                r[key] = int(r[key])
        r['prefix_bytes'] = bytes.fromhex(r['prefix_hex'])
        r['command'] = r['prefix_bytes'].decode('ascii', errors='replace').strip('\0 \r\n')
    assert [r['ordinal'] for r in rows] == list(range(len(rows)))
    assert all(r['return_mono_ns'] >= r['enter_mono_ns'] > 0 for r in rows)
    return rows


def one(values, what):
    assert len(values) == 1, (what, len(values))
    return values[0]


def reply_for(records, command):
    # Exact in-process control send ID; no nearest-time pairing.
    reply = one([r for r in records if r['kind'] == 2 and r['destination_port'] == 10000
                 and r['related_control_send_id'] == command['send_call_id']], 'control reply')
    assert reply['returned'] == 4 and reply['requested'] == 4
    return reply


def tx_metrics(low, pcaps, role, expected, run_id, fragment_rows):
    assert len(low) == len(pcaps) == 12
    assert len({r['send_call_id'] for r in low}) == 1
    assert [r['buffer_offset'] for r in low] == list(range(0, 12 * 8192, 8192))
    assert [r['requested'] for r in low] == LENGTHS
    assert [r['returned'] for r in low] == LENGTHS
    assert [len(r['payload']) for r in pcaps] == LENGTHS
    uploaded = b''.join(r['payload'] for r in pcaps)
    expected_path = checked(expected)
    assert uploaded == source(expected_path)
    assert len(uploaded) == 97440 and sha(uploaded) == expected['sha256']
    gaps = [pcaps[i + 1]['timestamp_ns'] - pcaps[i]['timestamp_ns'] for i in range(11)]
    host_idle = [low[i + 1]['enter_mono_ns'] - low[i]['return_mono_ns'] for i in range(11)]
    host_steps = [low[i + 1]['enter_mono_ns'] - low[i]['enter_mono_ns'] for i in range(11)]
    durations = [r['return_mono_ns'] - r['enter_mono_ns'] for r in low]
    assert min(gaps) >= 0 and min(host_idle) >= 0
    for i, (r, p) in enumerate(zip(low, pcaps)):
        fragment_rows.append(dict(run_id=run_id, role=role, fragment_1based=i + 1,
            low_ordinal=r['ordinal'], send_call_id=r['send_call_id'], buffer_offset=r['buffer_offset'],
            bytes=r['requested'], fragment_sha256=sha(p['payload']), pcap_packet_index=p['index'],
            pcap_timestamp_ns=p['timestamp_ns'], pcap_gap_to_next_us=us(gaps[i]) if i < 11 else None,
            sendto_enter_mono_ns=r['enter_mono_ns'], sendto_return_mono_ns=r['return_mono_ns'],
            sendto_duration_us=us(durations[i]),
            sendto_return_to_next_enter_us=us(host_idle[i]) if i < 11 else None))
    return dict(waveform=expected, pcap_payload_sha256=sha(uploaded), bytes=len(uploaded), fragments=12,
        byte_identical=True, fragment_lengths=LENGTHS, send_call_id=low[0]['send_call_id'],
        pcap_gaps_us=list(map(us, gaps)), pcap_max_gap_us=us(max(gaps)),
        pcap_max_gap_after_fragment_1based=gaps.index(max(gaps)) + 1,
        pcap_gaps_above_fixed_100us_marker=sum(x > 100000 for x in gaps),
        pcap_first_to_last_us=us(pcaps[-1]['timestamp_ns'] - pcaps[0]['timestamp_ns']),
        host_sendto_durations_us=list(map(us, durations)), host_sendto_max_duration_us=us(max(durations)),
        host_return_to_next_enter_us=list(map(us, host_idle)), host_max_intercall_idle_us=us(max(host_idle)),
        host_max_enter_to_enter_us=us(max(host_steps)),
        host_send_span_us=us(low[-1]['return_mono_ns'] - low[0]['enter_mono_ns']),
        pcap_clock='saved PCAP microsecond-resolution Host realtime timestamps; not measured wire/DAC time',
        host_clock='CLOCK_MONOTONIC from saved LOW_TIME sendto entry/return records')


def analyze_capture(slot, phase, replicate, batch, chunk, fragment_rows):
    run_id = chunk['attempt_id']
    capture = checked(chunk['result']).parent
    result = load(capture / 'RUN_RESULT.json')
    binding = load(capture / 'RUN_BINDING.json')
    context = load(checked(batch['run_context']))
    c = one([r for r in context['chunks'] if r['wire_index'] == chunk['wire_index']], 'context chunk')
    plan = load(checked(c['plan']))
    assert c['attempt_id'] == result['run_id'] == binding['run_id'] == run_id
    assert result['session_id'] == binding['session_id'] == 'E81_20261109_BOOT01'
    assert result['classification'] == 'RX72_CAPTURE_CONTRACT_PASS' and result['transport']['bytes'] == 97440
    assert result['transport']['pcap_kernel_drops'] == 0
    decode = one([r for r in batch['decode']['chunks'] if r['wire_index'] == chunk['wire_index']], 'decode')
    decoder_summary = load(checked(batch['decode']['summary']))
    dp = one([r for r in decoder_summary['packets'] if r['packet_index'] == chunk['wire_index']], 'packet')
    assert dp['code_block_crc_errors'] == decode['cb_crc_errors'] and dp['nr_tb_crc_pass'] == decode['tb_crc_pass']
    classification = 'PASS' if decode['cb_crc_errors'] == [0, 0, 0] and decode['tb_crc_pass'] and decode['target_identity_pass'] else 'CRC_FAIL'
    trace = capture / 'LOW_TIME_OBSERVER.csv'
    records = low_records(trace)
    meta = load(str(trace) + '.meta.json')
    observed = load(capture / 'LOW_TIME_OBSERVATION_RESULT.json')
    engine = load(capture / 'engine/engine_manifest.json')
    transport = load(capture / 'engine/transport/Packet_0_transport.json')
    journal = [json.loads(x) for x in source(capture / 'E1_RFDC_FIRST_READ.jsonl').decode().splitlines()]
    load(capture / 'USAGE_RECEIPT.json')
    budget = [json.loads(x) for x in source(capture / 'engine/budget.jsonl').decode().splitlines()]
    assert observed['complete'] is True and not observed['errors'] and meta['overflow'] == 0
    assert meta['records'] == len(records) == int(engine['low_time_observer']['record_count'])
    assert meta['measured_sha256'] == plan['measured_waveform']['sha256']
    assert meta['priming_sha256'] == plan['priming_waveform']['sha256']
    for desc in observed['inputs'].values():
        checked(desc)
    assert [r['detail'] for r in budget if r['event'] == 'TX_ATTEMPT_RESERVED'] == ['PRIMING_RX_DISABLED', 'MEASURED_0']
    pcaps = pcap_records(binding['pcap_path'])
    tx = [r for r in pcaps if r['src'] == HOST and r['dst'] == BOARD and r['sport'] == r['dport'] == 10001]
    rx = [r for r in pcaps if r['src'] == BOARD and r['dst'] == HOST and r['sport'] == r['dport'] == 10001]
    assert len(tx) == 24 and len(rx) == 12
    assert sha(b''.join(r['payload'] for r in rx)) == result['transport']['raw_sha256']
    txmetrics = {}
    controls = [r for r in records if r['kind'] == 1 and r['destination_port'] == 10000]
    control_rows = {}
    for phase_number, role, start, waveform in ((-1, 'priming', 0, 'priming_waveform'), (0, 'measured', 12, 'measured_waveform')):
        low = [r for r in records if r['kind'] == 1 and r['destination_port'] == 10001 and r['phase'] == phase_number]
        txmetrics[role] = tx_metrics(low, tx[start:start + 12], role, plan[waveform], run_id, fragment_rows)
        command = one([r for r in controls if r['phase'] == phase_number and r['command'] == 'triggerTX 97440'], 'triggerTX')
        reply = reply_for(records, command)
        assert reply['prefix_bytes'] == bytes.fromhex('10000000')
        control_rows[role] = (command, reply, low)
    init = one([r for r in controls if r['command'] == 'initPlatform'], 'initPlatform')
    enable = one([r for r in controls if r['command'] == 'enableRX 1'], 'enableRX')
    receive = one([r for r in controls if r['command'] == 'triggerRX 97440 0 0 0 1'], 'triggerRX')
    receive_ack = reply_for(records, receive)
    assert receive_ack['prefix_bytes'] == bytes.fromhex('10000000')
    barrier_commands = [r for r in controls if r['command'] == 'readReg 0xB000A000' and r['last_phase'] == -1]
    barrier_replies = [reply_for(records, command) for command in barrier_commands]
    assert barrier_replies and int.from_bytes(barrier_replies[-1]['prefix_bytes'], 'little') & 1
    baseline = [r for r in journal if r['phase'] == 'baseline_post_config_pre_priming']
    first_intent = baseline[0]['monotonic_ns']
    last_outcome = baseline[-1]['monotonic_ns']
    assert baseline[0]['event'] == 'intent' and baseline[-1]['event'] == 'outcome'
    initialization_commands = [r['command'] for r in controls if r['enter_mono_ns'] < first_intent]
    initialization_identity = dict(command_count=len(initialization_commands),
        ordered_command_sha256=sha(json.dumps(initialization_commands, separators=(',', ':')).encode()),
        commands=initialization_commands,
        scope='Ordered Host control request bytes, trimmed only of trailing NUL/space/CR/LF; excludes replies and RFDC first-read phase')
    timeline = transport['control_timeline']
    assert timeline['clock'] == 'host_monotonic' and transport['receive']['status'] == 'complete'
    priming, priming_ack, priming_data = control_rows['priming']
    measured, measured_ack, measured_data = control_rows['measured']
    assert timeline['tx_start_ns'] <= measured['enter_mono_ns'] < measured_data[-1]['return_mono_ns'] <= timeline['tx_complete_ns']
    assert init['enter_mono_ns'] < first_intent < last_outcome < priming['enter_mono_ns']
    assert priming_data[-1]['return_mono_ns'] < barrier_replies[-1]['return_mono_ns'] < enable['enter_mono_ns'] < measured['enter_mono_ns']
    assert measured_data[-1]['return_mono_ns'] < receive['enter_mono_ns'] < receive_ack['return_mono_ns']
    timing = dict(
        init_to_rfdc_baseline_first_intent_ms=ms(first_intent - init['enter_mono_ns']),
        rfdc_baseline_first_intent_to_last_outcome_ms=ms(last_outcome - first_intent),
        baseline_last_outcome_to_priming_control_us=us(priming['enter_mono_ns'] - last_outcome),
        priming_control_enter_to_ack_return_us=us(priming_ack['return_mono_ns'] - priming['enter_mono_ns']),
        priming_last_send_return_to_barrier_ack_us=us(barrier_replies[-1]['return_mono_ns'] - priming_data[-1]['return_mono_ns']),
        barrier_poll_count=len(barrier_commands),
        barrier_ack_to_enable_rx_enter_us=us(enable['enter_mono_ns'] - barrier_replies[-1]['return_mono_ns']),
        enable_rx_return_to_measured_tx_start_us=us(timeline['tx_start_ns'] - enable['return_mono_ns']),
        measured_control_enter_to_ack_return_us=us(measured_ack['return_mono_ns'] - measured['enter_mono_ns']),
        measured_recorded_tx_start_to_complete_us=us(timeline['tx_complete_ns'] - timeline['tx_start_ns']),
        measured_last_send_return_to_trigger_rx_enter_us=us(receive['enter_mono_ns'] - measured_data[-1]['return_mono_ns']),
        trigger_rx_enter_to_ack_return_us=us(receive_ack['return_mono_ns'] - receive['enter_mono_ns']),
        trigger_rx_ack_return_to_first_host_datagram_us=us(timeline['first_datagram_ns'] - receive_ack['return_mono_ns']),
        host_receive_start_to_complete_us=us(timeline['receive_complete_ns'] - timeline['receive_start_ns']),
        pcap_measured_last_tx_to_first_rx_us=us(rx[0]['timestamp_ns'] - tx[-1]['timestamp_ns']),
        pcap_rx_first_to_last_us=us(rx[-1]['timestamp_ns'] - rx[0]['timestamp_ns']))
    for k, value in timing.items():
        assert value >= 0, (run_id, k, value)
    for role, item in txmetrics.items():
        for key in ('pcap_max_gap_us', 'pcap_max_gap_after_fragment_1based', 'pcap_gaps_above_fixed_100us_marker',
                    'pcap_first_to_last_us', 'host_sendto_max_duration_us', 'host_max_intercall_idle_us',
                    'host_max_enter_to_enter_us', 'host_send_span_us'):
            timing[role + '_' + key] = item[key]
    return dict(slot=slot, phase=phase, replicate=replicate, wire_index=chunk['wire_index'], run_id=run_id,
                classification=classification, capture=str(capture), session_id=result['session_id'],
                runner_sha256=binding['runner_sha256'], plan=c['plan'], measured_waveform=plan['measured_waveform'],
                expected_tb=c['reference'], decoder=decode, low_time_records=len(records),
                initialization_control_identity=initialization_identity,
                tx_transactions=txmetrics, metrics=timing,
                sequence='initPlatform/config -> RFDC baseline -> priming trigger+12 fragments -> completion barrier ACK -> enableRX -> measured trigger+12 fragments -> triggerRX ACK -> received grid',
                transaction_identity_scope='Sealed same-capture Host upload and raw/export/decoder identity; no internal FPGA or physical RF ownership claim')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, default=HERE / 'analysis_002')
    args = ap.parse_args()
    out = args.output.resolve()
    assert out.is_relative_to(HERE) and out != HERE and not out.exists(), out
    manifest = load(CAMPAIGN / 'CAMPAIGN.json')
    assert sha(source(CAMPAIGN / 'CAMPAIGN.json')) == source(CAMPAIGN / 'CAMPAIGN.json.sha256').decode().strip()
    cases, fragments = [], []
    for slot in SLOTS:
        receipt = load(CAMPAIGN / f'receipts/SLOT_{slot:02}.json')
        batch = load(checked(receipt['batch_result']))
        selected = manifest['slots'][slot]
        assert receipt['batch_id'] == batch['batch_id'] == selected['batch_id']
        for chunk in batch['chunks']:
            cases.append(analyze_capture(slot, selected['phase'], selected['replicate'], batch, chunk, fragments))
    assert len(cases) == 12 and len(fragments) == 288
    assert sum(x['classification'] == 'CRC_FAIL' for x in cases) == 2
    assert len({c['runner_sha256'] for c in cases}) == 1
    assert len({c['initialization_control_identity']['ordered_command_sha256'] for c in cases}) == 1
    assert all(c['initialization_control_identity']['command_count'] == 206 for c in cases)
    for index in (0, 1, 2):
        cohort = [c for c in cases if c['wire_index'] == index]
        assert len(cohort) == 4 and len({c['measured_waveform']['sha256'] for c in cohort}) == 1
        assert len({c['expected_tb']['sha256'] for c in cohort}) == 1
    assert len({c['tx_transactions']['priming']['pcap_payload_sha256'] for c in cases}) == 1
    pairs = []
    for fail_slot, fail_index, pass_slot in ((0, 0, 1), (4, 1, 5)):
        fail = one([c for c in cases if c['slot'] == fail_slot and c['wire_index'] == fail_index], 'FAIL case')
        passed = one([c for c in cases if c['slot'] == pass_slot and c['wire_index'] == fail_index], 'PASS case')
        assert fail['classification'] == 'CRC_FAIL' and passed['classification'] == 'PASS'
        assert fail['measured_waveform'] == passed['measured_waveform'] and fail['expected_tb'] == passed['expected_tb']
        pairs.append(dict(fail=fail['run_id'], passed=passed['run_id'], same_waveform=True,
                          same_tb=True, waveform_sha256=fail['measured_waveform']['sha256'],
                          metrics={k:dict(fail=fail['metrics'][k], passed=passed['metrics'][k],
                                         fail_minus_pass=round(fail['metrics'][k] - passed['metrics'][k], 6))
                                   for k in fail['metrics']}))
    flat = [dict(slot=c['slot'], phase=c['phase'], replicate=c['replicate'], chunk=c['wire_index'],
                 classification=c['classification'], run_id=c['run_id'], **c['metrics']) for c in cases]
    range_rows = []
    for metric in cases[0]['metrics']:
        good = [c['metrics'][metric] for c in cases if c['classification'] == 'PASS']
        bad = [c['metrics'][metric] for c in cases if c['classification'] == 'CRC_FAIL']
        range_rows.append(dict(metric=metric, pass_n=10, fail_n=2, pass_min=min(good), pass_max=max(good),
                               fail_min=min(bad), fail_max=max(bad),
                               fail_range_above_pass_range=min(bad) > max(good),
                               fail_range_below_pass_range=max(bad) < min(good)))
    counts = {label:dict(n=sum(c['replicate'] == rep for c in cases),
                        crc_fail=sum(c['replicate'] == rep and c['classification'] == 'CRC_FAIL' for c in cases),
                        passed=sum(c['replicate'] == rep and c['classification'] == 'PASS' for c in cases))
              for label, rep in (('R1', 1), ('R2', 2))}
    # Re-read every exact source before writing derived artifacts; source remains unchanged.
    pins = list(SOURCE_PINS.values())
    for d in pins:
        p = Path(d['path'])
        assert p.stat().st_size == d['size_bytes'] and sha(p.read_bytes()) == d['sha256'], p
    out.mkdir(parents=True)
    write_csv(out / 'TIMING_12_CAPTURES.csv', flat)
    write_csv(out / 'TX_FRAGMENT_288_ROWS.csv', fragments)
    write_csv(out / 'METRIC_RANGES.csv', range_rows)
    write_json(out / 'CASE_AND_TIMING.json', dict(contract='HELIX_E1_P1_HOST_TIMING_OFFLINE_V1',
        scope='12 saved conducted-10-dB captures only; no new RF, board, UART, socket, entry or decoder execution',
        campaign_id=manifest['campaign_id'], cases=cases, primary_pairs=pairs, replicate_denominators=counts,
        metric_ranges=range_rows, pcap_resolution_ns=1000,
        warnings=['Clock domains are not subtracted across PCAP and MONOTONIC.',
                  'PCAP inter-fragment gaps are observation times, not FPGA supply gaps or physical wire timing.',
                  'The maximum-gap separation is descriptive for 2 FAIL and 10 PASS in this cohort; no threshold was qualified.',
                  'The fixed 100 us marker is retained only as descriptive reporting; all gap values are saved.',
                  'No full priming transmitter function boundary was inferred from control/sendto records.'],
        source_pins=pins, sources_rechecked_unchanged=True,
        script=dict(path=str(Path(__file__).resolve()), sha256=sha(Path(__file__).read_bytes())),
        actual_rf_tx=0, board_commands=0, decoder_jobs=0))
    print(json.dumps(dict(status='OFFLINE_TIMING_ANALYSIS_COMPLETE', output=str(out), captures=12,
                         tx_transactions=24, tx_fragments=288, denominators=counts,
                         separating_metrics=[r for r in range_rows if r['fail_range_above_pass_range'] or r['fail_range_below_pass_range']],
                         source_files=len(pins), actual_rf_tx=0, decoder_jobs=0), ensure_ascii=False))


if __name__ == '__main__':
    main()
