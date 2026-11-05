#!/usr/bin/python3
"""No-ILA operator entry. Shares the qualified package and unchanged RF runner."""
import argparse
import datetime as dt
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

import demo_cli as base
from demo_cli import HERE, REPO, descriptor, load, new_root, put, require, seal, sealed

RUNTIME=('fast_cli.py','fast_coordinator.py','fast_observer.py','fast_native.sh','helix-demo-fast')
ZERO_ILA=dict(input_ila_arms=0,input_ila_collects=0,frequency_ila_arms=0,
              frequency_ila_collects=0,rearm=0,retry=0)


def check_runtime(root):
    p=sealed(Path(root)/'FAST_PACKAGE.json')
    require(p.get('contract')=='HELIX_NO_ILA_OPERATOR_PACKAGE_V1' and
            p.get('observation_mode')=='NO_ILA' and p.get('retry')==0,
            'FAST_PACKAGE_CONTRACT',root)
    require([d['path'] for d in p['source_pins']]==[str(HERE/n) for n in RUNTIME],
            'FAST_PACKAGE_RUNTIME_SET',root)
    for d in p['source_pins']+[p['base_package']]:
        base.check_desc(d)
    return p


def check_package(root):
    f=check_runtime(root)
    p,b=base.check_package(Path(f['base_package']['path']).parent)
    require(f['binary']==b['binary'] and f['chunks']==b['total_chunks'],
            'FAST_PACKAGE_BASE_IDENTITY',root)
    return f,p,b


def prepare(args):
    p,b=base.check_package(args.package)
    root=new_root(args.output)
    value=dict(contract='HELIX_NO_ILA_OPERATOR_PACKAGE_V1',status='HOST_READY_LIVE_NOT_RUN',
        base_package=descriptor(args.package.resolve()/'PACKAGE.json'),
        source_pins=[descriptor(HERE/n) for n in RUNTIME],binary=b['binary'],
        chunks=b['total_chunks'],observation_mode='NO_ILA',retry=0,
        target_command_to_playback_seconds=120,latency_live_measured=False,
        acquisition='Original sealed runner, initialization, priming, measured RX, PCAP and cleanup',
        decode='After all attempts, canonical MATLAB batch, all CRC and SHA before playback',
        live_qualification='NOT_RUN',new_rf_tx=0,board_commands=0)
    put(root/'FAST_PACKAGE.json',value);seal(root/'FAST_PACKAGE.json')
    check_package(root)
    base.report(dict(status=value['status'],fast_package=str(root),chunks=value['chunks'],
                     target_seconds=120,live_latency='NOT_MEASURED',new_rf_tx=0))


def stage_run(args):
    command_start=dict(utc=dt.datetime.now(dt.timezone.utc).isoformat(),monotonic_ns=time.monotonic_ns())
    require(sys.stdin.isatty(),'NATIVE_TERMINAL_REQUIRED','Use the Ubuntu terminal')
    require(args.boot=='e81' and args.ota and len(args.session)>=6 and 'PENDING' not in args.session,
            'OPERATOR_SETUP_REQUIRED','--boot e81 --ota --session CURRENT_BOOT_SESSION')
    f,package,binding=check_package(args.package)
    import parent as q
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    batch=f'MP4FAST_{stamp}_{uuid.uuid4().hex[:6]}'
    root=new_root(REPO/'results/mp4_operator_runs'/batch)
    put(root/'COMMAND_STARTED.json',command_start)
    proposal=q.prepare(package['acquisition_binding']['path'],
        q.TASK_ROOT/'worker_adapter_001/SOURCE_IDENTITY.json',root/'proposal',batch)
    p,_=q.validate_proposal(proposal);total=len(p['chunks'])
    put(root/'EXECUTION_POLICY.json',dict(contract='HELIX_FINITE_FILE_ATTEMPTS_POLICY_V1',
        coordinator=descriptor(HERE/'fast_coordinator.py'),proposal=descriptor(proposal),
        order=list(range(total)),retry=0,observation='NO_ILA',
        continue_on=['timeout_no_data','timeout_partial','CRC_FAIL','TARGET_IDENTITY_FAIL'],
        stop_on=['control_failure','cleanup_failure','invalid_usage_or_evidence'],
        decode='AFTER_ALL_ACQUISITIONS_ONE_CANONICAL_MATLAB_PROCESS',
        assembly='All chunks CRC and TB identity plus complete file SHA required'))
    put(root/'CURRENT_PHYSICAL_SETUP.json',dict(contract='HELIX_CURRENT_OTA_SETUP_V1',mode='OTA',
        evidence_kind='OPERATOR_COMMAND_ATTESTATION',antenna_model='VERT2450_OPERATOR_ATTESTED',
        separation_m=args.distance_m,actual_external_attenuation_db=None,
        historical_metadata_override='Numerical plans retain historical conducted labels; actual topology is OTA.'))
    put(root/'USER_APPROVAL_RECORD.json',dict(source='DIRECT_NATIVE_OPERATOR_COMMAND',argv=sys.argv,
        recorded_utc=command_start['utc'],budget=p['budget'],session=args.session,
        semantics='Exactly one complete-file attempt, no ILA, no retry; e81 OTA, exclusive board, dedicated network and UART.'))
    a=load(root/'proposal/AUTHORIZATION_INACTIVE.json')
    a.update(execution_authorized=True,live_execution_authorized=True,status='LIVE_AUTHORIZED',
        approved_budget=p['budget'],approved_observer_budget=dict(ZERO_ILA),observation_mode='NO_ILA',
        session_id=args.session,operator=os.environ.get('USER','lab609'),
        expires_utc=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(hours=4)).strftime('%Y-%m-%dT%H:%M:%SZ'),
        uart_log=str(root/'UART_CURRENT_SESSION.log'),**{flag:True for flag in q.FLAGS},
        user_approval=descriptor(root/'USER_APPROVAL_RECORD.json'),execution_policy=descriptor(root/'EXECUTION_POLICY.json'),
        execution_coordinator=descriptor(HERE/'fast_coordinator.py'),physical_setup=descriptor(root/'CURRENT_PHYSICAL_SETUP.json'),
        package=descriptor(args.package.resolve()/'FAST_PACKAGE.json'),
        ila_arms=0,ila_collects=0,ila_chunk_indices=[],playback_authorized=True,measured_adc_safety_margin=None)
    put(root/'AUTHORIZATION_APPROVED.json',a)
    put(root/'OPERATOR_RUN.json',dict(batch_id=batch,output_root=p['output_root'],package=a['package'],budget=p['budget']))
    print(f'QPSK／OTA，共 {total} 塊，各試一次；ILA 關閉，全部收發後統一解碼與驗證。',flush=True)
    print('目標兩分鐘內開始播放；此入口的實際速度與 RF 穩定性尚未驗證。',flush=True)
    print(f'操作紀錄：{root}\n接收結果：{p["output_root"]}',flush=True)
    print(f'播放開始後可在另一終端機查耗時：\n{HERE/"helix-demo-fast"} timing --run {root}',flush=True)
    return subprocess.call(['bash',str(HERE/'fast_native.sh'),str(root)],cwd=REPO)


def timing(root):
    root=Path(root).resolve()
    run=load(root/'OPERATOR_RUN.json')
    start=dt.datetime.fromisoformat(load(root/'COMMAND_STARTED.json')['utc'])
    event_file=root/'playback/PLAYBACK_EVENTS.jsonl'
    events=[load_line(line) for line in event_file.read_text().splitlines()] if event_file.exists() else []
    starts=[e for e in events if e.get('event')=='PLAYBACK_STARTED' and e.get('batch_id')==run['batch_id']]
    result=dict(status='PLAYBACK_NOT_STARTED',batch_id=run['batch_id'],target_seconds=120,
                command_to_playback_seconds=None,target_met=None)
    batch=Path(run['output_root'])
    if (batch/'BATCH_RESULT.json').exists():
        b=load(batch/'BATCH_RESULT.json')
        result.update(batch_status=b['status'],acquisition_wall_seconds=b.get('acquisition_wall_seconds'),
            decode_and_assemble_seconds=(b.get('decode') or {}).get('host_decode_and_assemble_seconds'))
    if starts:
        # A player event alone cannot establish successful reception or matching file identity.
        import viewer
        context=load(batch/'RUN_CONTEXT.json')
        result_receipt=load(batch/'BATCH_RESULT.json')
        viewer.check_claims(result_receipt,context)
        media=viewer.verified_media(batch,result_receipt,context)
        require(starts[0].get('path')==media['path'] and starts[0].get('sha256')==media['sha256'],
                'PLAYBACK_EVENT_IDENTITY',event_file)
        elapsed=(dt.datetime.fromisoformat(starts[0]['utc'])-start).total_seconds()
        require(elapsed>=0,'HOST_CLOCK_ORDER',elapsed)
        result.update(status='VERIFIED_RECEIVED_FILE_PLAYBACK_STARTED',command_to_playback_seconds=elapsed,
            target_met=elapsed<=120,clock='Host UTC; includes native password entry and preflight',
            media_sha256=media['sha256'])
        if (root/'SUDO_READY.txt').exists():
            ready=dt.datetime.fromisoformat((root/'SUDO_READY.txt').read_text().strip())
            result['sudo_ready_to_playback_seconds']=(dt.datetime.fromisoformat(starts[0]['utc'])-ready).total_seconds()
    return result


def load_line(line):
    import json
    return json.loads(line)


def main():
    ap=argparse.ArgumentParser(description='HELIX QPSK 精簡展示入口；完整收發後驗證並播放，無逐塊 ILA。')
    sub=ap.add_subparsers(dest='mode',required=True)
    p=sub.add_parser('prepare',help='將既有 Host 合格準備包綁定到精簡入口；不發射 RF')
    p.add_argument('--package',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('check',help='檢查檔案與程式身分，不操作硬體');p.add_argument('--package',type=Path,required=True)
    p=sub.add_parser('receive',help='由操作者在原生終端機真正收發一次，完成驗證後自動播放')
    p.add_argument('--package',type=Path,required=True);p.add_argument('--session',required=True)
    p.add_argument('--boot',choices=['e81'],required=True);p.add_argument('--ota',action='store_true',required=True)
    p.add_argument('--distance-m',type=float)
    p=sub.add_parser('timing',help='讀取本批實際開始播放的時間；沒有播放事件就不宣告達標')
    p.add_argument('--run',type=Path,required=True)
    a=ap.parse_args()
    if a.mode=='prepare':prepare(a)
    elif a.mode=='check':
        f,p,b=check_package(a.package)
        base.report(dict(status='FAST_PACKAGE_INTEGRITY_PASS',chunks=f['chunks'],new_rf_tx=0,
            observation_mode='NO_ILA',latency_live_measured=False,live_qualification='NOT_RUN'))
    elif a.mode=='receive':return stage_run(a)
    else:base.report(timing(a.run))
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        print('STOP: '+str(exc),file=sys.stderr);raise SystemExit(2)
