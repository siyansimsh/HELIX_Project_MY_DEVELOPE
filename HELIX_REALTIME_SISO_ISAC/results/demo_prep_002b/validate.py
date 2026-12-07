"""Verify a complete packed shim session at the RX, product, durability and UI boundaries."""
import argparse
import json
from pathlib import Path
import re
import sys
from controller import v2
from packed import Packed
from viewer import state

def verify(root):
    em=v2.load(root/'P3_EMULATOR_RECEIPT.json');term=v2.load(root/'TDM_RECEIPT.json')
    native=v2.load(v2.checked(term['native']));cfg=v2.load(root/'TDM_CONFIG.json')
    assert native['rx_enabled_after']=='false' and not native['cleanup_error']
    pubs=v2.load(v2.checked(term['publications']))['events']
    rows=[];done=0;seen=set()
    tx=em['tx']
    for pe in pubs:
        e=v2.load(root/'events'/f"{pe['number']:04d}.json")
        if not e.get('receipt'):continue
        f=v2.checked(e['receipt']).parent;b=v2.load(f/'BURST.json');pack=Packed(f)
        assert int(b['done32_before'])==done
        done+=int(b['replay_copies'])
        assert int(b['done32_after'])==done and int(b['lost_after'])==0
        uploaded=tx[int(b['burst'])-1]['sha256']
        if e['role']=='SENSE':assert uploaded==cfg['waveform']['sha256']
        else:
            assert uploaded not in seen;seen.add(uploaded)
            if e['state']=='COMPLETE':assert e['crc'] and v2.checked(e['frame']).stat().st_size>0
        assert not list(f.glob('Grid_*.json')) and not list((f/'raw').glob('Packet_*.bin'))
        for j,grid in enumerate(pack.rows):
            s=grid['stamp'];w=em['synthetic_window_witness'][str(s['seq'])]
            assert int(s['tick'])==w['tick'] and grid['raw']['sha256']==w['raw_sha256'] and grid['tx_waveform']['sha256']==uploaded
        rows.append(dict(index=b['burst'],n=len(pack.rows),packed_bytes=len(pack.payload),state=e['state'],role=e['role']))
    if rows:
        view=state(root,None,None,False)
        assert view['total']==len(pubs) and view['rf']['done32']==done
    for pin in term['performance'].values():v2.checked(pin)
    times=[json.loads(x) for x in (root/'HOST_TIMES.jsonl').read_text().splitlines()]
    syncs=(root/'native_sync.tsv').read_text().splitlines()
    if term['jpeg_frames']:
        assert {'decoder.source_verify','decoder.slot_prepare_publish','decoder.slot_commit','decoder.ack_prepare','decoder.worker_receipt'} <= {x['phase'] for x in times}
        assert any(x['kind']=='python_fsync' and Path(x['path']).name.lstrip('.').startswith('ACK') for x in times)
        assert any(x['kind']=='worker_clock' for x in times)
    assert syncs and all(line.split('\t')[2]=='0' for line in syncs)
    samples=[json.loads(x) for x in (root/'SYSTEM.jsonl').read_text().splitlines()]
    assert samples and samples[0]['diskstats']
    assert (root/'LATEST.json').is_symlink() if pubs else not (root/'LATEST.json').exists()
    assert len(rows)==len(tx) if native['status']=='COMPLETE' else len(rows)<=len(tx)
    return dict(session=term['config'],terminal=term['end_reason'],rows=rows,jpeg=term['jpeg_frames'],maps=term['rd_maps'],
             native_fsync=len(syncs),system_samples=len(samples),python_fsync=sum(x['kind']=='python_fsync' for x in times),
             worker_jobs=sum(x['kind']=='worker_clock' for x in times),seen_done32=done,passed=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('session',type=Path);a.add_argument('output',type=Path)
    args=a.parse_args();v2.atomic_json(args.output,verify(args.session))
