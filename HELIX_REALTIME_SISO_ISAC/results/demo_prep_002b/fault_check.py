"""The packed index may be committed only after native extra-stamp validation."""
from pathlib import Path
import sys
import shutil
from controller import HERE,v2
from demo import Radio,BUILD
from packed import Packed

def run(out,drop,role,miss=None):
    out.mkdir(parents=True,exist_ok=False)
    cfg=dict(mode='OFFLINE_SHIM',run_id='PACK_TEST_'+role,
             waveform=v2.descriptor(v2.rd.historical_tx()),build=v2.descriptor(BUILD/'BUILD_RECEIPT.json'),
             limits=v2.limits(2,2,16,36,30))
    fault={'drop_grid_seq':drop} if drop else {'miss_window_slots':[miss]}
    (out/'encoder').mkdir()
    job=HERE.parent/'demo_prep_002/mixed30_final/session/encoder/ENCODE_JOB_000.json'
    encoded=out/'encoder'/job.name;shutil.copyfile(job,encoded)
    state=[]
    with v2.P3BoardEmulator(out,faults=fault) as board:
        radio=Radio(out,cfg,v2.now()+30_000_000_000,None,board)
        try:
            try:
                for kind in (['SENSE','COMM'] if role=='COMM' else ['SENSE']):
                    p=radio.capture(kind,cfg['waveform']) if kind=='SENSE' else radio.capture('COMM',v2.load(encoded)['job']['waveforms'][0],encoded=v2.descriptor(encoded),chunk=0)
                    r=v2.load(p);pack=Packed(p.parent);state.append(dict(role=kind,status=r['status'],n=len(pack.rows)))
            except RuntimeError as exc:
                if not drop or str(exc)!='BURST_EXTRA_WINDOW_OR_LOSS':raise
            if drop:
                i=len(state)+1;dir=out/'p3_run'/f'Burst_{i}'
                assert not (dir/'Grid.index.json').exists() and not (dir/'BURST.json').exists() and (dir/'raw/iq.bin').stat().st_size>0
                radio.proc.wait(timeout=40)
            else:
                assert state[0]==dict(role='SENSE',status='PARTIAL',n=15)
                (out/'STOP_REQUEST.json').touch();radio.proc.wait(timeout=40)
        finally:radio.close()
    terminal=v2.load(out/'p3_run/P3_SESSION_RECEIPT.json')
    assert terminal['rx_enabled_after']=='false' and not terminal['cleanup_error']
    assert terminal['first_error']=='BURST_EXTRA_WINDOW_OR_LOSS' if drop else terminal['end_reason']=='OPERATOR_STOP'
    return dict(role=role,published=state,first_error=terminal['first_error'],end=terminal['end_reason'],rx_closed=True)

if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    rows=[run(root/'sense',16,'SENSE'),run(root/'comm',18,'COMM'),run(root/'partial',None,'SENSE',miss=8)]
    v2.atomic_json(root/'VERIFIED.json',dict(cases=rows))
