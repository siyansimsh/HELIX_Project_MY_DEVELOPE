"""Drive fresh loopback sessions through the operator paths and independent faults."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.request import Request,urlopen

from base import D,R
from helix_isac.storage import descriptor,load,atomic_json

def child_fault(kind,argv):
    import demo
    from capture import InjectionBoard
    class Corrupt(InjectionBoard):
        def __init__(self,*args):
            super().__init__(*args)
            if kind=='bad_seq':self.faults['bad_stamp_seq']=8
            if kind=='lost':self.faults['lose_stamp_seq']=8
        def _serve_rx(self):
            if kind=='crc' and self.commands['triggerTX']==2 and self.rx_pending and self.rx_queue:
                number,raw=self.rx_queue[0]
                self.rx_queue[0]=(number,bytes(len(raw)))
            super()._serve_rx()
    demo.InjectionBoard=Corrupt
    result=demo.run(demo.parser().parse_args(argv))
    return int(result['status']=='FAULT')

def trial(folder,name):
    root=folder/name
    if root.exists():raise FileExistsError(root)
    fixture=R/'demo_prep_002/mixed30_final/fixtures/000.jpg'
    seconds=9 if name in ('expire','decline') else 100
    injected=name in ('crc','bad_seq','lost')
    argv=[sys.executable,'-B',*([D/'cases.py','--model-child',name] if injected else [D/'demo.py']),
          root,'--port','0','--seconds',str(seconds),'--keep','3','--fixture',fixture]
    if name in ('extra_sense','extra_comm'):argv+=['--extra-burst','1' if name=='extra_sense' else '2']
    if name=='fault':argv+=['--fault-burst','1']
    if name=='disk':argv+=['--disk-mib','32']
    with (folder/(name+'.log')).open('x') as log,subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT,
            stdin=subprocess.PIPE,text=True,env=dict(os.environ,OPENBLAS_NUM_THREADS='1')) as proc:
        done=False
        until=time.monotonic()+190
        while proc.poll() is None:
            if time.monotonic()>until:raise TimeoutError(name)
            if not done and name=='decline' and (root/'LEASE.json').exists() and load(root/'LEASE.json')['state']=='RENEWAL_DUE':
                proc.stdin.write('no\n');proc.stdin.flush();done=True
            if not done and name in ('stop','ctrl_c') and (root/'events/0001.json').is_file():
                if name=='stop':
                    url=load(root/'DASHBOARD.json')['origin']
                    with urlopen(url+'/',timeout=4) as res:assert b'id="stop"' in res.read()
                    with urlopen(Request(url+'/api/stop',method='POST',data=b'',headers={'Origin':url}),timeout=4) as res:
                        assert res.status==200
                else:proc.send_signal(signal.SIGINT)
                done=True
            time.sleep(.08)
    top=load(root/'TDM_RECEIPT.json')
    native=load(root/'p3_run/P3_SESSION_RECEIPT.json')
    em=load(root/'P3_EMULATOR_RECEIPT.json')
    assert not em['hardware_accessed'] and native['rx_enabled_after']=='false' and not native['cleanup_error'],name
    expected={'stop':'DASHBOARD_STOP','ctrl_c':'CTRL_C','expire':'SECONDS_LIMIT','decline':'SECONDS_LIMIT',
              'extra_sense':'BURST_EXTRA_WINDOW_OR_LOSS','extra_comm':'BURST_EXTRA_WINDOW_OR_LOSS',
              'disk':'DISK_LIMIT','fault':'P3_TX_FAULT_STOP_CAMPAIGN','crc':'CRC',
              'bad_seq':'RX_STAMP_SEQUENCE_GAP','lost':'RX_STAMP_LOST'}
    assert expected[name] in top['end_reason'],(name,top)
    assert (root/'authorizations/declined_1.json').exists()==(name=='decline')
    assert not list((root/'authorizations').glob('accepted_*.json'))
    if name.startswith('extra'):
        fault=load(next((root/'p3_run').glob('Burst_*/WINDOW_FAULT.json')))
        assert len(fault['stamps'])==(17 if name=='extra_sense' else 3)
    expected_count={'extra_sense':1,'extra_comm':2,'fault':1,'crc':2,'bad_seq':1,'lost':1}
    if name in expected_count:
        assert len(em['tx'])==expected_count[name] and top['status']=='FAULT'
    if name=='disk':
        assert len(em['tx'])>0 and top['session_bytes_before_terminal']<32*1024**2
    row=dict(case=name,status=top['status'],end=top['end_reason'],tx=len(em['tx']),
             rx_enabled_after=False,terminal=descriptor(root/'TDM_RECEIPT.json'))
    atomic_json(root/'VERIFIED.json',row)
    print(name,top['end_reason'],flush=True)
    return row

if __name__=='__main__':
    if sys.argv[1:2]==['--model-child']:sys.exit(child_fault(sys.argv[2],sys.argv[3:]))
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('folder',type=Path)
    ap.add_argument('cases',nargs='*',default=['stop','ctrl_c','expire','decline','extra_sense','extra_comm','fault','disk','crc'])
    a=ap.parse_args();folder=a.folder.resolve();folder.mkdir(exist_ok=True)
    results=[];errors={}
    for name in a.cases:
        try:results.append(trial(folder,name))
        except Exception as exc:
            errors[name]=str(exc);print(name,exc,flush=True)
    atomic_json(folder/'RESULTS.json',dict(results=results,errors=errors))
    sys.exit(bool(errors))
