"""Separate measured parent physical transport, warm shim camera cost, and estimated TDM rates."""
import argparse
import math
from pathlib import Path
from statistics import median
from polarity import SUB, atomic_json, descriptor, load

HERE=Path(__file__).resolve().parent


def compute(verification):
    capture=SUB/'results/p3_lab_20261203_P3PDU_002'
    physical={}
    for n,name in ((16,'S4'),(64,'S5')):
        path=capture/name/'p3_run/P3_SESSION_RECEIPT.json'
        r=load(path)
        assert r['status']=='COMPLETE' and int(r['drain_received'])==n
        physical[n]=dict(session_s=float(r['session_seconds']),upload_ms=float(r['stats']['upload_ms']),
                         drain_ms=float(r['stats']['drain_receive_save_terminal_ms']),source=descriptor(path))
    e=[load(checked_event) for checked_event in sorted((HERE/'tdm16_001/events').glob('*.json'))]
    assert [e[i]['name'] for i in (5,6,7)]==['SENSE_02','COMM_02_00','SENSE_03']
    enc=load(HERE/'tdm16_001/encoder/ENCODE_RECEIPT.json')
    enc_s=float(enc['jobs'][2]['host_job_to_verified_ms'])/1000
    # Camera increment uses the warm, successfully delivered 1-TB frame, never the injected loss.
    camera_leg=e[6]['elapsed_s']-e[5]['elapsed_s']
    estimate=[]
    for n,folder in ((16,'tdm16_001'),(64,'tdm64_001')):
        events=[load(f) for f in sorted((HERE/folder/'events').glob('*.json'))]
        overhead=[]
        for prev,cur in zip(events,events[1:]):
            if cur['role']=='SENSE':
                native=load(Path(cur['receipt']['path']))
                overhead.append(cur['elapsed_s']-prev['elapsed_s']-float(native['session_seconds']))
        sense=physical[n]['session_s']+median(overhead)
        for tb in (1,2,4):
            for k in (1,2):
                cycle=k*sense+enc_s+tb*(camera_leg-enc_s)
                estimate.append(dict(n=n,camera_tbs=tb,max_jpeg_bytes=2544*tb,sensing_per_frame=k,
                                     sense_s=sense,camera_fps=1/cycle,rd_hz=k/cycle))
    codec=load(verification/'CODEC.json')
    frames=codec['results']
    enc_summary=dict(jpeg_bytes_median=median(x['jpeg_bytes'] for x in frames),
                     jpeg_ms_median=median(x['jpeg_ms'] for x in frames),samples=len(frames),
                     h264_supported=codec['h264_supported'])
    if codec['h264_supported']:
        h=[x['h264'] for x in frames]
        for key in ('key','delta'):
            part=[a for a in h if a['type']==key]
            enc_summary[key]=dict(n=len(part),bytes_median=median(a['bytes'] for a in part),
                                  ms_median=median(a['ms'] for a in part))
    dt=e[-1]['elapsed_s']-e[0]['elapsed_s']
    return dict(scope='Offline budget; physical P3PDU timing + localhost application timing; operator time excluded',
                physical=physical,shim_camera_warm_one_tb_s=camera_leg,shim_encoder_warm_s=enc_s,
                measured_warm_cycle_s=e[7]['elapsed_s']-e[5]['elapsed_s'],measured_warm_cycles=1,
                shim_mixed=dict(interval_s=dt,frames_delivered=2,subsequent_maps=3,fps=2/dt,rd_hz=3/dt),
                codec=enc_summary,codec_receipt=descriptor(verification/'CODEC.json'),estimate=estimate)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('verification',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    atomic_json(a.output,compute(a.verification))
