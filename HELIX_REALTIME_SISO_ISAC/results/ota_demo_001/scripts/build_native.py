"""Build the OTA demo natives in new directories; the existing OTA natives are only read.

  p3pdua  sources of results/demo_prep_003/native_ota (P3PDUA OTA, SHA-checked against its receipt)
  a2      sources of results/a2_host_001/ota (P3PDUA_A2 OTA, SHA-checked against its receipt)

The only change is the OTA demo empty-burst policy, active only when the native config carries
ota_demo (schema P3_OTA_DEMO_V1, empty_burst_max_consecutive N in 1..1000; demo.py --ota-demo
writes it). Without it every code path is the original one, so ota_run keeps its behaviour even
on this binary (and ota_run keeps using native_ota / a2_host_001/ota, which are not touched).

  window_census.inc  a burst with no stamp (no window opened, so no IQ either) still faults with
                     NO_IQ_OR_WINDOWS unless the policy is on; with it, the burst's WINDOWS.json
                     is written with stamp_count 0 and empty_burst true, the stamp-epoch checks
                     are skipped for it (the previous burst's last tick stays the reference), and
                     the burst is listed; N consecutive empty bursts set the stop flag
  tdm_session.hpp    after the burst's receipt (BURST.json or CAPTURE.ready.json) is written, a
                     set stop flag ends the session normally: requested_stop, end_reason
                     CONSECUTIVE_EMPTY_BURSTS (not a FAULT; RF stop and cleanup are unchanged)
  p3_session_main    Session fields, config parsing, and the terminal receipt's ota_demo block
                     (limit, total and one row per empty burst: burst, role, consecutive count)

--control rebuilds with no edit, to show the recorded commands reproduce the base binary.
"""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

SUB = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(SUB / 'src'))
from helix_isac.storage import atomic_json, checked, descriptor, load, sha256  # noqa: E402

BASES = dict(p3pdua=SUB / 'results/demo_prep_003/native_ota', a2=SUB / 'results/a2_host_001/ota')

EDITS = {
    'p3_session_main.cpp': [
        ('    std::string tdm_end;\n',
         '    std::string tdm_end;\n'
         '    // OTA demo: tolerate empty bursts up to empty_max consecutive (0: original NO_IQ_OR_WINDOWS fault).\n'
         '    unsigned empty_max=0, empty_run=0; Json empty_list; bool empty_stop=false;\n'),
        ('        require(tdm && config.get<unsigned>("extension_seconds")>=1 && '
         'config.get<unsigned>("extension_seconds")<=300,"V3_GRANT_REQUIRED");\n',
         '        require(tdm && config.get<unsigned>("extension_seconds")>=1 && '
         'config.get<unsigned>("extension_seconds")<=300,"V3_GRANT_REQUIRED");\n'
         '        if(config.get_child_optional("ota_demo")) {\n'
         '            require(config.get<std::string>("ota_demo.schema")=="P3_OTA_DEMO_V1","OTA_DEMO_SCHEMA");\n'
         '            empty_max=config.get<unsigned>("ota_demo.empty_burst_max_consecutive");\n'
         '            require(empty_max>=1 && empty_max<=1000,"OTA_DEMO_EMPTY_LIMIT");\n'
         '        }\n'),
        ('    if(S.tdm) {r.add_child("usage",tdm_usage(S,true)); r.put("end_reason",S.tdm_end);}\n',
         '    if(S.tdm) {r.add_child("usage",tdm_usage(S,true)); r.put("end_reason",S.tdm_end);}\n'
         '    if(S.empty_max) {r.put("ota_demo.empty_burst_max_consecutive",S.empty_max);\n'
         '        r.put("ota_demo.empty_bursts_total",S.empty_list.size()); r.add_child("ota_demo.empty_bursts",S.empty_list);}\n'),
    ],
    'tdm_session.hpp': [
        ('            stage_text(temp,campaign_a::json_text(out));\n'
         '            fs::rename(temp,dir/"CAPTURE.ready.json");\n'
         '        }\n',
         '            stage_text(temp,campaign_a::json_text(out));\n'
         '            fs::rename(temp,dir/"CAPTURE.ready.json");\n'
         '        }\n'
         '        if(s.empty_stop) {s.requested_stop=true; s.tdm_end="CONSECUTIVE_EMPTY_BURSTS"; break;}\n'),
    ],
}
CENSUS_START = 'require(!stamp_list.empty(),"NO_IQ_OR_WINDOWS");\n'
CENSUS_END = 's.previous_burst_tick=previous_tick;\n'
CENSUS_TAIL = ('census.add_child("stamps",stamp_list);\n',
               'census.add_child("stamps",stamp_list);\n'
               'if(s.empty_max) census.put("empty_burst",empty_burst);\n')
EMPTY_BLOCK = '''if(s.empty_max) {
    s.empty_run=empty_burst ? s.empty_run+1 : 0;
    s.stats.put("ota_demo.empty_burst",empty_burst);
    s.stats.put("ota_demo.consecutive_empty",s.empty_run);
    if(empty_burst) {
        Json e; e.put("burst",prior+1); e.put("role",s.pending_comm.empty()?"SENSE":"COMM");
        e.put("consecutive",s.empty_run); e.put("observed_ns",mono());
        s.empty_list.push_back({"",e});
        if(s.empty_run>=s.empty_max) s.empty_stop=true;
    }
}
'''


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'expected one occurrence of {old[:60]!r}')
    return text.replace(old, new)


def census(text):
    head, rest = text.split(CENSUS_START)
    body, tail = rest.split(CENSUS_END)
    if CENSUS_START in tail or CENSUS_END in tail:
        raise ValueError('census anchors repeat')
    new = (head + 'const bool empty_burst=stamp_list.empty();\n'
           'require(!empty_burst || s.empty_max,"NO_IQ_OR_WINDOWS");\n'
           'if(!empty_burst) {\n' + body + CENSUS_END + '}\n' + EMPTY_BLOCK + tail)
    return once(new, *CENSUS_TAIL)


def build(kind, dest, control=False):
    base_dir = BASES[kind]
    base = load(base_dir / 'BUILD_RECEIPT.json')
    released = base['binary']['sha256']
    if sha256(base_dir / 'p3_continuous_session') != released or base.get('physical_mode') != 'PHYSICAL_OTA':
        raise ValueError(f'{base_dir}: binary or PHYSICAL_OTA receipt')
    dest.mkdir(parents=True, exist_ok=False)
    for pin in base['effective_sources']:
        shutil.copyfile(checked(pin), dest / Path(pin['path']).name)
    checked(base['shim'])
    if not control:
        for name, pairs in EDITS.items():
            text = (dest / name).read_text()
            for old, new in pairs:
                text = once(text, old, new)
            (dest / name).write_text(text)
        (dest / 'window_census.inc').write_text(census((dest / 'window_census.inc').read_text()))
    steps = []
    for i, step in enumerate(base['steps']):
        argv = [a.replace(str(base_dir) + '/', str(dest) + '/') for a in step['command']]
        with (dest / f'build_{i}.log').open('x') as log:
            subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True)
        steps.append(dict(name=step.get('name'), command=argv, returncode=0))
    receipt = dict(status='PASS', tdm_abi=base['tdm_abi'], comm_group_abi=base['comm_group_abi'],
                   continuous_abi=base['continuous_abi'], physical_mode='PHYSICAL_OTA', ota_patch=base['ota_patch'],
                   variant=('CONTROL_' if control else 'OTA_DEMO_') + kind.upper(),
                   image='P3PDUA_A2' if kind == 'a2' else 'P3PDUA',
                   binary=descriptor(dest / 'p3_continuous_session'), shim=base['shim'],
                   base=descriptor(base_dir / 'BUILD_RECEIPT.json'), base_binary_sha256=released,
                   effective_sources=[descriptor(p) for p in sorted(dest.iterdir()) if p.suffix in ('.inc', '.cpp', '.hpp')],
                   builder=descriptor(Path(__file__).resolve()), steps=steps,
                   reproduces_base_binary=sha256(dest / 'p3_continuous_session') == released,
                   hardware_accessed=False, rf_operations=0)
    if not control:
        receipt['ota_demo'] = dict(schema='P3_OTA_DEMO_V1', config_key='ota_demo.empty_burst_max_consecutive',
                                   end_reason='CONSECUTIVE_EMPTY_BURSTS')
    if 'boot_registry' in base:
        receipt.update(boot_registry=base['boot_registry'], boot_header=descriptor(dest / 'p3_boot_profiles.hpp'))
    atomic_json(dest / 'BUILD_RECEIPT.json', receipt)
    return receipt


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('kind', choices=sorted(BASES))
    p.add_argument('output', type=Path, help='new directory')
    p.add_argument('--control', action='store_true', help='no edit: must reproduce the base binary')
    a = p.parse_args()
    r = build(a.kind, a.output.resolve(), a.control)
    print(r['variant'], r['binary']['sha256'], 'reproduces_base_binary', r['reproduces_base_binary'], flush=True)


if __name__ == '__main__':
    main()
