"""Offline rehearsal of tonight's SD card chain with the real card.py main(); no card, no sudo.

The card has held P3PDUA since the 12/07 put (results/p3_lab_20261207_P3PDUA_boot1: put.json and
sd_backup of the 867e2b05 original); 12/08 and 12/09 reused it unchanged. card.py put only accepts
the original card, so the chain is:
  1 restore P3PDUA from the 12/07 session        -> 867e2b05
  2 put P3PDUA_A2 into a new session              -> 9a90142c (A2 acceptance)
  3 restore P3PDUA_A2 from that session           -> 867e2b05
  4 put P3PDUA into another new session           -> af817d3b (card back to the 12/07..12/09 state)
plus one refusal: put P3PDUA_A2 straight onto the P3PDUA card.

Everything is copied into WORK (a scratch directory outside the repo): the volume starts as the
12/07 backup with the P3PDUA BOOT, and the 12/07 session is a copy of its put.json and sd_backup.
Simulated: findmnt (reports UUID 15FA-1B2F vfat for the volume) and the volume's st_dev (+1, since
the scratch copies share one filesystem). Real: card.py main() and legacy.transact, the copies,
SHA checks, fsync, and dd iflag=direct. The K1 files are then fed to demo-day's check_k1.
"""
import argparse
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PosixPath
from unittest.mock import patch

SUB = Path(__file__).resolve().parents[2]
L7 = 'p3_lab_20261207_P3PDUA_boot1'


def module(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    return m


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--work', type=Path, required=True, help='scratch directory outside the repo')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    work = a.work.resolve(strict=True)
    if work.is_relative_to(SUB.parent):
        p.error('--work must be outside the repo')
    out = a.output.resolve()
    card = module('a2_card', SUB / 'runbooks/p3_p0/card.py')
    day = module('demo_day', SUB / 'scripts/demo-day')
    kit = card.legacy
    images = json.loads((SUB / 'runbooks/p3_p0/images.json').read_text())
    before = {n.removeprefix('./'): h for h, n in (s.split('  ', 1) for s in kit.LIST.read_text().splitlines())}
    root = Path(tempfile.mkdtemp(prefix='a2-card-', dir=work)).resolve()
    res, vol = root / 'results', root / 'volume'
    res.mkdir()
    for name in ('P3PDUA', 'P3PDUA_A2'):
        link = root / images[name]['image']
        link.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(SUB / images[name]['image'], link)
    src7 = SUB / 'results' / L7
    put7 = json.loads((src7 / 'put.json').read_text())
    shutil.copytree(src7 / 'sd_backup', vol)
    shutil.copyfile(SUB / images['P3PDUA']['image'], vol / 'BOOT.bin')
    start = kit.state(vol)
    s7 = res / L7
    s7.mkdir()
    shutil.copy2(src7 / 'put.json', s7)
    shutil.copytree(src7 / 'sd_backup', s7 / 'sd_backup')

    class DevPath(PosixPath):
        def stat(self, *args, **kwargs):
            st = super().stat(*args, **kwargs)
            if self == vol or vol in self.parents:
                return os.stat_result((*st[:2], st.st_dev + 1, *st[3:10]))
            return st

    real_check_output = subprocess.check_output

    def check_output(cmd, *args, **kwargs):
        if cmd[0] == 'findmnt':
            if Path(cmd[cmd.index('--mountpoint') + 1]) != vol:
                raise subprocess.CalledProcessError(1, cmd)
            return '15FA-1B2F vfat\n'
        return real_check_output(cmd, *args, **kwargs)

    steps = []

    def run(*argv):
        error = None
        with patch.object(card, 'ROOT', root), patch.object(card, 'Path', DevPath), \
                patch.object(subprocess, 'check_output', check_output), patch.object(sys, 'argv', ['card.py', *map(str, argv)]):
            try:
                card.main()
            except ValueError as exc:
                error = str(exc)
        state = kit.state(vol)
        steps.append(dict(argv=[str(x).replace(str(root), '<work>') for x in argv], error=error,
                          card_boot=state['BOOT.bin'], card_direct=card.direct_sha(vol / 'BOOT.bin'), card_files=len(state)))
        return error, state

    sa, sb, sn = res / 'a2_card', res / 'p3pdua_back', res / 'refused'
    for s in (sa, sb, sn):
        s.mkdir()
    checks = dict(start_is_1207_card=start == put7['files'],
                  backup_is_original=kit.state(s7 / 'sd_backup') == before and before['BOOT.bin'] == card.ORIGINAL)
    err, state = run('put', 'P3PDUA_A2', vol, sn)
    checks['direct_a2_put_refused'] = err == 'image/card baseline mismatch' and state == start and not any(sn.iterdir())
    err, state = run('restore', 'P3PDUA', vol, s7)
    checks['restore_1207'] = err is None and state == before
    err, _ = run('check-restore', 'P3PDUA', vol, s7)
    checks['check_restore_1207'] = err is None
    err, state = run('put', 'P3PDUA_A2', vol, sa)
    checks['put_a2'] = err is None and state == {**before, 'BOOT.bin': images['P3PDUA_A2']['sha256']}
    err, _ = run('check-put', 'P3PDUA_A2', vol, sa)
    checks['check_put_a2'] = err is None
    err, state = run('restore', 'P3PDUA_A2', vol, sa)
    checks['restore_a2'] = err is None and state == before
    err, _ = run('check-restore', 'P3PDUA_A2', vol, sa)
    checks['check_restore_a2'] = err is None
    err, state = run('put', 'P3PDUA', vol, sb)
    checks['put_p3pdua'] = err is None and state == {**before, 'BOOT.bin': images['P3PDUA']['sha256']}
    err, _ = run('check-put', 'P3PDUA', vol, sb)
    checks['check_put_p3pdua'] = err is None
    checks['end_equals_1207_card'] = kit.state(vol) == put7['files']
    k1 = {}
    for name, s, image in (('restore_1207', s7, None), ('a2', sa, 'P3PDUA_A2'), ('restore_a2', sa, None), ('p3pdua_back', sb, 'P3PDUA')):
        f = s / ('put_K1.json' if image else 'restore_K1.json')
        k1[name] = json.loads(f.read_text()) if f.is_file() else None
        if image:
            boot = root / ('boot_' + name)
            boot.mkdir()
            try:
                day.check_k1(f, boot, image, True)
                checks[f'demo_day_check_k1_{name}'] = True
            except (OSError, ValueError, KeyError):
                checks[f'demo_day_check_k1_{name}'] = False
    checks['restore_k1_original'] = all(k1[n] and k1[n]['boot_sha256'] == card.ORIGINAL for n in ('restore_1207', 'restore_a2'))
    status = 'PASS' if all(checks.values()) else 'FAIL'
    result = dict(schema='A2_CARD_OFFLINE_V1', status=status, scope=__doc__.split('\n\n')[-1].strip(),
                  sd_card_written=False, sudo=False, original=card.ORIGINAL,
                  images={n: images[n] for n in ('P3PDUA', 'P3PDUA_A2')}, session_1207=f'results/{L7}',
                  checks=checks, steps=steps, k1=k1)
    with out.open('x') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    print(status, json.dumps(checks))
    shutil.rmtree(root)
    return 0 if status == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
