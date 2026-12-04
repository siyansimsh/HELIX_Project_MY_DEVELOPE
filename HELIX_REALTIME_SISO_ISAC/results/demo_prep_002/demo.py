"""Bounded, mixed-grid P3 session. Without --boot-dir only the loopback shim is reachable."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import getpass
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
V1 = HERE.parent/'demo_prep_001'
sys.path.insert(0,str(V1))
from tdm import PROFILE, SUB, CameraIngress, DashboardService, P3_SESSION, rd, publish_rd
from helix_isac.capture.p3.emulator import P3BoardEmulator
from helix_isac.capture.p3.session import chunk_plan
from helix_isac.capture.p3.tdm_grid import bind
from helix_isac.capture.p3.tdm_limits import limits
from helix_isac.communication.encoded import job_transactions
from helix_isac.communication.encoder_session import EncoderBudget, RuntimeEncoderSession, validate_encoded_job
from helix_isac.communication.rolling_decoder import RollingDecoderSession
from helix_isac.storage import atomic_bytes, atomic_json, checked, descriptor, load

BUILD = HERE/'native_003'
now = time.monotonic_ns


def make_native_config(root, settings, deadline, auth=None):
    budget = settings['limits']
    c = dict(schema='HELIX_P3_CONTINUOUS_SESSION_V1',mode=settings['mode'],run_id=settings['run_id'],
             plan=descriptor(chunk_plan()),max_seconds=budget['seconds'],max_grids=budget['total_grids'],
             input=dict(kind='STATIC',waveforms=[settings['waveform']],repeat=1),
             policy=dict(priming='NO_PRIMING_BURST',rx_flush_per_grid=False,fragmenter_wait_per_grid=False),
             burst_drain=True,replay_copies=budget['sensing_copies'],tdm=budget,tdm_deadline_ns=deadline)
    if auth:
        c.update(authorization=descriptor(auth),session_id=settings['session_id'],boot_sha256=settings['boot_sha256'])
    path = root/'P3_SESSION_CONFIG.json'
    atomic_json(path,c)
    return path


def physical_auth(root, cfg):
    gate = load(checked(cfg['boot_gate']))
    tool = SUB/'scripts/p3-session'
    argv = [sys.executable,'-B',tool,'authorize','--output',root/'RF_AUTH.json','--run-id',cfg['run_id'],
            '--session-id',gate['session'],'--operator',getpass.getuser(),'--card-readback',checked(cfg['k1'])]
    b = cfg['limits']
    subprocess.run(argv+['--max-seconds',str(b['seconds']),'--max-grids',str(b['total_grids']),'--demo-bounds',
                         str(b['sensing_bursts']),str(b['communication_tbs']),str(b['sensing_copies'])],check=True)
    # Same host NIC, MTU, UDP port, and preload checks as the original physical entry point.
    issues = runpy.run_path(str(tool))['preflight_host']()
    if issues:
        raise RuntimeError('host preflight: '+', '.join(issues))
    return root/'RF_AUTH.json'


class NativeEnded(Exception):
    """The native process closed at a bound or STOP before admitting the pending job."""


class Radio:
    def __init__(self, root, cfg, deadline, auth, board):
        self.root = root
        self.index = 0
        path = make_native_config(root,cfg,deadline,auth)
        self.sha = descriptor(path)['sha256']
        release = load(checked(cfg['build']))
        if release['status'] != 'PASS' or release.get('tdm_abi') != 2:
            raise ValueError('requires mixed-grid build')
        binary = checked(release['binary'])
        env = dict(os.environ)
        if board:
            env.update(LD_PRELOAD=str(checked(release['shim'])),HELIX_P3_OFFLINE_SHIM_MAP=board.shim_map)
        self.log = (root/'native.log').open('x')
        try:
            self.proc = subprocess.Popen([binary,'--offline-shim' if board else '--physical',path],cwd=SUB,env=env,
                                         stdout=self.log,stderr=subprocess.STDOUT,start_new_session=True)
        except BaseException:
            self.log.close()
            raise

    def wait_for(self, path):
        while not path.exists():
            if self.proc.poll() is not None:
                # Native atomically publishes before exiting, including the final accepted burst.
                if path.exists():
                    break
                if self.proc.returncode:
                    terminal = self.root/'p3_run/P3_SESSION_RECEIPT.json'
                    if terminal.is_file():
                        record = load(terminal)
                        if record.get('first_error'):
                            raise RuntimeError(record['first_error'])
                    raise RuntimeError(f'native exit {self.proc.returncode}; see {self.log.name}')
                raise NativeEnded()
            time.sleep(.002)

    def capture(self, role, wave, **binding):
        i = self.index+1
        job = dict(schema='P3_TDM_JOB_V2',index=i,role=role,config_sha256=self.sha,waveform=wave,**binding)
        atomic_json(self.root/f'JOB_{i}.json',job)
        receipt = self.root/'p3_run'/f'Burst_{i}'/'BURST.json'
        self.wait_for(receipt)
        self.index=i
        return receipt

    def end(self):
        atomic_json(self.root/'END.json',dict(completed_jobs=self.index,config_sha256=self.sha))

    def close(self):
        if self.proc.poll() is None:
            (self.root/'STOP_REQUEST.json').touch(exist_ok=True)
        try:
            self.proc.wait(timeout=40)
        finally:
            self.log.close()


class Products:
    def __init__(self, root, config, decoder, start):
        self.root,self.config,self.decoder,self.start=root,config,decoder,start
        self.settings=load(config)
        self.latest_frame=self.latest_rd=None
        self.number=self.frames=self.maps=0
        self.publications=[]
        self.failed_frames=set()

    def publish(self, receipt, txn=None):
        began=now()
        b=load(receipt)
        i=int(b['burst'])
        n=int(b['replay_copies'])
        event=dict(role=b['role'],name=f"{b['role']}_{i:04d}",aperture=n,state=b['status'],w0_ordinal=0,
                   receipt=descriptor(receipt),capture_end_ns=int(b['capture_end_ns']))
        if b['role']=='SENSE':
            target=self.root/'maps'/event['name']
            publish_rd(receipt.parent,target,n,self.settings['polarity_enabled'],True,None)
            self.latest_rd=descriptor(target/'POLARITY.json')
            self.maps+=1
        else:
            frame=txn['frame']['frame_id']
            event.update(frame_id=frame,chunk=txn['chunk_index'],chunks=txn['total_chunks'])
            if b['status']=='PARTIAL' or frame in self.failed_frames:
                self.failed_frames.add(frame)
                event['delivery']='PARTIAL_HOLD' if b['status']=='PARTIAL' else 'FRAME_GAP_HOLD'
            else:
                index=self.decoder.submitted
                atomic_json(self.root/'decode_inputs'/f'{index:04d}.json',dict(receipt=event['receipt'],burst=i))
                source,_=bind(self.config,index)
                self.decoder.publish(source)
                obs=self.decoder.collect()
                event.update(crc=bool(obs.crc_pass),rx_tb_sha=obs.tb_sha256)
                if obs.jpeg is not None:
                    target=self.root/'frames'/f'{obs.frame_id:06d}.jpg'
                    atomic_bytes(target,obs.jpeg)
                    self.latest_frame=descriptor(target)
                    if self.latest_frame['sha256']!=txn['frame']['jpeg_sha256']:
                        raise ValueError('received JPEG differs from admitted camera frame')
                    event['delivery']='FRAME_COMPLETE'
                    self.frames+=1
                elif not obs.crc_pass:
                    self.failed_frames.add(frame)
                    event['delivery']='CRC_GAP_HOLD'
                else:
                    event['delivery']='ASSEMBLING'
        self.event(event,began)

    def event(self,event,began):
        self.number+=1
        event.update(number=self.number,frame=self.latest_frame,rd=self.latest_rd,elapsed_s=(now()-self.start)/1e9,
                     product_start_ns=began,product_end_ns=now(),scope=self.settings['mode'],
                     boot_gate=self.settings.get('boot_gate'),polarity_enabled=self.settings['polarity_enabled'])
        path=self.root/'events'/f'{self.number:04d}.json'
        atomic_json(path,event)
        atomic_json(self.root/'LATEST.json',descriptor(path))
        self.publications.append(dict(number=self.number,role=event['role'],state=event['state'],published_ns=now()))



def encode(ingress, encoder, fixtures, cycle, root):
    start=now()
    if fixtures:
        # The producer honours the same 20-fps ingress contract as the browser camera.
        while now()-ingress.last_accept_ns < 50_000_000:
            time.sleep(.002)
        ingress.submit(fixtures[cycle].read_bytes(),source_id='tdm-v2-fixture',frame_id=cycle+1,
                       camera_unix_ns=time.time_ns(),camera_performance_ms=now()/1e6)
    frame=ingress.take_pending()
    if frame is None:
        return 'NO_INPUT_HOLD'
    try:
        encoder.publish(frame)
    except EncoderBudget:
        return 'TB_BUDGET_HOLD'
    job=encoder.collect()
    txns=job_transactions(validate_encoded_job(job)['job'])
    atomic_json(root/'encode_times'/f'{cycle:04d}.json',
                dict(cycle=cycle,start_ns=start,end_ns=now(),frame_id=txns[0]['frame']['frame_id'],tbs=len(txns)))
    return job,txns


def run(a):
    root=a.output.resolve()
    sense_limit=a.max_sense if a.max_sense is not None else a.cycles*a.sensing_per_frame
    comm_limit=a.max_tbs if a.max_tbs is not None else a.cycles
    grid_limit=a.max_grids if a.max_grids is not None else sense_limit*a.windows+2*comm_limit
    budget=limits(sense_limit,comm_limit,a.windows,grid_limit,a.max_seconds)
    if (not root.is_relative_to(SUB/'results') or not 1<=a.cycles<=256 or
            a.jpeg and len(a.jpeg)!=a.cycles or not 0<a.camera_wait<=900):
        raise ValueError('fresh results directory, 1..256 cycles and one fixture per cycle required')
    cfg=dict(schema='P3_TDM_HOST_V2',mode='PHYSICAL_CONDUCTED' if a.boot_dir else 'OFFLINE_SHIM',
             run_id='TDM2_'+str(time.time_ns()),cycles=a.cycles,sensing_per_frame=a.sensing_per_frame,
             limits=budget,waveform=descriptor(rd.historical_tx()),polarity_enabled=a.correct,
             build=descriptor(BUILD/'BUILD_RECEIPT.json'))
    if a.boot_dir:
        if a.jpeg or a.miss_slot or not sys.stdin.isatty():
            raise ValueError('physical demo requires live ingress, a terminal and no fault injection')
        g=a.boot_dir/'BOOT_GATE/BOOT_GATE.json'
        k=a.boot_dir/'put_K1.json'
        gate=load(g)
        if (gate['verdict']!='PASS' or gate['image'] not in ('P3PDU','P3PDUA') or
                gate['boot_sha256']!=load(k)['boot_sha256']):
            raise ValueError('current boot quality PASS and matching card K1 required')
        checked(gate['receipt'])
        cfg.update(boot_gate=descriptor(g),k1=descriptor(k),boot_sha256=gate['boot_sha256'],session_id=gate['session'])
    root.mkdir(parents=True,exist_ok=False)
    config=root/'TDM_CONFIG.json'
    atomic_json(config,cfg)
    start=now()
    result=dict(mode=cfg['mode'],config=descriptor(config),started_ns=start,status='STARTING')
    try:
        with ExitStack() as stack:
            products=None
            enc=RuntimeEncoderSession(PROFILE,root/'encoder',max_frames=a.cycles,max_tbs=comm_limit,tdm_stream=True)
            stack.callback(enc.close)
            dec=RollingDecoderSession(None,root/'decoder',p3_tdm_config=config)
            stack.callback(dec.close)
            if a.jpeg:
                ingress=CameraIngress(root/'fixture_ingress')
            else:
                service=DashboardService(root/'ingress',mode=P3_SESSION,session_id=cfg['run_id'])
                stack.callback(service.close)
                service.pipeline.camera.connect_p3(cfg['mode'])
                service.start()
                ingress=service.pipeline.camera
                print(f'Camera ingress {service.origin}  {root}/ingress/CREDENTIALS.json',flush=True)
            # Warm both MATLAB processes before the single-use authorization starts its clock.
            with ThreadPoolExecutor(2) as warm:
                first=warm.submit(enc.start)
                second=warm.submit(dec.start)
                first.result(); second.result()
            if not a.jpeg:
                camera_end=now()+int(a.camera_wait*1e9)
                while not ingress.status()['pending'] and now()<camera_end:
                    if (root/'STOP_REQUEST.json').exists():
                        raise InterruptedError('STOP while waiting for camera')
                    time.sleep(.05)
            if (root/'STOP_REQUEST.json').exists():
                raise InterruptedError('STOP before authorization')
            auth=physical_auth(root,cfg) if a.boot_dir else None
            deadline=now()+a.max_seconds*1_000_000_000
            board=None if auth else stack.enter_context(P3BoardEmulator(root,faults={'miss_window_slots':a.miss_slot}))
            radio=Radio(root,cfg,deadline,auth,board)
            stack.callback(radio.close)
            products=Products(root,config,dec,start)
            # The persistent workers share one evidence volume with the receive path.
            # Complete each durable stage before starting the next write-heavy stage.
            try:
                for i in range(a.cycles):
                    if radio.proc.poll() is not None:
                        break
                    if (root/'STOP_REQUEST.json').exists() or now()>=deadline:
                        break
                    for _ in range(a.sensing_per_frame):
                        products.publish(radio.capture('SENSE',cfg['waveform']))
                    if (root/'STOP_REQUEST.json').exists() or now()>=deadline:
                        break
                    encoded=encode(ingress,enc,a.jpeg,i,root)
                    if isinstance(encoded,str):
                        products.event(dict(role='CAMERA',name=f'CAM_{i+1:04d}',state=encoded),now())
                        continue
                    job,txns=encoded
                    for txn in txns:
                        child=radio.capture('COMM',txn['tx_waveform'],encoded=descriptor(job),chunk=txn['chunk_index'])
                        products.publish(child,txn)
                        if load(child)['status']=='PARTIAL':
                            break
            except NativeEnded:
                pass
            except BaseException:
                (root/'STOP_REQUEST.json').touch(exist_ok=True)
                raise
            radio.end()
            if radio.proc.wait(timeout=40):
                raise RuntimeError('native fault; see p3_run/P3_SESSION_RECEIPT.json')
            enc.finish()
            dec.finish()
            record=root/'p3_run/P3_SESSION_RECEIPT.json'
            rc=load(record)
            result.update(status=rc['status'],end_reason=rc['end_reason'],native=descriptor(record),
                          usage=rc['usage'],jpeg_frames=products.frames,rd_maps=products.maps,events=products.number,
                          crc_pass=dec.crc_pass_count,crc_gaps=dec.crc_gap_count)
    except BaseException as exc:
        result.update(status='STOPPED' if isinstance(exc,(KeyboardInterrupt,InterruptedError)) else 'FAILED',
                      error=f'{type(exc).__name__}: {exc}')
        raise
    finally:
        if products is not None:
            timeline=root/'PUBLICATIONS.json'
            atomic_json(timeline,dict(clock='CLOCK_MONOTONIC',events=products.publications))
            result.update(publications=descriptor(timeline),
                          partial_bursts=sum(e['state']=='PARTIAL' for e in products.publications))
        native_record=root/'p3_run/P3_SESSION_RECEIPT.json'
        if native_record.is_file():
            record=load(native_record)
            result.update(native=descriptor(native_record),usage=record.get('usage'),end_reason=record.get('end_reason'))
            if record['status']=='FAULT':
                result.update(status='FAULT',first_error=record['first_error'],cleanup_error=record['cleanup_error'],
                              end_reason=record['first_error'] or record['cleanup_error'] or 'FAULT')
        result.update(finished_ns=now(),wall_s=(now()-start)/1e9)
        atomic_json(root/'TDM_RECEIPT.json',result)
    return result


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--cycles',type=int,required=True)
    p.add_argument('--windows',type=int,choices=(16,64),default=16)
    p.add_argument('--sensing-per-frame',type=int,choices=(1,2,3,4),default=1)
    p.add_argument('--max-sense',type=int)
    p.add_argument('--max-tbs',type=int)
    p.add_argument('--max-grids',type=int)
    p.add_argument('--max-seconds',type=int,required=True)
    p.add_argument('--camera-wait',type=float,default=20)
    p.add_argument('--correct',action='store_true')
    p.add_argument('--jpeg',type=Path,action='append')
    p.add_argument('--miss-slot',type=int,action='append',default=[],help='offline only, cumulative RF slot, one-based')
    p.add_argument('--boot-dir',type=Path)
    return p


if __name__=='__main__':
    print(run(parser().parse_args()))
