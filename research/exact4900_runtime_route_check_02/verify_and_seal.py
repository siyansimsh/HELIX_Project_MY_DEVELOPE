#!/usr/bin/env python3
"""Offline verify actual bytes/scope/readbacks and seal; opens no socket."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    require(not (HERE / 'SHA256SUMS').exists() and not (HERE / 'VERIFICATION.json').exists(),
            'refuse overwriting seal')
    plan = json.loads((HERE / 'PLAN.json').read_text())
    context = json.loads((HERE / 'run_001/CONTEXT.json').read_text())
    result = json.loads((HERE / 'run_001/RESULT.json').read_text())
    events = [json.loads(line) for line in (HERE / 'run_001/transactions.jsonl').read_text().splitlines()]
    requests = [e for e in events if e['kind'] == 'send_reserved']
    replies = [e for e in events if e['kind'] == 'reply']
    nco_events = [e for e in events if e['kind'] == 'nco_check']
    trace = (HERE / 'network.trace').read_text()
    actual_sends = [s.replace('\\x', '') for s in re.findall(r'sendto\(\d+, "((?:\\x[0-9a-f]{2})+)"', trace)]
    actual_replies = [s.replace('\\x', '') for s in re.findall(r'recvfrom\(\d+, "((?:\\x[0-9a-f]{2})+)"', trace)]
    sent_ops = [op for op in plan['operations'] if op['kind'] != 'check_nco']
    require(len(sent_ops) == len(requests) == len(actual_sends) == result['sends'] == 510,
            'control send count mismatch')
    require(len(replies) == len(actual_replies) == result['replies'] == 451, 'reply count mismatch')
    require(actual_sends == [e['wire_hex'] for e in requests]
            == [op['wire_ascii'].encode().hex() for op in sent_ops], 'actual sends differ from plan/JSONL')
    require(actual_replies == [e['payload_hex'] for e in replies], 'actual replies differ from JSONL')
    require([e['operation'] for e in requests] == sent_ops, 'request operation metadata mismatch')
    require(trace.count('socket(AF_INET, SOCK_DGRAM') == 1, 'unexpected socket count')
    require('htons(10001)' not in trace and 'htons(10002)' not in trace, 'data/meta socket used')
    require(all(e['peer'] == ['192.168.5.128', 10000] and len(e['payload_hex']) == 8 for e in replies),
            'wrong reply endpoint/length')
    require(len(nco_events) == 3 and all(e['distance'] <= 1 for e in nco_events), 'NCO checks failed')

    reply_by_index = {e['operation_index']: int.from_bytes(bytes.fromhex(e['payload_hex']), 'little')
                      for e in replies}
    stages = {}
    gpio_values = []
    for op in plan['operations']:
        if op['kind'] != 'read':
            continue
        value = reply_by_index[op['operation_index']]
        expected = op.get('expected')
        require(expected is None or value & op['mask'] == expected & op['mask'],
                f'read mismatch {op["stage"]} {op["address"]}')
        stages.setdefault(op['stage'], []).append((op['address'], value, expected, op['mask']))
        if op['address'] == '0xFF0A004C':
            gpio_values.append(value)
    require(len(gpio_values) == 67 and set(gpio_values) == {0xFFFFFFB8}, 'B8 lifecycle changed')
    require(result['status'] == 'PASS_CONFIG_ROUTE_READBACK_ONLY' and not result['error']
            and not result['unexecuted_operations'] and not result['source_pin_failures'], 'run incomplete')
    require(result['completed_operations'] == list(range(513)), 'operation lifecycle incomplete')
    require([c['source_index'] for c in result['commands_sent']] == list(range(59)), 'source command order mismatch')
    wires = ''.join(c['wire_ascii'] for c in result['commands_sent'])
    require(all(x not in wires for x in ('loadSSB', 'triggerTX', 'triggerRX', 'enableRX 1', 'initPlatform')),
            'forbidden runtime command')
    require(sum(c['wire_ascii'].startswith('writeReg ') for c in result['commands_sent']) == 50,
            'writeReg count mismatch')
    for path, expected in context['source_pins'].items():
        require(sha(path) == expected, 'source/evidence drift: ' + path)
    current_diff = subprocess.check_output(['git', 'diff', '--binary'], cwd=ROOT)
    require(hashlib.sha256(current_diff).hexdigest() == context['tracked_diff_sha256'], 'tracked diff changed')

    source_plan = json.loads((ROOT / 'research/exact4900_runtime_route_check_01/host_plan/build_001/command_plan.json').read_text())
    final_reads = stages['final_readback_pl'] + stages['final_readback_ldpc'] + stages['final_source_extra']
    final_map = {}
    for address, value, expected, mask in final_reads:
        require(expected is not None and mask == 0xFFFFFFFF and value == expected, 'non-exact final register')
        final_map.setdefault(address, []).append(value)
    require(set(final_map) == set(source_plan['final_registers']) and len(final_map) == 49,
            'not all source configuration registers read')
    require(all(values == [source_plan['final_registers'][a]['value_u32']] * 2
                for a, values in final_map.items()), 'source configuration values unstable')

    tx_expected = [0x80000000, 0x80000000, 0, 3, 0x80000000, 0x80000000]
    rx_expected = [0, 1] + [0x80000000] * 6 + [2, 3]
    latest = {a: int(v, 16) for a, v in result['latest_values'].items()}
    require(latest['0xB0011000'] & 2 == 0 and latest['0xB0013000'] & 2 == 0,
            'route commit/busy not clear')
    require([latest[f'0x{0xB0011040+4*i:08X}'] for i in range(6)] == tx_expected, 'TX route mismatch')
    require([latest[f'0x{0xB0013040+4*i:08X}'] for i in range(10)] == rx_expected, 'RX route mismatch')
    words = {}
    for base, label in ((0xB00C6000, 'DAC'), (0xB00DE000, 'ADC0'), (0xB00DE400, 'ADC1')):
        words[label] = sum((latest[f'0x{base+offset:08X}'] & 0xFFFF) << shift
                           for offset, shift in ((0x94, 32), (0x98, 16), (0x9C, 0)))
    require(words == {'DAC': 0x3F02AAAAAAAA, 'ADC0': 0xC0FD55555556, 'ADC1': 0xC0FD55555556},
            'final NCO words mismatch')

    verification = dict(status='PASS_EVIDENCE_CONFIG_ROUTE_READBACK_ONLY',
        actual_control_sends=510, actual_read_replies=451, source_commands=59,
        write_reg_commands=50, completed_operations=513, unexecuted_operations=0,
        raw_network_matches_full_plan_and_jsonl=True, one_control_socket_only=True,
        all_reply_peers_and_lengths_correct=True, all_pins_and_tracked_diff_unchanged=True,
        gpio_data3_read_count=67, gpio_data3_unique=['0xFFFFFFB8'],
        exact_unique_source_registers_read_twice=49,
        historical_receipts='28 PL + 11 LDPC matched after digital and again finally',
        tx_route_shadow=[f'0x{x:08X}' for x in tx_expected],
        rx_route_shadow=[f'0x{x:08X}' for x in rx_expected], route_commit_busy_clear=True,
        nco_words={k: f'0x{v:012X}' for k, v in words.items()},
        no_init_ssb_lbm_start_enable_rx1_trigger_payload=True,
        limitations=['route words are programmed shadow plus commit receipt, not active data flow',
                     'register readback does not prove analog RF, PSS/CFO, packet_sync, TLAST/grid or Host decode',
                     'paced command timing differs from original Campaign fire-and-forget timing',
                     'active SD/FPGA byte identity not independently attested'])
    with (HERE / 'VERIFICATION.json').open('x') as stream:
        json.dump(verification, stream, indent=2)
        stream.write('\n')
    files = sorted(path for path in HERE.rglob('*') if path.is_file() and path.name != 'SHA256SUMS')
    with (HERE / 'SHA256SUMS').open('x') as stream:
        for path in files:
            stream.write(f'{sha(path)}  {path.relative_to(HERE)}\n')
    checked = subprocess.run(['sha256sum', '-c', 'SHA256SUMS'], cwd=HERE, capture_output=True, text=True)
    require(checked.returncode == 0, 'seal check failed: ' + checked.stdout + checked.stderr)
    print(json.dumps(dict(status=verification['status'], sealed_files=len(files),
        sealed_bytes=sum(p.stat().st_size for p in files), sha256sum_exit=checked.returncode,
        seal_sha256=sha(HERE / 'SHA256SUMS'))))


if __name__ == '__main__':
    main()
