"""Reject an encoder flush failure before COMM, retain old IQ on a journal failure."""
import os
import sys
from pathlib import Path
import json
from unittest.mock import patch

D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'demo_prep_003'))
import demo
from controller import load

def test(case):
    root=D/('fault_check2_'+case)
    original=demo.v23.Telemetry
    hits=[]
    class Fault(original):
        def __init__(self,root):
            super().__init__(root)
            sync=self.fsync
            def injected(fd):
                name=os.readlink('/proc/self/fd/'+str(fd))
                if ((case=='encoder' and name.endswith('/RING_RELEASE.json')) or
                   (case=='retired' and '/retired/.SENSE_' in name)):
                    hits.append(name);raise OSError('test injected evidence flush failure')
                return sync(fd)
            self.fsync=injected
    with patch.object(os,'fsync',os.fsync), patch.object(demo.v23,'Telemetry',Fault):
        result=demo.run(demo.parser().parse_args([str(root),'--port','0','--seconds','90','--keep','1',
                               '--fixture',str(D.parent/'demo_prep_002/mixed30_final/fixtures/000.jpg')]))
    assert hits and result['status']=='FAULT' and 'test injected' in result['first_error'],result
    native=load(root/'p3_run/P3_SESSION_RECEIPT.json')
    assert native['rx_enabled_after']=='false' and native['hardware_accessed']=='false'
    charges=(root/'RF_RESERVATIONS.tsv').read_text().splitlines()[1:]
    if case=='encoder':
        assert not any(row.split('\t')[1]=='COMM' for row in charges)
    else:
        raw=root/'p3_run/Burst_1/raw/iq.bin'
        assert raw.is_file() and not (root/'retired/SENSE_0001.json').exists()
        assert demo.descriptor(raw)['sha256']==load(raw.parents[1]/'Grid.index.json')['container']['sha256']
    return dict(case=case,outcome=result['first_error'],charges=[r.split('\t')[:3] for r in charges],
                rx_enabled_after=native['rx_enabled_after'],hits=len(hits),terminal=demo.descriptor(root/'TDM_RECEIPT.json'),old_iq_intact=case=='retired')

if __name__=='__main__':
    dest=D/'FAILURE_TEST.json'
    if dest.exists():raise FileExistsError(dest)
    report=[test(case) for case in ('encoder','retired')]
    dest.write_text(json.dumps(dict(status='PASS',scope='LOCALHOST_SHIM',cases=report),indent=2)+'\n')
