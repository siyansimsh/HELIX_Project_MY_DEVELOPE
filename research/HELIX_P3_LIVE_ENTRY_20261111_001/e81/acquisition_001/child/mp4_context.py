"""Run binding and artifact handoff shared by the A02 recorder and classifier.

File-only helpers. Acquisition, numeric parsing and decoder criteria live elsewhere.
"""
import hashlib
import importlib.util
import json
import time
from pathlib import Path

ROOT = Path('/home/lab609/HELIX_Project_My_Develope')
PCAP_PARSER = ROOT / ('research/exact4900_candidate_fix/build_abr_cc_successor/reports/'
    'fresh_016_trigger_rx_ack_data_arbitration_offline_review_001/analyze_captures.py')


def load(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError) as error:
        raise ContextError('HARNESS_EVIDENCE_ERROR', str(error)) from error


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def put(path, value):
    with Path(path).open('x') as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write('\n')


class ContextError(RuntimeError):
    def __init__(self, classification, message):
        super().__init__(message)
        self.classification = classification


def require(ok, message, kind='HARNESS_BINDING_ERROR'):
    if not ok:
        raise ContextError(kind, message)


def pcap_rows(path):
    spec = importlib.util.spec_from_file_location('a02_saved_pcap_parser', PCAP_PARSER)
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    return parser.records(Path(path))[1]


def bind_context(run, binding, identity, evidence=None, pcap_name='helix_all_udp.pcap'):
    """Called once by the entry; consumers never derive a PCAP or identity name."""
    run = Path(run).resolve()
    evidence = evidence or binding
    identity = Path(identity).resolve()
    build = load(identity)
    require(build['new_runner_sha256'] == binding['runner_sha256'] and
            build['canonical_plan_sha256'] == binding['plan_sha256'],
            'selected identity does not match runner/plan', 'HARNESS_IDENTITY_ERROR')
    require(Path(pcap_name).name == pcap_name, 'PCAP name must be a single filename')
    binding.update(identity_receipt_path=str(identity), identity_receipt_sha256=sha(identity),
        evidence_run_id=evidence['run_id'], evidence_output_root=evidence['output_root'],
        evidence_offline=evidence['offline'], session_id=evidence.get('session_id', ''),
        pcap_path=str(run / 'observability' / pcap_name),
        raw_path=str(run/'engine/raw/Packet_0.bin'),
        transport_path=str(run/'engine/transport/Packet_0_transport.json'),
        claim_path=str(run/'RUN_CLAIM.json'))
    return binding


def capture_path(run):
    run = Path(run).resolve()
    b = load(run / 'RUN_BINDING.json')
    require(Path(b['output_root']).resolve() == run, 'recorder output root mismatch')
    pcap = Path(b['pcap_path']).resolve()
    require(pcap.parent == run / 'observability', 'PCAP must belong to this run')
    return pcap


def record_capture(run, pid=None):
    """The live shell and offline replay call this same recorder handoff."""
    run = Path(run).resolve()
    b = load(run / 'RUN_BINDING.json')
    pcap = capture_path(run)
    observer = dict(kind='PASSIVE_PCAP', filter='udp', interface='enp2s0',
        run_id=b['run_id'], session_id=b['session_id'], output_root=str(run),
        pcap_path=str(pcap), identity_receipt_path=b['identity_receipt_path'],
        identity_receipt_sha256=b['identity_receipt_sha256'], actual_pid=pid,
        offline=b['offline'],recorded_unix_ns=time.time_ns())
    if b['offline']:
        source = b['source_capture']
        require(Path(source['pcap_path']).is_file(),
                'saved PCAP missing: '+source['pcap_path'], 'HARNESS_EVIDENCE_ERROR')
        require(sha(source['pcap_path']) == source['pcap_sha256'],
                'saved PCAP hash mismatch', 'HARNESS_EVIDENCE_ERROR')
        with pcap.open('xb') as f:
            f.write(Path(source['pcap_path']).read_bytes())
        observer.update(kind='SAVED_PASSIVE_PCAP', source_capture=source)
    else:
        observer['command_line'] = Path('/proc/' + str(pid) + '/cmdline').read_bytes().replace(b'\0', b' ').decode()
    put(run / 'observability/PCAP_OBSERVER.json', observer)
    return pcap


def finish_capture(run):
    """Seal the actual recorder output after capture stops, before classification."""
    run = Path(run).resolve()
    path = run / 'observability/PCAP_OBSERVER.json'
    observer = load(path)
    require(not observer.get('capture_complete') and not (run/'RUN_RESULT.json').exists(),
            'capture already sealed; no overwrite')
    require(observer['pcap_path'] == str(capture_path(run)), 'recorder PCAP path mismatch')
    observer.update(pcap_sha256=sha(observer['pcap_path']), capture_complete=True)
    path.write_text(json.dumps(observer, indent=2, sort_keys=True) + '\n')


def usage(run):
    """Recover accounting before validation; unknown observations stay null."""
    run = Path(run)
    b = load(run / 'RUN_BINDING.json')
    out = dict(processes=None, tx_reservations=None, triggerTX=None, triggerRX=None,
               board_commands=None, acquisition_state='NOT_OBSERVED', observation_errors=[])
    if b.get('fixture_kind') == 'SEALED_XSIM_TRACE':
        out.update(processes=0, tx_reservations=0, triggerTX=0, triggerRX=0,
                   board_commands=0, acquisition_state='OFFLINE_NO_ACQUISITION')
        return out
    try:
        events = [json.loads(x) for x in (run / 'engine/budget.jsonl').read_text().splitlines() if x.strip()]
        out['processes'] = sum(x.get('event') == 'PROCESS_CLAIM' for x in events)
        out['tx_reservations'] = sum(x.get('event') == 'TX_ATTEMPT_RESERVED' for x in events)
        if out['processes'] or out['tx_reservations']:
            out['acquisition_state'] = 'EXECUTED'
    except Exception as error:
        out['observation_errors'].append('ledger: ' + str(error))
    try:
        controls = [r['payload'].decode('ascii', errors='replace').strip('\0 \r\n')
                    for r in pcap_rows(b['pcap_path'])
                    if r['src'] == '192.168.5.1' and r['dst'] == '192.168.5.128' and r['dport'] == 10000]
        out.update(triggerTX=sum(c.startswith('triggerTX ') for c in controls),
                   triggerRX=sum(c.startswith('triggerRX ') for c in controls), board_commands=len(controls))
        if controls:
            out['acquisition_state'] = 'EXECUTED'
    except Exception as error:
        out['observation_errors'].append('pcap: ' + str(error))
    if b.get('fixture_kind') == 'SYNTHETIC_OFFLINE_HANDOFF_NOT_LIVE':
        out['acquisition_state'] = 'OFFLINE_SYNTHETIC_NO_ACQUISITION'
        out['counter_semantics'] = 'synthetic fixture ledger and PCAP counts; actual live usage is zero'
    return out


def validate_context(run):
    run = Path(run).resolve()
    b = load(run / 'RUN_BINDING.json')
    require(Path(b['output_root']).resolve() == run and b['run_id'] == run.name,
            'run ID/output root mismatch')
    require(sha(b['plan_path']) == b['plan_sha256'], 'plan identity mismatch', 'HARNESS_IDENTITY_ERROR')
    plan = load(b['plan_path'])
    require(b['task_id'] == plan['task_id'] and b['case_id'] == plan['case_id'], 'case/plan mismatch')
    ip = Path(b['identity_receipt_path'])
    require(ip.is_file(), 'identity receipt missing: ' + str(ip), 'HARNESS_EVIDENCE_ERROR')
    identity = load(ip)
    require(sha(ip) == b['identity_receipt_sha256'] and
            identity['new_runner_sha256'] == b['runner_sha256'] and
            identity['canonical_plan_sha256'] == b['plan_sha256'] and
            identity['successor_boot_sha256'] == plan['boot_sha256'],
            'runner/plan/BOOT identity mismatch', 'HARNESS_IDENTITY_ERROR')
    require(b['raw_path'] == str(run/'engine/raw/Packet_0.bin') and
            b['transport_path'] == str(run/'engine/transport/Packet_0_transport.json') and
            b['claim_path'] == str(run/'RUN_CLAIM.json'), 'artifact path/context mismatch')
    m = load(run / 'engine/manifest.json')
    hp = m.get('host_application_profile', {})
    expected = plan['host_application_profile']
    require(hp.get('profile_id') == expected['profile_id'] and
            hp.get('profile_contract', {}).get('sha256') == expected['profile_contract']['sha256'] and
            hp.get('application_plan_sha256') == plan['application_plan']['sha256'] and
            hp.get('modulation') == 'QPSK' and str(hp.get('tbs_bytes')) == '2688' and
            str(hp.get('code_blocks')) == '3' and hp.get('native_init_scope') == expected['native_init_scope'],
            'QPSK Host application/native initialization metadata mismatch', 'HARNESS_IDENTITY_ERROR')
    for key in ('application_plan', 'measured_waveform', 'expected_tb', 'priming_waveform'):
        require(sha(plan[key]['path']) == plan[key]['sha256'], 'application source changed: '+key, 'HARNESS_IDENTITY_ERROR')
    if not b['evidence_offline']:
        session = load(run / 'SESSION_AUTHORIZATION.json')
        rc = session['run_context']
        require(sha(rc['path']) == rc['sha256'], 'run context changed', 'HARNESS_IDENTITY_ERROR')
        run_context = load(rc['path'])
        chunk = next((c for c in run_context['chunks'] if c['wire_index'] == plan['chunk_index']), None)
        require(run_context['task_id'] == plan['task_id'] and run_context['batch_id'] == session['batch_id'] and
                run_context['application_plan'] == plan['application_plan'] and chunk is not None and
                chunk['attempt_id'] == b['run_id'] and chunk['plan']['sha256'] == b['plan_sha256'] and
                chunk['capture_root'] == b['output_root'], 'capture/run context association mismatch')
    c = m['control']
    phy, profile = m['phy'], plan['profile']
    require(b['case_id'] == 'MP4_RX72_CHUNK' and b['raw_split_label'] in ('SPLIT7_2x',),
            'unknown or incompatible A02 split', 'HARNESS_SPLIT_CONTRACT_ERROR')
    require(phy['rx_split'] == 'SPLIT7_2x' and phy['tx_split'] == profile['tx_split'] and
            phy['bandwidth_mode'] == profile['bw'] and phy['n_re'] == profile['n_re'] and
            phy['code_rate_x1024'] == profile['rate_x1024'] and phy['modulation'] == profile['modulation'] and
            m['rf']['center_frequency_mhz'] == profile['rf_mhz'] and
            m['capture']['rx_bytes_per_packet'] == 97440 and c['sequence_position'] == 1 and
            c['protocol'] == 'helix-mp4-rx72-chunk-v1',
            'manifest canonical profile/route mismatch', 'HARNESS_IDENTITY_ERROR')
    require(m['experiment_name'] == plan['task_id'] and
            c['replicate_id'] == b['evidence_run_id'] and
            c['boot_session_id'] == b['session_id'] and m['dry_run'] is b['evidence_offline'],
            'manifest run/session/plan binding mismatch')
    require(c['provenance']['runner_sha256'] == b['runner_sha256'] and
            c['boot_image_sha256'] == plan['boot_sha256'] and
            sha(run / 'engine/manifest.json') == sha(run / 'engine/engine_manifest.json'),
            'manifest source identity mismatch', 'HARNESS_IDENTITY_ERROR')
    for item in b.get('source_receipts', []):
        require(Path(item['path']).is_file() and sha(item['path']) == item['sha256'],
                'source receipt missing or changed: ' + item['path'], 'HARNESS_EVIDENCE_ERROR')
        if item.get('copied_to'):
            require(sha(run / item['copied_to']) == item['sha256'],
                    'copied receipt changed: ' + item['copied_to'], 'HARNESS_EVIDENCE_ERROR')
    if not b['evidence_offline']:
        s = load(run / 'SESSION_AUTHORIZATION.json')
        claim = load(run / 'RUN_CLAIM.json')
        for doc in (s, claim):
            require(doc['run_id'] == b['evidence_run_id'] and doc['session_id'] == b['session_id'] and
                    doc['output_root'] == b['evidence_output_root'] and
                    doc['runner_sha256'] == b['runner_sha256'] and doc['boot_sha256'] == plan['boot_sha256'],
                    'source session/claim binding mismatch')
        require(s['live_execution_authorized'] is True and s['budget'] == plan['budget'] and
                s['plan_sha256'] == b['plan_sha256'] and claim['session_authorization_sha256'] ==
                sha(run / 'SESSION_AUTHORIZATION.json'), 'source authorization/quota mismatch')
        require(all(int(claim[k]) == plan['budget'][k] for k in ('processes','tx_reservations','triggerTX','triggerRX')) and
                str(claim['retry']).lower() == 'false', 'claim quota mismatch')
        events = [json.loads(x) for x in (run / 'engine/budget.jsonl').read_text().splitlines() if x.strip()]
        require(all(x.get('scope') == b['evidence_run_id'] for x in events), 'ledger run ID mismatch')
        observed = usage(run)
        for key in ('processes', 'tx_reservations', 'triggerTX', 'triggerRX'):
            require(observed[key] is None or observed[key] <= plan['budget'][key], 'recorded usage exceeds budget')
    if b.get('fixture_kind') != 'SEALED_XSIM_TRACE':
        pcap = capture_path(run)
        require(pcap.is_file(), 'PCAP missing: ' + str(pcap), 'HARNESS_EVIDENCE_ERROR')
        o = load(run / 'observability/PCAP_OBSERVER.json')
        require(o['run_id'] == b['run_id'] and o['session_id'] == b['session_id'] and
                o['output_root'] == str(run) and o['pcap_path'] == str(pcap) and
                o['identity_receipt_path'] == b['identity_receipt_path'] and
                o['identity_receipt_sha256'] == b['identity_receipt_sha256'],
                'recorder/classifier context mismatch')
        require(o.get('capture_complete') is True and o.get('pcap_sha256') == sha(pcap),
                'PCAP incomplete or hash mismatch', 'HARNESS_EVIDENCE_ERROR')
    return b, plan, identity


def write_result(run, result):
    run = Path(run)
    b = load(run / 'RUN_BINDING.json')
    accounting = load(run / 'USAGE_RECEIPT.json')
    result.update(run_id=b['run_id'], output_root=str(run.resolve()), session_id=b.get('session_id'),
        source_attempt_id=b.get('evidence_run_id'), source_output_root=b.get('evidence_output_root'),
        source_receipts=b.get('source_receipts', []), acquisition_usage=accounting,
        acquisition_state=accounting['acquisition_state'],
        actual_processes=0 if b['offline'] else accounting['processes'],
        actual_TX=0 if b['offline'] else accounting['tx_reservations'],
        actual_board_commands=0 if b['offline'] else accounting['board_commands'],
        actual_triggerTX=0 if b['offline'] else accounting['triggerTX'],
        actual_triggerRX=0 if b['offline'] else accounting['triggerRX'],
        offline=b['offline'], eligible_for_live_result=(not b['offline'] and
            not result['classification'].startswith('HARNESS_')), safe_to_continue_pre_uart=False)
    if b['offline']:
        result['evidence_kind'] = b.get('fixture_kind') or 'SAVED_DATA_OFFLINE_REVIEW_NOT_NEW_LIVE'
    for key in ('decoder', 'LLR', 'visibility', 'markers'):
        result.setdefault(key, None)
    result['decoder_execution'] = load(run / 'DECODER_STATUS.json') if (run / 'DECODER_STATUS.json').exists() else None
    put(run / 'RUN_RESULT.json', result)
