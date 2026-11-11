"""File-only E1 setup, single-use schedule and stop gates. No hardware API."""
import fcntl
import hashlib
import json
import os
import re
from contextlib import contextmanager
from pathlib import Path

PHASES = ('A10',)
SETUP_CONTRACT = 'HELIX_E1_PHYSICAL_SETUP_V1'
CAMPAIGN_CONTRACT = 'HELIX_P3_COMPARISON_FIXED_SIX_V1'
TOTAL_BUDGET = dict(acquisition_processes=6, tx_reservations=12, triggerTX=12,
                    triggerRX=6, retries=0, ila_arms=0, ila_collects=0)
STATUS_PHASES = ('baseline_post_config_pre_priming', 'post_receive_pre_disable')
REGISTERS = (
    ('adc_dsa_slot0', 0xB00DC244, 0), ('adc_dsa_slot1', 0xB00DC248, 0),
    ('adc_current_state', 0xB00DC00C, 0), ('dac_current_state', 0xB00C400C, 0),
    ('adc_common_status', 0xB00DC228, 0), ('dac_common_status', 0xB00C4228, 0),
    ('adc_reset_count', 0xB00DC038, 0), ('dac_reset_count', 0xB00C4038, 0),
    ('adc_clock_detector', 0xB00DC084, 0), ('dac_clock_detector', 0xB00C4084, 0),
    ('adc_converter0_interrupt', 0xB00DC208, 4),
    ('adc_converter1_interrupt', 0xB00DC210, 4), ('adc_tile_interrupt', 0xB00DC200, 16))


def need(condition, reason):
    if not condition:
        raise ValueError('E1_' + reason)


def load(path):
    return json.loads(Path(path).read_text(), parse_constant=lambda _: need(False, 'NONFINITE_JSON'))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def descriptor(path):
    p = Path(path).resolve()
    return dict(path=str(p), size_bytes=p.stat().st_size, sha256=digest(p))


def checked(desc):
    need(isinstance(desc, dict), 'DESCRIPTOR_REQUIRED')
    p = Path(desc.get('path', ''))
    need(p.is_absolute() and not p.is_symlink() and p.is_file(), 'DESCRIPTOR_PATH')
    need(desc == descriptor(p), 'DESCRIPTOR_CHANGED')
    return p


def durable_create(path, value):
    """Exclusive creation and fsync: a consumed slot never becomes reusable."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')
        f.flush()
        os.fsync(f.fileno())
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def setup_for(phase):
    need(phase in PHASES, 'PHASE')
    extra = 10 if phase == 'B20' else 0
    return dict(phase=phase, tx_pad_db=10, rx_added_pad_db=extra,
                total_attenuation_db=10 + extra, physical_confirmed=True,
                tx_stopped_for_rewire=True)


def valid_session(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{6,80}', value) is not None \
        and not any(token in value.upper() for token in ('PENDING', 'YOUR_', 'EXAMPLE'))


def validate_setup(value):
    need(isinstance(value, dict), 'SETUP_REQUIRED')
    expected = setup_for(value.get('phase'))
    need(value == expected and all(type(value[k]) is int for k in
         ('tx_pad_db', 'rx_added_pad_db', 'total_attenuation_db')),
         'PHYSICAL_SETUP_MISMATCH')
    need(value['physical_confirmed'] is True and value['tx_stopped_for_rewire'] is True,
         'PHYSICAL_ATTESTATION_REQUIRED')
    return value


def validate_physical(desc, value):
    setup = load(checked(desc))
    validate_setup(value)
    need(setup.get('contract') == SETUP_CONTRACT and setup.get('mode') == 'CONDUCTED'
         and setup.get('e1_setup') == value
         and type(setup.get('actual_external_attenuation_db')) is int
         and setup['actual_external_attenuation_db'] == value['total_attenuation_db'],
         'PHYSICAL_DESCRIPTOR_MISMATCH')
    return setup


def schedule(campaign_id):
    return [dict(slot=n, phase=phase, replicate=rep, order=[0, 1, 2],
                 batch_id=f'{campaign_id}_{phase}_R{rep}')
            for n, (phase, rep) in enumerate((p, r) for p in PHASES for r in (1, 2))]


def campaign(path):
    path = Path(path).resolve()
    value = load(path)
    need(Path(str(path) + '.sha256').read_text().strip() == digest(path), 'CAMPAIGN_SEAL')
    need(value.get('contract') == CAMPAIGN_CONTRACT and value.get('budget') == TOTAL_BUDGET
         and value.get('slots') == schedule(value['campaign_id'])
         and value.get('execution_authorized') is False, 'CAMPAIGN_CONTRACT')
    checked(value['package'])
    import entry_binding
    need(value.get('version') == entry_binding.VERSION, 'CAMPAIGN_VERSION')
    need(value.get('boot_sha256') == entry_binding.identity()['boot_image']['sha256'], 'CAMPAIGN_BOOT')
    need(value.get('binary') == entry_binding.identity()['binary'], 'CAMPAIGN_BINARY')
    return value


def claim_path(root, slot):
    return Path(root) / 'claims' / f'SLOT_{slot:02}.json'


def finish_path(root, slot):
    return Path(root) / 'receipts' / f'SLOT_{slot:02}.json'


@contextmanager
def campaign_lock(root):
    with (Path(root) / 'CAMPAIGN.lock').open('a+') as f:
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as e:
            raise ValueError('E1_CAMPAIGN_BUSY') from e
        yield f


def validate_status_rows(summary, rows, expected_run_id=None, expected_session_id=None):
    """The native 26 first-read transactions must each have all three records."""
    need(summary.get('contract') == 'HELIX_E1_FIRST_READ_STATUS_V1', 'RFDC_CONTRACT')
    need(summary.get('status') == 'COMPLETE' and summary.get('stop_latched') is False
         and summary.get('stop_reason') == '', 'RFDC_STOP_OR_INCOMPLETE')
    for key in ('baseline_complete', 'post_complete', 'baseline_attempted', 'post_attempted'):
        need(summary.get(key) is True, 'RFDC_PHASE_INCOMPLETE')
    for key in ('status_reads', 'complete_reads'):
        need(type(summary.get(key)) is int and summary[key] == 26, 'RFDC_READ_COUNT')
    need(type(summary.get('retry_count')) is int and summary['retry_count'] == 0, 'RFDC_RETRY')
    need(isinstance(summary.get('run_id'), str) and bool(summary['run_id'])
         and isinstance(summary.get('session_id'), str) and bool(summary['session_id']), 'RFDC_IDENTITY')
    if expected_run_id is not None:
        need(summary['run_id'] == expected_run_id, 'RFDC_RUN_IDENTITY_MISMATCH')
    if expected_session_id is not None:
        need(summary['session_id'] == expected_session_id, 'RFDC_SESSION_IDENTITY_MISMATCH')
    need(isinstance(rows, list) and len(rows) == 78, 'RFDC_JOURNAL_RECORD_COUNT')
    previous_ns = -1
    for index in range(26):
        name, address, mask = REGISTERS[index % 13]
        phase = STATUS_PHASES[index // 13]
        records = rows[index * 3:index * 3 + 3]
        for row, event in zip(records, ('intent', 'raw_reply', 'outcome')):
            need(isinstance(row, dict) and row.get('event') == event, 'RFDC_RECORD_ORDER')
            need(row.get('run_id') == summary['run_id'] and row.get('session_id') == summary['session_id'],
                 'RFDC_RECORD_IDENTITY')
            need(row.get('phase') == phase and type(row.get('sequence')) is int and
                 row['sequence'] == index + 1 and row.get('name') == name and
                 row.get('address') == f'0x{address:08X}' and type(row.get('read_clears_mask')) is int and
                 row['read_clears_mask'] == mask, 'RFDC_ADDRESS_PHASE_ORDER')
            need(type(row.get('monotonic_ns')) is int and row['monotonic_ns'] >= previous_ns
                 and type(row.get('utc_ns')) is int and row['utc_ns'] > 0, 'RFDC_RECORD_TIME')
            previous_ns = row['monotonic_ns']
        intent, reply, outcome = records
        need(intent.get('command') == f'readReg 0x{address:08X}  \n'
             and intent.get('first_observed_read_in_phase') is True
             and intent.get('prior_reader_unknown') is True, 'RFDC_FIRST_READ_INTENT')
        need(type(reply.get('wire_bytes')) is int and reply['wire_bytes'] == 4 and
             type(reply.get('copied_bytes')) is int and reply['copied_bytes'] == 4
             and type(reply.get('errno')) is int and reply['errno'] == 0
             and reply.get('source_matches') is True and reply.get('truncated') is False
             and reply.get('source_ip') == '192.168.5.128' and reply.get('source_port') == 10000,
             'RFDC_RAW_REPLY_TRANSPORT')
        raw_hex = reply.get('raw_bytes_hex')
        need(isinstance(raw_hex, str) and re.fullmatch(r'[0-9a-f]{8}', raw_hex), 'RFDC_RAW_REPLY_BYTES')
        word = int.from_bytes(bytes.fromhex(raw_hex), 'little')
        need(outcome.get('status') == 'COMPLETE' and outcome.get('raw_32bit') == f'0x{word:08X}'
             and type(outcome.get('retry_count')) is int and outcome['retry_count'] == 0,
             'RFDC_FIRST_READ_OUTCOME')
        if index % 13 in (10, 11):
            need(not word & 4 and outcome.get('over_voltage') is False, 'RFDC_OVERVOLTAGE_STOP')
            for key, bit in (('overrange', 3), ('datapath_overflow', 14), ('fifo_overflow', 15)):
                need(outcome.get(key) is bool(word & (1 << bit)), 'RFDC_DECODED_BITS')
        if index % 13 in (0, 1):
            code = word & 31
            need(code <= 27 and type(outcome.get('dsa_programmed_code')) is int and outcome['dsa_programmed_code'] == code
                 and outcome.get('dsa_code_valid') is True
                 and outcome.get('dsa_disable_rts') is bool(word & 32)
                 and outcome.get('dsa_effective_override') == 'NOT_PROVIDED', 'RFDC_DSA_DECODE')


def rfdc_status_gate(capture, expected_run_id=None, expected_session_id=None):
    """RFDC evidence is mandatory, before ordinary CRC/timeout continuation."""
    capture = Path(capture)
    if (capture / 'E1_STOP.json').exists():
        return False, 'RFDC_STOP_LATCHED'
    summary_path = capture / 'E1_STATUS_SUMMARY.json'
    raw_path = capture / 'E1_RFDC_FIRST_READ.jsonl'
    try:
        s = load(summary_path)
        need(not summary_path.is_symlink() and not raw_path.is_symlink(), 'RFDC_SYMLINK')
        need(Path(s.get('raw_receipt_path', '')).resolve() == raw_path.resolve(), 'RFDC_RAW_RECEIPT_PATH')
        rows = [json.loads(line) for line in raw_path.read_text().splitlines() if line.strip()]
        validate_status_rows(s, rows, expected_run_id, expected_session_id)
        return True, 'RFDC_BASELINE_AND_POST_COMPLETE'
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return False, 'RFDC_EVIDENCE_MISSING_OR_INVALID: ' + str(exc)


def batch_can_continue(result, expected_batch):
    if result.get('batch_id') != expected_batch or result.get('error') is not None:
        return False, 'BATCH_IDENTITY_OR_ERROR'
    if result.get('status') not in ('FULL_FILE_SHA_PASS_ONCE', 'BATCH_COMPLETED_WITH_FAILURES'):
        return False, 'BATCH_STOP_STATUS'
    rows = result.get('chunks', [])
    if result.get('planned_chunks') != 3 or result.get('attempted_chunks') != 3 or \
            result.get('not_started') != [] or [r.get('wire_index') for r in rows] != [0, 1, 2]:
        return False, 'INCOMPLETE_THREE_CHUNK_BATCH'
    for row in rows:
        if row.get('continue_next') is not True or row.get('e1_status_gate', {}).get('ok') is not True:
            return False, 'CHUNK_CONTROL_OR_RFDC_STOP'
        try:
            raw = load(checked(row['result']))
            expected = expected_batch + '_C' + str(row['wire_index'])
            if raw.get('run_id') != expected:
                return False, 'CHUNK_RESULT_IDENTITY'
            need(raw.get('eligible_for_live_result') is True and raw.get('offline') is False,
                 'CHUNK_NOT_LIVE_EVIDENCE')
            need(all(raw.get('control', {}).get(k) is True for k in
                 ('barrier_ok', 'cleanup_ok', 'trigger_tx_ok', 'trigger_rx_ok')), 'CHUNK_CONTROL_FAILURE')
            usage = row.get('usage', {})
            need(not usage.get('observation_errors') and all(usage.get(k) == v for k, v in
                 dict(processes=1, tx_reservations=2, triggerTX=2, triggerRX=1).items()), 'CHUNK_USAGE')
            need(raw.get('classification') == 'RX72_CAPTURE_CONTRACT_PASS' or
                 (raw.get('classification') == 'TRANSPORT_FAIL' and raw.get('reason') in
                  ('timeout_no_data', 'timeout_partial')), 'CHUNK_UNEXPECTED_TRANSPORT')
            for name, filename in (('summary', 'E1_STATUS_SUMMARY.json'), ('raw', 'E1_RFDC_FIRST_READ.jsonl')):
                p = checked(row['e1_status_gate'][name])
                need(p.resolve() == Path(row['result']['path']).parent / filename, 'RFDC_RECEIPT_LOCATION')
            ok, reason = status_gate(Path(row['result']['path']).parent, expected, raw.get('session_id'))
            if not ok:
                return False, reason
        except (KeyError, OSError, ValueError, TypeError):
            return False, 'CHUNK_EVIDENCE_MISSING_OR_INVALID'
    return True, 'ALL_THREE_ATTEMPTS_SAFE_TO_CONTINUE'


RESULT_CLASSES = ('TIMEOUT_NO_DATA', 'TIMEOUT_PARTIAL', 'CRC_FAIL', 'TARGET_IDENTITY_FAIL',
                  'PASS', 'DECODE_NOT_EVALUATED', 'CONTROL_OR_EVIDENCE_STOP', 'NOT_STARTED')


def classify_batch(result):
    """Post-receipt reporting only; never substitutes classification for stop gates."""
    acquisition = {r.get('wire_index'): r for r in result.get('chunks', [])}
    decoded = {r.get('wire_index'): r for r in (result.get('decode') or {}).get('chunks', [])}
    counts = dict.fromkeys(RESULT_CLASSES, 0)
    rows = []
    for index in (0, 1, 2):
        raw, d = acquisition.get(index), decoded.get(index)
        if raw is None:
            category = 'NOT_STARTED'
        elif raw.get('continue_next') is not True or raw.get('e1_status_gate', {}).get('ok') is not True:
            category = 'CONTROL_OR_EVIDENCE_STOP'
        elif raw.get('classification') == 'TRANSPORT_FAIL' and raw.get('reason') in ('timeout_no_data', 'timeout_partial'):
            category = raw['reason'].upper()
        elif raw.get('classification') != 'RX72_CAPTURE_CONTRACT_PASS':
            category = 'CONTROL_OR_EVIDENCE_STOP'
        elif d is None:
            category = 'DECODE_NOT_EVALUATED'
        elif d.get('tb_crc_pass') is not True or d.get('cb_crc_errors') != [0, 0, 0]:
            category = 'CRC_FAIL'
        elif d.get('target_identity_pass') is not True:
            category = 'TARGET_IDENTITY_FAIL'
        else:
            category = 'PASS'
        counts[category] += 1
        rows.append(dict(wire_index=index, classification=category))
    return dict(counts=counts, chunks=rows, all_three_received_identity_pass=counts['PASS'] == 3)


def ensure_previous(root, slot):
    root = Path(root)
    c = campaign(root / 'CAMPAIGN.json')
    need(type(slot) is int and 0 <= slot < 2, 'SLOT')
    assert_no_stop(root, c)
    for n in range(slot):
        need(claim_path(root, n).is_file() and finish_path(root, n).is_file(),
             'PREVIOUS_SLOT_INCOMPLETE_NO_RETRY')
        receipt = load(finish_path(root, n))
        need(receipt.get('continue_next') is True and receipt.get('slot') == n,
             'PREVIOUS_SLOT_STOP')
        result = load(checked(receipt['batch_result']))
        ok, reason = batch_can_continue(result, c['slots'][n]['batch_id'])
        need(ok, 'PREVIOUS_' + reason)
    # A future consumed slot is evidence of invalid schedule or an interrupted run.
    need(not any(claim_path(root, n).exists() for n in range(slot, 2)),
         'SLOT_ALREADY_CONSUMED_NO_RETRY')
    return c['slots'][slot]


def validate_authority(a, session=None):
    validate_physical(a.get('physical_setup'), a.get('e1_setup'))
    need(a.get('e1_physical_setup_confirmed') is True, 'SETUP_FLAG')
    need(valid_session(a.get('session_id')), 'CURRENT_BOOT_SESSION_REQUIRED')
    cp = checked(a.get('e1_campaign'))
    c = campaign(cp)
    claim = load(checked(a.get('e1_slot_claim')))
    n = claim.get('slot')
    need(type(n) is int and 0 <= n < 2, 'SLOT')
    slot = c['slots'][n]
    need(a.get('e1_slot') == n and a.get('batch_id') == slot['batch_id']
         and a['e1_setup']['phase'] == slot['phase'] and a.get('package') == c['package']
         and claim.get('batch_id') == slot['batch_id']
         and claim.get('consumed_before_board_access') is True
         and claim.get('campaign') == a['e1_campaign']
         and claim.get('e1_setup') == a['e1_setup']
         and claim.get('session_id') == a.get('session_id'), 'SLOT_AUTHORITY')
    need(Path(a['e1_slot_claim']['path']).resolve() == claim_path(cp.parent, n), 'SLOT_CLAIM_LOCATION')
    session_record = load(cp.parent / 'SESSION.json')
    need(session_record.get('session_id') == a.get('session_id') and session_record.get('boot') == 'e81',
         'BOOT_SESSION_CHANGED')
    assert_no_stop(cp.parent, c)
    need(not any(claim_path(cp.parent, i).exists() for i in range(n + 1, 2)), 'FUTURE_SLOT_ALREADY_CLAIMED')
    for prior in range(n):
        receipt = load(finish_path(cp.parent, prior))
        need(claim_path(cp.parent, prior).is_file() and receipt.get('slot') == prior
             and receipt.get('continue_next') is True, 'PRIOR_SLOT_NOT_COMPLETE')
        ok, reason = batch_can_continue(load(checked(receipt['batch_result'])), c['slots'][prior]['batch_id'])
        need(ok, 'PRIOR_SLOT_' + reason)
    if session is not None:
        for key in ('physical_setup', 'e1_setup', 'e1_campaign', 'e1_slot_claim', 'e1_slot'):
            need(session.get(key) == a.get(key), 'SESSION_' + key.upper())
        need(session.get('e1_physical_setup_confirmed') is True, 'SESSION_SETUP_FLAG')
    return slot


def find_stop(root, c=None):
    root=Path(root); c=c or load(root/'CAMPAIGN.json')
    paths=[root/'STOP.json',root/'P3_STOP.json']
    live=Path('/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001')
    for slot in c['slots']:
        for i in (0,1,2):
            capture=live/(slot['batch_id']+'_C'+str(i))
            paths.extend([capture/'P3_STOP.json',capture/'E1_STOP.json'])
    return next((p for p in paths if p.exists() or p.is_symlink()),None)


def assert_no_stop(root,c=None):
    found=find_stop(root,c)
    need(found is None,'CAMPAIGN_STOP_LATCHED: '+str(found))


def p3_status_gate(capture):
    p=Path(capture)
    if (p/'P3_STOP.json').exists():
        return False,'P3_STOP: '+str(load(p/'P3_STOP.json').get('reason','UNKNOWN'))
    try:
        dispatch=load(p/'P3_ADAPTER_DISPATCH.json')
        import entry_binding
        ident=entry_binding.identity()
        need(dispatch['adapter']=='p3_application::Hardware' and
             dispatch['runner_sha256']==ident['binary']['sha256'] and
             dispatch['sealed_object_sha256']==ident['adapter_object']['sha256'],'ADAPTER_DISPATCH')
        files=sorted(p.glob('p3_status_*.json'),key=lambda x:int(x.stem.rsplit('_',1)[1]))
        rows=[load(x) for x in files]
        need([int(x['ordinal']) for x in rows]==list(range(len(rows))) and rows,'P3_STATUS_ORDER')
        last_time=-1;seen=[]
        for row in rows:
            raw=int(row['raw']);time=int(row['monotonic_ns'])
            need(raw>>24==0xD3 and not raw&0x00fc0000 and time>=last_time,'P3_FAULT_OR_READBACK')
            last_time=time
            key=(row['phase'],raw)
            if key==('DISARMED_ZERO_BASELINE',0xD3000000) and not seen:seen.append('disarmed')
            elif key==('ARMED_ZERO_BASELINE',0xD3010000) and seen==['disarmed']:seen.append('armed')
            elif key==('PRIMING_OUTPUT_COMPLETE_BEFORE_RX_ENABLE',0xD3011111) and seen==['disarmed','armed']:seen.append('priming')
            elif row['phase'] in ('POST_RECEIVE_OUTPUT_COMPLETE','POST_RECEIVE_EXCEPTION_OUTPUT_COMPLETE') and raw==0xD3012222 and seen==['disarmed','armed','priming']:seen.append('measured')
        need(seen==['disarmed','armed','priming','measured'],'P3_COMPLETE_RECEIPTS_REQUIRED')
        return True,'P3_DISARM_ARM_PRIMING_MEASURED_COMPLETE'
    except (OSError,ValueError,KeyError,TypeError) as exc:return False,'P3_EVIDENCE_STOP: '+str(exc)


def status_gate(capture, expected_run_id=None, expected_session_id=None):
    import entry_binding
    if entry_binding.VERSION=='p3':
        ok,reason=p3_status_gate(capture)
        if not ok:return ok,reason
    return rfdc_status_gate(capture,expected_run_id,expected_session_id)
