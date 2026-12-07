"""Extensions for the bounded V2 controller. The V2 native and entry points remain separate."""
import hashlib
import importlib.util
import os
from pathlib import Path
import threading
import time

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'demo_prep_002'
spec=importlib.util.spec_from_file_location('tdm_v2_controller',OLD/'demo.py')
v2=importlib.util.module_from_spec(spec);spec.loader.exec_module(v2)
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from helix_isac.communication.rolling_decoder import RollingDecoderSession
from helix_isac.communication.encoder_session import EncoderBudget,validate_encoded_job
from helix_isac.communication.encoded import job_transactions
from packed import legacy_view
from packed import bind
from polarity import compute
import numpy as np
now=time.monotonic_ns

class CameraGate:
    def __init__(self,camera):
        self.camera=camera
        self.lock=threading.Lock()
        self.ready=threading.Event();self.preview=threading.Event()
    def __getattr__(self,key):return getattr(self.camera,key)
    def activate(self,ready_path,record):
        with self.lock:
            self.deadline=record['deadline_ns']
            atomic_json(ready_path,record)
            self.ready.set()

    def submit(self,jpeg,**identity):
        with self.lock:
            admitted=self.ready.is_set()
        if admitted and identity['source_id']!='tdm-file-preview':
            if now()>=self.deadline:raise ValueError('session deadline')
            return self.camera.submit(jpeg,**identity)
        # A browser can preview before authorization. Its bytes do not occupy a TX queue slot.
        import io
        from PIL import Image
        with Image.open(io.BytesIO(jpeg)) as sample:
            if sample.format!='JPEG':raise ValueError('JPEG preview required')
            sample.verify()
        self.preview.set()
        return dict(source_id=identity['source_id'],frame_id=identity['frame_id'],
                    jpeg_sha256=hashlib.sha256(jpeg).hexdigest(),state='PREVIEW_ONLY')

class Decoder(RollingDecoderSession):
    def __init__(self,config,root,timing):
        self.timing=timing;self.config=config
        super().__init__(None,root,p3_tdm_config=config)

    def bind_source(self,index,source):
        with self.timing.phase('decoder.source_revalidate'):
            bound,upstream=bind(self.config,index,self.root/'w1_cache')
            if bound!=source:raise ValueError('decoder source identity')
            return upstream

    def prepare_accept(self,*args):
        with self.timing.phase('decoder.slot_commit'):
            return super().prepare_accept(*args)

    def acknowledgement(self,*args):
        with self.timing.phase('decoder.ack_prepare'):
            return super().acknowledgement(*args)

    def retire_slot(self,slot):
        with self.timing.phase('decoder.slot_retire'):
            return super().retire_slot(slot)

def packed_rd(folder,out,n,enabled):
    with legacy_view(folder) as view:
        original,corrected,meta=compute(view,n,enabled,conducted=True)
    out.mkdir(parents=True,exist_ok=False)
    meta['burst_receipt']=descriptor(folder/'BURST.json')
    for key,value in [('original',original),('corrected',corrected)]:
        if value is not None:
            path=out/(key+'_dB.npy')
            with path.open('xb') as stream:
                np.save(stream,value,allow_pickle=False);stream.flush();os.fsync(stream.fileno())
            meta[key]['array']=descriptor(path)
    atomic_json(out/'POLARITY.json',meta)

class Products(v2.Products):
    def __init__(self,root,config,decoder,start,timing):
        super().__init__(root,config,decoder,start)
        self.timing=timing

    def publish(self,receipt,txn=None):
        began=now()
        b=load(receipt);idx=int(b['burst']);n=int(b['replay_copies'])
        event=dict(role=b['role'],name=f"{b['role']}_{idx:04d}",aperture=n,state=b['status'],w0_ordinal=0,
                   receipt=descriptor(receipt),capture_end_ns=int(b['capture_end_ns']))
        if b['role']=='SENSE':
            with self.timing.phase('rd.verify_compute_save'):
                target=self.root/'maps'/event['name']
                packed_rd(receipt.parent,target,n,self.settings['polarity_enabled'])
                self.latest_rd=descriptor(target/'POLARITY.json')
            self.maps+=1
        else:
            frame=txn['frame']['frame_id']
            event.update(frame_id=frame,chunk=txn['chunk_index'],chunks=txn['total_chunks'])
            if b['status']=='PARTIAL' or frame in self.failed_frames:
                event['delivery']='PARTIAL_HOLD' if b['status']=='PARTIAL' else 'FRAME_GAP_HOLD'
                self.failed_frames.add(frame)
            else:
                index=self.decoder.submitted
                with self.timing.phase('decoder.source_verify'):
                    atomic_json(self.root/'decode_inputs'/f'{index:04d}.json',dict(receipt=event['receipt'],burst=idx))
                    source,_=bind(self.config,index,self.decoder.root/'w1_cache')
                with self.timing.phase('decoder.slot_prepare_publish'):
                    self.decoder.publish(source)
                with self.timing.phase('decoder.wait_validate_ack'):
                    obs=self.decoder.collect()
                worker=load(self.decoder.slot_root(index)/'analysis/split7_2x/PERSISTENT_EVENTS.json')
                with self.timing.phase('decoder.worker_receipt'):
                    self.timing.emit('worker_clock',worker=worker,ordinal=index)
                event.update(crc=bool(obs.crc_pass),rx_tb_sha=obs.tb_sha256)
                if obs.jpeg is not None:
                    with self.timing.phase('jpeg.write_verify'):
                        target=self.root/'frames'/f'{obs.frame_id:06d}.jpg'
                        atomic_bytes(target,obs.jpeg);self.latest_frame=descriptor(target)
                        if self.latest_frame['sha256']!=txn['frame']['jpeg_sha256']:raise ValueError('JPEG identity')
                    event['delivery']='FRAME_COMPLETE';self.frames+=1
                elif not obs.crc_pass:
                    self.failed_frames.add(frame);event['delivery']='CRC_GAP_HOLD'
                else:event['delivery']='ASSEMBLING'
        self.event(event,began)

    def event(self,event,began):
        self.number+=1
        event.update(number=self.number,frame=self.latest_frame,rd=self.latest_rd,elapsed_s=(now()-self.start)/1e9,
               product_start_ns=began,product_end_ns=now(),scope=self.settings['mode'],
               boot_gate=self.settings.get('boot_gate'),polarity_enabled=self.settings['polarity_enabled'])
        path=self.root/'events'/f'{self.number:04d}.json'
        with self.timing.phase('event.persist'):
            atomic_json(path,event)
        with self.timing.phase('latest.rename_and_sync'):
            tmp=self.root/'.latest-next'
            tmp.symlink_to(path.relative_to(self.root));os.replace(tmp,self.root/'LATEST.json')
            fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
        self.publications.append(dict(number=self.number,role=event['role'],state=event['state'],published_ns=now()))

def encode(ingress,encoder,fixtures,cycle,root,timing,run_id):
    start=now()
    if fixtures:
        while now()-ingress.last_accept_ns<50_000_000:time.sleep(.002)
        ingress.submit(fixtures[cycle].read_bytes(),source_id='tdm-v2-fixture',frame_id=cycle+1,
                       camera_unix_ns=time.time_ns(),camera_performance_ms=now()/1e6)
    frame=ingress.take_pending()
    if frame is None:return 'NO_INPUT_HOLD'
    try:
        with timing.phase('encoder.slot_prepare_admit'):encoder.publish(frame)
    except EncoderBudget:return 'TB_BUDGET_HOLD'
    identity=load(frame)
    if identity['source_id']=='tdm-file-producer':
        atomic_json(root/'taken'/f"{identity['camera_frame_id']:06d}.json",dict(run_id=run_id,
                    source_id=identity['source_id'],jpeg_sha256=identity['jpeg_sha256'],taken_ns=now()))
    with timing.phase('encoder.wait_verify_ack'):job=encoder.collect()
    with timing.phase('encoder.verify_source'):
        record=validate_encoded_job(job)
        txns=job_transactions(record['job'])
    atomic_json(root/'encode_times'/f'{cycle:04d}.json',dict(cycle=cycle,start_ns=start,end_ns=now(),
                frame_id=txns[0]['frame']['frame_id'],tbs=len(txns)))
    return job,txns
