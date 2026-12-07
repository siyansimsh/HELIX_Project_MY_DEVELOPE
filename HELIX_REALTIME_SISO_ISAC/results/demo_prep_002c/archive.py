"""Recompute physical products from sealed RX input with the V2.2 decoder and packed RD reader."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile

import numpy as np
import demo
from controller import v2, checked, descriptor, load, atomic_json, compute
from exchange import SessionTiming
from workers import FastDecoder
from proof import seal
from packed import Packed, import_legacy, bind as packed_bind
from helix_isac.capture.p3.tdm_grid import bind as legacy_bind
from saved_decode import decode

D=Path(__file__).resolve().parent
SESSIONS=dict(BOOT02='demo_prep_002/archive_final/BOOT02',BOOT03='demo_prep_002/archive_final/BOOT03',
              a='tdm2_20261207_175642',b='tdm2_30_20261207_180310',c='tdm2_30_20261207_180847',
              short='tdm21_20261207_201640',long='tdm21_20261207_202542')


def stable(v):
    return json.dumps(v,sort_keys=True,allow_nan=False,separators=(',',':')).encode()


def sense(e):
    folder=checked(e['receipt']).parent
    original=load(checked(e['rd']))
    assert checked(original['burst_receipt'])==checked(e['receipt'])
    with tempfile.TemporaryDirectory(prefix='helix-v22-pack-') as temp:
        if not (folder/'Grid.index.json').exists():
            dest=Path(temp)/'pack'
            import_legacy(folder,dest);folder=dest
        pack=Packed(folder)
        raw,corrected,meta=compute(folder,e['aperture'],e['polarity_enabled'],conducted=True,packed=pack)
        ary={}
        for name,a in [('original',raw),('corrected',corrected)]:
            if a is None:
                assert 'array' not in original.get(name,{})
                continue
            buf=io.BytesIO();np.save(buf,a,allow_pickle=False)
            pin=original[name].pop('array')
            assert buf.getvalue()==checked(pin).read_bytes()
            ary[name]=pin['sha256']
        original.pop('burst_receipt')
        assert stable(meta)==stable(original)
        return dict(id=e['name'],receipt=e['receipt']['sha256'],arrays=ary,
                    polarity_and_science_sha256=hashlib.sha256(stable(meta)).hexdigest(),windows=len(pack.rows))


class SavedDecoder(FastDecoder):
    def binding(self,ordinal):
        if load(self.config).get('storage_format')=='P3_IQ_PACK_V1':
            # Create reconstructed w1 only below this new replay root.
            return packed_bind(self.config,ordinal,self.root/'replay_w1')
        return legacy_bind(self.config,ordinal)

    def bind_source(self,ordinal,source):
        expected,proof=self.binding(ordinal)
        if source!=expected:raise ValueError('saved RX identity differs')
        return proof


def replay(label,dest):
    root=D.parent/SESSIONS[label]
    dest.mkdir(exist_ok=False,parents=True)
    events=[load(p) for p in sorted((root/'events').glob('*.json'))]
    result=dict(source=str(root),scope='SAVED_CONDUCTED | REPLAY',sense=[],jpeg=[])
    for event in events:
        if event['role']=='SENSE':result['sense'].append(sense(event))
    comm=[e for e in events if e['role']=='COMM']
    if comm:
        with SessionTiming(dest) as timer:
            decoder=SavedDecoder(root/'TDM_CONFIG.json',dest/'decoder',timer)
            try:
                decoder.start()
                for i,e in enumerate(comm):
                    assert e['state']=='COMPLETE' and e['crc']
                    source,_=decoder.binding(i)
                    with timer.batch('decoder') as group:
                        decoder.publish(source)
                        obs=decoder.collect()
                        pin=seal(decoder,i,dest/'proofs')
                        group.sealed_scratch=(decoder.root/'ipc',decoder.root/'jobs')
                    assert obs.crc_pass and obs.tb_sha256==e['rx_tb_sha'] and obs.jpeg==checked(e['frame']).read_bytes()
                    result['jpeg'].append(dict(id=e['name'],raw=source.raw['sha256'],tb=obs.tb_sha256,jpeg=e['frame']['sha256'],proof=pin['sha256']))
                decoder.finish()
            finally:decoder.close()
    elif label=='BOOT02':
        stage=checked(events[0]['receipt']).parent.parent
        decode(stage,dest/'finite',1)
        assert (dest/'finite/frames/frame_101.jpg').read_bytes()==checked(events[0]['frame']).read_bytes()
        reference=load(dest/'finite/VERIFIED.json')
        from helix_isac.capture.p3.capture import sources
        pkg=load(demo.SUB.parent/'results/isac_p3_frame101_20261112_010/ONE_CHUNK_PACKAGE.json')
        expected={1:(pkg['expected_tb']['sha256'],pkg['jpeg'],101)}
        receipt=stage/'p3_run/P3_SESSION_RECEIPT.json'
        class Frame101(FastDecoder):
            def bind_source(self,index,candidate):
                bound=sources(receipt,expectations=expected,limit=2)[1]
                if index!=0 or candidate!=bound:raise ValueError('finite frame101 source')
                return dict(p3_session_receipt=descriptor(receipt))
        cfg=dest/'SAVED_SOURCE.json'
        atomic_json(cfg,dict(schema='P3_TDM_HOST_V2',mode='OFFLINE_SHIM',finite_input=descriptor(receipt)))
        with SessionTiming(dest) as timer:
            decoder=Frame101(cfg,dest/'decoder',timer)
            # The older S4 predates mixed-slot admissions. Select the native P3 receipt
            # validator using the same independently pinned evidence as its finite decode.
            decoder.documents=dict(p3_session_receipt=descriptor(receipt),
                                   p3_session_config=descriptor(stage/'P3_SESSION_CONFIG.json'),
                                   decoder_profile=decoder.documents['decoder_profile'])
            identity=decoder.root/'SOURCE_IDENTITY.json'
            atomic_json(identity,dict(load(identity),source_documents=decoder.documents,
                                      allocation_config=descriptor(cfg)))
            try:
                decoder.start()
                with timer.batch('decoder') as group:
                    decoder.publish(sources(receipt,expectations=expected,limit=2)[1])
                    obs=decoder.collect()
                    pin=seal(decoder,0,dest/'proofs')
                    group.sealed_scratch=(decoder.root/'ipc',decoder.root/'jobs')
                assert obs.crc_pass and obs.tb_sha256==reference['tb_sha256'] and obs.jpeg==checked(events[0]['frame']).read_bytes()
                decoder.finish()
            finally:decoder.close()
        result['jpeg'].append(dict(reference,proof=pin['sha256']))
    atomic_json(dest/'EQUIVALENCE.json',result)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('output',type=Path)
    args.add_argument('labels',nargs='*',default=list(SESSIONS))
    for label in (a:=args.parse_args()).labels:
        replay(label,a.output.resolve()/label)
        print(label,'PASS',flush=True)
