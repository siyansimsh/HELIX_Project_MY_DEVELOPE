"""Finite P3 camera/sensing TDM. Each physical leg uses the existing interactive authorization."""
import argparse
from contextlib import ExitStack
import getpass
import os
from pathlib import Path
import subprocess
import sys
import time

from polarity import SUB, publish as publish_rd, rd
from helix_isac.backend.live_dashboard import DashboardService
from helix_isac.capture.contracts import P3_SESSION
from helix_isac.capture.p3.emulator import P3BoardEmulator
from helix_isac.capture.p3.session import write_config
from helix_isac.capture.p3.tdm_grid import bind
from helix_isac.communication.camera import CameraIngress
from helix_isac.communication.encoded import job_transactions
from helix_isac.communication.encoder_session import EncoderBudget, RuntimeEncoderSession, validate_encoded_job
from helix_isac.communication.rolling_decoder import RollingDecoderSession
from helix_isac.storage import atomic_bytes, atomic_json, checked, descriptor, load

RESULTS = SUB / 'results'
P3 = [sys.executable, str(SUB/'scripts/p3-session')]
BUILD = RESULTS/'p3pduA_agc_fix_001/host'
PROFILE = RESULTS/'camera_encode_001/plan/plan.json'


def stop_if_requested(root):
    if (root/'STOP_REQUEST.json').exists():
        raise InterruptedError('operator STOP')


def wait_native(command, env, root, stage):
    with (stage.parent/(stage.name+'.log')).open('x') as log:
        proc = subprocess.Popen(command, cwd=SUB, env=env, stdout=log, stderr=subprocess.STDOUT,
                                start_new_session=True)
        try:
            while proc.poll() is None:
                if (root/'STOP_REQUEST.json').exists() and stage.is_dir():
                    (stage/'STOP_REQUEST.json').touch()
                time.sleep(.02)
        except BaseException:
            # A physical p3-session wrapper creates its run directory before starting native.
            while proc.poll() is None:
                if stage.is_dir():
                    (stage/'STOP_REQUEST.json').touch()
                time.sleep(.02)
            raise
    stop_if_requested(root)
    if proc.returncode:
        raise RuntimeError(f'{stage.name} native exit {proc.returncode}, inspect {log.name}')


def capture(root, cfg, gate, name, wave, copies, faults=None):
    stop_if_requested(root)
    stage = root/name
    run_id = cfg['run_id']+'_'+name
    env = dict(os.environ)
    release = load(BUILD/'BUILD_RECEIPT.json')
    binary = checked(release['binary'])
    start = time.monotonic()
    if gate is not None:
        auth = root/(name+'_AUTH.json')
        print(f'{name}  {copies} copies  TX {wave["sha256"][:12]}', flush=True)
        subprocess.run(P3+['authorize','--output',auth,'--session-id',gate['session'],'--run-id',run_id,
                           '--operator',getpass.getuser(),'--card-readback',cfg['k1']['path'],
                           '--max-seconds','60','--max-grids',str(copies),'--replay-copies',str(copies)],check=True)
        stop_if_requested(root)
        approval = load(auth)
        if approval['boot_sha256'] != gate['boot_sha256'] or approval['session_id'] != gate['session']:
            raise ValueError('boot gate and authorization differ')
        command = P3+['run','--run-dir',stage,'--build',BUILD,'--run-id',run_id,'--authorization',auth,
                      '--grids',str(copies),'--replay-copies',str(copies),'--max-seconds','60','--waveform',wave['path']]
        wait_native(command,env,root,stage)
    else:
        config = write_config(stage,mode='OFFLINE_SHIM',run_id=run_id,max_seconds=60,max_grids=copies,
                              replay_copies=copies,burst_drain=True,waveforms=[wave])
        with P3BoardEmulator(stage,faults=faults) as board:
            env.update(LD_PRELOAD=str(checked(release['shim'])),HELIX_P3_OFFLINE_SHIM_MAP=board.shim_map)
            wait_native([binary,'--offline-shim',config],env,root,stage)
    path = stage/'p3_run/P3_SESSION_RECEIPT.json'
    rec = load(path)
    if (rec['status'] not in ('COMPLETE','PARTIAL') or rec['first_error'] or rec['cleanup_error']
            or rec['rx_enabled_after']!='false' or rec['mode']!=cfg['mode']
            or int(rec['stats']['done32_after'])-int(rec['stats']['done32_before'])!=copies):
        raise RuntimeError(f'{name} {rec["status"]}, see {path}')
    return dict(role=name.split('_')[0], name=name, aperture=copies, receipt=descriptor(path),
                w0_ordinal=0, state=rec['status'], wall_s=time.monotonic()-start)


def run(a):
    root = a.output.resolve()
    if not root.is_relative_to(RESULTS) or not 1 <= a.cycles <= 12:
        raise ValueError('fresh results directory and 1..12 finite camera cycles required')
    if a.jpeg and len(a.jpeg)!=a.cycles:
        raise ValueError('one fixture JPEG per cycle')
    if a.boot_dir and (a.jpeg or a.test_gap_cycle or not sys.stdin.isatty()):
        raise ValueError('physical demo requires interactive RF authorization and live camera')
    gate = None
    mode = 'PHYSICAL_CONDUCTED' if a.boot_dir else 'OFFLINE_SHIM'
    cfg = dict(schema='P3_TDM_HOST_V1',mode=mode,run_id='TDM_'+str(time.time_ns()),cycles=a.cycles,
               sense_windows=a.windows,sensing_per_frame=a.sensing_per_frame,communication_copies=2,polarity_enabled=a.correct,
               waveform=descriptor(rd.historical_tx()),build=descriptor(BUILD/'BUILD_RECEIPT.json'))
    if a.boot_dir:
        gate_path = a.boot_dir/'BOOT_GATE/BOOT_GATE.json'
        gate = load(gate_path)
        k1 = a.boot_dir/'put_K1.json'
        if (gate['verdict']!='PASS' or gate['image'] not in ('P3PDU','P3PDUA')
                or load(k1)['boot_sha256']!=gate['boot_sha256']):
            raise ValueError('current P3PDU/P3PDUA boot gate and matching K1 required')
        checked(gate['receipt'])
        cfg.update(boot_gate=descriptor(gate_path),k1=descriptor(k1))
    root.mkdir(parents=True,exist_ok=False)
    config = root/'TDM_CONFIG.json'
    atomic_json(config,cfg)
    events = []
    latest_frame = latest_rd = None
    terminal = dict(mode=mode,status='RUNNING')
    started = time.monotonic()
    def publish_event(event):
        event.update(number=len(events)+1,elapsed_s=time.monotonic()-started,scope=mode,
                     frame=latest_frame,rd=latest_rd,boot_gate=cfg.get('boot_gate'),polarity_enabled=a.correct)
        p=root/'events'/f'{len(events)+1:04d}.json'
        atomic_json(p,event)
        atomic_json(root/'LATEST.json',descriptor(p))
        events.append(descriptor(p))
    try:
        with ExitStack() as stack:
            enc = RuntimeEncoderSession(PROFILE,root/'encoder',max_frames=a.cycles,max_tbs=12)
            stack.callback(enc.close)
            enc.start()
            dec = RollingDecoderSession(None,root/'decoder',p3_tdm_config=config)
            stack.callback(dec.close)
            dec.start()
            service = None
            if a.jpeg:
                ingress = CameraIngress(root/'fixture_ingress')
            else:
                service = DashboardService(root/'ingress',mode=P3_SESSION,session_id=cfg['run_id'])
                stack.callback(service.close)
                service.pipeline.camera.connect_p3(mode)
                service.start()
                ingress = service.pipeline.camera
                print(f'Camera ingress {service.origin}  credentials {root}/ingress/CREDENTIALS.json',flush=True)
                until = time.monotonic()+a.camera_wait
                while not ingress.status()['pending'] and time.monotonic()<until:
                    stop_if_requested(root)
                    time.sleep(.05)
            for sense_index in range(a.cycles*a.sensing_per_frame+1):
                sense = capture(root,cfg,gate,f'SENSE_{sense_index:02d}',cfg['waveform'],a.windows)
                folder = Path(sense['receipt']['path']).parent
                product = root/'maps'/sense['name']
                publish_rd(folder,product,a.windows,a.correct,True,None)
                latest_rd = descriptor(product/'POLARITY.json')
                publish_event(sense)
                if sense_index==a.cycles*a.sensing_per_frame:
                    break
                if (sense_index+1)%a.sensing_per_frame:
                    continue
                i=sense_index//a.sensing_per_frame
                if a.jpeg:
                    ingress.submit(a.jpeg[i].read_bytes(),source_id='demo-fixture',frame_id=i+1,
                                   camera_unix_ns=time.time_ns(),camera_performance_ms=time.monotonic()*1000)
                frame = ingress.take_pending()
                if frame is None:
                    publish_event(dict(role='CAMERA',name=f'CAM_{i:02d}',state='NO_INPUT_HOLD'))
                    continue
                try:
                    enc.publish(frame)
                except EncoderBudget:
                    publish_event(dict(role='CAMERA',name=f'CAM_{i:02d}',state='TB_BUDGET_HOLD'))
                    continue
                job = enc.collect()
                chunks = job_transactions(validate_encoded_job(job)['job'])
                for j,txn in enumerate(chunks):
                    fault = {'miss_window_slots':[2]} if a.test_gap_cycle==i+1 and j==0 else None
                    child = capture(root,cfg,gate,f'COMM_{i:02d}_{j:02d}',txn['tx_waveform'],2,fault)
                    child.update(frame_id=txn['frame']['frame_id'],chunk=j,chunks=len(chunks))
                    if child['state']=='PARTIAL':
                        child['delivery']='PARTIAL_HOLD'
                        publish_event(child)
                        break
                    idx = dec.submitted
                    stage = Path(child['receipt']['path']).parent.parent
                    atomic_json(root/'decode_inputs'/f'{idx:04d}.json',
                                dict(receipt=child['receipt'],native_config=descriptor(stage/'P3_SESSION_CONFIG.json'),
                                     encoded=descriptor(job),chunk=j))
                    source,_=bind(config,idx)
                    dec.publish(source)
                    obs=dec.collect()
                    child.update(crc=bool(obs.crc_pass),rx_tb_sha=obs.tb_sha256)
                    if obs.jpeg is not None:
                        target=root/'frames'/f'{obs.frame_id:06d}.jpg'
                        atomic_bytes(target,obs.jpeg)
                        latest_frame=descriptor(target)
                        child['delivery']='FRAME_COMPLETE'
                    else:
                        child['delivery']='CRC_GAP_HOLD' if not obs.crc_pass else 'ASSEMBLING'
                    publish_event(child)
                    if not obs.crc_pass:
                        break
            enc.finish()
            dec.finish()
            terminal.update(status='COMPLETE',decoded_frames=dec.delivery.assembler.stats()['frames_complete'],
                            crc_pass=dec.crc_pass_count,crc_gaps=dec.crc_gap_count)
    except BaseException as exc:
        terminal.update(status='STOPPED' if isinstance(exc,(KeyboardInterrupt,InterruptedError)) else 'FAILED',
                        error=f'{type(exc).__name__}: {exc}')
        raise
    finally:
        terminal.update(events=events,wall_s=time.monotonic()-started,config=descriptor(config))
        atomic_json(root/'TDM_RECEIPT.json',terminal)
    return terminal


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--cycles',type=int,default=2)
    p.add_argument('--windows',type=int,choices=[16,64],default=16)
    p.add_argument('--sensing-per-frame',type=int,choices=(1,2,3,4),default=1)
    p.add_argument('--correct',action='store_true')
    p.add_argument('--camera-wait',type=float,default=30)
    p.add_argument('--jpeg',type=Path,action='append',help='offline input fixture')
    p.add_argument('--test-gap-cycle',type=int,help='shim only, miss the second RX window in this communication cycle')
    p.add_argument('--boot-dir',type=Path,help='physical conducted only, after independent review and RF authorization')
    args=p.parse_args()
    run(args)
