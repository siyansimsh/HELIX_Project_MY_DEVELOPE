#!/usr/bin/env python3
"""One approved C0/C1/C2 acquisition batch; decode saved captures afterwards.

Reuse the sealed LOW binary, child validator and PCAP; ILA is explicitly disabled.
Timeout/content failure does not cancel later chunks. Control/cleanup failure
does. This changes Host orchestration, not PHY, waveform, or FPGA behavior.
"""
import argparse
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback
from unittest.mock import patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = Path('/home/lab609/HELIX_Project_My_Develope')
BASE = HERE
SUPPORT = REPO / 'research/HELIX_BW_COMPARISON_CRC_ROOTCAUSE_MP4_001/fingerprint_capture_prep_001/three_chunk_001'
sys.path[:0] = [str(REPO/'scripts'), str(BASE)]
from helix_host.common import descriptor, load, put, require, seal, sha, checked
from helix_host import analysis, archive, application, native_media
from helix_host.profiles import validate_plan
import fast_observer as mo
from resource_lease import capture_lease
from observation_gate import evaluate as time_evaluate
import e1_policy as e1

spec = importlib.util.spec_from_file_location('sealed_low_parent', BASE/'parent.py')
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)
BATCH = PROPOSAL = AUTH = None
RUN = None

def configure(root):
    global RUN, BATCH, PROPOSAL, AUTH
    RUN=Path(root).resolve()
    PROPOSAL=RUN/'proposal/PROPOSAL.json'
    AUTH=RUN/'AUTHORIZATION_APPROVED.json'
    BATCH=load(PROPOSAL)['batch_id']

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def check_policy(a):
    require(a['execution_coordinator']==descriptor(__file__), 'COORDINATOR_IDENTITY', __file__)
    for key in ('execution_policy','user_approval','physical_setup','package'):
        q.pd.verify_descriptor(a[key])
    e1.validate_authority(a)
    mo.validate_no_ila(a)
    from fast_cli import check_runtime
    check_runtime(Path(a['package']['path']).parent)
    policy=load(a['execution_policy']['path'])
    total=a['budget']['acquisition_processes']
    require(policy['coordinator']==descriptor(__file__) and policy['order']==list(range(total)) and
            policy['retry']==0, 'CURRENT_POLICY_IDENTITY', policy)

def continuation_ok(result, usage):
    ctl=result.get('control',{})
    if not result.get('eligible_for_live_result') or result.get('offline') is not False:
        return False, 'INVALID_LIVE_RESULT'
    if not all(ctl.get(k) is True for k in ('barrier_ok','cleanup_ok','trigger_tx_ok','trigger_rx_ok')):
        return False, 'CONTROL_OR_CLEANUP_FAILURE'
    expected=dict(processes=1,tx_reservations=2,triggerTX=2,triggerRX=1)
    if usage.get('observation_errors') or not all(usage.get(k)==v for k,v in expected.items()):
        return False, 'USAGE_OR_ACCOUNTING_FAILURE'
    if result.get('classification')=='RX72_CAPTURE_CONTRACT_PASS':
        return True, 'CAPTURE_PASS_DECODE_DEFERRED'
    if result.get('classification')=='TRANSPORT_FAIL' and result.get('reason') in ('timeout_no_data','timeout_partial'):
        return True, 'RECEIVE_TIMEOUT_SAVED_CONTINUE_NEXT_CHUNK_NO_RETRY'
    return False, 'UNEXPECTED_TRANSPORT_OR_HARNESS_FAILURE'

def run_sequence(chunks, attempt):
    rows=[]
    for chunk in chunks:
        row=attempt(chunk)
        rows.append(row)
        if not row['continue_next']:
            break
    return rows

def aggregate_decode(root, proposal, context, rows):
    """Only newly acquired transport-qualified bytes enter the canonical decoder."""
    full=[c for c in proposal['chunks'] if any(r['wire_index']==c['wire_index'] and
          r.get('classification')=='RX72_CAPTURE_CONTRACT_PASS' for r in rows)]
    if not full:
        return dict(status='NO_VALID_RAW_NO_DECODE',matlab_processes=0,chunks=[],assembly=None)
    evidence=[]
    with patch.object(q.saved_live, '_capture_modules', q.capture_modules):
        for c in full:
            evidence.append(q.saved_live.validate_capture(c['capture_root'],c,descriptor(context)))
    plan_path=Path(proposal['application_plan']['path'])
    plan=validate_plan(plan_path)
    d=root/'decoded_batch';d.mkdir()
    for name in ('raw','public','provenance'):(d/name).mkdir()
    shutil.copyfile(plan_path,d/'provenance/plan.json')
    public={}
    for name in ('public_phy.mat','ptrs.mat','phy_contract.json'):
        shutil.copyfile(checked(plan_path.parent,plan['resolved']['artifacts'][name]),d/'public'/name)
        public[name]=descriptor(d/'public'/name,d)
    inputs=[]
    for c,e in zip(full,evidence):
        target=d/'raw'/f"Packet_{c['wire_index']}.bin"
        shutil.copyfile(q.pd.verify_descriptor(e['raw']),target)
        inputs.append(dict(index=c['wire_index'],expected_chunk_index=c['wire_index'],
            attempt_id=c['attempt_id'],raw=descriptor(target,d)))
    m=dict(contract='HELIX_RUN_ARCHIVE_V1',schema_version=6,provenance_kind='NEW_LIVE_CAPTURE',
        dry_run=False,hardware_accessed=True,requested=plan['requested'],resolved=plan['resolved'],
        phy=plan['resolved']['phy'],rf=plan['resolved']['rf'],application=plan['application'],
        plan=descriptor(d/'provenance/plan.json',d),public=public,inputs=inputs,
        post_decode_references=[],transport_results=evidence,
        current_physical_setup=descriptor(RUN/'CURRENT_PHYSICAL_SETUP.json'),
        actual_tx_reservations=sum(r.get('usage',{}).get('tx_reservations',0) for r in rows),
        capture=dict(status='complete' if len(full)==len(proposal['chunks']) else 'partial',requested_packets=len(proposal['chunks']),
            received_packets=len(full),expected_rx_bytes_per_packet=97440,rx_bytes_per_packet=97440),
        execution=dict(mode='current_batch_saved_capture_canonical_decode',run_context=descriptor(context),
            new_rf_during_decode=0,reference_use='POST_DECODE_ONLY'))
    put(d/'manifest.json',m);seal(d/'manifest.json');archive.validate_run(d)
    print('All RF attempts finished. Canonical MATLAB batch decode starts.',flush=True)
    out=analysis.decode(d)
    s=load(out/'summary.json');chunks=[]
    for p in s['packets']:
        c=next(c for c in full if c['wire_index']==p['packet_index'])
        decoded=p.get('decoded_tb')
        actual_sha=sha(checked(out,decoded)) if decoded else None
        crc=p.get('crc_pass') is True and p.get('nr_tb_crc_pass') is True and p.get('code_block_crc_errors')==[0,0,0]
        target_match=actual_sha==c['reference']['sha256']
        chunks.append(dict(wire_index=c['wire_index'],cb_crc_errors=p.get('code_block_crc_errors'),
            tb_crc_pass=p.get('nr_tb_crc_pass'),decoded_tb_sha256=actual_sha,
            expected_tb_sha256=c['reference']['sha256'],target_identity_pass=target_match,
            status='PASS' if crc and target_match else 'CRC_OR_IDENTITY_FAIL'))
    assembled=None
    put(root/'CHUNK_DECODE_RESULTS.json',dict(chunks=chunks,summary=descriptor(out/'summary.json')))
    if len(chunks)==len(proposal['chunks']) and all(c['status']=='PASS' for c in chunks):
        with patch.object(application,'media_validate',native_media.validate):
            aroot=application.assemble(d,out)
        application.verify(d)
        assembled=descriptor(aroot/'FILE_RECEIPT.json')
    result=dict(status='FULL_FILE_SHA_PASS_ONCE' if assembled else 'INCOMPLETE_OR_CONTENT_FAIL',
        matlab_processes=1,persistent_workers=0,archive=descriptor(d/'manifest.json'),
        summary=descriptor(out/'summary.json'),chunks=chunks,assembly=assembled)
    put(root/'DECODE_RESULT.json',result)
    return result

def execute(preflight_only=False):
    authority,proposal,binding=q.check_authorization(PROPOSAL,AUTH)
    check_policy(authority)
    entry=q.child_module(binding)
    entry.host_preflight()
    with capture_lease(q,mo) as lock:
        authority,proposal,binding=q.check_authorization(PROPOSAL,AUTH)
        check_policy(authority)
        if preflight_only:
            print('HOST_PREFLIGHT_PASS_NO_BOARD_COMMANDS',flush=True);return
        root=Path(proposal['output_root']);root.mkdir(exist_ok=False)
        identity=descriptor(AUTH);claim=root/'BATCH_CLAIM.json'
        cd=dict(batch_id=proposal['batch_id'],authorization_sha256=identity['sha256'],
            budget=proposal['budget'],proposal=descriptor(PROPOSAL),
            chunk_run_ids={str(c['wire_index']):c['attempt_id'] for c in proposal['chunks']},
            consumed_before_board_access=True)
        q.durable_claim(claim,cd);q.durable_claim(str(AUTH)+'.consumed',cd)
        shutil.copyfile(AUTH,root/'BATCH_AUTHORIZATION.json')
        context=root/'RUN_CONTEXT.json'
        put(context,dict(contract='HELIX_QPSK_LIVE_RUN_CONTEXT_V1',task_id=q.TASK,batch_id=BATCH,
            application_plan=proposal['application_plan'],profile_contract=proposal['profile_contract'],
            acquisition_binding=proposal['acquisition_binding'],worker_adapter=proposal['worker_adapter'],
            batch_authorization=descriptor(root/'BATCH_AUTHORIZATION.json'),batch_claim=descriptor(claim),
            chunks=proposal['chunks'],execution_scope='LIVE_CAPTURE_CANDIDATE',
            execution_policy=authority['execution_policy']))
        seal(context)
        rows=[];error=None;decoded=None

        def current(auth_path,chunk):
            q.continuation_authorization(auth_path,identity,claim,BATCH,proposal['budget'])
            check_policy(load(auth_path))
            require(chunk in proposal['chunks'],'CHUNK_NOT_IN_PROPOSAL',chunk)

        def attempt(c):
            i=c['wire_index'];current(AUTH,c)
            observer=mo.ChunkObserver(root,AUTH,c,authority_validator=current)
            row=dict(wire_index=i,attempt_id=c['attempt_id'],continue_next=False,started_utc=now())
            launched=False
            chunk_start=time.monotonic_ns()
            print(f'C{i}: verified demo policy, ILA disabled',flush=True)
            try:
                observer.start()
                current(AUTH,c)
                session=root/f'CHUNK_{i}_AUTHORIZATION.json'
                put(session,q.child_session(authority,proposal,binding,c,AUTH,claim,context))
                cmd=[sys.executable,binding['child_entry']['path'],'execute-live','--plan',c['plan']['path'],
                     '--session',str(session),'--run-id',c['attempt_id'],'--output',c['capture_root'],
                     '--identity-receipt',c['identity']['path']]
                prefix=root/f'CHUNK_{i}_ACQUISITION'
                put(str(prefix)+'.command.json',dict(argv=cmd,run_context=descriptor(context)))
                env=dict(os.environ,HELIX_MP4_LOCK_FD=str(lock.fileno()),PYTHONDONTWRITEBYTECODE='1')
                print(f'C{i}: one priming + one measured acquisition starts',flush=True)
                launched=True
                with Path(str(prefix)+'.stdout').open('x') as stdout,Path(str(prefix)+'.stderr').open('x') as stderr:
                    process=subprocess.run(cmd,cwd=REPO,env=env,pass_fds=(lock.fileno(),),stdout=stdout,stderr=stderr)
                put(str(prefix)+'.exit.json',dict(exit_code=process.returncode))
                capture=Path(c['capture_root'])
                e1.assert_no_stop(Path(authority['e1_campaign']['path']).parent)
                result=load(capture/'RUN_RESULT.json');usage=load(capture/'USAGE_RECEIPT.json')
                context_module,_=q.capture_modules(proposal['acquisition_binding']['path'])
                context_module.validate_context(capture)
                require(usage==context_module.usage(capture),'USAGE_IDENTITY',capture)
                require(result.get('run_id')==c['attempt_id'] and result.get('session_id')==authority['session_id'],
                        'RESULT_IDENTITY',capture)
                row.update(classification=result['classification'],reason=result.get('reason'),
                    transport=result.get('transport'),control=result.get('control'),usage=usage,
                    result=descriptor(capture/'RUN_RESULT.json'),child_exit=process.returncode)
                row['continue_next'],row['continuation_reason']=continuation_ok(result,usage)
                status_ok,status_reason=e1.status_gate(capture,c['attempt_id'],authority['session_id'])
                row['e1_status_gate']=dict(ok=status_ok,reason=status_reason,
                    summary=descriptor(capture/'E1_STATUS_SUMMARY.json') if (capture/'E1_STATUS_SUMMARY.json').is_file() else None,
                    raw=descriptor(capture/'E1_RFDC_FIRST_READ.jsonl') if (capture/'E1_RFDC_FIRST_READ.jsonl').is_file() else None)
                if not status_ok:
                    row['continue_next']=False
                    row['continuation_reason']=status_reason
                print(f"C{i}: {result['classification']} {result.get('reason')}; saved receive result",flush=True)
            except BaseException:
                row['error']=traceback.format_exc()
                row['continue_next']=False
            finally:
                try:
                    observer.signal('CHUNK_DONE' if launched else 'CANCEL')
                    row['observation']=observer.finish()
                except BaseException:
                    row['observation_error']=traceback.format_exc()
                    row['observation']=observer.result
                    row['continue_next']=False
                    row['continuation_reason']='OBSERVER_EVIDENCE_FAILURE'
                    if observer.proc is not None and observer.proc.poll() is None:
                        row['continue_next']=False
                        row['continuation_reason']='ILA_PROCESS_REMAINS_ACTIVE'
                if launched and Path(c['capture_root']).is_dir():
                    try:row['host_time_observation']=time_evaluate(c['capture_root'],c,strict=False)
                    except Exception:row['time_observation_error']=traceback.format_exc()
                row['ended_utc']=now()
                row['elapsed_seconds']=(time.monotonic_ns()-chunk_start)/1e9
                put(root/f'CHUNK_{i}_RESULT.json',row)
            return row

        try:
            rows=run_sequence(proposal['chunks'],attempt)
            if len(rows)<len(proposal['chunks']) or any(not r['continue_next'] for r in rows):
                error='CONTROL_CLEANUP_OR_EVIDENCE_STOP_SEE_CHUNK_RESULT'
            decode_start=time.monotonic_ns()
            decoded=aggregate_decode(root,proposal,context,rows)
            decoded['host_decode_and_assemble_seconds']=(time.monotonic_ns()-decode_start)/1e9
        except BaseException:
            error=traceback.format_exc()
        finally:
            status='FULL_FILE_SHA_PASS_ONCE' if decoded and decoded.get('assembly') and not error else 'BATCH_COMPLETED_WITH_FAILURES'
            if error:status='STOPPED_CONTROL_CLEANUP_OR_TOOL_ERROR'
            result=dict(status=status,batch_id=BATCH,run_context=descriptor(context),
                execution_policy=authority['execution_policy'],planned_chunks=len(proposal['chunks']),attempted_chunks=len(rows),
                chunks=rows,not_started=[c['wire_index'] for c in proposal['chunks'] if not any(r['wire_index']==c['wire_index'] for r in rows)],
                decode=decoded,error=error,retries=0,manual_playback='NOT_RUN',ended_utc=now(),
                observer_mode='NO_ILA',ila_arms=0,ila_collects=0,
                acquisition_wall_seconds=sum(r.get('elapsed_seconds',0) for r in rows))
            put(root/'BATCH_RESULT.json',result)
            print(status,root,flush=True)
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['preflight','execute'])
    ap.add_argument('--run',type=Path,required=True)
    a=ap.parse_args();configure(a.run)
    result=execute(a.mode=='preflight')
    if a.mode=='execute' and result.get('status')!='FULL_FILE_SHA_PASS_ONCE':sys.exit(2)
