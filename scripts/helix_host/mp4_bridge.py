"""Two independent successor 1+1 captures feeding the existing Host application APIs.

No receiver or DSP lives here. Transport approval precedes decode; validated decoded
TBs precede assembly. An offline replay cannot issue a live authorization.
"""
from __future__ import annotations
import copy
import datetime
import fcntl
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from .common import *
from . import analysis, application, archive
from .profiles import validate_plan

TASK='HELIX_MP4_RF_APPLICATION_BRIDGE_001'
T=REPO/'research/exact4900_candidate_fix/build_abr_cc_successor/campaigns'/TASK
C=T/'candidate'
LIVE=REPO/'results/operator_campaigns'/TASK
LOCK=T.parent/'HELIX_A01_RX73_REUSABLE_ENTRY_AND_SINGLE_RECHECK_001/A01_BOARD_EXCLUSIVE.lock'
APP_PLAN=T/'application_plan/plan.json'
BUDGET=dict(processes=2,tx_reservations=4,triggerTX=4,triggerRX=2,retry=False)
FLAGS=('boot_identity_confirmed','conducted_20db_confirmed','board_exclusive','dedicated_network_ready','uart_ready')

def child_entry():
    sys.path.insert(0,str(C)) if str(C) not in sys.path else None
    spec=importlib.util.spec_from_file_location('helix_mp4_chunk_entry',C/'run_chunk.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def verify_sources():
    entry=child_entry();entry.verify_pins()
    p=validate_plan(APP_PLAN);app=p['application'];q=p['resolved']['phy']
    require(app['size_bytes']==4193 and app['total_chunks']==2 and q['expected_rx_bytes']==97440,
            'BRIDGE_CONTRACT','only the sealed 4193-byte/two-chunk fixture is eligible')
    for d in app['tbs']+app['waveforms']+[app['original']]:checked(APP_PLAN.parent,d)
    return p

def batch_context(batch_id):
    require(bool(re.fullmatch(r'[A-Za-z0-9_-]{1,60}',batch_id or '')),'BATCH_ID','safe new batch ID required')
    return dict(batch_id=batch_id,output_root=str(LIVE/batch_id),
        chunks=[dict(index=i,run_id=f'{batch_id}_C{i}',output_root=str(LIVE/f'{batch_id}_C{i}'),
                     plan=descriptor(T/f'CHUNK_{i}_PLAN.json'),identity=descriptor(T/f'CHUNK_{i}_IDENTITY.json')) for i in range(2)])

def authorization_template(batch_id,output):
    verify_sources();ctx=batch_context(batch_id)
    value=dict(contract='HELIX_MP4_BATCH_AUTHORIZATION_V1',task_id=TASK,**ctx,
        batch_plan=descriptor(T/'BATCH_PLAN.json'),runtime_pins_sha256=sha(T/'RUNTIME_PINS.json'),
        budget=BUDGET,live_execution_authorized=False,session_id='PENDING_CURRENT_SESSION',
        boot_sha256=load(T/'CHUNK_0_PLAN.json')['boot_sha256'],uart_log='PENDING_EXISTING_UART_LOG',
        operator='PENDING',expires_utc='PENDING',**{key:False for key in FLAGS})
    put(output,value);return Path(output)

def check_authorization(path,batch_id):
    verify_sources();s=load(path);ctx=batch_context(batch_id)
    require(s.get('contract')=='HELIX_MP4_BATCH_AUTHORIZATION_V1' and s.get('task_id')==TASK,
            'LIVE_AUTHORIZATION','new MP4 batch authority required')
    require(s.get('live_execution_authorized') is True and s.get('budget')==BUDGET,
            'LIVE_AUTHORIZATION','exact 2/4/4/2 no-retry budget must be explicitly authorized')
    readiness=load(T/'OFFLINE_READINESS.json')
    require(readiness.get('fresh_host_decoder_verified') is True and readiness.get('status')=='OFFLINE_READY',
            'LIVE_OFFLINE_VALIDATION_PENDING','fresh Host decoder integration must finish before live authority can be used')
    for key,value in ctx.items():require(s.get(key)==value,'LIVE_AUTHORIZATION',f'context mismatch: {key}')
    require(s.get('batch_plan')==descriptor(T/'BATCH_PLAN.json') and s.get('runtime_pins_sha256')==sha(T/'RUNTIME_PINS.json'),
            'LIVE_IDENTITY','plan/launcher/binary identity changed')
    require(s.get('boot_sha256')==load(T/'CHUNK_0_PLAN.json')['boot_sha256'] and
            all(s.get(key) is True for key in FLAGS),'LIVE_SETUP','current BOOT/session, ownership, RF and network must be attested')
    require(s.get('session_id') and 'PENDING' not in s['session_id'] and s.get('operator') and 'PENDING' not in s['operator'],
            'LIVE_SESSION','current session/operator missing')
    require(Path(s.get('uart_log','')).is_file(),'LIVE_UART','existing UART log missing')
    expires=datetime.datetime.fromisoformat(s['expires_utc'].replace('Z','+00:00'))
    require(expires.tzinfo is not None and expires>datetime.datetime.now(datetime.timezone.utc),
            'LIVE_AUTHORIZATION','authorization expired or missing UTC offset')
    require(not Path(str(path)+'.consumed').exists(),'LIVE_ALREADY_CONSUMED','authorization was already claimed')
    for out in [Path(ctx['output_root'])]+[Path(x['output_root']) for x in ctx['chunks']]:
        require(not out.exists(),'LIVE_OUTPUT_REUSED',out)
    return s,ctx

def child_authority(s,ctx,chunk,authorization,claim):
    plan_path=T/f"CHUNK_{chunk['index']}_PLAN.json";p=load(plan_path)
    return dict(task_id=TASK,case_id=p['case_id'],run_id=chunk['run_id'],output_root=chunk['output_root'],
        boot_sha256=s['boot_sha256'],session_id=s['session_id'],plan_sha256=sha(plan_path),budget=p['budget'],
        runner_sha256=sha(C/'build/mp4_runner'),wrapper_sha256=sha(C/'run_chunk.py'),
        capture_launcher_sha256=sha(C/'live_capture.sh'),endpoint_parser_sha256=sha(C/'summarize_udp_endpoints.py'),
        run_command_sha256=sha(T/'PENDING_LIVE_COMMAND.sh'),live_execution_authorized=True,
        fresh_boot_confirmed=False,uart_log=s['uart_log'],batch_id=ctx['batch_id'],batch_claim_path=str(claim),
        batch_authorization_sha256=sha(authorization),**{key:s[key] for key in FLAGS})

def make_archive(output,inputs,*,live=False):
    """Map explicit independent capture contexts into existing HELIX_RUN_ARCHIVE_V1."""
    p=verify_sources();root=new_root(output,'mp4_bridge');q=p['resolved']['phy']
    for name in ('raw','public','provenance','references'):(root/name).mkdir()
    shutil.copyfile(APP_PLAN,root/'provenance/plan.json')
    public={}
    for name in ('public_phy.mat','ptrs.mat','phy_contract.json'):
        shutil.copyfile(checked(APP_PLAN.parent,p['resolved']['artifacts'][name]),root/'public'/name)
        public[name]=descriptor(root/'public'/name,root)
    entries=[];transport=[]
    for x in inputs:
        i=x['index'];raw=Path(x['raw_path'])
        require(i in (0,1) and raw.is_file() and raw.stat().st_size==97440,'CAPTURE_SIZE','complete RX7.2x raw required')
        require(sha(raw)==x['raw_sha256'],'CAPTURE_IDENTITY',raw)
        dest=root/'raw'/f'Packet_{i}.bin';shutil.copyfile(raw,dest)
        entries.append(dict(index=i,attempt_id=x['run_id'],expected_chunk_index=i,raw=descriptor(dest,root)))
        transport.append(copy.deepcopy(x))
    m=dict(schema_version=6,contract='HELIX_RUN_ARCHIVE_V1',experiment_name=TASK,dry_run=not live,
        scope='LIVE_CAPTURE_PENDING_APPLICATION_ACCEPTANCE' if live else SCOPE,
        provenance_kind='NEW_LIVE_CAPTURE' if live else 'SAVED_SYNTHETIC_REPLAY_NOT_RF',
        actual_tx_reservations=2*len(inputs) if live else 0,hardware_accessed=live,
        requested=p['requested'],resolved=p['resolved'],phy=q,rf=p['resolved']['rf'],
        capture=dict(status='complete' if inputs else 'NO_DATA',requested_packets=len(inputs),received_packets=len(inputs),
            expected_rx_bytes_per_packet=97440,rx_bytes_per_packet=97440),
        plan=descriptor(root/'provenance/plan.json',root),public=public,inputs=entries,
        transport_results=transport,post_decode_references=[],application=p['application'],
        execution=dict(mode='live_bridge' if live else 'saved_synthetic_replay',planned=p['schedule'],retry_count=0),
        observers=dict(status='SEE_EXPLICIT_CHUNK_CONTEXTS',contexts=transport))
    put(root/'manifest.json',m);seal(root/'manifest.json');archive.validate_run(root)
    return root

def validate_chunk(decoded_run,revision,index):
    m,s,out=analysis.validated_analysis(decoded_run,revision)
    require(len(s['packets'])==1 and len(m['inputs'])==1,'CHUNK_COUNT','one independent measured capture required')
    p=s['packets'][0];source=m['inputs'][0]
    require(source['index']==index and source['expected_chunk_index']==index,'ATTEMPT_CHUNK_MISMATCH',index)
    tb=checked(out,p['decoded_tb'],2688);block=application.p0.validate_transport_block(tb.read_bytes());app=m['application']
    require(block.classification=='data' and block.header.chunk_index==index,'ATTEMPT_CHUNK_MISMATCH','decoded chunk/attempt mismatch')
    require(block.header.file_id.hex()==app['file_id'] and block.header.total_chunks==2 and
            block.header.original_file_size==4193,'FILE_IDENTITY','decoded file identity mismatch')
    require(sha(tb)==app['tbs'][index]['sha256'],'CHUNK_PAYLOAD_IDENTITY','this chunk differs from its own prepared payload')
    receipt=dict(status='DECODED_CHUNK_PASS',chunk_index=index,run_id=source['attempt_id'],raw_sha256=source['raw']['sha256'],
        analysis=descriptor(out/'summary.json'),decoded_tb=descriptor(tb),cb_crc_errors=p['code_block_crc_errors'],
        tb_crc_pass=p['nr_tb_crc_pass'],reference_used_for_decoding=False,
        comparison='post-decode per-chunk payload identity; no reference supplied to receiver')
    put(Path(decoded_run)/'CHUNK_RECEIPT.json',receipt)
    return receipt

def process_capture(run,index):
    entry=child_entry();binding=load(Path(run)/'RUN_BINDING.json')
    require(binding['plan_sha256']==sha(T/f'CHUNK_{index}_PLAN.json'),'CAPTURE_IDENTITY','capture/chunk plan mismatch')
    rc=entry.analyze(Path(run),binding)
    result=load(Path(run)/'RUN_RESULT.json')
    require(rc==0 and result['classification']=='RX72_CAPTURE_CONTRACT_PASS',result['classification'],result.get('reason'))
    return decode_classified_capture(Path(run),index)

def assemble_received(output,completed,*,live=False):
    """Aggregate already validated received TBs; no second decoder or TX fallback."""
    require(len(completed)==2 and {x['source']['index'] for x in completed}=={0,1},
            'MISSING_CHUNKS','both distinct validated chunks required; no output published')
    roots=[]
    for x in completed:
        m,s,out=analysis.validated_analysis(x['decoded_run'],x['revision'])
        require(m['inputs'][0]['attempt_id']==x['source']['run_id'] and m['inputs'][0]['raw']['sha256']==x['source']['raw_sha256'],
                'ATTEMPT_MAPPING','completed capture/analysis association mismatch')
        roots.append((m,s,out))
    root=make_archive(output,[x['source'] for x in completed],live=live)
    out=root/'analysis/received_chunks';out.mkdir(parents=True);(out/'decoded_tbs').mkdir()
    packets=[];sources=[]
    for m,s,source in roots:
        for packet in s['packets']:
            item=copy.deepcopy(packet);tb=checked(source,item['decoded_tb'],2688)
            target=out/'decoded_tbs'/tb.name;shutil.copyfile(tb,target)
            item['decoded_tb']=descriptor(target,out);packets.append(item)
        sources.append(descriptor(source/'summary.json'))
    summary=copy.deepcopy(roots[0][1]);summary.update(run_manifest_sha256=sha(root/'manifest.json'),
        packets=sorted(packets,key=lambda x:x['packet_index']),source_analyses=sources,
        aggregation='validated existing Host decoder outputs; no second decode',preview=None,
        provenance_kind='NEW_LIVE_CAPTURE' if live else 'SAVED_SYNTHETIC_REPLAY_NOT_RF')
    put(out/'summary.json',summary);seal(out/'summary.json')
    put(out/'ANALYSIS_RECEIPT.json',dict(summary=descriptor(out/'summary.json',root),decode_status='PASS'))
    assembly=application.assemble(root,out)
    receipt_path,file_receipt,file=application.verify(root)
    put(root/'BRIDGE_FILE_RECEIPT.json',dict(status='LIVE_TWO_CHUNK_FILE_SHA_PASS_ONCE' if live else 'OFFLINE_TWO_CHUNK_FILE_SHA_PASS',
        source_chunks=sources,file_receipt=descriptor(receipt_path),recovered=descriptor(file),
        file_sha256=sha(file),actual_tx_reservations=4 if live else 0,manual_playback='NOT_RUN',
        scope='existing FILE_RECEIPT describes offline postprocessing; RF accounting is in the batch/chunk ledgers'))
    return root

def execute_live(authorization,batch_id,preflight_only=False):
    require(os.geteuid()!=0,'LIVE_USER','run as the operator, sudo is only for passive tcpdump')
    s,ctx=check_authorization(authorization,batch_id);entry=child_entry();entry.host_preflight()
    require(LOCK.is_file(),'LIVE_OWNERSHIP','existing shared board lock is missing')
    with LOCK.open('a+') as lock:
        fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        if preflight_only:return 'PREFLIGHT_PASS_NO_BOARD_COMMANDS_NO_QUOTA_CONSUMED'
        root=new_root(ctx['output_root'],'mp4_live')
        # Persistent batch claim is created before any process could touch hardware.
        claim=dict(batch_id=batch_id,authorization_sha256=sha(authorization),budget=BUDGET,
            chunk_run_ids={str(x['index']):x['run_id'] for x in ctx['chunks']},consumed_before_board_access=True)
        claim_path=root/'BATCH_CLAIM.json';put(claim_path,claim);put(str(authorization)+'.consumed',claim)
        for path in (claim_path,Path(str(authorization)+'.consumed')):
            with path.open('rb') as f:os.fsync(f.fileno())
            fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
        shutil.copyfile(authorization,root/'BATCH_AUTHORIZATION.json');put(root/'RUN_CONTEXT.json',ctx)
        completed=[];error=None
        env=os.environ.copy();env['HELIX_MP4_LOCK_FD']=str(lock.fileno());env['PYTHONDONTWRITEBYTECODE']='1'
        try:
            for chunk in ctx['chunks']:
                child=root/f"CHUNK_{chunk['index']}_AUTHORIZATION.json"
                put(child,child_authority(s,ctx,chunk,authorization,claim_path))
                argv=[sys.executable,str(C/'run_chunk.py'),'execute-live','--plan',chunk['plan']['path'],
                      '--session',str(child),'--run-id',chunk['run_id']]
                put(root/f"CHUNK_{chunk['index']}_COMMAND.json",argv)
                with (root/f"CHUNK_{chunk['index']}.log").open('x') as f:
                    rc=subprocess.run(argv,cwd=REPO,env=env,pass_fds=(lock.fileno(),),stdout=f,stderr=subprocess.STDOUT).returncode
                require(rc==0,'ACQUISITION_STOP',f"chunk {chunk['index']}; exit {rc}; inspect explicit chunk context; no retry")
                # The child already classified exactly once; consume its sealed result below.
                completed.append(decode_classified_capture(Path(chunk['output_root']),chunk['index']))
            assembled=assemble_received(root/'received_application',completed,live=True)
        except (Exception,KeyboardInterrupt) as e:
            error=str(e) or type(e).__name__
        finally:
            accounting=[]
            for chunk in ctx['chunks']:
                path=Path(chunk['output_root'])/'USAGE_RECEIPT.json'
                accounting.append(dict(chunk_index=chunk['index'],receipt=descriptor(path) if path.is_file() else None,
                    state='SEE_CHUNK_LEDGER' if Path(chunk['output_root']).exists() else 'NOT_STARTED'))
            put(root/'BATCH_RESULT.json',dict(status='STOP_FAILED_NO_RETRY' if error else 'LIVE_TWO_CHUNK_FILE_SHA_PASS_ONCE',
                error=error,completed_chunks=len(completed),usage=accounting,budget=BUDGET,
                board_lock='held across both chunks, decode and assembly; released when this scope exits',
                cleanup='see each full-attempt classifier; enableRX 0 command evidence, no independent readback',
                manual_playback='NOT_RUN',no_retry=True))
        require(error is None,'BATCH_STOP',error)
        return root

def decode_classified_capture(run,index):
    """Same downstream path when the recorder wrapper already wrote classification."""
    b=load(run/'RUN_BINDING.json');entry=child_entry();entry.context.validate_context(run)
    result=load(run/'RUN_RESULT.json')
    require(result['classification']=='RX72_CAPTURE_CONTRACT_PASS','TRANSPORT_NOT_PASS',result.get('reason'))
    require(b['plan_sha256']==sha(T/f'CHUNK_{index}_PLAN.json'),'CAPTURE_IDENTITY','wrong application chunk context')
    source=dict(index=index,run_id=b['run_id'],raw_path=b['raw_path'],raw_sha256=result['transport']['raw_sha256'],
        context=descriptor(run/'RUN_BINDING.json'),classification=descriptor(run/'RUN_RESULT.json'),pcap=descriptor(b['pcap_path']))
    decoded=make_archive(run/'host_decode',[source],live=not b['offline']);revision=analysis.decode(decoded)
    receipt=validate_chunk(decoded,revision,index)
    return dict(source=source,decoded_run=str(decoded),revision=str(revision),receipt=receipt)

def main(args):
    if args.bridge_mode=='describe':
        verify_sources();return T/'BATCH_PLAN.json'
    require(args.batch_id,'BATCH_ID','--batch-id is required')
    if args.bridge_mode=='authorization-template':
        require(args.output,'OUTPUT_REQUIRED','--output must name a new authorization template file')
        return authorization_template(args.batch_id,args.output)
    require(args.authorization,'LIVE_AUTHORIZATION','--authorization is required; a new run ID grants no authority')
    return execute_live(Path(args.authorization).resolve(),args.batch_id,args.bridge_mode=='preflight-live')
