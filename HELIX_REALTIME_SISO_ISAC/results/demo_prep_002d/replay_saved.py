"""Rebuild the seven conducted reference products. Write only in the new replay tree."""
from contextlib import ExitStack
import hashlib
from pathlib import Path
import shutil
import sys
import demo   # loads the release's scientific readers and MATLAB workers
from archive import SESSIONS, SavedDecoder, replay as replay_finite, sense
from exchange import SessionTiming
from controller import checked, load, descriptor, atomic_json
from comm_group import GroupProducts
from packed import import_legacy, Packed
from check import inspect_proof
import polarity_replay

D=Path(__file__).resolve().parent
V22=D.parent/'demo_prep_002c'

def stage_capture(source,dest):
    if (source/'Grid.index.json').exists():
        (dest/'raw').mkdir(parents=True)
        shutil.copyfile(source/'raw/iq.bin',dest/'raw/iq.bin')
        shutil.copyfile(source/'Grid.index.json',dest/'Grid.index.json')
        receipt=load(source/'BURST.json')
    else:
        import_legacy(source,dest)
        receipt=load(dest/'BURST.json')
        (dest/'BURST.json').unlink()  # disposable conversion in this replay only
    pending=dest/'CAPTURE.ready.json'
    atomic_json(pending,dict(receipt,comm_persistence='P3_COMM_GROUP_V1'))
    return pending

def replay(label,dest):
    root=D.parent/SESSIONS[label]
    if label=='BOOT02':
        replay_finite(label,dest)
        return load(dest/'EQUIVALENCE.json')
    dest.mkdir(parents=True,exist_ok=False)
    events=[load(p) for p in sorted((root/'events').glob('*.json'))]
    result=dict(source=str(root),scope='SAVED_CONDUCTED | REPLAY',sense=[],jpeg=[])
    for e in events:
        if e['role']=='SENSE':result['sense'].append(sense(e))
    comm=[e for e in events if e['role']=='COMM']
    if comm:
        cfg=root/'TDM_CONFIG.json'
        with SessionTiming(dest) as timer:
            dec=SavedDecoder(cfg,dest/'decoder',timer)
            try:
                dec.start()
                product=GroupProducts(dest,cfg,dec,0,timer)
                for i,e in enumerate(comm):
                    assert e['state']=='COMPLETE' and e['crc']
                    source,_=dec.binding(i)
                    folder=dest/'captures'/str(i)
                    pending=stage_capture(checked(e['receipt']).parent,folder)
                    pack=Packed(folder,receipt_path=pending)
                    assert hashlib.sha256(pack.window(1)).hexdigest()==source.raw['sha256']
                    with ExitStack() as stack:
                        group=stack.enter_context(timer.batch('decoder','decode_proof',folder.relative_to(dest)))
                        product.comm_pending=pending,group,stack
                        dec.publish(source)
                        obs=dec.collect()
                        expected=checked(e['frame']).read_bytes()
                        assert obs.crc_pass and obs.tb_sha256==e['rx_tb_sha'] and obs.jpeg==expected
                        event=dict(role='COMM',name=e['name'],state='COMPLETE',crc=True,receipt=descriptor(pending))
                        product.event(event,0)
                        product.comm_pending=None
                    assert (folder/'BURST.json').samefile(pending)
                    assert Packed(folder).payload==pack.payload
                    proof=event['decoder_proof']
                    assert inspect_proof(checked(proof))['result']['jpeg_sha256']==e['frame']['sha256']
                    result['jpeg'].append(dict(id=e['name'],raw=source.raw['sha256'],tb=obs.tb_sha256,
                                               jpeg=e['frame']['sha256'],proof=proof['sha256']))
                dec.finish()
            finally:dec.close()
    atomic_json(dest/'EQUIVALENCE.json',result)
    return result

def evidence(row):
    return {k:v for k,v in row.items() if k!='proof' and k!='path'}

if __name__=='__main__':
    results={}
    refs=load(V22/'REVIEW.json')['archived']
    for name in SESSIONS:
        dest=D/'physical_replay_verified'/name
        generated=replay(name,dest)
        ref_pin=refs[name]['receipt']
        ref_path=Path(ref_pin['path'])
        assert descriptor(ref_path)['sha256']==ref_pin['sha256'],name
        ref=load(ref_path)
        assert generated['sense']==ref['sense'],name
        assert [evidence(j) for j in generated['jpeg']]==[evidence(j) for j in ref['jpeg']],name
        results[name]=dict(equivalence=descriptor(dest/'EQUIVALENCE.json'),reference=refs[name]['receipt'],
                sense=len(ref['sense']),arrays=sum(len(e['arrays']) for e in ref['sense']),
                windows=sum(e['windows'] for e in ref['sense']),jpeg=len(ref['jpeg']))
        print(name,results[name]['arrays'],results[name]['jpeg'],flush=True)
    signs=polarity_replay.compare()
    assert signs==load(V22/'POLARITY_REPLAY.json')
    atomic_json(D/'POLARITY_REPLAY.json',signs)
    atomic_json(D/'ARCHIVE.json',dict(status='PASS',groups=results,
        phase_checker=descriptor(D/'POLARITY_REPLAY.json'),reference=descriptor(V22/'POLARITY_REPLAY.json')))
