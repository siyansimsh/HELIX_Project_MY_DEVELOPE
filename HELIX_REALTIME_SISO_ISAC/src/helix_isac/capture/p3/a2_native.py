"""Build the two P3PDUA_A2 Host binaries in new directories. Existing P3PDUA builds are only read.

  s4   the boot-gate S4 Host: the exact sources of results/p3pduA_agc_fix_001/host (git 27ef24f40,
       SHA-checked against its BUILD_RECEIPT), with P3PDUA_A2 added to has_burst_drain and a
       registry generated from the current images.json.
  tdm  the V3 TDM native: the sources of results/demo_prep_003/native_final (SHA-checked against
       its BUILD_RECEIPT), with P3PDUA_A2 added to has_burst_drain and the TDM image check, and
       the same generated registry next to the main source so that it is found first.
  tdm --ota  the V3 OTA native: the same A2 edits on the sources of results/demo_prep_003/native_ota
       (native_final + ota_host.patch, SHA-checked against its BUILD_RECEIPT); the receipt keeps
       physical_mode PHYSICAL_OTA and the ota_patch descriptor that demo.py/capture.py require.
Both reuse the recorded compile and link commands with only the output directory and the main
source path substituted. --control rebuilds without the A2 edits and with the original registry,
to show that the recorded commands reproduce the released binary.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[3]
sys.path.insert(0, str(SUB / 'src'))
from helix_isac.storage import atomic_json, checked, descriptor, load, sha256

RESULTS = SUB / 'results'
S4_BASE = RESULTS / 'p3pduA_agc_fix_001/host'
S4_BINARY = '36e03ef11640e7a9d3716ab3d2bb7fb4b5f1c79785ec8281ec3659e2dda7b22d'
S4_COMMIT = '27ef24f40'
TDM_BASE = RESULTS / 'demo_prep_003/native_final'
TDM_OTA_BASE = RESULTS / 'demo_prep_003/native_ota'
IMAGES = SUB / 'runbooks/p3_p0/images.json'
DRAIN_OLD = 'return qualified_image("P3PD", sha) || qualified_image("P3PDU", sha) || qualified_image("P3PDUA", sha);'
DRAIN_NEW = ('return qualified_image("P3PD", sha) || qualified_image("P3PDU", sha) || qualified_image("P3PDUA", sha) ||\n'
             '           qualified_image("P3PDUA_A2", sha);')
TDM_OLD = 'require((qualified_image("P3PDU",session_boot) || qualified_image("P3PDUA",session_boot)) &&'
TDM_NEW = ('require((qualified_image("P3PDU",session_boot) || qualified_image("P3PDUA",session_boot) ||\n'
           '                     qualified_image("P3PDUA_A2",session_boot)) &&')


def require(ok, why):
    if not ok:
        raise ValueError(why)


def registry():
    rows = []
    for name, image in json.loads(IMAGES.read_text()).items():
        rows.append('    if (name == "' + name + '" && sha == "' + image['sha256'] + '") return true;')
    return ('static bool qualified_image(const std::string& name, const std::string& sha) {\n'
            + '\n'.join(rows) + '\n    return false;\n}\n')


def edit(text, pairs):
    for old, new in pairs:
        require(text.count(old) == 1, f'expected one occurrence of {old[:40]}')
        text = text.replace(old, new)
    return text


def run_steps(steps, dest, swap):
    done = []
    for i, step in enumerate(steps):
        argv = [swap(a) for a in step['command']]
        with (dest / f'build_{i}.log').open('x') as log:
            subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True)
        done.append(dict(name=step.get('name'), command=argv, returncode=0))
    return done


def s4(dest, control=False):
    base = load(S4_BASE / 'BUILD_RECEIPT.json')
    require(sha256(S4_BASE / 'p3_continuous_session') == S4_BINARY == base['binary']['sha256'], 'P3PDUA S4 binary')
    dest.mkdir(parents=True, exist_ok=False)
    for key in ('adapter_candidate', 'streamer_candidate', 'guard_candidate'):
        shutil.copyfile(checked(base[key]), dest / Path(base[key]['path']).name)
    p3 = 'HELIX_REALTIME_SISO_ISAC/src/helix_isac/capture/p3/'
    pins = dict(p3_session_main=base['main'], drain=base['drain_source'], burst=base['burst_source'],
                burst_guard=base['burst_guard'])
    for name, pin in pins.items():
        file = Path(pin['path']).name
        data = subprocess.run(['git', 'show', f'{S4_COMMIT}:{p3}{file}'], cwd=SUB.parent, check=True,
                              capture_output=True).stdout
        (dest / file).write_bytes(data)
        require(sha256(dest / file) == pin['sha256'], f'{file} differs from the P3PDUA S4 receipt')
    main = dest / 'p3_session_main.cpp'
    if control:
        shutil.copyfile(checked(base['boot_header']), dest / 'p3_boot_profiles.hpp')
    else:
        main.write_text(edit(main.read_text(), [(DRAIN_OLD, DRAIN_NEW)]))
        (dest / 'p3_boot_profiles.hpp').write_text(registry())
    require(sha256(SUB / 'src/helix_isac/capture/p3/p3_offline_shim.c') == base['shim_source']['sha256'], 'shim source')
    old_main = base['main']['path']

    def swap(a):
        return a.replace(old_main, str(main)).replace(str(S4_BASE) + '/', str(dest) + '/')
    steps = run_steps(base['steps'], dest, swap)
    receipt = dict(base, status='PASS', steps=steps, variant='CONTROL_P3PDUA' if control else 'P3PDUA_A2',
                   base=descriptor(S4_BASE / 'BUILD_RECEIPT.json'), source_commit=S4_COMMIT,
                   main=descriptor(main), drain_source=descriptor(dest / 'drain.hpp'),
                   burst_source=descriptor(dest / 'burst.hpp'), burst_guard=descriptor(dest / 'burst_guard.inc'),
                   adapter_candidate=descriptor(dest / 'p3p_radio_control.h'), streamer_candidate=descriptor(dest / 'streamer.h'),
                   guard_candidate=descriptor(dest / 'p3_continuous_guard.hpp'), boot_registry=descriptor(IMAGES),
                   boot_header=descriptor(dest / 'p3_boot_profiles.hpp'), binary=descriptor(dest / 'p3_continuous_session'),
                   shim=descriptor(dest / 'p3_offline_shim.so'), reproduces_base_binary=None,
                   hardware_accessed=False, rf_operations=0)
    receipt['reproduces_base_binary'] = receipt['binary']['sha256'] == S4_BINARY
    atomic_json(dest / 'BUILD_RECEIPT.json', receipt)
    return receipt


def tdm(dest, control=False, ota=False):
    base_dir = TDM_OTA_BASE if ota else TDM_BASE
    base = load(base_dir / 'BUILD_RECEIPT.json')
    released = base['binary']['sha256']
    require(sha256(base_dir / 'p3_continuous_session') == released, 'P3PDUA TDM binary')
    require(not ota or base.get('physical_mode') == 'PHYSICAL_OTA', 'native_ota receipt is not PHYSICAL_OTA')
    dest.mkdir(parents=True, exist_ok=False)
    for pin in base['effective_sources']:
        shutil.copyfile(checked(pin), dest / Path(pin['path']).name)
    checked(base['shim'])
    main = dest / 'p3_session_main.cpp'
    if not control:
        main.write_text(edit(main.read_text(), [(DRAIN_OLD, DRAIN_NEW), (TDM_OLD, TDM_NEW)]))
        (dest / 'p3_boot_profiles.hpp').write_text(registry())

    def swap(a):
        return a.replace(str(base_dir) + '/', str(dest) + '/')
    steps = run_steps(base['steps'], dest, swap)
    receipt = dict(status='PASS', tdm_abi=base['tdm_abi'], comm_group_abi=base['comm_group_abi'],
                   continuous_abi=base['continuous_abi'], variant='CONTROL_P3PDUA' if control else 'P3PDUA_A2',
                   binary=descriptor(dest / 'p3_continuous_session'), shim=base['shim'],
                   base=descriptor(base_dir / 'BUILD_RECEIPT.json'), boot_registry=descriptor(IMAGES),
                   boot_header=descriptor(dest / 'p3_boot_profiles.hpp') if not control else None,
                   effective_sources=[descriptor(p) for p in sorted(dest.iterdir()) if p.suffix in ('.inc', '.cpp', '.hpp')],
                   steps=steps, reproduces_base_binary=sha256(dest / 'p3_continuous_session') == released,
                   hardware_accessed=False, rf_operations=0)
    if ota:
        receipt.update(physical_mode='PHYSICAL_OTA', ota_patch=base['ota_patch'])
    atomic_json(dest / 'BUILD_RECEIPT.json', receipt)
    return receipt


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('kind', choices=('s4', 'tdm'))
    p.add_argument('output', type=Path, help='new directory')
    p.add_argument('--control', action='store_true', help='rebuild the released P3PDUA binary instead')
    p.add_argument('--ota', action='store_true', help='tdm only: start from the P3PDUA OTA native (native_ota)')
    a = p.parse_args()
    if a.ota and a.kind != 'tdm':
        p.error('--ota is for tdm')
    r = s4(a.output.resolve(), a.control) if a.kind == 's4' else tdm(a.output.resolve(), a.control, a.ota)
    print(r['variant'], r['binary']['sha256'], 'reproduces_base_binary', r['reproduces_base_binary'], flush=True)


if __name__ == '__main__':
    main()
