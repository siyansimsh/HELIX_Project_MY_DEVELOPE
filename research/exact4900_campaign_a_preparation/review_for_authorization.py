#!/usr/bin/env python3
"""Review pinned Campaign A without changing the spec or accessing the board."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path('/home/lab609/HELIX_Project_My_Develope')
BASE = Path(__file__).resolve().parent

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b''): h.update(data)
    return h.hexdigest()

def save(path, data):
    with path.open('x') as stream:
        stream.write(json.dumps(data, indent=2, ensure_ascii=False) + '\n')

def main():
    out = BASE / 'authorization_review' / sys.argv[1]
    out.mkdir(parents=True, exist_ok=False)
    seal_path = BASE / 'verification/final_002/artifact_sha256.json'
    seal = json.loads(seal_path.read_text())
    mismatches = []
    for relative, expected in seal.items():
        path = ROOT / relative
        actual = sha(path) if path.is_file() else 'MISSING'
        if actual != expected: mismatches.append(dict(path=relative, expected=expected, actual=actual))
    save(out / 'integrity.json', dict(seal_path=str(seal_path), seal_sha256=sha(seal_path),
         count=len(seal), mismatches=mismatches))
    if mismatches: raise RuntimeError('Pinned preparation evidence changed; do not authorize execution')
    build = json.loads((BASE / 'builds/build_003/build_receipt.json').read_text())
    spec = json.loads(Path(build['spec']['path']).read_text())
    for item in spec['pinned_files']:
        assert sha(Path(item['path'])) == item['sha256'], item['path']
    for key in ('runner', 'spec', 'library'):
        assert sha(Path(build[key]['path'])) == build[key]['sha256']
    host_path = ROOT / 'results/host_validation_20260903/b1_host_gate_implementation_v2/evidence/B1_HOST_GATE_RECEIPT_v2.json'
    assert sha(host_path) == '96e23081909af8fee5a6ffb759ee2e4a7d9b2cd0bba5000e79d4fbbb83fe2685'
    host = json.loads(host_path.read_text())
    assert host['implementation_version'] == 2 and host['trust_anchor']['status'] == 'CANONICAL_HARD_PINS_VERIFIED'
    for name, item in host['provenance'].items():
        assert sha(Path(item['path'])) == item['sha256'], name
    assert not (BASE / 'LIVE_APPROVAL.json').exists()
    assert not (ROOT / spec['live_result_root']).exists()
    save(out / 'review.json', dict(status='PASS_FOR_FIXED_BOUNDED_CAMPAIGN_PENDING_PHYSICAL_CHECKPOINT',
        generated_utc=datetime.now(timezone.utc).isoformat(),
        campaign_id=spec['campaign_id'], campaign_version=1,
        bindings=build, sealed_artifacts_verified=len(seal),
        current_source_pins_verified=len(spec['pinned_files']),
        host_artifacts_verified=len(host['provenance']),
        scope=dict(carrier_mhz=4900, bandwidth='BW_MODE_LOW', scs_khz=30,
                   n_re=145, modulation='QPSK', rate_x1024=490,
                   tx_split='SPLIT7_2x', rx_split='SPLIT7_2x', attenuation_db=20),
        sequence=dict(processes=1, priming_rx_disabled=1, measured_max=5, tx_attempts_max=6,
            first_incomplete_grid='STOP_REMAINING_TX_NO_RETRY',
            bytes_per_grid=97440, datagrams_per_grid=12, fragment_lengths=[8192]*11+[7328]),
        reuse_existing_tests=True, hardware_access=False, rf_transmission=False,
        reviewed_limits=['SDK constructor maximum five pre-TX initPlatform attempts',
            'Failed receive clears partial raw payload; transport receipts retained',
            'No complete electronic freshness/duplicate proof without tags',
            'Source sparse-valid and reset-valid risks remain open',
            'Current source is not proven identical to deployed golden FSM',
            'PSS and packet_sync runtime internal events unavailable',
            'Admission JSON cannot authenticate a human statement; approval comes from user message'],
        pending=['fresh cold-boot operator confirmation for this session',
                 'actual Host NIC runtime context', 'in-process runtime preflight before TX']))
    print(out / 'review.json')

if __name__ == '__main__': main()
