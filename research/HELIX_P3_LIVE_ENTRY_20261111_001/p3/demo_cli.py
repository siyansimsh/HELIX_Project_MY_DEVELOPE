#!/usr/bin/python3
"""HELIX commands: local media preparation, bounded reception, verified playback."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
REPO = Path('/home/lab609/HELIX_Project_My_Develope')
sys.dont_write_bytecode = True
sys.path[:0] = [str(REPO/'scripts'), str(HERE)]
from helix_host import application, archive, analysis, native_media
from helix_host.common import checked, descriptor, load, new_root, put, require, seal, sealed, sha
from helix_host.profiles import validate_plan

MAX_CHUNKS = 256
REQUEST = dict(profile='exact4900_bwlow', modulation='QPSK', n_re=145, tx_split='7.2x', rx_split='7.2x')
TIMING_SOURCE = REPO/'research/HELIX_LOW_QPSK_FULL_FILE_ONCE_20261105_002/POSTRUN_SUMMARY.json'
LAST_BATCH = REPO/'results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/HELIXLOW_QPSK_ALL3_20261105_002'


def report(value):
    print(json.dumps(value, ensure_ascii=False, indent=2), flush=True)


def check_desc(d):
    require(descriptor(d['path']) == d, 'ARTIFACT_CHANGED', d['path'])
    return Path(d['path'])


def sizing(path):
    path = Path(path).resolve()
    size = path.stat().st_size
    require(size > 0, 'EMPTY_FILE', path)
    total = (size+2623)//2624
    return dict(file=descriptor(path), chunks=total, payload_bytes_per_chunk=2624,
        fits_operator_limit=total<=MAX_CHUNKS, maximum_chunks=MAX_CHUNKS,
        planned_measured_chunks=total, planned_priming_chunks=total,
        planned_triggerTX=2*total, planned_triggerRX=total, retries=0,
        estimated_capture_and_ila_minutes=round(total*(46.211566/3)/60, 2),
        estimate_basis='Linear extrapolation from 3 chunks, 46.211566 s; excludes preflight, decode and playback. Not measured long-file performance.',
        estimate_source=str(TIMING_SOURCE))


def ffmpeg_command():
    local = HERE/'deps/ffmpeg/usr/bin/ffmpeg'
    env = os.environ.copy()
    if local.is_file():
        env['LD_LIBRARY_PATH'] = str(HERE/'deps/ffmpeg/usr/lib/x86_64-linux-gnu')
        return str(local), env
    binary = shutil.which('ffmpeg')
    require(binary, 'FFMPEG_MISSING', 'See README dependency preparation')
    return binary, env


def make_media(args):
    source = args.input.resolve()
    root = new_root(args.output, 'mp4_media')
    executable, env = ffmpeg_command()
    target = root/'demo_30s_480p.mp4'
    argv = [executable, '-nostdin', '-hide_banner', '-loglevel', 'warning', '-n',
        '-i', str(source), '-t', '30', '-map', '0:v:0', '-map', '0:a:0',
        '-vf', 'scale=-2:480,fps=12', '-c:v', 'libx264', '-preset', 'slow',
        '-crf', str(args.crf), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '16000',
        '-ac', '1', '-ar', '16000', '-movflags', '+faststart', str(target)]
    put(root/'TRANSCODE.json', dict(argv=argv, source=descriptor(source), ffmpeg=descriptor(executable),
        audio='First original audio track; no generated audio or repeated frames added', actual_rf_tx=0))
    with (root/'ffmpeg.stdout').open('x') as out, (root/'ffmpeg.stderr').open('x') as err:
        subprocess.run(argv, env=env, stdout=out, stderr=err, check=True, timeout=300)
    media = native_media.validate(target, root, 'input')
    require(29.8<=media['metadata']['duration_seconds']<=30.2 and
            media['metadata']['video'][0]['height']==480, 'THIRTY_SECOND_MEDIA_REQUIRED', media['metadata'])
    result = dict(status='SOURCE_MEDIA_READY_NOT_RF_TESTED', media=media, **sizing(target), actual_rf_tx=0)
    put(root/'MEDIA_RECEIPT.json', result)
    report(result)


def prepare(args):
    size = sizing(args.input)
    require(size['fits_operator_limit'], 'FILE_TOO_LARGE', size)
    root = new_root(args.output, 'mp4_package')
    print('準備 QPSK 波形（只做 Host 工作，無 RF）…', flush=True)
    with patch.object(application, 'media_validate', native_media.validate):
        plan_root = application.prepare(args.input, 'mp4', REQUEST, root/'application', MAX_CHUNKS)
    plan = validate_plan(plan_root/'plan.json')
    print(f"共 {size['chunks']} 塊；以 synthetic grid 對每一塊 fresh decode…", flush=True)
    offline = archive.run(plan_root/'plan.json', root/'offline', mode='synthetic', reference=False)
    decoded = analysis.decode(offline)
    summary = load(decoded/'summary.json')
    require(summary['decode_status']=='PASS' and len(summary['packets'])==size['chunks'], 'FRESH_DECODE_FAILED', decoded)
    for i, packet in enumerate(summary['packets']):
        actual = checked(decoded, packet['decoded_tb'])
        expected = checked(plan_root, plan['application']['tbs'][i])
        require(packet['packet_index']==i and packet['nr_tb_crc_pass'] is True and
            packet['code_block_crc_errors']==[0,0,0] and sha(actual)==sha(expected), 'CHUNK_CONTENT', i)
    with patch.object(application, 'media_validate', native_media.validate):
        assembled = application.assemble(offline, decoded)
    application.verify(offline)
    print('所有區塊 CRC／內容與完整影片 SHA 通過。建立獨立收發入口…', flush=True)
    import acquisition
    binding_path = acquisition.prepare(plan_root/'plan.json', root/'acquisition')
    # Exercise compiled plan guards for EVERY wire index, never execute-reviewed.
    layouts=[]
    for i in range(size['chunks']):
        name=f'LAYOUT_C{i}'
        p=acquisition.offline_layout(binding_path,i,root/'layouts'/name,name)
        layouts.append(descriptor(p/'ACQUISITION_CONFIG.json'))
        if (i+1)%10==0 or i+1==size['chunks']:
            print(f"Host compiled layout {i+1}/{size['chunks']} 通過",flush=True)
    result = dict(contract='HELIX_OPERATOR_MP4_PACKAGE_V1', status='HOST_READY_LIVE_NOT_RUN',
        application_plan=descriptor(plan_root/'plan.json'), acquisition_binding=descriptor(binding_path),
        offline_manifest=descriptor(offline/'manifest.json'), offline_summary=descriptor(decoded/'summary.json'),
        offline_assembly=descriptor(assembled/'FILE_RECEIPT.json'), layouts=layouts,
        source_pins=[descriptor(HERE/name) for name in ('demo_cli.py','acquisition.py','parent.py',
            'coordinator.py','manager_observer.py','resource_lease.py','observation_gate.py',
            'viewer.py','run_native.sh','helix-demo')]+[descriptor(REPO/'scripts/helix_host/native_media.py')],
        sizing=size, actual_rf_tx=0, board_commands=0, live_qualification='NOT_RUN',
        flow='each chunk: original 1 priming + 1 measured + dual ILA; after all captures one MATLAB batch, assemble, verify, play')
    put(root/'PACKAGE.json',result);seal(root/'PACKAGE.json')
    check_package(root)
    report(dict(status=result['status'], package=str(root), **size))


def check_package(root):
    root=Path(root).resolve()
    p=sealed(root/'PACKAGE.json')
    require(p['contract']=='HELIX_OPERATOR_MP4_PACKAGE_V1' and p['status']=='HOST_READY_LIVE_NOT_RUN', 'PACKAGE_CONTRACT', root)
    for d in p['source_pins']+p['layouts']+[p[k] for k in ('application_plan','acquisition_binding','offline_manifest','offline_summary','offline_assembly')]:
        check_desc(d)
    import acquisition
    b=acquisition.validate_binding(p['acquisition_binding']['path'])
    require(b['application_plan']==p['application_plan'] and b['total_chunks']==p['sizing']['chunks'] and
            len(p['layouts'])==b['total_chunks'], 'PACKAGE_PLAN_BINDING', root)
    r, receipt, media=application.verify(Path(p['offline_manifest']['path']).parent)
    require(descriptor(r)==p['offline_assembly'] and receipt['unique_chunks']==b['total_chunks'], 'PACKAGE_OFFLINE_RECEIPT', r)
    return p,b


def stage_run(args):
    require(sys.stdin.isatty(), 'NATIVE_TERMINAL_REQUIRED', 'Run this command in your Ubuntu terminal')
    require(args.boot=='e81' and args.ota and len(args.session)>=6 and 'PENDING' not in args.session,
        'OPERATOR_SETUP_REQUIRED', '--boot e81 --ota --session YOUR_CURRENT_BOOT_SESSION')
    package,binding=check_package(args.package)
    import parent as q
    import manager_observer as mo
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    batch=f'MP4_{stamp}_{uuid.uuid4().hex[:6]}'
    root=new_root(REPO/'results/mp4_operator_runs'/batch)
    proposal=q.prepare(package['acquisition_binding']['path'],
        q.TASK_ROOT/'worker_adapter_001/SOURCE_IDENTITY.json',root/'proposal',batch)
    p,_=q.validate_proposal(proposal);total=len(p['chunks'])
    policy=dict(contract='HELIX_FINITE_FILE_ATTEMPTS_POLICY_V1',coordinator=descriptor(HERE/'coordinator.py'),
        proposal=descriptor(proposal),order=list(range(total)),retry=0,
        continue_on=['timeout_no_data','timeout_partial','CRC_FAIL','TARGET_IDENTITY_FAIL'],
        stop_on=['control_failure','cleanup_failure','invalid_usage_or_evidence','live_owner_remaining'],
        decode='AFTER_ALL_ACQUISITIONS_ONE_CANONICAL_MATLAB_PROCESS',
        observation='Original dual ILA per chunk',assembly='All chunks CRC and TB identity plus complete file SHA required')
    put(root/'EXECUTION_POLICY.json',policy)
    put(root/'CURRENT_PHYSICAL_SETUP.json',dict(contract='HELIX_CURRENT_OTA_SETUP_V1',mode='OTA',
        evidence_kind='OPERATOR_COMMAND_ATTESTATION', antenna_model='VERT2450_OPERATOR_ATTESTED',
        separation_m=args.distance_m,actual_external_attenuation_db=None,
        historical_metadata_override='Inherited numerical plan includes historical conducted labels; current topology is OTA. No conducted 10 dB claim.'))
    put(root/'USER_APPROVAL_RECORD.json',dict(source='DIRECT_NATIVE_OPERATOR_COMMAND',argv=sys.argv,
        recorded_utc=dt.datetime.now(dt.timezone.utc).isoformat(),budget=p['budget'],session=args.session,
        semantics='Operator requests exactly one complete file attempt, no automatic retry; asserts e81 boot, OTA, exclusive board, dedicated network and UART.'))
    a=load(root/'proposal/AUTHORIZATION_INACTIVE.json')
    a.update(execution_authorized=True,live_execution_authorized=True,status='LIVE_AUTHORIZED',
        approved_budget=p['budget'],approved_observer_budget=dict(input_ila_arms=total,input_ila_collects=total,
            frequency_ila_arms=total,frequency_ila_collects=total,rearm=0,retry=0),
        session_id=args.session,operator=os.environ.get('USER','lab609'),
        expires_utc=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(hours=4)).strftime('%Y-%m-%dT%H:%M:%SZ'),
        uart_log=str(root/'UART_CURRENT_SESSION.log'),**{f:True for f in q.FLAGS},
        user_approval=descriptor(root/'USER_APPROVAL_RECORD.json'), execution_policy=descriptor(root/'EXECUTION_POLICY.json'),
        execution_coordinator=descriptor(HERE/'coordinator.py'),physical_setup=descriptor(root/'CURRENT_PHYSICAL_SETUP.json'),
        package=descriptor(args.package.resolve()/'PACKAGE.json'),
        ila_arms=2*total,ila_collects=2*total,ila_chunk_indices=list(range(total)),**mo.source_descriptors(),
        playback_authorized=True,measured_adc_safety_margin=None)
    put(root/'AUTHORIZATION_APPROVED.json',a)
    put(root/'OPERATOR_RUN.json',dict(batch_id=batch,output_root=p['output_root'],package=a['package'],budget=p['budget']))
    print(f"本次 {total} 塊，各試一次，無重傳；預估收發與 ILA {package['sizing']['estimated_capture_and_ila_minutes']} 分鐘。",flush=True)
    print(f'操作紀錄：{root}\n接收結果：{p["output_root"]}',flush=True)
    # No shell interpolation of operator paths/values; sudo reads only local TTY.
    return subprocess.call(['bash',str(HERE/'run_native.sh'),str(root)],cwd=REPO)


def main():
    ap=argparse.ArgumentParser(description='HELIX QPSK 完整檔案展示；media/prepare/check/replay 不發射 RF。')
    sub=ap.add_subparsers(dest='mode',required=True)
    p=sub.add_parser('inspect',help='檔案大小、區塊數與等待時間估算');p.add_argument('--input',required=True,type=Path)
    p=sub.add_parser('media',help='製作 30 秒 480p 有聲 MP4；輸入須含聲音且至少 30 秒')
    p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--crf',type=int,choices=range(18,41),default=34)
    p=sub.add_parser('prepare',help='事前產生波形、每塊 fresh decode、完整 SHA／影音與 compiled layout 驗證；不發射 RF')
    p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    p=sub.add_parser('check',help='核對準備包，無硬體操作');p.add_argument('--package',required=True,type=Path)
    p=sub.add_parser('receive',help='現場實際收發一次，完成後自動播放；由操作者在原生終端機執行')
    p.add_argument('--package',required=True,type=Path);p.add_argument('--session',required=True)
    p.add_argument('--boot',required=True,choices=['e81']);p.add_argument('--ota',required=True,action='store_true')
    p.add_argument('--distance-m',type=float)
    p=sub.add_parser('replay',help='只播放指定已完成 RF 批次，不重新收發')
    p.add_argument('--batch',type=Path,default=LAST_BATCH)
    args=ap.parse_args()
    if args.mode=='inspect':report(sizing(args.input))
    elif args.mode=='media':make_media(args)
    elif args.mode=='prepare':prepare(args)
    elif args.mode=='check':
        p,b=check_package(args.package);report(dict(status='PACKAGE_INTEGRITY_PASS',live_qualification='NOT_RUN_FOR_THIS_PACKAGE',**p['sizing']))
    elif args.mode=='receive':return stage_run(args)
    else:
        receipts=REPO/'results/mp4_playback'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
        return subprocess.call(['/usr/bin/python3','-B',str(HERE/'viewer.py'),'--batch',str(args.batch.resolve()),
            '--receipt-dir',str(receipts),'--autoplay'])
    return 0


if __name__=='__main__':
    try: raise SystemExit(main())
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        print('STOP: '+str(exc),file=sys.stderr);raise SystemExit(2)
