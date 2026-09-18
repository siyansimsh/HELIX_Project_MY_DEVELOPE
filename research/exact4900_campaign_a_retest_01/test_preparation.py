#!/usr/bin/env python3
"""No-network tests for the ONE campaign admission/state machine. Never live."""
from pathlib import Path
import copy
import hashlib
import json
import subprocess
import sys

ROOT = Path('/home/lab609/HELIX_Project_My_Develope')
BASE = Path(__file__).resolve().parent

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def write(p, value):
    with p.open('x') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')

def main():
    build = BASE / 'builds' / sys.argv[1]
    out = BASE / 'tests' / sys.argv[2]
    out.mkdir(parents=True, exist_ok=False)
    receipt = json.loads((build / 'build_receipt.json').read_text())
    binary = Path(receipt['runner']['path'])
    host_path = ROOT / 'results/host_validation_20260903/b1_host_gate_implementation_v2/evidence/B1_HOST_GATE_RECEIPT_v2.json'
    host = json.loads(host_path.read_text())
    assert not (BASE / 'LIVE_APPROVAL.json').exists(), 'This test must not run alongside a live approval.'
    results = []

    def run(name, args, expected):
        command = ['strace', '-f', '-e', 'trace=network', '-o', str(out / f'{name}.network.trace'), str(binary), *map(str, args)]
        write(out / f'{name}.command.json', dict(command=command, cwd=str(ROOT), hardware_access=False))
        p = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        (out / f'{name}.log').write_text(p.stdout + p.stderr)
        trace = (out / f'{name}.network.trace').read_text()
        calls = [line for line in trace.splitlines() if any(x in line for x in (
            'socket(', 'socketpair(', 'connect(', 'bind(', 'sendto(', 'sendmsg(', 'recvfrom(', 'recvmsg(', 'listen(', 'accept('))]
        result = dict(name=name, exit_code=p.returncode, expected=expected, network_calls=calls)
        results.append(result)
        write(out / f'{name}.result.json', result)
        assert 'PTRACE_TRACEME' not in p.stderr and 'ptrace(' not in p.stderr, 'tracing unavailable; this is not a DUT test result'
        assert p.returncode == expected, f'{name}: exit {p.returncode}, expected {expected}; {p.stderr[-1200:]}'
        assert not calls, f'{name}: unexpected network syscall: {calls}'
        return p

    run('default_no_action', [], 1)
    run('host_check', ['--host-check', out / 'host_fixture'], 0)
    m = json.loads((out / 'host_fixture/manifest.json').read_text())
    assert m['dry_run'] is True and m['rf']['exact_4900_rf_evidence'] is False
    assert m['capture']['transmitted_waveforms'] == 0 and m['capture']['received_packets'] == 0
    assert m['capture']['expected_rx_bytes_per_packet'] == 97440
    assert m['control']['provenance']['actual_b1_host_gate_receipt_sha256'] == sha(host_path)
    run('reuse_rejected', ['--host-check', out / 'host_fixture'], 1)
    run('override_rejected', ['--host-check', out / 'override_must_not_exist', '--bandwidth', 'high'], 1)
    assert not (out / 'override_must_not_exist').exists()
    run('preflight_mode_rejected', ['--preflight-only'], 1)
    run('v2_canonical', ['--check-host-receipt', host_path], 0)
    v1 = copy.deepcopy(host); v1['implementation_version'] = 1
    write(out / 'MOCK_V1.json', v1)
    p = run('v1_rejected', ['--check-host-receipt', out / 'MOCK_V1.json'], 1)
    assert 'V1_REJECTED' in p.stderr
    tampered = copy.deepcopy(host); tampered['extra'] = 'caller cannot redefine canonical hash'
    write(out / 'MOCK_TAMPERED_V2.json', tampered)
    run('modified_v2_rejected', ['--check-host-receipt', out / 'MOCK_TAMPERED_V2.json'], 1)
    run('live_without_receipt_rejected', ['--execute-approved', '0' * 64], 1)
    assert not (ROOT / 'results/operator_campaigns/exact4900_campaign_a_retest_01').exists()

    scenarios = dict(pass_case=('pass', 0, 6), preflight=('preflight_fail', 2, 0))
    for scenario in ('partial_20', 'partial_fragment', 'wrong_last', 'counter_missing', 'counter_drop', 'desync', 'receive_throw'):
        scenarios[scenario] = (scenario, 2, 2)
    for i in range(5):
        scenarios[f'timeout_{i}'] = (f'timeout_{i}', 2, i + 2)
        scenarios[f'tx_fail_{i}'] = (f'tx_fail_{i}', 2, i + 2)
    scenarios['tx_fail_priming'] = ('tx_fail_-1', 2, 1)
    scenarios['signal_priming'] = ('signal_after_-1', 2, 1)
    scenarios['signal_measured'] = ('signal_after_0', 2, 2)
    for name, (scenario, expected, attempts) in scenarios.items():
        dest = out / f'mock_{name}'
        run(f'seq_{name}', ['--mock', dest, scenario], expected)
        r = json.loads((dest / 'mock.json').read_text())
        assert int(r['attempts']) == attempts
        assert r['rx_enabled_final'] in ('false', False)
        assert len([x for x in r['calls'] if x.startswith('TX_')]) == attempts
        assert r['calls'][-1] == 'RX_DISABLE'
        ledger = [json.loads(line) for line in (dest / 'budget.jsonl').read_text().splitlines()]
        assert ledger[0]['event'] == 'PROCESS_CLAIM'
        assert ledger[-1]['event'] == ('CAPTURE_COMPLETE_NOT_B1_ACCEPTANCE' if expected == 0 else 'STOP_FAILED')
        assert len([r for r in ledger if r['event'] == 'TX_ATTEMPT_RESERVED']) == attempts

    # Contract-only synthetic receipt, never installed at LIVE_APPROVAL.json.
    approval = dict(schema_version=1, receipt_kind='HELIX_B1_LIVE_APPROVAL_V1', test_only=True,
        authorization_model='HELIX_BOUNDED_CAMPAIGN_V1', campaign_id='A_EXACT4900_CONDUCTED_SMOKE_V1',
        campaign_version=1, status='B1_LIVE_APPROVED', live_authorization=True,
        approval_scope='PREFLIGHT_1_PRIMING_5_MEASURED_CAPTURE_OFFLINE_ANALYSIS_REPORT',
        protocol_id='helix-exact4900-b1-1plus5-v1', spec_sha256=receipt['spec']['sha256'],
        authorization_id='MOCK_NO_HUMAN_AUTHORITY', owner_approval_source='SYNTHETIC_UNIT_TEST_ONLY',
        owner_approval_statement='NOT A REAL APPROVAL; NEVER INSTALL OR EXECUTE',
        bindings={k: host['bindings'][k] for k in ('profile_id', 'profile_sha256', 'policy_id', 'policy_sha256', 'boot_sha256')},
        sequence=dict(warmup_packets=1, measured_packets=5, max_live_process_attempts=1, max_tx_attempts=6),
        attenuation=host['attenuation'], runtime=dict(fresh_boot_confirmed=True, boot_session_id='MOCK_SESSION_ONLY', network_interface='mock0'))
    approval['bindings'].update(runner_sha256=receipt['runner']['sha256'], host_gate_receipt_sha256=sha(host_path))
    write(out / 'MOCK_APPROVAL_CONTRACT_ONLY.json', approval)
    run('approval_semantics_only', ['--check-approval', out / 'MOCK_APPROVAL_CONTRACT_ONLY.json', sha(out / 'MOCK_APPROVAL_CONTRACT_ONLY.json')], 0)
    mutations = [('unissued', ('live_authorization',), False), ('wrong_model', ('authorization_model',), 'PER_RUN_TOKEN'),
                 ('wrong_version', ('campaign_version',), 2), ('wrong_spec', ('spec_sha256',), '0' * 64),
                 ('wrong_runner', ('bindings', 'runner_sha256'), '0' * 64),
                 ('wrong_profile', ('bindings', 'profile_sha256'), '0' * 64),
                 ('wrong_host', ('bindings', 'host_gate_receipt_sha256'), '0' * 64),
                 ('extra_packet', ('sequence', 'measured_packets'), 6),
                 ('extra_process', ('sequence', 'max_live_process_attempts'), 2),
                 ('extra_tx', ('sequence', 'max_tx_attempts'), 7),
                 ('attenuation', ('attenuation', 'attenuation_db'), 0),
                 ('boot_not_confirmed', ('runtime', 'fresh_boot_confirmed'), False)]
    for name, keys, value in mutations:
        a = copy.deepcopy(approval); node = a
        for key in keys[:-1]: node = node[key]
        node[keys[-1]] = value
        path = out / f'MOCK_BAD_{name}.json'; write(path, a)
        run(f'approval_reject_{name}', ['--check-approval', path, sha(path)], 1)
    run('approval_hash_rejected', ['--check-approval', out / 'MOCK_APPROVAL_CONTRACT_ONLY.json', '0' * 64], 1)
    assert not (BASE / 'LIVE_APPROVAL.json').exists()
    write(out / 'TEST_SUMMARY.json', dict(status='PASS_HOST_ONLY_NO_NETWORK_SYSCALLS',
        tested_runner_sha256=sha(binary), scenarios=len(scenarios), cases=len(results),
        results=results, hardware_access=False, live_authorization=False,
        limitation='Mock adapter and contract validation only; not hardware/UDP performance or live approval.'))
    print(out / 'TEST_SUMMARY.json')

if __name__ == '__main__':
    main()
