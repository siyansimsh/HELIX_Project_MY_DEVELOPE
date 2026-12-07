"""Rebuild products from archived IQ bytes after converting to the packed reader."""
import argparse
from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent; V2=HERE.parent/'demo_prep_002'
sys.path.insert(0,str(V2))
import demo as base
from helix_isac.capture.p3.tdm_grid import bind as old_bind
from helix_isac.communication.rolling_decoder import RollingDecoderSession
from helix_isac.storage import checked, descriptor, load
sys.path.insert(0,str(HERE))
from packed import import_legacy,legacy_view,Packed
from packed import cached_window
from polarity import compute
sys.path.insert(0,str(HERE.parents[1]/'runbooks/p3_p0'))
from check_agc_polarity import evaluate

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,default=lambda val:val.item()).encode()

def replay_map(event,output):
    folder=checked(event['receipt']).parent
    import_legacy(folder,output)
    ref=load(checked(event['rd']))
    with legacy_view(output) as view:
        orig,corr,meta=compute(view,event['aperture'],event['polarity_enabled'],conducted=True)
        for variant,array in [('original',orig),('corrected',corr)]:
            if array is None:
                assert variant not in ref or 'array' not in ref[variant]
            else:
                b=io.BytesIO();np.save(b,array,allow_pickle=False)
                assert b.getvalue()==checked(ref[variant]['array']).read_bytes(),folder
        # Compare every numeric phase, mixed-symbol classification, mask and sign.
        for key in ['windows','signed_mask','mask','quality','missing_slots','slots_relative_to_first']:
            assert canonical(ref.get(key))==canonical(meta.get(key)),(folder,key)
        if folder.name.startswith('Burst_') and folder.parents[1].name.startswith('tdm2'):
            group={'tdm2_20261207_175642':'a','tdm2_30_20261207_180310':'b','tdm2_30_20261207_180847':'c'}[folder.parents[1].name]
            old=load(HERE.parent/'demo_onboard_20261207/polarity'/f"{group}_{int(folder.name.split('_')[1]):02d}.json")
        else:old=evaluate(folder,event['aperture'])
        result=evaluate(view,event['aperture'])
        assert canonical(result)==canonical(old),folder
    return dict(source=event['receipt'],n=event['aperture'],arrays={v:ref[v]['array']['sha256'] for v in ('original','corrected') if v in ref and 'array' in ref[v]},
                polarity_sha256=hashlib.sha256(canonical(old)).hexdigest())

class ReplayDecoder(RollingDecoderSession):
    """Authorize one saved w1 by the original native/encoder binding before using the exported IQ."""
    def source_pair(self,index):
        old,proof=old_bind(self.config,index)
        record=load(self.config.parent/'decode_inputs'/f'{index:04d}.json')
        folder=checked(record['receipt']).parent
        packed=self.archive/folder.name
        if not packed.exists():import_legacy(folder,packed)
        reader=Packed(packed)
        pin=cached_window(reader,1,self.archive/'decoder_input')
        assert checked(pin).read_bytes()==checked(old.raw).read_bytes()
        return replace(old,raw=pin),dict(proof,packed_index=descriptor(packed/'Grid.index.json'))
    def bind_source(self,index,source):
        expected,proof=self.source_pair(index)
        if expected!=source:raise ValueError('saved RX source mismatch')
        return proof

def replay(root,out,name,do_decode):
    out.mkdir(parents=True,exist_ok=False)
    events=[load(e) for e in sorted((root/'events').glob('*.json'))]
    result=dict(name=name,rd=[],jpeg=[])
    if do_decode and name in ('a','b','c'):
        dec=ReplayDecoder(None,out/'decoder',p3_tdm_config=root/'TDM_CONFIG.json')
        dec.config=root/'TDM_CONFIG.json';dec.archive=out/'comm'
        try:
            dec.start()
            for e in events:
                if e['role']!='COMM':continue
                source,_=dec.source_pair(dec.submitted);dec.publish(source);obs=dec.collect()
                expected=checked(e['frame']).read_bytes()
                assert obs.crc_pass and obs.jpeg==expected and obs.tb_sha256==e['rx_tb_sha']
                result['jpeg'].append(dict(sha256=e['frame']['sha256'],tb_sha256=e['rx_tb_sha'],burst=e['name']))
            dec.finish()
        finally:dec.close()
    elif do_decode and name=='BOOT02':
        from saved_decode import decode
        stage=checked(events[0]['receipt']).parent.parent
        # Explicitly tie the packed w1 to the actual raw passed to the pinned finite decoder.
        target=out/'S4';import_legacy(stage/'p3_run',target)
        assert Packed(target).window(1)==Path(load(stage/'p3_run/Grid_1.json')['raw']['path']).read_bytes()
        decode(stage,out/'finite',1)
        assert (out/'finite/frames/frame_101.jpg').read_bytes()==checked(events[0]['frame']).read_bytes()
        result['jpeg'].append(load(out/'finite/VERIFIED.json'))
    if not do_decode:
        for e in events:
            if e['role']=='SENSE':result['rd'].append(replay_map(e,out/e['name']))
    (out/'EQUIVALENCE.json').write_bytes(canonical(result))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['maps','jpeg']);p.add_argument('new_directory',type=Path)
    a=p.parse_args()
    for label,path in [('BOOT02',V2/'archive_final/BOOT02'),('BOOT03',V2/'archive_final/BOOT03'),
                       ('a',HERE.parent/'tdm2_20261207_175642'),('b',HERE.parent/'tdm2_30_20261207_180310'),
                       ('c',HERE.parent/'tdm2_30_20261207_180847')]:
        replay(path,a.new_directory.resolve()/label,label,a.phase=='jpeg')
