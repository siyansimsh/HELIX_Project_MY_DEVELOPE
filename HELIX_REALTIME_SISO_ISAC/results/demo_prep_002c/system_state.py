"""Read-only operating conditions for comparable host latency measurements."""
import os
from pathlib import Path
import time


def snapshot():
    mem = {k: int(v.split()[0]) for k, v in (line.split(':') for line in Path('/proc/meminfo').read_text().splitlines())}
    vm = {k: int(v) for k, v in (line.split() for line in Path('/proc/vmstat').read_text().splitlines())
          if k in ('pswpin', 'pswpout', 'pgmajfault')}
    return dict(t_ns=time.monotonic_ns(), affinity=sorted(os.sched_getaffinity(0)),
                blas={k: os.getenv(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')},
                mem_available_kib=mem['MemAvailable'], swap_used_kib=mem['SwapTotal']-mem['SwapFree'],
                vmstat=vm, load=Path('/proc/loadavg').read_text().split()[:3],
                cpu=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:])),
                diskstats={p[2]:list(map(int,p[3:])) for line in Path('/proc/diskstats').read_text().splitlines()
                           if (p:=line.split())[2] in ('nvme0n1','nvme0n1p2')})
