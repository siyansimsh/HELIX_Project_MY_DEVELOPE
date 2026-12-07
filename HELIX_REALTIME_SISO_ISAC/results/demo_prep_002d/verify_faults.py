"""Exercise unchanged RF budgets, STOPs, extra stamps, and failed COMM publication on loopback."""
import csv
from pathlib import Path
import sys
from unittest.mock import patch
import demo
from controller import descriptor, load, atomic_json
from exchange import Batch

D=Path(__file__).resolve().parent
OLD=D.parent/'demo_prep_002'
sys.path.insert(0,str(OLD))
import test_bounds
from fault_cases import corrupt

def trial(out,name,fault,expected):
    root=out/name
    fixture=OLD.parent/'demo_prep_001/decode_boot02_002/frames/frame_101.jpg'
    args=demo.parser().parse_args([str(root),'--cycles','2','--max-seconds','110','--jpeg',str(fixture),'--jpeg',str(fixture)])
    board=demo.P3BoardEmulator(root,faults=fault)
    finish=Batch.finish
    def sync_group(batch,timing):
        if name=='group_failure' and root/'decode_proof' in batch.roots:
            try:raise OSError('INJECTED_COMM_FSYNC')
            finally:
                import os
                for fd,_,_ in batch.fds.values():os.close(fd)
        return finish(batch,timing)
    with patch.object(demo,'P3BoardEmulator',return_value=board),patch.object(Batch,'finish',sync_group):
        try:demo.run(args)
        except (RuntimeError,OSError) as exc:
            if expected=='COMPLETE' or expected not in str(exc):raise
        else:assert expected=='COMPLETE',name
    top=load(root/'TDM_RECEIPT.json');native=load(root/'p3_run/P3_SESSION_RECEIPT.json')
    em=load(root/'P3_EMULATOR_RECEIPT.json')
    jobs=sorted(root.glob('JOB_*.json'))
    assert len(jobs)==len(em['tx'])==int(native['trigger_tx_calls'])
    assert native['rx_enabled_after']=='false' and not em['hardware_accessed'] and not native['cleanup_error']
    if name in ('sense_extra','comm_extra'):
        assert top['first_error']==native['first_error']==expected=='BURST_EXTRA_WINDOW_OR_LOSS'
        assert len(board.stamps)==1 and em['lost_stamps']==0
        n=16 if name=='sense_extra' else 2
        assert int(native['drain_sent'])==n-1==int(native['drain_received'])
        assert (root/f'p3_run/Burst_{len(jobs)}/raw/iq.bin').stat().st_size==(n-1)*97440
    if expected!='COMPLETE':
        assert len(jobs)==(1 if name=='sense_extra' else 2)
        assert not (root/f'p3_run/Burst_{len(jobs)}/BURST.json').exists()
        assert len(list((root/'events').glob('*.json')))==len(jobs)-1
    else:
        assert top['partial_bursts']==1 and top['status']=='COMPLETE' and len(jobs)==4
        if name=='partial_comm':
            event=load(root/'events/0002.json')
            assert event['delivery']=='PARTIAL_HOLD' and 'decoder_proof' not in event
            assert (root/'p3_run/Burst_2/BURST.json').samefile(root/'p3_run/Burst_2/CAPTURE.ready.json')
            assert top['jpeg_frames']==1
    rows=list(csv.DictReader((root/'RF_RESERVATIONS.tsv').open(),delimiter='\t'))
    assert len(rows)==len(jobs) and int(rows[-1]['grids'])==int(native['usage']['used']['total_grids'])
    return dict(expected=expected,controller=top['status'],error=top.get('first_error',top.get('error')),
                attempts=len(jobs),charged=int(rows[-1]['grids']),published=len(list((root/'events').glob('*.json'))),
                terminal=descriptor(root/'TDM_RECEIPT.json'))

if __name__=='__main__':
    out=D/'fault_cases'
    out.mkdir(exist_ok=False)
    test_bounds.HERE=OLD
    test_bounds.Radio=demo.Radio
    test_bounds.BUILD=demo.BUILD
    test_bounds.test_cases(out/'limits')
    cases={}
    for name,fault,expected in [
        ('sense_extra',{'drop_grid_seq':8},'BURST_EXTRA_WINDOW_OR_LOSS'),
        ('comm_extra',{'drop_grid_seq':17},'BURST_EXTRA_WINDOW_OR_LOSS'),
        ('partial_sense',{'miss_window_slots':[8]},'COMPLETE'),
        ('partial_comm',{'miss_window_slots':[17]},'COMPLETE'),
        ('group_failure',{},'INJECTED_COMM_FSYNC')]:
        cases[name]=trial(out,name,fault,expected)
        print(name,'PASS',flush=True)
    atomic_json(D/'FAULTS.json',dict(cases=cases,damaged_proof=corrupt(),limits=descriptor(out/'limits/VERIFIED.json')))
