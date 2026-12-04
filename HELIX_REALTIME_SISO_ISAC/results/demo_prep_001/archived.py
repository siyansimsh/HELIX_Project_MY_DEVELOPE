"""Publish identified saved-RF products as a dashboard timeline, one boot per directory."""
import argparse
from pathlib import Path

from polarity import SUB, atomic_json, checked, descriptor, load, publish

RES=SUB/'results'
HERE=Path(__file__).resolve().parent


def archive(out,boot):
    if boot=='02':
        root=RES/'p3pd_agc_ab_tM7BP9k0'
        gui=root/'RDGUI_20261203_224908/p3_run'
        stages=[root/'S4/p3_run']+[gui/f'Burst_{i}' for i in (1,2,3)]
    else:
        root=RES/'p3_lab_20261203_P3PDU_002'
        stages=[root/f'S{i}/p3_run' for i in (4,5)]
    gate=RES/'p3pdu_boot_sampling_001'/f'BOOT{boot}.json'
    out.mkdir(parents=True,exist_ok=False)
    elapsed=0.
    for i,f in enumerate(stages,1):
        multi=f.name.startswith('Burst_')
        run=f.parent if multi else f
        native=run/'P3_SESSION_RECEIPT.json'
        cfg=run.parent/'P3_SESSION_CONFIG.json'
        claim=load(run/'AUTHORIZATION_CLAIM.json')
        rc=load(native)
        if (claim['session_id']!=load(gate)['session'] or claim['config_sha256']!=descriptor(cfg)['sha256']
                or claim['config_sha256']!=rc['config_sha256'] or rc['boot_sha256_pinned']!=load(gate)['boot_sha256']):
            raise ValueError('boot identity mismatch')
        n=int(rc['replay_copies'])
        src=f/'BURST.json' if multi else native
        s=load(src)
        dest=out/'maps'/(f.name if multi else run.parent.name)
        m=publish(f,dest,n,multi,True,None)
        elapsed+=(int(s['capture_end_ns'])-int(s['start_ns']))/1e9 if multi else float(s['session_seconds'])
        e=dict(role='SENSE',name=dest.name,state=s['status'],aperture=n,number=i,receipt=descriptor(src),
               wall_s=(int(s['capture_end_ns'])-int(s['start_ns']))/1e9 if multi else float(s['session_seconds']),
               elapsed_s=elapsed,scope='SAVED CONDUCTED | REPLAY',rd=descriptor(dest/'POLARITY.json'),
               frame=None,boot_gate=descriptor(gate),polarity_enabled=m['correction_enabled'])
        if boot=='02':
            decoded=HERE/'decode_boot02_002'
            proof=load(decoded/'VERIFIED.json')
            frame=descriptor(decoded/'frames/frame_101.jpg')
            if (not proof['crc'] or proof['raw_sha256']!=load(stages[0]/'Grid_1.json')['raw']['sha256']
                    or frame['sha256']!=proof['expected_jpeg'] or frame['sha256']!=proof['jpeg_sha256']):
                raise ValueError('archived received JPEG binding')
            e.update(frame=frame,delivery='S4 · frame101'+(' · 保留影格' if multi else ''))
        p=out/'events'/f'{i:04d}.json'
        atomic_json(p,e)
        atomic_json(out/'LATEST.json',descriptor(p))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--boot',choices=['02','03'],required=True)
    a=p.parse_args()
    archive(a.output.resolve(),a.boot)
