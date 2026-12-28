"""MATLAB encoder / decoder starts and crashes since this boot (read only).

Sources (nothing is started or changed):
  * sessions: every results/*/runs/*/session (and DAY runs' R= roots listed in POST.json) whose encoder/matlab.log or
    decoder/PROCESS.json is newer than the boot time (/proc/stat btime). Encoder: one MATLAB per session when
    encoder/matlab.log exists. Decoder: one MATLAB per decoder/PROCESS.json (pid, boot_id); its end is
    PROCESS_TERMINAL.json (returncode) and WORKER_EXIT.json (status).
  * crash: 'fatal error' / 'malloc()' / 'Segmentation' in encoder/matlab.log or decoder/matlab.stdout.tail, and the
    ~/matlab_crash_dump.<pid>-* files detected after the boot (matched to sessions by pid when the pid is recorded).
  * stage: the session receipt's elapsed_s, events and jpeg_frames at the end (0 events: before the first frame).
MATLAB started outside sessions (e.g. a manual precheck) is not seen here; the report lists those by hand.
Usage: matlab_since_boot.py OUT_JSON
"""
import glob
import json
import os
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
R = HERE.parents[1]
CRASH = ('fatal error', 'malloc()', 'Segmentation violation', 'abort()')


def boot_time():
    for line in open('/proc/stat'):
        if line.startswith('btime '):
            return int(line.split()[1])


def load(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def text(path, n=4000):
    try:
        return Path(path).read_text(errors='replace')[-n:]
    except OSError:
        return ''


def sessions(btime):
    roots = set()
    for pattern in ('*/runs/*/session', '*/runs/*/sessions/*'):
        for p in glob.glob(str(R / pattern)):
            p = Path(os.path.realpath(p))
            marks = [p / 'encoder/matlab.log', p / 'decoder/PROCESS.json']
            if any(m.exists() and m.stat().st_mtime >= btime for m in marks):
                roots.add(p)
    return sorted(roots, key=lambda p: (p / 'TDM_CONFIG.json').stat().st_mtime if (p / 'TDM_CONFIG.json').exists() else 0)


def main(out):
    btime = boot_time()
    boot_id = open('/proc/sys/kernel/random/boot_id').read().strip()
    rows, dumps = [], []
    for f in sorted(glob.glob(os.path.expanduser('~/matlab_crash_dump.*'))):
        st = os.stat(f)
        if st.st_mtime < btime:
            continue
        body = text(f, 1 << 20)
        m = re.search(r'Process ID\s*:\s*(\d+)', body)
        head = re.search(r'^\s*(.+ detected at .+)$', body, re.M)
        req = re.search(r'Executing request: ([0-9A-F]+)', body)
        dumps.append(dict(path=f, pid=int(m.group(1)) if m else None, header=head.group(1).strip() if head else None,
                          interpreter_request=bytes.fromhex(req.group(1)).decode(errors='replace') if req else None,
                          frames=[ln.split(None, 2)[-1][:140] for ln in body.splitlines()
                                  if re.match(r'\[\s*\d+\]', ln)][:20]))
    for root in sessions(btime):
        rec = load(root / 'TDM_RECEIPT.json') or {}
        enc_log = text(root / 'encoder/matlab.log')
        dec_tail = text(root / 'decoder/matlab.stdout.tail')
        proc = load(root / 'decoder/PROCESS.json') or {}
        term = load(root / 'decoder/PROCESS_TERMINAL.json') or {}
        exit_ = load(root / 'decoder/WORKER_EXIT.json') or {}
        pid = ((proc.get('process_identity') or proc).get('pid') if isinstance(proc, dict) else None)
        rows.append(dict(
            session=str(root.relative_to(R)) if root.is_relative_to(R) else str(root),
            status=rec.get('status'), end_reason=(rec.get('end_reason') or '')[:160], elapsed_s=rec.get('elapsed_s'),
            events=rec.get('events') if not isinstance(rec.get('events'), list) else len(rec['events']),
            jpeg_frames=rec.get('jpeg_frames') if not isinstance(rec.get('jpeg_frames'), list) else len(rec['jpeg_frames']),
            encoder_started=(root / 'encoder/matlab.log').exists(),
            encoder_crash=[c for c in CRASH if c in enc_log],
            encoder_log_tail=enc_log.strip().splitlines()[-3:] if any(c in enc_log for c in CRASH) else None,
            decoder_started=bool(proc), decoder_pid=pid,
            decoder_returncode=term.get('returncode'), decoder_exit_status=exit_.get('status'),
            decoder_exit_error=exit_.get('error_identifier'),
            decoder_crash=[c for c in CRASH if c in dec_tail]))
    pids = {d['pid'] for d in dumps}
    out_data = dict(
        schema='HELIX_MATLAB_SINCE_BOOT_V1', boot_id=boot_id,
        boot_time=time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(btime)),
        written=time.strftime('%Y-%m-%d %H:%M:%S'),
        sessions=rows, crash_dumps=dumps,
        totals=dict(sessions=len(rows), encoder_started=sum(r['encoder_started'] for r in rows),
                    encoder_crashed=sum(bool(r['encoder_crash']) for r in rows),
                    decoder_started=sum(r['decoder_started'] for r in rows),
                    decoder_crashed=sum(bool(r['decoder_crash']) for r in rows),
                    decoder_nonzero_exit=sum(r['decoder_returncode'] not in (0, None) for r in rows),
                    crash_dumps_after_boot=len(dumps), crash_dump_pids=sorted(p for p in pids if p)))
    Path(out).open('x').write(json.dumps(out_data, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(out_data['totals'], ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1])
