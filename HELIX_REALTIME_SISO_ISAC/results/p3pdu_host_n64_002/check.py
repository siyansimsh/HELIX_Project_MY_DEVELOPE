from pathlib import Path
import sys

out = Path(__file__).resolve().parent
pr = out.parents[1]
sys.path[:0] = [str(pr/'src'),str(pr.parent)]
from helix_isac.capture.p3.session import grid_records, run_offline, write_config
from helix_isac.storage import atomic_json, descriptor

wave = descriptor(pr/'results/p3_replay_test_003/inputs/frame101_Waveform_0.bin')
build = pr/'results/p3pdu_host_001'
cases = {}
for n in (16,64):
    run = out/f'N{n}'
    config = write_config(run, mode='OFFLINE_SHIM', run_id=f'P3PDU_SHIM_N{n}', max_seconds=45,
                          max_grids=n, waveforms=[wave], replay_copies=n, burst_drain=True)
    outcome = run_offline(build,config,timeout=80)
    rec, model = outcome['receipt'], outcome['emulator']
    rows = grid_records(run)
    assert outcome['returncode'] == 0 and rec['status']=='COMPLETE', (rec['status'],rec['first_error'])
    assert not model['rx_enabled_after'] and rec['rx_enabled_after'] == 'false'
    assert int(rec['trigger_tx_calls'])==len(model['tx'])==1
    assert len(rows)==int(rec['drain_received'])==int(rec['drain_sent'])==n
    assert rec['drain_timeout']=='false' and int(rec['stats']['done32_after'])-int(rec['stats']['done32_before'])==n
    for i, row in enumerate(rows,1):
        oracle = model['synthetic_window_witness'][str(i)]
        assert row['raw']['sha256']==oracle['raw_sha256'] and int(row['raw']['size_bytes'])==97440
        assert int(row['stamp']['lost'])==0 and int(row['stamp']['seq'])==i
        assert int(row['stamp']['tick'])==oracle['tick']==(1<<32)+(i-1)*123776
    cases[str(n)] = dict(complete=len(rows),done32_delta=n,tick_step=123776,native=descriptor(run/'p3_run/P3_SESSION_RECEIPT.json'),
                         emulator=descriptor(run/'P3_EMULATOR_RECEIPT.json'))
atomic_json(out/'RECEIPT.json',dict(status='PASS',scope='SYNTHETIC_LOCALHOST',build=descriptor(build/'BUILD_RECEIPT.json'),cases=cases))
print('PASS',list(cases))
