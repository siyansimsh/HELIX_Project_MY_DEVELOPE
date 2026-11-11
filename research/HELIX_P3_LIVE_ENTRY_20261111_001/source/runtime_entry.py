#!/usr/bin/env python3
"""One sealed version, two batches; never advances to another version."""
import argparse,datetime as dt,json,os,sys,uuid
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
REPO=Path('/home/lab609/HELIX_Project_My_Develope')
sys.path[:0]=[str(HERE),str(REPO/'scripts')]
import entry_binding as binding
import e1_policy as policy
import fast_cli

def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def put(p,d):policy.durable_create(p,d)
def need(ok,why):policy.need(ok,why)
def check(root=None):
    binding.check_all()
    fast_cli.check_package(HERE/'fast_3')
    if root:
        c=policy.campaign(root/'CAMPAIGN.json')
        need(c['version']==binding.VERSION and c['binary']==binding.identity()['binary'],'VERSION_BINARY_MIX')
        return c

def prepare(root,pair):
    check();need(not root.exists(),'CAMPAIGN_ALREADY_EXISTS')
    comparison=policy.load(pair)
    need(comparison['campaigns'][binding.VERSION]==str(root),'PAIR_CAMPAIGN_PATH')
    root.mkdir()
    ident=binding.identity();name='P3CMP_'+binding.VERSION.upper()+'_'+uuid.uuid4().hex[:10]
    c=dict(contract=policy.CAMPAIGN_CONTRACT,campaign_id=name,version=binding.VERSION,
        candidate=ident['candidate'],boot_sha256=ident['boot_image']['sha256'],
        package=policy.descriptor(HERE/'fast_3/FAST_PACKAGE.json'),binary=ident['binary'],
        slots=policy.schedule(name),budget=policy.TOTAL_BUDGET,comparison=policy.descriptor(pair),
        execution_authorized=False,hardware_accessed=False,actual_TX=0,prepared_utc=now())
    put(root/'CAMPAIGN.json',c);(root/'CAMPAIGN.json.sha256').write_text(policy.digest(root/'CAMPAIGN.json')+'\n')
    print('PREPARED_NO_BOARD_NO_RF',binding.VERSION,root)

def physical(args):
    need(args.conducted and args.tx_pad_db==10 and args.rx_added_pad_db==0 and args.total_attenuation_db==10,'CONDUCTED_TX10_RX0_TOTAL10_REQUIRED')
    need(all(getattr(args,k) for k in ['physical_confirmed','tx_stopped','exclusive_board','network_uart_ready']),'FIELD_CONFIRMATION_REQUIRED')

def confirm(args):
    root=args.campaign.resolve();c=check(root);policy.assert_no_stop(root,c)
    need(not any(policy.claim_path(root,i).exists() for i in range(2)),'CAMPAIGN_ALREADY_STARTED')
    ident=binding.identity();need(args.boot_sha==ident['boot_image']['sha256'],'VERSION_BOOT_MISMATCH')
    need(policy.valid_session(args.session),'NEW_BOOT_SESSION_REQUIRED');physical(args)
    pair=policy.load(policy.checked(c['comparison']))
    other='e81' if binding.VERSION=='p3' else 'p3'
    other_record=Path(pair['campaigns'][other])/'SESSION.json'
    if other_record.exists():need(policy.load(other_record)['session_id']!=args.session,'VERSIONS_REQUIRE_DIFFERENT_SESSIONS')
    put(root/'SESSION.json',dict(session_id=args.session,boot=binding.VERSION,boot_sha256=args.boot_sha,
        candidate=ident['candidate'],e1_setup=policy.setup_for('A10'),recorded_utc=now(),
        source='OPERATOR_FIELD_AND_DEPLOYMENT_ATTESTATION',hardware_read=False,rf_authorized=False,
        physical_confirmed=True,tx_stopped=True,exclusive_board=True,network_uart_ready=True))
    print('FIELD_ATTESTATION_SAVED_NO_BOARD_READ_NO_RF',root)

def stop(root,reason,slot):
    if not (root/'STOP.json').exists():put(root/'STOP.json',dict(status='STOPPED_NO_RETRY',reason=reason,slot=slot,utc=now()))

def run_batches(root,session,run_batch):
    """Testable real dispatch boundary; child work is the existing fast entry."""
    c=check(root)
    policy.assert_no_stop(root,c)
    # A receive invocation is single use across BOTH batches, including interruption.
    need(not (root/'RECEIVE_CLAIM.json').exists(),'RECEIVE_ALREADY_CONSUMED_NO_REENTRY')
    put(root/'RECEIVE_CLAIM.json',dict(version=binding.VERSION,session=session['session_id'],
        budget=c['budget'],consumed_before_board_access=True,utc=now()))
    try:
        for n in (0,1):
            slot=policy.ensure_previous(root,n)
            policy.assert_no_stop(root,c)
            claim=dict(slot=n,phase='A10',replicate=slot['replicate'],batch_id=slot['batch_id'],
                campaign=policy.descriptor(root/'CAMPAIGN.json'),e1_setup=policy.setup_for('A10'),
                session_id=session['session_id'],consumed_before_board_access=True,utc=now())
            put(policy.claim_path(root,n),claim)
            args=SimpleNamespace(package=HERE/'fast_3',boot=binding.VERSION,conducted=True,
                session=session['session_id'],e1_setup=claim['e1_setup'],e1_campaign=claim['campaign'],
                e1_slot=n,e1_slot_claim=policy.descriptor(policy.claim_path(root,n)))
            code=run_batch(args)
            found=policy.find_stop(root,c)
            if found:
                reason=policy.load(found).get('reason',str(found)) if not found.is_symlink() else 'STOP_SYMLINK'
                stop(root,reason,n);return 2
            op=policy.load(root/'operators'/slot['batch_id']/'OPERATOR_RUN.json')
            result_path=Path(op['output_root'])/'BATCH_RESULT.json';result=policy.load(result_path)
            ok,reason=policy.batch_can_continue(result,slot['batch_id'])
            if code!=(0 if result.get('status')=='FULL_FILE_SHA_PASS_ONCE' else 2):ok,reason=False,'NATIVE_EXIT_RESULT_MISMATCH'
            put(policy.finish_path(root,n),dict(slot=n,batch_id=slot['batch_id'],batch_result=policy.descriptor(result_path),
                native_exit=code,continue_next=ok,reason=reason,result_summary=policy.classify_batch(result),utc=now()))
            if not ok:stop(root,reason,n);return 2
        receipts=[policy.load(policy.finish_path(root,n)) for n in (0,1)]
        put(root/'COMPLETE.json',dict(status='SIX_ACQUISITIONS_COMPLETED',version=binding.VERSION,
            session_id=session['session_id'],budget=c['budget'],actual_acquisitions=6,actual_TX=12,actual_RX=6,
            retries=0,ila_acquisitions=0,batches=receipts,counts={k:sum(r['result_summary']['counts'][k] for r in receipts) for k in policy.RESULT_CLASSES},
            next_version='STOP_AT_DEPLOYMENT_AND_FIELD_CONFIRMATION_BOUNDARY',utc=now()))
        return 0
    except BaseException as exc:
        found=policy.find_stop(root,c)
        reason=str(exc)
        if found and found!=root/'STOP.json':
            try:reason=policy.load(found).get('reason',reason)
            except Exception:pass
        stop(root,reason,n if 'n' in locals() else None)
        raise

def receive(args):
    need(args.authorize_rf,'EXPLICIT_RF_COMMAND_REQUIRED')
    need(sys.stdin.isatty(),'NATIVE_TERMINAL_REQUIRED')
    root=args.campaign.resolve();c=check(root);s=policy.load(root/'SESSION.json')
    need(s['session_id']==args.session and s['boot']==binding.VERSION and s['boot_sha256']==c['boot_sha256'],'CURRENT_SESSION_VERSION_MISMATCH')
    need(all(s[k] is True for k in ['physical_confirmed','tx_stopped','exclusive_board','network_uart_ready']),'FIELD_CONFIRMATION_REQUIRED')
    pair=policy.load(policy.checked(c['comparison']))
    if binding.VERSION=='p3':
        prior=Path(pair['campaigns']['e81'])
        need((prior/'COMPLETE.json').exists(),'ORIGINAL_E81_SIX_NOT_COMPLETE')
        need(policy.load(prior/'SESSION.json')['session_id']!=s['session_id'],'SEPARATE_BOOT_SESSION_REQUIRED')
    with policy.campaign_lock(root):
        code=run_batches(root,s,fast_cli.stage_run)
    print('VERSION_FINISHED_NO_AUTOMATIC_SWITCH',binding.VERSION,'exit',code)
    return code

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
    x=sub.add_parser('check');x.add_argument('--campaign',type=Path)
    x=sub.add_parser('prepare');x.add_argument('--campaign',type=Path,required=True);x.add_argument('--comparison',type=Path,required=True)
    x=sub.add_parser('confirm-board');x.add_argument('--campaign',type=Path,required=True);x.add_argument('--session',required=True);x.add_argument('--boot-sha',required=True)
    x.add_argument('--tx-pad-db',type=int,required=True);x.add_argument('--rx-added-pad-db',type=int,required=True);x.add_argument('--total-attenuation-db',type=int,required=True)
    for flag in ('conducted','physical-confirmed','tx-stopped','exclusive-board','network-uart-ready'):x.add_argument('--'+flag,action='store_true',required=True)
    x=sub.add_parser('receive');x.add_argument('--campaign',type=Path,required=True);x.add_argument('--session',required=True);x.add_argument('--authorize-rf',action='store_true',required=True)
    a=p.parse_args()
    if a.command=='check':check(a.campaign);print('ENTRY_CHECK_PASS_NO_BOARD_NO_RF',binding.VERSION);return 0
    if a.command=='prepare':prepare(a.campaign.resolve(),a.comparison.resolve());return 0
    if a.command=='confirm-board':confirm(a);return 0
    return receive(a)
if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError) as e:print('STOP:',e,file=sys.stderr);raise SystemExit(2)
