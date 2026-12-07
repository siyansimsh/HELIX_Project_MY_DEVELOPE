"""Fixed-layout A/B/C: exactly the same stored shim grids, bytes and index, different sync boundary."""
import json
import os
from pathlib import Path
from statistics import mean
import time
HERE=Path(__file__).resolve().parent
B=HERE/'bench/combined/session/p3_run'
def clock():return time.monotonic_ns()
def run(root,policy):
    root.mkdir(parents=True,exist_ok=False);pending=[];durations=[];barriers=[]
    def sync(fd,name):
        start=clock();os.fsync(fd)
        barriers.append(dict(path=str(name),begin_ns=start,end_ns=clock()))
    def flush(entries):
        for fd,name in entries:
            sync(fd,name);os.close(fd)
        entries.clear()
    start=clock()
    for c in range(4):
        begin=clock()
        for role,n,source in [('sense',16,B/'Burst_1'),('comm',2,B/'Burst_2')]:
            directory=root/f'{c}_{role}';directory.mkdir()
            files=[directory/'iq.bin',directory/'rows.jsonl']
            with files[0].open('xb',buffering=0) as raw,files[1].open('xb',buffering=0) as rows:
                for i in range(n):
                    raw.write((source/f'raw/Packet_{i}.bin').read_bytes())
                    rows.write((source/f'Grid_{i}.json').read_bytes()+b'\n')
                    if policy=='file':
                        sync(raw.fileno(),files[0]);sync(rows.fileno(),files[1])
                for f,name in zip((raw,rows),files):
                    if policy=='burst':sync(f.fileno(),name)
                    elif policy=='session':pending.append((os.dup(f.fileno()),name))
            fd=os.open(directory,os.O_DIRECTORY)
            if policy=='session':pending.append((fd,directory))
            else:sync(fd,directory);os.close(fd)
        durations.append((clock()-begin)/1e6)
    tail=clock()
    flush(pending)
    fd=os.open(root,os.O_DIRECTORY)
    try:sync(fd,root)
    finally:os.close(fd)
    return dict(policy=policy,cycle_ms=durations,mean_ms=mean(durations),
                terminal_sync_ms=(clock()-tail)/1e6,inclusive_ms_per_cycle=(clock()-start)/4e6,barriers=barriers)

if __name__=='__main__':
    rounds=[]
    for i,order in enumerate([('file','burst','session'),('session','file','burst'),('burst','session','file')]):
        for mode in order:rounds.append(run(HERE/'layout'/str(i)/mode,mode))
    (HERE/'LAYOUT.json').write_text(json.dumps(rounds,indent=2)+'\n')
