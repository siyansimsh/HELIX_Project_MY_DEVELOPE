"""Native deadline and receipt identity tests with no renderer, MATLAB or physical mode."""
from pathlib import Path
import argparse
from base import D,v23
from capture import Radio,InjectionBoard
from controller import atomic_json,load,descriptor
from lease import now,NS

def trial(root,kind):
    root.mkdir()
    (root/'authorizations').mkdir()
    seconds=8
    cfg=dict(mode='OFFLINE_SHIM',run_id='LEASE_V3_'+kind,limits=v23.limits(seconds,seconds,16,18*seconds,seconds),
             waveform=descriptor(v23.rd.historical_tx()),extension_seconds=3,build=descriptor(D/'native_final/BUILD_RECEIPT.json'))
    deadline=now()+seconds*NS
    with InjectionBoard(root) as board:
        radio=Radio(root,cfg,deadline,None,board)
        try:
            radio.capture('SENSE',cfg['waveform'])
            pin=radio.sha
            if kind=='wrong_chain':
                p=root/'authorizations/renew_1.json'
                atomic_json(p,dict(schema='P3_DEMO_RENEWAL_V3',number=1,run_id=cfg['run_id'],mode='OFFLINE_SHIM',
                    config_sha256=pin,previous_sha256='0'*64,previous_deadline_ns=deadline,confirmed_ns=now(),
                    deadline_ns=deadline+3*NS,extension_seconds=3,decision='yes'))
            radio.proc.wait(timeout=15)
            result=load(root/'p3_run/P3_SESSION_RECEIPT.json')
            assert int(result['trigger_tx_calls'])==1 and result['rx_enabled_after']=='false'
            if kind=='wrong_chain':
                assert result['first_error']=='RENEWAL_IDENTITY_OR_TIME' and radio.proc.returncode!=0
            else:
                assert now()>=deadline and result['end_reason']=='SECONDS_LIMIT' and radio.proc.returncode==0
            assert not list((root/'authorizations').glob('accepted*'))
        finally:radio.close()
    return dict(case=kind,observed_end=result['first_error'] or result['end_reason'],tx=1,
                native=descriptor(root/'p3_run/P3_SESSION_RECEIPT.json'))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('output',type=Path)
    root=ap.parse_args().output.resolve();root.mkdir()
    atomic_json(root/'VERIFIED.json',dict(status='PASS',scope='NATIVE_LOCALHOST',
                cases=[trial(root/k,k) for k in ('host_idle','wrong_chain')]))
