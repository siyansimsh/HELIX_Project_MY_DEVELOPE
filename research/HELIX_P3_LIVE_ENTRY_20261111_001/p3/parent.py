#!/usr/bin/env python3
"""Reusable plan-derived two-chunk 16QAM / 10 dB batch runner. Preparation is file-only.

execute-live requires a new explicit authorization; this task creates only an
inactive template. Acquisition, transport classification, decoder DSP, media
assembly and diagnostics remain in their existing bounded implementations.
"""
import argparse
from contextlib import contextmanager
import datetime
import fcntl
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import traceback
from unittest.mock import patch

from helix_host.common import REPO, checked, descriptor, load, new_root, put, require, seal, sealed, sha
from helix_host import persistent_decode as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from observation_gate import evaluate as evaluate_time_observation
from resource_lease import parent_lock
_capture_owner_lock = None
from helix_host.profiles import validate_plan
PROFILE_ID = 'exact4900_bwlow'

sys.path.insert(0, str(REPO / 'research/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/candidate'))
from live_worker import LiveWorker, validate_adapter
import mp4_live_postprocess as saved_live

TASK = 'HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001'
TASK_ROOT = REPO / 'research' / TASK
LIVE = REPO / 'results/operator_campaigns' / TASK
LOCK = REPO / 'research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_A01_RX73_REUSABLE_ENTRY_AND_SINGLE_RECHECK_001/A01_BOARD_EXCLUSIVE.lock'
FLAGS = ('boot_identity_confirmed', 'e1_physical_setup_confirmed', 'board_exclusive', 'dedicated_network_ready', 'uart_ready')


def budget_for(total):
    require(type(total) is int and total == 3, 'E1_FIXED_THREE_CHUNK_BATCH', total)
    return dict(acquisition_processes=total, persistent_matlab_processes=1,
        tx_reservations=2*total, triggerTX=2*total, triggerRX=total, retries=0)


def valid_batch_id(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,58}', value) is not None


def current_deadline(authority):
    value=authority['expires_utc']
    require(isinstance(value,str) and bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',value)),
            'AUTHORIZATION_DEADLINE_FORMAT','use UTC YYYY-MM-DDTHH:MM:SSZ')
    deadline=datetime.datetime.strptime(value,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)
    require(deadline>datetime.datetime.now(datetime.timezone.utc),'AUTHORIZATION_EXPIRED',value)
    return deadline


def continuation_authorization(path, expected, claim_path, expected_batch_id, expected_budget):
    require(descriptor(path)==expected,'AUTHORIZATION_CHANGED',path)
    a=load(path);claim=load(claim_path)
    require(a.get('live_execution_authorized') is True and claim['authorization_sha256']==expected['sha256'] and
            valid_batch_id(expected_batch_id) and claim['batch_id']==a['batch_id']==expected_batch_id and a['budget']==expected_budget,
            'AUTHORIZATION_CONTINUATION',path)
    current_deadline(a)
    import e1_policy
    e1_policy.validate_authority(a)


def binding_valid(path):
    binding_path = Path(path).resolve()
    binding = load(binding_path)
    builder_path = Path(binding['builder']['path']).resolve()
    require(builder_path.is_file() and sha(builder_path) == binding['builder']['sha256'],
            'BINDING_BUILDER_IDENTITY', builder_path)
    spec = importlib.util.spec_from_file_location('helix16_candidate_builder_' + binding['builder']['sha256'][:12], builder_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate_binding(binding_path)


def capture_modules(binding_path):
    # Resolve the acquisition validator through the sealed builder identity.
    # The existing transport/classifier implementation remains unchanged.
    binding = binding_valid(binding_path)
    builder = pd.verify_descriptor(binding['builder'])
    spec = importlib.util.spec_from_file_location('helix_two_chunk_capture_builder', builder)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.load_capture_modules(binding_path)


def prepare(binding_path, adapter_identity, output, batch_id):
    require(valid_batch_id(batch_id), 'BATCH_ID', 'use 1-58 ASCII letters, digits, underscore or hyphen')
    binding_path, adapter_identity = Path(binding_path).resolve(), Path(adapter_identity).resolve()
    binding = binding_valid(binding_path)
    require(binding.get('time_observer', {}).get('contract') == 'HELIX_LOW_TIME_OBSERVER_SUCCESSOR_V1',
            'TIME_OBSERVER_BINDING_REQUIRED', binding_path)
    validate_adapter(descriptor(adapter_identity))
    plan_path = pd.verify_descriptor(binding['application_plan'])
    plan = validate_plan(plan_path)
    require(plan['requested']['profile'] == PROFILE_ID and 1 <= plan['application']['total_chunks'] <= 256 and
            plan['application']['size_bytes'] > 0, 'FINITE_FIXTURE', plan_path)
    order = list(range(plan['application']['total_chunks']))
    budget = budget_for(len(order))
    root = new_root(output, 'live_proposal')
    source_pins = [descriptor(Path(__file__).resolve()), descriptor(TASK_ROOT/'candidate/live_worker.py'),
                   descriptor(TASK_ROOT/'candidate/mp4_live_postprocess.py'),
                   descriptor(REPO / 'scripts/helix_host/mp4_postprocess.py'),
                   descriptor(REPO / 'scripts/helix_host/application.py'), descriptor(REPO / 'scripts/helix_p0_protocol.py'),
                   descriptor(Path(__file__).with_name('observation_gate.py')), descriptor(Path(__file__).with_name('resource_lease.py'))]
    chunks = []
    for row in sorted(binding['children'], key=lambda x:x['wire_index']):
        i = row['wire_index']
        chunks.append(dict(wire_index=i, attempt_id=f'{batch_id}_C{i}', plan=row['plan'], identity=row['identity'],
            capture_root=str(LIVE / f'{batch_id}_C{i}'),
            waveform=descriptor(checked(plan_path.parent, plan['application']['waveforms'][i])),
            reference=descriptor(checked(plan_path.parent, plan['application']['tbs'][i]))))
    proposal = dict(contract='HELIX_QPSK_BOUNDED_LIVE_PROPOSAL_V1', task_id=TASK, batch_id=batch_id,
        application_plan=descriptor(plan_path), profile_contract=descriptor(checked(Path(plan_path).parent, plan['resolved']['artifacts']['phy_contract.json'])),
        acquisition_binding=descriptor(binding_path), worker_adapter=descriptor(adapter_identity),
        output_root=str(LIVE / batch_id), chunks=chunks, order=order, budget=budget,
        boot_sha256=load(chunks[0]['plan']['path'])['boot_sha256'], source_pins=source_pins,
        execution_authorized=False, status='PREPARED_AWAITING_NEW_AUTHORIZATION',
        timing_live_status='BW_LOW_TIMING_LIVE_UNVERIFIED')
    put(root / 'PROPOSAL.json', proposal); seal(root / 'PROPOSAL.json')
    template = dict(contract='HELIX_QPSK_BOUNDED_LIVE_AUTHORIZATION_V1', task_id=TASK, batch_id=batch_id,
        proposal=descriptor(root / 'PROPOSAL.json'), budget=budget, output_root=proposal['output_root'],
        live_execution_authorized=False, session_id='PENDING_NEW_SESSION_ATTESTATION', operator='PENDING',
        expires_utc='PENDING', uart_log='PENDING_EXISTING_UART_LOG', boot_sha256=proposal['boot_sha256'],
        **{flag:False for flag in FLAGS})
    put(root / 'AUTHORIZATION_INACTIVE.json', template)
    # Rebind the existing sealed candidate to this proposal; no build or live authority.
    validate_proposal(root / 'PROPOSAL.json')
    put(root / 'OFFLINE_READINESS.json', dict(
        contract='HELIX_QPSK_LIVE_ADAPTER_OFFLINE_READINESS_V1', task_id=TASK,
        status='MP4_QPSK_BWLOW_LIVE_ADAPTER_READY', proposal=descriptor(root / 'PROPOSAL.json'),
        acquisition_binding=descriptor(binding_path),
        verification_scope='PROPOSAL_SOURCE_AND_BINDING_CHECK_ONLY_NO_NEW_PHY_QUALIFICATION',
        execution_authorized=False, live_execution_authorized=False,
        actual_rf_tx=0, board_commands=0, matlab_decode_jobs=0))
    seal(root / 'OFFLINE_READINESS.json')
    return root / 'PROPOSAL.json'


def validate_proposal(path):
    path = Path(path).resolve()
    p = sealed(path)
    require(p['contract'] == 'HELIX_QPSK_BOUNDED_LIVE_PROPOSAL_V1' and p['task_id'] == TASK and
            p['execution_authorized'] is False and valid_batch_id(p.get('batch_id')), 'PROPOSAL_CONTRACT', path)
    for d in p['source_pins'] + [p['application_plan'],p['profile_contract'],p['acquisition_binding'],p['worker_adapter']]:
        pd.verify_descriptor(d)
    binding = binding_valid(p['acquisition_binding']['path'])
    validate_adapter(p['worker_adapter'])
    plan = validate_plan(p['application_plan']['path'])
    order = list(range(plan['application']['total_chunks']))
    budget = budget_for(len(order))
    require(p['budget'] == budget and p['order'] == order and
            p['profile_contract'] == descriptor(checked(Path(p['application_plan']['path']).parent, plan['resolved']['artifacts']['phy_contract.json'])) and
            binding['application_plan'] == p['application_plan'] and binding['order'] == order and
            [c['wire_index'] for c in p['chunks']] == order and
            [c['wire_index'] for c in binding['children']] == order,
            'PROPOSAL_BINDING', path)
    require(p['output_root'] == str(LIVE / p['batch_id']), 'OUTPUT_ROOT', path)
    for ordinal,c in enumerate(p['chunks']):
        i = order[ordinal]
        child = binding['children'][ordinal]
        require(c['wire_index'] == i and c['attempt_id'] == f"{p['batch_id']}_C{i}" and
                c['capture_root'] == str(LIVE / c['attempt_id']) and c['plan'] == child['plan'] and c['identity'] == child['identity'] and
                c['waveform'] == descriptor(checked(Path(p['application_plan']['path']).parent,plan['application']['waveforms'][i])) and
                c['reference'] == descriptor(checked(Path(p['application_plan']['path']).parent,plan['application']['tbs'][i])), 'CHUNK_BINDING', i)
    return p, binding


def check_authorization(proposal_path, authorization_path):
    # Refuse inactive/missing authority before host/network preflight or any board process.
    p,b = validate_proposal(proposal_path)
    a = load(authorization_path)
    require(a.get('contract') == 'HELIX_QPSK_BOUNDED_LIVE_AUTHORIZATION_V1' and
            a.get('live_execution_authorized') is True and not any(a.get(k) for k in ('test_fixture','offline_fixture','mock_only')) and
            a.get('budget') == p['budget'], 'NEW_LIVE_AUTHORIZATION_REQUIRED', authorization_path)
    readiness = sealed(Path(proposal_path).resolve().parent / 'OFFLINE_READINESS.json')
    require(readiness['status'] == 'MP4_QPSK_BWLOW_LIVE_ADAPTER_READY' and
            readiness['proposal'] == descriptor(proposal_path), 'OFFLINE_READINESS', proposal_path)
    for k,v in dict(task_id=TASK,batch_id=p['batch_id'],proposal=descriptor(proposal_path),output_root=p['output_root'],boot_sha256=p['boot_sha256']).items():
        require(a.get(k) == v, 'AUTHORIZATION_BINDING', k)
    require(all(a.get(k) is True for k in FLAGS), 'SETUP_ATTESTATION', FLAGS)
    import e1_policy
    e1_policy.validate_authority(a)
    require(isinstance(a.get('session_id'),str) and len(a['session_id'])>=6 and 'PENDING' not in a['session_id'] and
            isinstance(a.get('operator'),str) and len(a['operator'])>=3 and 'PENDING' not in a['operator'], 'CURRENT_SESSION', authorization_path)
    require(Path(a.get('uart_log','')).is_file(), 'UART_LOG', a.get('uart_log'))
    current_deadline(a)
    require(not Path(str(authorization_path)+'.consumed').exists(), 'AUTHORIZATION_CONSUMED', authorization_path)
    for out in [p['output_root']] + [c['capture_root'] for c in p['chunks']]:
        require(not Path(out).exists(), 'REFUSE_OUTPUT_REUSE', out)
    return a,p,b


def child_module(binding):
    entry_path = pd.verify_descriptor(binding['child_entry'])
    sys.path.insert(0,str(entry_path.parent))
    spec = importlib.util.spec_from_file_location('helix16_child_entry',entry_path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def child_session(authority, proposal, binding, chunk, auth_path, claim, context):
    entry = Path(binding['child_entry']['path']); c = entry.parent; p = load(chunk['plan']['path'])
    return dict(task_id=p['task_id'],case_id=p['case_id'],run_id=chunk['attempt_id'],output_root=chunk['capture_root'],
        boot_sha256=p['boot_sha256'],session_id=authority['session_id'],plan_sha256=chunk['plan']['sha256'],budget=p['budget'],
        runner_sha256=binding['binary']['sha256'],wrapper_sha256=sha(entry),capture_launcher_sha256=sha(c/'live_capture.sh'),
        endpoint_parser_sha256=sha(c/'summarize_udp_endpoints.py'),run_command_sha256=sha(c.parent/'PENDING_LIVE_COMMAND.sh'),
        live_execution_authorized=True,fresh_boot_confirmed=False,uart_log=authority['uart_log'],
        batch_id=proposal['batch_id'],batch_claim_path=str(claim),batch_authorization_sha256=sha(auth_path),
        physical_setup=authority['physical_setup'],e1_setup=authority['e1_setup'],
        e1_campaign=authority['e1_campaign'],e1_slot_claim=authority['e1_slot_claim'],e1_slot=authority['e1_slot'],
        run_context=descriptor(context),acquisition_binding=proposal['acquisition_binding'],**{k:authority[k] for k in FLAGS})


def durable_claim(path, value):
    """Persist single-use accounting before any acquisition can start."""
    path=Path(path)
    pd.atomic_json(path,value)
    with path.open('rb') as stream:
        os.fsync(stream.fileno())
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)


def dispatch(chunks, acquire, consume):
    """The sole next-chunk gate: transport then fresh validation/DATA_READY."""
    completed = []
    for c in chunks:
        capture = acquire(c)
        row = consume(capture,c)
        ready = load(pd.verify_descriptor(row['data_ready']))
        receipt = load(pd.verify_descriptor(row['receipt']))
        require(ready['data_status']=='VALIDATED_DATA_READY' and ready['receipt']==row['receipt'] and
                receipt['status']=='DECODED_JOB_PASS' and receipt['cb_crc_errors']==[0]*3 and
                receipt['tb_crc_pass'] is True and receipt['application_identity']['chunk_index']==c['wire_index'] and
                receipt['decoded_tb']['sha256']==c['reference']['sha256'], 'CHUNK_STOP_GATE',c['wire_index'])
        # This gate runs only after the original transport/CRC/target gate.
        # It preserves those receipts and stops only the remaining acquisitions.
        evaluate_time_observation(capture, c, strict=True)
        completed.append(row)
    return completed


def execute(proposal_path, authorization_path, *, preflight_only=False):
    authorization_path=Path(authorization_path).resolve(); proposal_path=Path(proposal_path).resolve()
    authority,proposal,binding=check_authorization(proposal_path,authorization_path)
    entry=child_module(binding)
    entry.host_preflight()
    with parent_lock(LOCK, _capture_owner_lock) as lock:
        fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        # Recheck under the exclusive board lock, before consuming any namespace.
        authority,proposal,binding=check_authorization(proposal_path,authorization_path)
        if preflight_only:
            return dict(status='LIVE_PREFLIGHT_PASS_NO_BOARD_COMMANDS',actual_rf_tx=0)
        root=new_root(proposal['output_root'],'live_batch')
        authorization_identity=descriptor(authorization_path)
        claim=root/'BATCH_CLAIM.json'
        claim_data=dict(batch_id=proposal['batch_id'],authorization_sha256=sha(authorization_path),budget=proposal['budget'],
            proposal=descriptor(proposal_path),chunk_run_ids={str(c['wire_index']):c['attempt_id'] for c in proposal['chunks']},
            consumed_before_board_access=True)
        durable_claim(claim,claim_data)
        durable_claim(str(authorization_path)+'.consumed',claim_data)
        shutil.copyfile(authorization_path,root/'BATCH_AUTHORIZATION.json')
        context=root/'RUN_CONTEXT.json'
        put(context,dict(contract='HELIX_QPSK_LIVE_RUN_CONTEXT_V1',task_id=TASK,batch_id=proposal['batch_id'],
            application_plan=proposal['application_plan'],profile_contract=proposal['profile_contract'],
            acquisition_binding=proposal['acquisition_binding'],worker_adapter=proposal['worker_adapter'],
            batch_authorization=descriptor(root/'BATCH_AUTHORIZATION.json'),batch_claim=descriptor(claim),
            chunks=proposal['chunks'],execution_scope='LIVE_CAPTURE_CANDIDATE'))
        seal(context)
        worker=None; completed=[]; error=None; handoff=None; postprocess_result=None
        try:
            worker=LiveWorker(context,root/'worker')
            worker.start()
            def acquire(chunk):
                continuation_authorization(authorization_path,authorization_identity,claim,proposal['batch_id'],proposal['budget'])
                session=root/f"CHUNK_{chunk['wire_index']}_AUTHORIZATION.json"
                put(session,child_session(authority,proposal,binding,chunk,authorization_path,claim,context))
                cmd=[sys.executable,binding['child_entry']['path'],'execute-live','--plan',chunk['plan']['path'],
                     '--session',str(session),'--run-id',chunk['attempt_id'],'--output',chunk['capture_root'],
                     '--identity-receipt',chunk['identity']['path']]
                env=dict(os.environ,HELIX_MP4_LOCK_FD=str(lock.fileno()),PYTHONDONTWRITEBYTECODE='1')
                prefix=root/f"CHUNK_{chunk['wire_index']}_ACQUISITION"
                put(str(prefix)+'.command.json',dict(argv=cmd,run_context=descriptor(context)))
                with Path(str(prefix)+'.stdout').open('x') as stdout,Path(str(prefix)+'.stderr').open('x') as stderr:
                    process=subprocess.run(cmd,cwd=REPO,env=env,pass_fds=(lock.fileno(),),stdout=stdout,stderr=stderr)
                put(str(prefix)+'.exit.json',dict(exit_code=process.returncode))
                require(process.returncode==0,'ACQUISITION_STOP',chunk['wire_index'])
                return Path(chunk['capture_root'])
            with patch.object(saved_live, '_capture_modules', capture_modules):
                completed=dispatch(proposal['chunks'],acquire,worker.consume)
            worker.finish(True)
            handoff=root/'LIVE_POSTPROCESS_HANDOFF.json'
            names=dict(batch_context='BATCH_CONTEXT.json',config='WORKER_CONFIG.json',exit='WORKER_EXIT.json',process_exit='PROCESS_EXIT.json',data_ready='DATA_READY.json',batch_result='BATCH_RESULT.json')
            put(handoff,dict(contract='HELIX_QPSK_LIVE_MP4_HANDOFF_V1',batch_id=proposal['batch_id'],run_context=descriptor(context),
                application_plan=proposal['application_plan'],profile_contract=proposal['profile_contract'],worker_root=str(worker.root),
                chunks=worker.handoff_chunks,worker={k:descriptor(worker.root/v) for k,v in names.items()},source_kind='NEW_LIVE_CAPTURE',new_rf_tx=0))
            seal(handoff)
            with patch.object(saved_live, '_capture_modules', capture_modules):
                postprocess_result=saved_live.execute_saved_live(handoff,root/'postprocessed',root/'postprocess_receipts')
        except BaseException:
            error=traceback.format_exc()
            if worker is not None and not worker.closed:
                try: worker.finish(False,error)
                except BaseException: error+='\nWORKER_CLEANUP:\n'+traceback.format_exc()
            (root/'python_traceback.txt').write_text(error)
        finally:
            usage=[]
            for c in proposal['chunks']:
                path=Path(c['capture_root'])/'USAGE_RECEIPT.json'
                usage.append(dict(wire_index=c['wire_index'],receipt=descriptor(path) if path.is_file() else None,
                    state='SEE_CAPTURE_LEDGER' if Path(c['capture_root']).exists() else 'NOT_STARTED'))
            put(root/'BATCH_RESULT.json',dict(status='STOP_FAILED_NO_RETRY' if error else 'LIVE_THREE_CHUNK_QPSK_FILE_SHA_PASS_ONCE',
                error=error,run_context=descriptor(context),completed_jobs=len(worker.completed) if worker else 0,
                usage=usage,budget=proposal['budget'],worker_result=descriptor(worker.root/'BATCH_RESULT.json') if worker and (worker.root/'BATCH_RESULT.json').is_file() else None,
                handoff=descriptor(handoff) if handoff and handoff.is_file() else None,no_retry=True,manual_playback='NOT_RUN',
                selected_wire_indices=proposal['order'],
                selected_application_bytes=validate_plan(proposal['application_plan']['path'])['application']['size_bytes'],
                assembly=postprocess_result, analog_power_measurement='UNKNOWN_NOT_MEASURED'))
        require(error is None,'BATCH_STOP',error)
        return root


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['prepare','check','preflight-live','execute-live'])
    parser.add_argument('--proposal',type=Path); parser.add_argument('--authorization',type=Path)
    parser.add_argument('--binding',type=Path); parser.add_argument('--worker-adapter',type=Path)
    parser.add_argument('--output',type=Path); parser.add_argument('--batch-id')
    a=parser.parse_args()
    if a.mode=='prepare': result=prepare(a.binding,a.worker_adapter,a.output,a.batch_id)
    elif a.mode=='check': validate_proposal(a.proposal); result='PROPOSAL_HOST_CHECK_PASS_NO_AUTHORITY'
    else:
        require(a.authorization is not None,'NEW_LIVE_AUTHORIZATION_REQUIRED','--authorization required')
        result=execute(a.proposal,a.authorization,preflight_only=a.mode=='preflight-live')
    print(result)


if __name__=='__main__': main()
