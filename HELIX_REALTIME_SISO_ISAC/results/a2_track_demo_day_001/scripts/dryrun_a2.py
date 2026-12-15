"""scripts/demo-day --mode ota-offline end to end for the A2 TRACK step and --keep (one PTY, Chrome fake camera).

Same driver pattern as results/ota_demo_001/scripts/dryrun_demo_day.py: offline recorders and the archived
S4 score, then (A2 only) the TRACK question, the swap question, demo.py --ota --ota-demo on the shim;
tests/demo_day_browser.js pairs the phone page, streams until --frames JPEGs, then presses STOP.

--case normal       TRACK answered yes: a2_track read OFF / set ON / read ON against the loopback model
--case decline      TRACK answered 'no': the run ends before the swap; nothing is written
--case udp-busy     a UDP socket on 127.0.0.1:10001 when the TRACK question is answered: precheck refuses
--image P3PDUA      no TRACK question, no A2_TRACK files (regression)
Loopback and shim only: no board, no RF. Writes --out (new file).
"""
import argparse
import json
import os
from pathlib import Path
import pty
import re
import select
import signal
import socket
import subprocess
import tempfile
import time

P = Path(__file__).resolve().parents[3]
TRACK_Q = 'A2 TRACK 將設為 ON'
FILES = ('A2_TRACK_AUTH', 'A2_TRACK_OFF_pre', 'A2_TRACK_ON_set', 'A2_TRACK_ON_post')


def read(path):
    return json.loads(Path(path).read_bytes())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--image', choices=('P3PDUA', 'P3PDUA_A2'), default='P3PDUA_A2')
    p.add_argument('--case', choices=('normal', 'decline', 'udp-busy'), default='normal')
    p.add_argument('--frames', type=int, default=6)
    p.add_argument('--keep', type=int)
    p.add_argument('--renewals', type=int)
    a = p.parse_args()
    if a.out.exists():
        raise SystemExit('fresh --out')
    geometry = 'shim：雙 VERT2450 約 13 cm（離線預演，A2 TRACK）'
    argv = [str(P/'scripts/demo-day'), '--mode', 'ota-offline', '--port', '0', '--seconds', '240',
            '--ota-geometry', geometry, '--windows', '64', '--image', a.image]
    if a.image == 'P3PDUA_A2':
        argv += ['--k1', str(P/'tests/fixtures/a2_offline_K1.json')]
    for name in ('keep', 'renewals'):
        if getattr(a, name) is not None:
            argv += ['--'+name, str(getattr(a, name))]
    master, slave = pty.openpty()
    proc = subprocess.Popen(argv, stdin=slave, stdout=slave, stderr=slave, env=dict(os.environ, OPENBLAS_NUM_THREADS='1'))
    os.close(slave)
    text, answered, swapped = '', 0, False
    track_answer = None
    busy = None
    boot = root = browser = chrome = None
    with tempfile.TemporaryDirectory(prefix='a2-track-chrome-', ignore_cleanup_errors=True) as tmp:
        try:
            end = time.monotonic()+420
            while proc.poll() is None:
                if time.monotonic() > end:
                    raise TimeoutError(text[-1500:])
                if select.select([master], [], [], .1)[0]:
                    try:
                        data = os.read(master, 65536)
                    except OSError:
                        break
                    text += data.decode(errors='replace')
                for row in text.splitlines()[:6]:
                    if row.startswith('L='):
                        boot = Path(row[2:].strip())
                    if row.startswith('R='):
                        root = Path(row[2:].strip())
                marks = [m.start() for m in re.finditer(re.escape('(yes/no)'), text)]
                while answered < len(marks):
                    at = marks[answered]
                    answered += 1
                    if TRACK_Q in text[max(0, at-120):at]:
                        if a.case == 'udp-busy':
                            busy = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                            busy.bind(('127.0.0.1', 10001))
                        track_answer = 'no' if a.case == 'decline' else 'yes'
                        os.write(master, (track_answer+'\n').encode())
                    else:
                        os.write(master, b'yes\n')
                if not swapped and '換好後輸入 yes' in text:
                    swapped = True
                    os.write(master, b'yes\n')
                if root and browser is None and boot and (boot/'SERVE_READY.json').is_file():
                    pin = (boot/'phone_serve/LOCAL_TLS_SPKI').read_text()
                    chrome = subprocess.Popen(['google-chrome', '--headless=new', '--disable-gpu', '--no-first-run',
                        '--disable-background-networking', '--disable-component-update', '--disable-sync', '--disable-extensions',
                        '--remote-debugging-port=0', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
                        '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1',
                        '--ignore-certificate-errors-spki-list='+pin, '--user-data-dir='+tmp, 'about:blank'],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    browser = subprocess.Popen(['node', str(P/'tests/demo_day_browser.js'), tmp,
                                                read(root/'DASHBOARD.json')['origin'], str(root), str(a.frames), 'normal'])
                if browser and browser.poll() not in (None, 0):
                    raise ValueError('browser driver failed')
            rc = proc.wait(timeout=60)
            summary = (boot/'SUMMARY.md').read_text()
            print(summary, flush=True)
            present = {n: (boot/(n+'.json')).is_file() for n in FILES}
            sums = (boot/'SHA256SUMS.txt').read_text()
            subprocess.run(['sha256sum', '--quiet', '-c', 'SHA256SUMS.txt'], cwd=boot, check=True)
            ran_v3 = root is not None and (root/'TDM_RECEIPT.json').is_file()
            checks = dict(sha256sums_ok=True,
                          serve_never_left=not (boot/'phone_serve/restored.json').exists()
                          or read(boot/'phone_serve/restored.json') == read(boot/'phone_serve/before.json'))
            record = dict(schema='A2_TRACK_DEMO_DAY_DRYRUN_V1', image=a.image, case=a.case, argv=argv,
                          boot=str(boot), run=str(root) if root else None, returncode=rc, track_answer=track_answer,
                          answers_yes_no=answered, swap_prompt_answered=swapped, files=present)
            if a.image == 'P3PDUA':
                checks.update(no_track_question=TRACK_Q not in text, no_track_files=not any(present.values()),
                              summary_no_track='A2 TRACK · 授權' not in summary, supervisor_exit_0=rc == 0, ran_v3=ran_v3)
            elif a.case == 'normal':
                auth = read(boot/'A2_TRACK_AUTH.json')
                pre, on, post = (read(boot/(n+'.json')) for n in FILES[1:])
                on_state = dict(enable=True, k=2)
                order = [(boot/n).stat().st_mtime_ns for n in
                         ('A2_TRACK_AUTH.json', 'A2_TRACK_ON_set.json', 'SWAP.json')]
                order += [(root/'TDM_CONFIG.json').stat().st_mtime_ns, (boot/'A2_TRACK_ON_post.json').stat().st_mtime_ns]
                checks.update(
                    supervisor_exit_0=rc == 0, ran_v3=ran_v3,
                    track_question_once=text.count(TRACK_Q) == 1,
                    auth_yes=auth['answer'] == 'yes' and auth['rf_operations'] == 0 and not auth['udp_1000x'] and not auth['natives'],
                    pre_off=pre['verdict'] == 'PASS' and pre['after']['applied'] == dict(enable=False, k=2),
                    set_on=on['verdict'] == 'PASS' and on['written']['value'] == 3
                    and on['after']['requested'] == on_state and on['after']['applied'] == on_state,
                    post_on=post['verdict'] == 'PASS' and post['after']['applied'] == on_state,
                    only_track_cfg_written=all(t['op'] == 'read' or t['name'] == 'TRACK_CFG'
                                               for r in (pre, on, post) for t in r['transactions']),
                    order_auth_set_swap_v3_post=order == sorted(order),
                    summary_track_line=bool(re.search(r'A2 TRACK · 授權 yes · pre PASS（OFF K=2.*· set PASS（ON K=2.*'
                                                      r'· post PASS（ON K=2.*· Δ misses \d+', summary)),
                    sums_list_track=all(n+'.json' in sums for n in FILES),
                    a2_ota_demo_native='ota_demo_001/native_a2/' in read(root/'TDM_CONFIG.json')['build']['path'],
                    image_a2=read(root/'TDM_CONFIG.json')['image'] == 'P3PDUA_A2',
                    stopped_by_dashboard=read(root/'TDM_RECEIPT.json')['end_reason'] == 'DASHBOARD_STOP',
                    rx_off=str(read(root/'p3_run/P3_SESSION_RECEIPT.json')['rx_enabled_after']).lower() == 'false',
                    browser_pass=browser is not None and browser.wait(timeout=10) == 0)
                record.update(track=dict(pre=pre['after'], set=on['after'], post=post['after']))
            else:
                auth = read(boot/'A2_TRACK_AUTH.json')
                checks.update(
                    supervisor_exit_nonzero=rc != 0,
                    no_register_access=not any(present[n] for n in FILES[1:]),
                    no_swap=not (boot/'SWAP.json').exists(), no_v3=root is None or not root.exists(),
                    serve_not_added=not (boot/'phone_serve/added.json').exists())
                if a.case == 'decline':
                    checks.update(auth_no=auth['answer'] == 'no' and 'udp_1000x' not in auth,
                                  reason=f'A2_TRACK: A2 TRACK not authorized' in summary)
                else:
                    checks.update(auth_yes=auth['answer'] == 'yes',
                                  busy_recorded=any(':10001' in r for r in auth['udp_1000x']),
                                  reason='A2_TRACK: A2 TRACK precheck' in summary)
            if root and (root/'TDM_CONFIG.json').is_file():
                cfg = read(root/'TDM_CONFIG.json')
                record['retention'] = dict(keep=cfg['keep'], cap_mib=cfg['cap_bytes']//2**20)
            record.update(checks=checks, status='PASS' if all(checks.values()) else 'FAIL', summary=summary)
            a.out.parent.mkdir(parents=True, exist_ok=True)
            with a.out.open('x') as f:
                f.write(json.dumps(record, indent=2, ensure_ascii=False)+'\n')
            print(record['status'], {k: v for k, v in checks.items() if not v}, flush=True)
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                proc.wait(timeout=85)
            for x in (browser, chrome):
                if x and x.poll() is None:
                    x.terminate()
                    x.wait(timeout=10)
            if busy:
                busy.close()
            os.close(master)


if __name__ == '__main__':
    main()
