"""A failed durable charge can never produce a simulated TX or a fresh retry."""
import os
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch
import demo
from controller import load, descriptor, atomic_json

D=Path(__file__).resolve().parent
root=D/'fault_cases/charge_io_error'
root.mkdir(exist_ok=False)
cfg=dict(mode='OFFLINE_SHIM',run_id='TDM23_TEST_CHARGE_FAILURE',build=descriptor(demo.BUILD/'BUILD_RECEIPT.json'),
         waveform=descriptor(demo.rd.historical_tx()),limits=demo.limits(1,1,16,18,60))
with tempfile.TemporaryDirectory(prefix='tdm23-inject-') as scratch:
    library=Path(scratch)/'test-charge-fsync.so'
    subprocess.run(['cc','-O2','-shared','-fPIC','-o',library,D/'test_charge_failure.c','-ldl'],check=True)
    start=subprocess.Popen
    def offline_start(argv,*,env,**kw):
        assert argv[1]=='--offline-shim' and 'HELIX_P3_OFFLINE_SHIM_MAP' in env
        return start(argv,env=dict(env,LD_PRELOAD=str(library)+':'+env['LD_PRELOAD'],
                          HELIX_TEST_RESERVATION_PATH=str(root/'RF_RESERVATIONS.tsv')),**kw)
    with demo.P3BoardEmulator(root) as board:
        with patch.object(subprocess,'Popen',offline_start):
            radio=demo.Radio(root,cfg,demo.now()+60*10**9,None,board)
        try:
            try:radio.capture('SENSE',cfg['waveform'])
            except RuntimeError as ex:assert 'evidence fsync failed' in str(ex)
            else:raise AssertionError('reservation sync failure not propagated')
        finally:radio.close()
em=load(root/'P3_EMULATOR_RECEIPT.json');t=load(root/'p3_run/P3_SESSION_RECEIPT.json')
assert not em['hardware_accessed'] and not em['tx'] and not em['commands'].get('drain',0)
assert int(t['trigger_tx_calls'])==0 and t['status']=='FAULT' and t['rx_enabled_after']=='false'
assert t['first_error']=='evidence fsync failed' and int(t['usage']['used']['total_grids'])==16
atomic_json(D/'CHARGE_FAILURE.json',dict(status='PASS',mode='LOCALHOST_SHIM',failed_reservation_fsync=True,
                   charged_conservatively=16,drain_requests=0,uploads=0,native=descriptor(root/'p3_run/P3_SESSION_RECEIPT.json')))
