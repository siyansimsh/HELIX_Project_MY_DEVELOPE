"""Inject a real shim FIFO/raw mismatch in the middle of each type of V2 burst."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile
from unittest.mock import patch

import demo
from demo import HERE, V1, P3BoardEmulator, atomic_json, checked, descriptor, load
from test_archive import get, server

FAULT = 'BURST_EXTRA_WINDOW_OR_LOSS'


def visible_fault(root):
    with server(root) as origin:
        usage = json.loads(get(origin+'/api/usage'))
        assert usage['terminal'] and usage['fault']==FAULT
        with tempfile.TemporaryDirectory(prefix='helix-extra-stamp-') as profile:
            dom = subprocess.run(['/usr/bin/google-chrome','--headless','--disable-gpu','--disable-background-networking',
                    '--disable-component-update','--disable-sync','--no-first-run','--disable-default-apps',
                    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1',
                    '--user-data-dir='+profile,'--virtual-time-budget=4000','--dump-dom',origin],
                    capture_output=True,text=True,timeout=35,check=True).stdout
        alert = re.search(r'<strong id="session-fault" role="alert"([^>]*)>([^<]+)</strong>',dom)
        assert alert and 'hidden' not in alert[1] and '整場已停止' in alert[2] and FAULT in alert[2]
    return alert[2]


def exercise(root, role, burst, drop_seq, copies, done_before):
    jpeg=V1/'decode_boot02_002/frames/frame_101.jpg'
    args=demo.parser().parse_args([str(root),'--cycles','3','--max-seconds','120','--jpeg',str(jpeg),
                                    '--jpeg',str(jpeg),'--jpeg',str(jpeg)])
    # The original emulator creates its stamp before applying drop_grid_seq to the RX data queue.
    # The production runner, native binary, parser, capture, and terminal handling execute normally.
    board=P3BoardEmulator(root, faults={'drop_grid_seq':drop_seq})
    with patch.object(demo,'P3BoardEmulator',return_value=board):
        try:
            demo.run(args)
        except RuntimeError as exc:
            assert str(exc)==FAULT, repr(exc)
        else:
            raise AssertionError('mixed session continued after a remaining stamp')

    tdm_path=root/'TDM_RECEIPT.json'
    tdm=load(tdm_path)
    native=load(checked(tdm['native'],root=root))
    em_path=root/'P3_EMULATOR_RECEIPT.json'
    em=load(em_path)
    assert em['hardware_accessed'] is False and not em['error']
    assert native['mode']==tdm['mode']=='OFFLINE_SHIM'
    assert native['status']==tdm['status']=='FAULT' and native['first_error']==tdm['first_error']==tdm['end_reason']==FAULT
    assert native['cleanup_error']==tdm['cleanup_error']=='' and native['rx_enabled_after']=='false' and not em['rx_enabled_after']
    assert board.registers[0xB000C010]==board.registers[0xB000C018]==0
    assert em['lost_stamps']==0 and em['faults']=={'drop_grid_seq':drop_seq}
    assert int(native['stats']['done32_before'])==done_before and int(native['stats']['done32_after'])==done_before+copies
    terminal=0xd4d10000 | (copies-1)
    assert int(native['drain_status'])==terminal and native['drain_timeout']=='true'
    assert int(native['drain_sent'])==int(native['drain_received'])==copies-1
    seqs=list(range(done_before+1,done_before+copies+1))
    witness=em['synthetic_window_witness']
    assert sorted(map(int,witness))==list(range(1,seqs[-1]+1))
    assert list(board.stamps)==[(seqs[-1],witness[str(seqs[-1])]['tick'])]
    assert sum(e['event']=='STAMP_POP' for e in em['events'])==len(witness)-1
    failed=root/'p3_run'/f'Burst_{burst}'
    delivered=[witness[str(seq)]['raw_sha256'] for seq in seqs if seq!=drop_seq]
    assert len(list((failed/'raw').glob('Packet_*.bin')))==len(delivered)
    for i,digest in enumerate(delivered):
        raw=descriptor(failed/'raw'/f'Packet_{i}.bin')
        assert (raw['size_bytes'],raw['sha256'])==(97440,digest)
    assert not (failed/'BURST.json').exists() and not list(failed.glob('Grid_*.json'))
    assert not (root/f'JOB_{burst+1}.json').exists() and not (root/'p3_run'/f'Burst_{burst+1}').exists()
    assert len(em['tx'])==em['commands']['triggerTX']==em['commands']['drain']==int(native['trigger_tx_calls'])==burst<6
    assert int(native['bursts_finished'])==burst-1
    assert load(root/f'JOB_{burst}.json')['role']==role
    publications=load(checked(tdm['publications']))['events']
    assert len(publications)==burst-1 and all(e['state']=='COMPLETE' for e in publications)
    for i in range(1,burst):
        folder=root/'p3_run'/f'Burst_{i}'
        b=load(folder/'BURST.json')
        for j in range(int(b['drain_received'])):
            row=load(folder/f'Grid_{j}.json')
            sample=witness[row['stamp']['seq']]
            assert int(row['stamp']['tick'])==sample['tick'] and row['raw']['sha256']==sample['raw_sha256']
    return dict(role=role,failed_burst=burst,planned_bursts=6,opened_stamps=len(seqs),
                dropped_grid_seq=drop_seq,raw_received=len(delivered),drain_terminal=hex(terminal),
                residual_fifo=[dict(seq=seq,tick=tick) for seq,tick in board.stamps],
                lost=em['lost_stamps'],subsequent_uploads=0,published_grids_from_failed_burst=0,
                previous_verified_bursts=burst-1,rx_enabled_after=False,replay_request_after=0,replay_echo_after=0,
                top_level_reason=tdm['end_reason'],dashboard_alert=visible_fault(root),
                native_receipt=tdm['native'],tdm_receipt=descriptor(tdm_path),shim_receipt=descriptor(em_path))


def verify(out):
    out.mkdir(exist_ok=False)
    # Both failures precede additional budgeted work. In COMM only the second raw arrives.
    cases=[exercise(out/'sense','SENSE',3,34,16,18),exercise(out/'comm','COMM',4,35,2,34)]
    healthy=HERE/'partial_final/session'
    with server(healthy) as origin:
        used=json.loads(get(origin+'/api/usage'))
        assert used['terminal'] and used['reason']=='GRID_LIMIT' and not used.get('fault')
    release=load(demo.BUILD/'BUILD_RECEIPT.json')
    atomic_json(out/'VERIFIED.json',dict(status='PASS',scope='LOCALHOST_SHIM',new_rf_operations=0,
               parent_review=descriptor(HERE/'REVIEW.json'),binary=descriptor(checked(release['binary'])),
               cases=cases,paired_partial_control=descriptor(healthy/'TDM_RECEIPT.json'),
               sources={n:descriptor(HERE/n) for n in ('demo.py','viewer.py','usage.js','test_extra_stamp.py')}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    verify(p.parse_args().output.resolve())
