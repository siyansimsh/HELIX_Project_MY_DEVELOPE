"""Fail-closed broker for a separately reviewed acquisition executable.

No SDK import, socket receiver, radio construction or hardware preflight here.
Historical campaign binaries/approvals cannot become reusable live budgets.
"""
from __future__ import annotations
import datetime
import os
from pathlib import Path
import subprocess
from .common import *
from .profiles import validate_plan


def pinned_document(root, value):
    path=checked(root,value);return load(path)


def check_authorization(plan_path, approval_path):
    plan_path=Path(plan_path).resolve();p=validate_plan(plan_path)
    require(approval_path is not None,'LIVE_PREREQUISITES_UNMET','; '.join(p['resolved']['live_prerequisites']))
    path=Path(approval_path).resolve();a=load(path);base=path.parent
    require(a.get('contract')=='HELIX_OPERATOR_AUTHORIZATION_V1','LIVE_AUTHORIZATION_CONTRACT','new plan-bound operator authorization required; historical campaign formats are not accepted')
    require(a.get('plan_sha256')==sha(plan_path),'LIVE_PLAN_IDENTITY','approval must name this exact new plan')
    require(a.get('operator_intent')=='LIVE_RF_FOR_THIS_PLAN_ONLY' and bool(a.get('operator')),'LIVE_OPERATOR_AUTHORIZATION','explicit operator identity and plan-specific intent required')
    now=datetime.datetime.now(datetime.timezone.utc)
    expiry=datetime.datetime.fromisoformat(a['expires_utc'])
    require(expiry.tzinfo is not None and now<expiry,'LIVE_AUTHORIZATION_EXPIRED','no historical RF budget reuse')
    require(a.get('max_tx_reservations')==p['schedule']['planned_tx_reservations'],'LIVE_TX_BUDGET','approval/plan mismatch')
    # Only the audited 1+1 recipe is currently eligible for a reviewed binding.
    require(p['resolved']['baseline'] and p['schedule']['measured']==1,'LIVE_RECIPE_UNQUALIFIED','multi-attempt or changed-PHY acquisition requires its own reviewed recipe binding; no implicit 1+N')
    eligibility=pinned_document(base,a['eligibility'])
    require(eligibility.get('status') in ('QUALIFIED','EXPLICIT_OPERATOR_GATE_REVISION'),'LIVE_ELIGIBILITY','original live gate is unresolved')
    require(eligibility.get('profile_requested')==p['requested'] and eligibility.get('evidence') and eligibility.get('approved_by'),'LIVE_ELIGIBILITY','scoped evidence and approval required')
    session=pinned_document(base,a['session'])
    for key in ('active_boot','boot_full_path','boot_sha256','approximate_boot_time','operator','session_id','network_interface'):
        require(bool(session.get(key)),'LIVE_SESSION_IDENTITY',key)
    require(session.get('no_reboot_or_reprogram_since_boot') is True and session.get('conducted_attenuation_db')==20,'LIVE_SESSION_IDENTITY','session continuity and 20 dB conducted attestation required')
    require(a.get('session_id')==session['session_id'],'LIVE_SESSION_IDENTITY','approval/session mismatch')
    observer=pinned_document(base,a['observers'])
    for name in ('uart','pcap'):
        item=observer[name];cmdline=Path('/proc')/str(item['pid'])/'cmdline'
        require(cmdline.is_file() and item['process_token'].encode() in cmdline.read_bytes(),'LIVE_OBSERVER_NOT_RUNNING',name)
        log=Path(item['log_path']);require(log.is_file() and log.stat().st_ino==item['inode'],'LIVE_OBSERVER_LOG_IDENTITY',name)
    for field in ('nic_counters_before','kernel_counters_before','uart_start_utc','pcap_start_utc'):
        require(observer.get(field) is not None,'LIVE_OBSERVER_EVIDENCE',field)
    backend_path=checked(base,a['backend']);backend=load(backend_path)
    require(backend.get('contract')=='HELIX_ACQUISITION_ADAPTER_V1' and backend.get('reviewed_by') and backend.get('review_evidence'),'LIVE_BACKEND_REVIEW','reviewed plan-consuming adapter required')
    require(backend.get('campaign_bound') is False,'HISTORICAL_CAMPAIGN_BACKEND_REJECTED','completed campaign executable cannot be reused')
    require(backend.get('recipe_id')==p['resolved']['recipe']['id'] and backend.get('max_tx_per_invocation')==2 and backend.get('budget_enforced') is True,'LIVE_BACKEND_CONTRACT','audited 1+1 reservation discipline required')
    executable=checked(backend_path.parent,backend['executable'])
    checked(backend_path.parent,backend['review_evidence'])
    require(session['boot_sha256']==backend.get('eligible_boot_sha256'),'LIVE_BOOT_ELIGIBILITY','active boot must match this backend review scope')
    require(os.access(executable,os.X_OK),'LIVE_BACKEND_EXECUTABLE',executable)
    require(not executable.resolve().is_relative_to(REPO/'results/operator_campaigns'),'HISTORICAL_CAMPAIGN_BACKEND_REJECTED','historical evidence stays immutable and non-executable through this broker')
    require(backend.get('interface')=='--request-json-v1','LIVE_BACKEND_INTERFACE','adapter must consume one frozen request; arbitrary shell commands are not accepted')
    return p,a,backend,executable,path


def run_approved(plan_path, approval_path=None, output=None):
    p,a,b,exe,approval_path=check_authorization(plan_path,approval_path)
    root=new_root(output,'live_run')
    claim=approval_path.with_name(approval_path.name+'.consumed')
    # Exclusive consumption before child launch. Failure cannot release/reuse budget.
    with claim.open('x') as f:
        json.dump(dict(plan_sha256=sha(plan_path),run_directory=str(root),max_tx_reservations=2),f);f.flush();os.fsync(f.fileno())
    request=root/'ACQUISITION_REQUEST.json'
    put(request,dict(contract='HELIX_ACQUISITION_REQUEST_V1',plan=descriptor(plan_path),
        authorization=descriptor(approval_path),backend=descriptor(exe),
        output_directory=str(root/'capture'),max_tx_reservations=2,no_retry=True,
        session_id=a['session_id'],recipe=p['resolved']['recipe']))
    argv=[str(exe),'--request-json-v1',str(request)]
    put(root/'EXECUTION_COMMAND.json',dict(argv=argv))
    try:
        with (root/'runner.stdout').open('x') as out,(root/'runner.stderr').open('x') as err:
            env=os.environ.copy();env['HELIX_OPERATOR_GATE_PLAN_SHA']=sha(plan_path)
            proc=subprocess.Popen(argv,stdout=out,stderr=err,cwd=root,env=env)
            try:code=proc.wait()
            except BaseException:proc.terminate();proc.wait();raise
        put(root/'runner_exit.json',dict(exit_code=code,pid=proc.pid))
        require(code==0,'ACQUISITION_FAILED','preserve capture/logs; authorization consumed; no retry')
        outcome=load(root/'capture/ACQUISITION_OUTCOME.json')
        require(outcome.get('request_sha256')==sha(request) and outcome.get('session_id')==a['session_id'],'ACQUISITION_ASSOCIATION','adapter request/session mismatch')
        require(outcome.get('actual_tx_reservations')==2 and outcome.get('priming_count')==1 and outcome.get('measured_count')==1 and outcome.get('retry_count')==0,'ACQUISITION_BUDGET','unexpected transaction counts')
        ledger=[__import__('json').loads(line) for line in (root/'capture/budget.jsonl').read_text().splitlines() if line.strip()]
        reservations=[x for x in ledger if x.get('event')=='TX_ATTEMPT_RESERVED']
        require(len(reservations)==2 and [x.get('detail') for x in reservations]==['PRIMING_RX_DISABLED','MEASURED_0'],'ACQUISITION_BUDGET','ledger must independently contain exactly one priming and one measured reservation')
        require(outcome.get('valid_barrier_0_to_1') is True,'ACQUISITION_BARRIER','no valid fragmentation completion barrier')
        from .archive import run
        return run(plan_path,root/'run',mode='replay',replay=root/'capture',reference=False,_approved_live=outcome)
    except Exception as error:
        put(root/'FAILED.json',dict(error=str(error),authorization_consumed=True,actual_tx_reservations='SEE_BACKEND_LEDGER',no_retry=True));raise
