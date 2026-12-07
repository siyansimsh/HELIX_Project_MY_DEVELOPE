"""Headless browser acceptance. The browser writes only STOP_REQUEST through the viewer."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import time

from base import D
from viewer import serve
from controller import atomic_json,descriptor,load

def verify(root):
    root.mkdir()
    atomic_json(root/'LEASE.json',dict(state='RENEWAL_DUE',number=0,deadline_ns=time.monotonic_ns()+50_000_000_000))
    before={p.name:descriptor(p) for p in root.iterdir()}
    with tempfile.TemporaryDirectory(prefix='helix-v3-chrome-') as profile,serve(root,0) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url=f'http://127.0.0.1:{server.server_port}'
        cmd=['google-chrome','--headless=new','--disable-gpu','--no-first-run','--disable-component-update',
             '--disable-background-networking','--disable-sync','--disable-extensions','--remote-debugging-port=0',
             '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost',
             f'--user-data-dir={profile}',url]
        try:
            with subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as proc:
                try:
                    r=subprocess.run(['node',D/'browser_check.js',profile,url],check=True,text=True,capture_output=True,timeout=35)
                    for _ in range(30):
                        if (root/'STOP_REQUEST.json').exists():break
                        time.sleep(.05)
                finally:proc.terminate()
        finally:server.shutdown();thread.join()
    assert {p.name for p in root.iterdir()}==set(before)|{'STOP_REQUEST.json'}
    assert all(descriptor(root/n)==pin for n,pin in before.items()) and load(root/'STOP_REQUEST.json')['reason']=='DASHBOARD_STOP'
    atomic_json(root/'VERIFIED.json',dict(status='PASS',scope='LOCAL_BROWSER',observation=json.loads(r.stdout),
                changed_files=['STOP_REQUEST.json'],stop=descriptor(root/'STOP_REQUEST.json')))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);verify(p.parse_args().root.resolve())
