"""V1 read-only viewer with one live line showing the four session budgets."""
import argparse
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlsplit

V1=Path(__file__).resolve().parents[1]/'demo_prep_001'
sys.path.insert(0,str(V1))
from dashboard import serve as original_server, load


def usage(root):
    file=root/'USAGE.json'
    if not file.exists():
        if not (root/'TDM_CONFIG.json').is_file() or load(root/'TDM_CONFIG.json').get('schema')!='P3_TDM_HOST_V2':
            return {'available':False}
        return {'available':False,'limits':load(root/'TDM_CONFIG.json')['limits']}
    u=load(file)
    is_terminal=u['terminal']=='true'
    current=int(u['observed_ns']) if is_terminal else time.monotonic_ns()
    elapsed=max(0,min(current,int(u['deadline_ns']))-int(u['started_ns']))/1e9
    result=dict(available=True,used={k:int(v) for k,v in u['used'].items()},seconds=round(elapsed,1),
                limits={k:int(v) for k,v in u['limits'].items()},terminal=is_terminal,reason=u['reason'])
    if is_terminal:
        # The native publishes terminal usage just before writing the session receipt.
        try:
            record=load(root/'p3_run/P3_SESSION_RECEIPT.json')
        except (FileNotFoundError,json.JSONDecodeError):
            record={}
        if record.get('status')=='FAULT':
            result['fault']=record['first_error'] or record['cleanup_error'] or 'FAULT'
    return result


def serve(root,port):
    server=original_server(root,port)
    base=server.RequestHandlerClass
    class Viewer(base):
        def do_GET(self):
            path=urlsplit(self.path).path
            if path not in ('/','/api/usage','/usage.js'):
                return super().do_GET()
            if path=='/':
                body=(V1/'web/index.html').read_text().replace('</nav>',
                    '</nav><strong id="session-fault" role="alert" hidden></strong><p id="rf-usage" aria-live="polite"></p>')
                data=body.replace('</head>','<script defer src="/usage.js"></script></head>').encode()
                kind='text/html'
            elif path=='/usage.js':
                data=Path(__file__).with_name('usage.js').read_bytes()
                kind='text/javascript'
            else:
                data=json.dumps(usage(root),allow_nan=False).encode()
                kind='application/json'
            self.send_response(200)
            self.send_header('Content-Type',kind+'; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):
                pass
    server.RequestHandlerClass=Viewer
    return server


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--port',type=int,default=8765)
    args=p.parse_args()
    with serve(args.root.resolve(),args.port) as server:
        print(f'http://127.0.0.1:{server.server_port}',flush=True)
        server.serve_forever()
