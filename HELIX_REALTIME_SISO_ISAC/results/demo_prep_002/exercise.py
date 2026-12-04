"""Run bounded demo profiles with unique JPEGs and independent loopback witnesses."""
import argparse
from pathlib import Path
import time

from demo import HERE, V1, checked, descriptor, load, parser, run, atomic_json
from PIL import Image, ImageChops


def exercise(name, n, ratio, count, miss=()):
    base=HERE/name
    base.mkdir(exist_ok=False)
    inputs=base/'fixtures'
    inputs.mkdir()
    original=V1/'decode_boot02_002/frames/frame_101.jpg'
    files=[]
    with Image.open(original) as image:
        for i in range(count):
            p=inputs/f'{i:03d}.jpg'
            ImageChops.offset(image.convert('RGB').resize((144,80)),i*3,i).save(p,quality=40)
            assert p.stat().st_size<=2544
            files.append(p)
    assert len({descriptor(p)['sha256'] for p in files})==count
    out=base/'session'
    a=parser().parse_args([str(out),'--cycles',str(count),'--sensing-per-frame',str(ratio),
                           '--windows',str(n),'--max-seconds','300'])
    a.jpeg,a.miss_slot=files,list(miss)
    r=run(a)
    em=load(out/'P3_EMULATOR_RECEIPT.json')
    rc=load(checked(r['native']))
    assert rc['initializations']=='1' and rc['rx_enabled_after']=='false' and not rc['first_error'] and not rc['cleanup_error']
    assert len(em['tx'])==count*(ratio+1) and em['error'] is None
    events=[load(p) for p in sorted((out/'events').glob('*.json'))]
    assert len(events)==len(em['tx'])
    comm=[]
    for i,(e,tx) in enumerate(zip(events,em['tx']),1):
        burst=load(checked(e['receipt']))
        assert int(burst['burst'])==i
        assert load(out/f'JOB_{i}.json')['waveform']['sha256']==tx['sha256']
        assert int(burst['done32_after'])-int(burst['done32_before'])==e['aperture']
        assert int(burst['lost_after'])==0
        missing={slot for slot in miss if int(burst['done32_before']) < slot <= int(burst['done32_after'])}
        assert e['state']==('PARTIAL' if missing else 'COMPLETE')
        assert int(burst['drain_received'])==e['aperture']-len(missing)
        if missing and e['role']=='SENSE' and int(burst['done32_before'])+1 not in missing:
            product=load(checked(e['rd']))
            assert product['missing_slots']==sorted(slot-int(burst['done32_before'])-1 for slot in missing)
        if missing and e['role']=='COMM':
            assert e['delivery']=='PARTIAL_HOLD' and e['frame']==events[i-2]['frame']
        for ordinal in range(int(burst['drain_received'])):
            row=load(out/f'p3_run/Burst_{i}/Grid_{ordinal}.json')
            w=em['synthetic_window_witness'][row['stamp']['seq']]
            assert int(row['stamp']['tick'])==w['tick'] and row['raw']['sha256']==w['raw_sha256']
        if e['role']=='COMM':
            comm.append(e)
            if e['state']=='COMPLETE':
                assert e['crc'] and e['frame']['sha256']==descriptor(files[e['frame_id']-1])['sha256']
    assert len(comm)==count and r['rd_maps']==ratio*count and r['jpeg_frames']==sum(x['state']=='COMPLETE' for x in comm)
    assert len({load(out/f'JOB_{e["number"]}.json')['waveform']['sha256'] for e in comm})==count
    assert r['end_reason']=='GRID_LIMIT'
    atomic_json(base/'VERIFIED.json',dict(scope='LOCALHOST_SHIM',status='PASS',unique_camera_waveforms=count,
               crc_and_jpeg_sha_pass=r['jpeg_frames'],rd_maps=r['rd_maps'],partial=[e['name'] for e in events if e['state']=='PARTIAL'],
               windows_witnessed=len(em['synthetic_window_witness']),initializations=1,usage=r['usage'],
               native=r['native'],tdm=descriptor(out/'TDM_RECEIPT.json'),emulator=descriptor(out/'P3_EMULATOR_RECEIPT.json')))
    print(name,r['jpeg_frames'],r['rd_maps'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('name')
    p.add_argument('n',type=int)
    p.add_argument('ratio',type=int)
    p.add_argument('count',type=int)
    p.add_argument('--miss',nargs='*',type=int,default=[])
    a=p.parse_args()
    exercise(a.name,a.n,a.ratio,a.count,a.miss)
