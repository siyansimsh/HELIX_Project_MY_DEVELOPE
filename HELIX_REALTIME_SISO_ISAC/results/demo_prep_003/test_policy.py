"""Offline validation of the grant bounds, original questions, and external-log accounting."""
import argparse
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

import demo
from controller import atomic_json
from storage import Retention,DiskLimit

def test():
    with tempfile.TemporaryDirectory() as tmp:
        outside=Path(tmp)/'operator.pcap'
        outside.write_bytes(bytes(1024))
        root=Path(tmp)/'session';root.mkdir()
        store=Retention(root,2,30*1024**2,[outside])
        assert store.external_usage()==0
        with outside.open('ab') as f:f.write(bytes(11*1024**2))
        try:store.admit()
        except DiskLimit:pass
        else:raise AssertionError('external capture growth missing')
        assert store.external_usage()==11*1024**2 and outside.stat().st_size==1024+11*1024**2
    for option,value in [('--seconds','901'),('--seconds','0'),('--extend','301'),('--extend','0')]:
        dest=demo.R/'v3_rejected_input_never_created'
        args=demo.parser().parse_args([str(dest),option,value])
        try:demo.run(args)
        except ValueError:pass
        else:raise AssertionError(option)
        assert not dest.exists()
    entries=runpy.run_path(str(demo.v23.SUB/'scripts/p3-session'))
    issue=entries['authorize'];questions=[];writes=[]
    # In-memory synthetic identity only; neither a real K1 nor an authorization file is used.
    k1=dict(image='P3PDUA',boot_sha256='mock',status='PASS',method='O_DIRECT',action='put',
            verified_files=12,uuid='15FA-1B2F')
    def record(prompt):
        questions.append(prompt);return 'yes'
    args=SimpleNamespace(output=demo.R/'mock_lease_not_written',card_readback=demo.R/'fake_k1',
        rd_bursts=0,replay_copies=0,demo_bounds=[300,300,16],demo_extension_seconds=300,max_seconds=300,
        max_grids=5400,run_id='MOCK_V3',session_id='SIMULATED',operator='offline')
    with patch.dict(issue.__globals__,load=lambda p:k1 if p.name=='fake_k1' else {'P3PDUA':{'sha256':'mock'}},
                    descriptor=lambda p:{'path':'memory','sha256':'mock'},atomic_json=lambda p,r:writes.append(r)),patch('builtins.input',record):
        issue(args)
    auth=writes[0]; required=set(entries['CONFIRMATIONS'])-{'original_card_867e2b05_confirmed'}
    required.update(('k1_card_confirmed','finite_replay','terminal_renewal'))
    assert set(auth['confirmations'])==required and all(auth['confirmations'].values())
    assert auth['schema']=='P3_TDM_RF_AUTH_V3' and auth['tdm']['total_grids']==5400 and len(questions)==len(required)
    assert not args.output.exists()
    return dict(status='PASS',mode='OFFLINE_MEMORY_ONLY',initial_seconds=[1,900],extension_seconds=[1,300],
                confirmations=sorted(required),external_growth_charged_bytes=11*1024**2,physical_auth_issued=False)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('receipt',type=Path)
    out=ap.parse_args().receipt
    if out.exists():raise FileExistsError(out)
    atomic_json(out,test())
