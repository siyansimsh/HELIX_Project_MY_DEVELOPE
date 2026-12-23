"""Joint V1: one camera TB, one grid, uploaded once and replayed over the 64 windows of one burst.

The same burst gives the image (receive ordinal 1 decoded) and the Range-Doppler map (all windows,
with this burst's own transmitted grid as the reference). Basis: results/joint_grid_feasibility_20261223_001
REPORT.md section 4. Everything here extends the demo_prep_003 classes; no 003/002x file changes.

Identity: every JOINT burst is checked against its own encoding receipt (native: check_camera_wave plus
JOINT_ONE_TB; Host: joint_reference below). The RD reference is never a constant waveform pin.

Counting (decision 3): one JOINT = 1 SENSE + 1 COMM + sensing_copies grids, in native and Host.
States (A): rd_state and comm_state are separate; consecutive CRC failures count comm_state only.
"""
from collections import deque
from contextlib import ExitStack
import csv
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from base import v23
from controller import load,checked,descriptor,atomic_json,atomic_bytes,compute
from capture import Radio,RollingProducts,InjectionBoard
from comm_group import sync_path
from packed import Packed,cached_window
from proof import seal
from role_budget import RoleBudget
from storage import Retention
from helix_isac.sensing import p3p_replay as rd

SCHEMA='P3_JOINT_V1'
VARIANT='JOINT_V1_A2_AUTH'
# Physical RF environments of the Joint V1 Host (both show the OTA demo panels and keep every burst).
RF_SETUPS=('VERT2450_OTA','CONDUCTED_10DB')
RANGE_M=float(rd.C/(2*rd.NSC*rd.SCS))
AXIS_LABEL='相對直達路徑，cΔτ/2，每格 2.87 m，未做絕對校準'
if f'{RANGE_M:.2f}'!='2.87':raise ValueError('range bin differs from the displayed 2.87 m')
DIRECT_DEFINITION=('t_b = argmax over range bins of |mean over windows of IFFT_subcarrier(matched-filter channel)|^2 '
                   '(ota-fan-rd / demo_prep_003 ota_live.burst_product), integer bin, no sub-bin alignment')
now=time.monotonic_ns


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def reservation(root,burst):
    with (root/'RF_RESERVATIONS.tsv').open() as stream:
        rows=[r for r in csv.DictReader(stream,delimiter='\t') if int(r['burst'])==burst]
    if len(rows)!=1:raise ValueError(f'RF reservation for burst {burst}')
    return rows[0]


def joint_reference(root,folder,candidate=None):
    """This burst's transmitted grid, from four independent records that must agree:
    the native JOB, the native RF reservation, the encoding receipt (chunk 0 of exactly one TB) and
    every received row's tx_waveform. A candidate reference (what the caller is about to use as the
    RD/matched-filter reference) must be the same grid, else 'RD reference identity'."""
    from helix_isac.communication.encoder_session import validate_encoded_job
    from helix_isac.communication.encoded import job_transactions
    root=Path(root);folder=Path(folder)
    b=load(folder/'BURST.json')
    number=int(b['burst'])
    if b['role']!='JOINT' or folder!=root/'p3_run'/f'Burst_{number}':raise ValueError('joint burst identity')
    job_path=root/f'JOB_{number}.json'
    job=load(job_path)
    if (descriptor(job_path)!=dict(b['job'],size_bytes=int(b['job']['size_bytes'])) or job['role']!='JOINT' or
            job['index']!=number or job['chunk']!=0):
        raise ValueError('joint job identity')
    record=validate_encoded_job(checked(job['encoded'],root=root))
    txns=job_transactions(record['job'])
    if len(txns)!=1 or len(record['job']['waveforms'])!=1:raise ValueError('joint burst carries one TB')
    tx=txns[0]
    wave=dict(job['waveform'],size_bytes=int(job['waveform']['size_bytes']))
    if tx['tx_waveform']!=wave or tx['chunk_index']!=0 or tx['total_chunks']!=1:
        raise ValueError('joint encoding receipt identity')
    row=reservation(root,number)
    if (row['role']!='JOINT' or row['wave_sha256']!=wave['sha256'] or row['job_sha256']!=file_sha(job_path) or
            int(row['copies'])!=int(b['replay_copies'])):
        raise ValueError('joint RF reservation identity')
    index=folder/'Grid.index.json'
    if index.is_file():
        pack=Packed(folder)
        for r in pack.rows:
            if dict(r['tx_waveform'],size_bytes=int(r['tx_waveform']['size_bytes']))!=wave:
                raise ValueError('joint received row tx_waveform identity')
    if candidate is not None and (candidate.get('sha256')!=wave['sha256'] or
                                  Path(candidate.get('path',''))!=Path(wave['path'])):
        raise ValueError('RD reference identity')
    return dict(schema=SCHEMA,burst=number,waveform=wave,waveform_sha256=wave['sha256'],
                job=descriptor(job_path),encoded=dict(job['encoded'],size_bytes=int(job['encoded']['size_bytes'])),
                frame_id=tx['frame']['frame_id'],jpeg_sha256=tx['frame']['jpeg_sha256'],
                expected_tb_sha256=tx['expected_tb']['sha256'],tbs=1,replays=int(b['replay_copies']),
                reservation=dict(role=row['role'],copies=int(row['copies']),senses=int(row['senses']),
                                 comms=int(row['comms']),grids=int(row['grids'])))


def bind_joint(config,index,cache=None):
    """packed_grid.bind for a JOINT burst: same DecodeSource (receive ordinal 1), JOINT counts.
    Missing windows are allowed (decision 2) when ordinal 1 itself is present and complete."""
    from helix_isac.communication.decoder_core import DecodeSource
    from helix_isac.communication.encoded import job_transactions
    from helix_isac.communication.encoder_session import validate_encoded_job
    from helix_isac.capture.contracts import P3_SESSION
    root=config.parent
    if cache is None:cache=root/'decoder/w1_cache'
    settings=load(config)
    entry_file=root/'decode_inputs'/f'{index:04d}.json'
    entry=load(entry_file);number=entry['burst']
    folder=root/'p3_run'/f'Burst_{number}'
    receipt=checked(entry['receipt'],root=folder)
    r=load(receipt);cfg=root/'P3_SESSION_CONFIG.json'
    job_path=root/f'JOB_{number}.json';job=load(job_path)
    n=int(settings['limits']['sensing_copies'])
    if (receipt!=folder/'BURST.json' or descriptor(job_path)!=dict(r['job'],size_bytes=int(r['job']['size_bytes']))
            or r['schema']!='P3_TDM_BURST_V2' or int(r['burst'])!=number or job['index']!=number
            or r['run_id']!=load(cfg)['run_id'] or r['run_id']!=settings['run_id'] or r['mode']!=settings['mode']
            or r['config_sha256']!=descriptor(cfg)['sha256'] or job['config_sha256']!=r['config_sha256']
            or r['role']!=job['role'] or r['role']!='JOINT' or r['status'] not in ('COMPLETE','PARTIAL')
            or int(r['replay_copies'])!=n or int(r['drain_sent'])!=int(r['drain_received'])
            or int(r['drain_received'])<2 or int(r['done32_after'])-int(r['done32_before'])!=n):
        raise ValueError('joint burst source identity')
    txns=job_transactions(validate_encoded_job(checked(job['encoded'],root=root))['job'])
    if len(txns)!=1 or job['chunk']!=0:raise ValueError('joint burst carries one TB')
    tx=txns[0]
    pack=Packed(folder,receipt_path=receipt)
    for row in pack.rows:
        if (dict(row['tx_waveform'],size_bytes=int(row['tx_waveform']['size_bytes']))!=tx['tx_waveform']
                or job['waveform']!=tx['tx_waveform']):
            raise ValueError('joint grid identity')
    w1=pack.rows[1]
    if w1['capture']['complete']!='true' or ('stamp' in w1 and int(w1['stamp']['lost'])):
        raise ValueError('joint receive ordinal 1 capture')
    raw=cached_window(pack,1,cache)
    return DecodeSource(f"{r['run_id']}_B{number}_G1",P3_SESSION,raw,tx['expected_tb']['sha256'],
                        tx['frame']['jpeg'],tx['frame']['frame_id'],tx['chunk_index']),dict(
        tdm_decode_index=index,tdm_input=descriptor(entry_file),upstream_grid_receipt=descriptor(folder/'Grid.index.json'),
        grid_ordinal=1)


def install_archive_dispatch():
    """The decoder re-checks each archive through helix_isac.capture.p3.tdm_grid.bind (capture.validate_archive
    imports it at call time). In this process only, that name dispatches a JOINT burst to bind_joint and
    leaves every other burst to the original function. No source file changes."""
    from helix_isac.capture.p3 import tdm_grid
    original=tdm_grid.bind
    if getattr(original,'joint_dispatch',False):return original
    def bind(config,index):
        root=Path(config).parent
        entry=root/'decode_inputs'/f'{index:04d}.json'
        if entry.is_file() and load(root/f"JOB_{load(entry)['burst']}.json").get('role')=='JOINT':
            return bind_joint(Path(config),index)
        return original(config,index)
    bind.joint_dispatch=True
    bind.original=original
    tdm_grid.bind=bind
    return bind


class JointBudget(RoleBudget):
    """RoleBudget plus role JOINT: admitted only when both one SENSE and one COMM remain (decision 3).
    issued[SENSE] and issued[COMM] both grow per JOINT; grids are charged sensing_copies once."""
    def __init__(self,root,limits):
        super().__init__(root,limits)
        self.joints=0

    def read(self):
        state=super().read()
        limits=state['limits']
        charged={r:limits[r]-state[r] for r in ('SENSE','COMM')}
        # RoleBudget charges SENSE*64 + COMM*2; a JOINT is one 64-window burst, not 66 grids.
        estimate=charged['SENSE']*self.copies['SENSE']+charged['COMM']*self.copies['COMM']-self.joints*self.copies['COMM']
        state['grids']=limits['grids']-max(state['native_grids'],estimate)
        return state

    def reason(self,state,role,count=1,protected_tbs=0):
        if role!='JOINT':return super().reason(state,role,count,protected_tbs)
        return super().reason(state,'SENSE') or super().reason(state,'COMM',1,protected_tbs)

    def native_wait(self,state,index,role):
        # Native counts a JOINT under both roles, so the ordinal test of RoleBudget is not exact here.
        # This value is only written to ROLE_SCHEDULER.jsonl; native enforces the quotas itself.
        if role=='JOINT':return None
        return super().native_wait(state,index,role)


class JointRetention(Retention):
    """Retention with a JOINT group. In OTA (keep_all_sense) a JOINT burst keeps everything, as SENSE does."""
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.groups['JOINT']=deque()

    def capture(self,role,label,paths,frame=None):
        if role=='JOINT' and self.keep_all_sense:
            with self.lock:
                self.bursts+=1
                self.groups['JOINT'].append((frame,label,list(paths)))
            return
        return super().capture(role,label,paths,frame)


class JointRadio(Radio):
    """capture.Radio.__init__ with the native config 'joint' block (only when cfg has one) and the
    Joint V1 build receipt (native_joint2). Same release, mode and demo-policy checks as Radio; the
    physical mode must be one the build lists (PHYSICAL_OTA, PHYSICAL_CONDUCTED). A loopback test may pin
    an authorization record (cfg shim_authorization) in the OFFLINE_SHIM config."""
    def __init__(self,root,cfg,deadline,auth,board):
        import subprocess
        self.root,self.index=root,0
        path=v23.v2.make_native_config(root,cfg,deadline,auth)
        c=load(path)
        c.update(schema='P3_DEMO_NATIVE_V3',extension_seconds=cfg['extension_seconds'])
        if cfg['mode']=='PHYSICAL_OTA':c['boot_gate']=cfg['boot_gate']
        if cfg.get('ota_demo'):c['ota_demo']=cfg['ota_demo']
        if cfg.get('joint'):c['joint']=dict(schema=SCHEMA)
        if cfg.get('shim_authorization'):
            if cfg['mode']!='OFFLINE_SHIM' or auth:raise ValueError('shim authorization is loopback only')
            c['authorization']=cfg['shim_authorization']
        atomic_json(path,c)
        self.sha=descriptor(path)['sha256']
        release=load(checked(cfg['build']))
        if release.get('continuous_abi')!=3 or release['status']!='PASS':
            raise ValueError('requires V3 native')
        if cfg['mode']!='OFFLINE_SHIM' and cfg['mode'] not in release.get('physical_modes',()):
            raise ValueError('physical mode not in the build receipt')
        if (cfg['mode']=='PHYSICAL_OTA')!=(cfg.get('rf_setup')=='VERT2450_OTA') and cfg['mode']!='OFFLINE_SHIM':
            raise ValueError('RF setup and physical mode differ')
        if cfg.get('ota_demo') and (release.get('ota_demo',{}).get('schema')!=cfg['ota_demo']['schema'] or
                                    cfg.get('rf_setup') not in RF_SETUPS):
            raise ValueError('OTA demo native build receipt required')
        if release.get('variant')!=VARIANT or release.get('joint',{}).get('schema')!=SCHEMA:
            raise ValueError('Joint V1 native build receipt required')
        if bool(board)!=(cfg['mode']=='OFFLINE_SHIM'):raise ValueError('native mode')
        env=dict(os.environ,HELIX_TDM_SYNC_TRACE=str(root/'native_sync.tsv'))
        if board:env.update(LD_PRELOAD=str(checked(release['shim'])),HELIX_P3_OFFLINE_SHIM_MAP=board.shim_map)
        self.log=(root/'native.log').open('x')
        try:
            self.proc=subprocess.Popen([checked(release['binary']),'--offline-shim' if board else '--physical',path],
                            cwd=v23.SUB,env=env,stdout=self.log,stderr=subprocess.STDOUT,start_new_session=True)
        except BaseException:
            self.log.close();raise


class JointDecoder(v23.FastDecoder):
    """The worker revalidates each source; a JOINT source is rebound with bind_joint, others with bind."""
    def __init__(self,*args,**kw):
        install_archive_dispatch()
        super().__init__(*args,**kw)

    def bind_source(self,index,source):
        root=Path(self.config).parent
        entry=load(root/'decode_inputs'/f'{index:04d}.json')
        if load(root/f"JOB_{entry['burst']}.json")['role']!='JOINT':
            return super().bind_source(index,source)
        with self.timing.phase('decoder.source_revalidate'):
            bound,upstream=bind_joint(self.config,index,self.root/'w1_cache')
            if bound!=source:raise ValueError('decoder source identity')
            return upstream


class JointProducts(RollingProducts):
    """RollingProducts plus JOINT. Every event carries rd_state, comm_state, image_source, rd_source and,
    for a burst with RD, direct_path (raw integer bin). STAGES.jsonl has per-event stage times."""
    def __init__(self,*args):
        super().__init__(*args)
        self.hint=None
        self.annotation=None
        self.image_source=None
        self.rd_source=None
        self.joint_counts=dict(JOINT=0,SENSE=0,FALLBACK_SENSE=0,COMM=0)
        self.direct=None
        if self.settings.get('rf_setup') in RF_SETUPS:
            import ota_live
            self.direct=ota_live

    def publish(self,receipt,txn=None):
        hint,self.hint=self.hint or {},None
        b=load(receipt)
        self.annotation=dict(hint=hint,role=b['role'],publish_ns=now(),maps_before=self.maps,stages={})
        try:
            if b['role']=='JOINT':return self.publish_joint(receipt,txn,b)
            return super().publish(receipt,txn)
        finally:self.annotation=None

    def publish_joint(self,receipt,txn,b):
        began=now()
        stages=self.annotation['stages']
        folder=receipt.parent;idx=int(b['burst']);n=int(b['replay_copies'])
        census=load(folder/'WINDOWS.json')
        t0=now()
        ref=joint_reference(self.root,folder,candidate=txn['tx_waveform'])
        stages['identity_ms']=(now()-t0)/1e6
        frame=txn['frame']['frame_id']
        event=dict(role='JOINT',name=f'JOINT_{idx:04d}',aperture=n,state=b['status'],w0_ordinal=0,
                   receipt=descriptor(receipt),capture_end_ns=int(b['capture_end_ns']),
                   frame_id=frame,chunk=txn['chunk_index'],chunks=txn['total_chunks'],joint=ref)
        if census.get('empty_burst') in (True,'true'):
            if not self.ota_demo or int(census['stamp_count']) or int(b['drain_received']):
                raise ValueError('empty burst outside OTA demo policy')
            Packed(folder)
            event.update(state='DEGRADED',w0_ordinal=None,delivery='EMPTY_BURST',rd_state='EMPTY',
                         rd_delivery='EMPTY_BURST',comm_state='EMPTY')
            self.failed_frames.add(frame)
            self.event(event,began)
            self.empty_bursts.append(dict(burst=idx,role='JOINT',event=event['number'],receipt=event['receipt']['path']))
            return
        # Range-Doppler: SENSE's rule for missing windows, this burst's own grid as the reference.
        t1=now()
        if int(census['missing_iq']) or int(b['drain_received'])<2:
            score=Packed(folder)
            if int(census['missing_iq']) and any('stamp' in row for row in score.rows):
                raise ValueError('ambiguous stamp presented as paired')
            event.update(rd_state='DEGRADED',rd_delivery='RD_SKIPPED')
        else:
            with self.timing.phase('rd.verify_compute_save'),ExitStack() as sync:
                sync.enter_context(self.timing.batch('maps'))
                out=self.root/'maps'/event['name']
                original,corrected,meta=compute(folder,n,self.settings['polarity_enabled'],conducted=True,
                                                packed=Packed(folder),measure_signs=self.measure_signs)
                if meta['tx_sha256']!=ref['waveform_sha256']:raise ValueError('RD reference identity')
                out.mkdir(parents=True,exist_ok=False)
                meta['burst_receipt']=descriptor(receipt)
                meta['joint_reference']=dict(waveform=ref['waveform'],job=ref['job'],encoded=ref['encoded'])
                for key,value in [('original',original),('corrected',corrected)]:
                    if value is None:continue
                    path=out/(key+'_dB.npy')
                    with path.open('xb') as stream:
                        np.save(stream,value,allow_pickle=False)
                        stream.flush()
                        os.fsync(stream.fileno())
                    meta[key]['array']=descriptor(path)
                atomic_json(out/'POLARITY.json',meta)
                self.latest_rd=descriptor(out/'POLARITY.json')
                sync_path(self.root/'maps')
            self.maps+=1
            event.update(rd_state='COMPLETE' if b['status']=='COMPLETE' and original is not None else 'DEGRADED',
                         rd_delivery='RD_MAP' if original is not None else meta['quality'])
        stages['rd_ms']=(now()-t1)/1e6
        # Communication: receive ordinal 1 (decision 2: decoded whenever it is present).
        t2=now()
        if int(b['drain_received'])<2:
            event.update(comm_state='NO_W1',delivery='W1_MISSING_HOLD')
            self.failed_frames.add(frame)
        else:
            index=self.decoder.submitted
            with ExitStack() as pending:
                group=pending.enter_context(self.timing.batch('decoder','decode_inputs','decode_proof','frames'))
                with self.timing.phase('decoder.source_verify'):
                    atomic_json(self.root/'decode_inputs'/f'{index:04d}.json',dict(receipt=event['receipt'],burst=idx))
                    source,_=bind_joint(self.config,index,self.decoder.root/'w1_cache')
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
                    event.update(delivery='FRAME_COMPLETE',comm_state='CRC_PASS');self.frames+=1
                    self.image_source=dict(burst=idx,event=self.number+1,role='JOINT',waveform_sha256=ref['waveform_sha256'],
                                           frame_id=obs.frame_id,jpeg_sha256=self.latest_frame['sha256'])
                elif not obs.crc_pass:
                    self.failed_frames.add(frame);event.update(delivery='CRC_GAP_HOLD',comm_state='CRC_FAIL')
                else:event.update(delivery='ASSEMBLING',comm_state='ASSEMBLING')
                with self.timing.phase('decoder.seal_generation'):
                    event['decoder_proof']=seal(self.decoder,self.decoder.acknowledged-1,self.root/'decode_proof')
                group.sealed_scratch=(self.decoder.root/'ipc',self.decoder.root/'jobs')
        stages['decode_ms']=(now()-t2)/1e6
        if event['rd_delivery']=='RD_MAP':
            self.rd_source=dict(burst=idx,event=self.number+1,role='JOINT',waveform_sha256=ref['waveform_sha256'])
        event['state']='COMPLETE' if (event['rd_state'],event['comm_state'])==('COMPLETE','CRC_PASS') else 'DEGRADED'
        self.event(event,began)

    def direct_path(self,event):
        folder=Path(event['receipt']['path']).parent
        role=event['role']
        out=dict(raw_bin=None,reason=None,definition=DIRECT_DEFINITION,range_bin_m=RANGE_M,axis=AXIS_LABEL,
                 alignment='INTEGER_BIN',v1_map_peak_bin=None)
        made=self.annotation is not None and self.maps>self.annotation['maps_before']
        if made and self.latest_rd:
            meta=load(Path(self.latest_rd['path']))
            if meta.get('burst_receipt')==event['receipt'] and meta.get('original'):
                out['v1_map_peak_bin']=int(meta['original']['peak_range_bin'])
        if self.direct is None:
            out['reason']='NOT_OTA'
            return out
        t=now()
        wave=event['joint']['waveform'] if role=='JOINT' else self.settings['waveform']
        out['raw_bin'],out['reason']=self.direct.direct_tap(self.root,folder,int(event['aperture']),self.settings['run_id'],wave,role)
        out['compute_ms']=(now()-t)/1e6
        return out

    def event(self,event,began):
        ann=self.annotation
        role=event['role']
        number=self.number+1
        if role=='SENSE':
            fallback=bool(ann and ann['hint'].get('fallback'))
            self.joint_counts['FALLBACK_SENSE' if fallback else 'SENSE']+=1
            if fallback:event['joint_fallback']=dict(reason=ann['hint'].get('fallback'),counted_in_joint=False)
            made=ann is not None and self.maps>ann['maps_before']
            delivery=event.get('delivery')
            event['rd_state']=('EMPTY' if delivery=='EMPTY_BURST' else
                               'DEGRADED' if delivery=='RD_SKIPPED' or not made or event['state']!='COMPLETE' else 'COMPLETE')
            event['comm_state']='NONE'
            if made:
                meta=load(Path(self.latest_rd['path']))
                if meta.get('original'):
                    self.rd_source=dict(burst=int(Path(event['receipt']['path']).parent.name[6:]),event=number,role='SENSE',
                                        waveform_sha256=meta['tx_sha256'])
        elif role=='JOINT':self.joint_counts['JOINT']+=1
        elif role=='COMM':
            self.joint_counts['COMM']+=1
            event['rd_state']='NONE'
            delivery=event.get('delivery')
            event['comm_state']=('EMPTY' if delivery=='EMPTY_BURST' else 'CRC_PASS' if event.get('crc') is True else
                                 'CRC_FAIL' if event.get('crc') is False else delivery or 'NONE')
            if delivery=='FRAME_COMPLETE':
                self.image_source=dict(burst=int(Path(event['receipt']['path']).parent.name[6:]),event=number,role='COMM',
                                       waveform_sha256=None,frame_id=event.get('frame_id'),jpeg_sha256=self.latest_frame['sha256'])
        if role in ('SENSE','JOINT') and event.get('receipt') and event.get('rd_state')!='EMPTY':
            event['direct_path']=self.direct_path(event)
        event['image_source']=self.image_source
        event['rd_source']=self.rd_source
        event['same_burst']=bool(self.image_source and self.rd_source and
                                 self.image_source['burst']==self.rd_source['burst'])
        t=now()
        super().event(event,began)
        done=now()
        if ann is not None or event.get('receipt'):
            self.stage_row(event,ann,t,done)

    def stage_row(self,event,ann,event_start,done):
        hint=(ann or {}).get('hint',{})
        row=dict(event=event['number'],role=event['role'],name=event['name'],state=event['state'],
                 rd_state=event.get('rd_state'),comm_state=event.get('comm_state'),
                 fallback=bool(event.get('joint_fallback')),published_ns=done)
        if event.get('receipt'):
            b=load(Path(event['receipt']['path']))
            row.update(burst=int(b['burst']),upload_ms=float(b['upload_ms']) if 'upload_ms' in b else None,
                       capture_ms=(int(b['capture_end_ns'])-int(b['start_ns']))/1e6,
                       job_to_burst_start_ms=(int(b['start_ns'])-hint['job_submit_ns'])/1e6 if hint.get('job_submit_ns') else None,
                       capture_end_to_published_ms=(done-int(b['capture_end_ns']))/1e6)
        enc=hint.get('encode')
        if enc:row.update(encode_ms=(enc['end_ns']-enc['start_ns'])/1e6,encode_end_to_job_ms=(hint['job_submit_ns']-enc['end_ns'])/1e6)
        if ann is not None:
            row.update(ann['stages'])
            if event['role'] in ('SENSE','COMM'):
                row['rd_ms' if event['role']=='SENSE' else 'decode_ms']=(event_start-ann['publish_ns'])/1e6
        row['direct_path_ms']=(event.get('direct_path') or {}).get('compute_ms')
        row['publish_ms']=(done-event_start)/1e6
        with (self.root/'STAGES.jsonl').open('a') as log:
            log.write(json.dumps(row)+'\n')


class _Incoming(deque):
    """The emulator's RX queue; every appended (tx ordinal, raw) passes through the board first."""
    def __init__(self,board,items=()):
        super().__init__(items)
        self.board=board

    def append(self,item):
        item=self.board.incoming(item)
        if item is not None:super().append(item)


class JointBoard(InjectionBoard):
    """Loopback only, burst-relative injections (k = window index within the burst, as the emulator emits it):
      corrupt_w1   burst ordinals whose window 1 IQ (after the emulator's seq word) becomes deterministic
                   noise: that TB fails CRC, the other windows stay;
      drop_windows (burst, k): that window's IQ is not sent, its stamp stays (as --drop-seq, STAMP_WITHOUT_IQ);
      drop_from    (burst, k): every window >= k of that burst likewise (k=1: receive ordinal 1 is absent)."""
    def __init__(self,root,drop=(),extra_at=None,fault_at=None,empty=(),corrupt_w1=(),drop_windows=(),drop_from=()):
        self.corrupt=set(corrupt_w1)
        self.drop_windows=set(drop_windows)
        self.drop_from=dict(drop_from)
        self.received={}
        super().__init__(root,drop,extra_at,fault_at,empty)

    @property
    def rx_queue(self):
        return self._rx_queue

    @rx_queue.setter
    def rx_queue(self,queue):
        self._rx_queue=_Incoming(self,queue)

    def incoming(self,item):
        ordinal,raw=item
        k=self.received.get(ordinal,0)
        self.received[ordinal]=k+1
        if (ordinal,k) in self.drop_windows or (ordinal in self.drop_from and k>=self.drop_from[ordinal]):
            self.injected.append(dict(seq=None,burst=ordinal,window=k,kind='STAMP_WITHOUT_IQ_BURST_RELATIVE'))
            return None
        if ordinal in self.corrupt and k==1:
            noise=np.random.default_rng(ordinal).integers(-2000,2000,(len(raw)-4)//2,dtype=np.int16)
            self.injected.append(dict(seq=None,burst=ordinal,kind='CORRUPT_RECEIVE_ORDINAL_1'))
            return (ordinal,raw[:4]+noise.astype('<i2').tobytes())
        return item
