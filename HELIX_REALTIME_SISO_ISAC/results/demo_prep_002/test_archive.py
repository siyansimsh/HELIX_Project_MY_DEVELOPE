"""Replay identified BOOT02/03 evidence through the V2 read-only dashboard."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import json
import re
import subprocess
import tempfile
import threading
from urllib.request import urlopen

from viewer import serve, V1
from archived import archive
from polarity import checked, descriptor, load, atomic_json


@contextmanager
def server(root):
    with serve(root,0) as http:
        worker=threading.Thread(target=http.serve_forever)
        worker.start()
        try: yield f'http://127.0.0.1:{http.server_port}'
        finally: http.shutdown(); worker.join()


def get(url):
    with urlopen(url,timeout=10) as reply: return reply.read()


def verify(out,mixed):
    out.mkdir(exist_ok=False)
    rows=[]
    for boot in ('02','03'):
        root=out/f'BOOT{boot}'
        archive(root,boot)
        with server(root) as url:
            assert b'/usage.js' in get(url) and b'rf-usage' in get(url+'/usage.js')
            assert json.loads(get(url+'/api/usage'))=={'available':False}
            for f in sorted((root/'events').glob('*.json')):
                e=load(f);v=json.loads(get(url+f'/api/state?event={e["number"]}'))
                baseline=load(V1/f'replay_boot{boot}/events'/f.name)
                a=load(checked(e['rd']));b=load(checked(baseline['rd']))
                for variant in ('original','corrected'):
                    if variant in b:
                        assert checked(a[variant]['array']).read_bytes()==checked(b[variant]['array']).read_bytes()
                assert e['receipt']==baseline['receipt'] and v['rf']['count']==len(a['windows'])
                assert v['gate']==('PASS' if boot=='02' else 'FAIL')
                rows.append(dict(boot=boot,event=e['name'],gate=v['gate'],windows=v['rf']['count'],
                                 frame_sha=v['frame']['sha256'] if v['frame'] else None,source=e['receipt'],
                                 rd_sha=a['original']['array']['sha256'],usage='N/A'))
    with server(mixed) as url:
        usage=json.loads(get(url+'/api/usage'))
        state=json.loads(get(url+'/api/state'))
        assert usage['terminal'] and usage['used']['total_grids']==usage['limits']['total_grids'] and state['frame']
        with tempfile.TemporaryDirectory(prefix='helix-tdm-view-') as profile:
            browser=subprocess.run(['/usr/bin/google-chrome','--headless','--disable-gpu','--disable-background-networking',
                      '--disable-component-update','--disable-sync','--no-first-run','--disable-default-apps',
                      '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1',
                      '--user-data-dir='+profile,'--virtual-time-budget=4000','--dump-dom',url],
                      capture_output=True,text=True,timeout=35,check=True)
        line=re.search(r'<p id="rf-usage"[^>]*>([^<]+)</p>',browser.stdout).group(1)
        assert all(x in line for x in ('30/30','540/540','GRID_LIMIT'))
    atomic_json(out/'VERIFIED.json',dict(status='PASS',source='SAVED CONDUCTED | REPLAY and LOCALHOST',
               archived=rows,live_shim_usage=usage,displayed_in_chrome=line,final_event=state['event']))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('mixed',type=Path)
    a=p.parse_args();verify(a.output.resolve(),a.mixed.resolve())
