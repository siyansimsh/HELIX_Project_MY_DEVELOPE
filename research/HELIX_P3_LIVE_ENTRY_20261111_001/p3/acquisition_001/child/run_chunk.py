#!/usr/bin/env python3
"""Reusable MP4 RX8 entry; case contract stays pinned, each attempt is unique."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback

C = Path(__file__).resolve().parent
if str(C) not in sys.path:
    sys.path.insert(0, str(C))
import importlib.util
_context_path = Path(__file__).resolve().parent / 'mp4_context.py'
_context_spec = importlib.util.spec_from_file_location('helix16_context_'+hashlib.sha256(str(_context_path).encode()).hexdigest()[:12], _context_path)
context = importlib.util.module_from_spec(_context_spec)
_context_spec.loader.exec_module(context)

T = C.parent
REPO = Path('/home/lab609/HELIX_Project_My_Develope')
LOCAL_PINS = T/'RUNTIME_PINS.json'


def load(p):
    return json.loads(Path(p).read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def put(p, value):
    with Path(p).open('x') as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write('\n')


def valid_run_id(value):
    return bool(re.fullmatch(r'[A-Za-z0-9_-]{1,64}', value or ''))


def live_parent(plan):
    return Path(plan['output_root']).resolve().parent


def live_output(plan, run_id):
    if not valid_run_id(run_id):
        raise RuntimeError('invalid run ID; only letters, digits, underscore and hyphen are allowed')
    return live_parent(plan)/run_id


def ensure_unused_namespace(out):
    out = Path(out)
    if out.exists() or (out/'RUN_CLAIM.json').exists():
        raise RuntimeError('live output or single-use claim already exists; no hardware accessed')


def verify_pins():
    for pins_path in (LOCAL_PINS,):
        for p, expected in load(pins_path).items():
            if sha(p) != expected:
                raise RuntimeError('runtime pin mismatch: '+p)


def command(args, log, env=None, timeout=None):
    with Path(str(log)+'.command.json').open('x') as f:
        json.dump([str(x) for x in args], f)
    with Path(log).open('x') as f:
        try:
            rc = subprocess.run([str(x) for x in args], stdout=f, stderr=subprocess.STDOUT,
                                env=env, timeout=timeout, cwd=REPO, pass_fds=tuple([int(os.environ['HELIX_MP4_LOCK_FD'])]) if 'HELIX_MP4_LOCK_FD' in os.environ else ()).returncode
        except subprocess.TimeoutExpired:
            f.write('\nHOST_TOOL_TIMEOUT_NO_RETRY\n')
            rc = 124
    with Path(str(log)+'.exit_code').open('x') as f:
        f.write(str(rc)+'\n')
    return rc


def analyze(run, binding):
    # Accounting is independent of the classifier and survives any later error.
    if not (run/'USAGE_RECEIPT.json').exists():
        put(run/'USAGE_RECEIPT.json', context.usage(run))
    try:
        context.validate_context(run)
        args = [sys.executable, C/'classify_mp4.py', run, binding['case_id'], binding['raw_split_label']]
        rc = command(args, run/'observability/classifier.log')
        if not (run/'RUN_RESULT.json').exists():
            raise RuntimeError('classifier produced no result; see classifier.log; rc='+str(rc))
    except Exception as e:
        if not (run/'RUN_RESULT.json').exists():
            context.write_result(run, {'case_id':binding['case_id'],'run_id':binding.get('run_id'),
                'classification':getattr(e,'classification','HARNESS_EVIDENCE_ERROR' if isinstance(e, (OSError,ValueError)) else 'HARNESS_CLASSIFICATION_ERROR'),'reason':str(e),
                'traceback':traceback.format_exc(),'eligible_for_live_result':False,
                'evidence_kind':'SAVED_DATA_OFFLINE' if binding['offline'] else 'LIVE_TOOL_EXCEPTION',
                'safe_to_continue_pre_uart':False})
        rc = 42
    result = load(run/'RUN_RESULT.json')
    print(result['classification'], 'run_id='+str(binding.get('run_id')), 'evidence='+str(run), flush=True)
    return rc


def summarize_capture(run):
    obs = run/'observability'
    pcap = context.capture_path(run)
    observer = REPO/'research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/helix_rfdc_runtime_snapshot_3run_pilot_successor_001'
    context.finish_capture(run)
    for script, target, log, exit_name in [
        (observer/'summarize_pcap.py',obs/'helix_udp','pcap_summary','pcap_parser_exit_code.txt'),
        (C/'summarize_udp_endpoints.py',obs/'udp_endpoints.tsv','udp_endpoints','udp_endpoint_parser_exit_code.txt')]:
        rc = command([sys.executable,script,pcap,target],obs/(log+'.stdout'))
        (obs/(log+'.stderr')).touch(exist_ok=False)
        with (obs/exit_name).open('x') as f: f.write(str(rc)+'\n')
        if rc:
            raise context.ContextError('HARNESS_EVIDENCE_ERROR',log+' failed')


def checked_parent_descriptor(d):
    path = Path(d['path'])
    if not path.is_absolute() or path.is_symlink() or not path.is_file() or path.stat().st_size != d['size_bytes'] or sha(path) != d['sha256']:
        raise RuntimeError('PARENT_AUTH_DESCRIPTOR: '+str(path))
    return path


def validate_parent_authority(s, rc, p, run_id, out):
    import datetime
    auth_path = checked_parent_descriptor(rc['batch_authorization'])
    claim_path = checked_parent_descriptor(rc['batch_claim'])
    a, claim = load(auth_path), load(claim_path)
    policy_path = T.parent/'e1_policy.py'
    policy_spec = importlib.util.spec_from_file_location('isolated_e1_policy', policy_path)
    e1_policy = importlib.util.module_from_spec(policy_spec)
    policy_spec.loader.exec_module(e1_policy)
    e1_policy.validate_authority(a, s)
    total = p.get('total_chunks')
    if not isinstance(total, int) or total < 1 or total > 256:
        raise RuntimeError('PARENT_TOTAL_CHUNKS')
    expected_order = list(range(total))
    budget = dict(acquisition_processes=total,persistent_matlab_processes=1,tx_reservations=2*total,triggerTX=2*total,triggerRX=total,retries=0)
    if (a.get('contract') != 'HELIX_QPSK_BOUNDED_LIVE_AUTHORIZATION_V1' or
        a.get('live_execution_authorized') is not True or any(a.get(k) for k in ('test_fixture','offline_fixture','mock_only')) or
        a.get('task_id') != p['task_id'] or a.get('batch_id') != rc['batch_id'] or
        a.get('batch_id') != s['batch_id'] or a.get('budget') != budget):
        raise RuntimeError('PARENT_AUTH_INACTIVE_OR_CONTRACT')
    expiry = a.get('expires_utc', '')
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', expiry):
        raise RuntimeError('PARENT_AUTH_EXPIRY_FORMAT')
    try:
        deadline = datetime.datetime.strptime(expiry,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)
    except ValueError as error:
        raise RuntimeError('PARENT_AUTH_EXPIRY_FORMAT') from error
    if deadline <= datetime.datetime.now(datetime.timezone.utc):
        raise RuntimeError('PARENT_AUTH_EXPIRED')
    if (a.get('session_id') != s['session_id'] or len(s['session_id']) < 6 or 'PENDING' in s['session_id'] or
        a.get('boot_sha256') != p['boot_sha256'] or a.get('uart_log') != s['uart_log'] or
        not all(a.get(k) is True and s.get(k) is True for k in ('boot_identity_confirmed','e1_physical_setup_confirmed','board_exclusive','dedicated_network_ready','uart_ready'))):
        raise RuntimeError('PARENT_AUTH_SESSION_OR_SETUP')
    proposal_path = checked_parent_descriptor(a['proposal'])
    proposal = load(proposal_path)
    if (proposal.get('contract') != 'HELIX_QPSK_BOUNDED_LIVE_PROPOSAL_V1' or proposal.get('execution_authorized') is not False or
        proposal.get('task_id') != p['task_id'] or proposal.get('batch_id') != s['batch_id'] or
        proposal.get('application_plan') != p['application_plan'] or proposal.get('acquisition_binding') != s['acquisition_binding'] or
        proposal.get('profile_contract') != rc['profile_contract'] or proposal.get('chunks') != rc['chunks'] or
        proposal.get('budget') != budget or proposal.get('order') != expected_order or
        a.get('output_root') != proposal.get('output_root') or a['output_root'] != str(Path(p['output_root']).parent/s['batch_id']) or
        Path(s['run_context']['path']).resolve() != Path(a['output_root'])/'RUN_CONTEXT.json' or
        rc.get('execution_scope') != 'LIVE_CAPTURE_CANDIDATE'):
        raise RuntimeError('PARENT_PROPOSAL_BINDING')
    expected_runs = {str(c['wire_index']):c['attempt_id'] for c in rc['chunks']}
    if (len(rc['chunks']) != total or [c['wire_index'] for c in rc['chunks']] != expected_order or
        expected_runs != {str(i):s['batch_id']+'_C'+str(i) for i in expected_order} or
        claim.get('batch_id') != s['batch_id'] or claim.get('authorization_sha256') != rc['batch_authorization']['sha256'] or
        s['batch_authorization_sha256'] != rc['batch_authorization']['sha256'] or
        Path(s['batch_claim_path']).resolve() != claim_path.resolve() or claim.get('proposal') != a['proposal'] or
        claim.get('budget') != budget or claim.get('consumed_before_board_access') is not True or
        claim.get('chunk_run_ids') != expected_runs):
        raise RuntimeError('PARENT_CLAIM_BINDING')
    readiness_path = proposal_path.parent/'OFFLINE_READINESS.json'
    if Path(str(readiness_path)+'.sha256').read_text().strip() != sha(readiness_path):
        raise RuntimeError('PARENT_READINESS_IDENTITY')
    readiness = load(readiness_path)
    if readiness.get('status') != 'MP4_QPSK_BWLOW_LIVE_ADAPTER_READY' or readiness.get('proposal') != a['proposal']:
        raise RuntimeError('PARENT_READINESS_BINDING')


def session_check(path, plan_path, p, run_id, out):
    s = load(path)
    if s.get('live_execution_authorized') is not True or any(s.get(k) for k in ('test_fixture','offline_fixture','mock_only')):
        raise RuntimeError('LIVE_NOT_EXECUTED: explicit new authorization required')
    for key in ('run_context', 'acquisition_binding'):
        d = s.get(key, {})
        if not Path(d.get('path', '')).is_file() or sha(d['path']) != d.get('sha256'):
            raise RuntimeError('missing or changed new '+key)
    rc = load(s['run_context']['path'])
    bind = load(s['acquisition_binding']['path'])
    if (Path(s['acquisition_binding']['path']).resolve() != T/'BINDING.json' or
        Path(s['run_context']['path']+'.sha256').read_text().strip() != s['run_context']['sha256'] or
        rc.get('contract') != 'HELIX_QPSK_LIVE_RUN_CONTEXT_V1' or
        rc.get('task_id') != p['task_id'] or
        not isinstance(rc.get('batch_id'), str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,58}', rc['batch_id']) or
        rc['batch_id'] != s.get('batch_id') or
        rc.get('application_plan') != p['application_plan'] or
        rc.get('acquisition_binding') != s['acquisition_binding'] or
        bind.get('spec',{}).get('sha256') != sha(T/'RUNNER_SPEC.json')):
        raise RuntimeError('new acquisition/run context binding mismatch')
    validate_parent_authority(s, rc, p, run_id, out)
    chunks = [c for c in rc['chunks'] if c['wire_index'] == p['chunk_index']]
    if len(chunks)!=1 or chunks[0]['attempt_id']!=run_id or chunks[0]['capture_root']!=str(out) or chunks[0]['plan']['sha256']!=sha(plan_path):
        raise RuntimeError('new run context chunk mismatch')
    expected = {'task_id':p['task_id'],'case_id':p['case_id'],'run_id':run_id,
        'output_root':str(out),'boot_sha256':p['boot_sha256'],'plan_sha256':sha(plan_path),
        'runner_sha256':sha(T/'build/mp4_runner'),'budget':p['budget'],
        'wrapper_sha256':sha(C/'run_chunk.py'),
        'capture_launcher_sha256':sha(C/'live_capture.sh'),
        'endpoint_parser_sha256':sha(C/'summarize_udp_endpoints.py'),
        'run_command_sha256':sha(T/'PENDING_LIVE_COMMAND.sh'),
        'live_execution_authorized':True}
    if any(s.get(k)!=v for k,v in expected.items()):
        raise RuntimeError('run-specific MP4 authorization/identity/budget missing; no hardware accessed')
    if not all(s.get(k) is True for k in ('boot_identity_confirmed','e1_physical_setup_confirmed',
                                          'board_exclusive','dedicated_network_ready','uart_ready')):
        raise RuntimeError('operator setup/session fields incomplete')
    if not s.get('session_id') or 'PENDING' in s['session_id']:
        raise RuntimeError('current session is not attested')
    if not Path(s.get('uart_log','')).is_file():
        raise RuntimeError('current UART log path unavailable')
    claim = load(s['batch_claim_path'])
    context.require(claim['batch_id']==s['batch_id'] and claim['authorization_sha256']==s['batch_authorization_sha256'] and
                    claim['chunk_run_ids'][str(p['chunk_index'])]==run_id,'batch claim mismatch')
    return s


def validate_live_target(plan_path, session_path, run_id, output_arg=None):
    p = load(plan_path)
    if sha(plan_path) not in load(T/'RUNNER_SPEC.json')['chunk_plan_sha256'].values():
        raise RuntimeError('live plan is not the sealed canonical MP4 plan')
    expected = live_output(p, run_id)
    out = Path(output_arg).resolve() if output_arg else expected
    if out != expected:
        raise RuntimeError('live output must be the unique result path derived from run ID')
    s = session_check(session_path, plan_path, p, run_id, out)
    ensure_unused_namespace(out)
    return p, s, out


def lock_probe(lock_path):
    lock_path = Path(lock_path)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open('a+') as f:
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        return True


def host_preflight():
    """Read-only local gate; blocks before creating a live attempt or touching hardware."""
    def run(args):
        return subprocess.run(args, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, check=False)
    pid1=run(['ps','-p','1','-o','comm='])
    if pid1.returncode or pid1.stdout.strip()!='systemd':
        raise RuntimeError('LIVE_NOT_EXECUTED: native Ubuntu host required; pid1='+pid1.stdout.strip())
    carrier=Path('/sys/class/net/enp2s0/carrier')
    if not carrier.is_file() or carrier.read_text().strip()!='1':
        raise RuntimeError('LIVE_NOT_EXECUTED: enp2s0 link is down or unavailable')
    route=run(['ip','route','get','192.168.5.128'])
    if route.returncode or not re.search(r'\bdev enp2s0\b.*\bsrc 192\.168\.5\.1\b',route.stdout):
        raise RuntimeError('LIVE_NOT_EXECUTED: dedicated ZCU208 route unavailable: '+route.stdout.strip())
    sockets=run(['ss','-lunH'])
    if sockets.returncode:
        raise RuntimeError('LIVE_NOT_EXECUTED: UDP socket ownership cannot be inspected')
    if any(re.search(r':(?:10000|10001|10002)$',line.split()[-1]) for line in sockets.stdout.splitlines() if line.split()):
        raise RuntimeError('LIVE_NOT_EXECUTED: HELIX UDP receive port already bound')
    tcpdump=run(['pgrep','-u',str(os.getuid()),'-x','tcpdump'])
    if tcpdump.returncode==0:
        raise RuntimeError('LIVE_NOT_EXECUTED: another passive capture is already running')
    if not shutil.which('tcpdump'):
        raise RuntimeError('LIVE_NOT_EXECUTED: tcpdump unavailable')
    sudo=run(['sudo','-n','true'])
    if sudo.returncode:
        raise RuntimeError('LIVE_NOT_EXECUTED: passive PCAP privilege is not cached for this host session')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode', choices=['offline-layout',
        'preflight-live','execute-live','analyze','capture-path','record-capture','summarize-capture'])
    ap.add_argument('--plan', type=Path, default=T/'plans/CHUNK_0_PLAN.json')
    ap.add_argument('--run-id')
    ap.add_argument('--output', type=Path)
    ap.add_argument('--session', type=Path)
    ap.add_argument('--lock-file', type=Path)
    ap.add_argument('--identity-receipt',type=Path,default=None)
    ap.add_argument('--pcap-name',default='helix_all_udp.pcap')
    ap.add_argument('--capture-pid',type=int)
    a = ap.parse_args()
    verify_pins()
    p = load(a.plan)
    a.identity_receipt = a.identity_receipt or T/f"identities/CHUNK_{p['chunk_index']}_IDENTITY.json"
    run_id = a.run_id

    if a.mode == 'capture-path':
        print(context.capture_path(a.output));return 0
    if a.mode == 'record-capture':
        context.record_capture(a.output,a.capture_pid);return 0
    if a.mode == 'summarize-capture':
        summarize_capture(a.output.resolve());return 0

    if a.mode == 'analyze':
        if not a.output or (a.output/'RUN_RESULT.json').exists():
            raise RuntimeError('missing output or classification already exists; no overwrite')
        binding = load(a.output/'RUN_BINDING.json')
        return analyze(a.output.resolve(), binding)

    if a.mode == 'preflight-live':
        if not a.session or not valid_run_id(run_id):
            raise RuntimeError('preflight-live requires a new run ID and run-specific session')
        _, _, out = validate_live_target(a.plan, a.session, run_id, a.output)
        host_preflight()
        lock_path = a.lock_file or Path('/home/lab609/HELIX_Project_My_Develope/research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_A01_RX73_REUSABLE_ENTRY_AND_SINGLE_RECHECK_001/A01_BOARD_EXCLUSIVE.lock')
        if not lock_probe(lock_path):
            raise RuntimeError('board-wide lock is held; no hardware accessed')
        print('LIVE_PREFLIGHT_PASS_NO_BOARD_COMMANDS run_id='+run_id+' output='+str(out))
        return 0

    if a.mode == 'execute-live':
        if not a.session or not valid_run_id(run_id):
            raise RuntimeError('execute-live requires unique run ID and current session; no hardware accessed')
        p, s, run = validate_live_target(a.plan, a.session, run_id, a.output)
        host_preflight()
        run.parent.mkdir(parents=True, exist_ok=True)
        run.mkdir()  # exclusive, permanent run claim namespace; no overwrite or retry
        obs = run/'observability'
        obs.mkdir()
        binding = {'task_id':p['task_id'],'case_id':p['case_id'],'run_id':run_id,
            'output_root':str(run),'raw_split_label':p['rx_split'],'plan_path':str(a.plan.resolve()),
            'plan_sha256':sha(a.plan),'runner_sha256':sha(T/'build/mp4_runner'),
            'offline':False,'actual_board_commands':None,'actual_TX':None,
            'fixture_kind':None,'source':None,'eligible_for_live_result':False}
        binding['session_id']=s['session_id']
        context.bind_context(run,binding,a.identity_receipt,pcap_name=a.pcap_name)
        put(run/'RUN_BINDING.json', binding)
        shutil.copyfile(a.session, run/'SESSION_AUTHORIZATION.json')
        uart = Path(s['uart_log'])
        uart_start = uart.stat().st_size
        rc = command(['bash',C/'live_capture.sh',a.plan.resolve(),a.session.resolve(),run,
                      sha(T/'build/mp4_runner'),run_id], obs/'live_launcher.log')
        if uart.is_file():
            with uart.open('rb') as f:
                f.seek(uart_start)
                with (obs/'uart_during_attempt.log').open('xb') as saved:
                    saved.write(f.read())
            put(obs/'UART_EVIDENCE.json', {'source':str(uart),'start_byte':uart_start,
                'end_byte':uart.stat().st_size,'assessment':'PENDING_OPERATOR_OBSERVATION',
                'scope':'Existing UART log only; no board command or new UART receiver'})
        if rc:
            if not (run/'USAGE_RECEIPT.json').exists():
                put(run/'USAGE_RECEIPT.json',context.usage(run))
            if not (run/'RUN_RESULT.json').exists():
                context.write_result(run, {'case_id':p['case_id'],'run_id':run_id,
                    'classification':'HARNESS_FAIL','reason':'host capture/acquisition launcher returned '+str(rc),
                    'offline':False,'eligible_for_live_result':False,'actual_TX':'see runner budget receipt'})
            print('MP4_STOP_NO_RETRY: live launcher rc='+str(rc)+' evidence='+str(run),file=sys.stderr)
            return rc
        return analyze(run,binding)

    if not valid_run_id(run_id):
        raise RuntimeError('offline mode requires a safe run ID')
    offline = True
    if a.mode == 'offline-layout':
        run = (a.output or (T/'offline_checks/layouts'/run_id)).resolve()
        try:
            run.relative_to((T/'offline_checks').resolve())
        except ValueError:
            raise RuntimeError('offline layout output must remain inside task offline_checks')
    else:
        if not a.output:
            raise RuntimeError('offline replay requires an explicit output directory')
        run = a.output.resolve()
        if not (T/'offline_checks').resolve() in run.parents:
            raise RuntimeError('offline replay output must remain inside task offline_checks')
        if run == live_output(p,run_id):
            raise RuntimeError('offline mode cannot claim the live result path')
    run.parent.mkdir(parents=True, exist_ok=True)
    run.mkdir()
    obs = run/'observability'
    obs.mkdir()
    binding = {'task_id':p['task_id'],'case_id':p['case_id'],'run_id':run_id,
        'output_root':str(run),'raw_split_label':p['rx_split'],'plan_path':str(a.plan.resolve()),
        'plan_sha256':sha(a.plan),'runner_sha256':sha(T/'build/mp4_runner'),
        'offline':True,'actual_board_commands':0,'actual_TX':0,'fixture_kind':None,
        'source':None,'eligible_for_live_result':False}
    context.bind_context(run,binding,a.identity_receipt,pcap_name=a.pcap_name)
    put(run/'RUN_BINDING.json',binding)
    if a.mode == 'offline-layout':
        rc = command([T/'build/mp4_runner','--offline-layout',a.plan.resolve(),run,
                      run/'RUN_BINDING.json',run_id], obs/'config.log', timeout=30)
        if rc:
            raise RuntimeError('MP4 offline plan/acquisition configuration rejected; see config.log')
        print('OFFLINE_LAYOUT_PASS run_id='+run_id+' output='+str(run))
        return 0



if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as e:
        print('MP4_STOP_NO_RETRY:',e,'retain run ledger for acquisition usage',file=sys.stderr)
        raise SystemExit(42)
