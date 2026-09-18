#!/usr/bin/env python3
"""Offline verify two finite read-only actual runs and preserve final hashes."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if (HERE / 'SHA256SUMS').exists() or (HERE / 'VERIFICATION.json').exists():
        raise RuntimeError('refuse overwriting sealed evidence')
    observations = []
    for folder, trace_name, expected in (
            ('run_001', 'network.trace', 1), ('gpio_readback_001', 'gpio_network.trace', 16)):
        data = HERE / folder
        context = json.loads((data / 'CONTEXT.json').read_text())
        result = json.loads((data / 'RESULT.json').read_text())
        records = [json.loads(line) for line in (data / 'transactions.jsonl').read_text().splitlines()]
        requests = [r for r in records if r['kind'] == 'send_reserved']
        replies = [r for r in records if r['kind'] == 'reply']
        trace = (HERE / trace_name).read_text()
        sent_hex = re.findall(r'sendto\(\d+, "((?:\\x[0-9a-f]{2})+)"', trace)
        recv_hex = re.findall(r'recvfrom\(\d+, "((?:\\x[0-9a-f]{2})+)"', trace)
        actual_sends = [x.replace('\\x', '') for x in sent_hex]
        actual_replies = [x.replace('\\x', '') for x in recv_hex]
        assert len(requests) == len(replies) == result['sends'] == result['replies'] == expected
        assert actual_sends == [r['wire_hex'] for r in requests]
        assert actual_replies == [r['payload_hex'] for r in replies]
        assert all(re.fullmatch(rb'readReg 0x[0-9A-F]{8}  \n', bytes.fromhex(r['wire_hex'])) for r in requests)
        assert all(r['peer'] == ['192.168.5.128', 10000] and len(r['payload_hex']) == 8 for r in replies)
        assert trace.count('socket(AF_INET, SOCK_DGRAM') == 1
        assert 'htons(10001)' not in trace and 'htons(10002)' not in trace
        assert not result['source_pin_failures']
        for name, value in context['source_pins'].items():
            assert digest(Path(name)) == value, name
        if folder == 'run_001':
            assert result['status'] == 'STOPPED' and not result['completed_operations']
            assert result['latest_values']['0xFF0A004C'] == '0xFFFFFFFF'
            current_diff = subprocess.check_output(['git', 'diff', '--binary'], cwd=HERE.parents[1])
            assert hashlib.sha256(current_diff).hexdigest() == context['tracked_diff_sha256']
        else:
            assert result['status'] == 'READS_COMPLETE_NO_CONFIGURATION'
            assert all(result['stable'].values())
        observations.append(dict(folder=folder, read_sends=expected, replies=expected,
            raw_network_matches_jsonl=True, one_control_socket=True,
            all_pinned_sources_and_previous_evidence_unchanged=True))
    output = dict(status='PASS_EVIDENCE_AND_SCOPE_NOT_CONFIGURATION', observations=observations,
        board_configuration_reset_ssb_trigger_payload_commands=0,
        configuration_validation='NOT_EXECUTED_AFTER_INITIAL_PRECONDITION_STOP',
        readonly_diagnostic='16 reads complete, all groups stable; bank3 all-one cause unresolved',
        frozen_sources_and_host_golden_unchanged=True)
    with (HERE / 'VERIFICATION.json').open('x') as stream:
        json.dump(output, stream, indent=2)
        stream.write('\n')
    files = sorted(p for p in HERE.rglob('*') if p.is_file() and p.name != 'SHA256SUMS')
    with (HERE / 'SHA256SUMS').open('x') as stream:
        for path in files:
            stream.write(f'{digest(path)}  {path.relative_to(HERE)}\n')
    check = subprocess.run(['sha256sum', '-c', 'SHA256SUMS'], cwd=HERE,
                           capture_output=True, text=True)
    if check.returncode:
        print(check.stdout)
        print(check.stderr)
        raise RuntimeError('seal verification failed')
    print(json.dumps(dict(evidence_verification=output['status'], sealed_files=len(files),
        bytes=sum(p.stat().st_size for p in files), sha256sum_check_exit=check.returncode,
        checksum_manifest_sha256=digest(HERE / 'SHA256SUMS'))))


if __name__ == '__main__':
    main()
