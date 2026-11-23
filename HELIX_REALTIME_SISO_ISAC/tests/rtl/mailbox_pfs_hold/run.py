"""Run a generated plan: shards execute in their own work directory
(own xvhdl/xvlog/xelab libraries), because Codex recorded failures when
several XSim snapshots shared one work directory."""
import sys
import threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RESULT_ROOT, Blocked, desc, load, now, run_step, write_json


def shard_run(root, plan, shard, groups, out, errors):
    sroot = root / f'shard_{shard}'
    work = sroot / 'work'; work.mkdir(parents=True, exist_ok=False)
    cmds = {c['name']: c for c in plan['commands']}
    names = ['register_slaves', 'compile'] + [f'{k}_{n}' for n in groups for k in ('elaborate', 'simulate')]
    try:
        for name in names:
            c = cmds[name]
            r = run_step(sroot, name, c['argv'], work, c['timeout'])
            r['shard'] = shard; out.append(r)
            if r['returncode'] != 0:
                raise RuntimeError(f'shard {shard} {name} rc={r["returncode"]}')
    except Exception as e:  # noqa: BLE001 - record and stop this shard
        errors.append(dict(shard=shard, error=str(e), blocked=isinstance(e, Blocked)))


def main(tag, shards):
    root = RESULT_ROOT / tag
    plan = load(root / 'src/PLAN.json')
    n = len(plan['groups'])
    split = [list(range(n))[k::shards] for k in range(shards)]
    out, errors = [], []
    receipt = dict(tag=tag, status='RUNNING', started=now(), plan=desc(root / 'src/PLAN.json'), shards=split)
    write_json(root / 'RUN_RECEIPT.json', receipt)
    th = [threading.Thread(target=shard_run, args=(root, plan, k, split[k], out, errors)) for k in range(shards) if split[k]]
    for t in th: t.start()
    for t in th: t.join()
    status = 'BLOCKED' if any(e['blocked'] for e in errors) else ('FAILED' if errors else 'COMPLETED')
    receipt.update(status=status, finished=now(), errors=errors, steps=sorted(out, key=lambda r: (r['shard'], r['started'])),
                   hardware_accessed=False, rf_operations=0, new_dcp_opens=0)
    write_json(root / 'RUN_RECEIPT.json', receipt)
    print(tag, status, errors[:3])


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
