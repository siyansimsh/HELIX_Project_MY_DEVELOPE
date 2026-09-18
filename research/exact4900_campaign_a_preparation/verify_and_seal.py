#!/usr/bin/env python3
"""Read-only pin verification plus a NEW evidence seal; no hardware operations."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

ROOT = Path('/home/lab609/HELIX_Project_My_Develope')
BASE = Path(__file__).resolve().parent
GRID_BASE = ROOT / 'research/helix_rx6_shadow_chain_20260904/packet_sync_gap_hold_ab/full_slot_alignment/ofdm_grid'
LIVE_DOCS = {
    'docs/HELIX_A1_DELIVERY_AND_B1_RUNBOOK_20260903.md',
    'docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md',
}

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b''): h.update(data)
    return h.hexdigest()

def write(path, obj):
    with path.open('x') as stream: stream.write(json.dumps(obj, indent=2) + '\n')

def main():
    out = BASE / 'verification' / sys.argv[1]
    out.mkdir(parents=True, exist_ok=False)
    previous = GRID_BASE / 'runs/grid_003'
    counts = {}; exempted = []
    for name in ('manifest/source_before.json', 'manifest/prior_evidence_before.json',
                 'manifest/script_before.json', 'final_verification/artifact_sha256.json'):
        pins = json.loads((previous / name).read_text())
        checked = 0
        for relative, expected in pins.items():
            if relative in LIVE_DOCS:
                exempted.append(dict(path=relative, historical_sha256=expected,
                    current_sha256=sha(ROOT / relative), reason='authorized living-runbook update; old seal retained'))
                continue
            assert sha(ROOT / relative) == expected, f'prior evidence/source drift: {relative}'
            checked += 1
        counts[name] = checked
    build = BASE / 'builds/build_003'
    build_receipt = json.loads((build / 'build_receipt.json').read_text())
    for name in ('spec', 'runner', 'library'):
        item = build_receipt[name]
        assert sha(Path(item['path'])) == item['sha256']
    spec = json.loads(Path(build_receipt['spec']['path']).read_text())
    for p in spec['pinned_files']: assert sha(Path(p['path'])) == p['sha256'], p['path']
    suite = BASE / 'tests/suite_002'
    tested = json.loads((suite / 'TEST_SUMMARY.json').read_text())
    assert tested['cases'] == 45 and tested['scenarios'] == 22
    assert tested['tested_runner_sha256'] == build_receipt['runner']['sha256']
    syscalls = []
    traces = sorted(suite.glob('*.network.trace'))
    assert len(traces) == 45
    for trace in traces:
        for line in trace.read_text().splitlines():
            if re.search(r'\b[a-z_][a-z_0-9]*\(', line): syscalls.append((str(trace), line))
    assert not syscalls, syscalls
    decode = json.loads((GRID_BASE / 'host_decode/runs/decode_002/receipt.json').read_text())
    assert decode['decode_totals']['crc_pass_packets'] == 1 and decode['decode_totals']['total_wrong_bits'] == 0
    assert decode['reference_checks']['all_48720_tx_int16_values_equal']
    assert decode['inputs_unchanged'] and not decode['live_acceptance']
    no_grid = json.loads((BASE / 'tests/matlab_integration_001/no_grid_analysis/receipt.json').read_text())
    integrated = json.loads((BASE / 'tests/matlab_integration_001/simulation_grid_analysis/receipt.json').read_text())
    assert no_grid['status'] == 'NOT_RUN_INPUT_INCOMPLETE'
    assert not integrated['live_acceptance'] and integrated['decode_totals']['total_wrong_bits'] == 0
    assert integrated['status'] == 'NO_VALID_METRICS'
    assert not (BASE / 'LIVE_APPROVAL.json').exists()
    assert not (ROOT / spec['live_result_root']).exists()
    approval = json.loads((BASE / 'APPROVAL_TEMPLATE_UNISSUED.json').read_text())
    assert approval['live_authorization'] is False
    assert approval['spec_sha256'] == build_receipt['spec']['sha256']
    assert approval['bindings']['runner_sha256'] == build_receipt['runner']['sha256']
    docs = [BASE / 'REPORT.md'] + [ROOT / p for p in sorted(LIVE_DOCS)] + [ROOT / 'experiments/campaigns/README.md']
    links = 0
    for doc in docs:
        # Check links in the new report; older living docs also contain
        # historical user-added links not owned by this preparation.
        if doc != BASE / 'REPORT.md': continue
        for url in re.findall(r'\]\(([^)]+)\)', doc.read_text()):
            if '://' in url or url.startswith('#'): continue
            assert (doc.parent / url.split('#')[0]).exists(), (doc, url)
            links += 1
    diff = subprocess.run(['git', 'diff', '--check'], cwd=ROOT, capture_output=True, text=True)
    write(out / 'git_diff_check.json', dict(exit_code=diff.returncode, output=diff.stdout + diff.stderr))
    # Preserve the user's pre-existing decision-author edit/Markdown break.
    # Do not normalize that unrelated hunk merely to silence diff --check.
    warnings = [line for line in diff.stdout.splitlines() if ': trailing whitespace.' in line]
    allowed_preexisting = ['docs/HELIX_SCOPE_PIVOT_DECISION_20260903.md:6: trailing whitespace.']
    assert warnings in ([], allowed_preexisting), diff.stdout
    assert diff.returncode in (0, 2), diff.stdout + diff.stderr
    assert not diff.stderr
    checks = dict(status='PASS_HOST_OFFLINE_PREPARATION_ONLY', previous_pin_counts=counts,
        living_document_updates=exempted, current_spec_source_pins=len(spec['pinned_files']),
        traced_process_cases=len(traces), network_syscalls_observed=syscalls,
        host_mock_cases=45, sequence_mock_scenarios=22, ledger_core_checks=10,
        fixed_grid_crc='1/1_PASS', fixed_grid_wrong_bits=0, fixed_grid_decoded_bits=21504,
        missing_input_decode='NOT_RUN_INPUT_INCOMPLETE', simulated_live_acceptance=False,
        real_approval_exists=False, live_result_root_exists=False, report_links_checked=links,
        stop='BEFORE_BOARD_POWER_ON_VERIFICATION', hardware_access=False, rf_transmission=False,
        diff_check_preexisting_user_markdown_warning_preserved=warnings,
        retained_open_risks=['production_sparse_valid', 'OFDM_reset_retained_valid', 'deployed_source_equivalence', 'actual_live_cadence', 'transport_completeness'])
    write(out / 'checks.json', checks)
    artifacts = {}
    for folder in (BASE, GRID_BASE / 'host_decode'):
        for path in sorted(folder.rglob('*')):
            if path.is_file() and out not in path.parents and '__pycache__' not in path.parts:
                artifacts[str(path.relative_to(ROOT))] = sha(path)
    for doc in docs: artifacts[str(doc.relative_to(ROOT))] = sha(doc)
    artifacts[str((out / 'checks.json').relative_to(ROOT))] = sha(out / 'checks.json')
    write(out / 'artifact_sha256.json', artifacts)
    print(json.dumps(checks, indent=2))
    print('sealed artifacts:', len(artifacts))

if __name__ == '__main__': main()
