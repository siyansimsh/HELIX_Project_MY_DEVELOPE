"""Serialize XSim OFDM beats as the existing P3 frequency-lane RX raw format."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np

WORDS=12180


def pack_frame(hex_bytes):
    bus=np.frombuffer(hex_bytes,dtype='>u4').reshape(WORDS,2).astype('<u4')
    # OFDM wrapper substitutes triggerOut into each I lane bit 0. The FPGA
    # returns the two AXIS words to the host in little-endian I32, Q32 order.
    bus[:,0]&=0xfffefffe
    bus[0,0]|=0x10001
    return bus.tobytes()


def validate_oracle(repo):
    root=repo/'research/HELIX_OFDM_LIVE_INPUT_REPLAY_001/replay_driver_smoke_001/trace'
    with (root/'grid.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['valid'].strip(" '")=='1']
    assert [i for i,r in enumerate(rows) if r['start'].strip(" '")=='1']==[0]
    assert [i for i,r in enumerate(rows) if r['last'].strip(" '")=='1']==[WORDS-1]
    data=bytes.fromhex(''.join(r['data_i']+r['data_q'] for r in rows))
    assert pack_frame(data)==(root/'replayed_grid.bin').read_bytes()


def collect(out,name,receipt):
    root=out/(name+'_raw')
    root.mkdir(exist_ok=True)
    counts=receipt['words_and_counts']
    n=receipt['n']
    assert counts['tlast']==n and counts['raw_words']==WORDS*n and counts['miter']>0
    validate_oracle(out.parents[2])
    hashes=[]
    with (Path(receipt['work'])/'grid.hex').open() as trace:
        for i in range(n):
            bus=bytes.fromhex(''.join(trace.readline().strip() for _ in range(WORDS)))
            assert hashlib.sha256(bus).hexdigest()==receipt['grid_sha256'][i]
            payload=pack_frame(bus)
            path=root/f'Packet_{i}.bin'
            if path.exists():
                assert path.read_bytes()==payload
            else:
                path.write_bytes(payload)
            hashes.append(hashlib.sha256(payload).hexdigest())
        assert not trace.read()
    track=dict(scope='XSIM_COMMON_RX_AFTER_EVERY_CYCLE_TWO_AGC_COMPARISON',raw_bytes_per_grid=97440,
               layout='little-endian I32 Q32; real-lane low bits carry first valid beat marker',hashes=hashes)
    (out/(name+'_WIRE.json')).write_text(json.dumps(track,indent=2)+'\n')
    return track
