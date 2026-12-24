"""Build the tuned native (demo_prep_007/native_tuned): native_joint2 with one change, how three data files are
written. results/demo_prep_005/native_joint2 is only read; its receipt and binary are checked first.

Native config 'durability.mode' (absent = STRICT = native_joint2 exactly):
  STRICT       every fsync as native_joint2.
  SESSION_END  for SENSE and JOINT bursts only (s.pending_comm empty, the branch that already fsyncs them), these
               writes keep their bytes, names, O_EXCL creation and order but skip fsync; the Host's session-end
               syncfs (demo_prep_006 mechanism, a failure is FAULT SESSION_END_SYNC_FAILED) makes them durable:
                 raw/iq.bin  fsync_file + sync_directory(raw)           (drain.hpp)
                 WINDOWS.json exclusive_text -> stage_text (file + dir)  (window_census.inc)
                 Grid.index.json exclusive_text -> stage_text            (burst.hpp)
               Everything else keeps its immediate fsync: RF_RESERVATIONS.tsv (charged before TX), BURST.json
               (tmp + rename + dir), USAGE, AUTHORIZATION_CLAIM.json, RF_AUTH.json.consumed, lease/accepted_N,
               WINDOW_FAULT.json, Grid_N.json, PREPARE_AND_PRIMING.json, directory creation, the COMM group
               (sync_unpublished_capture) and P3_SESSION_RECEIPT.json.
               Any other mode value is refused (DURABILITY_MODE) before the board is touched.
P3_SESSION_RECEIPT.json gains 'durability' (mode, deferred counts). RF behaviour, counters and timing control are
unchanged. Host-only build: g++, no board, no RF. native_tuned.patch is the full source diff."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
R = HERE.parent
sys.path.insert(0, str(R.parent / 'src'))
from helix_isac.storage import atomic_json, checked, descriptor, load, sha256  # noqa: E402

BASE = R / 'demo_prep_005/native_joint2'
BASE_RECEIPT_SHA = 'a3710a0e'
BASE_BINARY_SHA = 'aaa79f1e4bafc23b39b932923ded63a9e42a085e7f39aaeb2bdd49bce062bb36'
SCHEMA = 'P3_NATIVE_DURABILITY_V1'

EDITS = {
    'p3_session_main.cpp': [
        ('    bool joint=false; unsigned joints=0; std::string current_role;\n',
         '    bool joint=false; unsigned joints=0; std::string current_role;\n'
         '    // demo_prep_007: durability.mode SESSION_END skips the fsync of raw/iq.bin, WINDOWS.json and\n'
         '    // Grid.index.json of SENSE/JOINT bursts; the Host syncs the filesystem once at session end.\n'
         '    bool defer_data=false; unsigned long deferred_iq=0, deferred_windows=0, deferred_index=0;\n'),
        ('            joint=true;\n        }\n',
         '            joint=true;\n        }\n'
         '        if(config.get_child_optional("durability")) {\n'
         '            const auto durability=config.get<std::string>("durability.mode");\n'
         '            require(durability=="STRICT"||durability=="SESSION_END","DURABILITY_MODE");\n'
         '            defer_data=durability=="SESSION_END";\n'
         '        }\n'),
        ('    if(S.joint) {r.put("joint.schema","P3_JOINT_V1"); r.put("joint.bursts",S.joints);}\n',
         '    if(S.joint) {r.put("joint.schema","P3_JOINT_V1"); r.put("joint.bursts",S.joints);}\n'
         '    r.put("durability.schema","' + SCHEMA + '"); r.put("durability.mode",S.defer_data?"SESSION_END":"STRICT");\n'
         '    r.put("durability.deferred_iq_bin",S.deferred_iq); r.put("durability.deferred_windows_json",S.deferred_windows);\n'
         '    r.put("durability.deferred_grid_index_json",S.deferred_index);\n'
         '    r.put("durability.deferred_fsync_calls",2*(S.deferred_iq+S.deferred_windows+S.deferred_index));\n'),
    ],
    'drain.hpp': [
        ('    if(s.pending_comm.empty()) {\n'
         '        fsync_file(packed_path);\n'
         '        campaign_a::sync_directory(record.raw_dir);\n'
         '    }\n',
         '    if(s.pending_comm.empty()) {\n'
         '        if(s.defer_data) ++s.deferred_iq; // SESSION_END: the Host\'s session-end syncfs covers iq.bin and raw/\n'
         '        else {\n'
         '        fsync_file(packed_path);\n'
         '        campaign_a::sync_directory(record.raw_dir);\n'
         '        }\n'
         '    }\n'),
    ],
    'burst.hpp': [
        ('    if(s.pending_comm.empty()) campaign_a::exclusive_text(idx,campaign_a::json_text(index));\n'
         '    else stage_text(idx,campaign_a::json_text(index));\n',
         '    if(s.pending_comm.empty() && !s.defer_data) campaign_a::exclusive_text(idx,campaign_a::json_text(index));\n'
         '    else {stage_text(idx,campaign_a::json_text(index)); if(s.pending_comm.empty()) ++s.deferred_index;}\n'),
    ],
    'window_census.inc': [
        ('campaign_a::exclusive_text(output/"WINDOWS.json",campaign_a::json_text(census));\n',
         'if(s.defer_data && s.pending_comm.empty()) {stage_text(output/"WINDOWS.json",campaign_a::json_text(census)); ++s.deferred_windows;}\n'
         'else campaign_a::exclusive_text(output/"WINDOWS.json",campaign_a::json_text(census));\n'),
    ],
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('edit anchor not found exactly once: ' + old[:60])
    return text.replace(old, new)


def build(dest):
    if not sha256(BASE / 'BUILD_RECEIPT.json').startswith(BASE_RECEIPT_SHA):
        raise ValueError('native_joint2 receipt differs')
    base = load(BASE / 'BUILD_RECEIPT.json')
    if sha256(BASE / 'p3_continuous_session') != BASE_BINARY_SHA or base['binary']['sha256'] != BASE_BINARY_SHA:
        raise ValueError('native_joint2 binary differs from its receipt')
    dest.mkdir(parents=False, exist_ok=False)
    for pin in base['effective_sources']:
        if Path(pin['path']).parent != BASE:
            raise ValueError('effective source outside native_joint2')
        shutil.copyfile(checked(pin), dest / Path(pin['path']).name)
    checked(base['shim'])
    for name, pairs in EDITS.items():
        text = (dest / name).read_text()
        for old, new in pairs:
            text = once(text, old, new)
        (dest / name).write_text(text)
    diff = subprocess.run(['diff', '-ru', '-x', '*.o', '-x', '*.log', '-x', '*.map', '-x', 'p3_continuous_session',
                           '-x', '*.json', '-x', '*.patch', str(BASE.relative_to(R)), str(dest.relative_to(R))],
                          capture_output=True, text=True, cwd=R)
    if diff.returncode != 1:
        raise RuntimeError('diff failed')
    with (dest / 'native_tuned.patch').open('x') as f:
        f.write(diff.stdout)
    steps = []
    for i, step in enumerate(base['steps']):
        argv = [a.replace(str(BASE) + '/', str(dest) + '/') for a in step['command']]
        with (dest / f'build_{i}.log').open('x') as log:
            subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True)
        steps.append(dict(name=step.get('name'), command=argv, returncode=0))
    receipt = {k: base[k] for k in ('tdm_abi', 'comm_group_abi', 'continuous_abi', 'physical_mode', 'physical_modes',
                                    'ota_patch', 'variant', 'image', 'shim', 'conducted_environment_source',
                                    'ota_demo', 'joint', 'boot_registry')}
    receipt.update(status='PASS', binary=descriptor(dest / 'p3_continuous_session'),
                   base=descriptor(BASE / 'BUILD_RECEIPT.json'), base_binary_sha256=BASE_BINARY_SHA,
                   effective_sources=[descriptor(p) for p in sorted(dest.iterdir()) if p.suffix in ('.inc', '.cpp', '.hpp')],
                   boot_header=descriptor(dest / 'p3_boot_profiles.hpp'),
                   builder=descriptor(Path(__file__).resolve()), patch=descriptor(dest / 'native_tuned.patch'),
                   steps=steps, hardware_accessed=False, rf_operations=0,
                   durability=dict(schema=SCHEMA, config_key='durability.mode', modes=['STRICT', 'SESSION_END'],
                                   default='STRICT', refusal='DURABILITY_MODE',
                                   deferred=['raw/iq.bin + raw/', 'WINDOWS.json + Burst dir', 'Grid.index.json + Burst dir'],
                                   scope='SENSE and JOINT bursts (pending_comm empty)',
                                   receipt_key='durability'))
    atomic_json(dest / 'BUILD_RECEIPT.json', receipt)
    return receipt


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('dest', type=Path)
    a = p.parse_args()
    r = build(a.dest.resolve())
    print(r['variant'], r['binary']['sha256'])
