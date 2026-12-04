"""Decode one real archived frame101 RX grid and compare TB and assembled JPEG after CRC."""
import argparse
from pathlib import Path
import sys

SUB = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SUB/'src'), str(SUB.parent)]
from helix_isac.capture.p3.capture import sources
from helix_isac.communication.decoder_core import decode_finite
from helix_isac.storage import atomic_json, checked, descriptor, load

def decode(stage, out, ordinal):
    pkg = load(SUB.parent/'results/isac_p3_frame101_20261112_010/ONE_CHUNK_PACKAGE.json')
    tx = pkg['measured_waveform']
    checked(tx)
    checked(pkg['jpeg'])
    run = stage/'p3_run'
    gr = load(run/f'Grid_{ordinal}.json')
    if gr['tx_waveform']['sha256'] != tx['sha256']:
        raise ValueError('different TX waveform')
    receipt = run/'P3_SESSION_RECEIPT.json'
    expected = {ordinal:(pkg['expected_tb']['sha256'],pkg['jpeg'],101,)}
    jobs = sources(receipt, expectations=expected,limit=ordinal+1)
    source = jobs[ordinal]
    profile=load(SUB.parent/'results/isac_conducted_web_20261112_003/WORKER_CONFIG.json')['profiles'][0]
    if not (out/'DECODE_RECEIPT.json').exists():
        decode_finite([source],profile,out,documents=dict(p3_session_receipt=descriptor(receipt),
                      p3_session_config=descriptor(stage/'P3_SESSION_CONFIG.json')))
    manifest=load(out/'REPLAY_MANIFEST.json')
    if checked(manifest['p3_session_receipt']) != receipt or checked(manifest['p3_session_config']) != stage/'P3_SESSION_CONFIG.json':
        raise ValueError('archived decode provenance mismatch')
    r=load(out/'DECODE_RECEIPT.json')
    row=r['completed_jobs'][0]
    if row['raw_sha256'] != source.raw['sha256'] or row['source_capture_id'] != source.capture_id:
        raise ValueError('decoded raw mismatch')
    result=dict(scope='SAVED_CONDUCTED | REPLAY',ordinal=ordinal,raw_sha256=source.raw['sha256'],
                crc=row['crc_pass'],tb_sha256=row['tb_sha256'],jpeg_sha256=row['jpeg_sha256'],
                expected_tb=expected[ordinal][0],expected_jpeg=pkg['jpeg']['sha256'])
    if result['crc'] and (result['tb_sha256']!=result['expected_tb'] or result['jpeg_sha256']!=result['expected_jpeg']):
        raise ValueError('received bytes do not match frame101')
    atomic_json(out/'VERIFIED.json',result)
    print(result)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('stage', type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--ordinal',type=int,default=1)
    args=p.parse_args()
    decode(args.stage.resolve(),args.out.resolve(),args.ordinal)
