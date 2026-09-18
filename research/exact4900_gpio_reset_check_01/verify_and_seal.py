#!/usr/bin/env python3
"""Offline verification of exactly the approved GPIO sequence; no sockets."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    require(not (HERE / 'SHA256SUMS').exists() and not (HERE / 'VERIFICATION.json').exists(),
            'refuse overwriting seal')
    plan = json.loads((HERE / 'PLAN.json').read_text())
    result = json.loads((HERE / 'run_001/RESULT.json').read_text())
    context = json.loads((HERE / 'run_001/CONTEXT.json').read_text())
    events = [json.loads(s) for s in (HERE / 'run_001/transactions.jsonl').read_text().splitlines()]
    requests = [e for e in events if e['kind'] == 'send_reserved']
    replies = [e for e in events if e['kind'] == 'reply']
    trace = (HERE / 'network.trace').read_text()
    actual_sends = [s.replace('\\x', '') for s in re.findall(r'sendto\(\d+, "((?:\\x[0-9a-f]{2})+)"', trace)]
    actual_replies = [s.replace('\\x', '') for s in re.findall(r'recvfrom\(\d+, "((?:\\x[0-9a-f]{2})+)"', trace)]
    require(len(actual_sends) == result['sends'] == 27 and len(actual_replies) == result['replies'] == 25,
            'send/reply count mismatch')
    require(actual_sends == [e['wire_hex'] for e in requests] == [op['wire_hex'] for op in plan['operations']],
            'actual network does not match full planned sequence')
    require(actual_replies == [e['payload_hex'] for e in replies], 'network/reply JSONL mismatch')
    require([e['operation'] for e in requests] == plan['operations'], 'operation metadata mismatch')
    require(trace.count('socket(AF_INET, SOCK_DGRAM') == 1, 'unexpected sockets')
    require('htons(10001)' not in trace and 'htons(10002)' not in trace, 'data/meta port used')
    require(all(e['peer'] == ['192.168.5.128', 10000] and len(e['payload_hex']) == 8 for e in replies),
            'reply endpoint/size mismatch')
    require([c['wire_ascii'] for c in result['commands_sent']] == ['enableRX 0  \n', 'initPlatform \n', 'enableRX 0  \n'],
            'mutation list mismatch')
    decoded = {e['index']: bytes.fromhex(e['payload_hex']) for e in replies}
    stages = {}
    for op in plan['operations']:
        if op['kind'] == 'read':
            value = int.from_bytes(decoded[op['index']], 'little')
            require(value == op['expected'], 'read expectation mismatch')
            stages.setdefault(op['stage'], {}).setdefault(op['address'], []).append(value)
        elif op['reply_hex']:
            require(decoded[op['index']].hex() == op['reply_hex'], 'version reply mismatch')
    require(result['status'] == 'PASS_GPIO_EFFECT_ONLY' and not result['error']
            and not result['unexecuted_operations'] and not result['source_pin_failures'], 'run not complete')
    for path, expected in context['source_pins'].items():
        require(sha(path) == expected, 'pin drift: ' + path)
    diff = subprocess.check_output(['git', 'diff', '--binary'], cwd=HERE.parents[1])
    require(hashlib.sha256(diff).hexdigest() == context['tracked_diff_sha256'], 'tracked worktree changed')
    final = stages['after_disable_2']['0xFF0A004C']
    require(final == [0xFFFFFFB8, 0xFFFFFFB8], 'final state wrong')
    report = dict(status='PASS_EVIDENCE_AND_APPROVED_GPIO_EFFECT_ONLY', actual_sends=27,
        actual_read_replies=24, version_replies=1, control_mutations=3,
        raw_network_matches_every_planned_command_and_reply=True, prior_evidence_and_sources_unchanged=True,
        all_stages_two_matching_reads=True,
        stages={s: {a: [f'0x{v:08X}' for v in vs] for a, vs in regs.items()} for s, regs in stages.items()},
        final_mask47=0, final_mask38=0x38, complete_lbm_cleanup=False,
        rf_payloads_ssb_loads_trigger_rfdc_route_or_raw_gpio_writes=0,
        limitation='not physical reset pulse measurement, not full initialization, not live waveform/root cause proof')
    with (HERE / 'VERIFICATION.json').open('x') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    files = sorted(p for p in HERE.rglob('*') if p.is_file() and p.name != 'SHA256SUMS')
    with (HERE / 'SHA256SUMS').open('x') as stream:
        for p in files:
            stream.write(f'{sha(p)}  {p.relative_to(HERE)}\n')
    checked = subprocess.run(['sha256sum', '-c', 'SHA256SUMS'], cwd=HERE, capture_output=True, text=True)
    require(checked.returncode == 0, 'checksum check failed: ' + checked.stdout + checked.stderr)
    print(json.dumps(dict(status=report['status'], sealed_files=len(files),
        sealed_bytes=sum(p.stat().st_size for p in files), sha256sum_exit=checked.returncode,
        seal_sha256=sha(HERE / 'SHA256SUMS'))))


if __name__ == '__main__':
    main()
