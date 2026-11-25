"""Re-run mailbox_pfs_hold (816 cases) with the corners measured on a rebuild-A build (veto rule, user 2026-11-25).

Corners follow the definition used for rebuild004_001 (ITEM7_CORNERS.json):
  PEER / FLIGHT = mailbox peer_sync / profile ctrl_sync first-stage full pin-to-pin net delay, Fast min / Slow max,
                  from the build's guards measurement (measure/work/TOTAL_NET_DELAYS.tsv)
  VETO_PS       = ctrl_owner_fault C -> TX RAM enables: Fast min over ENARDEN (ITEM7 definition), Slow max over
                  ENARDEN and WEA (the veto gate's worst includes WEA), from impl VETO_RAM.tsv
gen.py / run.py / analyze.py are used unchanged (gen.cases + gen.build called with these corners).

  python3 rebuild_a_mailbox.py --nn 003 --tag rebuildA003_001 [--shards 4] [--dry-run]
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MB = HERE.parent / 'mailbox_pfs_hold'
sys.path.insert(0, str(MB))
import gen  # noqa: E402
from common import RESULT_ROOT, RESULTS, desc, write_json  # noqa: E402

PY = sys.executable


def corners(build):
    rows = list(csv.DictReader(open(build / 'measure/work/TOTAL_NET_DELAYS.tsv'), delimiter='\t'))
    fp = lambda case: [r for r in rows if r['case'] == case and r['delay_scope'] == 'full_pin_to_pin']
    peer, flight = fp('peer_sync'), fp('ctrl_sync')
    veto = [r for r in csv.DictReader(open(build / 'impl/work/VETO_RAM.tsv'), delimiter='\t')
            if r['group'] == 'ram' and r['timed_paths'] == '1']
    vs = [int(r['data_ps']) for r in veto if r['corner'] == 'Slow' and r['mode'] == 'max']
    vf = [int(r['data_ps']) for r in veto if r['corner'] == 'Fast' and r['mode'] == 'min' and r['target'].endswith('/ENARDEN')]   # ITEM7 definition
    return dict(fast=dict(PEER=min(int(r['fast_min_ps']) for r in peer), FLIGHT=min(int(r['fast_min_ps']) for r in flight), VETO_PS=min(vf)),
                slow=dict(PEER=max(int(r['slow_max_ps']) for r in peer), FLIGHT=max(int(r['slow_max_ps']) for r in flight), VETO_PS=max(vs)))


def main():
    a = sys.argv
    nn = a[a.index('--nn') + 1]; tag = a[a.index('--tag') + 1]
    shards = int(a[a.index('--shards') + 1]) if '--shards' in a else 4
    build = RESULTS / f'ps_board_113_integrated_rtl_rebuild_a_{nn}'
    c = corners(build)
    print(json.dumps(dict(build=str(build), tag=tag, corners=c), indent=1))
    if '--dry-run' in a:
        return
    if (RESULT_ROOT / tag).exists():
        raise SystemExit(f'{RESULT_ROOT / tag} exists')
    allc = gen.cases(c)
    p = gen.build(tag, allc, {k: 3200 for k in (1, 2, 3, 4)})
    p['corners'] = c
    p['corner_source'] = dict(total_net_delays=desc(build / 'measure/work/TOTAL_NET_DELAYS.tsv'),
                              veto_ram=desc(build / 'impl/work/VETO_RAM.tsv'), note='rebuild A veto rule re-run')
    write_json(RESULT_ROOT / tag / 'src/PLAN.json', p)
    print(tag, len(p['cases']), 'cases', len(p['groups']), 'groups', flush=True)
    for step in (['run.py', tag, str(shards)], ['analyze.py', tag]):
        r = subprocess.run([PY, '-B', str(MB / step[0])] + step[1:], cwd=str(MB))
        if r.returncode != 0:
            raise SystemExit(f'{step[0]} rc={r.returncode}')
    qa = json.loads((RESULT_ROOT / tag / 'QA.json').read_text())
    print(qa['status'], json.dumps(qa.get('corners')))


if __name__ == '__main__':
    main()
