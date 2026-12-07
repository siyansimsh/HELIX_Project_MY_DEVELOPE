"""Check saved Serve JSON; never applies or removes a configuration."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

HOST = 'eecslab609.tail367d1b.ts.net'
PORT = '8443'
BACKEND = 'http://127.0.0.1:18765'

def vacant(config):
    for key,value in config.items():
        if key=='TCP' and PORT in value:
            raise ValueError('8443 is already occupied')
        if key in ('Web','AllowFunnel') and any(k.endswith(':'+PORT) for k in value):
            raise ValueError('8443 already has handlers or Funnel settings')
        if isinstance(value,dict):
            vacant(value)

def verify(before, current, mode):
    vacant(before)
    wanted=deepcopy(before)
    if mode=='added':
        wanted.setdefault('TCP',{})[PORT]={'HTTPS':True}
        wanted.setdefault('Web',{})[HOST+':'+PORT]={'Handlers':{'/':{'Proxy':BACKEND}}}
    if current!=wanted:
        raise ValueError('Serve differs from the expected snapshot; inspect the differences before changing anything')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['vacant','added','restored'])
    p.add_argument('before',type=Path);p.add_argument('current',type=Path,nargs='?')
    a=p.parse_args();old=json.loads(a.before.read_bytes())
    if a.mode=='vacant':vacant(old)
    else:
        if not a.current:p.error('current snapshot required')
        verify(old,json.loads(a.current.read_bytes()),a.mode)
    print('PASS',a.mode)
