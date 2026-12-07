"""V2.3 bounded mixed-grid demo. An omitted --boot-dir selects localhost."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import os
from pathlib import Path
import sys
import threading
import time
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'demo_prep_002c'))
sys.path.insert(0,str(D.parent/'demo_prep_002b'))
from controller import (v2, HERE, Products, Decoder, CameraGate, encode, checked, descriptor, load, atomic_json)
from exchange import SessionTiming as Telemetry
from workers import FastEncoder, FastDecoder
from comm_group import GroupProducts
from system_state import snapshot
from camera_web import install_ready_endpoint

BUILD=D/'native'
SUB,rd,limits=v2.SUB,v2.rd,v2.limits
RuntimeEncoderSession,PROFILE=v2.RuntimeEncoderSession,v2.PROFILE
CameraIngress,DashboardService,P3_SESSION=v2.CameraIngress,v2.DashboardService,v2.P3_SESSION
P3BoardEmulator,physical_auth,NativeEnded=v2.P3BoardEmulator,v2.physical_auth,v2.NativeEnded
now=time.monotonic_ns
class Radio(v2.Radio):
    def __init__(self,root,cfg,deadline,auth,board):
        if load(checked(cfg['build'])).get('comm_group_abi')!=1:raise ValueError('requires V2.3 COMM group binary')
        super().__init__(root,cfg,deadline,auth,board)

    def capture(self,role,wave,**binding):
        self.capture_name='CAPTURE.ready.json' if role=='COMM' else 'BURST.json'
        receipt=super().capture(role,wave,**binding)
        return receipt.with_name(self.capture_name)

    def wait_for(self,path):
        super().wait_for(path.with_name(self.capture_name))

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
             limits=budget,waveform=descriptor(rd.historical_tx()),polarity_enabled=a.correct,storage_format="P3_IQ_PACK_V1",
             comm_persistence='P3_COMM_GROUP_V1',encoder_schedule=a.encoder_schedule,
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
    result=dict(mode=cfg['mode'],config=descriptor(config),version="2.3",started_ns=start,status='STARTING')
    products=None
    try:
        with ExitStack() as stack:
            timing=stack.enter_context(Telemetry(root))
            atomic_json(root/'HOST_START.json',snapshot())
            products=None
            enc=FastEncoder(PROFILE,root/'encoder',max_frames=a.cycles,max_tbs=comm_limit,tdm_stream=True)
            stack.callback(enc.close)
            dec=FastDecoder(config,root/'decoder',timing)
            stack.callback(dec.close)
            gate=None
            if a.jpeg:
                ingress=CameraIngress(root/'fixture_ingress')
            else:
                service=DashboardService(root/'ingress',mode=P3_SESSION,session_id=cfg['run_id'])
                stack.callback(service.close)
                service.pipeline.camera.connect_p3(cfg['mode'])
                gate=CameraGate(service.pipeline.camera)
                service.pipeline.camera=gate
                install_ready_endpoint(service,gate)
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
                while not gate.preview.is_set() and now()<camera_end:
                    if (root/'STOP_REQUEST.json').exists():
                        raise InterruptedError('STOP while waiting for camera')
                    time.sleep(.05)
                if not gate.preview.is_set():raise TimeoutError('camera preview before authorization')
            if (root/'STOP_REQUEST.json').exists():
                raise InterruptedError('STOP before authorization')
            auth=physical_auth(root,cfg) if a.boot_dir else None
            deadline=now()+a.max_seconds*1_000_000_000
            old_trace=os.environ.get('HELIX_TDM_SYNC_TRACE')
            os.environ['HELIX_TDM_SYNC_TRACE']=str(root/'native_sync.tsv')
            def restore_trace():
                if old_trace is None:os.environ.pop('HELIX_TDM_SYNC_TRACE',None)
                else:os.environ['HELIX_TDM_SYNC_TRACE']=old_trace
            stack.callback(restore_trace)
            board=None if auth else stack.enter_context(P3BoardEmulator(root,faults={'miss_window_slots':a.miss_slot}))
            radio=Radio(root,cfg,deadline,auth,board)
            stack.callback(radio.close)
            products=GroupProducts(root,config,dec,start,timing)
            ready=dict(run_id=cfg['run_id'],issued_ns=now(),deadline_ns=deadline,
                       authorization=descriptor(auth) if auth else None)
            if gate:gate.activate(root/'CAMERA_READY.json',ready)
            else:atomic_json(root/'CAMERA_READY.json',ready)
            if gate:
                until=min(deadline,now()+int(a.camera_wait*1e9))
                while not ingress.status()['pending'] and now()<until and not (root/'STOP_REQUEST.json').exists() and radio.proc.poll() is None:
                    time.sleep(.02)
            pool=stack.enter_context(ThreadPoolExecutor(max_workers=1,thread_name_prefix='camera-encode'))
            def prepare_camera(cycle,burst,allow_sync=None):
                timing.cycle=cycle+1
                timing.burst=burst
                if now()>=deadline or (root/'STOP_REQUEST.json').exists():return 'NO_INPUT_HOLD'
                with timing.phase('encoder.overlapped_handoff'):
                    with timing.batch('encoder','taken','encode_times'):
                        result=encode(ingress,enc,a.jpeg,cycle,root,timing,cfg['run_id'])
                        if allow_sync is not None:
                            with timing.phase('encoder.defer_sync'):
                                allow_sync.wait()
                        return result
            prepared=None
            try:
                for i in range(a.cycles):
                    timing.cycle=i+1
                    timing.burst=0
                    with timing.phase('cycle'):
                        def capture(role,wave,**binding):
                            timing.burst=radio.index+1
                            with timing.phase(role+'.native_handoff'):
                                return radio.capture(role,wave,**binding)
                        if radio.proc.poll() is not None:
                            break
                        if (root/'STOP_REQUEST.json').exists() or now()>=deadline:
                            break
                        # Start early only if a source is already available. Otherwise preserve the
                        # original opportunity to admit a camera arriving during SENSE.
                        next_comm=radio.index+a.sensing_per_frame+1
                        allow_sync=threading.Event() if a.encoder_schedule=='stagger-sync' else None
                        prepared=(pool.submit(prepare_camera,i,next_comm,allow_sync)
                                  if a.encoder_schedule!='stagger' and (a.jpeg or ingress.status()['pending']) else None)
                        for _ in range(a.sensing_per_frame):
                            try:
                                child=capture('SENSE',cfg['waveform'])
                            finally:
                                if allow_sync is not None:
                                    allow_sync.set()
                            if a.encoder_schedule=='stagger' and prepared is None and (a.jpeg or ingress.status()['pending']):
                                prepared=pool.submit(prepare_camera,i,next_comm)
                            products.publish(child)
                        if (root/'STOP_REQUEST.json').exists() or now()>=deadline:
                            break
                        timing.burst=radio.index+1
                        with timing.phase('encoder.join'):
                            encoded=prepared.result() if prepared is not None else prepare_camera(i,next_comm)
                        if isinstance(encoded,str):
                            products.event(dict(role='CAMERA',name=f'CAM_{i+1:04d}',state=encoded),now())
                            continue
                        job,txns=encoded
                        for txn in txns:
                            child=capture('COMM',txn['tx_waveform'],encoded=descriptor(job),chunk=txn['chunk_index'])
                            products.publish(child,txn)
                            if load(child)['status']=='PARTIAL':
                                break
            except NativeEnded:
                pass
            except BaseException:
                (root/'STOP_REQUEST.json').touch(exist_ok=True)
                raise
            radio.end()
            pool.shutdown(wait=True)
            if prepared is not None:prepared.result()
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
        if products is not None:
            atomic_json(root/'IPC_WAITS.json',dict(encoder=enc.wait_times,decoder=dec.wait_times))
        atomic_json(root/'HOST_END.json',snapshot())
        result['performance']={name:descriptor(root/name) for name in ('HOST_TIMES.jsonl','native_sync.tsv','SYSTEM.jsonl','IPC_WAITS.json','HOST_START.json','HOST_END.json','encoder/MATLAB_WAITS.tsv','decoder/MATLAB_WAITS.tsv') if (root/name).is_file()}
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
    p.add_argument('--encoder-schedule',choices=('overlap','stagger','stagger-sync'),default='overlap')
    p.add_argument('--correct',action='store_true')
    p.add_argument('--jpeg',type=Path,action='append')
    p.add_argument('--miss-slot',type=int,action='append',default=[],help='offline only, cumulative RF slot, one-based')
    p.add_argument('--boot-dir',type=Path)
    return p


if __name__=='__main__':
    print(run(parser().parse_args()))
