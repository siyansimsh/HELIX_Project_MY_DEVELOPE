"""Serial, loopback-only comparison on one CPU set and one evidence volume."""
import csv
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import struct
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'demo_prep_002'
LAB = HERE.parent / 'p3_lab_20261207_P3PDUA_boot1'


def packet_templates():
    # Reproduce the data-bearing TX + RX packet records, including their pcap headers.
    rows = list(csv.DictReader((HERE.parent/'demo_onboard_20261207/wire.tsv').open(), delimiter='\t'))[:2]
    starts = [int(row['trigger_unix_us']) for row in rows]
    packets = [[], []]
    with (LAB/'session.pcap').open('rb') as f:
        header = f.read(24)
        assert header[:4] == bytes.fromhex('d4c3b2a1')
        while h := f.read(16):
            s, us, cap, orig = struct.unpack('<IIII', h)
            data = f.read(cap)
            t = s*1_000_000+us
            if t > starts[1]+20_000: break
            for start, group in zip(starts, packets):
                if start <= t < start+20_000 and orig > 2000:
                    group.append(((t-start)/1e6, h+data))
    assert [len(x) for x in packets] == [204, 36]
    return header, packets


def mirror(path, stop, shortened, aligned=False):
    header, groups = packet_templates()
    count = 0
    anchors=[]
    with (path/'equivalent_capture.pcap').open('xb',buffering=0) as out:
        if shortened:
            header = header[:16]+struct.pack('<I',128)+header[20:]
        out.write(header)
        while not stop.is_set():
            folder = path/'session/p3_run'/f'Burst_{count+1}'/'raw'
            seen = (folder/'Packet_0.bin').exists() or (folder/'iq.bin').exists() if aligned else folder.is_dir()
            if not seen:
                stop.wait(.002)
                continue
            group = groups[count % 2]
            t0 = time.monotonic()
            anchors.append(int(t0*1e9))
            for offset, record in group:
                if offset > time.monotonic()-t0: time.sleep(max(0,t0+offset-time.monotonic()))
                if shortened:
                    record=record[:8]+struct.pack('<I',128)+record[12:16]+record[16:144]
                out.write(record)
            count += 1
    (path/'mirror.json').write_text(json.dumps(dict(bursts=count,bytes_written=(path/'equivalent_capture.pcap').stat().st_size,
        snaplen=128 if shortened else 262144,alignment='first_raw' if aligned else 'burst_directory',mirror_start_ns=anchors,packets_per_pair=[len(x) for x in groups])))


def cpu_competitor(stop):
    block = bytes(65536)
    while not stop.is_set():
        until = time.monotonic()+.07
        while time.monotonic()<until:
            hashlib.sha256(block).digest()
        stop.wait(.03)


def run(label, version, load, frames):
    base=HERE/'bench'/label
    base.mkdir(parents=True)
    cpus=sorted(os.sched_getaffinity(0))[-4:]
    os.sched_setaffinity(0,cpus)
    # MATLAB/native and controlled competitors inherit the same four CPUs.
    workers=[]; done=mp.Event()
    for _ in range(2 if 'cpu' in load else 0):
        w=mp.Process(target=cpu_competitor,args=(done,));w.start();workers.append(w)
    if load in {'io','fileio','iocpu','alignediocpu','headercpu'}:
        w=mp.Process(target=mirror,args=(base,done,'header' in load,'aligned' in load));w.start();workers.append(w)
    entry = OLD/'demo.py' if version=='v2' else HERE/('bench_sync.py' if version=='sync' else 'demo.py')
    policy = next((p for p in ('file','burst','session') if p in load),'file')
    argv=[sys.executable,'-B',str(entry),str(base/'session'),
          '--cycles',str(frames),'--windows','16','--max-seconds','600']
    for p in sorted((OLD/'mixed30_final/fixtures').glob('*.jpg'))[:frames]: argv+=['--jpeg',str(p)]
    try:
        with (base/'controller.log').open('x') as log:
            proc=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',HELIX_OFFLINE_SYNC_POLICY=policy))
    finally:
        done.set()
        for w in workers: w.join()
    meta=dict(version=version,load=load,cpus=cpus,workers=[w.exitcode for w in workers],exit=proc.returncode,frames=frames)
    (base/'condition.json').write_text(json.dumps(meta))
    if proc.returncode or any(meta['workers']): raise RuntimeError(str(base))

if __name__=='__main__':
    for spec in sys.argv[1:]:
        label,version,load,n=spec.split(':')
        run(label,version,load,int(n))
