"""Send a real loopback camera POST and interrupt the Python entry point in a separate session."""
import argparse
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.request import Request, urlopen

from demo import HERE, V1, atomic_json, checked, descriptor, load


def wait(path,proc):
    deadline=time.monotonic()+100
    while not path.is_file():
        if proc.poll() is not None or time.monotonic()>=deadline:
            raise RuntimeError(f'{path} never appeared')
        time.sleep(.01)


def test(out):
    out.mkdir(exist_ok=False)
    jpeg=V1/'decode_boot02_002/frames/frame_101.jpg'
    summary=[]
    for mode in ('http','ctrl_c'):
        root=out/mode
        command=[sys.executable,'-B',HERE/'demo.py',root,'--cycles','2','--windows','16','--max-seconds','90']
        if mode=='ctrl_c':
            command+=['--jpeg',jpeg,'--jpeg',jpeg]
        with (out/(mode+'.log')).open('x') as log:
            proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            try:
                if mode=='http':
                    wait(root/'ingress/SERVICE.json',proc)
                    origin=load(root/'ingress/SERVICE.json')['origin']
                    token=load(root/'ingress/CREDENTIALS.json')['camera']
                    request=Request(origin+'/api/camera',data=jpeg.read_bytes(),headers={'Authorization':'Bearer '+token,
                        'Origin':origin,'Content-Type':'image/jpeg','X-Camera-Source':'demo-http-test',
                        'X-Frame-Id':'1','X-Camera-Unix-Ns':str(time.time_ns()),'X-Camera-Performance-Ms':'1.0'})
                    with urlopen(request,timeout=5) as res: assert res.status==200
                else:
                    wait(root/'p3_run/Burst_1/BURST.json',proc)
                    os.kill(proc.pid,signal.SIGINT)
                proc.wait(timeout=135)
            finally:
                if proc.poll() is None:
                    (root/'STOP_REQUEST.json').touch()
                    proc.wait(timeout=135)
        em=load(root/'P3_EMULATOR_RECEIPT.json')
        outcome=load(root/'TDM_RECEIPT.json')
        rc=load(checked(outcome['native']))
        assert not em['hardware_accessed'] and rc['rx_enabled_after']=='false' and not rc['cleanup_error']
        if mode=='http':
            assert proc.returncode==0 and outcome['jpeg_frames']==1 and outcome['end_reason']=='INPUT_END'
            latest=load(checked(load(root/'LATEST.json')))
            assert latest['state']=='NO_INPUT_HOLD' and latest['frame']['sha256']==descriptor(jpeg)['sha256']
        else:
            assert outcome['status']=='STOPPED' and outcome['end_reason']=='OPERATOR_STOP'
            assert len(em['tx'])==1 and (root/'STOP_REQUEST.json').exists()
        summary.append(dict(case=mode,tx=len(em['tx']),tdm=descriptor(root/'TDM_RECEIPT.json'),
                            status=outcome['status'],end_reason=outcome['end_reason'],rx_enabled_after=False))
    atomic_json(out/'VERIFIED.json',dict(status='PASS',scope='LOCALHOST_SHIM',cases=summary))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path)
    test(p.parse_args().output.resolve())
