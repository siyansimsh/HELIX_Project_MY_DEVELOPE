"""Step 1: reproduce Codex mailbox_verdict_baseline001 (96 cases) unchanged.

Uses the archived plan and testbench read-only (SHA re-verified), runs in a
fresh work directory, then compares every MAIL/DECISION line with the
archived simulate_N/stdout.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (CODEX_PLAN, CODEX_BASELINE, RESULT_ROOT, Blocked, checked, desc, kv_lines,
                    load, now, run_step, write_json)

OUT = RESULT_ROOT / 'baseline'


def main():
    plan = load(CODEX_PLAN)
    bench = checked(plan['bench'])
    cmds = {c['name']: c for c in plan['commands']}
    # Codex's plan carries a stale 'groups' key (10) inherited from its base plan;
    # the real count follows from cases/group_size (96/6 = 16).
    groups = -(-len(plan['cases']) // plan['group_size'])
    work = OUT / 'work'; resume = work.exists(); work.mkdir(parents=True, exist_ok=True)
    prior = load(OUT / 'RECEIPT.json') if resume else None
    inputs = sorted({a for c in plan['commands'] for a in c['argv'] if a.startswith('/') and Path(a).is_file()
                     and not a.endswith('.py') and 'python' not in a})
    receipt = dict(status='RUNNING', started=now(), plan=desc(CODEX_PLAN), bench=desc(bench),
                   inputs=[desc(p) for p in inputs], steps=list(prior['steps']) if prior else [], hardware_accessed=False, rf_operations=0)
    if prior:
        receipt['resumed_from'] = dict(status=prior['status'], cases=prior.get('cases'), note='first pass used stale groups=10')
    steps = ['register_slaves', 'compile'] + [f'{k}_{n}' for n in range(groups) for k in ('elaborate', 'simulate')]
    try:
        for s in steps:
            if (OUT / s / 'RESULT.json').exists():
                continue
            c = cmds[s]
            r = run_step(OUT, s, c['argv'], work, int(c.get('wall_timeout_s', 900)))
            receipt['steps'].append(r)
            if r['returncode'] != 0:
                raise RuntimeError(f'{s} rc={r["returncode"]}')
    except Blocked as e:
        receipt.update(status='BLOCKED', reason=str(e)); write_json(OUT / 'RECEIPT.json', receipt); raise
    except Exception as e:
        receipt.update(status='FAILED', reason=str(e)); write_json(OUT / 'RECEIPT.json', receipt); raise
    compare = []
    for n in range(groups):
        new = (OUT / f'simulate_{n}/stdout').read_text()
        old = (CODEX_BASELINE / f'simulate_{n}/stdout').read_text()
        row = dict(group=n)
        for tag in ('MAIL', 'DECISION', 'RFEDGE'):
            a, b = kv_lines(old, tag), kv_lines(new, tag)
            row[tag] = dict(archived=len(a), rerun=len(b), identical=a == b)
        row['pass_marker'] = 'PASS_NATIVE_MAIL' in new
        compare.append(row)
    ok = all(r['pass_marker'] and all(r[t]['identical'] for t in ('MAIL', 'DECISION', 'RFEDGE')) for r in compare)
    receipt.update(status='REPRODUCED_IDENTICAL' if ok else 'REPRODUCTION_MISMATCH', finished=now(),
                   compare=compare, archived_root=str(CODEX_BASELINE),
                   cases=sum(r['MAIL']['rerun'] for r in compare))
    write_json(OUT / 'RECEIPT.json', receipt)
    print(receipt['status'], receipt['cases'])


if __name__ == '__main__':
    main()
