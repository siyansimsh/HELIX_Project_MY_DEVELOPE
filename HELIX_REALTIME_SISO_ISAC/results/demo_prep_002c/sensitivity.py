"""Short, secondary one-factor controls. Primary baseline and candidate have natural affinity."""
import multiprocessing as mp
import os
from compare import measure, D
from benchmark import cpu_competitor

if __name__=='__main__':
    original=os.sched_getaffinity(0)
    os.sched_setaffinity(0,sorted(original)[-4:])
    try:
        measure('affinity4','21',9)
        done=mp.Event()
        workers=[mp.Process(target=cpu_competitor,args=(done,)) for _ in range(2)]
        for worker in workers:worker.start()
        try:measure('affinity4_busy','21',9,cpu_competitors=2)
        finally:
            done.set()
            for worker in workers:worker.join()
        assert all(worker.exitcode==0 for worker in workers)
    finally:os.sched_setaffinity(0,original)
    measure('natural_repeat','21',9)
