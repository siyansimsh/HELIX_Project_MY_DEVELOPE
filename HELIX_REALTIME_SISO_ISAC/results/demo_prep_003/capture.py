from contextlib import ExitStack
import os
import subprocess
import time
from pathlib import Path

from base import v23
from controller import load,checked,descriptor,atomic_json,compute
from comm_group import GroupProducts,sync_path
from lease import request_stop
from packed import Packed

class Radio(v23.Radio):
    def __init__(self,root,cfg,deadline,auth,board):
        self.root,self.index=root,0
        path=v23.v2.make_native_config(root,cfg,deadline,auth)
        c=load(path)
        c.update(schema='P3_DEMO_NATIVE_V3',extension_seconds=cfg['extension_seconds'])
        if cfg['mode']=='PHYSICAL_OTA':c['boot_gate']=cfg['boot_gate']
        # OTA demo only (demo.py --ota-demo): the native tolerates up to N consecutive empty bursts.
        if cfg.get('ota_demo'):c['ota_demo']=cfg['ota_demo']
        atomic_json(path,c)
        self.sha=descriptor(path)['sha256']
        release=load(checked(cfg['build']))
        if release.get('continuous_abi')!=3 or release['status']!='PASS':
            raise ValueError('requires V3 native')
        if cfg.get('rf_setup')=='VERT2450_OTA' and release.get('physical_mode')!='PHYSICAL_OTA':
            raise ValueError('OTA Host build receipt required')
        if cfg.get('ota_demo') and (release.get('ota_demo',{}).get('schema')!=cfg['ota_demo']['schema'] or
                                    cfg.get('rf_setup')!='VERT2450_OTA'):
            raise ValueError('OTA demo native build receipt required')
        if bool(board)!=(cfg['mode']=='OFFLINE_SHIM'):raise ValueError('native mode')
        env=dict(os.environ,HELIX_TDM_SYNC_TRACE=str(root/'native_sync.tsv'))
        if board:env.update(LD_PRELOAD=str(checked(release['shim'])),HELIX_P3_OFFLINE_SHIM_MAP=board.shim_map)
        self.log=(root/'native.log').open('x')
        try:
            self.proc=subprocess.Popen([checked(release['binary']),'--offline-shim' if board else '--physical',path],
                            cwd=v23.SUB,env=env,stdout=self.log,stderr=subprocess.STDOUT,start_new_session=True)
        except BaseException:
            self.log.close();raise

    def prepare_job(self, index, role, wave, **binding):
        return dict(schema='P3_TDM_JOB_V2', index=index, role=role, config_sha256=self.sha,
                    waveform=wave, **binding)

    def submit(self, job):
        index = job['index']
        if index != self.index+1:raise ValueError('unexpected native job ordinal')
        atomic_json(self.root/f'JOB_{index}.json', job)
        name = 'CAPTURE.ready.json' if job['role']=='COMM' else 'BURST.json'
        return self.root/'p3_run'/f'Burst_{index}'/name

    def poll_receipt(self, path):
        if not path.is_file():
            if self.proc.poll() is None:
                return False
            # Recheck after process exit and propagate the original native error.
            v23.v2.Radio.wait_for(self, path)
        self.index += 1
        return True


class RollingProducts(GroupProducts):
    measure_signs = True
    ota_demo = False
    crc_limit = None      # OTA demo only: consecutive CRC failures that stop the session

    def __init__(self,*args):
        super().__init__(*args)
        self.empty_bursts=[]
        self.crc=dict(decoded=0,failures=0,consecutive=0,max_consecutive=0)
        self.crc_failures=[]

    def crc_summary(self):
        c=self.crc
        return dict(limit=self.crc_limit,**c,failure_ratio=c['failures']/c['decoded'] if c['decoded'] else None)

    def publish(self,receipt,txn=None):
        b=load(receipt)
        census=load(receipt.parent/'WINDOWS.json')
        if census.get('empty_burst') in (True,'true'):
            # OTA demo only: the native listed this burst (no RX window, no IQ) and continued.
            if not self.ota_demo or int(census['stamp_count']) or int(b['drain_received']):
                raise ValueError('empty burst outside OTA demo policy')
            event=dict(role=b['role'],name=f"{b['role']}_{int(b['burst']):04d}",state='DEGRADED',
                aperture=int(b['replay_copies']),w0_ordinal=None,receipt=descriptor(receipt),
                capture_end_ns=int(b['capture_end_ns']),delivery='EMPTY_BURST')
            if b['role']=='COMM':
                frame=txn['frame']['frame_id']
                event.update(frame_id=frame,chunk=txn['chunk_index'],chunks=txn['total_chunks'])
                self.failed_frames.add(frame)
                # Same group commit as a decoded COMM capture: verify, sync, then link BURST.json.
                with ExitStack() as pending:
                    group=pending.enter_context(self.timing.batch('decoder','decode_inputs','decode_proof','frames',
                                                                 receipt.parent.relative_to(self.root)))
                    self.comm_pending=receipt,group,pending
                    try:self.event(event,time.monotonic_ns())
                    finally:self.comm_pending=None
            else:
                Packed(receipt.parent)  # verifies the empty pack: zero rows, zero-byte iq.bin
                self.event(event,time.monotonic_ns())
            self.empty_bursts.append(dict(burst=int(b['burst']),role=b['role'],event=event['number'],
                                          receipt=event['receipt']['path']))
            return
        if b['role']=='SENSE' and (int(census['missing_iq']) or int(b['drain_received'])<2):
            score=Packed(receipt.parent)
            if int(census['missing_iq']) and any('stamp' in row for row in score.rows):
                raise ValueError('ambiguous stamp presented as paired')
            self.event(dict(role='SENSE',name=f"SENSE_{int(b['burst']):04d}",state='DEGRADED',
                aperture=int(b['replay_copies']),w0_ordinal=None,receipt=descriptor(receipt),
                capture_end_ns=int(b['capture_end_ns']),delivery='RD_SKIPPED'),time.monotonic_ns())
        elif b['role']=='SENSE':
            # The array, its metadata and directory must all be durable before the event.
            with ExitStack() as sync:
                sync.enter_context(self.timing.batch('maps'))
                self.map_barrier=sync
                try:super().publish(receipt,txn)
                finally:self.map_barrier=None
        else:super().publish(receipt,txn)

    def event(self,event,began):
        if getattr(self,'map_barrier',None) is not None:
            sync_path(self.root/'maps')
            self.map_barrier.close()
        if event.get('receipt'):
            receipt=Path(event['receipt']['path'])
            path=receipt.parent/'WINDOWS.json'
            census=load(path)
            event.update(window_census=descriptor(path),missing_iq=int(census['missing_iq']))
            n=event['aperture']
            if event['missing_iq'] or int(census['raw_count'])<2:
                meta=dict(quality='UNPAIRED_OR_INSUFFICIENT_IQ')
            elif not self.measure_signs:
                meta=dict(quality='OTA_NO_CALIBRATED_POLARITY_REFERENCE')
            elif event['role']=='SENSE':
                meta=load(checked(self.latest_rd))
            else:
                pack=Packed(receipt.parent,receipt_path=receipt)
                _,_,meta=compute(receipt.parent,n,conducted=True,packed=pack,measure_signs=True)
            signs=meta.get('signed_mask',[])
            positive,negative=signs.count(1),signs.count(-1)
            event['polarity']=dict(burst=int(census['burst']),role=event['role'],windows=n,
                positive=positive,negative=negative,undetermined=n-positive-negative,
                quality=meta['quality'],reference_seq=meta.get('reference_seq'),signed_mask=signs or None)
        if event['state']=='PARTIAL':event['state']='DEGRADED'
        failed=event.get('crc') is False
        tolerate=self.ota_demo and self.crc_limit is not None
        if failed:event['state']='DEGRADED' if tolerate else 'FAULT'
        if tolerate and 'crc' in event:
            # OTA demo only. The decoder verdict is untouched: a failed TB keeps crc False, carries
            # no TB hash and leaves latest_frame on the last JPEG that passed.
            c=self.crc
            c['decoded']+=1
            c['consecutive']=c['consecutive']+1 if failed else 0
            c['failures']+=failed
            c['max_consecutive']=max(c['max_consecutive'],c['consecutive'])
            event['crc_policy']=self.crc_summary()
        super().event(event,began)
        if failed:
            if not tolerate:raise ValueError('CRC_FAILURE')
            self.crc_failures.append(dict(burst=event['polarity']['burst'],event=event['number'],frame_id=event['frame_id'],
                chunk=event['chunk'],chunks=event['chunks'],consecutive=self.crc['consecutive'],receipt=event['receipt']['path']))
            if self.crc['consecutive']>=self.crc_limit:request_stop(self.root,'CONSECUTIVE_CRC_FAILURES')


class InjectionBoard(v23.P3BoardEmulator):
    """Only the loopback emulator creates these events. Firmware supplies no IQ-side seq."""
    def __init__(self,root,drop=(),extra_at=None,fault_at=None,empty=()):
        super().__init__(root,faults={'p3_fault_at_tx':fault_at})
        self.drop=set(drop)
        self.extra_at=extra_at
        self.empty=set(empty)
        self.injected=[]
    def _tick(self):
        # EMPTY_BURST: the RX window never opens for this triggerTX ordinal (no stamp, no IQ).
        ordinal=self.commands['triggerTX']
        self.faults['missing_rx_window_at_tx']=ordinal if ordinal in self.empty else None
        if ordinal in self.empty and not any(e['kind']=='EMPTY_BURST' and e['burst']==ordinal for e in self.injected):
            self.injected.append(dict(seq=None,burst=ordinal,kind='EMPTY_BURST'))
        target=self.window_seq+1
        self.faults['drop_grid_seq']=target if target in self.drop else None
        before=self.window_seq
        super()._tick()
        burst=self.commands['triggerTX']
        if self.window_seq!=before:
            if target in self.drop:self.injected.append(dict(seq=target,burst=burst,kind='STAMP_WITHOUT_IQ'))
            if burst==self.extra_at and self.remaining_copies==0:
                self.window_seq+=1
                tick=self.rx_witness[target]['tick']+123776
                self.stamps.append((self.window_seq,tick))
                self.injected.append(dict(seq=self.window_seq,burst=burst,kind='EXTRA_WINDOW'))
    def __exit__(self,*args):
        super().__exit__(*args)
        atomic_json(self.root/'INJECTIONS.json',dict(events=self.injected,scope='OFFLINE_SHIM'))
