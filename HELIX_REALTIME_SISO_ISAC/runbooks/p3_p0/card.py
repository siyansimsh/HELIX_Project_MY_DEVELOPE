"""P3 candidate SD put/restore and independent K1 direct readback (operator only)."""
import argparse
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPEC = importlib.util.spec_from_file_location("b41_card", HERE.parent/'lab_nov30/b41_card.py')
legacy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(legacy)
ORIGINAL = "867e2b05b92118efc8bca96a351a74ff835b2c5ee69c0ad373a0cfb6fec29a28"


def direct_sha(path):
    digest = hashlib.sha256()
    with subprocess.Popen(['dd', 'if='+str(path), 'iflag=direct', 'bs=1M', 'status=none'],
                          stdout=subprocess.PIPE) as dd:
        for block in iter(lambda: dd.stdout.read(1048576), b''):
            digest.update(block)
        if dd.wait():
            raise OSError('O_DIRECT readback failed')
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('put', 'restore', 'check-put', 'check-restore'))
    parser.add_argument('image', choices=('P31', 'P3P', 'P3PD', 'P3PDU'))
    parser.add_argument('mount', type=Path)
    parser.add_argument('session', type=Path)
    args = parser.parse_args()
    spec = json.loads((HERE/'images.json').read_text()).get(args.image)
    legacy.require(spec, 'image has no published SHA')
    mount, session = args.mount.resolve(strict=True), args.session.resolve(strict=True)
    legacy.require(session.is_relative_to((ROOT/'results').resolve()) and mount != Path('/') and
                   mount.stat().st_dev != session.stat().st_dev and not session.is_relative_to(mount),
                   'backup must be an existing separate host results directory')
    def check_mount():
        row = subprocess.check_output(['findmnt','-rn','-o','UUID,FSTYPE','--mountpoint',mount],text=True).split()
        legacy.require(row == ['15FA-1B2F','vfat'], 'wrong card or mountpoint')
    check_mount()
    legacy.require(legacy.sha(legacy.LIST) == '0420a5c70bf3504f975a8683b807e4b6970b25ec058a5433b440f8a321d171b4', 'original inventory SHA')
    before = {n.removeprefix('./'): h for h, n in (line.split('  ', 1) for line in legacy.LIST.read_text().splitlines())}
    legacy.require(len(before) == 12 and before['BOOT.bin'] == ORIGINAL, 'original inventory')
    legacy.IMAGE, legacy.BOOT = ROOT/spec['image'], spec['sha256']
    if args.action in ('put', 'restore'):
        legacy.transact(args.action, mount, session, '15FA-1B2F', before, check_mount)
        return
    action = args.action.removeprefix('check-')
    receipt = json.loads((session/(action+'.json')).read_text())
    expected = legacy.BOOT if action == 'put' else ORIGINAL
    legacy.require(receipt['readback'] == expected and receipt['uuid'] == '15FA-1B2F', 'write receipt mismatch')
    inventory = dict(before)
    inventory['BOOT.bin'] = expected
    legacy.require(legacy.state(mount) == inventory, 'card no longer matches write receipt')
    actual = direct_sha(mount/'BOOT.bin')
    check_mount()
    legacy.require(actual == expected, 'K1 direct readback mismatch')
    with (session/(action+'_K1.json')).open('x') as f:
        json.dump(dict(status='PASS', method='O_DIRECT', uuid='15FA-1B2F', action=action, image=args.image,
                       boot_sha256=actual, verified_files=len(inventory)),f,indent=2)
        f.write('\n')
    print('K1 PASS', actual)


if __name__ == '__main__':
    main()
