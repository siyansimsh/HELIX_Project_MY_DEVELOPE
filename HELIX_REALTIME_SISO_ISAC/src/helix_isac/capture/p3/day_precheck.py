"""Host observations used only by the demo-day S4 and V3 questionnaires."""
from contextlib import ExitStack
from pathlib import Path
import os
import select
import sys
import socket
import struct
import time

from helix_isac.storage import atomic_json, descriptor, load


def process_identity(pid):
    # comm may contain spaces and parentheses. Fields below begin at field 3.
    fields = Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()
    if fields[0] == 'Z':
        raise ValueError('recorder exited')
    return dict(pid=pid, ppid=int(fields[1]), start_ticks=int(fields[19]))


def recorder_identity(pid, kind, mode):
    """Find the recorder itself, including when sudo is its monitor."""
    pending=[pid]
    while pending:
        child=pending.pop()
        try:
            args=[os.fsdecode(a) for a in Path(f'/proc/{child}/cmdline').read_bytes().split(b'\0') if a]
            exe=Path(args[0]).name if args else ''
            if mode=='OFFLINE_SHIM':
                matched=any(Path(a).name=='day_shim.py' for a in args) and kind in args
            elif kind=='uart':
                matched=exe.startswith('python') and any(Path(a).name=='uart_timestamp.py' for a in args) and 'log' in args
            else:
                matched=exe=='tcpdump' and ('-i','enp2s0') in zip(args,args[1:])
            if matched:return process_identity(child)
            children=Path(f'/proc/{child}/task/{child}/children').read_text()
            pending.extend(map(int,children.split()))
        except (FileNotFoundError,ProcessLookupError):
            continue
    raise ValueError('recorder process missing: '+kind)


def pcap_header(path):
    with path.open('rb') as stream:
        header = stream.read(24)
    orders = {bytes.fromhex(k): v for k, v in (
        ('d4c3b2a1', '<'), ('4d3cb2a1', '<'), ('a1b2c3d4', '>'), ('a1b23c4d', '>'))}
    if len(header) != 24 or header[:4] not in orders:
        raise ValueError('invalid pcap header')
    major, minor, _, _, snaplen, link = struct.unpack(orders[header[:4]]+'HHIIII', header[4:])
    if (major, minor) != (2, 4) or not snaplen or link != 1:
        raise ValueError('unexpected pcap version, snaplen or link type')
    return dict(snaplen=snaplen, linktype=link)


def precheck(manifest, dest, stage, run, session, mode):
    record = dict(stage=stage, run_id=run, session_id=session, mode=mode,
                  observed_ns=time.monotonic_ns(), checks={}, passed=False)
    try:
        info = load(manifest)
        if info['mode'] != mode or info['session_id'] != session:
            raise ValueError('recorder mode/session mismatch')
        owner = process_identity(info['owner']['pid'])
        if owner != info['owner']:
            raise ValueError('supervisor identity changed')
        for key, filename in [('uart','uart.tsv'), ('pcap','control.pcap')]:
            item = info[key]
            identity = process_identity(item['process']['pid'])
            if identity != item['process'] or identity['ppid'] != owner['pid']:
                raise ValueError('recorder is not the original child: '+key)
            worker=recorder_identity(identity['pid'],key,mode)
            if worker!=item['worker']:raise ValueError('recorder worker identity changed: '+key)
            path = manifest.parent/filename
            st = path.stat()
            result = dict(**identity, worker=worker, filename=filename, size=st.st_size,
                          initial_size=item['initial_size'], inode=st.st_ino, dev=st.st_dev)
            record['checks'][key] = result
            if (st.st_dev,st.st_ino) != (item['dev'],item['inode']):
                raise ValueError('recorder output inode changed: '+key)
            if st.st_size <= item['initial_size']:
                raise ValueError('recorder output did not grow: '+key)
            if key == 'uart':
                for line in path.read_text(errors='replace').splitlines():
                    fields = line.split('\t',3)
                    if len(fields)==4 and 'SD Driver initialized successfully' in fields[3]:
                        if float(fields[1]) >= info['started_ns']/1e9:
                            result['boot_line']=line
                            break
                if 'boot_line' not in result:raise ValueError('current UART boot marker missing')
            else:
                if item['interface']!='enp2s0':raise ValueError('capture interface mismatch')
                result.update(interface=item['interface'], **pcap_header(path))
        ports = record['checks']['udp_bind'] = []
        with ExitStack() as opened:
            for port in (10000, 10001, 10002):
                row = dict(port=port, address='0.0.0.0', passed=False)
                ports.append(row)
                sock = opened.enter_context(socket.socket(socket.AF_INET,socket.SOCK_DGRAM))
                sock.bind((row['address'],port))
                row['passed']=True
        record['passed']=True
    except (OSError,ValueError,KeyError) as exc:
        record.update(error=str(exc), errno=getattr(exc,'errno',None))
        raise ValueError('demo-day PRECHECK: '+str(exc)) from exc
    finally:
        atomic_json(dest,record)
    return descriptor(dest)


def four_answers(manifest, dest, stage, run, session, mode, budget, renewal=''):
    if not os.isatty(0):raise ValueError('demo-day requires the operator terminal')
    def observe():
        return precheck(manifest,dest,stage,run,session,mode)
    observe()
    for question in [
        '板卡由我獨占，HW Manager 未連，本卡已完成所列 K1 讀回及卸載、冷開後未換卡',
        '接線為 DAC → 10 dB → ADC，無天線或放大器',
        '我在場，可以 STOP 或立即斷電',
        budget+' '+renewal,
    ]:
        print(f'[{mode} {stage}] {question}？ (yes/no) ',end='',flush=True)
        # Use the tty's fd directly so pre-buffered input does not hide STOP.
        while not select.select([sys.stdin],[],[],.1)[0]:
            if (dest.parent/'STOP_REQUEST.json').exists():raise InterruptedError('STOP during questionnaire')
        if sys.stdin.readline().strip()!='yes':
            reason=stage+' authorization declined'
            atomic_json(dest.parent/'AUTH_DECLINED.json',dict(stage=stage,run_id=run,reason=reason))
            raise InterruptedError(reason)
    return observe()
