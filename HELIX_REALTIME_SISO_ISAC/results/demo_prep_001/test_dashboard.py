"""Verify the served dashboard on saved physical bursts and localhost TDM, including dropped frames."""
from contextlib import contextmanager
import argparse
import json
from pathlib import Path
import subprocess
import threading
from urllib.request import urlopen, Request
from urllib.error import HTTPError

import numpy as np

from dashboard import HERE, load, serve
from polarity import SUB, atomic_json, checked, compute, descriptor

@contextmanager
def server(root):
    with serve(root,0) as s:
        thread=threading.Thread(target=s.serve_forever)
        thread.start()
        try:
            yield f'http://127.0.0.1:{s.server_port}'
        finally:
            s.shutdown()
            thread.join()

def get(origin,path):
    with urlopen(origin+path,timeout=5) as r:
        return json.load(r)

def verify(out):
    out.mkdir(parents=True,exist_ok=False)
    tested=[]
    for name in ['tdm16_001','tdm64_001','replay_boot03','replay_boot02']:
        root=HERE/name
        events=[load(f) for f in sorted((root/'events').glob('*.json'))]
        with server(root) as origin:
            prev=None
            for e in events:
                s=get(origin,'/api/state?event='+str(e['number']))
                assert s['name']==e['name'] and s['rf']['lost']==0
                if e.get('frame'):
                    assert s['frame']['sha256']==e['frame']['sha256']
                if s['delivery']=='PARTIAL_HOLD':
                    assert s['frame']['sha256']==prev
                prev=s['frame']['sha256'] if s['frame'] else None
                assert len(s['rd']['db'])==s['rd']['n'] and len(s['rd']['db'][0])==73
                tested.append(dict(root=name,event=e['name'],gate=s['gate'],received=s['rf']['count'],
                                   sha=prev,state=s['status'],delivery=s['delivery'],peak_hz=s['rd']['doppler_hz']))
            try:
                urlopen(Request(origin+'/api/stop',method='POST'))
                raise AssertionError('unexpected write endpoint')
            except HTTPError as exc:
                assert exc.code in (404,405,501)
            if name=='replay_boot02':
                subprocess.run(['node',HERE/'test_browser.js',origin,out],check=True,timeout=90)
    for n in (16,64):
        r=load(HERE/f'tdm{n}_001/TDM_RECEIPT.json')
        assert r['status']=='COMPLETE'
        assert (r['decoded_frames'],r['crc_pass'])==((2,3) if n==16 else (1,1))
        for pin in r['events']:
            event=load(checked(pin))
            stage=checked(event['receipt']).parent.parent
            wire=load(stage/'P3_EMULATOR_RECEIPT.json')
            burst=load(checked(event['receipt']))
            assert not wire['hardware_accessed'] and wire['rf_operations']==0
            assert (burst['trigger_tx_calls'],burst['initializations'])==('1','1')
            for i in range(int(burst['drain_received'])):
                row=load(stage/'p3_run'/f'Grid_{i}.json')
                stamp=row['stamp']
                witness=wire['synthetic_window_witness'][str(stamp['seq'])]
                assert (int(stamp['tick']),row['raw']['sha256'])==(witness['tick'],witness['raw_sha256'])
            assert int(burst['stats']['done32_after'])==event['aperture']
        if n==16:
            rows=[x for x in tested if x['root']=='tdm16_001']
            assert [x['delivery'] for x in rows if x['delivery']]==['ASSEMBLING','FRAME_COMPLETE','PARTIAL_HOLD','FRAME_COMPLETE']
    p=HERE/'polarity_replay'
    table=load(p/'VERIFIED.json')
    assert any(x['source']=='conducted' and x['burst']==2 and x['identity_if_unchanged'] for x in table['cases'])
    assert any(x['source']=='conducted' and x['burst']==3 and x['raw_hz']>248 and x['corrected_hz']==0 for x in table['cases'])
    historical=SUB/'results/p3pd_agc_ab_tM7BP9k0/RDGUI_20261203_224908/p3_run'
    for i in (1,2,3):
        folder=historical/f'Burst_{i}'
        raw,corrected,m=compute(folder,16,True,conducted=True)
        assert np.array_equal(raw,np.load(folder/'RD_dB.npy'))
        if i==2:
            assert np.array_equal(raw,corrected)
        elif i==3:
            assert m['corrected']['peak_doppler_hz']==0 and m['original']['peak_doppler_hz']>248
            assert [r['ordinal'] for r in m['windows'] if r['within_flip']]==[2,3,4,7,15]
    saved_partial=SUB/'results/p3_lab_20261203_P3PD_001/LIVE_RD2/p3_run/Burst_1'
    _,_,partial=compute(saved_partial,16,False)
    assert partial['status']=='PARTIAL' and partial['missing_slots']==[7,11]
    ratio=load(HERE/'ratio2_001/TDM_RECEIPT.json')
    assert [load(checked(p))['role'] for p in ratio['events']]==['SENSE','SENSE','COMM','SENSE']
    assert all(load(checked(load(checked(p))['rd']))['correction_enabled'] for p in ratio['events'])
    camera=load(HERE/'camera_http_001/VERIFIED.json')
    assert camera['status']=='PASS' and camera['viewer_closed_before_ingress']
    atomic_json(out/'VERIFIED.json',dict(status='PASS',events=tested,browser=descriptor(out/'BROWSER.json'),
                codec=descriptor(out/'CODEC.json'),polarity=descriptor(p/'VERIFIED.json'),
                partial_missing_slots=partial['missing_slots'],http_camera=descriptor(HERE/'camera_http_001/VERIFIED.json'),
                ratio_test=descriptor(HERE/'ratio2_001/TDM_RECEIPT.json')))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    verify(parser.parse_args().output.resolve())
