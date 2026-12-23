"""demo_prep_003/ota_live.py (loaded unchanged) plus JOINT bursts.

A SENSE burst keeps 003's frame101 matched filter and checks. A JOINT burst gets a matched filter on its
own transmitted grid, built only after joint.joint_reference has matched that grid to the burst's JOB,
RF reservation, encoding receipt and every received row. The processing (channel, profile, MTI, floor,
display window, direct-path tap t_b) is 003's, unchanged.

Display only: the range axis is relative to each burst's direct-path tap t_b (integer bin, 003's
alignment), labelled AXIS_LABEL. direct_tap() gives the producer the same t_b for its event record.
"""
from collections import OrderedDict
from pathlib import Path
import threading
import time

import numpy as np

from base import load_003
from joint import joint_reference,AXIS_LABEL,RANGE_M as JOINT_RANGE_M,SCHEMA

O=load_003('ota_live')
for _name in dir(O):
    if not _name.startswith('__'):globals().setdefault(_name,getattr(O,_name))
if abs(O.RANGE_M-JOINT_RANGE_M)>1e-9:raise ValueError('range bin definitions differ')


def grid_matched(waveform):
    """003 Matched's formula on any verified 97,440-byte grid (the frame101 pin is checked by the caller)."""
    x=O.base.grid(O.base.checked(waveform,size=O.base.SIZE),16384)
    weight=np.sum(abs(x)**2,axis=1)
    if np.any(weight==0):
        raise ValueError('unilluminated subcarrier')
    return x.conj()/weight[:,None]


def joint_channel(folder,N,run_id,matched,wave_sha):
    """003 burst_channel for role JOINT: same acceptance, tx identity against this burst's own grid."""
    b=load(folder/'BURST.json')
    if b['role']!='JOINT' or b['run_id']!=run_id:
        raise ValueError(f'{folder}: burst identity')
    windows=load(folder/'WINDOWS.json')
    if windows.get('empty_burst') in (True,'true'):
        return None,'EMPTY_BURST'
    if not (folder/'raw/iq.bin').is_file():
        return None,'IQ_NOT_RETAINED'
    pack=O.base.Packed(folder)
    stamps=windows['stamps'] or []
    if (windows['burst']!=b['burst'] or windows['role']!='JOINT' or windows['run_id']!=run_id or
            int(windows['requested'])!=N or int(windows['raw_count'])!=len(pack.rows) or
            len(stamps)!=int(windows['stamp_count'])):
        raise ValueError(f'{folder}: census identity/count')
    if b['status']!='COMPLETE' or len(pack.rows)!=N or int(windows['missing_iq']) or len(stamps)!=N:
        return None,f'INCOMPLETE_APERTURE iq={len(pack.rows)} stamps={len(stamps)}'
    if any((int(t['seq'])-int(s['seq']))%2**32!=1 or (int(t['tick'])-int(s['tick']))%2**64!=O.STEP
           for s,t in zip(stamps,stamps[1:])):
        return None,'IRREGULAR_SEQ_TICKS'
    h=[]
    for i,(row,stamp) in enumerate(zip(pack.rows,stamps)):
        obs=row['stamp']
        if (int(obs['lost']) or int(obs['tick_hz'])!=O.HZ or any(int(obs[k])!=int(stamp[k]) for k in ('seq','tick')) or
                row['tx_waveform']['sha256']!=wave_sha or row['capture']['complete'] not in (True,'true')):
            raise ValueError(f'{folder}: window identity {i}')
        quad=np.frombuffer(pack.window(i),dtype='<i2').reshape(-1,4)
        samples=quad[:,:2].ravel()+1j*quad[:,2:].ravel()
        y=samples.reshape(O.NSC,14,order='F')/1024
        h.append(np.sum(matched*y,axis=1))
    return np.array(h),None


def tap_of(h):
    """003 burst_product's direct-path tap, the same three lines."""
    prof=np.fft.ifft(h,axis=1)
    m=prof.mean(axis=0)
    return int(np.argmax(abs(m)**2))


_matched=OrderedDict()
_lock=threading.Lock()


def matched_for(root,folder,role,waveform):
    if role=='SENSE':
        key=waveform['sha256']
        make=lambda:O.Matched(waveform).matched          # 003: frame101 only
    else:
        ref=joint_reference(root,folder,candidate=waveform)
        key=ref['waveform_sha256']
        make=lambda:grid_matched(ref['waveform'])
    with _lock:
        if key in _matched:
            _matched.move_to_end(key)
            return _matched[key]
    value=make()
    with _lock:
        _matched[key]=value
        while len(_matched)>8:_matched.popitem(last=False)
    return value


def direct_tap(root,folder,N,run_id,waveform,role):
    """(t_b, None) for a burst the OTA panel would draw, else (None, its gap reason)."""
    matched=matched_for(root,folder,role,waveform)
    if role=='SENSE':h,reason=O.burst_channel(folder,N,run_id,matched)
    else:h,reason=joint_channel(folder,N,run_id,matched,waveform['sha256'])
    return (None,reason) if h is None else (tap_of(h),None)


class Live(O.Live):
    def sense_events(self,upto):
        for n in range(1,upto+1):
            if n not in self.sense:
                e=load(self.root/'events'/f'{n:04d}.json')
                self.sense[n]=e if e['role'] in ('SENSE','JOINT') and e.get('receipt') else None
        return [self.sense[n] for n in range(1,upto+1) if self.sense[n]]

    def burst(self,event):
        if event['role']!='JOINT':
            return super().burst(event)
        folder=Path(event['receipt']['path']).parent
        key=folder.name
        with self.lock:
            if key in self.cache:
                self.cache.move_to_end(key)
                return self.cache[key]
        began=time.perf_counter()
        wave=event['joint']['waveform']
        matched=matched_for(self.root,folder,'JOINT',wave)
        h,reason=joint_channel(folder,self.N,self.run_id,matched,wave['sha256'])
        channel_ms=(time.perf_counter()-began)*1e3
        if h is None:
            entry=dict(burst=int(folder.name[6:]),event=event['number'],reason=reason,delivery=event.get('delivery'))
        else:
            product,t=O.burst_product(h)
            t.update(channel_ms=channel_ms,windows=self.N)
            entry=dict(burst=int(folder.name[6:]),event=event['number'],reason=None,product=product,timing=t)
            self.timings.append(t)
        with self.lock:
            self.cache[key]=entry
            while len(self.cache)>O.WATERFALL+8:
                self.cache.popitem(last=False)
            for old in list(self.cache.values())[:-O.FULL_KEEP]:
                if old.get('product'):old['product'].pop('rel',None)
        return entry

    def view(self,upto,mode=O.DEFAULT_MODE,zoom=True):
        out=super().view(upto,mode,zoom)
        out['range_axis']=dict(zero='DIRECT_PATH_TAP_PER_BURST',alignment='INTEGER_BIN',bin_m=O.RANGE_M,label=AXIS_LABEL)
        if out.get('rd'):
            e=load(self.root/'events'/f"{out['rd']['event']:04d}.json")
            out['rd'].update(role=e['role'],direct_raw_bin=out['rd']['tap'],
                             waveform_sha256=(e.get('joint') or {}).get('waveform_sha256') or self.cfg_wave,
                             fallback=bool(e.get('joint_fallback')))
        return out

    @property
    def cfg_wave(self):
        return load(self.root/'TDM_CONFIG.json')['waveform']['sha256']
