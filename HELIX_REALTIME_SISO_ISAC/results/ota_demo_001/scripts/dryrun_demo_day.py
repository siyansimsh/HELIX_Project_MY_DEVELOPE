"""Dry run of the OTA demo entry: scripts/demo-day --mode ota-offline in one PTY, Chrome fake phone camera.

Same driver pattern as scripts/test-demo-day (normal case): offline recorders and archived S4 score,
then the antenna-swap question (answered yes here), then demo.py --ota --ota-demo on the shim with
injected empty bursts; tests/demo_day_browser.js pairs the phone page by QR, streams the fake camera
until FRAMES decoded JPEGs, then presses the dashboard STOP. Checks the OTA demo receipts and writes
DRYRUN.json (--out). Loopback and shim only: no board, no RF.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import pty
import select
import signal
import subprocess
import tempfile
import time

P = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads(path.read_bytes())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--frames', type=int, default=8)
    p.add_argument('--empty', type=int, action='append', default=[])
    p.add_argument('--limit', type=int, default=10)
    p.add_argument('--windows', type=int, default=64)
    a = p.parse_args()
    if a.out.exists():
        raise SystemExit('fresh --out')
    geometry = 'shim：雙 VERT2450 約 13 cm（離線預演）'
    argv = [P/'scripts/demo-day', '--mode', 'ota-offline', '--port', '0', '--seconds', '240',
            '--ota-geometry', geometry, '--windows', str(a.windows), '--empty-burst-limit', str(a.limit)]
    for k in a.empty:
        argv += ['--inject-empty-burst', str(k)]
    master, slave = pty.openpty()
    proc = subprocess.Popen(argv, stdin=slave, stdout=slave, stderr=slave, env=dict(os.environ, OPENBLAS_NUM_THREADS='1'))
    os.close(slave)
    text, answers, swapped = '', 0, False
    boot = root = browser = chrome = None
    with tempfile.TemporaryDirectory(prefix='ota-demo-chrome-') as tmp:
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
                while answers < text.count('(yes/no)'):
                    answers += 1
                    os.write(master, b'yes\n')
                if not swapped and '換好後輸入 yes' in text:
                    swapped = True
                    os.write(master, b'yes\n')
                if root and browser is None and (boot/'SERVE_READY.json').is_file():
                    pin = (boot/'phone_serve/LOCAL_TLS_SPKI').read_text()
                    chrome = subprocess.Popen(['google-chrome', '--headless=new', '--disable-gpu', '--no-first-run',
                        '--disable-background-networking', '--disable-component-update', '--disable-sync', '--disable-extensions',
                        '--remote-debugging-port=0', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
                        '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1',
                        '--ignore-certificate-errors-spki-list='+pin, '--user-data-dir='+tmp, 'about:blank'],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    browser = subprocess.Popen(['node', P/'tests/demo_day_browser.js', tmp,
                                                read(root/'DASHBOARD.json')['origin'], root, str(a.frames), 'normal'])
                if browser and browser.poll() not in (None, 0):
                    raise ValueError('browser driver failed')
            rc = proc.wait(timeout=60)
            summary = (boot/'SUMMARY.md').read_text()
            print(summary, flush=True)
            result = read(root/'TDM_RECEIPT.json')
            cfg = read(root/'TDM_CONFIG.json')
            native = read(root/'p3_run/P3_SESSION_RECEIPT.json')
            events = [read(f) for f in sorted((root/'events').glob('*.json'))]
            empties = [e for e in events if e.get('delivery') == 'EMPTY_BURST']
            listed = result['ota_demo']['empty_bursts']
            checks = dict(
                supervisor_exit_0=rc == 0,
                browser_pass=browser is not None and browser.wait(timeout=10) == 0,
                swap_answered=read(boot/'SWAP.json')['answer'] == 'yes' and read(boot/'SWAP.json')['geometry'] == geometry,
                gate_pass=read(boot/'BOOT_GATE/BOOT_GATE.json')['verdict'] == 'PASS',
                ota_demo_config=cfg['ota_demo'] == dict(schema='P3_OTA_DEMO_V1', empty_burst_max_consecutive=a.limit)
                and cfg['rf_setup'] == 'VERT2450_OTA' and cfg['ota_geometry'] == geometry and cfg['limits']['sensing_copies'] == a.windows,
                ota_demo_native='ota_demo_001/native_p3pdua/' in cfg['build']['path'],
                no_day_recorders_handoff=not (root/'PRECHECK.json').exists(),
                phone_camera=cfg['camera_source'] == 'PHONE_HTTPS',
                frames=result['jpeg_frames'] >= a.frames,
                stopped_by_dashboard=result['end_reason'] == 'DASHBOARD_STOP' and result['status'] == 'STOPPED',
                native_not_fault=native['status'] != 'FAULT' and str(native['rx_enabled_after']).lower() == 'false',
                injected=sorted(e['burst'] for e in read(root/'INJECTIONS.json')['events'] if e['kind'] == 'EMPTY_BURST') == sorted(a.empty),
                every_empty_listed=sorted(int(e['burst']) for e in listed) == sorted(a.empty),
                every_empty_published_degraded=sorted(int(e['name'][-4:]) for e in empties) == sorted(a.empty)
                and all(e['state'] == 'DEGRADED' for e in empties),
                no_hardware=not read(root/'P3_EMULATOR_RECEIPT.json')['hardware_accessed'],
                serve_restored=read(boot/'phone_serve/restored.json') == read(boot/'phone_serve/before.json'))
            subprocess.run(['sha256sum', '--quiet', '-c', 'SHA256SUMS.txt'], cwd=boot, check=True)
            record = dict(schema='OTA_DEMO_DRYRUN_V1', status='PASS' if all(checks.values()) else 'FAIL', checks=checks,
                          boot=str(boot), run=str(root), answers_yes_no=answers, swap_prompt_answered=swapped,
                          injected_empty_bursts=a.empty, empty_burst_limit=a.limit, windows=a.windows,
                          receipt=dict(status=result['status'], end_reason=result['end_reason'], events=result['events'],
                                       degraded=result['degraded'], jpeg_frames=result['jpeg_frames'], rd_maps=result['rd_maps']),
                          empty_bursts=listed, published_empty_bursts=result['ota_demo']['published_empty_bursts'],
                          summary_sha256=hashlib.sha256(summary.encode()).hexdigest(), argv=[str(x) for x in argv])
            a.out.write_text(json.dumps(record, indent=2, ensure_ascii=False)+'\n')
            print(record['status'], checks, flush=True)
        finally:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                proc.wait(timeout=85)
            for x in (browser, chrome):
                if x and x.poll() is None:
                    x.terminate()
                    x.wait(timeout=10)
            os.close(master)


if __name__ == '__main__':
    main()
