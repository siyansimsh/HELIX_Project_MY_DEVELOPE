"""Extend the frozen AGC A/B host with the released drain-capable card identities."""
import difflib
import json
from pathlib import Path
import shutil
import subprocess
import sys

OUT = Path(__file__).resolve().parent
SUB = OUT.parents[1]
sys.path.insert(0, str(SUB/'src'))
from helix_isac.storage import checked, descriptor, load, sha256

BASE = SUB/'results/p3pd_snr_pss_model_001'
OLD = SUB/'results/p3pd_rd_host_005'
PINS = {'p3-session-ab':'f063a43d43451fc7419d2b4c82e5e610726dc457c213ab2c3319e84212c27602',
        'p3_session_main.cpp':'0fb52ea3f90dcb9ed1c2d1eef882379b6f90cd92a0824e7dd5416f7f991e699f',
        'p3p_radio_control.h':'cc93b509ad629936a8dd6978a15f7b78019af8ffd26f266060c7043109ef7609',
        'streamer.h':'a2a74bcfdfe2aca265e42a220d87f3e20d1fa73b1eacaa5c4b278102c6721a05'}


def main():
    host = OUT/'host'
    host.mkdir(exist_ok=True)
    for name, digest in PINS.items():
        path = BASE/'host'/name
        assert sha256(path) == digest, name
        shutil.copyfile(path, host/name)
    registry = load(SUB/'runbooks/p3_p0/images.json')
    # The parent's approved names plus the two explicitly requested releases.
    profile = (OLD/'p3_boot_profiles.hpp').read_text()
    additions = []
    for name in ('P3PDU','P3PDUA'):
        boot = registry[name]
        assert sha256(SUB/boot['image']) == boot['sha256']
        additions.append(f'    if (name == "{name}" && sha == "{boot["sha256"]}") return true;')
    assert profile.count('    return false;') == 1
    (host/'p3_boot_profiles.hpp').write_text(profile.replace('    return false;', '\n'.join(additions)+'\n    return false;'))
    cpp = host/'p3_session_main.cpp'
    orig = cpp.read_text()
    sha = registry['P3PD']['sha256']
    new = orig
    anchor = '#include "p3_boot_profiles.hpp"'
    changes = [(anchor, anchor + """
static bool ab_drain_image(const std::string& sha) {
    return qualified_image("P3PD", sha) || qualified_image("P3PDU", sha) || qualified_image("P3PDUA", sha);
}"""), (f'session_boot=="{sha}"', 'ab_drain_image(session_boot)'),
        ('qualified_image("P3PD",session_boot)', 'ab_drain_image(session_boot)'),
        ('qualified_image("P3PD",S.session_boot)', 'ab_drain_image(S.session_boot)')]
    for a,b in changes:
        assert new.count(a)==1
        new = new.replace(a,b)
    cpp.write_text(new)
    (OUT/'NATIVE.diff').write_text(''.join(difflib.unified_diff(orig.splitlines(True),new.splitlines(True),
                                                              'AB 001','AB 002')))
    entry = host/'p3-session-ab'
    s = entry.read_text()
    key = "DRAIN_IMAGES = ('P3PD', 'P3PDU')"
    assert s.count(key)==1
    entry.write_text(s.replace(key,"DRAIN_IMAGES = ('P3PD', 'P3PDU', 'P3PDUA')"))
    m = load(OLD/'BUILD_RECEIPT.json')
    prior = load(BASE/'host/BUILD_RECEIPT.json')
    for obj in prior['linked_objects']:
        checked(obj)
    args_map = {m['main']['path']:str(cpp),str(OLD):str(OLD)}
    for name in ('p3_continuous_session','p3_session_main.o','p3p_radio_control.h'):
        args_map[str(OLD/name)] = str(host/name)
    args_map['-Wl,-Map='+str(OLD/'link.map')] = '-Wl,-Map='+str(host/'link.map')
    commands = []
    for step in m['steps'][:2]:
        argv = [args_map.get(a,a) for a in step['command']]
        if '-c' in argv:
            argv[1:1]=['-I'+str(host),'-I'+str(BASE)]
        commands.append(argv)
        subprocess.run(argv,check=True)
    report = dict(prior, binary=descriptor(host/'p3_continuous_session'), ab_parent=descriptor(BASE/'host/p3_continuous_session'),
                  inputs={f:descriptor(host/f) for f in (*PINS,'p3_boot_profiles.hpp')},
                  shim=m['shim'], commands=commands, scope='OFFLINE_COMPILE_LINK')
    (host/'BUILD_RECEIPT.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
