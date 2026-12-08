"""Host-side evidence for the P3PDUA ILA session. No device or network I/O."""
import csv
import os
import re
import subprocess
import tempfile
from pathlib import Path

from ...storage import PROJECT, checked, descriptor, json_bytes, load, sha256

RESULTS = PROJECT / 'results'
BUILD = RESULTS / 'ila_diagnostic_host_001/native_release'
LTX = RESULTS / 'p3pduA_agc_fix_001/p3pdua.ltx'
LTX_SHA = '0648ec42653dd6fbde5bcd8b589f2685e7e3506552fda2bfd172c1808a30febe'
BOOT = 'af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb'
WAVE = RESULTS / 'p3_replay_test_003/inputs/frame101_Waveform_0.bin'
WAVE_SHA = '1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2'
SERIAL = '582512176741A'
CORES = {'u_ila_ofdm_input': 'DD8886AE9AB355ACBFAC2AFA1DE3C9DF',
         'u_ila_rx72_s02s03': 'B4C0FE667DFC58F39538D3022463CEEF'}
SCHEMA = 'P3_ILA_DIAGNOSTIC_RF_V1'
POSITIONS = {'rehearsal_wait': 0, 'rehearsal_full': 257, 's4_normal': 1024, 'long_narrow': 124000}
BASE = 'design_1_i/rx_blocks/OFDM_demod_TOP_v3_wr_0/U0/b1/'
NAMES = {'rst': 'u_ila_ofdm_input_S02_AXIS_ARESETN_1_1', 'valid': 'u_ila_ofdm_input_s00_axis_tvalid',
         'marker': 'u_ila_ofdm_input_s00_axis_tdata', 'busy': 'u_ila_ofdm_input_b0_state_reg_0',
         'count': BASE+'b0_countSym_reg', 'sym': BASE+'b0_countOFDMsyms_reg',
         'high': BASE+'b0_countOFDMsyms_reg[6]_0'}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def publish_once(path, value):
    """Expose one complete receipt; a racing invocation cannot replace it."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(json_bytes(value))
            f.flush()
            os.fsync(f.fileno())
            os.link(temp, path)
        finally:
            temp.unlink()
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def boot_gate(root, session):
    root = Path(root).resolve()
    require(root.parent.is_relative_to(RESULTS) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}', root.name),
            'diagnostic run must be a named directory inside this boot')
    gate_path = root.parent/'BOOT_GATE/BOOT_GATE.json'
    gate = load(gate_path)
    require(gate['verdict'] == 'PASS' and gate['image'] == 'P3PDUA' and gate['boot_sha256'] == BOOT
            and gate['session'] == session, 'ordinary boot_gate PASS on this P3PDUA BOOTSESSION required')
    stage = gate_path.parent/'S4'
    receipt = checked(gate['receipt'])
    require(receipt == stage/'p3_run/P3_SESSION_RECEIPT.json', 'boot_gate receipt location')
    cfg = stage/'P3_SESSION_CONFIG.json'
    claim = load(receipt.parent/'AUTHORIZATION_CLAIM.json')
    auth_file = checked(load(cfg)['authorization'])
    auth = load(auth_file)
    radio = load(receipt)
    require(radio['status']=='COMPLETE' and int(radio['completed_grids'])==16 and
            radio['rx_enabled_after']=='false' and not radio['cleanup_error'] and
            radio['run_id']==claim['run_id']==gate['run_id']==auth['run_id'] and
            radio['config_sha256']==sha256(cfg) and radio['boot_sha256_pinned']==BOOT,
            'ordinary boot gate S4 terminal')
    require(auth['schema'] == 'HELIX_P3_RF_AUTHORIZATION_V1' and auth['session_id'] == session
            and auth['boot_sha256'] == BOOT and claim['session_id'] == session
            and claim['config_sha256'] == sha256(cfg) and claim['authorization_sha256'] == sha256(auth_file)
            and checked(auth['card_readback']) == root.parent/'put_K1.json', 'ordinary boot gate binding')
    return descriptor(gate_path)


def private_server(port):
    require(1024 <= port <= 65535 and port != 3121, 'private loopback port required')
    lines = subprocess.check_output(['ss', '-H', '-ltnp', f'sport = :{port}'], text=True).splitlines()
    require(len(lines) == 1 and lines[0].split()[3] == f'127.0.0.1:{port}', 'private listener address')
    pids = re.findall(r'\bpid=(\d+)', lines[0])
    require(len(pids) == 1, 'private listener PID')
    proc = Path('/proc')/pids[0]
    require(proc.stat().st_uid == os.getuid() and (proc/'exe').resolve().name == 'hw_server',
            'listener must be this operator’s hw_server')
    return int(pids[0])


def arm_path(root, profile):
    return root/profile/'ILA_ARM.json'


def check_compares(probes, active):
    require(len(probes)==21 and all(NAMES[k] in probes for k in active), 'input core active probes')
    expected = {NAMES[k]: v for k,v in active.items()}
    for name, sample in probes.items():
        width = sample['width']
        require(sample['compare']==expected.get(name, f"eq{width}'b"+'x'*width), f'arm compare {name}')


def record_arm(root, session, profile, manager, target, server_pid, device, ltx_sha, in_uuid, out_uuid,
               arm_ms, state, position, depth, probe_fields, calibration=None):
    gate = boot_gate(root, session)
    match = re.fullmatch(r'127\.0\.0\.1:(\d+)/xilinx_tcf/Xilinx/'+SERIAL, target)
    require(match and int(server_pid) > 0 and device == 'xczu48dr_0' and ltx_sha == LTX_SHA
            and [in_uuid, out_uuid] == list(CORES.values()), 'ILA discovery/readback identity')
    require(int(position) == POSITIONS[profile] and int(depth) == 131072 and
            state == ('FULL' if profile == 'rehearsal_full' else 'WAITING FOR TRIGGER'), 'ILA arm state/position')
    require(len(probe_fields) == 3*21, 'input core probe count')
    probes = {name: {'width': int(width), 'compare': comp.lower()}
              for name, width, comp in zip(probe_fields[::3], probe_fields[1::3], probe_fields[2::3])}
    require(len(probes) == 21, 'duplicate probe')
    arm = dict(schema='P3_ILA_ARM_V1', profile=profile, run_id=root.name, session_id=session, boot_sha256=BOOT,
               boot_gate=gate, manager=manager, server_pid=int(server_pid), target=target, device=device,
               ltx_sha256=ltx_sha, core_uuids=CORES, armed_core='u_ila_ofdm_input', arm_unix_ms=int(arm_ms),
               status=state, position=int(position), depth=int(depth), window_count=1, trigger='AND',
               capture='ALWAYS', probes=probes)
    if profile == 'rehearsal_wait':
        active = {'valid': "eq1'b1"}
        arm['prearm_tvalid'] = check_prearm_tvalid(root)
    elif profile == 'rehearsal_full':
        active = {'valid': "eq1'b0"}
        arm['prearm_tvalid'] = check_e_prearm(root, session, manager)
    else:
        active = dict(rst="eq1'b1", marker="eq1'b1", valid="eq1'b1")
        arm['rehearsals'] = rehearsals(root, session, manager)
    if profile == 'long_narrow':
        busy, certificate = approved_mapping(root, session, calibration)
        active.update(busy=f"eq1'b{busy}", count="eq12'b010001000xxx", sym="eq6'b001101", high="eq1'b0")
        arm['calibration'] = certificate
    check_compares(probes, active)
    publish_once(arm_path(root, profile), arm)


def finish_wait(root):
    path = root/'rehearsal_wait/STATUS.tsv'
    with path.open() as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    times = [int(row['monotonic_ms']) for row in rows]
    require(len(times) >= 7 and times[-1]-times[0] >= 180000 and
            all(0 < b-a <= 30000 for a,b in zip(times,times[1:])) and
            all(r['status']=='WAITING FOR TRIGGER' for r in rows), 'A needs continuous WAIT >=180 s, gaps <=30 s')
    publish_once(path.parent/'WAIT.json', dict(status='PASS', arm=descriptor(path.parent/'ILA_ARM.json'),
                 observations=descriptor(path), samples=len(times), duration_ms=times[-1]-times[0],
                 max_gap_ms=max(b-a for a,b in zip(times,times[1:]))))


def samples(path):
    with path.open(newline='') as f:
        rows = csv.DictReader(f)
        radix = next(rows)
        require(radix['Sample in Buffer'].startswith('Radix') and radix['TRIGGER']=='UNSIGNED', 'ILA CSV radix')
        for i, row in enumerate(rows):
            require(int(row['Sample in Buffer'])==i==int(row['Sample in Window']), 'single capture sample order')
            yield i, row


def check_prearm_tvalid(root):
    path = root/'rehearsal_wait/PREARM.csv'
    count = 0
    for i, row in samples(path):
        value = row.get(NAMES['valid'])
        require(value == '0', f"A pre-arm tvalid at sample {i}: expected 0, got {value!r}")
        require(row['TRIGGER'] == ('1' if i == 0 else '0'), 'A pre-arm snapshot trigger position')
        count += 1
    require(count == 131072, f'A pre-arm snapshot depth: expected 131072, got {count}')
    return descriptor(path)


def check_e_prearm(root, session, manager):
    path = arm_path(root, 'rehearsal_wait')
    wait = load(path.with_name('WAIT.json'))
    require(wait['status'] == 'PASS' and checked(wait['arm'], root=path.parent) == path, 'complete A first')
    arm = load(path)
    require(arm['profile'] == 'rehearsal_wait' and arm['run_id'] == root.name and
            arm['session_id'] == session and arm['manager'] == manager, 'E needs A from this run and connection')
    trace = check_prearm_tvalid(root)
    require(arm.get('prearm_tvalid') == trace, 'E pre-arm snapshot differs from A')
    return trace


def normal_slot_mapping(waveform, position):
    """Match two accepted slot markers and the last eight valid beats of the first slot."""
    transitions = {}
    markers = []
    for i, row in samples(waveform):
        valid = int(row[NAMES['valid']], 16)
        if valid and int(row[NAMES['rst']], 16) and int(row[NAMES['marker']+'[0:0]'], 16):
            markers.append(i)
        rel = i-position
        if rel in (0, 1, 123776, 123777) or (valid and 123712 <= rel < 123776):
            transitions[rel] = (
                int(row[NAMES['busy']], 16), int(row[NAMES['count']+'[11:0]'], 16),
                int(row[NAMES['sym']+'[5:0]'], 16) + 64*int(row[NAMES['high']+'[0:0]'], 16))
    require(markers[:2] == [position, position+123776], 'two consecutive accepted slot markers needed')
    idle = transitions[0][0]
    busy = 1-idle
    require(idle in (0, 1) and all(transitions.get(k) == (idle, 0, 0) and
            transitions.get(k+1) == (busy, 1, 0) for k in (0, 123776)) and
            all(transitions.get(123712+8*i) == (busy, 1088+i, 13) for i in range(8)),
            'p6/p7/p8 mapping not confirmed')
    return busy, markers[:2]


def record_upload(root, profile, state, reason=None):
    path = arm_path(root, profile)
    arm = load(path)
    data = dict(status='NO_HIT' if state=='WAITING FOR TRIGGER' else 'INCOMPLETE',
                pre_upload_status=state, arm=descriptor(path))
    if reason is not None:
        data['reason'] = reason
    if state == 'FULL':
        csv_path = path.with_name('CAPTURE.csv')
        native = path.with_name('CAPTURE.ila')
        count = 0
        triggers = []
        for i, row in samples(csv_path):
            count += 1
            if int(row['TRIGGER']):
                triggers.append(i)
                if profile=='rehearsal_full':
                    require(row[NAMES['valid']] == '0', 'E trigger requires tvalid low')
        require(count == arm['depth'] and triggers == [arm['position']] and native.stat().st_size > 0,
                'capture depth/trigger position/native data')
        data.update(status='PASS', samples=count, trigger_position=triggers[0],
                    csv=descriptor(csv_path), native=descriptor(native))
    publish_once(path.with_name('UPLOAD.json'), data)


def rehearsals(root, session, manager):
    result = {}
    for profile, name, files in [('rehearsal_wait','WAIT.json',('observations',)),
                                 ('rehearsal_full','UPLOAD.json',('csv','native'))]:
        path = root/profile/name
        receipt = load(path)
        source = checked(receipt['arm'])
        arm = load(source)
        require(source == arm_path(root,profile) and arm['manager'] == manager and arm['session_id'] == session
                and arm['run_id']==root.name and arm['profile']==profile and arm['boot_sha256']==BOOT
                and receipt['status']=='PASS', 'A/E must pass on the same manager, boot and run')
        for key in files:
            checked(receipt[key], root=path.parent)
        if profile=='rehearsal_wait':
            require(receipt['duration_ms']>=180000 and receipt['max_gap_ms']<=30000 and receipt['samples']>=7,'A timing')
            if 'prearm_tvalid' in arm:
                require(checked(arm['prearm_tvalid'], root=path.parent) == path.parent/'PREARM.csv', 'A pre-arm capture location')
        else:
            require(receipt['pre_upload_status']=='FULL' and receipt['trigger_position']==257 and
                    receipt['samples']==131072 and arm['position']==257, 'E positive control')
        result[profile]=descriptor(path)
    return result


def ready_arm(root, session):
    gate = boot_gate(root, session)
    path = arm_path(root, 's4_normal')
    arm = load(path)
    require(arm['schema']=='P3_ILA_ARM_V1' and arm['profile']=='s4_normal' and arm['status']=='WAITING FOR TRIGGER'
            and arm['run_id']==root.name and arm['session_id']==session and arm['boot_gate']==gate
            and arm['boot_sha256']==BOOT and arm['ltx_sha256']==LTX_SHA and arm['core_uuids']==CORES
            and arm['depth']==131072 and arm['window_count']==1 and arm['trigger']=='AND' and arm['capture']=='ALWAYS'
            and arm['position']==1024 and arm['rehearsals']==rehearsals(root,session,arm['manager']), 'diagnostic S4 arm binding')
    check_compares(arm['probes'], dict(rst="eq1'b1", valid="eq1'b1", marker="eq1'b1"))
    return path


def calibrated_busy(root, session):
    record = load(root/'CALIBRATION.json')
    require(record['status']=='CONFIRMED' and record['session_id']==session and record['run_id']==root.name
            and record['busy'] in (0,1) and record['ltx_sha256']==LTX_SHA, 'confirmed mapping required')
    arm = ready_arm(root,session)
    for key, expected in [('arm', arm), ('upload', arm.with_name('UPLOAD.json')),
                          ('csv', arm.with_name('CAPTURE.csv')), ('s4', root/'S4/p3_run/P3_SESSION_RECEIPT.json'),
                          ('authorization', root/'RF_AUTH.json')]:
        require(checked(record[key], root=root)==expected, 'calibration evidence location')
    require(s4_terminal(root,session)['status']=='COMPLETE', 'calibration requires completed S4')
    busy, markers = normal_slot_mapping(arm.with_name('CAPTURE.csv'), POSITIONS['s4_normal'])
    require(record['busy']==busy and record['marker']==markers, 'calibration differs from measured capture')
    return record['busy']


def approved_mapping(root, session, certificate=None):
    path = (certificate or root/'CALIBRATION.json').resolve(strict=True)
    require(path.is_relative_to(RESULTS) and path.name=='CALIBRATION.json', 'expected a P3PDUA calibration receipt')
    source_session = session if path.parent==root else load(path)['session_id']
    # Recheck the source boot, input capture and measured transitions, including across lab sessions.
    busy = calibrated_busy(path.parent, source_session)
    return busy, descriptor(path)


def s4_terminal(root, session):
    arm = arm_path(root, 's4_normal')
    radio = root/'S4/p3_run/P3_SESSION_RECEIPT.json'
    cfg_path = root/'S4/P3_SESSION_CONFIG.json'
    cfg = load(cfg_path)
    auth_path = checked(cfg['authorization'])
    auth = load(auth_path)
    claim = load(radio.with_name('AUTHORIZATION_CLAIM.json'))
    r = load(radio)
    require(auth_path==root/'RF_AUTH.json' and auth['schema']==SCHEMA and auth['ila_arm_sha256']==sha256(arm)
            and auth['session_id']==session==claim['session_id'] and auth['run_id']==r['run_id']==claim['run_id']==root.name
            and cfg['session_id']==session and cfg['boot_sha256']==BOOT and cfg['ila_arm_path']==str(arm)
            and claim['authorization_sha256']==sha256(auth_path) and claim['config_sha256']==r['config_sha256']==sha256(cfg_path)
            and r['authorization_schema']==SCHEMA and r['boot_sha256_pinned']==BOOT and r['rx_enabled_after']=='false'
            and not r['cleanup_error'], 'diagnostic S4 terminal identity/cleanup')
    transmissions = int(r['trigger_tx_calls'])
    if transmissions:
        stats = r['stats']
        require(transmissions==1 and 'done32_before' in stats and 'done32_after' in stats and
                (int(stats['done32_after'])-int(stats['done32_before'])) % (1<<32)==16,
                'diagnostic TX completion unconfirmed; retain capture and terminal evidence')
    return r
